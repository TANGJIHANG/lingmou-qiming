# 灵眸启明 · 算法离线开发与硬件原型

本目录用于“最后一米”智能导盲眼镜项目的算法原型、离线/仿真验证、演示与文档；
2026-12-22 起加入 ESP32-S3-CAM 硬件原型 bring-up。算法阶段的旧结果仍按“离线/仿真验证”
口径记录；硬件阶段开始有实机测试结果，单独记录在 `docs/phase7_esp32cam_bringup.md`。

> GitHub 仓库（公开）：https://github.com/TANGJIHANG/lingmou-qiming

## 1. 环境（2026-12-15 已装好并验证）

- Python 3.10.11：`C:\Users\LEGION\AppData\Local\Programs\Python\Python310\python.exe`
- 显卡：NVIDIA GeForce RTX 5060 Laptop GPU（8 GB，计算能力 12.0 / Blackwell）
- torch **2.11.0+cu128**、torchvision 0.26.0+cu128
  - 验证：`torch.cuda.is_available() == True`，`matmul ok`
- 其他：numpy 2.2.6、opencv 4.10.0（含 contrib）、pyarrow 25.0.1、Pillow、matplotlib
- 注意：OpenCV 的 SIFT/ORB 直接可用；torch 是 cu128 版，可跑 GPU 推理。
- 网络：`huggingface.co` 直连不通，走 `https://hf-mirror.com` 可用且较快（多线程约 7 MB/s）；
  MIT 的 `data.csail.mit.edu` 很慢（100–300 KB/s），非必要不从那下载。

## 2. 已下载的开源数据（2026-12-15）

### 2.1 Places365 验证集（场景/店铺类图片）

- 来源：Hugging Face `dpdl-benchmark/Places365-Validation`（经 hf-mirror 下载），
  原始出处 http://places.csail.mit.edu/
- 原始文件：`data/raw/places_train-0000{0..4}-of-00005.parquet`
  （共 36 500 张，365 类，每类 100 张，256px 短边，约 2.14 GB）
- 类别表：`data/raw/categories_places365.txt`（取自 CSAILVision/places365 仓库）
- 已整理的子集：`data/curated/places365/`，30 个类 × 100 张 = **3 000 张**，
  清单见 `data/curated/places365/manifest.csv`（列：path,label,class）
- 与项目最相关的类：
  `s_shopfront`（301，店铺门脸）、`d_doorway_outdoor`（123）、`e_entrance_hall`（134）、
  `c_corridor`（106）、`b_building_facade`（67）、`s_shopping_mall_indoor`（302），
  以及 bakery/clothing/coffee/department/drugstore 等店铺类，可做“同类不同店”的难负样本。
- 许可与引用：数据集面向研究用途；标注为 CC BY，**图片版权归原作者**。
  引用：Bolei Zhou et al., *Places: A 10 million Image Database for Scene Recognition*, TPAMI 2017。
  使用前请再看一遍官网条款；不要二次分发原始图片。

### 2.2 CMP Facade Database（门脸图 + 12 类像素标注）

- 来源：Hugging Face `xpitfire/cmp_facade`（经 hf-mirror）；
  原始出处 https://cmp.felk.cvut.cz/~tylecr1/facade/
- 原始文件：`data/raw/cmp_{train,test,eval}-*.parquet`（约 392 MB）
- 已整理：`data/curated/cmp_facade/images/`、`data/curated/cmp_facade/masks/`，共 606 对；
  清单见 `data/curated/cmp_facade/manifest.csv`
- 标注类别（12 类）：facade、molding、cornice、pillar、window、**door**、sill、blind、
  balcony、**shop**、deco、background —— 可用于取“门/橱窗”真实区域，做目标框、弱纹理、遮挡测试。
- 许可与引用：HF 卡标注 MIT；引用 Tylecek & Sara, *Spatial Pattern Templates for Recognition
  of Objects with Regular Structure*, GCPR 2013。
- 注意：这些图是**已做透视校正**的门脸，不是自然街景视角，不能代表真实行走时的大角度/遮挡。

### 2.3 未下载（需要时再下）

- ADE20K（门/走廊/店铺语义分割）：官方 `ADEChallengeData2016.zip` 约 967 MB，
  MIT 站点下载很慢；到阶段“语义/深度预研”时再考虑从镜像取。
