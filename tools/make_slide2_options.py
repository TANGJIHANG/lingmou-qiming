# -*- coding: utf-8 -*-
"""第二页（问题页）的三个改版方案，供挑选；浅色/深色主题各一份。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import make_ppt_two_versions as base  # noqa: E402

OUT = ROOT / "results/ppt"
REF_CORRIDOR = ROOT / "data/curated/places365/c_corridor/106_000.jpg"


def ft(s, theme):
    base.footer(s, theme, 2, total=13)


def option_a(prs, theme):
    s = base.blank_slide(prs, theme)
    base.header(s, theme, "方案 A · 故事版", "导航说“到了”，可门在哪一扇？")
    base.write(s, 0.7, 1.62, 7.5, 0.55, ["“您已到达目的地附近。”"], theme, size=26,
               color=theme.muted, space_after=0)
    base.write(s, 0.7, 2.22, 7.5, 0.8, ["可门在哪一扇？"], theme, size=40,
               color=theme.text, bold=True, space_after=0)
    base.write(s, 0.7, 3.35, 7.6, 1.5, [
        "跟着导航走到商场，手机说“到了”。",
        "面前三扇门：招牌都差不多，人一挡就看不清。",
        "想找人问？身边不一定有人。",
    ], theme, size=17, color=theme.muted, spacing=1.35, space_after=8, bullet=False)
    base.rect(s, 0.7, 5.25, 0.55, 0.05, theme.accent)
    base.write(s, 0.7, 5.42, 7.6, 0.4, ["视力障碍者超过 1700 万（作品申报书数据）"], theme,
               size=12.5, color=theme.text, bold=True, space_after=0)
    base.card_pic(s, REF_CORRIDOR, 8.85, 1.5, 3.3, theme, pad=0.10)
    base.write(s, 8.85, 6.58, 3.5, 0.3, ["场景示意：Places365 数据集（研究用途）"], theme,
               size=8.5, color=theme.footer, space_after=0)
    ft(s, theme)


def option_b(prs, theme):
    s = base.blank_slide(prs, theme)
    base.header(s, theme, "方案 B · 对比表", "现有方案各差一段，差在最后几米")
    base.rect(s, 0.7, 1.55, 3.15, 1.55, theme.panel, shape=base.MSO_SHAPE.ROUNDED_RECTANGLE)
    base.write(s, 0.85, 1.68, 2.85, 0.65, ["1700 万+"], theme, size=29, color=theme.accent2,
               bold=True, align=base.PP_ALIGN.CENTER, space_after=0)
    base.write(s, 0.85, 2.33, 2.85, 0.5, ["视力障碍者（作品申报书数据）"], theme, size=9.5,
               color=theme.muted, align=base.PP_ALIGN.CENTER, space_after=0)
    base.write(s, 0.7, 3.32, 3.15, 0.45, ["导航到楼前就结束"], theme, size=16.5, color=theme.text,
               bold=True, space_after=0)
    base.write(s, 0.7, 3.82, 3.15, 1.4,
               ["最后几米还得自己找：是哪扇门、在左还是在右、还差几米。"], theme,
               size=13, color=theme.muted, space_after=0)
    base.write(s, 0.7, 5.25, 3.15, 0.8, ["本作品补的就是这一段。"], theme, size=13.5,
               color=theme.accent, bold=True, space_after=0)
    # 方案对比表
    rows = [
        ["方案类型", "能做什么", "卡在哪"],
        ["场景描述类（Ray-Ban × Meta 等）", "把眼前的场景说出来", "不指具体门；没有距离与到达判定"],
        ["障碍报警类（lumen 等）", "提示前方有障碍", "不是目标寻的；没有到达判定"],
        ["云端 / 人工类（Be My Eyes 等）", "理解能力强", "弱网 / 地下空间不可靠；依赖人工"],
        ["信标 / 建图类（UWB、视觉 SLAM）", "定位精度高", "要改环境、预先建图、长期维护"],
        ["本作品", "一张照片定位门脸；报方位与距离；门控防误报", "只做最后几米，与导航、盲杖互补"],
    ]
    tb = base.table(s, 4.15, 1.55, 8.45, 4.65, rows, theme,
                    col_widths=[2.35, 2.75, 3.0], font_size=11)
    # 最后一行（本作品）高亮
    for ci in range(3):
        cell = tb.cell(5, ci)
        cell.fill.solid()
        cell.fill.fore_color.rgb = theme.accent
        for p in cell.text_frame.paragraphs:
            for r in p.runs:
                r.font.color.rgb = theme.on_accent
                r.font.bold = True
    ft(s, theme)


def option_c(prs, theme):
    s = base.blank_slide(prs, theme)
    base.header(s, theme, "方案 C · 缺口图示", "地图停在楼门口，找门还得靠自己")
    # 旅程节点
    base.rect(s, 0.8, 1.95, 2.5, 1.0, theme.table_header, shape=base.MSO_SHAPE.ROUNDED_RECTANGLE)
    base.write(s, 0.8, 2.08, 2.5, 0.3, ["导航终点"], theme, size=11, color=base.WHITE,
               align=base.PP_ALIGN.CENTER, space_after=0)
    base.write(s, 0.8, 2.38, 2.5, 0.4, ["楼门口"], theme, size=19, color=base.WHITE,
               bold=True, align=base.PP_ALIGN.CENTER, space_after=0)
    base.rect(s, 3.35, 2.3, 0.45, 0.3, theme.accent2, shape=base.MSO_SHAPE.RIGHT_ARROW)
    base.rect(s, 3.9, 1.75, 5.5, 1.4, theme.panel, line=theme.accent2,
              shape=base.MSO_SHAPE.ROUNDED_RECTANGLE, line_width=1.5)
    base.write(s, 4.05, 1.9, 5.2, 0.3, ["最后几米"], theme, size=11, color=theme.accent2,
               bold=True, align=base.PP_ALIGN.CENTER, space_after=0)
    base.write(s, 4.05, 2.25, 5.2, 0.6, ["哪扇门？在左还是在右？还差几米？"], theme,
               size=17, color=theme.text, bold=True, align=base.PP_ALIGN.CENTER, space_after=0)
    base.rect(s, 9.5, 2.3, 0.45, 0.3, theme.accent, shape=base.MSO_SHAPE.RIGHT_ARROW)
    base.rect(s, 10.05, 1.95, 2.45, 1.0, theme.accent, shape=base.MSO_SHAPE.ROUNDED_RECTANGLE)
    base.write(s, 10.05, 2.08, 2.45, 0.3, ["我们要去的"], theme, size=11, color=theme.on_accent,
               align=base.PP_ALIGN.CENTER, space_after=0)
    base.write(s, 10.05, 2.38, 2.45, 0.4, ["目标门口"], theme, size=19, color=theme.on_accent,
               bold=True, align=base.PP_ALIGN.CENTER, space_after=0)
    # 缺口下的三个痛点
    for i, txt in enumerate(["门面相似", "招牌纹理弱", "人流遮挡"]):
        x = 4.0 + i * 1.75
        base.rect(s, x, 3.35, 1.6, 0.4, theme.bg, line=theme.line,
                  shape=base.MSO_SHAPE.ROUNDED_RECTANGLE)
        base.write(s, x, 3.43, 1.6, 0.25, [txt], theme, size=10.5, color=theme.muted,
                   align=base.PP_ALIGN.CENTER, space_after=0)
    # 下方说明 + 数字
    base.bullets(s, 0.8, 4.25, 7.4, 1.8, [
        [("现有设备各差一段。", True), (" 描述类只报眼前有什么；报警类只报“有障碍”；云端方案怕没网；信标和建图方案要改环境。", False)],
    ], theme, size=14.5, gap=10, lead_color=theme.text)
    base.write(s, 9.15, 4.1, 3.2, 0.7, ["1700 万+"], theme, size=32, color=theme.accent2,
               bold=True, align=base.PP_ALIGN.CENTER, space_after=0)
    base.write(s, 9.15, 4.85, 3.2, 0.5, ["视力障碍者（作品申报书数据）"], theme, size=10,
               color=theme.muted, align=base.PP_ALIGN.CENTER, space_after=0)
    base.write(s, 0.8, 5.95, 11.7, 0.45,
               ["地图停在楼门口；本作品接上从楼门口到门口的这一段。"],
               theme, size=15, color=theme.text, bold=True, space_after=0)
    ft(s, theme)


def build(theme, out_path):
    prs = base.Presentation()
    prs.slide_width = base.Inches(13.333)
    prs.slide_height = base.Inches(7.5)
    option_a(prs, theme)
    option_b(prs, theme)
    option_c(prs, theme)
    prs.save(out_path)
    print("已生成：", out_path)


if __name__ == "__main__":
    build(base.LIGHT, OUT / "slide2_options_light.pptx")
    build(base.DARK, OUT / "slide2_options_dark.pptx")
