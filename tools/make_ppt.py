# -*- coding: utf-8 -*-
"""阶段 4：生成答辩 PPT 初稿（16:9，中文字体，数据来自 results/）。"""
from __future__ import annotations

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results/figures"
DEMO = ROOT / "results/demo"
OUT = ROOT / "results/ppt"
OUT.mkdir(parents=True, exist_ok=True)

NAVY = RGBColor(0x0F, 0x2A, 0x44)
TEAL = RGBColor(0x12, 0xA3, 0xA3)
ORANGE = RGBColor(0xEF, 0x8A, 0x17)
LIGHT = RGBColor(0xF3, 0xF6, 0xF9)
GRAY = RGBColor(0x5B, 0x6B, 0x7A)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHTTEXT = RGBColor(0xC9, 0xD6, 0xE2)
GREEN = RGBColor(0x2E, 0xAB, 0x4F)
FONT = "Microsoft YaHei"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def rect(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(1.2)
    try:
        shp.shadow.inherit = False
    except Exception:
        pass
    return shp


def text(slide, x, y, w, h, s, size=16, color=NAVY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=1.05, italic=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0)
    tf.margin_right = Inches(0)
    tf.margin_top = Inches(0)
    tf.margin_bottom = Inches(0)
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = s
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.name = FONT
    r.font.color.rgb = color
    p.line_spacing = spacing
    return tb


def bullets(slide, x, y, w, h, items, size=16, color=GRAY, gap=8, spacing=1.12):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0)
    tf.margin_top = Inches(0)
    first = True
    for item in items:
        if isinstance(item, tuple):
            s, level = item
        else:
            s, level = item, 0
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.level = level
        p.text = ("• " if level == 0 else "– ") + s
        p.space_after = Pt(gap)
        p.line_spacing = spacing
        for run in p.runs:
            run.font.name = FONT
            run.font.size = Pt(size if level == 0 else size - 2)
            run.font.color.rgb = color
    return tb


def header(slide, kicker, title, tag=""):
    rect(slide, 0, 0, 13.333, 0.10, TEAL)
    text(slide, 0.65, 0.38, 9.5, 0.35, kicker, 12, TEAL, bold=True)
    text(slide, 0.65, 0.68, 11.2, 0.62, title, 28, NAVY, bold=True)
    if tag:
        shp = rect(slide, 11.55, 0.42, 1.25, 0.38, TEAL, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        tf = shp.text_frame
        tf.margin_left = tf.margin_right = Inches(0)
        tf.margin_top = tf.margin_bottom = Inches(0)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = tag
        r.font.size = Pt(11)
        r.font.bold = True
        r.font.name = FONT
        r.font.color.rgb = WHITE


def footer(slide, n, note="灵眸启明 · 离线/仿真验证阶段"):
    text(slide, 0.65, 7.10, 9.0, 0.25, note, 9, GRAY)
    text(slide, 12.3, 7.10, 0.55, 0.25, str(n), 9, GRAY, align=PP_ALIGN.RIGHT)


def pic(slide, path, x, y, w, h=None):
    path = Path(path)
    if not path.exists():
        print("缺图：", path)
        return
    if h is None:
        with Image.open(path) as im:
            ww, hh = im.size
        h = w * hh / ww
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))


def table(slide, x, y, w, h, rows, col_widths=None, font_size=13, header_fill=NAVY):
    nrows, ncols = len(rows), len(rows[0])
    gt = slide.shapes.add_table(nrows, ncols, Inches(x), Inches(y), Inches(w), Inches(h))
    tb = gt.table
    if col_widths:
        total = sum(col_widths)
        for i, cw in enumerate(col_widths):
            tb.columns[i].width = Inches(w * cw / total)
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = tb.cell(ri, ci)
            cell.text = ""
            cell.margin_left = Inches(0.06)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if ri == 0:
                cell.fill.fore_color.rgb = header_fill
            else:
                cell.fill.fore_color.rgb = WHITE if ri % 2 else LIGHT
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if ci > 0 else PP_ALIGN.LEFT
            r = p.add_run()
            r.text = str(val)
            r.font.size = Pt(font_size)
            r.font.name = FONT
            r.font.bold = (ri == 0)
            r.font.color.rgb = WHITE if ri == 0 else NAVY
    return tb