- NYUv2 / ScanNet（带深度真值，用于距离估计与多帧测试）：后面需要时再评估。
- QUT 数据集（真实视角/光照变化的同地点图像对）：Cloudflare 拦截，暂未取。

## 3. 使用边界

1. 只用于算法开发和离线/仿真验证；对外结论标注“离线/仿真”，与实物实测区分。
2. 不把开源数据说成自采数据；申报书/论文中注明来源、许可与引用。
3. 不二次分发原始数据集；提交材料如需样例图，注明出处并控制数量（以各数据集条款为准）。
4. 部分图片可能含可识别人物、店铺招牌：发布演示视频时选无敏感内容的样例。

## 4. 目录与脚本

```
灵眸启明/
├─ config.yaml
├─ data/
│  ├─ raw/            下载的 parquet、类别表
│  ├─ curated/        整理后的图片（places365 30类×100、cmp_facade 606对）与 manifest
│  ├─ annotations/    pairs.csv（880 对配对测试集）
│  ├─ pairs/queries/  正样本扰动查询图
│  ├─ sim/            合成序列帧（approach/distractor/loss_recovery/switch_to_distractor）
│  └─ ref/ queries/   预留
├─ results/
│  ├─ baseline/       pairs_*.csv、summary.json
│  ├─ distance_calibration/
│  ├─ phase3/         sequence_summary.json、sequence_events.csv、failure_cases.csv
│  ├─ demo/           HUD 视频（4 段序列）、approach_narrated.mp4、演示截图
│  ├─ speech_ab/      播报对照材料：audio、quiz_formA/B.html、trials JSON
│  ├─ ppt/            lingmou_offline_defense.pptx
│  ├─ phase5/         深度图、语义叠色、summary.json（预研）
│  ├─ phase6/         bom.csv（估算）
│  └─ figures/        ROC、分数分布、距离标定、序列时间线、链路/硬件示意图
├─ docs/              metrics.md、plan.md、phase1/2_3/3_4_report.md、
│                     phase5_prestudy.md、phase6_hardware.md、
│                     phase7_esp32cam_bringup.md、phase8_audio_imu_bringup.md、
│                     team_task_plan.md、team_b_task_plan.md、team_c_task_plan.md、team_d_task_plan.md、speech_ab_protocol.md、demo_script.md、申报书补充段落
├─ src/
│  ├─ matcher.py      特征/匹配/单应性/参考特征存取
│  ├─ geometry.py     方位、距离公式
│  ├─ gating.py       帧级门控
│  ├─ guide_state.py  语音状态机
│  ├─ tts.py          pyttsx3 封装
│  └─ imgio.py        Unicode 路径读写（规避 Windows 中文路径问题）
└─ tools/
   ├─ prepare_dataset.py    整理原始数据
   ├─ build_pairs.py        生成配对测试集（880 对）
   ├─ run_baseline.py       配对基线评估（ORB/SIFT）
   ├─ calibrate_distance.py 合成距离标定
   ├─ make_figures.py       从 CSV 重画图表（中文标签）
   ├─ collect_failures.py   失败/临界案例
   ├─ run_sequence_tests.py 合成序列测试（门控+状态机）
   ├─ demo.py               HUD 演示（webcam/视频/图片/目录；可导出事件）
   ├─ make_phase3_figures.py 序列级图表
   ├─ make_speech_ab.py     播报对照语音与听测网页
   ├─ make_diagrams.py      链路示意图
   ├─ make_ppt.py           进度版答辩 PPT（11 页，含附录）
   ├─ make_ppt_two_versions.py  进度版两版答辩 PPT（浅色 / 深色）
   ├─ make_ppt_final_versions.py 最终上台版两版 PPT（13 页；去掉进度表述、增加样例截图）
   ├─ make_ppt_ref_structure.py 按获奖参考章节结构重排的浅色版（19 页带章节导航）
   ├─ make_deck_figures.py  最终版 PPT 专用图表副本
   ├─ make_sample_screenshots.py 从 HUD 视频抽测试样例截图
   ├─ make_product_render.py 2D 产品效果示意（旧版）
   ├─ build_product_blender.py Blender 3D 建模与产品渲染
   ├─ finalize_product_render.py 渲染图裁切、阴影、引出线坐标换算
   ├─ make_market_chart.py  应用页市场小图
   ├─ make_narrated_demo.py 给 HUD 视频配合成旁白
   ├─ make_hardware_diagrams.py 硬件布局/链路示意图
   ├─ analyze_speech_ab.py  播报对照结果统计（无数据时不产生数字）
   ├─ phase5_prestudy.py    深度/语义预研（GPU 基准 + 叠色/深度图）
   ├─ esp32cam_probe.py     ESP32-S3-CAM 状态/抓拍/MJPEG 探针
   └─ esp32cam_serial.py    ESP32 串口日志抓取与 RTS 复位
└─ firmware/
   └─ lingmou_cam/         ESP32-S3-CAM 摄像头节点固件（PlatformIO；板级 bring-up 中）
```

