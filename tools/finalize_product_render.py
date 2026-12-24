# -*- coding: utf-8 -*-
"""给 Blender 3D 渲染加柔和落地阴影、裁掉透明留白，并换算 PPT 引出线坐标。"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results/figures"
RAW = FIG / "product_render_sport_raw.png"
OUT = FIG / "product_render_3d.png"
POINTS_IN = FIG / "product_render_points.json"
POINTS_OUT = FIG / "product_render_3d_points.json"

# 裁切窗口（原始渲染 2000x1300 像素坐标）
X0, Y0, X1, Y1 = 376, 361, 1900, 1090


def main():
    raw = Image.open(RAW).convert("RGBA")
    w, h = raw.size
    # 柔和落地阴影
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.ellipse([450, 895, 1830, 1055], fill=(0, 0, 0, 72))
    shadow = shadow.filter(ImageFilter.GaussianBlur(46))
    full = Image.alpha_composite(shadow, raw)
    # 裁切
    final = full.crop((X0, Y0, X1, Y1))
    final.save(OUT)
    print("最终图：", OUT, final.size)

    # 坐标换算
    if POINTS_IN.exists():
        pts = json.loads(POINTS_IN.read_text(encoding="utf-8"))
        converted = {}
        for k, v in pts.items():
            px, py = v["x"] * w, v["y_top"] * h
            converted[k] = {"x": (px - X0) / (X1 - X0), "y_top": (py - Y0) / (Y1 - Y0)}
        POINTS_OUT.write_text(json.dumps(converted, ensure_ascii=False, indent=2), encoding="utf-8")
        print("坐标：", json.dumps(converted, ensure_ascii=False))
    print("裁切窗口：", (X0, Y0, X1, Y1), "宽高比：", round((X1 - X0) / (Y1 - Y0), 3))


if __name__ == "__main__":
    main()
