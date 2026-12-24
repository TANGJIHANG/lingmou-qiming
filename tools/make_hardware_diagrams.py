# -*- coding: utf-8 -*-
"""阶段 6：硬件布局与电气链路示意图（PIL，中文字体）。"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results/figures"
NAVY = (15, 42, 68)
TEAL = (18, 163, 163)
ORANGE = (239, 138, 23)
LIGHT = (243, 246, 249)
BLUE = (224, 238, 246)
GRAY = (207, 213, 220)
PURPLE = (122, 94, 180)
WHITE = (255, 255, 255)
DARK = (40, 48, 58)


def font(size, bold=False):
    for p in (r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
              r"C:\Windows\Fonts\simhei.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


def box(draw, b, r, fill, outline=NAVY, width=6):
    draw.rounded_rectangle(b, radius=r, fill=fill, outline=outline, width=width)


def ctext(draw, cx, cy, text, fnt, fill=DARK):
    draw.multiline_text((cx, cy), text, font=fnt, fill=fill, anchor="mm", align="center",
                        spacing=6)


def arrow(draw, p1, p2, color=NAVY, width=8, head=26):
    draw.line([p1, p2], fill=color, width=width)
    import math
    ang = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
    for da in (2.6, -2.6):
        q = (p2[0] + head * math.cos(ang + da), p2[1] + head * math.sin(ang + da))
        draw.line([p2, q], fill=color, width=width)


def make_block():
    W, H = 2400, 1250
    img = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(img)
    f_title, f_sub, f_box, f_note = font(54, True), font(34), font(36, True), font(30)
    d.text((70, 40), "硬件与电气链路草案（未验证、未选型定型）", font=f_title, fill=NAVY)
    # 上行：原型信号链
    box(d, [80, 230, 520, 450], 30, LIGHT)
    ctext(d, 300, 320, "USB 摄像头\n720p / UVC", f_box)
    box(d, [700, 230, 1280, 450], 30, LIGHT)
    ctext(d, 990, 320, "手机 / 笔记本（现有）\n运行算法与语音状态机", f_box)
    box(d, [1400, 230, 1840, 450], 30, LIGHT)
    ctext(d, 1620, 320, "骨传导耳机 / 手机扬声器\n音频输出", f_box)
    arrow(d, (520, 320), (700, 320))
    d.text((610, 270), "USB D+/D-", font=f_sub, fill=TEAL, anchor="mm")
    arrow(d, (1280, 320), (1400, 320))
    d.text((1340, 270), "音频", font=f_sub, fill=TEAL, anchor="mm")

    # 下行：供电链
    box(d, [80, 620, 520, 840], 30, LIGHT)
    ctext(d, 300, 710, "USB-C 5V\n原型：由主机 USB 供电", f_box)
    box(d, [700, 620, 1160, 840], 30, BLUE)
    ctext(d, 930, 710, "锂电池 3.7V + 保护板\n整机选配", f_box)
    box(d, [1340, 620, 1800, 840], 30, BLUE)
    ctext(d, 1570, 710, "充电 / 升压 5V 小板\n整机选配", f_box)
    arrow(d, (520, 730), (700, 730))
    arrow(d, (1160, 730), (1340, 730))
    # 供电到摄像头的虚线
    for x in range(1800, 2060, 40):
        d.line([(x, 700), (x + 20, 700)], fill=ORANGE, width=7)
    d.line([(2060, 700), (2060, 470)], fill=ORANGE, width=7)
    d.line([(2060, 470), (520, 470)], fill=ORANGE, width=7)
    d.line([(520, 470), (520, 450)], fill=ORANGE, width=7)
    d.text((1290, 525), "USB VBUS（整机：电池经升压给摄像头供电）", font=f_sub, fill=ORANGE, anchor="mm")

    # 选配交互
    box(d, [1900, 230, 2320, 450], 30, WHITE, outline=TEAL, width=5)
    ctext(d, 2110, 330, "按键 / 振动马达\n（选配，接口待定）", font(32, True))
    d.text((70, 930),
           "原型阶段不自研 PCB：摄像头 UVC 直连主机，音频用手机/耳机；电池与骨传导为整机目标。\n"
           "整机若自带电池，需电源/接口小板给摄像头供电与充电；数据仍回传主机。\n"
           "若改为嵌入式计算模块，800 元成本口径需重新核算（本阶段不纳入）。",
           font=f_note, fill=DARK, spacing=14)
    out = FIG / "hardware_block_diagram.png"
    img.save(out)
    print("图：", out)


def make_layout():
    W, H = 2400, 1450
    img = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(img)
    f_title, f_lab, f_small = font(44, True), font(32), font(28)
    d.text((70, 30), "灵眸启明 · 眼镜硬件布局示意（顶视，未按比例，未验证）", font=f_title, fill=NAVY)

    fw = 12  # frame width
    # 镜片
    box(d, [360, 680, 1040, 1020], 80, BLUE, width=fw)
    box(d, [1360, 680, 2040, 1020], 80, BLUE, width=fw)
    # 鼻梁
    box(d, [1040, 780, 1360, 860], 30, NAVY, width=4)
    # 镜腿（从外侧向上后方）
    d.line([(360, 760), (210, 220)], fill=NAVY, width=46)
    d.line([(2040, 760), (2190, 220)], fill=NAVY, width=46)
    # 摄像头
    box(d, [1120, 590, 1280, 770], 26, TEAL, outline=NAVY, width=5)
    d.ellipse([1160, 610, 1240, 690], fill=(20, 30, 40), outline=WHITE, width=5)
    d.ellipse([1180, 630, 1220, 670], fill=(90, 140, 170))
    # 镜腿上的部件
    box(d, [2000, 600, 2080, 680], 14, ORANGE, width=4)      # 按键
    box(d, [2050, 350, 2160, 470], 18, GRAY, width=4)        # 电源/接口小板
    box(d, [2190, 140, 2310, 290], 26, ORANGE, width=4)      # 电池（耳后）
    d.ellipse([2080, 60, 2210, 140], fill=PURPLE)             # 骨传导
    # 左镜腿振动马达
    box(d, [150, 330, 240, 400], 14, GRAY, width=4)

    # 标签与引线
    def label(xy, text, target, color=DARK, fnt=f_lab):
        d.multiline_text(xy, text, font=fnt, fill=color, spacing=6,
                         align="left", anchor="la")
        # 引线到目标
        # 从文字块右下角附近到目标
        bbox = d.multiline_textbbox(xy, text, font=fnt, spacing=6, align="left", anchor="la")
        start = ((bbox[0] + bbox[2]) / 2, bbox[3] + 6)
        d.line([start, target], fill=color, width=3)
        d.ellipse([target[0] - 6, target[1] - 6, target[0] + 6, target[1] + 6], fill=color)

    label((70, 470), "USB 摄像头\n（鼻梁上方，朝向正前）", (1120, 640), fnt=font(29))
    label((370, 300), "镜腿走线：USB 线 → 主机", (900, 760), color=TEAL)
    label((1680, 560), "按键\n（右镜腿前段）", (2040, 640), fnt=font(29))
    label((1560, 340), "电源/接口小板\n（整机选配）", (2100, 410))
    label((1480, 170), "电池（整机选配）", (2260, 200))
    label((1480, 45), "骨传导耳机\n（整机选配，耳前/颞部）", (2140, 100))
    label((60, 170), "振动马达\n（选配）", (195, 365))

    # 主机
    box(d, [1740, 1130, 2320, 1350], 34, LIGHT, outline=NAVY, width=6)
    ctext(d, 2030, 1240, "手机 / 笔记本（现有）\n运行算法与语音", font(34, True))
    # 虚线：摄像头 -> 主机
    import math
    pts = [(1230, 770), (1230, 1070), (1740, 1220)]
    for i in range(len(pts) - 1):
        x1, y1 = pts[i]
        x2, y2 = pts[i + 1]
        dist = math.hypot(x2 - x1, y2 - y1)
        n = int(dist // 30)
        for k in range(n):
            t1, t2 = k / n, min(1.0, (k + 0.6) / n)
            d.line([(x1 + (x2 - x1) * t1, y1 + (y2 - y1) * t1),
                    (x1 + (x2 - x1) * t2, y1 + (y2 - y1) * t2)], fill=TEAL, width=6)
    d.text((1350, 1120), "USB", font=f_small, fill=TEAL)

    d.text((70, 1330),
           "原型：USB 摄像头 + 简易镜架 + 现有手机/笔记本；电池/骨传导/振动为整机目标，尚未采购、称重与实测。\n"
           "摄像头视角与视线存在偏移，需在标定阶段量化；线缆应力与配重是佩戴风险。",
           font=f_small, fill=DARK, spacing=10)
    out = FIG / "hardware_layout.png"
    img.save(out)
    print("图：", out)


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    make_block()
    make_layout()
