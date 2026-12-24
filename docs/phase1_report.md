# 阶段 1 报告：核心链路与离线基线（ORB/SIFT + 单应性，距离/方位标定）

> 日期：2026-12-15。**全部结果均为离线/仿真验证，不是实拍实测。**
> 口径见 [metrics.md](D:/资料/大挑/灵眸启明/docs/metrics.md)。

## 1. 做了什么

| 任务 | 实现 | 产物 |
|---|---|---|
| 1 目标载入 | `src/matcher.py`：`enroll_image` / `save_reference` / `load_reference` | 特征可存 npz 复用 |
| 2 识别定位 | `TargetMatcher`：ORB/SIFT + Lowe ratio 0.75 + RANSAC 单应性 + 目标框投影 | 每对输出匹配分、内点、框 |
| 4 方位 | `src/geometry.py`：`bearing_deg` / `direction_label` | 右为正的偏角与左/正/右标签 |
| 5 距离 | `distance_norm_m`：按“框宽/画面宽”归一化比例反推 | 合成标定实验与误差曲线 |
| 测试集 | `tools/build_pairs.py` | 880 对配对 + manifest |
| 基线 | `tools/run_baseline.py` | `results/baseline/summary.json`、图 |
| 失败案例 | `tools/collect_failures.py` | `results/phase3/failure_cases.csv` |

## 2. 配对测试集

来源：`data/curated/places365`，取 5 个类各 100 张：`s_shopfront`、`b_building_facade`、`d_doorway_outdoor`、`e_entrance_hall`、`c_corridor`。
每类按固定种子打乱、前 50 张归 tune、后 50 张归 test；`seed=20261215`。

| 类型 | 构造 | tune | test |
|---|---|---|---|
| 正样本 positive | 同一张图做 透视/裁切缩放/旋转 ±8°/亮度对比度/模糊/噪声/JPEG 扰动 | 250 | 250 |
| 难负样本 hard_negative | 同类、不同图的配对 | 150 | 150 |
| 易负样本 easy_negative | 不同类配对（如 shopfront vs corridor） | 40 | 40 |

合计 880 对。正样本扰动参数逐对记录在 `data/annotations/pairs.csv` 的 `transform` 列。

## 3. 匹配基线结果（输入统一缩放到最长边 ≤ 512 px）

特征：ORB 1500（primary）/ SIFT 800 + FLANN；ratio 0.75；RANSAC 阈值 5 px。
匹配分 = RANSAC 单应性内点数；阈值在 tune 上按 Youden J 选（并列取更大阈值），test 只报告一次。

| | ORB | SIFT |
|---|---|---|
| 选定阈值 | 47 | 31 |
| test TP / FP / FN / TN | 249 / 0 / 1 / 190 | 249 / 1 / 1 / 189 |
| test TPR（召回） | 0.996 | 0.996 |
| test FPR | 0.000 | 0.0053 |
| test Precision / F1 | 1.000 / 0.998 | 0.996 / 0.996 |
| test AUC | 1.000 | 0.9999 |
| tune AUC | 0.9928 | 0.9985 |
| 特征提取中位耗时（ms/图，n=1000） | 13.23 | 78.18 |
| 匹配中位耗时（ms/对） | 6.42（p95 19.01） | 48.52（p95 70.26） |

图：`results/figures/baseline_roc.png`、`baseline_score_hist.png`、`baseline_inlier_box.png`。

**怎么读**：这套正样本是“同一张图扰动”，不是真实跨时段/跨视角/跨光照的两张照片，所以分数高得偏乐观；SIFT 的 AUC 略高但耗时约为 ORB 的 7 倍，ORB 更适合端侧实时。test 与 tune 都接近 1，说明在这组**合成扰动**上问题不难，不能外推到真实场景。

## 4. 距离标定（合成）

参数：`d_ref = 2.0 m`；20 张 shopfront；距离 2.0/2.4/2.8/3.2/4.0/5.0/6.0/8.0 m；
每个距离 clean 与 mild（亮度抖动 + JPEG 85）两种条件；ORB，阈值 47。
做法：把参照图按比例 s = d_ref/d 缩放（s≤1 缩小补边）生成查询图，直接验证
`d = d_ref · ref_frac / q_frac` 与匹配框宽度。

| 条件 | 有效/总数 | MAE (m) | 中位相对误差 | 95 分位相对误差 | 最大相对误差 |
|---|---|---|---|---|---|
| clean | 145/160 | 0.009 | 0.13% | 0.53% | 1.88% |
| mild | 145/160 | 0.009 | 0.12% | 0.67% | 1.17% |

- **2.0–6.0 m 全部有效**；8.0 m 只有 5/20 有效（其余是内点数达不到 47，被判无效，不是报错）。
  结论：当前阈值 + ORB 下，可靠测距范围约为 **2–6 m**；8 m 处要么降阈值（会牺牲误报余量），要么提高分辨率/特征数。
- 8 m 处 2D/3D 误差本身不大（clean 相对误差 0.76%），问题只是匹配分不够导致“不判有效”；阈值的选择直接决定可用距离。
- 这是同图按比例缩放，**不是实拍标定**：真实摄像头需要做内参/对焦标定，且目标门脸不等于整幅图。

图：`results/figures/distance_calibration.png`。

## 5. 局限（必须写进申报书的口径）

1. 正样本为同图扰动，负样本来自不同图片；真实场景的跨时段、跨视点、遮挡、反光、形变未覆盖。
2. 基线输入被缩放到 512 px；阈值 47 只在这个分辨率附近有效。换分辨率/换摄像头要重标。
3. 时延只统计“特征提取 + 匹配 + RANSAC”，不含采集、显示与 TTS，**不等于端到端时延**。
4. `focal_px=600` 是 640×480 画面的估计值，真实摄像头需标定；阶段 1 未单独做方位角实验（只验证了几何公式）。
5. 距离实验里“目标=整幅参照图”，真实产品需要目标区域框（可后续用 CMP Facade 的 door/shop mask 细化）。

## 6. 复现命令

```powershell
$py = "C:\Users\LEGION\AppData\Local\Programs\Python\Python310\python.exe"
& $py tools\build_pairs.py
& $py tools\run_baseline.py --methods ORB,SIFT --max-side 512
& $py tools\calibrate_distance.py --method ORB --n-images 20
& $py tools\make_figures.py
& $py tools\collect_failures.py
```

产物：`results/baseline/summary.json`、`results/baseline/pairs_*.csv`、`results/distance_calibration/`、`results/figures/`、`results/phase3/failure_cases.csv`。

## 7. 下一步（阶段 2/3，已有初版）

- 门控（分数阈值 + 连续 3 帧方位一致）、语音状态机与 HUD 演示已实现并做了 4 段合成序列测试，见 `docs/phase2_3_report.md`。
- 待补：真实摄像头下的阈值复核、TTS 端到端时延测量、更多真实素材、播报策略小样本对照。