`prepare_dataset.py` 做两件事：从 Places365 按类名筛选并导出图片；从 CMP Facade 导出图片与 mask。
原始 parquet 的 SHA256 前 16 位：

| 文件 | SHA256(前16) |
|---|---|
| places_train-00000-of-00005.parquet | D42E989798FA52D6 |
| places_train-00001-of-00005.parquet | E8E2926FFD9F475B |
| places_train-00002-of-00005.parquet | B84457F203F1E95B |
| places_train-00003-of-00005.parquet | D15B1392ED583347 |
| places_train-00004-of-00005.parquet | BAEC146ABB4B309E |
| cmp_train-*.parquet | BE2C0A23366670BA |
| cmp_test-*.parquet | E15E8492F208995F |
| cmp_eval-*.parquet | 6D67D1E16BF707C6 |

## 5. 当前进度与下一步

**已完成（2026-12-15）**

- 阶段 0：数据、指标口径（`docs/metrics.md`）、项目骨架（`docs/plan.md`）。
- 阶段 1：配对测试集（880 对）、ORB/SIFT 基线、合成距离标定、报告（`docs/phase1_report.md`）。
  - ORB（阈值 47）：test TPR 0.996、FPR 0.000、AUC 1.000；匹配中位 6.4 ms/对。
  - SIFT（阈值 31）：test TPR 0.996、FPR 0.0053、AUC 0.9999；慢约 7 倍。
  - 距离标定（合成，2–6 m 全有效）：valid 样本 MAE 0.009 m；8 m 处仅 5/20 通过阈值。
- 阶段 2/3 初版：门控、语音状态机、HUD 演示、4 段合成序列测试、失败案例集
  （`docs/phase2_3_report.md`、`docs/phase3_4_report.md`）。
  - 4 段序列“目标不在场却引导/到达”的帧数均为 0；approach/loss_recovery/switch 均到达。
  - 每帧计算中位 25 ms、p95 36 ms（640 px，CPU，不含采集/TTS；数值随负载波动）。
- 阶段 3/4 素材：序列图表、失败案例、播报对照材料（真人数据待采集）、HUD 视频与合成旁白、
  2.5 分钟视频脚本、申报书可粘贴段落（见 `docs/phase3_4_report.md`）。
- 当前答辩 PPT（浅色版，20 页，按获奖参考 PPT 的章节结构与叙事重排）：
  `results/ppt/lingmou_defense_v1_light_ref2.pptx`。结构为项目背景 / 项目介绍 / 核心技术 /
  商业模式 / 项目应用 / 社会价值 / 团队介绍 / 未来展望，顶部有固定章节导航；标题按
  1.1、1.2、2.1……编号，项目介绍新增“核心创新”页；“核心优势：为什么是我们？”按参考 PPT
  改为三类代表产品对比 + 右侧核心优势，并保留关键验证数字。竞品依据见
  `docs/competitive_landscape.md`。
  暂缺材料以占位框保留：政策原文、公开数据来源、知识产权、实践照片、团队信息、硬件照片。
  旧版 `*_sport.pptx` 是骑行防风镜版（无章节导航），深色版和其它旧文件只作存档。
- 3D 产品渲染场景：`results/figures/product_render_scene.blend`（可用 Blender 继续改外观和角度）；
  脚本 `tools/build_product_blender.py`（模型、材质、灯光、相机）与 `tools/finalize_product_render.py`
  （裁切、阴影、引出线坐标换算）。Blender 4.5.18 便携版放在项目外的 `_tools/` 目录。
- USB Camera 基础测试（2026-12-17）：分辨率/朝向/FOV/自动曝光见 `docs/camera_test.md`；
  OpenCV 下用 `--cam-index 1` 接外接摄像头（640×480，约 30fps）。
