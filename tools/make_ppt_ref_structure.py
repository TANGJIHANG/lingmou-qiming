# -*- coding: utf-8 -*-
"""按获奖 PPT 的章节结构重排浅色版答辩 PPT。

结构：项目背景 / 项目介绍 / 核心技术 / 商业模式 / 项目应用 / 社会价值 / 团队介绍 / 未来展望。
暂时没有的材料（政策原文、公开数据来源、知识产权、实践照片、团队信息）保留清楚的位置。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import make_ppt_two_versions as base  # noqa: E402
import make_ppt_final_versions as prev  # noqa: E402

OUT = ROOT / "results/ppt"
TOTAL = 20
NAV = ["项目背景", "项目介绍", "核心技术", "商业模式", "项目应用", "社会价值", "团队介绍", "未来展望"]
CURRENT_PAGE = 2
CURRENT_SECTION = NAV[0]


def new_ft(s, theme, page=None):
    base.footer(s, theme, CURRENT_PAGE, total=TOTAL)


prev.ft = new_ft


def nav_header(s, theme, section, title):
    tab_w = 11.93 / len(NAV)
    base.rect(s, 0.7, 0.18, 11.93, 0.44, theme.panel, line=theme.line,
              shape=base.MSO_SHAPE.ROUNDED_RECTANGLE, line_width=0.8)
    for i, name in enumerate(NAV):
        x = 0.7 + i * tab_w
        active = name == section
        base.write(s, x, 0.27, tab_w, 0.25, [name], theme, size=9.2,
                   color=theme.accent if active else theme.muted, bold=active,
                   align=base.PP_ALIGN.CENTER, space_after=0)
        if active:
            base.rect(s, x + 0.44, 0.555, 0.56, 0.032, theme.accent,
                      shape=base.MSO_SHAPE.ROUNDED_RECTANGLE)
    base.write(s, 0.7, 0.72, 11.9, 0.55, [title], theme, size=26, color=theme.text,
               bold=True, spacing=1.0, space_after=0)
    base.rect(s, 0.7, 1.30, 11.93, 0.012, theme.line)


def proxy_header(s, theme, kicker, title):
    title_map = {
        "问题": "1.1 最后几米：导航说“到了”，可门在哪一扇？",
        "产品": "2.2 产品形态：一副会找门的眼镜",
        "使用流程": "2.3 使用流程：拍一张照片，剩下交给语音",
        "技术方案": "3.1 技术链路：识别、定位、门控、语音",
        "测试 1": "3.2 匹配测试：880 对图片的误报测试",
        "测试 2": "3.3 距离测试：2–6 米，平均误差约 1 厘米",
        "测试 3": "3.4 连续画面：目标不在场时，0 次乱指路",
        "测试样例": "3.5 测试样例：相似门脸、目标丢失、重新找回",
        "硬件与成本": "4.1 成本与形态：整机 BOM 与预算",
        "创新点": "2.1 核心创新：让最后几米有可执行的提示",
        "应用与推广": "5.1 应用场景：先从公共场景落地",
    }
    nav_header(s, theme, CURRENT_SECTION, title_map.get(kicker, title))


base.header = proxy_header


def add(prs, theme, fn, section, page):
    global CURRENT_PAGE, CURRENT_SECTION
    CURRENT_PAGE, CURRENT_SECTION = page, section
    fn(prs, theme)


def new_policy(prs, theme):
    s = base.blank_slide(prs, theme)
    nav_header(s, theme, "项目背景", "1.2 政策与需求：无障碍环境要真正“用得上”")
    base.write(s, 0.7, 1.45, 11.9, 0.4,
               ["《无障碍环境建设法》自 2023 年 9 月 1 日起施行；公共环境如何真正可用，还需要具体的产品和服务。"],
               theme, size=12.5, color=theme.muted, space_after=0)
    for x, w in ((0.7, 5.85), (6.85, 5.75)):
        base.rect(s, x, 1.98, w, 3.95, theme.panel, line=theme.line,
                  shape=base.MSO_SHAPE.ROUNDED_RECTANGLE, line_width=0.8)
    base.write(s, 0.95, 2.12, 5.3, 0.3, ["政策依据"], theme, size=11,
               color=theme.accent, bold=True, space_after=0)
    base.write(s, 0.95, 2.46, 5.3, 0.42, ["《中华人民共和国无障碍环境建设法》"], theme,
               size=17, color=theme.text, bold=True, space_after=0)
    base.write(s, 0.95, 2.95, 5.3, 0.3, ["2023 年 9 月 1 日起施行"], theme, size=11.5,
               color=theme.muted, space_after=0)
    base.placeholder(s, 0.95, 3.38, 5.35, 2.25, theme, "政策原文 / 来源截图", "位置预留")
    base.write(s, 7.1, 2.12, 5.25, 0.3, ["需求规模"], theme, size=11,
               color=theme.accent, bold=True, space_after=0)
    base.write(s, 7.1, 2.46, 5.25, 0.85, ["1700 万+"], theme, size=37,
               color=theme.accent2, bold=True, align=base.PP_ALIGN.CENTER, space_after=0)
    base.write(s, 7.1, 3.23, 5.25, 0.35,
               ["视力障碍者（作品申报书数据；公开来源待补）"], theme, size=10,
               color=theme.muted, align=base.PP_ALIGN.CENTER, space_after=0)
    base.placeholder(s, 7.1, 3.66, 5.25, 2.25, theme, "公开数据来源截图", "位置预留")
    new_ft(s, theme, 3)


def new_rd(prs, theme):
    s = base.blank_slide(prs, theme)
    nav_header(s, theme, "核心技术", "3.6 研发历程：从匹配基线到 3D 样机")
    base.write(s, 0.7, 1.45, 11.9, 0.35,
               ["每个阶段都有文档、图表或脚本，后续可以复现；靠前的阶段先把离线验证做扎实。"],
               theme, size=11.5, color=theme.muted, space_after=0)
    stages = [
        ("阶段 0", "需求与方案", "场景与问题定义；确定指标、边界和离线原型路线。"),
        ("阶段 1", "匹配基线", "ORB / SIFT；880 对图片；阈值、正负样本与 AUC。"),
        ("阶段 2–3", "门控与状态机", "内点阈值 + 连续 3 帧一致；4 段连续序列。"),
        ("阶段 4", "距离与界面", "2–8 m 缩放标定；HUD 状态、语音和样例截图。"),
        ("阶段 5", "硬件预研", "BOM 估算、结构布局、接口表和风险清单。"),
        ("阶段 6", "3D 样机", "Blender 建模与渲染；产品效果示意。"),
    ]
    w = (11.93 - 5 * 0.22) / 6
    for i, (label, title, desc) in enumerate(stages):
        x = 0.7 + i * (w + 0.22)
        base.rect(s, x, 1.92, w, 2.10, theme.panel, line=theme.line,
                  shape=base.MSO_SHAPE.ROUNDED_RECTANGLE, line_width=0.8)
        base.write(s, x + 0.14, 2.05, w - 0.28, 0.28, [label], theme, size=10.5,
                   color=theme.accent, bold=True, space_after=0)
        base.write(s, x + 0.14, 2.33, w - 0.28, 0.35, [title], theme, size=12,
                   color=theme.text, bold=True, space_after=0)
        base.write(s, x + 0.14, 2.76, w - 0.28, 1.1, [desc], theme, size=9.2,
                   color=theme.muted, space_after=0)
    base.rect(s, 0.7, 4.18, 11.93, 0.018, theme.line)
    for i in range(6):
        cx = 0.7 + i * (w + 0.22) + w / 2
        base.rect(s, cx - 0.05, 4.13, 0.10, 0.10, theme.accent,
                  shape=base.MSO_SHAPE.OVAL)
    base.write(s, 0.7, 4.44, 11.9, 0.35, ["知识产权与成果（位置预留）"], theme, size=12,
               color=theme.accent, bold=True, space_after=0)
    for i, (title, sub) in enumerate([
        ("专利", "证书 / 首页截图（预留）"),
        ("软件著作权", "证书 / 首页截图（预留）"),
        ("论文 / 报告", "封面 / 摘要截图（预留）"),
    ]):
        base.placeholder(s, 0.7 + i * 3.95, 4.82, 3.75, 1.45, theme, title, sub)
    new_ft(s, theme, 11)


def new_why(prs, theme):
    s = base.blank_slide(prs, theme)
    nav_header(s, theme, "商业模式", "4.2 核心优势：为什么是我们？")
    boxes = [
        ("视觉辅助 / 手机 AI", "Envision Glasses · Be My Eyes · Seeing AI", [
            "能读文字、描述场景、识物或请人协助",
            "不锁定具体门；没有连续方位、距离和到达",
            "部分依赖网络、人工或云端",
        ]),
        ("室内导航 / 标记", "Waymap · GoodMaps · NaviLens", [
            "能做楼内路线、室内定位或扫码指路",
            "需场馆按图上线、测绘，或预先布设标签",
            "不是用一张参考照片找具体门",
        ]),
        ("导盲杖 / 避障", "WeWALK Smart Cane", [
            "强在障碍检测、路线语音提示和出行安全",
            "不识别门脸，没有目标门和 2 m 到达判定",
            "重点不是最后几米的目标寻的",
        ]),
    ]
    for i, (title, products, bullets) in enumerate(boxes):
        x = 0.7 + i * 2.48
        base.rect(s, x, 1.55, 2.3, 4.05, theme.panel, line=theme.line,
                  shape=base.MSO_SHAPE.ROUNDED_RECTANGLE, line_width=0.8)
        base.write(s, x + 0.16, 1.68, 2.0, 0.25, [f"0{i + 1}"], theme, size=10,
                   color=theme.accent, bold=True, space_after=0)
        base.write(s, x + 0.16, 1.96, 2.0, 0.55, [title], theme, size=13.5,
                   color=theme.text, bold=True, space_after=0)
        base.write(s, x + 0.16, 2.55, 2.0, 0.55, [products], theme, size=8.8,
                   color=theme.muted, space_after=0)
        base.bullets(s, x + 0.16, 3.12, 2.0, 2.25, bullets, theme, size=9.5,
                     gap=7, color=theme.muted)
    base.rect(s, 8.25, 1.55, 4.35, 4.05, theme.panel, line=theme.line,
              shape=base.MSO_SHAPE.ROUNDED_RECTANGLE, line_width=0.8)
    base.write(s, 8.48, 1.75, 3.9, 0.35, ["我们的核心优势"], theme, size=15,
               color=theme.accent, bold=True, space_after=0)
    base.bullets(s, 8.48, 2.25, 3.9, 3.0, [
        [("目标门级。", True), (" 用一张参考照片匹配具体门脸；不是泛化描述。", False)],
        [("零改造。", True), (" 不装信标、不预建图、不改门牌；换门只换照片。", False)],
        [("宁可不报。", True), (" 内点阈值 + 连续 3 帧一致；不确定就明确说“不确定”。", False)],
        [("低成本、可离线。", True), (" USB 摄像头 + 现有手机 / 笔记本，本地计算。", False)],
    ], theme, size=10.3, gap=9, lead_color=theme.text)
    base.write(s, 0.7, 5.82, 11.9, 0.3,
               [[("已有验证（离线 / 合成）：", True, theme.accent),
                 ("负样本误报 0/190；目标不在场时乱指路 0/179；2–6 m 测距平均误差 0.009 m；单帧计算中位 25 ms。", False, theme.muted)]],
               theme, size=10.2, color=theme.muted, space_after=0)
    base.write(s, 0.7, 6.30, 11.9, 0.55,
               ["对比依据：Envision Glasses、Be My Eyes、Seeing AI、Waymap、GoodMaps、NaviLens、WeWALK 官网公开信息（2026-12）；功能会随版本变化。本作品仍处于离线验证 / 样机阶段。"],
               theme, size=8.2, color=theme.footer, space_after=0)
    new_ft(s, theme, 13)


def new_social(prs, theme):
    s = base.blank_slide(prs, theme)
    nav_header(s, theme, "社会价值", "6.1 社会价值：最后几米，也能更可及")
    cards = [
        ("01", "自主", "最后几米，自己找到门", "从“到楼前”走到“到门口”，减少对路人询问的依赖。"),
        ("02", "可及", "低成本，能在更多公共场景铺开", "普通 USB 摄像头 + 现有手机 / 笔记本；学校、医院、商场更容易部署。"),
        ("03", "可信", "不联网，也不替用户做危险判断", "画面和计算都在本机；只报方位和距离，不做避障、不建室内地图。"),
    ]
    for i, (num, key, heading, body) in enumerate(cards):
        x = 0.7 + i * 4.04
        base.rect(s, x, 1.55, 3.84, 3.85, theme.panel, line=theme.line,
                  shape=base.MSO_SHAPE.ROUNDED_RECTANGLE, line_width=0.8)
        base.write(s, x + 0.25, 1.75, 3.35, 0.28, [num], theme, size=11,
                   color=theme.accent, bold=True, space_after=0)
        base.write(s, x + 0.25, 2.05, 3.35, 0.5, [key], theme, size=26,
                   color=theme.text, bold=True, space_after=0)
        base.write(s, x + 0.25, 2.68, 3.35, 0.62, [heading], theme, size=13.5,
                   color=theme.text, bold=True, space_after=0)
        base.write(s, x + 0.25, 3.30, 3.35, 1.85, [body], theme, size=11.8,
                   color=theme.muted, space_after=0)
    base.write(s, 0.7, 5.85, 11.9, 0.4,
               ["对应《无障碍环境建设法》的方向：公共环境不只是“有”，还要真正“用得上”。"],
               theme, size=11.5, color=theme.muted, space_after=0)
    new_ft(s, theme, 16)


def new_team(prs, theme):
    s = base.blank_slide(prs, theme)
    nav_header(s, theme, "团队介绍", "7.1 团队介绍：分工明确，按模块推进")
    base.write(s, 0.7, 1.45, 11.9, 0.35, ["核心成员"], theme, size=12,
               color=theme.accent, bold=True, space_after=0)
    centers = [2.55, 6.25, 9.95]
    for i, cx in enumerate(centers):
        base.rect(s, cx - 0.65, 1.80, 1.30, 1.30, theme.placeholder_fill,
                  line=theme.placeholder_line, shape=base.MSO_SHAPE.OVAL,
                  line_width=1.3, dash=True)
        base.write(s, cx - 0.55, 2.30, 1.10, 0.3, ["照片位"], theme, size=10,
                   color=theme.muted, align=base.PP_ALIGN.CENTER, space_after=0)
        base.write(s, cx - 1.65, 3.23, 3.30, 0.35, ["姓名 / 分工 / 相关经历（待填）"], theme,
                   size=11, color=theme.muted, align=base.PP_ALIGN.CENTER, space_after=0)
    base.write(s, 0.7, 4.02, 11.9, 0.35, ["项目执行团队"], theme, size=12,
               color=theme.accent, bold=True, space_after=0)
    roles = ["算法研发", "硬件结构", "语音交互", "实验测试", "产品设计", "演示制作"]
    for i, role in enumerate(roles):
        x = 0.7 + i * 2.01
        base.rect(s, x, 4.40, 1.78, 1.35, theme.panel, line=theme.line,
                  shape=base.MSO_SHAPE.ROUNDED_RECTANGLE, line_width=0.8)
        base.write(s, x + 0.1, 4.62, 1.58, 0.3, [role], theme, size=11.5,
                   color=theme.text, bold=True, align=base.PP_ALIGN.CENTER, space_after=0)
        base.write(s, x + 0.1, 5.08, 1.58, 0.3, ["成员待填"], theme, size=10,
                   color=theme.muted, align=base.PP_ALIGN.CENTER, space_after=0)
    new_ft(s, theme, 17)


def new_future(prs, theme):
    s = base.blank_slide(prs, theme)
    nav_header(s, theme, "未来展望", "8.1 未来展望：把离线验证推进到真实场景")
    cards = [
        ("近期 · 1–2 个月", "接上真实摄像头", [
            "接真实摄像头，做镜头标定。",
            "测量端到端时延，接入真实画面。",
        ]),
        ("中期 · 3–6 个月", "做出原型件", [
            "镜架、电池、电源小板、骨传导耳机。",
            "找 10–15 位同学做语音 A/B 小测。",
        ]),
        ("长期 · 6–12 个月", "整机与场景试点", [
            "整机与校园、残联、特教学校试点。",
            "按真实场景迭代成本、佩戴和播报。",
        ]),
    ]
    for i, (phase, title, items) in enumerate(cards):
        x = 0.7 + i * 4.04
        base.rect(s, x, 1.55, 3.84, 3.9, theme.panel, line=theme.line,
                  shape=base.MSO_SHAPE.ROUNDED_RECTANGLE, line_width=0.8)
        base.write(s, x + 0.25, 1.75, 3.35, 0.3, [phase], theme, size=10.5,
                   color=theme.accent, bold=True, space_after=0)
        base.write(s, x + 0.25, 2.08, 3.35, 0.5, [title], theme, size=18,
                   color=theme.text, bold=True, space_after=0)
        base.bullets(s, x + 0.25, 2.85, 3.35, 2.2, [item for item in items], theme,
                     size=12.2, gap=14, color=theme.muted)
    base.write(s, 0.7, 5.85, 11.9, 0.4,
               ["从离线数据到真实场景，再到可用的产品；每一阶段都回到“最后几米”。"],
               theme, size=11.5, color=theme.muted, space_after=0)
    new_ft(s, theme, 18)


def new_practice(prs, theme):
    s = base.blank_slide(prs, theme)
    nav_header(s, theme, "项目应用", "5.2 实践基础：真实场景与试用记录")
    labels = ["校园试点", "用户测试", "合作交流", "演示现场"]
    for i, label in enumerate(labels):
        x = 0.7 + i * 3.03
        base.placeholder(s, x, 1.95, 2.77, 1.65, theme, "照片位", label)
    base.placeholder(s, 0.7, 3.95, 5.85, 1.75, theme, "试用记录", "人数 / 反馈 / 问题（位置预留）")
    base.placeholder(s, 6.85, 3.95, 5.75, 1.75, theme, "合作单位", "单位 / 合作形式（位置预留）")
    new_ft(s, theme, 15)


def build():
    prs = base.Presentation()
    prs.slide_width = base.Inches(13.333)
    prs.slide_height = base.Inches(7.5)
    add(prs, base.LIGHT, prev.new_cover, None, 1)
    add(prs, base.LIGHT, prev.new_problem, "项目背景", 2)
    add(prs, base.LIGHT, new_policy, "项目背景", 3)
    add(prs, base.LIGHT, prev.new_innovation, "项目介绍", 4)
    add(prs, base.LIGHT, prev.new_product, "项目介绍", 5)
    add(prs, base.LIGHT, prev.new_usage, "项目介绍", 6)
    add(prs, base.LIGHT, prev.new_pipeline, "核心技术", 7)
    add(prs, base.LIGHT, prev.new_match, "核心技术", 8)
    add(prs, base.LIGHT, prev.new_distance, "核心技术", 9)
    add(prs, base.LIGHT, prev.new_sequence, "核心技术", 10)
    add(prs, base.LIGHT, prev.new_gallery, "核心技术", 11)
    add(prs, base.LIGHT, new_rd, "核心技术", 12)
    add(prs, base.LIGHT, prev.new_hardware, "商业模式", 13)
    add(prs, base.LIGHT, new_why, "商业模式", 14)
    add(prs, base.LIGHT, prev.new_application, "项目应用", 15)
    add(prs, base.LIGHT, new_practice, "项目应用", 16)
    add(prs, base.LIGHT, new_social, "社会价值", 17)
    add(prs, base.LIGHT, new_team, "团队介绍", 18)
    add(prs, base.LIGHT, new_future, "未来展望", 19)
    add(prs, base.LIGHT, prev.new_closing, None, 20)
    out = OUT / "lingmou_defense_v1_light_ref2.pptx"
    prs.save(out)
    print("已生成：", out)
    print("页数：", len(prs.slides))


if __name__ == "__main__":
    build()
