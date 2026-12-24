# -*- coding: utf-8 -*-
"""阶段 2：帧级门控（匹配分数阈值 + 连续多帧方位一致）。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from .geometry import bearing_deg, direction_label, distance_norm_m


@dataclass
class GateDecision:
    frame_idx: int = 0
    match_valid: bool = False          # 单帧：homography 成功且 n_inliers >= 阈值
    stable: bool = False               # 连续帧一致性通过
    bearing_deg: Optional[float] = None
    direction: Optional[str] = None    # left / front / right
    distance_m: Optional[float] = None
    distance_ok: bool = False          # 框未被截断且宽度有效
    n_inliers: int = 0
    n_good: int = 0
    clipped: Optional[bool] = None
    reason: str = "no_match"           # 门控原因，便于日志和失败案例


class GatingFilter:
    """维护连续帧缓冲。只有连续 N 帧都有效且方位一致，才 stable=True。"""

    def __init__(self, cfg: dict, ref_box_width_px: float, ref_distance_m: float,
                 ref_image_width_px: float = None):
        g = cfg.get("guide", {})
        cam = cfg.get("camera", {})
        self.min_inliers = int(g.get("min_inliers", 12))
        self.min_inlier_ratio = float(g.get("min_inlier_ratio", 0.0))
        self.consecutive = int(g.get("consecutive_frames", 3))
        self.width = float(cam.get("width_px", 640))
        self.focal = float(cam.get("focal_px", 600.0))
        self.bearing_tol = float(g.get("bearing_tolerance_deg", 5.0))
        self.consistency_deg = float(g.get("bearing_consistency_deg", 12.0))
        self.arrival_m = float(g.get("arrival_m", 2.0))
        self.ref_box_width_px = float(ref_box_width_px)
        self.ref_distance_m = float(ref_distance_m)
        self.ref_image_width_px = float(ref_image_width_px if ref_image_width_px is not None else self.width)
        self._buf: List[tuple] = []   # (direction, bearing)

    def reset(self):
        self._buf.clear()

    def update(self, res: dict, frame_idx: int = 0,
               image_width: Optional[float] = None) -> GateDecision:
        w = float(image_width if image_width is not None else self.width)
        d = GateDecision(frame_idx=frame_idx, n_inliers=int(res.get("n_inliers", 0)),
                         n_good=int(res.get("n_good", 0)),
                         clipped=res.get("clipped"))
        valid = bool(res.get("homography_ok")) and d.n_inliers >= self.min_inliers
        if res.get("inlier_ratio") is not None and self.min_inlier_ratio > 0:
            valid = valid and float(res["inlier_ratio"]) >= self.min_inlier_ratio
        if not valid or res.get("box") is None:
            self.reset()
            d.match_valid = False
            d.reason = "no_homography" if not res.get("homography_ok") else "low_inliers"
            return d

        d.match_valid = True
        bx = res["box"]
        cx = (bx[0] + bx[2]) / 2.0
        d.bearing_deg = bearing_deg(cx, w, self.focal)
        d.direction = direction_label(d.bearing_deg, self.bearing_tol)
        clipped = bool(res.get("clipped"))
        if not clipped:
            raw = res.get("box_raw")
            raw_w = (raw[2] - raw[0]) if raw is not None else res.get("box_width")
            dist = distance_norm_m(raw_w, w,
                                   self.ref_box_width_px, self.ref_image_width_px,
                                   self.ref_distance_m)
            if dist is not None and dist <= 0:
                dist = None
            d.distance_m = dist
            d.distance_ok = dist is not None
        else:
            d.distance_m = None
            d.distance_ok = False

        self._buf.append((d.direction, d.bearing_deg))
        if len(self._buf) > self.consecutive:
            self._buf.pop(0)
        if len(self._buf) < self.consecutive:
            d.stable = False
            d.reason = "warmup"
            return d
        dirs = {b[0] for b in self._buf}
        bs = [b[1] for b in self._buf]
        spread_ok = (max(bs) - min(bs)) <= self.consistency_deg
        # “连续多帧方位一致”以方位角跨度为判据（方向标签仅用于播报）。
        if spread_ok:
            d.stable = True
            d.reason = "stable"
        else:
            d.stable = False
            d.reason = "direction_inconsistent"
        return d
