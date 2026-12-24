# -*- coding: utf-8 -*-
"""阶段 4：给 HUD 演示视频配 TTS 旁白（合成语音，非真人）。

输入：HUD 演示视频 + 逐帧事件 CSV（由 tools/demo.py --events 生成）
输出：带旁白的 mp4。
用法（示例）：
  python tools/demo.py --reference data/curated/places365/s_shopfront/301_000.jpg ^
      --source dir --input data/sim/approach --name approach_slow --fps 4 ^
      --events results/demo/approach_slow_events.csv
  python tools/make_narrated_demo.py
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import subprocess
import wave
from pathlib import Path

import pyttsx3

ROOT = Path(__file__).resolve().parents[1]


def find_ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    cands = list(Path(r"C:\Users\LEGION\AppData\Local\Microsoft\WinGet\Packages").rglob("ffmpeg.exe"))
    if cands:
        return str(cands[0])
    raise SystemExit("找不到 ffmpeg，请先安装或把路径加入 PATH")


def synth(text, path, rate=200):
    if path.exists() and path.stat().st_size > 2000:
        return
    engine = pyttsx3.init()
    engine.setProperty("rate", rate)
    engine.save_to_file(text, str(path))
    engine.runAndWait()
    try:
        engine.stop()
    except Exception:
        pass


def dur(path):
    with wave.open(str(path)) as w:
        return w.getnframes() / float(w.getframerate())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default="results/demo/approach_slow.mp4")
    ap.add_argument("--events", default="results/demo/approach_slow_events.csv")
    ap.add_argument("--out", default="results/demo/approach_narrated.mp4")
    ap.add_argument("--audio-dir", default="results/demo/audio")
    ap.add_argument("--rate", type=int, default=200)
    args = ap.parse_args()
    video = ROOT / args.video
    ev_csv = ROOT / args.events
    out = ROOT / args.out
    audio_dir = ROOT / args.audio_dir
    audio_dir.mkdir(parents=True, exist_ok=True)
    if not video.exists():
        raise SystemExit("缺少视频：" + str(video))
    if not ev_csv.exists():
        raise SystemExit("缺少事件 CSV：" + str(ev_csv))

    events = []
    with open(ev_csv, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if (row.get("speech") or "").strip():
                events.append({"t": float(row["t"]), "speech": row["speech"]})
    if not events:
        raise SystemExit("事件 CSV 里没有播报文本")

    inputs = ["-i", str(video)]
    clips = []
    for i, ev in enumerate(events):
        wav = audio_dir / f"event_{i}.wav"
        synth(ev["speech"], wav, rate=args.rate)
        clips.append((wav, ev["t"], ev["speech"], dur(wav)))
        inputs += ["-i", str(wav)]

    n = len(clips)
    parts = [f"[0:v]tpad=stop_mode=clone:stop_duration=4[v]"]
    labels = []
    for i, (wav, t, text, d) in enumerate(clips):
        ms = int(round(t * 1000))
        parts.append(f"[{i + 1}:a]adelay={ms}:all=1[a{i}]")
        labels.append(f"[a{i}]")
    parts.append("".join(labels) + f"amix=inputs={n}:duration=longest:normalize=0[a]")
    fc = ";".join(parts)
    cmd = [find_ffmpeg(), "-y"] + inputs + [
        "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "128k", "-shortest", str(out),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(r.stderr[-2000:])
        raise SystemExit("ffmpeg 合成失败")
    print("输出：", out)
    for wav, t, text, d in clips:
        print(f"  t={t:.2f}s  dur={d:.2f}s  {text}")


if __name__ == "__main__":
    main()
