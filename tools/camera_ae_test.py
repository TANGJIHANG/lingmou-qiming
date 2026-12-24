# -*- coding: utf-8 -*-
"""自动曝光粗测：持续读取摄像头并记录每帧平均亮度（不保存画面）。

用法：
  python tools/camera_ae_test.py --cam-index 1 --seconds 60 --out results/camera_test/ae_test.csv
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cam-index", type=int, default=1)
    ap.add_argument("--seconds", type=float, default=60.0)
    ap.add_argument("--out", default="results/camera_test/ae_test.csv")
    args = ap.parse_args()

    cap = cv2.VideoCapture(args.cam_index, cv2.CAP_DSHOW)
    if not cap.isOpened():
        raise SystemExit(f"打不开摄像头索引 {args.cam_index}")
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    rows = []
    while True:
        t = time.perf_counter() - t0
        if t >= args.seconds:
            break
        ok, frame = cap.read()
        if not ok:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        rows.append((round(t, 3), round(float(gray.mean()), 2)))
    cap.release()

    with open(out, "w", encoding="utf-8") as f:
        f.write("time_s,mean_luma\n")
        for t, v in rows:
            f.write(f"{t},{v}\n")
    print(f"frames={len(rows)} duration={rows[-1][0] if rows else 0:.1f}s -> {out}")


if __name__ == "__main__":
    main()
