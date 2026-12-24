# -*- coding: utf-8 -*-
"""阶段 1 基线：在配对测试集上评估 ORB/SIFT + 单应性匹配，选阈值并输出指标。

用法：python tools/run_baseline.py --methods ORB,SIFT
输出：results/baseline/pairs_<method>.csv
      results/baseline/summary.json
      results/figures/baseline_*  (ROC、分数分布)
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import yaml
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import roc_auc_score, roc_curve

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.matcher import TargetMatcher  # noqa: E402
from src.imgio import imread  # noqa: E402


def resolve(p: str) -> Path:
    p = Path(p)
    return p if p.is_absolute() else ROOT / p


def load_cfg():
    with open(ROOT / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def metrics_at(df: pd.DataFrame, T: int) -> dict:
    pred = (df["homography_ok"].astype(bool) & (df["n_inliers"] >= T)).astype(int)
    y = df["label"].astype(int)
    tp = int(((pred == 1) & (y == 1)).sum())
    fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum())
    tn = int(((pred == 0) & (y == 0)).sum())
    tpr = tp / max(1, tp + fn)
    fpr = fp / max(1, fp + tn)
    prec = tp / max(1, tp + fp)
    rec = tpr
    f1 = 2 * prec * rec / max(1e-12, prec + rec)
    acc = (tp + tn) / max(1, len(df))
    return {"threshold": int(T), "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "tpr": round(tpr, 4), "fpr": round(fpr, 4), "precision": round(prec, 4),
            "recall": round(rec, 4), "f1": round(f1, 4), "accuracy": round(acc, 4),
            "youden": round(tpr - fpr, 4)}


def pick_threshold(df_tune: pd.DataFrame) -> dict:
    """在 tune 上按 Youden J 选阈值；并列时取更大的阈值（更保守）。"""
    scores = df_tune["n_inliers"].astype(int).values
    cand = sorted(set(scores[scores > 0].tolist()) | {1})
    best = None
    for T in cand:
        m = metrics_at(df_tune, T)
        key = (m["youden"], m["f1"], -T)
        if best is None or key > (best[0], best[1], -best[2]):
            best = (m["youden"], m["f1"], T, m)
    return best[3]


def run_method(method: str, cfg: dict, manifest: pd.DataFrame, max_side: int = 0):
    matcher = TargetMatcher(method, cfg)
    cache: dict[str, object] = {}
    feat_times = []
    rows = []
    t_all = time.perf_counter()
    for _, r in manifest.iterrows():
        ref_path = str(resolve(r["ref_path"]))
        qry_path = str(resolve(r["query_path"]))
        for p in (ref_path, qry_path):
            if p not in cache:
                img = imread(p, cv2.IMREAD_COLOR)
                if img is None:
                    raise RuntimeError("读图失败: " + p)
                if max_side and max(img.shape[:2]) > max_side:
                    scale = max_side / float(max(img.shape[:2]))
                    img = cv2.resize(img, (max(8, int(round(img.shape[1] * scale))),
                                           max(8, int(round(img.shape[0] * scale)))),
                                     interpolation=cv2.INTER_AREA)
                t0 = time.perf_counter()
                cache[p] = matcher.features(img)
                feat_times.append((time.perf_counter() - t0) * 1000.0)
        res = matcher.match(cache[ref_path], cache[qry_path])
        if len(rows) % 100 == 0:
            print(f"[{method}] {len(rows)}/{len(manifest)} 对已完成", flush=True)
        rows.append({
            "pair_id": r["pair_id"], "split": r["split"], "type": r["type"],
            "label": int(r["label"]), "ref_path": r["ref_path"], "query_path": r["query_path"],
            "ref_class": r["ref_class"], "query_class": r["query_class"],
            "n_kp_ref": len(cache[ref_path].kp), "n_kp_query": len(cache[qry_path].kp),
            "n_good": res["n_good"], "n_inliers": res["n_inliers"],
            "inlier_ratio": round(res["inlier_ratio"], 4),
            "homography_ok": res["homography_ok"],
            "reproj_err": None if res["reproj_err"] is None else round(res["reproj_err"], 3),
            "box_width": res["box_width"], "clipped": res["clipped"],
            "match_ms": round(res["match_ms"], 3),
        })
    df = pd.DataFrame(rows)
    print(f"[{method}] {len(df)} 对，用时 {time.perf_counter() - t_all:.1f}s")

    tune = df[df["split"] == "tune"]
    test = df[df["split"] == "test"]
    thr = pick_threshold(tune)
    T = thr["threshold"]

    def auc_of(d):
        scores = d["n_inliers"].astype(float)
        y = d["label"].astype(int)
        if y.nunique() < 2:
            return None
        return round(float(roc_auc_score(y, scores)), 4)

    summary = {
        "method": method,
        "n_pairs": int(len(df)),
        "input_max_side_px": int(max_side) if max_side else None,
        "score_definition": "n_inliers：RANSAC 单应性内点数（不满足 ratio test 的点不计）",
        "feature_extract_ms": {
            "n_images": len(feat_times),
            "median": round(float(np.median(feat_times)), 2),
            "mean": round(float(np.mean(feat_times)), 2),
        },
        "match_ms": {
            "median": round(float(df["match_ms"].median()), 2),
            "p95": round(float(df["match_ms"].quantile(0.95)), 2),
            "mean": round(float(df["match_ms"].mean()), 2),
        },
        "threshold_selection": "tune 划分上最大化 Youden J（并列取更大阈值）",
        "selected_threshold": int(T),
        "tune": metrics_at(tune, T),
        "test": metrics_at(test, T),
        "auc": {"tune": auc_of(tune), "test": auc_of(test)},
        "class_counts": {"positives": int((df["label"] == 1).sum()),
                         "negatives": int((df["label"] == 0).sum())},
        "notes": "输入图统一缩放到最长边 ≤ 512 px 后提特征；本机 CPU；时延只含特征匹配/RANSAC，不含采集与语音播报，不等于端到端时延。",
    }
    return df, summary


def plot_score_hist(df_by_method: dict):
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for method, df in df_by_method.items():
        test = df[df["split"] == "test"]
        pos = test[test["label"] == 1]["n_inliers"].values
        neg = test[test["label"] == 0]["n_inliers"].values
        bins = np.linspace(0, max(30, np.percentile(np.concatenate([pos, neg]), 99)), 40)
        ax.hist(pos, bins=bins, alpha=0.55, label=f"{method} 正样本", density=True)
        ax.hist(neg, bins=bins, alpha=0.55, label=f"{method} 负样本", density=True)
    ax.set_yscale("log")
    ax.set_xlabel("n_inliers（测试集）")
    ax.set_ylabel("密度（对数）")
    ax.set_title("匹配分数分布：正样本 vs 负样本（离线）")
    ax.legend(fontsize=8)
    fig.tight_layout()
    out = ROOT / "results/figures/baseline_score_hist.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print("图：", out)


def plot_roc(df_by_method: dict):
    fig, ax = plt.subplots(figsize=(5.2, 5))
    for method, df in df_by_method.items():
        test = df[df["split"] == "test"]
        fpr, tpr, _ = roc_curve(test["label"], test["n_inliers"])
        auc = roc_auc_score(test["label"], test["n_inliers"])
        ax.plot(fpr, tpr, label=f"{method} (AUC={auc:.3f})")
    ax.plot([0, 1], [0, 1], "k--", lw=0.8)
    ax.set_xlabel("FPR")
    ax.set_ylabel("TPR")
    ax.set_title("ROC（测试集；离线）")
    ax.legend(fontsize=8)
    fig.tight_layout()
    out = ROOT / "results/figures/baseline_roc.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print("图：", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--methods", default="ORB,SIFT")
    ap.add_argument("--manifest", default="data/annotations/pairs.csv")
    ap.add_argument("--max-side", type=int, default=512,
                    help="把所有输入图短边以上最长边限制到该像素再提特征；0 表示不缩放")
    args = ap.parse_args()
    cfg = load_cfg()
    manifest = pd.read_csv(ROOT / args.manifest)
    out_dir = ROOT / "results/baseline"
    out_dir.mkdir(parents=True, exist_ok=True)

    summaries = []
    dfs = {}
    for method in [m.strip().upper() for m in args.methods.split(",") if m.strip()]:
        df, summary = run_method(method, cfg, manifest, max_side=args.max_side)
        df.to_csv(out_dir / f"pairs_{method}.csv", index=False)
        summaries.append(summary)
        dfs[method] = df
        print(f"[{method}] 阈值={summary['selected_threshold']}  "
              f"test TPR={summary['test']['tpr']} FPR={summary['test']['fpr']} "
              f"AUC={summary['auc']['test']}" if summary['auc']['test'] is not None else "")

    with open(out_dir / "summary.json", "w", encoding="utf-8") as f:
        json.dump({"methods": summaries}, f, ensure_ascii=False, indent=2)
    plot_score_hist(dfs)
    plot_roc(dfs)
    print("完成：", out_dir / "summary.json")


if __name__ == "__main__":
    main()
