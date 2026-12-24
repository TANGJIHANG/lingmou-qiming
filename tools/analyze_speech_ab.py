# -*- coding: utf-8 -*-
"""播报策略小样本对照的统计分析（数据来自 quiz 页面下载的 CSV）。

用法：
  python tools/analyze_speech_ab.py
  python tools/analyze_speech_ab.py --inputs "results/speech_ab/speech_ab_*.csv"
每个 CSV 视为一名被试的一次作答（12 题，短句/连续描述各 6 题）。
输出：results/speech_ab/analysis_summary.json、analysis_paired.csv、analysis_plot.png
注意：没有数据文件时会直接提示并退出，不会编造结果。
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import wilcoxon

ROOT = Path(__file__).resolve().parents[1]
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def summarize(df: pd.DataFrame) -> dict:
    out = {}
    for strat in ("short", "long"):
        g = df[df["strategy"] == strat]
        if len(g) == 0:
            continue
        out[strat] = {
            "n": int(len(g)),
            "direction_accuracy": round(float((g["answer_direction"] == g["true_direction"]).mean()), 4),
            "distance_mae_m": round(float((g["answer_metres"] - g["true_metres"]).abs().mean()), 3),
            "effort_mean": round(float(g["effort"].mean()), 3),
            "rt_median_ms": round(float(g["rt_ms"].median()), 1),
            "replays_mean": round(float(g["replays"].mean()), 2),
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", default="results/speech_ab/speech_ab_*.csv")
    ap.add_argument("--out", default="results/speech_ab")
    args = ap.parse_args()
    files = sorted(glob.glob(str(ROOT / args.inputs)))
    if not files:
        print("未发现结果 CSV（按协议让被试下载后放进 results/speech_ab/ 并改名为 speech_ab_A_P01.csv 等）。")
        print("本次不生成任何数字，避免编造数据。")
        return
    frames = []
    for f in files:
        df = pd.read_csv(f)
        df["participant"] = Path(f).stem
        frames.append(df)
    data = pd.concat(frames, ignore_index=True)
    outdir = ROOT / args.out
    outdir.mkdir(parents=True, exist_ok=True)

    pooled = summarize(data)
    per = []
    for pid, g in data.groupby("participant"):
        for strat in ("short", "long"):
            gg = g[g["strategy"] == strat]
            if len(gg) == 0:
                continue
            per.append({
                "participant": pid, "strategy": strat, "n": len(gg),
                "direction_accuracy": float((gg["answer_direction"] == gg["true_direction"]).mean()),
                "distance_mae_m": float((gg["answer_metres"] - gg["true_metres"]).abs().mean()),
                "effort_mean": float(gg["effort"].mean()),
                "rt_median_ms": float(gg["rt_ms"].median()),
                "replays_mean": float(gg["replays"].mean()),
            })
    per_df = pd.DataFrame(per)
    paired = per_df.pivot(index="participant", columns="strategy",
                          values=["direction_accuracy", "distance_mae_m", "effort_mean", "rt_median_ms"])
    # 配对差 = short − long，并做 Wilcoxon（样本很少时只看描述性）
    diffs = {}
    for metric in ("direction_accuracy", "distance_mae_m", "effort_mean", "rt_median_ms"):
        if (metric, "short") in paired.columns and (metric, "long") in paired.columns:
            a = per_df[per_df["strategy"] == "short"].set_index("participant")[metric]
            b = per_df[per_df["strategy"] == "long"].set_index("participant")[metric]
            both = pd.concat([a, b], axis=1, keys=["short", "long"]).dropna()
            d = both["short"] - both["long"]
            p = None
            if len(d) >= 5:
                try:
                    p = float(wilcoxon(d).pvalue)
                except Exception:
                    p = None
            diffs[metric] = {"n": int(len(d)), "mean_diff_short_minus_long": round(float(d.mean()), 4),
                             "wilcoxon_p": (None if p is None else round(p, 4))}
    summary = {"n_files": len(files), "n_rows": int(len(data)),
               "pooled": pooled, "paired_differences": diffs,
               "note": "小样本、被试为明眼同学、离线听辨；仅作探索性参考，不作视障用户结论。"}
    with open(outdir / "analysis_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    per_df.to_csv(outdir / "analysis_paired.csv", index=False)
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8))
    for ax, metric, title in ((axes[0], "direction_accuracy", "方位正确率"),
                              (axes[1], "effort_mean", "理解难度（1–5）")):
        vals = [per_df[per_df["strategy"] == s][metric].mean() for s in ("short", "long")]
        ax.bar(["短句", "连续描述"], vals, color=["#12A3A3", "#EF8A17"])
        ax.set_title(title)
    fig.suptitle("播报策略小样本对照（离线；仅被试试听）")
    fig.tight_layout()
    fig.savefig(outdir / "analysis_plot.png", dpi=150)
    plt.close(fig)
    print("输出：", outdir / "analysis_summary.json")


if __name__ == "__main__":
    main()
