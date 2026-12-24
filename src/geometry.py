# -*- coding: utf-8 -*-
"""方位与距离的几何换算。

- 方位：由目标框中心相对画面中心的水平偏移，用针孔模型近似为偏角。
  正值为右，负值为左（目标在画面中偏右 = 目标位于用户右前方）。
- 距离：平面目标、近似正对时，成像宽度与真实距离成反比：
      w_q / w_r = d_r / d_q   =>   d_q = d_r * w_r / w_q
  其中 w_r 是参照图中的目标框宽度，d_r 是拍参照图时的距离（由用户给定/标定），
  w_q 是当前画面中投影出的目标框宽度。
  注意：目标框被画面边缘截断时，宽度不可信，距离不可用。
"""
from __future__ import annotations

import math
from typing import Optional


def bearing_deg(box_center_x: float, image_width: float, focal_px: float) -> float:
    """水平偏角（度），右为正。"""
    if focal_px <= 0:
        return 0.0
    dx = box_center_x - image_width / 2.0
    return math.degrees(math.atan2(dx, focal_px))


def direction_label(bearing: float, tolerance_deg: float = 5.0) -> str:
    if bearing > tolerance_deg:
        return "right"
    if bearing < -tolerance_deg:
        return "left"
    return "front"


def distance_m(
    box_width_px: Optional[float],
    ref_box_width_px: Optional[float],
    ref_distance_m: float,
) -> Optional[float]:
    if not box_width_px or not ref_box_width_px or box_width_px <= 0 or ref_box_width_px <= 0:
        return None
    if ref_distance_m <= 0:
        return None
    return ref_distance_m * float(ref_box_width_px) / float(box_width_px)


def distance_norm_m(
    box_width_px: Optional[float],
    image_width_px: float,
    ref_box_width_px: Optional[float],
    ref_image_width_px: float,
    ref_distance_m: float,
) -> Optional[float]:
    """用“框宽/画面宽”的归一化比例反推距离（参照图与查询图分辨率可不同）。"""
    if not box_width_px or not ref_box_width_px or box_width_px <= 0 or ref_box_width_px <= 0:
        return None
    if not image_width_px or not ref_image_width_px or ref_distance_m <= 0:
        return None
    q_frac = float(box_width_px) / float(image_width_px)
    r_frac = float(ref_box_width_px) / float(ref_image_width_px)
    if q_frac <= 0:
        return None
    return ref_distance_m * r_frac / q_frac


def distance_confidence(clipped: bool, box_width_px: Optional[float],
                        min_width_px: float = 20.0) -> float:
    """粗略的距离置信度：被截断/框太小时降低，不做概率解释。"""
    if box_width_px is None or clipped or box_width_px < min_width_px:
        return 0.0
    return 1.0
