# -*- coding: utf-8 -*-
"""阶段 2：语音引导状态机。

状态：idle（未捕获目标）→ uncertain（不确定）→ guiding（引导中）→ arrived（已到达）；
目标丢失时进入 searching（重新寻找），找到后回到 guiding/uncertain/arrived。
所有播报都经 speak() 做出；TTS 由调用方注入（离线测试用记录器，现场用 pyttsx3）。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from .gating import GateDecision

SIDE = {"left": "左前方", "front": "正前方", "right": "右前方"}


@dataclass
class GuideEvent:
    frame_idx: int
    t: float
    state: str
    speech: Optional[str] = None
    bearing_deg: Optional[float] = None
    distance_m: Optional[float] = None
    reason: str = ""


def guide_text(direction: Optional[str], distance_m: Optional[float]) -> str:
    side = SIDE.get(direction or "front", "正前方")
    if distance_m is None:
        return f"目标在你{side}。"
    metres = max(1, int(round(distance_m)))
    return f"目标在你{side}，约{metres}米。"


class GuideStateMachine:
    def __init__(self, cfg: dict):
        g = cfg.get("guide", {})
        self.arrival_m = float(g.get("arrival_m", 2.0))
        self.arrival_tol_m = float(g.get("arrival_tolerance_m", 0.3))
        self.change_deg = float(g.get("speech_change_deg", 15.0))
        self.change_m = float(g.get("speech_change_m", 1.0))
        self.min_interval = float(g.get("min_speech_interval_s", 2.0))
        self.search_retry = float(g.get("search_retry_s", 6.0))
        self.state = "idle"
        self._had_target = False
        self._arrival_announced = False
        self._uncertain_announced = False
        self._last_spoken = -1e9
        self._last_bearing: Optional[float] = None
        self._last_distance: Optional[float] = None
        self._search_prompt_t = -1e9
        self._search_turn = 0
        self._speech_history: List[str] = []

    # 对外接口 -------------------------------------------------------------
    def update(self, d: GateDecision, frame_idx: int = 0, now: float = 0.0) -> GuideEvent:
        ev = GuideEvent(frame_idx=frame_idx, t=now, state=self.state,
                        bearing_deg=d.bearing_deg, distance_m=d.distance_m, reason=d.reason)
        if d.stable:
            self._had_target = True
            prev_state = self.state
            self._uncertain_announced = False
            dist_ok = d.distance_ok and d.distance_m is not None
            in_range = dist_ok and d.distance_m <= self.arrival_m + self.arrival_tol_m
            if in_range:
                if self.state != "arrived":
                    self.state = "arrived"
                    self._arrival_announced = False
                if not self._arrival_announced:
                    ev.speech = self._speak("已到达，门在你正前方。", now, critical=True)
                    if ev.speech:
                        self._arrival_announced = True
            elif self.state == "arrived":
                # 已到达是粘性的：距离不可用时保持到达；只有可靠地测到已远离才回到引导
                if dist_ok and d.distance_m > self.arrival_m + self.arrival_tol_m:
                    self.state = "guiding"
                    self._arrival_announced = False
            else:
                self.state = "guiding"
                changed = (
                    self._last_spoken < -1e8
                    or self._last_bearing is None
                    or prev_state in ("searching", "uncertain")
                    or abs(d.bearing_deg - self._last_bearing) >= self.change_deg
                    or self._distance_changed(d.distance_m)
                )
                if changed:
                    ev.speech = self._speak(guide_text(d.direction, d.distance_m), now)
                    if ev.speech:
                        self._last_bearing = d.bearing_deg
                        self._last_distance = d.distance_m
        elif d.match_valid:
            self._had_target = True
            # 仅 1–2 帧的“预热”阶段不播报，避免刚识别到目标就打断用户
            if d.reason != "warmup":
                if self.state != "uncertain":
                    self.state = "uncertain"
                    self._uncertain_announced = False
                if not self._uncertain_announced:
                    ev.speech = self._speak("我不确定，请先停下。", now)
                    if ev.speech:
                        self._uncertain_announced = True
        else:
            self._uncertain_announced = False
            self._arrival_announced = False
            if self._had_target or self.state in ("guiding", "uncertain", "arrived"):
                if self.state != "searching":
                    self.state = "searching"
                    self._search_prompt_t = now
                    ev.speech = self._speak("目标暂时看不到，请稍向左转，我正在重新寻找。", now, critical=True)
                    self._search_turn = 0
                else:
                    if now - self._search_prompt_t >= self.search_retry:
                        self._search_turn += 1
                        msg = "请再向左转一点。" if self._search_turn % 2 == 1 else "请再向右转一点。"
                        ev.speech = self._speak(msg, now)
                        self._search_prompt_t = now
            elif self.state == "idle":
                pass
            else:
                self.state = "searching"
        ev.state = self.state
        return ev

    # 内部 -----------------------------------------------------------------
    def _distance_changed(self, d: Optional[float]) -> bool:
        if d is None:
            return False
        if self._last_distance is None:
            return True
        return abs(d - self._last_distance) >= self.change_m

    def _speak(self, text: str, now: float, critical: bool = False) -> Optional[str]:
        if not critical and now - self._last_spoken < self.min_interval:
            return None
        self._last_spoken = now
        self._speech_history.append(text)
        return text

    @property
    def speech_history(self) -> List[str]:
        return list(self._speech_history)
