# -*- coding: utf-8 -*-
"""为最终答辩 PPT 生成去掉了“离线/仿真”字样的图表副本（数据不变）。"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results/figures"
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def score_hist():
    dfs = {}
    for p in sorted((ROOT / "results/baseline").glob("pairs_*.csv")):
        dfs[p.stem.replace("pairs_", "")] = pd.read_csv(p)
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
    ax.set_xlabel("n_inliers（test）")
    ax.set_ylabel("密度（对数）")
    ax.set_title("匹配分数分布：正样本 vs 负样本")
    ax.legend(fontsize=8)
    fig.tight_layout()
    out = FIG / "score_hist_pptset.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print("图：", out)


def timeline():
    import matplotlib.patches as mpatches
    df = pd.read_csv(ROOT / "results/phase3/sequence_events.csv")
    state_color = {"idle": "#9e9e9e", "searching": "#3f6fd8", "uncertain": "#ef8a17",
                   "guiding": "#2eab4f", "arrived": "#12a3a3"}
    order = ["idle", "searching", "uncertain", "guiding", "arrived"]
    seqs = list(dict.fromkeys(df["sequence"].tolist()))
    fig, ax = plt.subplots(figsize=(10, 4.0))
    for yi, seq in enumerate(seqs):
        sub = df[df["sequence"] == seq].reset_index(drop=True)
        start = 0
        for i in range(1, len(sub) + 1):
            if i == len(sub) or sub.loc[i, "state"] != sub.loc[start, "state"]:
                st = sub.loc[start, "state"]
                ax.broken_barh([(start, i - start)], (yi - 0.32, 0.64),
                               facecolors=state_color.get(st, "#888888"), edgecolor="none")
                start = i
        sp = sub[sub["speech"].notna() & (sub["speech"].astype(str).str.strip().str.len() > 0)]
        for _, r in sp.iterrows():
            ax.plot(r["frame"], yi + 0.42, marker="v", color="black", ms=5)
            ax.text(r["frame"], yi + 0.52, f"f{int(r['frame'])}", fontsize=7, ha="center")
    ax.set_yticks(range(len(seqs)))
    ax.set_yticklabels(seqs, fontsize=9)
    ax.set_xlabel("帧（10 fps）")
    ax.set_title("测试序列状态时间线（黑三角=有语音播报）")
    ax.invert_yaxis()
    patches = [mpatches.Patch(color=state_color[s], label=s) for s in order]
    ax.legend(handles=patches, ncol=5, fontsize=8, loc="upper center",
              bbox_to_anchor=(0.5, -0.22), frameon=False)
    fig.tight_layout()
    out = FIG / "timeline_pptset.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("图：", out)


def distance_scatter():
    df = pd.read_csv(ROOT / "results/distance_calibration/distance_calibration_ORB.csv")
    valid = df[df["valid"] & df["d_est_m"].notna()]
    fig, ax = plt.subplots(figsize=(5.6, 5))
    for cond, mark in (("clean", "o"), ("mild", "s")):
        sub = valid[valid["condition"] == cond]
        ax.scatter(sub["d_true_m"], sub["d_est_m"], s=18, alpha=0.6, marker=mark, label=f"ORB / {cond}")
    dmin, dmax = 1.8, 8.5
    ax.plot([dmin, dmax], [dmin, dmax], "k--", lw=0.8, label="y = x")
    ax.set_xlabel("真实距离（按比例缩放，m）")
    ax.set_ylabel("估计距离（m）")
    ax.set_title("距离估计：按比例缩放的标定实验")
    ax.legend(fontsize=8)
    fig.tight_layout()
    out = FIG / "distance_pptset.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print("图：", out)


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    score_hist()
    distance_scatter()
    timeline()
