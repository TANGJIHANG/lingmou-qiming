# -*- coding: utf-8 -*-
"""整理开源数据集：Places365 店铺/门脸类 + CMP Facade 门脸图像与分割标注。

用法：python tools/prepare_dataset.py
输入：data/raw/*.parquet、data/raw/categories_places365.txt
输出：data/curated/places365/<class>/<label>_<i>.jpg + manifest.csv
      data/curated/cmp_facade/images、masks + manifest.csv
"""
import glob
import io
import os
import csv
import collections

import pyarrow.parquet as pq
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
OUT = os.path.join(ROOT, "data", "curated")


def load_places_labels():
    """label 序号 -> 类名，来自 categories_places365.txt。"""
    path = os.path.join(RAW, "categories_places365.txt")
    mapping = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) != 2:
                continue
            name, idx = parts
            name = name.lstrip("/").replace("/", "_")
            mapping[int(idx)] = name
    return mapping


def export_places():
    labels = load_places_labels()
    # 与“门脸/入口/走廊/店铺”相关的类别：按类名分词匹配（避免 indoor/outdoor 被 door 误伤）
    keys = {"shop", "store", "market", "entrance", "doorway", "door", "facade",
            "corridor", "mall", "building", "supermarket", "shopfront", "toyshop"}
    wanted = {}
    for i, n in labels.items():
        tokens = set(n.lower().split("_"))
        if tokens & keys or "shopfront" in n.lower():
            wanted[i] = n
    print("选中的 Places365 类别数:", len(wanted))
    print(", ".join(sorted(wanted.values())))

    outdir = os.path.join(OUT, "places365")
    os.makedirs(outdir, exist_ok=True)
    manifest = []
    counts = collections.Counter()
    for f in sorted(glob.glob(os.path.join(RAW, "places_train-*.parquet"))):
        pf = pq.ParquetFile(f)
        for gi in range(pf.num_row_groups):
            table = pf.read_row_group(gi, columns=["image", "label"])
            imgs = table.column("image").to_pylist()
            labs = table.column("label").to_pylist()
            for img, lab in zip(imgs, labs):
                if lab not in wanted:
                    continue
                cls = wanted[lab]
                cdir = os.path.join(outdir, cls)
                os.makedirs(cdir, exist_ok=True)
                n = counts[cls]
                counts[cls] += 1
                fname = "%03d_%03d.jpg" % (lab, n)
                fpath = os.path.join(cdir, fname)
                data = img["bytes"]
                with open(fpath, "wb") as fo:
                    fo.write(data)
                manifest.append([os.path.relpath(fpath, OUT).replace("\\", "/"),
                                 lab, cls])
    with open(os.path.join(outdir, "manifest.csv"), "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo)
        w.writerow(["path", "label", "class"])
        w.writerows(manifest)
    print("导出 Places365 图片:", len(manifest))
    for cls in sorted(counts):
        print("  %-28s %d" % (cls, counts[cls]))


def export_cmp():
    outdir = os.path.join(OUT, "cmp_facade")
    os.makedirs(os.path.join(outdir, "images"), exist_ok=True)
    with open(os.path.join(outdir, "manifest.csv"), "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo)
        w.writerow(["split", "index", "image", "mask", "size"])
        for split, fpat in (("train", "cmp_train-*.parquet"),
                            ("test", "cmp_test-*.parquet"),
                            ("eval", "cmp_eval-*.parquet")):
            files = sorted(glob.glob(os.path.join(RAW, fpat)))
            if not files:
                continue
            pf = pq.ParquetFile(files[0])
            table = pf.read()
            imgs = table.column("pixel_values").to_pylist()
            masks = table.column("label").to_pylist()
            for i, (im, mk) in enumerate(zip(imgs, masks)):
                ib = im["bytes"]
                mb = mk["bytes"]
                pil = Image.open(io.BytesIO(ib))
                size = pil.size
                img_ext = {"JPEG": ".jpg", "PNG": ".png"}.get(pil.format, ".png")
                iname = "%s_%03d%s" % (split, i, img_ext)
                if pil.format not in ("JPEG", "PNG"):
                    pil.convert("RGB").save(os.path.join(outdir, "images", iname))
                else:
                    with open(os.path.join(outdir, "images", iname), "wb") as fo:
                        fo.write(ib)
                mname = "%s_%03d.png" % (split, i)
                mdir = os.path.join(outdir, "masks")
                os.makedirs(mdir, exist_ok=True)
                with open(os.path.join(mdir, mname), "wb") as fo:
                    fo.write(mb)
                w.writerow([split, i, "images/" + iname, "masks/" + mname,
                            "%dx%d" % size])
    print("导出 CMP Facade 完成")


if __name__ == "__main__":
    export_places()
    export_cmp()
