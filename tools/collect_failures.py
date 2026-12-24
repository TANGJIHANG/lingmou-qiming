# -*- coding: utf-8 -*-
"""阶段 3：从配对基线结果中提取失败/临界案例，供分析用。"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/phase3"


def main():
    df = pd.read_csv(ROOT / "results/baseline/pairs_ORB.csv")
    T = 47
    out = OUT / "failure_cases.csv"
    OUT.mkdir(parents=True, exist_ok=True)

    fn = df[(df["label"] == 1) & (df["n_inliers"] < T)].copy()
    fn["case"] = "false_negative(漏检)"
    weak_pos = df[(df["label"] == 1)].nsmallest(20, "n_inliers").copy()
    weak_pos["case"] = "low_score_positive(低分正样本)"
    hard_neg = df[(df["label"] == 0)].nlargest(30, "n_inliers").copy()
    hard_neg["case"] = "high_score_negative(高分负样本/难负样本)"

    cases = pd.concat([fn, weak_pos, hard_neg], ignore_index=True)
    cases["threshold"] = T
    cols = ["case", "split", "type", "pair_id", "n_inliers", "n_good", "inlier_ratio",
            "threshold", "ref_class", "query_class", "ref_path", "query_path", "n_kp_ref", "n_kp_query"]
    cases = cases[[c for c in cols if c in cases.columns]]
    cases.to_csv(out, index=False)
    print("失败/临界案例数：", len(cases))
    print(cases.groupby("case").size().to_string())
    print("写出：", out)


if __name__ == "__main__":
    main()