- 阶段 5 预研：GPU 基准（深度 44 ms、语义 33 ms/图，显存 <400 MB）；语义门检测需域适应
  （`docs/phase5_prestudy.md`、`results/phase5/`）。
- 阶段 6 设计稿：原型 BOM 估算 125–250 元、整机 315–620 元（目标 300/800，未核价未称重）；
  布局/链路示意图、接口表、风险清单（`docs/phase6_hardware.md`、`results/phase6/bom.csv`）。

**进行中（2026-12-22）**

- 阶段 7 硬件原型（2026-12-22 开始）：硬件物料已到货；ESP32-S3-CAM 摄像头节点固件工程
  `firmware/lingmou_cam/` 已建立并上板验证（Wi-Fi AP + MJPEG + `/capture` + `/status`）：
  PSRAM 8 MB、Flash 16 MB、OV2640 640×480 正常；`/capture` 中位约 47–71 ms，
  MJPEG 流约 25 fps；`demo.py --source stream` 冒烟测试能处理实时帧。
  已用屏幕上的店铺门脸图跑通真实摄像头 ORB 识别（干净复测 guiding 78/80 帧、约 320–350 inliers）；
  TTS/状态机也能触发，但屏幕目标状态有抖动、距离换算无效；真实门脸识别/完整端到端延迟待做。
  详细板卡事实、引脚和步骤见
  `docs/phase7_esp32cam_bringup.md`。
- 阶段 8 音频/IMU（2026-12-22）：MAX98357 + 1811 喇叭已接线（用户口述，待复核），
  固件 0.2.0 已烧录、I2S 初始化成功、`/tone` 返回 200，实际出声待确认；
  ICM42688 模块已焊排针并插在面包板上（完整丝印面朝上、芯片朝下），待接线和 I²C 验证。
  详见 `docs/phase8_audio_imu_bringup.md`。

**下一步**

1. 阶段 7：把 ESP32-S3-CAM 对准真实门脸/目标，接入现有 Python 识别/引导管线并记录真实
   画面结果与端到端延迟；再决定是否给板子加 STA 配网（见 `docs/phase7_esp32cam_bringup.md`）。
2. 找 10–15 名同学做播报策略小样本对照（`results/speech_ab/quiz_formA/B.html`，约 3–5 分钟/人）。
3. 接真实摄像头后用实拍画面复核阈值、方位/距离与端到端播报时延；补自采素材，录 2.5 分钟实拍版演示。
4. 阶段 5 后续：在 CMP Facade/自采数据上做门检测评测与微调；端侧功耗/运行频率评估。
5. 阶段 6 后续：采购原型件并询价、称重、功耗实测；物料定型后再画嘉立创EDA 原理图/PCB。
6. 阶段 8 后续：确认 MAX98357 测试音；给 ICM42688 接 I²C（VCC→3.3V，GND→GND，SCL→G2，SDA→G1，AD0→GND），完成 WHO_AM_I 和姿态验证。

**复现命令**

```powershell
$py = "C:\Users\LEGION\AppData\Local\Programs\Python\Python310\python.exe"
& $py tools\build_pairs.py
& $py tools\run_baseline.py --methods ORB,SIFT --max-side 512
& $py tools\calibrate_distance.py --method ORB --n-images 20
& $py tools\make_figures.py
& $py tools\collect_failures.py
& $py tools\run_sequence_tests.py
& $py tools\demo.py --reference data/curated/places365/s_shopfront/301_000.jpg --source dir --input data/sim/approach --name approach_hud
```

## 6. 团队任务与交接

第一轮多组协作（A1 固件/通信、A2 硬件/电气；B 组 3 人负责算法开发；C 组 C1 负责真实门脸数据采集；D 组负责论文、专利、软著、外观设计材料准备与后续申报）的
任务、目标、时间和验收标准，以及算法通过 Git 仓库在团队电脑上整合的流程，见
`docs/team_task_plan.md`；B 组单独算法分工、推荐开发路线与交付要求见
`docs/team_b_task_plan.md`；C 组单独数据采集分工、采集规范、时间表与交接要求见
`docs/team_c_task_plan.md`；D 组成果材料与知识产权分工、材料准备、时间表和保密边界见
`docs/team_d_task_plan.md`。
