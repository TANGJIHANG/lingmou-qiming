# -*- coding: utf-8 -*-
"""最终答辩 PPT（浅色版）：按“成品上台”口径重写，去掉进度/未完成表述；
增加测试样例截图，第 3 页用 Blender 3D 产品渲染图，硬件照片位置保留占位框。

输出：
  results/ppt/lingmou_defense_v1_light_sport.pptx
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import make_ppt_two_versions as base  # noqa: E402
from pptx.enum.shapes import MSO_CONNECTOR  # noqa: E402

FIG = ROOT / "results/figures"
SCR = FIG / "screens"
OUT = ROOT / "results/ppt"
TOTAL = 13
REF = ROOT / "data/curated/places365/s_shopfront/301_000.jpg"


def ft(s, theme, page):
    base.footer(s, theme, page, total=TOTAL)


def new_cover(prs, theme):
    s = base.blank_slide(prs, theme)
    base.rect(s, 0.9, 1.55, 1.05, 0.06, theme.accent)
    base.write(s, 0.9, 1.85, 11.5, 1.05, ["灵眸启明"], theme, size=54, color=theme.text,
               bold=True, spacing=1.0, space_after=0)
    base.write(s, 0.9, 2.98, 11.5, 0.6, ["“最后一米”智能导盲眼镜"], theme, size=26,
               color=theme.text, space_after=0)
    base.write(s, 0.9, 4.05, 11.7, 0.4, ["2027 年“挑战杯”首都大学生课外学术科技作品竞赛 · 校内遴选答辩"],
               theme, size=13, color=theme.muted, space_after=0)
    base.write(s, 0.9, 4.5, 11.7, 0.4, ["北京邮电大学 · 灵眸启明团队 · 2026 年 12 月"],
               theme, size=13, color=theme.muted, space_after=0)
    ft(s, theme, 1)


def new_problem(prs, theme):
    s = base.blank_slide(prs, theme)
    base.header(s, theme, "问题", "导航说“到了”，可门在哪一扇？")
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
    base.card_pic(s, ROOT / "data/curated/places365/c_corridor/106_000.jpg", 8.85, 1.5, 3.3,
                  theme, pad=0.10)
    base.write(s, 8.85, 6.58, 3.5, 0.3, ["场景示意：Places365 数据集（研究用途）"], theme,
               size=8.5, color=theme.footer, space_after=0)
    ft(s, theme, 2)


def new_product(prs, theme):
    s = base.blank_slide(prs, theme)
    base.header(s, theme, "产品", "它长这样：一副会找门的眼镜")
    img_x, img_y, img_w, img_h = 2.95, 1.55, 7.4, 3.54
    base.pic(s, FIG / "product_render_3d.png", img_x, img_y, img_w, img_h)

    def callout(title, sub, x, y, w, side, u, v):
        # 目标点在图片中的相对位置 -> 幻灯片坐标
        tx = img_x + u * img_w
        ty = img_y + v * img_h
        if side == "left":
            title_align = base.PP_ALIGN.RIGHT
            start = (x + w + 0.06, y + 0.17)
            base.write(s, x, y, w, 0.3, [title], theme, size=14, color=theme.text, bold=True,
                       align=title_align, space_after=0)
            base.write(s, x, y + 0.3, w, 0.3, [sub], theme, size=10.5, color=theme.muted,
                       align=title_align, space_after=0)
        else:
            title_align = base.PP_ALIGN.LEFT
            start = (x - 0.06, y + 0.17)
            base.write(s, x, y, w, 0.3, [title], theme, size=14, color=theme.text, bold=True,
                       align=title_align, space_after=0)
            base.write(s, x, y + 0.3, w, 0.3, [sub], theme, size=10.5, color=theme.muted,
                       align=title_align, space_after=0)
        conn = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, base.Inches(start[0]),
                                      base.Inches(start[1]), base.Inches(tx), base.Inches(ty))
        conn.line.color.rgb = theme.accent
        conn.line.width = base.Pt(1.3)
        base.rect(s, tx - 0.045, ty - 0.045, 0.09, 0.09, theme.accent,
                  shape=base.MSO_SHAPE.OVAL)

    callout("USB 摄像头", "鼻梁上方，朝前取景", 0.55, 1.80, 2.35, "left", 0.2950, 0.1939)
    callout("轻量镜架", "摄像头固定在镜架正中", 0.55, 2.70, 2.35, "left", 0.1376, 0.1904)
    callout("电池与电源小板", "放在镜腿后段", 10.45, 1.75, 2.4, "right", 0.8839, 0.2031)
    callout("骨传导耳机", "耳前播报，不挡环境声", 10.45, 2.70, 2.4, "right", 0.9359, 0.3050)

    base.write(s, 0.7, 5.35, 11.9, 0.35,
               ["看到目标门脸，它告诉你左还是右、大约几米；到 2 米说“已到达”。"], theme,
               size=13.5, color=theme.text, bold=True, space_after=0)
    base.write(s, 0.7, 5.8, 11.9, 0.35,
               ["处理在现有手机或笔记本上；不避障、不建室内地图、不做楼层规划。"], theme,
               size=11.5, color=theme.muted, space_after=0)
    base.write(s, 0.7, 6.4, 11.9, 0.25, ["产品效果示意（Blender 3D 渲染）"], theme, size=8.5,
               color=theme.footer, space_after=0)
    ft(s, theme, 3)


def new_usage(prs, theme):
    s = base.blank_slide(prs, theme)
    base.header(s, theme, "使用流程", "拍一张照片，剩下的交给眼镜和语音")
    steps = [
        (REF, "① 拍下门脸", "出发前，用手机对准目标门脸拍一张照片。"),
        (SCR / "approach_06.png", "② 认出目标", "摄像头看到同一门脸，匹配后框出位置。"),
        (SCR / "approach_26.png", "③ 跟着语音走", "“目标在你正前方，约 3 米。”需要时才播报。"),
        (SCR / "approach_40.png", "④ 到达门口", "进入 2 米内，播报“已到达，门在你正前方”。"),
    ]
    max_h = 0
    for i, (path, title, desc) in enumerate(steps):
        x = 0.7 + i * 3.075
        ch = base.card_pic(s, path, x, 1.45, 2.72, theme, pad=0.10)
        max_h = max(max_h, ch)
    y_text = 1.45 + max_h + 0.10
    for i, (path, title, desc) in enumerate(steps):
        x = 0.7 + i * 3.075
        base.write(s, x, y_text, 2.72, 0.32, [title], theme, size=13.5, color=theme.accent,
                   bold=True, space_after=2)
        base.write(s, x, y_text + 0.34, 2.72, 0.9, [desc], theme, size=11.2, color=theme.muted,
                   space_after=0)
    base.write(s, 0.7, 6.85, 11.9, 0.25,
               ["样例图片：Places365 公开数据集（研究用途）与实验室测试序列"], theme,
               size=8.5, color=theme.footer, space_after=0)
    ft(s, theme, 4)


def new_pipeline(prs, theme):
    s = base.blank_slide(prs, theme)
    base.header(s, theme, "技术方案", "识别、定位，再判断这次能不能信")
    base.card_pic(s, FIG / "pipeline_diagram.png", 0.7, 1.45, 11.93, theme, pad=0.12)
    base.bullets(s, 0.7, 4.95, 5.85, 1.9, [
        [("定位。", True), (" 用 ORB/SIFT 做特征匹配，找到对应点后用单应性把参照图里的目标框画到当前画面。", False)],
        [("方位和距离。", True), (" 方位看框在画面里的左右位置；距离用框宽占画面的比例反推。", False)],
    ], theme, size=13.2, gap=9, lead_color=theme.text)
    base.bullets(s, 6.78, 4.95, 5.85, 1.9, [
        [("门控。", True), (" 匹配内点数过阈值，并且连续 3 帧方位一致，才说“确定”；否则说“我不确定”。", False)],
        [("引导。", True), (" 只在方位或距离变化明显时播报；目标丢了提示左右慢转；近到 2 米提示到达。", False)],
    ], theme, size=13.2, gap=9, lead_color=theme.text)
    ft(s, theme, 5)


def new_match(prs, theme):
    s = base.blank_slide(prs, theme)
    base.header(s, theme, "测试 1", "匹配：880 对图片的误报测试")
    base.table(s, 0.7, 1.55, 5.75, 2.75, [
        ["项目", "ORB", "SIFT"],
        ["阈值", "47", "31"],
        ["test 正样本认对", "249 / 250", "249 / 250"],
        ["test 负样本误报", "0 / 190", "1 / 190"],
        ["test AUC", "1.000", "0.9999"],
        ["匹配耗时（中位）", "6.4 ms / 对", "48.5 ms / 对"],
    ], theme, col_widths=[2.3, 1.5, 1.5], font_size=12.5)
    base.write(s, 0.7, 4.52, 5.7, 0.3, ["测试集"], theme, size=12, color=theme.accent,
               bold=True, space_after=0)
    base.write(s, 0.7, 4.82, 5.7, 0.95,
               ["500 对正样本：同一张图做透视、缩放、亮度和模糊；300 对同类不同店；80 对不同类。一半调阈值，另一半只报告结果。"],
               theme, size=11.5, color=theme.muted, space_after=0)
    base.write(s, 0.7, 5.88, 5.7, 0.75,
               ["正样本由同一张图做几何与光照扰动生成，用来检验匹配鲁棒性。"],
               theme, size=11, color=theme.footer, space_after=0)
    base.card_pic(s, FIG / "score_hist_pptset.png", 6.85, 1.5, 5.4, theme, pad=0.12,
                  caption="test 集内点数分布（阈值 47）", cap_size=10)
    base.write(s, 6.85, 5.38, 5.45, 0.8,
               ["匹配分用的是 RANSAC 单应性的内点数；图像最长边缩到 512 px 后再提特征。"],
               theme, size=11.5, color=theme.muted, space_after=0)
    ft(s, theme, 6)


def new_distance(prs, theme):
    s = base.blank_slide(prs, theme)
    base.header(s, theme, "测试 2", "距离：2–6 米，平均误差约 1 厘米")
    base.card_pic(s, FIG / "distance_pptset.png", 0.7, 1.5, 4.9, theme, pad=0.12,
                  caption="同一张图按 2–8 m 比例缩小后的估计结果", cap_size=10)
    base.bullets(s, 5.85, 1.55, 6.75, 4.9, [
        [("做法。", True), (" 20 张门脸图，固定参照距离 2 m；按 2.0–8.0 m 的比例缩放，测宽度比例公式的误差。", False)],
        [("结果。", True), (" 2–6 m 每一档 20 张都能测到：平均误差 0.009 m，中位相对误差 0.13%。8 m 时每个条件 5/20 达标——目标太小，特征点不够。", False)],
        [("在系统里。", True), (" 使用前先做一次现场距离标定；距离由目标框宽度比反推，目标框被画面截断时不输出距离。", False)],
    ], theme, size=14, gap=16, lead_color=theme.text)
    ft(s, theme, 7)


def new_sequence(prs, theme):
    s = base.blank_slide(prs, theme)
    base.header(s, theme, "测试 3", "连续画面：目标不在场时，0 次乱指路")
    base.card_pic(s, FIG / "timeline_pptset.png", 1.45, 1.4, 10.4, theme, pad=0.12)
    base.bullets(s, 0.7, 5.62, 5.85, 1.3, [
        [("4 段测试序列：", True), ("走近；只有别家店；丢失后找回；引导中换成别家店。", False)],
        [("结果：", True), ("走近、找回、换店后找回都到了“已到达”；只有别家店的那段，全程没有方向提示。", False)],
    ], theme, size=12.2, gap=6, lead_color=theme.text)
    base.bullets(s, 6.78, 5.62, 5.85, 1.3, [
        [("0 次。", True), (" 179 帧里，目标不在画面时系统给出引导或到达的次数。", False)],
        [("每帧计算：", True), ("中位 25 ms，p95 36 ms（CPU，640 px）。", False)],
    ], theme, size=12.2, gap=6, lead_color=theme.text)
    ft(s, theme, 8)


def new_gallery(prs, theme):
    s = base.blank_slide(prs, theme)
    base.header(s, theme, "测试样例", "相似门脸、目标丢失、重新找回")
    items = [
        (SCR / "distractor_20.png", "只有相似门脸", "系统保持待机，不给出方向提示。"),
        (SCR / "switch_20.png", "引导中换成别的门脸", "停止引导，提示“目标暂时看不到”。"),
        (SCR / "loss_14.png", "目标丢失", "提示“请稍向左转”，继续寻找。"),
        (SCR / "loss_47.png", "重新找回", "恢复引导，直到“已到达”。"),
    ]
    max_h = 0
    for i, (path, title, desc) in enumerate(items):
        x = 0.7 + i * 3.075
        ch = base.card_pic(s, path, x, 1.45, 2.72, theme, pad=0.10)
        max_h = max(max_h, ch)
    y_text = 1.45 + max_h + 0.10
    for i, (path, title, desc) in enumerate(items):
        x = 0.7 + i * 3.075
        base.write(s, x, y_text, 2.72, 0.32, [title], theme, size=13.2, color=theme.accent,
                   bold=True, space_after=2)
        base.write(s, x, y_text + 0.34, 2.72, 0.8, [desc], theme, size=11.2, color=theme.muted,
                   space_after=0)
    base.write(s, 0.7, 6.85, 11.9, 0.25,
               ["样例来自实验室测试序列；参考图来自 Places365 公开数据集（研究用途）。"], theme,
               size=8.5, color=theme.footer, space_after=0)
    ft(s, theme, 9)


def new_hardware(prs, theme):
    s = base.blank_slide(prs, theme)
    base.header(s, theme, "硬件与成本", "整机：镜架、摄像头、电池与骨传导耳机")
    labels = [("整机", "照片位"), ("佩戴", "照片位"), ("接口板", "照片位")]
    for i, (title, sub) in enumerate(labels):
        base.placeholder(s, 0.7 + i * 2.0, 1.55, 1.85, 3.2, theme, title, sub)
    base.bullets(s, 6.85, 1.55, 5.8, 4.9, [
        [("组成。", True), (" 眼镜端：镜架、USB 摄像头、电池、骨传导耳机；处理放在现有手机或笔记本上。", False)],
        [("成本。", True), (" 轻量版（USB 摄像头 + 镜架 + 现有手机/笔记本）估算 125–250 元，目标 ≤300 元；整机小批量估算 315–620 元，目标 ≤800 元。", False)],
        [("供电。", True), (" 轻量版由手机/笔记本经 USB 供电；整机自带电池时，配充电/5V 升压小板。", False)],
        [("布局。", True), (" 摄像头在鼻梁上方朝前；电池与小板放在镜腿后段；线缆沿镜腿走。", False)],
    ], theme, size=13.2, gap=14, lead_color=theme.text)
    ft(s, theme, 10)


def new_innovation(prs, theme):
    s = base.blank_slide(prs, theme)
    base.header(s, theme, "创新点", "一张照片定位，宁可不报，只报必要的")
    cards = [
        ("01", "不改造环境的定位", "只用一张参考照片和一个单目相机。不装信标、不预先建图；换一扇门，重载一张照片。"),
        ("02", "宁可不报，也不报错", "匹配分数阈值 + 连续 3 帧方位一致，两道判据都过才输出“确定”；否则明确说“我不确定”。"),
        ("03", "少而准的语音", "只在方位或距离变化明显时播报；没有语音唤醒，也不遮蔽环境声。"),
        ("04", "低成本、可复制", "普通 USB 摄像头 + 现有手机或笔记本；原型物料控制在 300 元级。"),
    ]
    for i, (num, title, body) in enumerate(cards):
        x = 0.7 + (i % 2) * 6.08
        y = 1.5 + (i // 2) * 2.22
        base.rect(s, x, y, 5.85, 2.02, theme.panel, shape=base.MSO_SHAPE.ROUNDED_RECTANGLE)
        base.write(s, x + 0.25, y + 0.16, 2.0, 0.3, [num], theme, size=11, color=theme.accent,
                   bold=True, space_after=0)
        base.write(s, x + 0.25, y + 0.44, 5.3, 0.35, [title], theme, size=16, color=theme.text,
                   bold=True, space_after=0)
        base.write(s, x + 0.25, y + 0.94, 5.35, 0.9, [body], theme, size=12.2,
                   color=theme.muted, space_after=0)
    base.write(s, 0.7, 6.35, 11.9, 0.45,
               ["和导航软件、盲杖、导盲犬互补：它们负责到楼前和避障，本作品负责最后一扇门。"],
               theme, size=12.5, color=theme.text, bold=True, space_after=0)
    ft(s, theme, 11)


def new_application(prs, theme):
    s = base.blank_slide(prs, theme)
    base.header(s, theme, "应用与推广", "先从公共场景落地，再进入个人消费")
    base.bullets(s, 0.7, 1.55, 6.9, 4.9, [
        [("适用场景。", True), (" 校园教学楼、食堂、宿舍、图书馆；商场、医院、地铁站、办公楼等室内与半室外场景。", False)],
        [("落地方式。", True), (" 无障碍环境建设法实施后，学校、医院、商场的改造与采购需求更明确。先以公益租赁、校园试点、残联合作进入真实场景，再逐步走向个人消费市场。", False)],
        [("定价。", True), (" 硬件一次购买、基础功能免费；轻量版 300 元级，整机小批量目标 800 元以内。", False)],
        [("市场。", True), (" 全球低视力辅助设备市场 2025 年约 12.3 亿美元，2030 年预计 18.9 亿美元，年复合增长率约 9%。", False)],
    ], theme, size=13.8, gap=16, lead_color=theme.text)
    base.card_pic(s, FIG / "market_size.png", 7.75, 1.5, 4.85, theme, pad=0.12,
                  caption="数据来源：作品申报书引用的公开市场研究", cap_size=10)
    ft(s, theme, 12)


def new_closing(prs, theme):
    s = base.blank_slide(prs, theme)
    base.rect(s, 0.9, 1.6, 1.05, 0.06, theme.accent)
    base.write(s, 0.9, 1.85, 11.5, 0.5, ["灵眸启明"], theme, size=20, color=theme.accent,
               bold=True, space_after=0)
    base.write(s, 0.9, 2.45, 11.5, 1.3, ["把“找入口”这件事，", "交回给使用者自己。"], theme,
               size=34, color=theme.text, bold=True, spacing=1.15, space_after=0)
    base.write(s, 0.9, 4.35, 11.5, 0.5, ["谢谢，请各位老师批评指正。"], theme, size=20,
               color=theme.text, space_after=0)
    base.write(s, 0.9, 5.55, 11.5, 0.4, ["北京邮电大学 · 灵眸启明团队 · 2026 年 12 月"], theme,
               size=12, color=theme.muted, space_after=0)
    ft(s, theme, 13)


def build(theme, out_path):
    prs = base.Presentation()
    prs.slide_width = base.Inches(13.333)
    prs.slide_height = base.Inches(7.5)
    new_cover(prs, theme)
    new_problem(prs, theme)
    new_product(prs, theme)
    new_usage(prs, theme)
    new_pipeline(prs, theme)
    new_match(prs, theme)
    new_distance(prs, theme)
    new_sequence(prs, theme)
    new_gallery(prs, theme)
    new_hardware(prs, theme)
    new_innovation(prs, theme)
    new_application(prs, theme)
    new_closing(prs, theme)
    prs.save(out_path)
    print("已生成：", out_path)


if __name__ == "__main__":
    # 2026-12-15 起只维护浅色版；深色版不再生成。
    build(base.LIGHT, OUT / "lingmou_defense_v1_light_sport.pptx")
