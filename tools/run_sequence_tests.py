# -*- coding: utf-8 -*-
"""阶段 2/3：合成序列测试台。

用 4 段合成序列检查“门控 + 语音状态机”的行为（离线/仿真）：
  1. approach：远处走近 → 引导 → 到达
  2. distractor：画面里是别的门脸（同类不同店）→ 不应给出方位引导/到达
  3. loss_recovery：目标丢失 → 提示重新寻找 → 重新捕获 → 到达
  4. switch_to_distractor：引导中目标换成别的门脸 → 不应误报到
所有帧由“参考图缩放 + 背景”合成，带真实距离/方位标签，但不是实拍。

输出：data/sim/<seq>/frame_*.jpg、results/phase3/sequence_events.csv、
      results/phase3/sequence_summary.json
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.imgio import imread, imwrite  # noqa: E402
from src.matcher import TargetMatcher, enroll_image, reference_to_features  # noqa: E402
from src.gating import GatingFilter  # noqa: E402
from src.guide_state import GuideStateMachine  # noqa: E402


def fit_cover(img, w, h):
    ih, iw = img.shape[:2]
    s = max(w / float(iw), h / float(ih))
    nw, nh = int(round(iw * s)), int(round(ih * s))
    r = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
    x0, y0 = (nw - w) // 2, (nh - h) // 2
    return r[y0:y0 + h, x0:x0 + w]


def render_frame(bg, target, scale, theta_deg, focal, rng, blur=True):
    """bg 已按 (cam_w, cam_h) 准备好；target 为 None 时只有背景。"""
    frame = bg.copy()
    cam_h, cam_w = frame.shape[:2]
    if target is not None:
        tw = max(8, int(round(cam_w * scale)))
        th = max(8, int(round(tw * target.shape[0] / float(target.shape[1]))))
        t = cv2.resize(target, (tw, th), interpolation=cv2.INTER_AREA)
        cx = cam_w / 2.0 + focal * math.tan(math.radians(theta_deg)) + rng.uniform(-1.5, 1.5)
        cy = cam_h / 2.0 + rng.uniform(-1.5, 1.5)
        x0, y0 = int(round(cx - tw / 2.0)), int(round(cy - th / 2.0))
        x1, y1 = max(0, x0), max(0, y0)
        x2, y2 = min(cam_w, x0 + tw), min(cam_h, y0 + th)
        if x2 > x1 and y2 > y1:
            frame[y1:y2, x1:x2] = t[y1 - y0:y2 - y0, x1 - x0:x2 - x0]
    gain, bias = rng.uniform(0.95, 1.05), rng.uniform(-5, 5)
    frame = np.clip(frame.astype(np.float32) * gain + bias, 0, 255).astype(np.uint8)
    if blur and rng.random() < 0.5:
        sigma = rng.uniform(0.3, 0.7)
        k = int(2 * round(2 * sigma) + 1)
        frame = cv2.GaussianBlur(frame, (k, k), sigma)
    ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), int(rng.integers(84, 93))])
    if ok:
        frame = cv2.imdecode(buf, cv2.IMREAD_COLOR)
    return frame


def build_sequences(A, B, bg, cfg, seed=20261215):
    rng = np.random.default_rng(seed)
    cam_w = int(cfg["camera"]["width_px"])
    focal = float(cfg["camera"]["focal_px"])
    d_ref = float(cfg["camera"]["reference_distance_m"])
    cam_h = int(round(cam_w * A.shape[0] / float(A.shape[1])))
    bgc = fit_cover(bg, cam_w, cam_h)
    seqs = {}

    def add(frames, img, target_present, true_d=None, true_theta=None):
        frames.append({
            "frame": render_frame(bgc, img, (d_ref / true_d) if true_d else None,
                                  true_theta, focal, rng),
            "target_present": target_present,
            "true_d": true_d, "true_theta": true_theta,
        })

    # 1) approach
    fr = []
    for _ in range(4):
        add(fr, None, False)
    for d, th in zip([6.0, 5.0, 4.0, 3.5, 3.0, 2.5, 2.0], [16, 12, 8, 4, 0, 0, 0]):
        for _ in range(6):
            add(fr, A, True, d, th)
    seqs["approach"] = fr

    # 2) distractor
    fr = []
    for _ in range(4):
        add(fr, None, False)
    scales, thetas = [0.45, 0.55, 0.65, 0.75, 0.85], [-8, -4, 0, 4, 8]
    for i in range(30):
        s = scales[i % len(scales)]
        th = thetas[(i // len(scales)) % len(thetas)]
        # 用一个假的“距离”d 让 scale = d_ref/d 的渲染逻辑复用
        fr.append({
            "frame": render_frame(bgc, B, s, th, focal, rng),
            "target_present": False, "true_d": None, "true_theta": th,
        })
    seqs["distractor"] = fr

    # 3) loss_recovery
    fr = []
    for _ in range(4):
        add(fr, None, False)
    for _ in range(8):
        add(fr, A, True, 4.0, 8)
    for _ in range(25):
        add(fr, None, False)
    for _ in range(10):
        add(fr, A, True, 3.2, 4)
    for _ in range(10):
        add(fr, A, True, 2.0, 0)
    seqs["loss_recovery"] = fr

    # 4) switch_to_distractor
    fr = []
    for _ in range(4):
        add(fr, None, False)
    for _ in range(8):
        add(fr, A, True, 4.0, 8)
    for i in range(20):
        s = 0.5 + 0.03 * (i % 5)
        fr.append({
            "frame": render_frame(bgc, B, s, thetas[i % len(thetas)], focal, rng),
            "target_present": False, "true_d": None, "true_theta": None,
        })
    for _ in range(10):
        add(fr, A, True, 2.0, 0)
    seqs["switch_to_distractor"] = fr
    return seqs, cam_w, cam_h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fps", type=float, default=10.0)
    ap.add_argument("--seed", type=int, default=20261215)
    ap.add_argument("--reference", default="data/curated/places365/s_shopfront/301_000.jpg")
    ap.add_argument("--distractor", default="")
    ap.add_argument("--background", default="data/curated/places365/c_corridor/106_000.jpg")
    ap.add_argument("--save-frames", dest="save_frames", action="store_true", default=True)
    ap.add_argument("--no-save-frames", dest="save_frames", action="store_false")
    args = ap.parse_args()

    with open(ROOT / "config.yaml", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    ref_path = ROOT / args.reference
    A = imread(str(ref_path))
    if A is None:
        raise SystemExit("读不到参考图：" + str(ref_path))
    bg = imread(str(ROOT / args.background))
    if bg is None:
        raise SystemExit("读不到背景图")

    matcher = TargetMatcher(cfg["matching"]["method"], cfg)
    enrolled = enroll_image(matcher, A)
    ref_feat = reference_to_features(enrolled)

    if args.distractor:
        B = imread(str(ROOT / args.distractor))
    else:
        # 自动挑一个与参考图匹配分数最低的同类门脸，作为最安全的“干扰门脸”
        manifest = ROOT / "data/curated/places365/manifest.csv"
        import csv as _csv
        paths = []
        with open(manifest, encoding="utf-8") as f:
            for row in _csv.DictReader(f):
                if row["class"] == "s_shopfront" and row["path"] != args.reference.replace("\\", "/") and \
                        str(ROOT / "data" / "curated" / row["path"]) != str(ref_path):
                    paths.append(ROOT / "data/curated" / row["path"])
        best, best_score = None, 1e9
        for p in paths[:60]:
            img = imread(str(p))
            if img is None:
                continue
            img_s = cv2.resize(img, (img.shape[1] // 2, img.shape[0] // 2))
            res = matcher.match(ref_feat, matcher.features(img_s))
            if res["n_inliers"] < best_score:
                best, best_score = img, res["n_inliers"]
        B = best
        print(f"干扰门脸自动选取：匹配内点数={best_score}（越低越安全）")

    seqs, cam_w, cam_h = build_sequences(A, B, bg, cfg, seed=args.seed)
    out_dir = ROOT / "results/phase3"
    out_dir.mkdir(parents=True, exist_ok=True)
    sim_dir = ROOT / "data/sim"
    fps = args.fps

    summary = {"config": {"fps": fps, "min_inliers": cfg["guide"]["min_inliers"],
                          "consecutive_frames": cfg["guide"]["consecutive_frames"],
                          "arrival_m": cfg["guide"]["arrival_m"],
                          "arrival_tolerance_m": cfg["guide"]["arrival_tolerance_m"],
                          "reference_distance_m": cfg["camera"]["reference_distance_m"],
                          "canvas": [cam_w, cam_h]},
               "note": "全部为合成序列（参考图缩放+背景），非实拍。", "sequences": {}}
    all_events = []
    all_ms = []

    for name, frames in seqs.items():
        gate = GatingFilter(cfg, ref_box_width_px=enrolled["target_box"][2] - enrolled["target_box"][0],
                            ref_distance_m=cfg["camera"]["reference_distance_m"],
                            ref_image_width_px=enrolled["image_size"][0])
        machine = GuideStateMachine(cfg)
        if args.save_frames:
            sdir = sim_dir / name
            sdir.mkdir(parents=True, exist_ok=True)
        states = []
        speeches = []
        ms = []
        false_guide_frames = 0
        first_arrival = None
        for i, f in enumerate(frames):
            frame = f["frame"]
            t = i / fps
            t0 = time.perf_counter()
            res = matcher.match(ref_feat, matcher.features(frame))
            dec = gate.update(res, frame_idx=i, image_width=frame.shape[1])
            ev = machine.update(dec, frame_idx=i, now=t)
            dt = (time.perf_counter() - t0) * 1000.0
            ms.append(dt)
            states.append(ev.state)
            if args.save_frames:
                imwrite(str(sdir / f"frame_{i:04d}.jpg"), frame)
            if not f["target_present"] and ev.state in ("guiding", "arrived"):
                false_guide_frames += 1
            if ev.speech:
                speeches.append({"frame": i, "t": round(t, 2), "state": ev.state, "speech": ev.speech})
            if ev.state == "arrived" and first_arrival is None:
                first_arrival = i
            all_events.append({
                "sequence": name, "frame": i, "t": round(t, 2),
                "target_present": f["target_present"], "true_d": f["true_d"], "true_theta": f["true_theta"],
                "state": ev.state, "speech": ev.speech or "",
                "n_inliers": res["n_inliers"], "bearing_deg": None if dec.bearing_deg is None else round(dec.bearing_deg, 2),
                "distance_m": None if dec.distance_m is None else round(dec.distance_m, 2),
                "reason": ev.reason, "compute_ms": round(dt, 2),
            })
        all_ms.extend(ms)
        from collections import Counter
        cnt = Counter(states)
        summary["sequences"][name] = {
            "n_frames": len(frames),
            "states": dict(cnt),
            "arrived": bool(any(s == "arrived" for s in states)),
            "first_arrival_frame": first_arrival,
            "false_guide_frames_when_target_absent": int(false_guide_frames),
            "speeches": speeches,
            "compute_ms": {"median": round(float(np.median(ms)), 2),
                           "p95": round(float(np.percentile(ms, 95)), 2),
                           "max": round(float(np.max(ms)), 2)},
        }
        print(f"== {name}: frames={len(frames)} states={dict(cnt)} arrived={summary['sequences'][name]['arrived']} "
              f"false_guide={false_guide_frames}")

    summary["compute_ms_all"] = {
        "median": round(float(np.median(all_ms)), 2),
        "p95": round(float(np.percentile(all_ms, 95)), 2),
        "max": round(float(np.max(all_ms)), 2),
        "n_frames": len(all_ms),
    }
    with open(out_dir / "sequence_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    cols = ["sequence", "frame", "t", "target_present", "true_d", "true_theta", "state",
            "speech", "n_inliers", "bearing_deg", "distance_m", "reason", "compute_ms"]
    with open(out_dir / "sequence_events.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(all_events)
    print("完成：", out_dir / "sequence_summary.json")
    print("平均每帧计算耗时（特征+匹配+门控+状态机，不含采集/TTS）：",
          json.dumps(summary["compute_ms_all"], ensure_ascii=False))


if __name__ == "__main__":
    main()
