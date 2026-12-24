# 阶段 2/3 报告：门控、语音状态机、HUD 与合成序列测试

> 日期：2026-12-15。**全部为离线/仿真验证，不是实拍实测。**
> 口径见 `docs/metrics.md`；阶段 1 基线与距离标定见 `docs/phase1_report.md`。

## 1. 已实现

- **门控**（`src/gating.py`）：单帧有效 = 单应性成功且 `n_inliers ≥ 47`（阶段 1 选定值）；
  在最近 3 帧都有效且方位跨度 ≤ 12° 时才 `stable=True`；框被画面明显截断时不输出距离；
  方位由 `atan2(中心偏移, focal=600)` 得到，标签 left/front/right 容差 5°。
- **状态机**（`src/guide_state.py`）：idle → guiding → arrived；`match_valid` 但未稳定时 uncertain；
  目标丢失后 searching（“目标暂时看不到，请稍向左转，我正在重新寻找。”，之后每 6 s 轮换左右转向提示）；
  到达与丢失提示为“关键播报”，不受 2 s 最小间隔限制；导航播报按“方位变化 ≥15° 或距离变化 ≥1 m”触发；
  到达判定 `≤ 2.0 + 0.3 m` 余量（仅合成段验证，真实阈值需实拍复核）。
- **HUD 演示**（`tools/demo.py`）：图片 / 图片目录 / 视频 / 摄像头；叠加目标框、状态、内点数、方位、距离、
  中文语音字幕；`--speak` 启用 pyttsx3（本机已确认可初始化）；`--display` 实时窗口；无窗口时输出 mp4/jpg。
- **合成测试台**（`tools/run_sequence_tests.py`）：4 段序列，帧率 10 fps，生成带真值的帧并存到 `data/sim/`。
- **失败/临界案例**（`tools/collect_failures.py`）：`results/phase3/failure_cases.csv`
  （3 个漏检、30 个高分负样本、20 个低分正样本，基于 ORB + 512 px 基线）。

## 2. 合成序列结果（ORB，`min_inliers=47`，3 帧一致，`d_ref=2.0 m`）

| 序列 | 帧数 | 状态分布 | 关键播报 | 结论 |
|---|---|---|---|---|
| approach（6 m→2 m 走近） | 46 | idle 6 / guiding 34 / arrived 6 | f6 “右前方，约6米”；f26 “正前方，约3米”；f40 “已到达” | 到达，无误导 |
| distractor（画面换成别的门脸） | 34 | idle 34 | 无 | 全程不导、不到达 |
| loss_recovery（引导→丢失→重新找到→到达） | 57 | idle 6 / guiding 14 / searching 27 / arrived 10 | f6 引导；f12 丢失提示；f39 重新引导；f47 到达 | 丢失后重新找到并到达 |
| switch_to_distractor（引导中目标换成别的门脸） | 42 | idle 6 / guiding 6 / searching 22 / arrived 8 | f6 引导；f12 丢失提示；f34 到达 | 干扰段无任何误报引导 |

- 4 段序列中，**“目标不在场却给出引导/到达”的帧数均为 0**。
- 已知行为：单帧有效但不足 3 帧的“预热”阶段不播报；approach 中因距离变化与 2 s 播报间隔，
  2.5 m 附近没有单独播报，直接进入到达提示；这些在真实交互中是否需要调整，待阶段 3 小样本对照决定。
- 平均每帧计算耗时（特征提取 + 匹配 + 门控 + 状态机，不含采集/显示/TTS，179 帧；2026-12-15 复跑）：
  中位 **25.1 ms**，p95 **35.6 ms**，最大 **46.0 ms**（本机 CPU，640 px 宽；数值随机器负载波动）。
  演示视频的 46 帧：中位约 20.5–22.1 ms。**这只能说明计算环节远小于 1 s 预算，不能当作端到端播报时延。**
  后续新增（序列图表、播报对照材料、演示视频、PPT 等）见 `docs/phase3_4_report.md`。

## 3. 演示产物

- HUD 视频：`results/demo/approach_hud.mp4`（由 `data/sim/approach` 合成帧生成）。
- 单帧示例：`results/demo/approach_frame.jpg`。
- 带合成旁白的慢放版：`results/demo/approach_narrated.mp4`（见 `docs/phase3_4_report.md`）。
- 运行方式：

```powershell
$py = "C:\Users\LEGION\AppData\Local\Programs\Python\Python310\python.exe"
& $py tools\run_sequence_tests.py
& $py tools\demo.py --reference data/curated/places365/s_shopfront/301_000.jpg ^
    --source dir --input data/sim/approach --name approach_hud
& $py tools\demo.py --reference <目标照片> --source webcam --speak --display   # 接摄像头时
```

## 4. 局限

1. 序列由“参考图缩放 + 背景”合成，不能代表真实走廊的视角、遮挡、反光和运动模糊；
   真实摄像头下的阈值、方位角精度、距离误差与播报时延都需要重新测。
2. 门控要求“方位跨度 ≤ 12°”，若用户快速转头或目标在画面中快速移动，可能频繁进入 uncertain。
3. 当前到达是用 `d_ref=2.0 m` 的合成比例触发的，`arrival_tolerance=0.3 m` 没有实拍依据；实拍后需用真实标定重新定。
4. 端到端时延（采集开始 → 语音开始）未测；需要在真实设备上测一次 TTS/音频启动开销。

## 5. 下一步（阶段 3 剩余 + 阶段 4）

- 播报策略小样本对照（离线，听语音判断指令是否可执行）；
- 指标图表（序列级误报/到达/时延）与报告定稿；
- 录 2–3 分钟答辩演示视频（含一段“不确定”与“丢失恢复”），整理申报书数据段；
- 真实摄像头到位后重做阈值复核与播报时延测量。