# ---------------------------------------------------------------- 1 封面
s = prs.slides.add_slide(BLANK)
rect(s, 0, 0, 13.333, 7.5, NAVY)
rect(s, 0, 0, 0.18, 7.5, TEAL)
rect(s, 0.9, 1.55, 1.1, 0.07, TEAL)
text(s, 0.9, 1.85, 11.4, 1.1, "灵眸启明", 54, WHITE, bold=True)
text(s, 0.9, 2.95, 11.4, 0.6, "——“最后一米”智能导盲眼镜", 28, WHITE)
text(s, 0.9, 3.85, 11.4, 0.45, "一张参考照片 · 一个单目相机 · 一段自己走完的路", 17, LIGHTTEXT)
rect(s, 0.9, 4.65, 5.6, 0.04, TEAL)
text(s, 0.9, 4.95, 11.4, 0.4, "2027 年“挑战杯”首都大学生课外学术科技作品竞赛 · 校内遴选申报答辩（初稿）",
     13, LIGHTTEXT)
text(s, 0.9, 5.42, 11.4, 0.4, "北京邮电大学 · 灵眸启明团队 · 2026 年 12 月", 13, LIGHTTEXT)
shp = rect(s, 0.9, 6.25, 2.35, 0.42, TEAL, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
tf = shp.text_frame
tf.vertical_anchor = MSO_ANCHOR.MIDDLE
p = tf.paragraphs[0]
p.alignment = PP_ALIGN.CENTER
r = p.add_run()
r.text = "离线 / 仿真验证阶段"
r.font.size = Pt(12)
r.font.name = FONT
r.font.bold = True
r.font.color.rgb = WHITE

# ---------------------------------------------------------------- 2 问题
s = prs.slides.add_slide(BLANK)
header(s, "01 · 问题", "导航只到“附近”，不到“门口”")
cards = [
    ("1700 万+", "视力障碍者\n（申报书初稿口径）", TEAL),
    ("最后一米", "导航终点到具体门脸\n之间的空档", ORANGE),
    ("300 元", "眼镜原型的\n物料成本目标", NAVY),
]
for i, (big, cap, col) in enumerate(cards):
    x = 0.65 + i * 2.15
    rect(s, x, 1.55, 1.95, 1.5, LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, x, 1.67, 1.95, 0.6, big, 26, col, bold=True, align=PP_ALIGN.CENTER)
    text(s, x + 0.08, 2.30, 1.80, 0.65, cap, 10.5, GRAY, align=PP_ALIGN.CENTER)
bullets(s, 7.1, 1.55, 5.6, 4.4, [
    "导航软件能把人带到目的地附近，却讲不清具体是哪个门脸、还差几米、在左还是在右。",
    "商场、医院、地铁站：门面相似、招牌纹理弱、人流遮挡多。",
    "描述类产品只“看懂眼前”；报警类设备只“提示有障碍”。",
    "云端方案在弱网 / 地下空间可靠性下降；信标、UWB、视觉 SLAM 又要改环境、预先建图、长期维护。",
], size=15, color=NAVY, gap=12)
rect(s, 0.65, 4.9, 11.95, 1.15, LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
text(s, 0.95, 5.02, 11.4, 0.9,
     "我们要补的正是这“最后一米”：不改造环境、不依赖云端，让视障者凭一张目标门脸照片，自己走完从认出它到走到它跟前的一小段。",
     15, NAVY, bold=True)
footer(s, 2, "说明：1700 万口径沿用申报书初稿，正式提交前需补公开来源；本页为问题陈述。")

# ---------------------------------------------------------------- 3 作品
s = prs.slides.add_slide(BLANK)
header(s, "02 · 作品", "把“找入口”变回自己完成", "离线 / 仿真")
bullets(s, 0.65, 1.5, 7.4, 4.6, [
    "输入：一张目标门脸参考照片 + 单目相机实时画面。",
    "输出：少而准的语音提示——“目标在你右前方，约 3 米”；进入 2 米内播“已到达”。",
    "约束：端侧离线、不改造环境、不建图、不依赖 GPS；原型物料成本目标 300 元内。",
    "边界：明确不做避障、室内建图、多楼层路径规划；与导航软件、盲杖、导盲犬互补。",
    "当前形态：PC 端原型，用笔记本摄像头 / 视频 / 合成帧即可演示。",
], size=15.5, color=NAVY, gap=14)
pic(s, DEMO / "demo_frame_guiding.png", 8.8, 1.5, 3.2)
text(s, 8.8, 5.82, 3.9, 0.5, "PC 端 HUD 演示截图（合成序列，非实拍）", 10, GRAY)
footer(s, 3)

# ---------------------------------------------------------------- 4 技术路线
s = prs.slides.add_slide(BLANK)
header(s, "03 · 技术路线", "四步链路，一道门控")
pic(s, FIG / "pipeline_diagram.png", 0.65, 1.45, 12.0)
bullets(s, 0.65, 4.95, 5.85, 1.9, [
    "载入目标：照片提特征保存；换目的地重载一张。",
    "识别定位：ORB/SIFT + ratio test + RANSAC 单应性，把目标框映射到当前画面。",
], size=13.5, color=NAVY, gap=6)
bullets(s, 6.75, 4.95, 5.85, 1.9, [
    "门槛：匹配分数阈值 + 连续 3 帧方位一致；不满足就输出“我不确定”。",
    "引导：方位 + 大致距离，只在明显变化时播报；丢失时提示转向重找。",
], size=13.5, color=NAVY, gap=6)
footer(s, 4)

# ---------------------------------------------------------------- 5 匹配基线
s = prs.slides.add_slide(BLANK)
header(s, "04 · 离线验证 ①", "匹配基线：880 对配对测试集", "离线 / 仿真")
table(s, 0.65, 1.6, 5.9, 2.7, [
    ["指标", "ORB", "SIFT"],
    ["选定阈值", "47", "31"],
    ["TPR（test）", "0.996", "0.996"],
    ["FPR（test）", "0.000", "0.0053"],
    ["AUC（test）", "1.000", "0.9999"],
    ["匹配中位耗时", "6.4 ms/对", "48.5 ms/对"],
], col_widths=[2.1, 1.2, 1.2], font_size=13)
bullets(s, 0.65, 4.55, 5.9, 1.6, [
    "500 同图扰动正样本 / 300 同类不同店难负样本 / 80 不同类易负样本；tune/test 各 440 对。",
    "图像最长边 ≤512 px 后提特征；阈值在 tune 上按 Youden J 选，test 只报告一次。",
    "特征提取中位：ORB 13.2 ms/图，SIFT 78.2 ms/图。",
], size=12, color=GRAY, gap=4)
pic(s, FIG / "baseline_roc.png", 7.05, 1.5, 4.8)
text(s, 7.05, 5.95, 5.0, 0.6,
     "注意：正样本来自同一张图的几何/光照扰动，结果偏乐观；不能外推到真实跨时段/跨视角。",
     10, ORANGE, bold=True)
footer(s, 5)

# ---------------------------------------------------------------- 6 距离标定
s = prs.slides.add_slide(BLANK)
header(s, "05 · 离线验证 ②", "距离估计：合成标定实验", "离线 / 仿真")
pic(s, FIG / "distance_calibration.png", 0.65, 1.45, 4.8)
bullets(s, 6.0, 1.55, 6.5, 4.5, [
    "模型：d = d_ref · (w_ref / W_ref) ÷ (w_q / W_q)，用框宽占画面宽度的归一化比例。",
    "设置：d_ref = 2.0 m；20 张门脸；距离 2.0–8.0 m；clean / mild 两种条件。",
    "2–6 m：全部有效（145/160 有效样本）；MAE 0.009 m；中位相对误差 0.13%。",
    "8 m：只有 5/20 通过阈值——当前阈值 + ORB 的可靠测距范围约 2–6 m。",
    "这是按比例缩放的合成实验，不是实拍标定；真实摄像头需先做内参 / 对焦标定。",
], size=14.5, color=NAVY, gap=12)
footer(s, 6)

# ---------------------------------------------------------------- 7 门控与序列
s = prs.slides.add_slide(BLANK)
header(s, "06 · 离线验证 ③", "门控 + 状态机：4 段合成序列", "离线 / 仿真")
pic(s, FIG / "phase3_state_timeline.png", 1.4, 1.42, 10.5)
bullets(s, 0.65, 5.5, 6.0, 1.3, [
    "approach / loss_recovery / switch：均到达；distractor 全程不引导。",
    "目标不在场却被“引导/到达”的帧数：0（4 段共 179 帧）。",
], size=11.5, color=NAVY, gap=2)
bullets(s, 6.85, 5.5, 5.75, 1.3, [
    "特征提取 + 匹配 + 门控 + 状态机：中位 25 ms / 帧，p95 36 ms（CPU，640 px）。",
    "不含采集、显示与 TTS，不等于端到端播报时延。",
], size=11.5, color=NAVY, gap=2)
footer(s, 7)

# ---------------------------------------------------------------- 8 HUD 演示
s = prs.slides.add_slide(BLANK)
header(s, "07 · 演示", "一台电脑就能跑的 HUD 原型", "离线 / 仿真")
pic(s, DEMO / "demo_frame_guiding.png", 0.75, 1.45, 3.2)
bullets(s, 4.45, 1.55, 8.15, 4.6, [
    "入口：参考照片（可自定义）+ 图片 / 视频 / 图片目录 / 笔记本摄像头。",
    "HUD：目标框、匹配内点数、方位、距离、状态机（idle / guiding / uncertain / searching / arrived）与中文语音字幕。",
    "语音：pyttsx3（Windows SAPI）；可关闭显示、直接输出 mp4；`--events` 可导出逐帧日志。",
    "产物：4 段序列 HUD 视频（`results/demo/*.mp4`）；带合成语音旁白的 22 s 演示（`approach_narrated.mp4`）。",
    "接真实摄像头：`python tools/demo.py --reference <照片> --source webcam --speak --display`。",
], size=14.5, color=NAVY, gap=12)
footer(s, 8)

# ---------------------------------------------------------------- 9 局限
s = prs.slides.add_slide(BLANK)
header(s, "08 · 边界", "目前的结论，只到“离线/仿真”为止", "离线 / 仿真")
rect(s, 0.65, 1.5, 5.85, 4.75, LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
rect(s, 6.65, 1.5, 5.95, 4.75, LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
text(s, 0.95, 1.68, 5.3, 0.4, "已经做了 / 可以展示", 15, GREEN, bold=True)
bullets(s, 0.95, 2.18, 5.25, 3.9, [
    "880 对配对基线（ORB/SIFT）与合成距离标定。",
    "门控 + 状态机 + 4 段合成序列测试、失败/临界案例集。",
    "PC 端 HUD 原型、TTS 旁白演示视频。",
    "所有代码、数据、图表、报告可复现。",
], size=13.5, color=NAVY, gap=9)
text(s, 6.95, 1.68, 5.4, 0.4, "还没做 / 不当作结论", 15, ORANGE, bold=True)
bullets(s, 6.95, 2.18, 5.4, 3.9, [
    "没有实拍、没有整机、没有佩戴与续航数据。",
    "没有真实视障用户测试；正样本是同图扰动，偏乐观。",
    "阈值 47 依赖分辨率；距离为合成标定；目标 = 整幅参考图。",
    "端到端播报时延未测；语音最小间隔与 TTS 时长的匹配待真机复核。",
], size=13.5, color=NAVY, gap=9)
text(s, 0.65, 6.42, 12.0, 0.4,
     "一句话：现在能证明的是离线链路的可行性与边界；实拍与整机是下一阶段必须补的证据。",
     12.5, NAVY, bold=True)
footer(s, 9)

# ---------------------------------------------------------------- 10 下一步
s = prs.slides.add_slide(BLANK)
header(s, "09 · 下一步", "从 PC 原型到可验证的整机")
road = [
    ("现在–2 周", "真机复核", ["接笔记本摄像头 / 外置 USB 摄像头", "重标阈值、方位、距离与到达余量", "测端到端播报时延；补自采视频"]),
    ("2–4 周", "预研与设计", ["单目深度 / 语义分割离线预研", "BOM 核价、镜架布局、PCB 原理图", "语音节奏参数按 TTS 时长复核"]),
    ("中期", "整机与实测", ["整机联调、校园室内场景实测", "按伦理要求开展用户测试", "据实测结果更新申报书与演示"]),
]
for i, (when, what, items) in enumerate(road):
    x = 0.65 + i * 4.15
    rect(s, x, 1.5, 3.9, 3.9, LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(s, x, 1.5, 3.9, 0.12, [TEAL, ORANGE, NAVY][i])
    text(s, x + 0.25, 1.78, 3.4, 0.35, when, 12, [TEAL, ORANGE, NAVY][i], bold=True)
    text(s, x + 0.25, 2.15, 3.4, 0.5, what, 19, NAVY, bold=True)
    bullets(s, x + 0.25, 2.78, 3.45, 2.4, items, size=12, color=GRAY, gap=6)
text(s, 0.65, 5.72, 12.0, 0.45, "需要：外置摄像头、简易镜架 / 电池等物料与测试场地；指导老师对测试方案的把关。",
     13.5, NAVY)
rect(s, 0.65, 6.25, 12.0, 0.03, TEAL)
text(s, 0.65, 6.35, 12.0, 0.45, "谢谢，请批评指正。", 20, NAVY, bold=True)
footer(s, 10)

# ---------------------------------------------------------------- 11 附录：预研与硬件
s = prs.slides.add_slide(BLANK)
header(s, "附录 · 预研与硬件", "下一阶段的两块拼图（仍在预研/估算）", "离线 / 仿真")
rect(s, 0.65, 1.5, 5.85, 4.9, LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
rect(s, 6.7, 1.5, 5.95, 4.9, LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
text(s, 0.95, 1.66, 5.3, 0.4, "阶段 5 · 深度 / 语义预研", 15, TEAL, bold=True)
bullets(s, 0.95, 2.12, 5.25, 4.1, [
    "GPU（RTX 5060 8GB）单图：深度 44 ms、分割 33 ms；显存峰值 <400 MB。",
    "深度输出是相对深度，没有米制标尺，不能直接当距离用，需标定。",
    "ADE20K 零样本门检测不稳定：门脸 / 近景合成帧会漏（3 帧中 2 帧检出 door）；需用 CMP Facade 或自采数据微调。",
    "建议：ORB 每帧跑；深度 / 语义按 2–5 Hz 低频辅助，避免端侧发热与耗电。",
], size=12.5, color=NAVY, gap=8)
text(s, 7.0, 1.66, 5.4, 0.4, "阶段 6 · 硬件设计稿（未采购 / 未称重）", 15, ORANGE, bold=True)
bullets(s, 7.0, 2.12, 5.35, 4.1, [
    "原型 BOM 估算 125–250 元（目标 ≤300 元）：USB 摄像头 + 镜架/支架 + 现有手机/笔记本。",
    "整机小批量估算 315–620 元（目标 ≤800 元；沿用申报书口径，复用手机/笔记本、不含计算模块）。",
    "原型不自研 PCB；整机若要自带电池，需要电源/接口小板（充电、保护、5V 升压），数据仍回传主机。",
    "主要风险：前部重量与佩戴、摄像头视角偏移、线缆应力、电池安全；价格均为估算，需询价 3 家并称重。",
], size=12.5, color=NAVY, gap=8)
text(s, 0.65, 6.52, 12.0, 0.4,
     "本页为答辩备用：深度/语义为离线预研，硬件为设计估算；嘉立创EDA 原理图/PCB 待物料定型后再画。",
     11.5, GRAY)
footer(s, 11)

out = OUT / "lingmou_offline_defense.pptx"
prs.save(out)
print("已生成：", out)
