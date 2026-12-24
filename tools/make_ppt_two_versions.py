# -*- coding: utf-8 -*-
"""生成两版答辩 PPT：浅色简约版 / 深色投影版。

内容完全相同，只是视觉主题不同；硬件照片位置留空（虚线占位框），等实物到位后再补。
输出：
  results/ppt/lingmou_defense_v1_light.pptx
  results/ppt/lingmou_defense_v2_dark.pptx
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.dml import MSO_LINE
from pptx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results/figures"
DEMO = ROOT / "results/demo"
OUT = ROOT / "results/ppt"
OUT.mkdir(parents=True, exist_ok=True)

FONT = "Microsoft YaHei"
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


@dataclass
class Theme:
    name: str
    bg: RGBColor
    panel: RGBColor
    text: RGBColor
    muted: RGBColor
    accent: RGBColor
    accent2: RGBColor
    line: RGBColor
    table_header: RGBColor
    table_row: RGBColor
    table_alt: RGBColor
    placeholder_fill: RGBColor
    placeholder_line: RGBColor
    footer: RGBColor
    on_accent: RGBColor
    card_bg: RGBColor
    card_line: RGBColor


LIGHT = Theme(
    name="light",
    bg=RGBColor(0xFF, 0xFF, 0xFF),
    panel=RGBColor(0xF4, 0xF7, 0xF9),
    text=RGBColor(0x14, 0x29, 0x3D),
    muted=RGBColor(0x53, 0x64, 0x73),
    accent=RGBColor(0x0E, 0x8F, 0x8F),
    accent2=RGBColor(0xC2, 0x6A, 0x00),
    line=RGBColor(0xD9, 0xE1, 0xE7),
    table_header=RGBColor(0x14, 0x29, 0x3D),
    table_row=RGBColor(0xFF, 0xFF, 0xFF),
    table_alt=RGBColor(0xF4, 0xF7, 0xF9),
    placeholder_fill=RGBColor(0xF4, 0xF6, 0xF8),
    placeholder_line=RGBColor(0x9D, 0xAC, 0xB8),
    footer=RGBColor(0x8A, 0x97, 0xA3),
    on_accent=RGBColor(0xFF, 0xFF, 0xFF),
    card_bg=RGBColor(0xFF, 0xFF, 0xFF),
    card_line=RGBColor(0xD9, 0xE1, 0xE7),
)

DARK = Theme(
    name="dark",
    bg=RGBColor(0x0D, 0x1B, 0x2A),
    panel=RGBColor(0x15, 0x29, 0x3D),
    text=RGBColor(0xF2, 0xF7, 0xFB),
    muted=RGBColor(0xA7, 0xB9, 0xC9),
    accent=RGBColor(0x2F, 0xD3, 0xC8),
    accent2=RGBColor(0xFF, 0xB4, 0x54),
    line=RGBColor(0x27, 0x43, 0x5A),
    table_header=RGBColor(0x1E, 0x3A, 0x52),
    table_row=RGBColor(0x12, 0x25, 0x37),
    table_alt=RGBColor(0x16, 0x2C, 0x40),
    placeholder_fill=RGBColor(0x11, 0x24, 0x36),
    placeholder_line=RGBColor(0x4C, 0x6A, 0x84),
    footer=RGBColor(0x7C, 0x93, 0xA6),
    on_accent=RGBColor(0x0D, 0x1B, 0x2A),
    card_bg=RGBColor(0xFF, 0xFF, 0xFF),
    card_line=None,
)

TOTAL = 11


# ------------------------------------------------------------------ 基础绘制
def blank_slide(prs, theme):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = theme.bg
    return slide


def rect(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE,
         line_width=1.0, dash=False):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(line_width)
        if dash:
            shp.line.dash_style = MSO_LINE.DASH
    try:
        shp.shadow.inherit = False
    except Exception:
        pass
    # 去掉主题样式引用，避免默认阴影/字体样式干扰（填充和描边已显式设置）
    style = shp._element.find(qn("p:style"))
    if style is not None:
        shp._element.remove(style)
    return shp


def write(slide, x, y, w, h, paras, theme, size=14, color=None, bold=False,
          align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.16, space_after=6,
          bullet=False, hanging=0.17):
    """paras: 字符串列表，或 run 列表（每项为 [(text,bold), ...]）。"""
    color = color or theme.text
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    first = True
    for item in paras:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = align
        p.line_spacing = spacing
        p.space_after = Pt(space_after)
        if bullet:
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(int(Inches(hanging))))
            pPr.set("indent", str(-int(Inches(hanging))))
            r = p.add_run()
            r.text = "•  "
            r.font.size = Pt(size)
            r.font.name = FONT
            r.font.color.rgb = theme.accent
        if isinstance(item, str):
            runs = [(item, bold, color, size)]
        else:
            runs = []
            for seg in item:
                if len(seg) == 2:
                    runs.append((seg[0], seg[1], color, size))
                elif len(seg) == 3:
                    runs.append((seg[0], seg[1], seg[2], size))
                else:
                    runs.append((seg[0], seg[1], seg[2], seg[3]))
        for seg in runs:
            t, b, c, s = seg
            r = p.add_run()
            r.text = t
            r.font.size = Pt(s)
            r.font.bold = b
            r.font.name = FONT
            r.font.color.rgb = c
    return tb


def bullets(slide, x, y, w, h, items, theme, size=14, color=None, lead_color=None,
            gap=10, spacing=1.16, hanging=0.17):
    out = []
    for item in items:
        if isinstance(item, str):
            out.append(item)
        else:
            segs = []
            for i, seg in enumerate(item):
                t, b = seg
                if i == 0 and BOLD_LEAD_DEFAULT:
                    segs.append((t, b, lead_color or theme.text))
                else:
                    segs.append((t, b, color or theme.muted))
            out.append(segs)
    return write(slide, x, y, w, h, out, theme, size=size, color=color or theme.muted,
                 bullet=True, space_after=gap, spacing=spacing, hanging=hanging)


BOLD_LEAD_DEFAULT = True


def header(slide, theme, kicker, title):
    write(slide, 0.7, 0.36, 11.8, 0.3, [kicker], theme, size=11, color=theme.accent,
          bold=True, space_after=0)
    write(slide, 0.7, 0.66, 11.95, 0.65, [title], theme, size=26, color=theme.text,
          bold=True, space_after=0, spacing=1.0)
    rect(slide, 0.7, 1.34, 11.93, 0.012, theme.line)


def footer(slide, theme, page, total=TOTAL):
    write(slide, 0.7, 7.14, 6.0, 0.22, ["灵眸启明 · 2027 挑战杯校内遴选答辩"], theme,
          size=9, color=theme.footer, space_after=0)
    write(slide, 11.9, 7.14, 0.75, 0.22, [f"{page:02d} / {total:02d}"], theme,
          size=9, color=theme.footer, align=PP_ALIGN.RIGHT, space_after=0)


def pill(slide, x, y, w, h, text, theme, fill=None, text_color=None, size=11):
    fill = fill or theme.accent
    tc = text_color or theme.on_accent
    shp = rect(slide, x, y, w, h, fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    tf = shp.text_frame
    tf.margin_left = tf.margin_right = Inches(0.06)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.name = FONT
    r.font.color.rgb = tc


def pic(slide, path, x, y, w, h=None):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    if h is None:
        with Image.open(path) as im:
            ww, hh = im.size
        h = w * hh / ww
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))


def card_pic(slide, path, x, y, w, theme, pad=0.12, caption=None, cap_size=10):
    with Image.open(path) as im:
        iw, ih = im.size
    inner_w = w - 2 * pad
    inner_h = inner_w * ih / iw
    card_h = inner_h + 2 * pad
    rect(slide, x, y, w, card_h, theme.card_bg, line=theme.card_line,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_width=0.75)
    pic(slide, path, x + pad, y + pad, inner_w, inner_h)
    if caption:
        write(slide, x, y + card_h + 0.05, w, 0.4, [caption], theme, size=cap_size,
              color=theme.muted, space_after=0)
    return card_h


def table(slide, x, y, w, h, rows, theme, col_widths=None, font_size=12.5,
          header_fill=None):
    nrows, ncols = len(rows), len(rows[0])
    gt = slide.shapes.add_table(nrows, ncols, Inches(x), Inches(y), Inches(w), Inches(h))
    tb = gt.table
    if col_widths:
        total = sum(col_widths)
        for i, cw in enumerate(col_widths):
            tb.columns[i].width = Inches(w * cw / total)
    for ri in range(nrows):
        tb.rows[ri].height = Inches(h / nrows)
        for ci, val in enumerate(rows[ri]):
            cell = tb.cell(ri, ci)
            cell.text = ""
            cell.margin_left = Inches(0.07)
            cell.margin_right = Inches(0.04)
            cell.margin_top = Inches(0.02)
            cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if ri == 0:
                cell.fill.fore_color.rgb = header_fill or theme.table_header
            else:
                cell.fill.fore_color.rgb = theme.table_row if ri % 2 else theme.table_alt
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if ci > 0 else PP_ALIGN.LEFT
            r = p.add_run()
            r.text = str(val)
            r.font.size = Pt(font_size)
            r.font.name = FONT
            r.font.bold = (ri == 0)
            r.font.color.rgb = WHITE if ri == 0 else theme.text
    return tb


def placeholder(slide, x, y, w, h, theme, title, sub=None):
    rect(slide, x, y, w, h, theme.placeholder_fill, line=theme.placeholder_line,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_width=1.3, dash=True)
    lines = [(title, 16, True, theme.muted)]
    if sub:
        lines.append((sub, 11, False, theme.muted))
    # 垂直居中两段
    total_h = 0.42 + (0.3 if sub else 0)
    yy = y + (h - total_h) / 2
    write(slide, x + 0.2, yy, w - 0.4, 0.45, [title], theme, size=16,
          color=theme.muted, bold=True, align=PP_ALIGN.CENTER, space_after=2)
    if sub:
        write(slide, x + 0.2, yy + 0.44, w - 0.4, 0.35, [sub], theme, size=11,
              color=theme.muted, align=PP_ALIGN.CENTER, space_after=0)


# ------------------------------------------------------------------ 各页
def slide_cover(prs, theme):
    s = blank_slide(prs, theme)
    rect(s, 0.9, 1.55, 1.05, 0.06, theme.accent)
    write(s, 0.9, 1.85, 11.5, 1.05, ["灵眸启明"], theme, size=54, color=theme.text,
          bold=True, spacing=1.0, space_after=0)
    write(s, 0.9, 2.98, 11.5, 0.6, ["“最后一米”智能导盲眼镜"], theme, size=26,
          color=theme.text, space_after=0)
    write(s, 0.9, 4.02, 11.7, 0.4, ["2027 年“挑战杯”首都大学生课外学术科技作品竞赛 · 校内遴选答辩"],
          theme, size=13, color=theme.muted, space_after=0)
    write(s, 0.9, 4.46, 11.7, 0.4, ["北京邮电大学 · 灵眸启明团队 · 2026 年 12 月"],
          theme, size=13, color=theme.muted, space_after=0)
    pill(s, 0.9, 5.5, 3.075, 0.42, "当前阶段：PC 端原型 / 离线验证", theme, size=11)
    footer(s, theme, 1)


def slide_problem(prs, theme):
    s = blank_slide(prs, theme)
    header(s, theme, "问题", "导航到目的地附近，还差最后几米")
    bullets(s, 0.7, 1.55, 7.15, 4.6, [
        [("地图只到楼前。", True), (" 地图软件能带人到商场、医院、地铁站，但进去之后是哪扇门、在左还是在右、还差几米，它不管。", False)],
        [("门面太像。", True), (" 招牌小、纹理弱，人流一挡，人眼也得找一会儿。", False)],
        [("现有设备各差一段。", True), (" 有的只描述眼前有什么，有的只报“前面有障碍”；云端方案怕没网，信标或建图方案又得改环境。", False)],
    ], theme, size=14.5, gap=16, lead_color=theme.text)
    # 数字面板
    rect(s, 8.15, 1.55, 4.4, 1.62, theme.panel, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    write(s, 8.35, 1.7, 4.0, 0.7, ["1700 万+"], theme, size=30, color=theme.accent2,
          bold=True, align=PP_ALIGN.CENTER, space_after=0)
    write(s, 8.35, 2.38, 4.0, 0.55, ["视力障碍者（申报书初稿口径，正式提交前补来源）"], theme,
          size=10, color=theme.muted, align=PP_ALIGN.CENTER, space_after=0)
    # 缺口的流程
    rect(s, 8.15, 3.35, 4.4, 2.82, theme.panel, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    write(s, 8.42, 3.46, 3.85, 0.3, ["还差的这一段"], theme, size=11, color=theme.accent,
          bold=True, space_after=0)
    for yy, txt, tc, ol in [
        (3.86, "导航到目的地附近", theme.muted, theme.line),
        (4.68, "哪扇门？在左还是在右？还差几米？", theme.text, theme.accent),
        (5.5, "现在只能靠问人，或者来回找", theme.muted, theme.line),
    ]:
        rect(s, 8.45, yy, 3.8, 0.5, theme.bg, line=ol, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
             line_width=1.0)
        write(s, 8.55, yy + 0.11, 3.6, 0.34, [txt], theme, size=11.5, color=tc,
              bold=(tc == theme.text), align=PP_ALIGN.CENTER, space_after=0)
    for yy in (4.38, 5.2):
        write(s, 9.9, yy, 0.9, 0.28, ["↓"], theme, size=14, color=theme.accent,
              align=PP_ALIGN.CENTER, space_after=0)
    footer(s, theme, 2)


def slide_work(prs, theme):
    s = blank_slide(prs, theme)
    header(s, theme, "作品", "一张门脸照片，一个摄像头，一句方位提示")
    bullets(s, 0.7, 1.55, 7.4, 4.8, [
        [("做法。", True), (" 先存一张目标门脸的照片。之后摄像头看到相似的门面，就把它框出来，算出在左还是在右、大约几米。", False)],
        [("怎么说。", True), (" 只在方向或距离变化明显时出声，比如“目标在你右前方，约 3 米”；进到 2 米内说“已到达”。", False)],
        [("边界。", True), (" 不联网、不改造环境、不建图；也不做避障、室内地图和楼层规划，这些留给盲杖、导盲犬和导航软件。", False)],
        [("现在。", True), (" PC 端能跑；眼镜整机还没做。", False)],
    ], theme, size=14.3, gap=15, lead_color=theme.text)
    # 图片卡
    card_pic(s, DEMO / "demo_frame_guiding.png", 8.55, 1.5, 3.65, theme, pad=0.10,
             caption="PC 端 HUD 截图（合成画面，离线）", cap_size=10)
    footer(s, theme, 3)


def slide_pipeline(prs, theme):
    s = blank_slide(prs, theme)
    header(s, theme, "怎么做", "识别、定位，再判断这次能不能信")
    card_pic(s, FIG / "pipeline_diagram.png", 0.7, 1.45, 11.93, theme, pad=0.12)
    bullets(s, 0.7, 4.95, 5.85, 1.9, [
        [("定位。", True), (" 用 ORB/SIFT 做特征匹配，找到对应点后用单应性把参照图里的目标框画到当前画面。", False)],
        [("方位和距离。", True), (" 方位看框在画面里的左右位置；距离用框宽占画面的比例反推。", False)],
    ], theme, size=13.2, gap=9, lead_color=theme.text)
    bullets(s, 6.78, 4.95, 5.85, 1.9, [
        [("门控。", True), (" 匹配内点数过阈值，并且连续 3 帧方位一致，才说“确定”；否则说“我不确定”。", False)],
        [("引导。", True), (" 只在方位或距离变化明显时播报；目标丢了提示左右慢转；近到 2 米提示到达。", False)],
    ], theme, size=13.2, gap=9, lead_color=theme.text)
    footer(s, theme, 4)


def slide_match(prs, theme):
    s = blank_slide(prs, theme)
    header(s, theme, "离线测试 1", "匹配会不会认错门：880 对图片的测试")
    table(s, 0.7, 1.55, 5.75, 2.75, [
        ["项目", "ORB", "SIFT"],
        ["阈值", "47", "31"],
        ["test 正样本认对", "249 / 250", "249 / 250"],
        ["test 负样本误报", "0 / 190", "1 / 190"],
        ["test AUC", "1.000", "0.9999"],
        ["匹配耗时（中位）", "6.4 ms / 对", "48.5 ms / 对"],
    ], theme, col_widths=[2.3, 1.5, 1.5], font_size=12.5)
    write(s, 0.7, 4.52, 5.7, 0.3, ["测试集怎么来的"], theme, size=12, color=theme.accent,
          bold=True, space_after=0)
    write(s, 0.7, 4.82, 5.7, 0.95,
          ["500 对正样本：同一张图做透视、缩放、亮度和模糊；300 对同类不同店；80 对不同类。一半数据调阈值，另一半只报告结果。"],
          theme, size=11.5, color=theme.muted, space_after=0)
    write(s, 0.7, 5.85, 5.7, 0.8,
          ["正样本是同一张图改出来的，比真实换时间、换视角的两张照片容易，所以这些数字偏乐观。"],
          theme, size=11.5, color=theme.accent2, bold=True, space_after=0)
    ch = card_pic(s, FIG / "baseline_score_hist.png", 6.85, 1.5, 5.4, theme, pad=0.12,
                  caption="test 集内点数分布（阈值 47）", cap_size=10)
    write(s, 6.85, 5.38, 5.45, 0.8,
          ["匹配分用的是 RANSAC 单应性的内点数；图像最长边缩到 512 px 再提特征。"],
          theme, size=11.5, color=theme.muted, space_after=0)
    footer(s, theme, 5)


def slide_distance(prs, theme):
    s = blank_slide(prs, theme)
    header(s, theme, "离线测试 2", "距离能不能测：按比例缩放的标定实验")
    card_pic(s, FIG / "distance_calibration.png", 0.7, 1.5, 4.9, theme, pad=0.12,
             caption="同一张图按 2–8 m 比例缩小后的估计结果", cap_size=10)
    bullets(s, 5.85, 1.55, 6.75, 4.9, [
        [("做法。", True), (" 20 张门脸图，固定参照距离 2 m；按 2.0–8.0 m 的比例缩放，测宽度比例公式的误差。", False)],
        [("结果。", True), (" 2–6 m 每一档 20 张都能测到：平均误差 0.009 m，中位相对误差 0.13%。8 m 时每个条件只有 5/20 达标——目标太小、特征点不够，不是公式错了。", False)],
        [("注意。", True), (" 这是按比例缩放的图，不是实拍；换真实摄像头要重新标定。现在的“目标”也是整张参考图，不是单独的门框。", False)],
    ], theme, size=14, gap=16, lead_color=theme.text)
    footer(s, theme, 6)


def slide_sequence(prs, theme):
    s = blank_slide(prs, theme)
    header(s, theme, "离线测试 3", "连续画面里会不会乱指路")
    card_pic(s, FIG / "phase3_state_timeline.png", 1.45, 1.4, 10.4, theme, pad=0.12)
    bullets(s, 0.7, 5.62, 5.85, 1.3, [
        [("4 段合成画面：", True), ("走近；只有别家店；丢失后找回；引导中换成别家店。", False)],
        [("结果：", True), ("走近、找回、换店后找回都到了“已到达”；只有别家店的那段，全程没有方向提示。", False)],
    ], theme, size=12.2, gap=6, lead_color=theme.text)
    bullets(s, 6.78, 5.62, 5.85, 1.3, [
        [("0 次。", True), (" 179 帧里，目标不在场时系统给出引导或到达的次数。", False)],
        [("每帧计算：", True), ("中位 25 ms，p95 36 ms（CPU，640 px，不含采集和语音播报）。", False)],
    ], theme, size=12.2, gap=6, lead_color=theme.text)
    footer(s, theme, 7)


def slide_demo(prs, theme):
    s = blank_slide(prs, theme)
    header(s, theme, "演示", "现在只用一台电脑，能跑到什么程度")
    card_pic(s, DEMO / "demo_frame_guiding.png", 0.75, 1.5, 3.45, theme, pad=0.10,
             caption="PC 端 HUD 截图（合成画面）", cap_size=10)
    bullets(s, 4.75, 1.55, 7.85, 4.8, [
        [("输入。", True), (" 一张参考照片（可自选），再加图片、视频或笔记本摄像头。", False)],
        [("界面。", True), (" 目标框、匹配内点数、方位、距离和状态叠在画面上；语音用 Windows 自带 TTS。", False)],
        [("素材。", True), (" 仓库里有 4 段 HUD 视频，一段 22 秒的合成语音旁白（approach_narrated.mp4）。", False)],
        [("还没做的。", True), (" 没录实拍；摄像头和镜架到位后再录。", False)],
    ], theme, size=14.3, gap=16, lead_color=theme.text)
    footer(s, theme, 8)


def slide_hardware(prs, theme):
    s = blank_slide(prs, theme)
    header(s, theme, "硬件", "硬件方案和预算先写在这，实物照片之后再补")
    placeholder(s, 0.7, 1.55, 4.65, 3.55, theme, "硬件照片 待补",
                "整机 / 佩戴 / 内部接线，样机装好后替换")
    write(s, 0.7, 5.3, 4.65, 0.5, ["原型：USB 摄像头 + 简易镜架 + 现有手机或笔记本。"],
          theme, size=11.5, color=theme.muted, space_after=0)
    bullets(s, 5.85, 1.55, 6.8, 4.9, [
        [("原型（现在能做的）：", True), (" USB 摄像头 + 简易镜架/支架 + 现有手机或笔记本；物料估算 125–250 元，目标 ≤300 元。", False)],
        [("整机小批量（下一步）：", True), (" 再加电池、电源小板和骨传导耳机，沿用申报书口径复用手机/笔记本；估算 315–620 元，目标 ≤800 元。", False)],
        [("原型阶段不画 PCB；", True), ("整机若要自带电池，再做电源/接口小板。", False)],
        [("价格还没询、重量没称、功耗没测。", True)],
    ], theme, size=13.4, gap=15, lead_color=theme.text)
    footer(s, theme, 9)


def slide_limits(prs, theme):
    s = blank_slide(prs, theme)
    header(s, theme, "边界", "还没做到的，先说清楚")
    rect(s, 0.7, 1.45, 5.85, 4.65, theme.panel, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(s, 6.78, 1.45, 5.85, 4.65, theme.panel, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    write(s, 0.98, 1.62, 5.3, 0.4, ["已经做的"], theme, size=15, color=theme.accent,
          bold=True, space_after=0)
    bullets(s, 0.98, 2.1, 5.3, 3.8, [
        "880 对配对测试；4 段合成序列；PC 端 HUD 和语音状态机。",
        "匹配、门控、方位、距离的代码都能重跑。",
        "4 段 HUD 视频、一段 22 秒合成旁白、答辩 PPT 与报告。",
        "用到的开源数据、模型和许可都写进了文档。",
    ], theme, size=13, gap=12)
    write(s, 7.06, 1.62, 5.3, 0.4, ["还没做的"], theme, size=15, color=theme.accent2,
          bold=True, space_after=0)
    bullets(s, 7.06, 2.1, 5.3, 3.8, [
        "真摄像头下的阈值、方位、距离和到达余量，还没重标。",
        "实拍、整机、佩戴、续航和端到端时延，都还没测。",
        "没有视障用户测试，也没有蒙眼走动实验。",
        "语义分割试过：速度够，但现成模型认门不稳，还要用门脸数据微调。",
    ], theme, size=13, gap=12)
    write(s, 0.7, 6.3, 11.9, 0.45,
          ["这份答辩里的数字都是离线或合成结果，不能当作实测。"], theme, size=13,
          color=theme.accent2, bold=True, space_after=0)
    footer(s, theme, 10)


def slide_next(prs, theme):
    s = blank_slide(prs, theme)
    header(s, theme, "下一步", "下一步：先接真摄像头，再装整机")
    cards = [
        ("1–2 周", "接真摄像头", [
            "接 USB 摄像头，重标阈值、方位、距离和到达余量。",
            "补自采视频；测从采集到 TTS 的总时延。",
        ]),
        ("2–4 周", "做原型件", [
            "买摄像头和镜架；3D 打印或现成支架。",
            "称重、测功耗、询价，把 BOM 换成真实价格。",
            "找 10–15 位同学做语音 A/B 小测（每人 3–5 分钟）。",
        ]),
        ("之后", "整机与测试", [
            "电池、接口板、骨传导；校园室内实测。",
            "按学校要求做用户测试；用实测结果改申报书。",
        ]),
    ]
    for i, (when, title, items) in enumerate(cards):
        x = 0.7 + i * 4.075
        rect(s, x, 1.5, 3.78, 3.45, theme.panel, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        write(s, x + 0.25, 1.68, 3.25, 0.3, [when], theme, size=12, color=theme.accent,
              bold=True, space_after=0)
        write(s, x + 0.25, 2.0, 3.25, 0.45, [title], theme, size=18, color=theme.text,
              bold=True, space_after=0)
        bullets(s, x + 0.25, 2.6, 3.3, 2.2, items, theme, size=12, gap=8)
    write(s, 0.7, 5.25, 11.9, 0.45,
          ["需要的支持：摄像头、镜架、电池等物料，测试场地，以及老师对测试方案和用户测试规范的建议。"],
          theme, size=12.5, color=theme.muted, space_after=0)
    rect(s, 0.7, 6.02, 1.2, 0.045, theme.accent)
    write(s, 0.7, 6.2, 11.9, 0.5, ["谢谢，请各位老师批评指正。"], theme, size=20,
          color=theme.text, bold=True, space_after=0)
    footer(s, theme, 11)


def build(theme, path):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    slide_cover(prs, theme)
    slide_problem(prs, theme)
    slide_work(prs, theme)
    slide_pipeline(prs, theme)
    slide_match(prs, theme)
    slide_distance(prs, theme)
    slide_sequence(prs, theme)
    slide_demo(prs, theme)
    slide_hardware(prs, theme)
    slide_limits(prs, theme)
    slide_next(prs, theme)
    prs.save(path)
    print("已生成：", path)


if __name__ == "__main__":
    build(LIGHT, OUT / "lingmou_defense_v1_light.pptx")
    build(DARK, OUT / "lingmou_defense_v2_dark.pptx")
