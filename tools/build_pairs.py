# -*- coding: utf-8 -*-
"""阶段 1：由 Places365 门脸/店铺类图像构造配对测试集。

- 正样本：同一张图做透视/缩放/旋转/亮度/模糊/JPEG 扰动，模拟“同一门脸、换视角和光照”
- 难负样本：同类不同图（相似门脸，最难的干扰）
- 易负样本：不同类（如 shopfront vs corridor）

划分：每类按固定种子打乱后前 50% 为 tune（调阈值），后 50% 为 test（只用于报告）。
输出：data/pairs/queries/*.jpg、data/annotations/pairs.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT))
from src.imgio import imread, imwrite  # noqa: E402
DEFAULT_CLASSES = ["s_shopfront", "b_building_facade", "d_doorway_outdoor",
                   "e_entrance_hall", "c_corridor"]


def load_items(curated_dir: Path):
    items = {}
    with open(curated_dir / "manifest.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            items.setdefault(row["class"], []).append(row["path"])
    return items


def split_classes(items, classes, rng):
    """返回 {split: {cls: [path...]}}，每类各半，路径已转绝对。"""
    out = {"tune": {}, "test": {}}
    for cls in classes:
        paths = sorted(items.get(cls, []))
        rng.shuffle(paths)
        half = len(paths) // 2
        out["tune"][cls] = [str(ROOT / "data/curated" / p) for p in paths[:half]]
        out["test"][cls] = [str(ROOT / "data/curated" / p) for p in paths[half:]]
    return out


def apply_transform(img, rng):
    """对参考图做随机扰动生成查询图。返回 (query_bgr, 参数字典)。"""
    h, w = img.shape[:2]
    p = {}
    # 1) 缩放：60% 拉近（裁切后放大），40% 拉远（缩小后复制边界填充）
    if rng.random() < 0.6:
        f = rng.uniform(0.72, 0.98)
        cw, ch = max(8, int(w * f)), max(8, int(h * f))
        x0 = rng.randint(0, w - cw)
        y0 = rng.randint(0, h - ch)
        q = cv2.resize(img[y0:y0 + ch, x0:x0 + cw], (w, h), interpolation=cv2.INTER_LINEAR)
        p["zoom"] = {"mode": "crop", "scale": round(f, 3), "x0": x0, "y0": y0}
    else:
        f = rng.uniform(0.55, 0.9)
        nw, nh = max(8, int(w * f)), max(8, int(h * f))
        small = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
        pad_x, pad_y = w - nw, h - nh
        left = rng.randint(0, pad_x)
        top = rng.randint(0, pad_y)
        q = cv2.copyMakeBorder(small, top, pad_y - top, left, pad_x - left,
                               cv2.BORDER_REPLICATE)
        p["zoom"] = {"mode": "pad", "scale": round(f, 3), "dx": left, "dy": top}
    # 2) 透视抖动
    j = 0.04 * min(w, h)
    src = np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
    dst = src + np.float32([[rng.uniform(-j, j), rng.uniform(-j, j)] for _ in range(4)])
    H = cv2.getPerspectiveTransform(src, dst)
    q = cv2.warpPerspective(q, H, (w, h), borderMode=cv2.BORDER_REPLICATE)
    p["persp_jitter"] = round(j, 2)
    # 3) 小角度旋转
    ang = rng.uniform(-8, 8)
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1.0)
    q = cv2.warpAffine(q, M, (w, h), borderMode=cv2.BORDER_REPLICATE)
    p["rotate"] = round(ang, 2)
    # 4) 亮度/对比度
    alpha = rng.uniform(0.85, 1.15)
    beta = rng.uniform(-18, 18)
    q = np.clip(q.astype(np.float32) * alpha + beta, 0, 255).astype(np.uint8)
    p["gain"] = [round(alpha, 3), round(beta, 2)]
    # 5) 模糊
    if rng.random() < 0.5:
        sigma = rng.uniform(0.4, 1.2)
        k = int(2 * round(2 * sigma) + 1)
        q = cv2.GaussianBlur(q, (k, k), sigma)
        p["blur_sigma"] = round(sigma, 2)
    # 6) 噪声
    if rng.random() < 0.4:
        sn = rng.uniform(1.0, 6.0)
        nrng = np.random.default_rng(rng.randrange(1 << 32))
        q = np.clip(q.astype(np.float32) + nrng.normal(0, sn, q.shape), 0, 255).astype(np.uint8)
        p["noise_sigma"] = round(sn, 2)
    # 7) JPEG 再压缩
    qj = rng.randint(70, 95)
    ok, buf = cv2.imencode(".jpg", q, [int(cv2.IMWRITE_JPEG_QUALITY), qj])
    if ok:
        q = cv2.imdecode(buf, cv2.IMREAD_COLOR)
    p["jpeg_quality"] = qj
    return q, p


def rel(p: str) -> str:
    return str(Path(p).resolve().relative_to(ROOT)).replace("\\", "/")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--classes", default=",".join(DEFAULT_CLASSES))
    ap.add_argument("--neg-per-class", type=int, default=30, help="每类每划分的难负样本对数")
    ap.add_argument("--easy-neg", type=int, default=40, help="每个划分的易负样本对数")
    ap.add_argument("--seed", type=int, default=20261215)
    ap.add_argument("--out-dir", default="data/pairs")
    ap.add_argument("--manifest", default="data/annotations/pairs.csv")
    args = ap.parse_args()

    classes = [c.strip() for c in args.classes.split(",") if c.strip()]
    curated = ROOT / "data/curated/places365"
    items = load_items(curated)
    missing = [c for c in classes if c not in items]
    if missing:
        raise SystemExit(f"curated 中缺少类别：{missing}")

    rng_split = random.Random(args.seed)
    splits = split_classes(items, classes, rng_split)

    query_dir = ROOT / args.out_dir / "queries"
    query_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = ROOT / args.manifest
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    pos_idx = 0

    # ---- 正样本：每张参考图 1 个扰动查询 ----
    for split in ("tune", "test"):
        for cls, paths in splits[split].items():
            for ref_path in paths:
                img = imread(ref_path)
                if img is None:
                    print("读图失败，跳过：", ref_path)
                    continue
                seed = args.seed + 100000 + pos_idx
                q, params = apply_transform(img, random.Random(seed))
                qname = f"pos_{pos_idx:05d}.jpg"
                qpath = query_dir / qname
                imwrite(str(qpath), q, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
                rows.append({
                    "pair_id": f"p{pos_idx:05d}",
                    "split": split,
                    "type": "positive",
                    "label": 1,
                    "ref_path": rel(ref_path),
                    "query_path": rel(str(qpath)),
                    "ref_class": cls,
                    "query_class": cls,
                    "transform": json.dumps(params, ensure_ascii=False),
                    "seed": seed,
                })
                pos_idx += 1

    # ---- 难负样本：同类不同图 ----
    rng = random.Random(args.seed + 1)
    neg_idx = 0
    for split in ("tune", "test"):
        for cls in classes:
            paths = splits[split][cls]
            possible = [(i, j) for i in range(len(paths)) for j in range(i + 1, len(paths))]
            if len(possible) < args.neg_per_class:
                chosen = possible
            else:
                chosen = rng.sample(possible, args.neg_per_class)
            for i, j in chosen:
                rows.append({
                    "pair_id": f"n{neg_idx:05d}",
                    "split": split,
                    "type": "hard_negative",
                    "label": 0,
                    "ref_path": rel(paths[i]),
                    "query_path": rel(paths[j]),
                    "ref_class": cls,
                    "query_class": cls,
                    "transform": "",
                    "seed": args.seed,
                })
                neg_idx += 1

    # ---- 易负样本：不同类 ----
    rng = random.Random(args.seed + 2)
    for split in ("tune", "test"):
        for k in range(args.easy_neg):
            c1, c2 = rng.sample(classes, 2)
            p1 = rng.choice(splits[split][c1])
            p2 = rng.choice(splits[split][c2])
            rows.append({
                "pair_id": f"e{neg_idx:05d}",
                "split": split,
                "type": "easy_negative",
                "label": 0,
                "ref_path": rel(p1),
                "query_path": rel(p2),
                "ref_class": c1,
                "query_class": c2,
                "transform": "",
                "seed": args.seed,
            })
            neg_idx += 1

    cols = ["pair_id", "split", "type", "label", "ref_path", "query_path",
            "ref_class", "query_class", "transform", "seed"]
    with open(manifest_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    from collections import Counter
    cnt = Counter((r["split"], r["type"]) for r in rows)
    print("已写入：", manifest_path)
    print("总配对数：", len(rows))
    for key in sorted(cnt):
        print("  %-6s %-15s %d" % (key[0], key[1], cnt[key]))
    print("查询图保存于：", query_dir)


if __name__ == "__main__":
    main()
