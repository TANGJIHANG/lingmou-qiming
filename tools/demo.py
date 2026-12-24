# -*- coding: utf-8 -*-
"""阶段 2：PC 版 HUD 演示程序（摄像头 / 网络摄像头 / 视频 / 图片目录 / 单张图片）。

用法示例：
  python tools/demo.py --reference data/curated/places365/s_shopfront/301_000.jpg \
      --source image --input data/pairs/queries/pos_00000.jpg --speak --no-display
  python tools/demo.py --reference <ref.jpg> --source webcam --speak
  python tools/demo.py --reference <ref.jpg> --source webcam --cam-index 1
  python tools/demo.py --reference <ref.jpg> --source stream \
      --input http://192.168.4.1:81/stream

演示程序只做“识别—定位—引导”的离线/桌面演示：
  * 画面目标框、匹配分数、方位、距离、状态实时叠加在 HUD 上；
  * 语音走 pyttsx3（--speak 开启，--no-speak 关闭）；
  * 不包含避障、建图、路径规划。
"""
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.matcher import TargetMatcher, enroll_image, reference_to_features  # noqa: E402
from src.imgio import imread, imwrite  # noqa: E402
from src.gating import GatingFilter  # noqa: E402
from src.guide_state import GuideStateMachine  # noqa: E402
from src.tts import Speaker  # noqa: E402

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\simsun.ttc",
]


def get_font(size: int = 20, bold: bool = False):
    candidates = []
    if bold:
        candidates += [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf"]
    candidates += FONT_CANDIDATES
    for f in candidates:
        if Path(f).exists():
            try:
                return ImageFont.truetype(f, size)
            except Exception:
                pass
    return ImageFont.load_default()


STATE_COLOR = {
    "idle": (150, 150, 150),
    "searching": (60, 80, 220),
    "uncertain": (0, 140, 255),
    "guiding": (40, 180, 60),
    "arrived": (0, 200, 200),
}
STATE_ZH = {"idle": "待机", "searching": "正在重新寻找", "uncertain": "不确定",
            "guiding": "引导中", "arrived": "已到达"}
DIRECTION_ZH = {"left": "左前方", "front": "正前方", "right": "右前方"}


def draw_hud(frame, res, decision, event, last_speech, mode="debug"):
    if mode == "clean":
        return draw_hud_clean(frame, res, decision, event, last_speech)
    img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    pil = Image.fromarray(img)
    draw = ImageDraw.Draw(pil)
    font = get_font(20)
    small = get_font(15)
    color = STATE_COLOR.get(event.state, (100, 100, 100))
    # 目标框（仅单帧有效匹配时绘制）
    if res.get("box") is not None and decision.match_valid:
        x1, y1, x2, y2 = [int(v) for v in res["box"]]
        if x2 > x1 and y2 > y1:
            draw.rectangle([x1, y1, x2, y2], outline=color, width=3)
            if res.get("box_width"):
                draw.text((x1 + 4, max(0, y1 - 20)),
                          f"inliers={res.get('n_inliers', 0)}", fill=color, font=small)
    # 左上状态面板
    lines = [
        f"STATE {event.state.upper()}   inliers={res.get('n_inliers', 0)}   ratio={res.get('inlier_ratio', 0):.2f}",
        f"bearing={decision.bearing_deg if decision.bearing_deg is None else round(decision.bearing_deg, 1)}   "
        f"distance={decision.distance_m if decision.distance_m is None else round(decision.distance_m, 2)} m",
        f"reason={event.reason}",
    ]
    y = 8
    for line in lines:
        draw.rectangle([8, y, 8 + 620, y + 22], fill=(0, 0, 0))
        draw.text((12, y + 2), line, fill=(255, 255, 255), font=small)
        y += 24
    # 底部字幕
    if last_speech:
        draw.rectangle([0, pil.height - 40, pil.width, pil.height], fill=(0, 0, 0))
        draw.text((12, pil.height - 34), last_speech, fill=(255, 255, 255), font=font)
    return cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)


