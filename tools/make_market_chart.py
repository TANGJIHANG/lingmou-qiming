# -*- coding: utf-8 -*-
"""应用与推广页的市场规模小图（数据取自作品申报书引用的公开市场研究）。"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results/figures"
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def main():
    years = ["2025", "2026", "2030"]
    vals = [12.3, 13.4, 18.9]
    fig, ax = plt.subplots(figsize=(5.6, 3.9))
    colors = ["#0E8F8F", "#0E8F8F", "#C26A00"]
    bars = ax.bar(years, vals, color=colors, width=0.5)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.4, f"{v:.1f}", ha="center",
                va="bottom", fontsize=12, color="#14293D")
    ax.set_ylim(0, 22)
    ax.set_ylabel("亿美元")
    ax.set_title("全球低视力辅助设备市场规模", fontsize=13)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(labelsize=10)
    ax.text(0.5, -0.27, "2025–2030 年复合增长率约 9%；数据来源：作品申报书引用的公开市场研究",
            transform=ax.transAxes, ha="center", fontsize=8.5, color="#536473")
    fig.tight_layout()
    out = FIG / "market_size.png"
    fig.savefig(out, dpi=160)
    plt.close(fig)
    print("图：", out)


if __name__ == "__main__":
    main()
