# -*- coding: utf-8 -*-
"""从 HUD 视频中抽取测试样例帧，供最终版答辩 PPT 使用。"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.imgio import imwrite  # noqa: E402

OUT = ROOT / "results/figures/screens"
OUT.mkdir(parents=True, exist_ok=True)

JOBS = [
    ("results/demo/approach_hud_clean.mp4", {6: "approach_06", 26: "approach_26", 40: "approach_40"}),
    ("results/demo/loss_recovery_hud_clean.mp4", {14: "loss_14", 39: "loss_39", 47: "loss_47"}),
    ("results/demo/switch_to_distractor_hud_clean.mp4", {20: "switch_20", 34: "switch_34"}),
    ("results/demo/distractor_hud_clean.mp4", {20: "distractor_20"}),
]

for rel, mapping in JOBS:
    src = ROOT / rel
    if not src.exists():
        print("缺少视频：", src)
        continue
    tmp = Path(tempfile.gettempdir()) / (src.stem + "_ascii.mp4")
    shutil.copy2(src, tmp)
    cap = cv2.VideoCapture(str(tmp))
    idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx in mapping:
            out = OUT / (mapping[idx] + ".png")
            imwrite(str(out), frame)
            print("保存：", out)
        idx += 1
    cap.release()
    tmp.unlink(missing_ok=True)
print("完成，帧数：", idx)
