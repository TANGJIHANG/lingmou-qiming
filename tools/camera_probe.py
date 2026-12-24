# -*- coding: utf-8 -*-
"""USB Camera 基础能力探测：分辨率、帧率、亮度、曝光相关属性。

只读探测，不保存到项目目录；测试截图写到系统临时目录。
用法：
  python tools/camera_probe.py --cam-index 1
"""
from __future__ import annotations

import argparse
import json
import os
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def probe(index: int, backend: int, width: int, height: int) -> dict:
    cap = cv2.VideoCapture(index, backend)
    info = {"requested": [width, height], "opened": bool(cap.isOpened())}
    if not cap.isOpened():
        return info
    # 先尝试 MJPG，1280x720 这类高分辨率在 UVC 上通常需要 MJPEG
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    # 预热，等自动曝光收敛到当前场景
    for _ in range(20):
        cap.read()
    frames = []
    t0 = time.perf_counter()
    for _ in range(30):
        ok, frame = cap.read()
        if not ok:
            break
        frames.append(frame)
    elapsed = time.perf_counter() - t0
    if not frames:
        info["error"] = "no frames"
        cap.release()
        return info
    last = frames[-1]
    gray = cv2.cvtColor(last, cv2.COLOR_BGR2GRAY)
    info.update({
        "actual_shape": list(last.shape),
        "measured_fps": round(len(frames) / elapsed, 2),
        "reported_fps": cap.get(cv2.CAP_PROP_FPS),
        "brightness_mean": round(float(gray.mean()), 2),
        "brightness_std": round(float(gray.std()), 2),
        "brightness_minmax": [int(gray.min()), int(gray.max())],
        "fourcc": "".join([chr((int(cap.get(cv2.CAP_PROP_FOURCC)) >> (8 * i)) & 0xFF) for i in range(4)]),
        "auto_exposure": cap.get(cv2.CAP_PROP_AUTO_EXPOSURE),
        "exposure": cap.get(cv2.CAP_PROP_EXPOSURE),
        "gain": cap.get(cv2.CAP_PROP_GAIN),
        "brightness_property": cap.get(cv2.CAP_PROP_BRIGHTNESS),
        "contrast": cap.get(cv2.CAP_PROP_CONTRAST),
        "saturation": cap.get(cv2.CAP_PROP_SATURATION),
        "auto_wb": cap.get(cv2.CAP_PROP_AUTO_WB),
        "wb_temperature": cap.get(cv2.CAP_PROP_WB_TEMPERATURE),
        "focus": cap.get(cv2.CAP_PROP_FOCUS),
    })
    # 保存到系统临时目录，供人工确认朝向/画面，不放进项目
    p = os.path.join(tempfile.gettempdir(), f"usb_cam_{width}x{height}.jpg")
    cv2.imwrite(p, last)
    info["sample_path"] = p
    cap.release()
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cam-index", type=int, default=1)
    args = ap.parse_args()
    results = {"cam_index": args.cam_index, "modes": []}
    for w, h in [(1280, 720), (640, 480), (320, 240)]:
        info = probe(args.cam_index, cv2.CAP_DSHOW, w, h)
        results["modes"].append(info)
        print(json.dumps(info, ensure_ascii=False))
    (ROOT / "results/camera_test").mkdir(parents=True, exist_ok=True)
    out = ROOT / "results/camera_test/camera_probe.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print("写入：", out)


if __name__ == "__main__":
    main()
