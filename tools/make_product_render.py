# -*- coding: utf-8 -*-
"""生成产品效果示意图（透明背景 PNG）：用于成品答辩 PPT 第 3 页。

说明：这是本项目自制的“产品效果示意”，不是实物照片；等有实物或正式 3D 渲染后替换。
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/figures/product_render.png"

W, H = 2000, 1300
S = 2


def P(v):
    return int(round(v * S))


def vgrad(w, h, top, bottom):
    """纵向渐变 RGBA（top/bottom 为 RGBA 或 RGB 元组）。"""
    t = np.linspace(0.0, 1.0, h)[:, None]
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    for c in range(3):
        arr[..., c] = (top[c] * (1 - t) + bottom[c] * t).astype(np.uint8)
    arr[..., 3] = top[3] if len(top) == 4 else 255
    return Image.fromarray(arr, "RGBA")


def paste_rounded_gradient(canvas, box, radius, top, bottom):
    x0, y0, x1, y1 = [P(v) for v in box]
    w, h = x1 - x0, y1 - y0
    grad = vgrad(w, h, top, bottom)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=P(radius), fill=255)
    canvas.paste(grad, (x0, y0), mask)


def main():
    canvas = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    def rr(box, radius, fill=None, outline=None, width=1):
        d.rounded_rectangle([P(box[0]), P(box[1]), P(box[2]), P(box[3])], radius=P(radius),
                            fill=fill, outline=outline, width=P(width) if width else 1)

    def line(points, fill, width):
        pts = [(P(x), P(y)) for x, y in points]
        d.line(pts, fill=fill, width=P(width), joint="curve")
        for x, y in (pts[0], pts[-1]):
            r = P(width) // 2
            d.ellipse([x - r, y - r, x + r, y + r], fill=fill)

    # 1) 地面阴影
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.ellipse([P(300), P(1130), P(1720), P(1290)], fill=(0, 0, 0, 80))
    shadow = shadow.filter(ImageFilter.GaussianBlur(P(42)))
    canvas = Image.alpha_composite(canvas, shadow)
    d = ImageDraw.Draw(canvas)

    FRAME = (32, 49, 67, 255)
    FRAME_HI = (118, 142, 160, 255)

    # 2) 镜腿（在镜框后面）
    line([(300, 820), (152, 200)], FRAME, 54)
    line([(1700, 820), (1848, 200)], FRAME, 54)
    # 镜腿高光
    line([(288, 790), (160, 260)], (105, 130, 150, 120), 10)
    line([(1712, 790), (1840, 260)], (105, 130, 150, 120), 10)

    # 3) 右镜腿上的电池与骨传导耳机
    line([(1745, 630), (1808, 405)], (25, 122, 128, 255), 66)
    line([(1740, 612), (1800, 410)], (112, 205, 205, 95), 12)
    # 电池两端暗环
    for cx, cy in ((1743, 640), (1810, 392)):
        d.ellipse([P(cx - 38), P(cy - 38), P(cx + 38), P(cy + 38)], fill=(20, 38, 52, 255))
    # 骨传导耳机（耳前位置）
    d.ellipse([P(1815), P(150), P(1945), P(300)], fill=(26, 38, 52, 255),
              outline=(108, 132, 152, 255), width=P(7))
    d.ellipse([P(1838), P(176), P(1922), P(276)], fill=(38, 55, 73, 255),
              outline=(60, 150, 152, 220), width=P(5))
    # 骨传导点上细孔
    for i in range(6):
        ang = i * 60
        cx = 1880 + 26 * np.cos(np.deg2rad(ang))
        cy = 226 + 26 * np.sin(np.deg2rad(ang))
        d.ellipse([P(cx - 5), P(cy - 5), P(cx + 5), P(cy + 5)], fill=(140, 175, 188, 255))

    # 4) 前框
    rr((280, 760, 900, 1170), 112, fill=FRAME)
    rr((1100, 760, 1720, 1170), 112, fill=FRAME)
    rr((900, 790, 1100, 890), 38, fill=FRAME)
    # 镜框高光描边（轻微）
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rounded_rectangle([P(288), P(768), P(892), P(1162)], radius=P(106),
                         outline=(150, 174, 192, 55), width=P(7))
    od.rounded_rectangle([P(1108), P(768), P(1712), P(1162)], radius=P(106),
                         outline=(150, 174, 192, 55), width=P(7))
    canvas = Image.alpha_composite(canvas, overlay)
    d = ImageDraw.Draw(canvas)

    # 5) 镜片（玻璃渐变）
    lens_top, lens_bottom = (224, 244, 248, 244), (148, 188, 208, 244)
    paste_rounded_gradient(canvas, (342, 822, 838, 1120), 86, lens_top, lens_bottom)
    paste_rounded_gradient(canvas, (1162, 822, 1658, 1120), 86, lens_top, lens_bottom)
    # 镜片反光
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for x0, y0, x1, y1, wd, a in [
        (520, 826, 640, 1110, 64, 45), (700, 826, 770, 1110, 26, 30),
        (1340, 826, 1460, 1110, 64, 45), (1520, 826, 1590, 1110, 26, 30),
    ]:
        od.line([(P(x0), P(y0)), (P(x1), P(y1))], fill=(255, 255, 255, a), width=P(wd))
    # 镜片下缘的暗一点的内边
    od.rounded_rectangle([P(350), P(830), P(830), P(1112)], radius=P(80),
                         outline=(40, 70, 86, 70), width=P(14))
    od.rounded_rectangle([P(1170), P(830), P(1650), P(1112)], radius=P(80),
                         outline=(40, 70, 86, 70), width=P(14))
    canvas = Image.alpha_composite(canvas, overlay)
    d = ImageDraw.Draw(canvas)

    # 6) 摄像头模块（鼻梁上方）
    rr((940, 500, 1060, 800), 40, fill=(18, 31, 44, 255))
    paste_rounded_gradient(canvas, (948, 510, 1052, 790), 34,
                           (122, 143, 160, 255), (25, 39, 53, 255))
    # 镜头环
    for r, col in ((52, (10, 18, 26, 255)), (42, (61, 84, 102, 255)),
                   (32, (15, 27, 39, 255)), (22, (38, 99, 116, 255)),
                   (13, (8, 17, 26, 255))):
        d.ellipse([P(1000 - r), P(635 - r), P(1000 + r), P(635 + r)], fill=col)
    # 镜头高光
    d.ellipse([P(984), P(602), P(1002), P(620)], fill=(235, 250, 255, 255))
    d.ellipse([P(1000 - 16), P(635 - 16), P(1000 - 9), P(635 - 9)], fill=(190, 246, 250, 255))
    # 摄像头指示灯
    d.ellipse([P(1030), P(528), P(1042), P(540)], fill=(70, 218, 208, 255))
    # 摄像头边缘高光
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rounded_rectangle([P(948), P(510), P(1052), P(790)], radius=P(34),
                         outline=(190, 214, 224, 70), width=P(5))
    canvas = Image.alpha_composite(canvas, overlay)
    d = ImageDraw.Draw(canvas)

    # 缩小并保存
    out = canvas.resize((W, H), Image.LANCZOS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.save(OUT)
    print("已生成：", OUT)


if __name__ == "__main__":
    main()
