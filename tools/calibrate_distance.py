# -*- coding: utf-8 -*-
"""阶段 1：宽度比例测距的合成标定实验。

做法：以 shopfront 图为“目标门脸”，把参照图缩放到对应比例生成不同距离的查询图：
    s = d_ref / d,   s<=1 时缩小后补边，s>1 时中心裁切放大
    （模拟相机靠近/远离目标时目标在画面中的大小变化）
再用同一匹配链路得到目标框宽度，按  d = d_ref * w_ref / w_q  反推距离。
注意：这是合成几何实验，不是实拍标定；真实摄像头需要对焦/内参与拍摄距离各做一次实测。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import yaml
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.matcher import TargetMatcher  # noqa: E402
from src.geometry import distance_m  # noqa: E402
from src.imgio import imread  # noqa: E402


def make_query(img, s: float, rng=None, mild: bool = False):
    h, w = img.shape[:2]
    if s <= 1.0:
        nw, nh = max(8, int(round(w * s))), max(8, int(round(h * s)))
        small = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
        pad_x, pad_y = w - nw, h - nh
        left, right = pad_x // 2, pad_x - pad_x // 2
        top, bottom = pad_y // 2, pad_y - pad_y // 2
        q = cv2.copyMakeBorder(small, top, bottom, left, right, cv2.BORDER_REPLICATE)
    else:
        cw, ch = max(8, int(round(w / s))), max(8, int(round(h / s)))
        x0, y0 = (w - cw) // 2, (h - ch) // 2
        q = cv2.resize(img[y0:y0 + ch, x0:x0 + cw], (w, h), interpolation=cv2.INTER_LINEAR)
    if mild:
        if rng is not None:
            g = rng.uniform(0.94, 1.06)
            b = rng.uniform(-6, 6)
            q = np.clip(q.astype(np.float32) * g + b, 0, 255).astype(np.uint8)
        ok, buf = cv2.imencode(".jpg", q, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
        if ok:
            q = cv2.imdecode(buf, cv2.IMREAD_COLOR)
    return q


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", default="ORB")
    ap.add_argument("--n-images", type=int, default=20)
    ap.add_argument("--distances", default="2.0,2.4,2.8,3.2,4.0,5.0,6.0,8.0")
    ap.add_argument("--conditions", default="clean,mild")
    ap.add_argument("--seed", type=int, default=20261215)
    ap.add_argument("--out", default="results/distance_calibration")
    args = ap.parse_args()

    with open(ROOT / "config.yaml", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    d_ref = float(cfg["camera"]["reference_distance_m"])
    min_inliers = int(cfg["guide"]["min_inliers"])
    matcher = TargetMatcher(args.method, cfg)

    curated = pd.read_csv(ROOT / "data/curated/places365/manifest.csv")
    paths = [ROOT / "data/curated" / p for p in
             curated[curated["class"] == "s_shopfront"]["path"].tolist()]
    paths = paths[:args.n_images]
    distances = [float(x) for x in args.distances.split(",")]
    conditions = [c.strip() for c in args.conditions.split(",")]

    rows = []
    rng = np.random.default_rng(args.seed)
    for img_path in paths:
        img = imread(str(img_path))
        if img is None:
            continue
        h, w = img.shape[:2]
        ref = matcher.features(img)
        ref_w = float(w)   # 目标=整幅参照图
        for d in distances:
            s = d_ref / d
            for cond in conditions:
                q = make_query(img, s, rng=rng, mild=(cond == "mild"))
                qf = matcher.features(q)
                res = matcher.match(ref, qf)
                box_w_raw = None
                if res["box_raw"] is not None:
                    box_w_raw = res["box_raw"][2] - res["box_raw"][0]
                d_est = distance_m(box_w_raw, ref_w, d_ref) if box_w_raw else None
                rows.append({
                    "image": img_path.name,
                    "condition": cond,
                    "d_true_m": d,
                    "scale": round(s, 4),
                    "d_ref_m": d_ref,
                    "n_good": res["n_good"],
                    "n_inliers": res["n_inliers"],
                    "inlier_ratio": round(res["inlier_ratio"], 4),
                    "homography_ok": res["homography_ok"],
                    "valid": bool(res["homography_ok"] and res["n_inliers"] >= min_inliers),
                    "box_w_raw": None if box_w_raw is None else round(box_w_raw, 2),
                    "d_est_m": None if d_est is None else round(d_est, 3),
                    "abs_err_m": None if d_est is None else round(abs(d_est - d), 3),
                    "rel_err": None if d_est is None else round(abs(d_est - d) / d, 4),
                    "match_ms": round(res["match_ms"], 2),
                })

    df = pd.DataFrame(rows)
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / f"distance_calibration_{args.method}.csv", index=False)

    valid = df[df["valid"] & df["d_est_m"].notna()].copy()
    summary = {
        "method": args.method,
        "d_ref_m": d_ref,
        "min_inliers": min_inliers,
        "n_images": len(paths),
        "n_rows": int(len(df)),
        "match_fail_rate": round(1 - float(df["valid"].mean()), 4),
        "note": "合成几何实验：目标=整幅参照图，缩放生成查询图；非实拍标定。",
    }
    for cond in conditions:
        sub = valid[valid["condition"] == cond]
        if len(sub) == 0:
            continue
        summary[cond] = {
            "n_valid": int(len(sub)),
            "mae_m": round(float(sub["abs_err_m"].mean()), 3),
            "median_rel_err": round(float(np.median(sub["rel_err"])), 4),
            "p95_rel_err": round(float(sub["rel_err"].quantile(0.95)), 4),
            "max_rel_err": round(float(sub["rel_err"].max()), 4),
            "by_distance": {
                str(d): {
                    "n": int(len(g)),
                    "mae_m": round(float(g["abs_err_m"].mean()), 3),
                    "mean_rel_err": round(float(g["rel_err"].mean()), 4),
                } for d, g in sub.groupby("d_true_m")
            },
        }
    with open(out / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    # 图：估计 vs 真实
    fig, ax = plt.subplots(figsize=(5.6, 5))
    for cond, mark in (("clean", "o"), ("mild", "s")):
        sub = valid[valid["condition"] == cond]
        if len(sub) == 0:
            continue
        ax.scatter(sub["d_true_m"], sub["d_est_m"], s=18, alpha=0.6, marker=mark, label=cond)
    dmin, dmax = min(distances) * 0.9, max(distances) * 1.05
    ax.plot([dmin, dmax], [dmin, dmax], "k--", lw=0.8, label="y = x")
    ax.set_xlabel("真实距离（合成，m）")
    ax.set_ylabel("估计距离（m）")
    ax.set_title(f"合成距离估计（{args.method}，离线/仿真）")
    ax.legend(fontsize=8)
    fig.tight_layout()
    figpath = ROOT / "results/figures/distance_calibration.png"
    figpath.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figpath, dpi=150)
    plt.close(fig)
    print("图：", figpath)


if __name__ == "__main__":
    main()
