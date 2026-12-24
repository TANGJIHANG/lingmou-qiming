# -*- coding: utf-8 -*-
"""ESP32-S3-CAM 节点探针：状态、抓拍、MJPEG 流和连接耗时。

用法（开发板先连上 LingmouCam 热点）：
  python tools/esp32cam_probe.py
  python tools/esp32cam_probe.py --host 192.168.4.1 --stream-frames 60

结果写入 results/phase7_esp32cam/，包括：
  - summary.json（status / capture / stream 的统计）
  - capture_sample.jpg、stream_sample.jpg
  - capture_probe.csv

注意：
  * capture_ms 是“HTTP 请求 /capture 直到收到一张 JPEG”的耗时，包含采集、编码和网络；
    不是完整端到端（识别 + 语音播报）延迟。
  * stream 用 OpenCV 打开 MJPEG 流来近似测帧率；如果 OpenCV 没编译 FFmpeg 网络支持，
    会只保留 /capture 的结果并明确记录原因。
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import time
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def http_get(url: str, timeout: float) -> tuple[bytes, float]:
    """返回 (响应字节, 耗时毫秒)。"""
    t0 = time.perf_counter()
    req = Request(url, headers={"User-Agent": "lingmou-esp32cam-probe/0.1"})
    with urlopen(req, timeout=timeout) as resp:
        body = resp.read()
    return body, (time.perf_counter() - t0) * 1000.0


def pct(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    arr = sorted(values)
    idx = max(0, min(len(arr) - 1, int(round((len(arr) - 1) * p))))
    return arr[idx]


def decode_jpeg(data: bytes):
    arr = np.frombuffer(data, dtype=np.uint8)
    return cv2.imdecode(arr, cv2.IMREAD_COLOR)


def summarize_ms(values: list[float]) -> dict:
    if not values:
        return {}
    return {
        "n": len(values),
        "mean_ms": round(statistics.mean(values), 2),
        "median_ms": round(statistics.median(values), 2),
        "p95_ms": round(pct(values, 0.95), 2),
        "min_ms": round(min(values), 2),
        "max_ms": round(max(values), 2),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="192.168.4.1")
    ap.add_argument("--control-port", type=int, default=80)
    ap.add_argument("--stream-port", type=int, default=81)
    ap.add_argument("--timeout", type=float, default=10.0)
    ap.add_argument("--capture-count", type=int, default=30)
    ap.add_argument("--stream-frames", type=int, default=60)
    ap.add_argument("--out-dir", default=str(ROOT / "results/phase7_esp32cam"))
    ap.add_argument("--skip-stream", action="store_true")
    args = ap.parse_args()

    base = f"http://{args.host}:{args.control_port}"
    stream_url = f"http://{args.host}:{args.stream_port}/stream"
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    started = datetime.now().astimezone()
    summary: dict = {
        "started_at": started.isoformat(timespec="seconds"),
        "host": args.host,
        "stream_url": stream_url,
    }

    # 1) /status
    print(f"[1/3] GET {base}/status")
    try:
        body, ms = http_get(base + "/status", args.timeout)
        status = json.loads(body.decode("utf-8"))
        summary["status"] = {"ok": True, "http_ms": round(ms, 2), "data": status}
        print(json.dumps(status, ensure_ascii=False, indent=2))
    except (HTTPError, URLError, TimeoutError, ValueError) as e:
        summary["status"] = {"ok": False, "error": repr(e)}
        print("  /status 失败：", e)
        status = None

    # 2) /capture
    print(f"[2/3] GET {base}/capture × {args.capture_count}")
    capture_times: list[float] = []
    capture_rows: list[dict] = []
    capture_shapes: list[tuple[int, int]] = []
    capture_sample = None
    for i in range(args.capture_count):
        try:
            body, ms = http_get(base + "/capture", args.timeout)
            img = decode_jpeg(body)
            if img is None:
                raise ValueError("JPEG 解码失败")
            capture_times.append(ms)
            h, w = img.shape[:2]
            capture_shapes.append((w, h))
            capture_rows.append({"i": i, "ms": round(ms, 2), "bytes": len(body), "width": w, "height": h})
            if capture_sample is None:
                capture_sample = body
        except (HTTPError, URLError, TimeoutError, ValueError) as e:
            capture_rows.append({"i": i, "error": repr(e)})
            if i == 0:
                print("  /capture 失败：", e)
                break
    summary["capture"] = {
        "ok": bool(capture_times),
        "count": len(capture_times),
        **summarize_ms(capture_times),
        "width": capture_shapes[0][0] if capture_shapes else None,
        "height": capture_shapes[0][1] if capture_shapes else None,
    }
    if capture_times:
        print("  /capture:", summary["capture"])
        (out_dir / "capture_sample.jpg").write_bytes(capture_sample)
        with open(out_dir / "capture_probe.csv", "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=["i", "ms", "bytes", "width", "height", "error"])
            writer.writeheader()
            writer.writerows(capture_rows)

    # 3) MJPEG 流（OpenCV）
    if not args.skip_stream:
        print(f"[3/3] OpenCV GET {stream_url}")
        stream_result: dict = {"ok": False, "url": stream_url}
        t0 = time.perf_counter()
        cap = cv2.VideoCapture(stream_url)
        stream_result["open"] = bool(cap.isOpened())
        if cap.isOpened():
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            timestamps: list[float] = []
            intervals: list[float] = []
            first_frame_ms = None
            shapes: list[tuple[int, int]] = []
            stream_sample = None
            for i in range(args.stream_frames):
                ok, frame = cap.read()
                if not ok or frame is None:
                    stream_result["read_ok"] = False
                    break
                now = time.perf_counter()
                if first_frame_ms is None:
                    first_frame_ms = (now - t0) * 1000.0
                    stream_sample = frame
                if timestamps:
                    intervals.append((now - timestamps[-1]) * 1000.0)
                timestamps.append(now)
                shapes.append((frame.shape[1], frame.shape[0]))
            cap.release()
            stream_result.update({
                "read_ok": len(timestamps) > 0,
                "frames": len(timestamps),
                "first_frame_ms": round(first_frame_ms, 2) if first_frame_ms is not None else None,
                "mean_interval_ms": round(statistics.mean(intervals), 2) if intervals else None,
                "median_interval_ms": round(statistics.median(intervals), 2) if intervals else None,
                "approx_fps": round(1000.0 / statistics.mean(intervals), 2) if intervals else None,
                "width": shapes[0][0] if shapes else None,
                "height": shapes[0][1] if shapes else None,
                "ok": len(timestamps) > 0,
            })
            if stream_sample is not None:
                # 用 imencode + write_bytes，避免 OpenCV 在中文路径下静默写失败。
                ok, buf = cv2.imencode(".jpg", stream_sample)
                if ok:
                    (out_dir / "stream_sample.jpg").write_bytes(buf.tobytes())
            print("  stream:", {k: v for k, v in stream_result.items() if k not in ("url",)})
        else:
            stream_result["error"] = "OpenCV 打不开 MJPEG 流（可能缺 FFmpeg 网络支持）"
            print("  ", stream_result["error"])
        summary["stream"] = stream_result

    summary["finished_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
    (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("结果目录：", out_dir)


if __name__ == "__main__":
    main()
