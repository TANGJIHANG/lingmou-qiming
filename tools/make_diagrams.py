# -*- coding: utf-8 -*-
"""生成答辩 PPT 用的示意图（PIL，中文字体）。"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results/figures"
NAVY = (15, 42, 68)
TEAL = (18, 163, 163)
ORANGE = (239, 138, 23)
LIGHT = (243, 246, 249)
GRAY = (91, 107, 122)
WHITE = (255, 255, 255)


def font(size, bold=False):
    for p in (r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
              r"C:\Windows\Fonts\simhei.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


def rounded(draw, box, r, fill, outline=None, width=3):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def make_pipeline():
    W, H = 2400, 620
    img = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(img)
    boxes = [
        ("参考照片", "目标门脸", LIGHT, NAVY),
        ("特征提取", "ORB / SIFT", LIGHT, NAVY),
        ("匹配 + 单应性", "映射目标框", LIGHT, NAVY),
        ("门控", "分数阈值 + 连续 3 帧", TEAL, WHITE),
        ("语音引导", "方位 · 距离 · 到达", ORANGE, WHITE),
    ]
    n = len(boxes)
    margin, gap = 60, 90
    bw = (W - 2 * margin - gap * (n - 1)) // n
    bh = 230
    y0 = 160
    f1, f2 = font(52, True), font(38)
    for i, (title, sub, fill, fg) in enumerate(boxes):
        x0 = margin + i * (bw + gap)
        rounded(d, [x0, y0, x0 + bw, y0 + bh], 28, fill, outline=NAVY, width=4)
        tw = d.textbbox((0, 0), title, font=f1)[2]
        sw = d.textbbox((0, 0), sub, font=f2)[2]
        d.text((x0 + (bw - tw) / 2, y0 + 58), title, font=f1, fill=fg)
        d.text((x0 + (bw - sw) / 2, y0 + 145), sub, font=f2, fill=fg)
        if i < n - 1:
            ax1 = x0 + bw + 12
            ax2 = x0 + bw + gap - 12
            ay = y0 + bh // 2
            d.line([ax1, ay, ax2, ay], fill=NAVY, width=8)
            d.polygon([(ax2, ay - 22), (ax2 + 30, ay), (ax2, ay + 22)], fill=NAVY)
    # 底部说明
    f3 = font(40)
    note = "端侧离线 · 一张参考照片 · 不改造环境 · 不建图"
    nw = d.textbbox((0, 0), note, font=f3)[2]
    d.text(((W - nw) / 2, 480), note, font=f3, fill=GRAY)
    out = FIG / "pipeline_diagram.png"
    img.save(out)
    print("图：", out)


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    make_pipeline()