def draw_hud_clean(frame, res, decision, event, last_speech):
    """给答辩/演示用的简洁界面：状态、目标框与语音字幕，不显示调试数值。"""
    img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    base = Image.fromarray(img).convert("RGBA")
    W, H = base.size
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    color = STATE_COLOR.get(event.state, (100, 100, 100))
    if res.get("box") is not None and decision.match_valid:
        x1, y1, x2, y2 = [int(v) for v in res["box"]]
        if x2 > x1 and y2 > y1:
            od.rectangle([x1 - 2, y1 - 2, x2 + 2, y2 + 2],
                         outline=tuple(color) + (235,), width=7)
    # 左上状态卡
    state_txt = STATE_ZH.get(event.state, event.state)
    if event.state == "uncertain":
        sub = "低置信度，请先停下"
    elif decision.distance_ok and decision.distance_m is not None:
        side = DIRECTION_ZH.get(decision.direction or "", "")
        sub = f"{side} · 约 {max(1, int(round(decision.distance_m)))} 米"
    elif event.state == "searching":
        sub = "目标丢失，请慢慢转动"
    elif event.state == "idle":
        sub = "未检测到目标"
    else:
        sub = ""
    f_state, f_sub = get_font(30, True), get_font(19)
    od.rounded_rectangle([20, 20, 372, 142], radius=18, fill=(10, 20, 30, 200))
    od.text((40, 32), state_txt, font=f_state, fill=(255, 255, 255, 255))
    if sub:
        od.text((40, 88), sub, font=f_sub, fill=(214, 228, 240, 255))
    # 右上品牌
    od.rounded_rectangle([W - 164, 20, W - 20, 62], radius=16, fill=(10, 20, 30, 170))
    od.text((W - 150, 28), "灵眸启明", font=get_font(20, True), fill=(255, 255, 255, 255))
    # 底部字幕
    if last_speech:
        f_cap = get_font(24)
        od.rectangle([0, H - 66, W, H], fill=(10, 20, 30, 205))
        od.text((22, H - 50), last_speech, font=f_cap, fill=(245, 249, 252, 255))
    out = Image.alpha_composite(base, overlay).convert("RGB")
    return cv2.cvtColor(np.array(out), cv2.COLOR_RGB2BGR)


def resolve(p: str) -> Path:
    p = Path(p)
    return p if p.is_absolute() else ROOT / p


