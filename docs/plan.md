# 阶段计划与进度（无硬件部分）

> 原则：先能跑、再可信、再可复现、最后出演示。所有结果只称“离线/仿真验证”。
> 计划日期基准：2026-12-15 开始；按 2–3 人、每人每周 8–10 小时估算。无硬件阶段约 7 周，预研 +1 周。

| 阶段 | 周次 | 主线 | 主要产出 | 状态（2026-12-15） |
|---|---|---|---|---|
| 0 准备 | 第 0 周（2–3 天） | 数据、指标口径、项目骨架 | 数据规范、指标定义、目录与脚本 | **已完成** |
| 1 单目标跑通 | 第 1–2 周 | 任务 1、2、4、5 | 匹配基线、方位、距离标定、报告 | **已完成**（`docs/phase1_report.md`） |
| 2 可靠性与交互 | 第 3–4 周 | 任务 3、6、7、8、9 初版 | 门控、语音状态机、HUD 演示 | **主体完成**（`docs/phase2_3_report.md`） |
| 3 验证与数据 | 第 4–6 周 | 任务 10、11、12、13 | 仿真测试台、失败案例集、指标图表 | **基本完成**（仅真人播报对照数据待采集） |
| 4 演示与申报素材 | 第 6–7 周 | 任务 9 完整版 + 录屏 | 演示视频、PPT、申报书数据段 | **主体完成**（合成版视频、PPT 初稿、申报书段落；最终 2.5 分钟实拍版待录） |
| 5 下一阶段预研 | 第 7–8 周 | 任务 14、15 | 深度/语义预研报告、算力评估 | **已完成（预研）**（`docs/phase5_prestudy.md`） |
| 6 硬件设计稿 | 第 2–4 周穿插 | 任务 16 | 结构示意、BOM、PCB 原理图 | **设计稿完成**（BOM/布局/链路；PCB 待选型） |

## 阶段 0（已完成）

- 数据：`data/curated/places365`（30 类 × 100 张）与 `data/curated/cmp_facade`（606 对图像+mask）；说明见 `README.md`。
- 指标口径：`docs/metrics.md`（配对级/帧级/序列级；阈值、AUC、时延、距离误差、到达判定；tune/test 纪律）。
- 骨架：`src/`、`tools/`、`data/`、`results/`、`docs/`；`config.yaml` 固定参数。
- 环境：Python 3.10.11 + torch 2.11.0+cu128（RTX 5060，已测 cuda 可用）+ OpenCV 4.10 + pyarrow。

## 阶段 1（已完成）

- 任务 1 目标载入：`src/matcher.py` 的 `enroll_image` / `save_reference` / `load_reference`。
- 任务 2 识别定位：`TargetMatcher`（ORB/SIFT + Lowe ratio + RANSAC 单应性 + 目标框投影）。
- 任务 4 方位：`src/geometry.py` 的 `bearing_deg` / `direction_label`。
- 任务 5 距离：`distance_norm_m` 宽度比例模型；合成标定见 `tools/calibrate_distance.py` 与 `results/distance_calibration/`。
- 配对测试集：`tools/build_pairs.py` → `data/annotations/pairs.csv`（880 对）；评估：`tools/run_baseline.py` → `results/baseline/`。
- 阶段报告：`docs/phase1_report.md`。
- 关键结果：ORB（阈值 47）test TPR 0.996 / FPR 0.000 / AUC 1.000；SIFT（阈值 31）TPR 0.996 / FPR 0.0053；
  合成距离标定 2–6 m 全有效、MAE 0.009 m，8 m 仅 5/20 通过阈值。全部为离线/合成，非实拍。

## 阶段 2（主体完成）

- 任务 3 门控：`src/gating.py`（分数阈值 + 连续 3 帧方位跨度 ≤12° + 截断标记）。
- 任务 6 状态机：`src/guide_state.py`（idle/uncertain/searching/guiding/arrived；播报间隔与变化阈值；关键播报不受冷却限制）。
- 任务 7 计算耗时：序列测试 179 帧中位 21.2 ms、p95 27.3 ms（CPU，640 px，不含采集/TTS）。
- 任务 8 离线：整条链路无云端调用；实拍断网验证留待摄像头/设备。
- 任务 9 HUD 初版：`tools/demo.py`；示例视频 `results/demo/approach_hud.mp4`。
- 4 段合成序列测试结果见 `docs/phase2_3_report.md`；无误导/误报引导。
- 待补：真实摄像头复核、TTS 端到端时延测量。

## 阶段 3（基本完成）

- 任务 10 仿真测试台：`tools/run_sequence_tests.py`（接近/干扰/丢失恢复/换目标 4 段），已跑通（179 帧合成）。
- 任务 11 失败案例集：`tools/collect_failures.py` → `results/phase3/failure_cases.csv`（3 漏检、30 高分负样本、20 低分正样本）。
- 任务 12 播报策略对照：材料已生成（`results/speech_ab/`、`tools/make_speech_ab.py`，手册 `docs/speech_ab_protocol.md`）；**真人数据待采集**。
- 任务 13 指标图表：序列级图表 `results/figures/phase3_*.png` 已生成；报告 `docs/phase3_4_report.md`。

## 阶段 4（主体完成）

- 演示：4 段 HUD 视频；带合成旁白的 `results/demo/approach_narrated.mp4`（22.4 s）。
- 脚本：`docs/demo_script.md`（2.5 分钟答辩视频镜头与旁白，待实拍素材）。
- PPT：`results/ppt/lingmou_offline_defense.pptx`（10 页初稿，`tools/make_ppt.py` 生成并逐页渲染检查）。
- 申报书：`docs/application_offline_results_section.md`（可粘贴段落 + 指标对照表 + 禁写清单）。
- 待做：2.5 分钟最终视频（需实拍）、PPT 与申报书同步打磨。

## 阶段 5（已完成预研）

- 本机 GPU 实测：Depth-Anything-V2-Small 约 44 ms/图、SegFormer-B0(ADE20K) 约 33 ms/图，显存 <400 MB；
  深度为相对深度（不可直当米制距离）；ADE20K 零样本门检测在门脸/近景会漏，需域适应。
- 报告 `docs/phase5_prestudy.md`；脚本 `tools/phase5_prestudy.py`；结果 `results/phase5/`。
- 待做：CMP/自采数据上的门检测评测与微调、端侧功耗与运行频率评估。

## 阶段 6（设计稿完成）

- 布局示意、电源/接口链路草案、原型与整机 BOM 估算（125–250 元 / 315–620 元，目标 300/800 元，未核价未称重）。
- 交付：`docs/phase6_hardware.md`、`results/phase6/bom.csv`、`results/figures/hardware_layout.png`、
  `hardware_block_diagram.png`。
- **未做**：采购、称重、功耗实测、嘉立创EDA 原理图/PCB（物料定型后再画）。

## 明确不做（本阶段）

- 整机装配、佩戴、续航、真实盲行、真实视障用户测试；这些必须等实物后再做，不在离线阶段下结论。
