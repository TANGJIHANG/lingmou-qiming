# -*- coding: utf-8 -*-
"""阶段 5 预研：单目深度 + 语义分割在门脸/室内图像上的可行性、时延与显存占用。

注意：这是“下一阶段技术路线”的离线可行性实验，不是产品指标：
  * 深度模型输出的是相对深度，未标定到米，不能直接当距离用；
  * 语义分割用的是 ADE20K 预训练模型，未在本项目场景上微调；
  * 结果只用于判断“值不值得上、需要多少算力”。
用法：python tools/phase5_prestudy.py
输出：results/phase5/ 下的叠加图、depth 图、summary.json
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/phase5"
DEPTH_ID = "depth-anything/Depth-Anything-V2-Small-hf"
SEG_ID = "nvidia/segformer-b0-finetuned-ade-512-512"


def load_models():
    from transformers import AutoImageProcessor, AutoModelForDepthEstimation
    from transformers import AutoModelForSemanticSegmentation
    d_proc = AutoImageProcessor.from_pretrained(DEPTH_ID)
    d_model = AutoModelForDepthEstimation.from_pretrained(DEPTH_ID)
    s_proc = AutoImageProcessor.from_pretrained(SEG_ID)
    s_model = AutoModelForSemanticSegmentation.from_pretrained(SEG_ID)
    return d_proc, d_model, s_proc, s_model


def to_rgb(path):
    img = Image.open(path).convert("RGB")
    return img


def run_depth(img, proc, model, device):
    inputs = proc(images=img, return_tensors="pt").to(device)
    with torch.inference_mode():
        out = model(**inputs)
    pred = out.predicted_depth  # [1, H', W']
    pred = F.interpolate(pred.unsqueeze(1), size=(img.height, img.width),
                         mode="bicubic", align_corners=False).squeeze().float()
    return pred.cpu().numpy()


def run_seg(img, proc, model, device):
    inputs = proc(images=img, return_tensors="pt").to(device)
    with torch.inference_mode():
        out = model(**inputs)
    logits = F.interpolate(out.logits, size=(img.height, img.width),
                           mode="bilinear", align_corners=False)
    pred = logits.argmax(dim=1)[0].cpu().numpy()
    return pred


def id2label(model):
    m = model.config.id2label
    out = {}
    for k, v in m.items():
        try:
            out[int(k)] = v
        except Exception:
            out[k] = v
    return out


def palette(n=160):
    rs = np.random.RandomState(7)
    return rs.randint(30, 235, size=(n, 3), dtype=np.uint8)


def save_seg_overlay(img, pred, labels, path, alpha=0.45):
    img_np = np.array(img)
    pal = palette()
    color = pal[np.clip(pred, 0, len(pal) - 1)]
    over = (img_np * (1 - alpha) + color * alpha).astype(np.uint8)
    Image.fromarray(over).save(path)


def save_depth(pred, path):
    p = pred - pred.min()
    p = p / max(1e-9, p.max())
    cm = plt.get_cmap("inferno")(p)
    Image.fromarray((cm[:, :, :3] * 255).astype(np.uint8)).save(path)


def bench(fn, device, warmup=2, repeats=5):
    for _ in range(warmup):
        fn()
    if device.type == "cuda":
        torch.cuda.synchronize()
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        if device.type == "cuda":
            torch.cuda.synchronize()
        times.append((time.perf_counter() - t0) * 1000.0)
    return {"median_ms": round(float(np.median(times)), 2),
            "mean_ms": round(float(np.mean(times)), 2),
            "min_ms": round(float(np.min(times)), 2),
            "n": repeats}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("device:", device, torch.cuda.get_device_name(0) if device.type == "cuda" else "")
    d_proc, d_model, s_proc, s_model = load_models()
    d_model.to(device).eval()
    s_model.to(device).eval()
    labels = id2label(s_model)

    images = [
        ("places_shopfront_301_000", ROOT / "data/curated/places365/s_shopfront/301_000.jpg"),
        ("places_shopfront_301_003", ROOT / "data/curated/places365/s_shopfront/301_003.jpg"),
        ("places_corridor_106_000", ROOT / "data/curated/places365/c_corridor/106_000.jpg"),
        ("places_doorway_123_000", ROOT / "data/curated/places365/d_doorway_outdoor/123_000.jpg"),
        ("cmp_eval_000", ROOT / "data/curated/cmp_facade/images/eval_000.png"),
        ("cmp_train_000", ROOT / "data/curated/cmp_facade/images/train_000.png"),
    ]
    seq_frames = [
        ("approach_frame_0006", ROOT / "data/sim/approach/frame_0006.jpg"),
        ("approach_frame_0020", ROOT / "data/sim/approach/frame_0020.jpg"),
        ("approach_frame_0040", ROOT / "data/sim/approach/frame_0040.jpg"),
    ]

    summary = {"device": str(device), "torch": torch.__version__,
               "depth_model": DEPTH_ID, "seg_model": SEG_ID,
               "note": "预研：深度为相对深度（未标定到米）；分割为 ADE20K 预训练；非产品指标。",
               "images": [], "bench": {}}

    # 基准（单张 480x640 左右的图）
    sample_path = images[0][1]
    sample_img = to_rgb(sample_path)
    try:
        if device.type == "cuda":
            torch.cuda.reset_peak_memory_stats()
        summary["bench"]["depth"] = bench(lambda: run_depth(sample_img, d_proc, d_model, device), device)
        if device.type == "cuda":
            summary["bench"]["depth"]["peak_vram_mb"] = round(torch.cuda.max_memory_allocated() / 1e6, 1)
        if device.type == "cuda":
            torch.cuda.reset_peak_memory_stats()
        summary["bench"]["seg"] = bench(lambda: run_seg(sample_img, s_proc, s_model, device), device)
        if device.type == "cuda":
            summary["bench"]["seg"]["peak_vram_mb"] = round(torch.cuda.max_memory_allocated() / 1e6, 1)
    except Exception as exc:  # 记录失败，不中断其它图
        summary["bench"]["error"] = repr(exc)

    def process_one(name, path):
        img = to_rgb(path)
        rec = {"name": name, "path": str(path.relative_to(ROOT)).replace("\\", "/"),
               "size": [img.width, img.height]}
        try:
            depth = run_depth(img, d_proc, d_model, device)
            save_depth(depth, OUT / f"depth_{name}.png")
            rec["depth_min"] = round(float(depth.min()), 3)
            rec["depth_max"] = round(float(depth.max()), 3)
            rec["depth_median"] = round(float(np.median(depth)), 3)
        except Exception as exc:
            rec["depth_error"] = repr(exc)
            depth = None
        try:
            pred = run_seg(img, s_proc, s_model, device)
            save_seg_overlay(img, pred, labels, OUT / f"seg_{name}.png")
            uniq, cnt = np.unique(pred, return_counts=True)
            top = sorted(zip(uniq.tolist(), cnt.tolist()), key=lambda x: -x[1])[:10]
            rec["seg_top"] = [{"id": int(i), "label": labels.get(int(i), str(i)),
                               "pixels": int(c), "fraction": round(c / pred.size, 4)}
                              for i, c in top]
            for kw in ("door", "windowpane", "building", "wall", "floor", "ceiling",
                       "shop", "store", "signboard", "step", "stairs", "railing",
                       "column", "awning", "canopy", "blind"):
                ids = [i for i, l in labels.items() if kw in str(l).lower()]
                for i in ids:
                    m = pred == i
                    if m.any():
                        ys, xs = np.where(m)
                        rec.setdefault("interests", {})[labels[i]] = {
                            "pixels": int(m.sum()),
                            "fraction": round(float(m.mean()), 4),
                            "bbox": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
                            "depth_median_rel": (None if depth is None else round(float(np.median(depth[m])), 3)),
                        }
        except Exception as exc:
            rec["seg_error"] = repr(exc)
        return rec

    for name, path in images:
        rec = process_one(name, path)
        summary["images"].append(rec)
        print("完成：", name)

    summary["sequence_frames"] = []
    for name, path in seq_frames:
        if not path.exists():
            continue
        rec = process_one(name, path)
        summary["sequence_frames"].append(rec)
        print("完成：", name)

    with open(OUT / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print("写出：", OUT / "summary.json")
    print(json.dumps(summary["bench"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
