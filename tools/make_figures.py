# -*- coding: utf-8 -*-
"""从 results 里的 CSV 重新画图（统一使用中文字体，可重复执行）。"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import roc_curve, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results/figures"

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def load_baseline():
    dfs = {}
    for p in sorted((ROOT / "results/baseline").glob("pairs_*.csv")):
        method = p.stem.replace("pairs_", "")
        dfs[method] = pd.read_csv(p)
    return dfs


def plot_score_hist(dfs):
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for method, df in dfs.items():
        test = df[df["split"] == "test"]
        pos = test[test["label"] == 1]["n_inliers"].values
        neg = test[test["label"] == 0]["n_inliers"].values
        hi = max(30, np.percentile(np.concatenate([pos, neg]), 99))
        bins = np.linspace(0, hi, 40)
        ax.hist(pos, bins=bins, alpha=0.55, label=f"{method} 正样本", density=True)
        ax.hist(neg, bins=bins, alpha=0.55, label=f"{method} 负样本", density=True)
    ax.set_yscale("log")
    ax.set_xlabel("n_inliers（测试集）")
    ax.set_ylabel("密度（对数）")
    ax.set_title("匹配分数分布：正样本 vs 负样本（离线）")
    ax.legend(fontsize=8)
    fig.tight_layout()
    out = FIG / "baseline_score_hist.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print("图：", out)


def plot_roc(dfs):
    fig, ax = plt.subplots(figsize=(5.2, 5))
    for method, df in dfs.items():
        test = df[df["split"] == "test"]
        fpr, tpr, _ = roc_curve(test["label"], test["n_inliers"])
        auc = roc_auc_score(test["label"], test["n_inliers"])
        ax.plot(fpr, tpr, label=f"{method} (AUC={auc:.4f})")
    ax.plot([0, 1], [0, 1], "k--", lw=0.8)
    ax.set_xlabel("FPR")
    ax.set_ylabel("TPR")
    ax.set_title("ROC（测试集；离线）")
    ax.legend(fontsize=8)
    fig.tight_layout()
    out = FIG / "baseline_roc.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print("图：", out)


def plot_inlier_box(dfs):
    fig, ax = plt.subplots(figsize=(7, 4.2))
    labels = []
    data = []
    for method, df in dfs.items():
        test = df[df["split"] == "test"]
        for t in ["positive", "hard_negative", "easy_negative"]:
            data.append(test[test["type"] == t]["n_inliers"].values)
            labels.append(f"{method}\n{t}")
    ax.boxplot(data, showfliers=False)
    ax.set_xticks(range(1, len(labels) + 1))
    ax.set_xticklabels(labels, fontsize=7)
    ax.set_ylabel("n_inliers（测试集）")
    ax.set_title("三种样本对的内点数分布（离线）")
    fig.tight_layout()
    out = FIG / "baseline_inlier_box.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print("图：", out)


def plot_distance():
    files = sorted((ROOT / "results/distance_calibration").glob("distance_calibration_*.csv"))
    if not files:
        print("没有距离标定结果，跳过")
        return
    fig, ax = plt.subplots(figsize=(5.6, 5))
    marks = {"clean": "o", "mild": "s"}
    all_d = []
    for f in files:
        df = pd.read_csv(f)
        valid = df[df["valid"] & df["d_est_m"].notna()]
        all_d.append(df["d_true_m"].max())
        for cond in ("clean", "mild"):
            sub = valid[valid["condition"] == cond]
            if len(sub) == 0:
                continue
            ax.scatter(sub["d_true_m"], sub["d_est_m"], s=18, alpha=0.6,
                       marker=marks.get(cond, "o"),
                       label=f"{f.stem.split('_')[-1]} / {cond}")
    dmin, dmax = 1.5, max(all_d) * 1.05
    ax.plot([dmin, dmax], [dmin, dmax], "k--", lw=0.8, label="y = x")
    ax.set_xlabel("真实距离（合成，m）")
    ax.set_ylabel("估计距离（m）")
    ax.set_title("合成距离估计（离线/仿真）")
    ax.legend(fontsize=8)
    fig.tight_layout()
    out = FIG / "distance_calibration.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print("图：", out)


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    dfs = load_baseline()
    if dfs:
        plot_score_hist(dfs)
        plot_roc(dfs)
        plot_inlier_box(dfs)
    plot_distance()
