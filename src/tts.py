# -*- coding: utf-8 -*-
"""TTS 封装：pyttsx3（Windows 用 SAPI5）。离线测试可以传 enabled=False。"""
from __future__ import annotations


class Speaker:
    def __init__(self, enabled: bool = True, rate: int = 170, volume: float = 1.0):
        self.enabled = False
        self.engine = None
        if not enabled:
            return
        try:
            import pyttsx3
            self.engine = pyttsx3.init()
            self.engine.setProperty("rate", rate)
            self.engine.setProperty("volume", volume)
            self.enabled = True
        except Exception as exc:  # 没有音频设备/驱动时不影响主流程
            print("[tts] 初始化失败，已禁用语音：", exc)

    def say(self, text: str) -> None:
        if not self.enabled or not text:
            return
        try:
            self.engine.say(text)
            self.engine.runAndWait()
        except Exception as exc:
            print("[tts] 播报失败：", exc)
            self.enabled = False
