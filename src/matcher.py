# -*- coding: utf-8 -*-
"""特征提取与匹配：ORB/SIFT + Lowe ratio + 单应性（RANSAC）。

输入约定：图像为 OpenCV BGR ndarray；特征点为 (N,2) float32 数组。
匹配方向：参考图 → 查询图，单应性 H 把参考图坐标映射到查询图坐标。
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

import cv2
import numpy as np


@dataclass
class Features:
    kp: np.ndarray            # (N,2) float32
    desc: Optional[np.ndarray]  # (N,128) float32 或 (N,32) uint8
    image_size: Tuple[int, int]  # (w, h)


class TargetMatcher:
    def __init__(self, method: str = "ORB", cfg: Optional[dict] = None):
        cfg = cfg or {}
        m = cfg.get("matching", cfg)
        self.method = method.upper()
        if self.method == "ORB":
            o = m.get("orb", {}) if "orb" in m else m
            self.detector = cv2.ORB_create(
                nfeatures=int(o.get("nfeatures", 1500)),
                scaleFactor=float(o.get("scale_factor", 1.2)),
                nlevels=int(o.get("nlevels", 8)),
                fastThreshold=int(o.get("fast_threshold", 20)),
                edgeThreshold=int(o.get("edge_threshold", 31)),
            )
            self.norm = cv2.NORM_HAMMING
        elif self.method == "SIFT":
            s = m.get("sift", {}) if "sift" in m else m
            self.detector = cv2.SIFT_create(
                nfeatures=int(s.get("nfeatures", 0)),
                contrastThreshold=float(s.get("contrast_threshold", 0.04)),
                edgeThreshold=float(s.get("edge_threshold", 10)),
            )
            self.norm = cv2.NORM_L2
        else:
            raise ValueError("method 必须是 ORB 或 SIFT")
        self.ratio = float(m.get("ratio", 0.75) if "ratio" in m else cfg.get("ratio", 0.75))
        self.ransac_px = float(m.get("ransac_reproj_px", 5.0) if "ransac_reproj_px" in m else cfg.get("ransac_reproj_px", 5.0))
        self.knn = int(m.get("knn", 2) if "knn" in m else cfg.get("knn", 2))
        self.flann = bool(m.get("sift_flann", True)) if self.method == "SIFT" else False
        if self.flann:
            index_params = dict(algorithm=1, trees=5)   # KD 树
            search_params = dict(checks=64)
            self.bf = cv2.FlannBasedMatcher(index_params, search_params)
        else:
            self.bf = cv2.BFMatcher(self.norm, crossCheck=False)

    def features(self, image_bgr: np.ndarray) -> Features:
        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
        kps, desc = self.detector.detectAndCompute(gray, None)
        if not kps:
            return Features(np.zeros((0, 2), np.float32), None, (gray.shape[1], gray.shape[0]))
        kp = np.array([[k.pt[0], k.pt[1]] for k in kps], np.float32)
        return Features(kp, desc, (gray.shape[1], gray.shape[0]))

    def match(
        self,
        ref: Features,
        query: Features,
        target_box: Optional[Sequence[float]] = None,
    ) -> dict:
        """返回匹配结果。target_box 为参考图中的目标框 (x1,y1,x2,y2)，默认整幅参考图。"""
        t0 = time.perf_counter()
        out = {
            "homography_ok": False,
            "n_good": 0,
            "n_inliers": 0,
            "inlier_ratio": 0.0,
            "reproj_err": None,
            "box": None,
            "box_raw": None,
            "box_width": None,
            "box_center_x": None,
            "clipped": None,
            "match_ms": 0.0,
        }
        if ref.desc is None or query.desc is None or len(ref.desc) < 2 or len(query.desc) < 2:
            out["match_ms"] = (time.perf_counter() - t0) * 1000.0
            return out

        knn = self.bf.knnMatch(ref.desc, query.desc, k=self.knn)
        good = []
        for pair in knn:
            if len(pair) < 2:
                # 只有一个候选时也保留（无法做 ratio test），但很少见
                continue
            m, n = pair[0], pair[1]
            if m.distance < self.ratio * n.distance:
                good.append(m)
        out["n_good"] = len(good)
        if len(good) < 4:
            out["match_ms"] = (time.perf_counter() - t0) * 1000.0
            return out

        src = ref.kp[[m.queryIdx for m in good]].astype(np.float32)
        dst = query.kp[[m.trainIdx for m in good]].astype(np.float32)
        H, mask = cv2.findHomography(src, dst, cv2.RANSAC, self.ransac_px, maxIters=2000, confidence=0.995)
        if H is None or mask is None:
            out["match_ms"] = (time.perf_counter() - t0) * 1000.0
            return out
        mask = mask.reshape(-1).astype(bool)
        n_inl = int(mask.sum())
        out["homography_ok"] = True
        out["n_inliers"] = n_inl
        out["inlier_ratio"] = n_inl / float(max(1, len(good)))
        if n_inl > 0:
            proj = cv2.perspectiveTransform(src[mask].reshape(-1, 1, 2), H).reshape(-1, 2)
            err = np.linalg.norm(proj - dst[mask], axis=1)
            out["reproj_err"] = float(err.mean())

        # 目标框投影
        w_ref, h_ref = ref.image_size
        if target_box is None:
            target_box = (0.0, 0.0, float(w_ref), float(h_ref))
        x1, y1, x2, y2 = [float(v) for v in target_box]
        corners = np.array([[x1, y1], [x2, y1], [x2, y2], [x1, y2]], np.float32).reshape(-1, 1, 2)
        try:
            pts = cv2.perspectiveTransform(corners, H).reshape(-1, 2)
        except cv2.error:
            out["match_ms"] = (time.perf_counter() - t0) * 1000.0
            return out
        if not np.isfinite(pts).all():
            out["match_ms"] = (time.perf_counter() - t0) * 1000.0
            return out
        rx1, ry1 = float(pts[:, 0].min()), float(pts[:, 1].min())
        rx2, ry2 = float(pts[:, 0].max()), float(pts[:, 1].max())
        if rx2 - rx1 < 1.0 or ry2 - ry1 < 1.0:
            out["match_ms"] = (time.perf_counter() - t0) * 1000.0
            return out
        wq, hq = query.image_size
        margin = 0.02 * min(wq, hq)
        cx1, cy1 = max(0.0, rx1), max(0.0, ry1)
        cx2, cy2 = min(float(wq), rx2), min(float(hq), ry2)
        out["box_raw"] = [rx1, ry1, rx2, ry2]
        out["clipped"] = bool(rx1 < -margin or ry1 < -margin or rx2 > wq + margin or ry2 > hq + margin)
        if cx2 <= cx1 or cy2 <= cy1:
            # 投影框完全落在画面外：视为无效框，避免后续画框/方位计算出错
            out["box"] = None
            out["box_width"] = None
            out["box_center_x"] = None
        else:
            out["box"] = [cx1, cy1, cx2, cy2]
            out["box_width"] = float(cx2 - cx1)
            out["box_center_x"] = float((cx1 + cx2) / 2.0)
        out["match_ms"] = (time.perf_counter() - t0) * 1000.0
        return out


# ---------------- 参考图载入/保存 ----------------

def enroll_image(matcher: TargetMatcher, image_bgr: np.ndarray, target_box=None) -> dict:
    """提取参考特征。target_box 缺省时为整幅图。"""
    feat = matcher.features(image_bgr)
    w, h = feat.image_size
    if target_box is None:
        target_box = [0.0, 0.0, float(w), float(h)]
    return {
        "method": matcher.method,
        "kp": feat.kp,
        "desc": feat.desc,
        "image_size": feat.image_size,
        "target_box": [float(v) for v in target_box],
    }


def save_reference(npz_path: str, enrolled: dict) -> None:
    np.savez_compressed(
        npz_path,
        method=np.array(enrolled["method"]),
        kp=enrolled["kp"],
        desc=enrolled["desc"] if enrolled["desc"] is not None else np.zeros((0, 0), np.uint8),
        image_size=np.array(enrolled["image_size"], np.int32),
        target_box=np.array(enrolled["target_box"], np.float32),
    )


def load_reference(npz_path: str) -> dict:
    d = np.load(npz_path, allow_pickle=False)
    desc = d["desc"]
    if desc.size == 0:
        desc = None
    return {
        "method": str(d["method"]),
        "kp": d["kp"].astype(np.float32),
        "desc": desc,
        "image_size": (int(d["image_size"][0]), int(d["image_size"][1])),
        "target_box": [float(v) for v in d["target_box"]],
    }


def reference_to_features(enrolled: dict) -> Features:
    return Features(enrolled["kp"], enrolled["desc"], enrolled["image_size"])