def fit_width(frame, target_w: int):
    h, w = frame.shape[:2]
    if target_w <= 0 or w == target_w:
        return frame
    nh = int(round(h * target_w / w))
    return cv2.resize(frame, (target_w, nh), interpolation=cv2.INTER_AREA)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reference", required=True, help="目标门脸的参考照片（整幅图作为目标区域）")
    ap.add_argument("--source", choices=["image", "dir", "video", "webcam", "stream"], default="image")
    ap.add_argument("--input", default="",
                    help="image/视频路径、图片目录或 stream URL；webcam 不用填")
    ap.add_argument("--config", default=str(ROOT / "config.yaml"))
    ap.add_argument("--out-dir", default=str(ROOT / "results/demo"))
    ap.add_argument("--name", default="demo")
    ap.add_argument("--speak", dest="speak", action="store_true", default=False)
    ap.add_argument("--display", dest="display", action="store_true", default=False)
    ap.add_argument("--fps", type=float, default=10.0, help="dir/video 回放时的虚拟帧率")
    ap.add_argument("--max-frames", type=int, default=0)
    ap.add_argument("--cam-index", type=int, default=0,
                    help="摄像头索引；0 通常是内置摄像头，外接 USB Camera 可能是 1")
    ap.add_argument("--events", default="", help="可选：把逐帧状态/播报写入 CSV")
    ap.add_argument("--min-interval", type=float, default=None,
                    help="可选：覆盖 guide.min_speech_interval_s（演示节奏用）")
    ap.add_argument("--hud-mode", choices=["debug", "clean"], default="debug",
                    help="debug=显示匹配数值；clean=答辩用简洁界面")
    args = ap.parse_args()

    with open(resolve(args.config), encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    if args.min_interval is not None:
        cfg["guide"]["min_speech_interval_s"] = args.min_interval
    matcher_cfg = cfg
    matcher = TargetMatcher(cfg["matching"]["method"], matcher_cfg)
    ref_img = imread(str(resolve(args.reference)))
    if ref_img is None:
        raise SystemExit("读不到参考图：" + args.reference)
    enrolled = enroll_image(matcher, ref_img)
    ref_feat = reference_to_features(enrolled)
    ref_w = enrolled["target_box"][2] - enrolled["target_box"][0]
    ref_iw = enrolled["image_size"][0]
    gate = GatingFilter(cfg, ref_box_width_px=ref_w,
                        ref_distance_m=cfg["camera"]["reference_distance_m"],
                        ref_image_width_px=ref_iw)
    machine = GuideStateMachine(cfg)
    speaker = Speaker(enabled=args.speak)
    out_dir = resolve(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    proc_ms = []
    event_rows = []

    def process(frame, frame_idx, now, out_writer=None):
        t0 = time.perf_counter()
        res = matcher.match(ref_feat, matcher.features(frame))
        decision = gate.update(res, frame_idx=frame_idx, image_width=frame.shape[1])
        event = machine.update(decision, frame_idx=frame_idx, now=now)
        proc_ms.append((time.perf_counter() - t0) * 1000.0)
        event_rows.append({
            "frame": frame_idx, "t": round(now, 3), "state": event.state,
            "speech": event.speech or "", "n_inliers": res.get("n_inliers", 0),
            "bearing_deg": decision.bearing_deg, "distance_m": decision.distance_m,
        })
        if event.speech:
            print(f"[{frame_idx:04d}] {event.state}: {event.speech}  (inliers={res['n_inliers']})")
            speaker.say(event.speech)
        last = event.speech or getattr(process, "_last", None)
        if event.speech:
            process._last = event.speech
        return res, decision, event, last

    if args.source == "image":
        frame = fit_width(ref_img if not args.input else imread(str(resolve(args.input))),
                          int(cfg["camera"]["width_px"]))
        if frame is None:
            raise SystemExit("读不到输入图：" + args.input)
        res, decision, event, last = process(frame, 0, 0.0)
        hud = draw_hud(frame, res, decision, event, last, mode=args.hud_mode)
        out = out_dir / f"{args.name}.jpg"
        imwrite(str(out), hud)
        print("输出：", out)

    else:
        if args.source == "webcam":
            cap = cv2.VideoCapture(args.cam_index)
            fps = 15.0
            source_desc = f"webcam[{args.cam_index}]"
            if not cap.isOpened():
                raise SystemExit(f"打不开摄像头索引 {args.cam_index}；可用 --cam-index 换一个")
        elif args.source == "stream":
            if not args.input:
                raise SystemExit("--source stream 需要 --input http://... 的 MJPEG 地址")
            cap = cv2.VideoCapture(args.input)
            fps = 15.0
            source_desc = f"stream:{args.input}"
            if not cap.isOpened():
                raise SystemExit("打不开网络视频流：" + args.input)
            # 让 OpenCV 不要积压太多旧帧；部分后端不支持这个属性，忽略即可。
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        else:
            src_path = resolve(args.input)
            if args.source == "dir":
                frames = sorted([p for p in src_path.iterdir()
                                 if p.suffix.lower() in (".jpg", ".jpeg", ".png")])
                if not frames:
                    raise SystemExit("目录里没有图片：" + str(src_path))
                fps = args.fps
                source_desc = f"dir:{src_path}"
            else:
                tmp = Path(tempfile.gettempdir()) / ("lm_demo_src" + src_path.suffix)
                shutil.copy2(src_path, tmp)  # 规避 opencv 在中文路径下读视频的问题
                cap = cv2.VideoCapture(str(tmp))
                fps = cap.get(cv2.CAP_PROP_FPS) or 10.0
                source_desc = f"video:{src_path}"
                if not cap.isOpened():
                    raise SystemExit("打不开视频：" + str(src_path))
            if args.source == "dir":
                cap = None

        writer = None
        tmp_video = None
        idx = 0
        t_start = time.time()
        while True:
            if args.source == "dir":
                if idx >= len(frames):
                    break
                frame = fit_width(imread(str(frames[idx])), int(cfg["camera"]["width_px"]))
                if frame is None:
                    idx += 1
                    continue
            else:
                ok, frame = cap.read()
                if not ok:
                    break
                frame = fit_width(frame, int(cfg["camera"]["width_px"]))
            if args.max_frames and idx >= args.max_frames:
                break
            live_source = args.source in ("webcam", "stream")
            now = time.time() - t_start if live_source else idx / fps
            res, decision, event, last = process(frame, idx, now)
            hud = draw_hud(frame, res, decision, event, last, mode=args.hud_mode)
            if writer is None:
                tmp_video = Path(tempfile.gettempdir()) / ("lm_demo_out_" + str(int(time.time())) + ".mp4")
                writer = cv2.VideoWriter(str(tmp_video), cv2.VideoWriter_fourcc(*"mp4v"), fps,
                                         (hud.shape[1], hud.shape[0]))
            writer.write(hud)
            if args.display:
                cv2.imshow("Lingmou - HUD (q to quit)", hud)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
            idx += 1
        if writer is not None:
            writer.release()
            out = out_dir / f"{args.name}.mp4"
            shutil.move(str(tmp_video), str(out))
            print("输出视频：", out)
        if args.source in ("webcam", "stream"):
            cap.release()
        if args.display:
            cv2.destroyAllWindows()
        print(f"来源 {source_desc}，处理 {idx} 帧")

    if proc_ms:
        arr = np.asarray(proc_ms)
        print(f"每帧计算耗时（特征提取+匹配+门控+状态机，不含采集/显示/TTS）: "
              f"median={np.median(arr):.1f}ms  p95={np.percentile(arr, 95):.1f}ms  n={len(arr)}")
    if args.events and event_rows:
        import csv
        ev_path = resolve(args.events)
        ev_path.parent.mkdir(parents=True, exist_ok=True)
        with open(ev_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(event_rows[0].keys()))
            w.writeheader()
            w.writerows(event_rows)
        print("事件记录：", ev_path)


if __name__ == "__main__":
    main()
