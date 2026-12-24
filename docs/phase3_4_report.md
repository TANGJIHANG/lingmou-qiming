# 阶段 3/4 进展报告：验证图表、播报对照材料、演示素材与答辩初稿

> 日期：2026-12-15。**全部为离线/仿真验证，不是实拍实测。**
> 阶段 1 见 `phase1_report.md`；门控/状态机初版见 `phase2_3_report.md`（本报告更新了其时延与演示素材）。

## 1. 阶段 3 新增

### 1.1 序列级图表（tools/make_phase3_figures.py）

- `results/figures/phase3_state_timeline.png`：4 段序列的状态时间线，黑三角为播报帧。
- `results/figures/phase3_distance_accuracy.png`：合成序列中“估计距离 vs 真实距离”。
- `results/figures/phase3_compute_hist.png`：每帧计算耗时分布。
- `results/figures/phase3_inliers_approach_distractor.png`：approach 与 distractor 的内点数对比，
  直观看到“有目标”和“只有相似/无关门脸”的分离。

### 1.2 失败/临界案例

`results/phase3/failure_cases.csv`（ORB，512 px，阈值 47）：

- 漏检 3 例（tune 2、test 1）；
- 低分正样本 20 例（最接近阈值的正样本）；
- 高分负样本 30 例（最接近阈值的难负样本）。
列含 pair_id、split、type、n_inliers、n_good、inlier_ratio、ref/query 路径与类别。

### 1.3 播报策略小样本对照：材料已就绪，**真人数据待采集**

- 设计：被试内，12 题（短句 6 题 / 连续描述 6 题），两种策略的题目分配做 A/B 卷平衡；
  每题测方位正确率、距离误差、理解难度、作答时长与重听次数。
- 生成：`tools/make_speech_ab.py` → `results/speech_ab/`：
  - `audio/*.wav`（24 条 TTS 语音）
  - `quiz_formA.html` / `quiz_formB.html`（本地打开，无需服务器；结束自动汇总并下载 CSV）
  - `trials_A.json` / `trials_B.json`、`results_template.csv`
- 手册：`docs/speech_ab_protocol.md`。
- 当前状态：**尚未招募被试、没有真人数据**；网页与音频已完成语法/文件完整性检查。
  被试为明眼同学的离线听辨，不能外推到视障用户。

### 1.4 时延更新

重新运行 `tools/run_sequence_tests.py`（4 段序列 179 帧）后，每帧计算（特征提取 + 匹配 + 门控 + 状态机，
CPU、640 px、不含采集/TTS）：中位 **25.1 ms**、p95 **35.6 ms**、最大 **46.0 ms**；
HUD 回放各序列中位 20.5–22.1 ms。数值会随机器负载波动；这不是端到端时延。

## 2. 阶段 4 新增

### 2.1 演示视频

- 4 段序列的 HUD 视频：`results/demo/{approach,distractor,loss_recovery,switch_to_distractor}_hud.mp4`。
- 带合成语音旁白的演示：`results/demo/approach_narrated.mp4`（22.4 s，5 条播报，AAC 音轨）。
  - 为免语音重叠，该演示按 2 fps 慢放、把最小播报间隔临时设为 3.0 s；默认配置仍为 2.0 s（真机需按 TTS 时长复核）。
- 演示脚本与镜头表：`docs/demo_script.md`（2.5 分钟答辩视频的旁白、镜头顺序与合规提醒）。

### 2.2 答辩 PPT 初稿

`results/ppt/lingmou_offline_defense.pptx`（10 页，16:9，深蓝＋青/橙配色），
由 `tools/make_ppt.py` 生成；已逐页渲染检查版式。页面：封面、问题、作品、技术链路、
匹配基线、距离标定、门控序列、HUD 演示、边界、下一步。图中数据与 `results/` 一致。
注意：PPT 第 2 页的“1700 万”沿用申报书初稿口径，正式提交前需补公开来源。

### 2.3 申报书可粘贴段落

`docs/application_offline_results_section.md`：提供两段可直接粘贴的保守表述、指标对照表、
配图清单和“不要写的话”，明确只写离线/仿真进展，整机/实拍/真实用户测试均写“尚待下一阶段”。

## 3. 目前仍缺（下一轮）

- 阶段 3 剩余：播报对照的**真人数据**（需要找 10–15 名被试，约 3–5 分钟/人）与统计；序列级汇总图表定稿。
- 阶段 4 剩余：2.5 分钟最终视频（需实拍拍摄）、PPT 细节打磨（若申报书有改动需同步）。
- 阶段 5：单目深度/语义分割离线预研（本机 GPU 可用）、算力评估、语音文案迭代。
- 阶段 6：BOM 核价、镜架布局、PCB 原理图设计稿。
- 真实摄像头到位后：阈值、方位、距离、到达余量与端到端时延的实拍复核。

## 4. 复现命令（新增部分）

```powershell
$py = "C:\Users\LEGION\AppData\Local\Programs\Python\Python310\python.exe"
& $py tools\run_sequence_tests.py
& $py tools\make_phase3_figures.py
& $py tools\collect_failures.py
& $py tools\make_speech_ab.py
& $py tools\make_diagrams.py
& $py tools\make_ppt.py
& $py tools\demo.py --reference data/curated/places365/s_shopfront/301_000.jpg ^
    --source dir --input data/sim/approach --name approach_slow --fps 2 --min-interval 3.0 ^
    --events results/demo/approach_slow_events.csv --out-dir results/demo
& $py tools\make_narrated_demo.py --video results/demo/approach_slow.mp4 --rate 220
```
