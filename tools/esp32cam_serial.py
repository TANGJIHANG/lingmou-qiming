# -*- coding: utf-8 -*-
"""串口抓取 ESP32-S3-CAM 的启动日志/运行日志。

用法：
  python tools/esp32cam_serial.py --port COM9 --reset --seconds 15
  python tools/esp32cam_serial.py --port COM9 --seconds 10

说明：
  - 默认 115200 波特率；
  - --reset 使用 esptool 的 RTS 硬复位序列，不用手动按 RST；
  - 该工具只读，不发送任何串口命令。
"""
from __future__ import annotations

import argparse
import sys
import time

import serial
from esp_pylib.serial_reset import hard_reset


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="COM9")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--seconds", type=float, default=15.0)
    ap.add_argument("--reset", action="store_true", help="先脉冲 RTS 复位开发板")
    args = ap.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    ser = serial.Serial(args.port, args.baud, timeout=0.2)
    try:
        if args.reset:
            # 保持 IO0 高电平（不进入下载模式），用 RTS 脉冲 EN。
            ser.dtr = False
            ser.reset_input_buffer()
            hard_reset(ser)
            time.sleep(0.1)

        end = time.monotonic() + args.seconds
        while time.monotonic() < end:
            data = ser.readline()
            if not data:
                continue
            text = data.decode("utf-8", errors="replace").rstrip("\r\n")
            if text:
                print(text)
    finally:
        ser.close()


if __name__ == "__main__":
    main()
