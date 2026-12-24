# -*- coding: utf-8 -*-
"""阶段 3：由 sequence_events.csv 生成序列级图表（中文字体）。"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / "results/phase3/sequence_events.csv"
FIG = ROOT / "results/figures"

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

STATE_COLOR = {"idle": "#9e9e9e", "searching": "#3f6fd8", "uncertain": "#ef8a17",
               "guiding": "#2eab4f", "arrived": "#12a3a3"}
STATE_ORDER = ["idle", "searching", "uncertain", "guiding", "arrived"]


def load():
    df = pd.read_csv(EV)
    return df


def plot_timeline(df):
    seqs = list(dict.fromkeys(df["sequence"].tolist()))
    fig, ax = plt.subplots(figsize=(10, 4.0))
    for yi, seq in enumerate(seqs):
        sub = df[df["sequence"] == seq].reset_index(drop=True)
        start = 0
        for i in range(1, len(sub) + 1):
            if i == len(sub) or sub.loc[i, "state"] != sub.loc[start, "state"]:
                st = sub.loc[start, "state"]
                ax.broken_barh([(start, i - start)], (yi - 0.32, 0.64),
                               facecolors=STATE_COLOR.get(st, "#888888"), edgecolor="none")
                start = i
        sp = sub[sub["speech"].notna() & (sub["speech"].astype(str).str.strip().str.len() > 0)]
        for _, r in sp.iterrows():
            ax.plot(r["frame"], yi + 0.42, marker="v", color="black", ms=5)
            ax.text(r["frame"], yi + 0.52, f"f{int(r['frame'])}", fontsize=7, ha="center")
    ax.set_yticks(range(len(seqs)))
    ax.set_yticklabels(seqs, fontsize=9)
    ax.set_xlabel("帧（10 fps）")
    ax.set_title("合成序列状态时间线（黑三角=有语音播报）")
    ax.invert_yaxis()
    patches = [mpatches.Patch(color=STATE_COLOR[s], label=s) for s in STATE_ORDER]
    ax.legend(handles=patches, ncol=5, fontsize=8, loc="upper center",
              bbox_to_anchor=(0.5, -0.22), frameon=False)
    fig.tight_layout()
    out = FIG / "phase3_state_timeline.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("图：", out)


def plot_distance(df):
    fig, ax = plt.subplots(figsize=(5.6, 5))
    used = df[df["true_d"].notna() & df["distance_m"].notna()]
    for seq, g in used.groupby("sequence"):
        ax.scatter(g["true_d"], g["distance_m"], s=16, alpha=0.65, label=seq)
    ax.plot([1.8, 6.3], [1.8, 6.3], "k--", lw=0.8, label="y = x")
    ax.set_xlabel("真实距离（合成，m）")
    ax.set_ylabel("估计距离（m）")
    ax.set_title("合成序列中的距离估计（离线）")
    ax.legend(fontsize=7)
    fig.tight_layout()
    out = FIG / "phase3_distance_accuracy.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print("图：", out)


def plot_compute(df):
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ms = df["compute_ms"].astype(float).values
    ax.hist(ms, bins=30, color="#3f6fd8", alpha=0.8)
    ax.axvline(np.median(ms), color="black", ls="--", lw=1,
               label=f"中位 {np.median(ms):.1f} ms")
    ax.axvline(np.percentile(ms, 95), color="#ef8a17", ls="--", lw=1,
               label=f"p95 {np.percentile(ms, 95):.1f} ms")
    ax.set_xlabel("每帧计算耗时（ms，特征提取+匹配+门控+状态机）")
    ax.set_ylabel("帧数")
    ax.set_title("合成序列每帧计算耗时分布（CPU，640 px，不含采集/TTS）")
    ax.legend(fontsize=8)
    fig.tight_layout()
    out = FIG / "phase3_compute_hist.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print("图：", out)


def plot_inliers(df):
    fig, ax = plt.subplots(figsize=(8, 4.0))
    for seq, color in (("approach", "#2eab4f"), ("distractor", "#d9534f")):
        g = df[df["sequence"] == seq]
        ax.plot(g["frame"], g["n_inliers"], marker=".", ms=3, lw=1, color=color, label=seq)
    ax.axhline(47, color="black", ls="--", lw=1, label="门控阈值 47")
    ax.set_xlabel("帧")
    ax.set_ylabel("n_inliers")
    ax.set_title("内点数随帧变化：approach vs distractor（离线）")
    ax.legend(fontsize=8)
    fig.tight_layout()
    out = FIG / "phase3_inliers_approach_distractor.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print("图：", out)


if __name__ == "__main__":
    df = load()
    FIG.mkdir(parents=True, exist_ok=True)
    plot_timeline(df)
    plot_distance(df)
    plot_compute(df)
    plot_inliers(df)
