# 灵眸启明 · Lingmou Qiming

**导航提示“已到达目的地附近”，面对一排相邻店铺，怎样找到指定的那一家？**

北京邮电大学学生团队研究视障人士近距离寻址中的两个问题：怎样从街景里认出指定门店，以及镜头转向邻店时，怎样及时停止沿用之前的方向提示。

[运行演示](#快速运行) · [实拍样本](data/ref/storefront_dev_1226/) · [实验记录](#实验结果) · [算法源码](src/) · [团队分工](docs/team_task_plan.md)

## 当目标从画面中消失

<table>
<tr><th width="36%">正面参考照片</th><th width="64%">程序回放 · 侧面看到目标 → 转向邻店 → 重新看到目标</th></tr>
<tr><td><img src="data/ref/storefront_dev_1226/T06_front_105.jpg" alt="目标门店 T06 正面参考图"></td><td><img src="docs/showcase/replay.gif" alt="程序由引导中转入重新寻找，目标恢复后再次进入引导"></td></tr>
</table>

本例用三张已脱敏的街拍照片做**受控回放**。程序只拿到左侧正面照作为参考。右侧依次输入目标侧照、其他店铺照片、原目标侧照，每段重复 10 帧。字幕是程序生成的播报文本，动图无声。

| 回放时间 | 匹配内点 | 系统反应 |
|---|---:|---|
| 0.5 秒 | 61 | 连续确认后提示目标在正前方 |
| 2.5 秒 | 5 | 停止原方向提示，进入重新寻找状态 |
| 5.5 秒 | 61 | 再次确认目标，恢复方向提示 |

[查看 30 帧事件记录](docs/showcase/replay.csv) · [查看回放脚本](tools/replay_showcase.py)

这里展示的是程序如何切换状态。照片经过挑选，时间由每秒 4 帧的回放速度决定。画面里的“正前方”指目标相对镜头的位置，不能据此判断门是否打开、前方是否可通行。

## 实验结果

### 从另一侧走近，增加参考角度有帮助吗？

团队在 10 家沿街门店采集了 27 张照片和 18 段视频。[浏览照片与采集说明](data/ref/storefront_dev_1226/README.md) · [照片索引](data/ref/storefront_dev_1226/index.csv)

| 正面 | 侧面一 | 侧面二 |
|:---:|:---:|:---:|
| ![T01 正面](data/ref/storefront_dev_1226/T01_front_91.jpg) | ![T01 侧面一](data/ref/storefront_dev_1226/T01_side1_92.jpg) | ![T01 侧面二](data/ref/storefront_dev_1226/T01_side2_93.jpg) |

我们从 18 段手机视频各取 5 帧，预先指定对应门店，将视频帧等比例缩至 640 像素宽。下表统计 ORB 匹配经 RANSAC 验证后，内点数达到 47 的帧数。

| 参考图处理 | 仅正面照 | 同店多角度取最高分 |
|---|---:|---:|
| 保留原始尺寸 | 3 / 90 | 34 / 90 |
| 等比例缩至 640 像素宽 | 8 / 90 | **59 / 90** |

这批样本中，统一尺度并增加参考角度后，更多画面达到了匹配阈值。但同一视频内的帧彼此相关，实验也没有加入目标缺席的负样本。**59/90 不能当作真实寻址成功率。** 多参考取最高分是离线实验，默认演示程序使用单张参考图。

[下载逐帧内点数](docs/showcase/storefront.csv) · [复核方法与字段说明](docs/showcase/README.md)

### 离线基线与动态仿真

- **图像匹配**：880 对图像中，440 对用于选择阈值，440 对留作测试。测试集含 250 对同图变换正样本与 190 对不同图负样本。ORB 和 SIFT 均检出 249 对正样本，分别误报 0 对和 1 对。[实验设计与完整结果](docs/phase1_report.md)
- **引导控制**：在走近、相似门脸干扰、目标丢失后找回、转向邻店四段合成序列中，未观察到目标缺席时仍处于引导或到达状态的帧。真实街区的误引导风险仍需独立验证。[序列测试](docs/phase2_3_report.md) · [指标定义](docs/metrics.md)

## 摄像头实测与产品设计

<table>
<tr><th width="50%">ESP32-S3-CAM 实机采集 · 拍摄电脑屏幕</th><th width="50%">可穿戴眼镜 · 产品概念渲染</th></tr>
<tr><td><img src="docs/showcase/screen.gif" alt="摄像头对准电脑屏幕中的门店图片，电脑端叠加识别状态"></td><td><img src="docs/showcase/concept.png" alt="摄像头位于镜架正中的眼镜设计效果图"></td></tr>
</table>

- **视频传输**：OV2640 以 640 × 480 推送 MJPEG。一次 30 帧短测约 24.46 fps，另测 20 次单帧抓拍，中位耗时 70.91 ms。该耗时不含识别和播报。[摄像头探针记录](docs/showcase/camera.json)
- **屏幕目标联调**：另一次 80 帧回放记录中有 78 帧处于引导状态。摄像头对准屏幕，背景也可能参与匹配，不能用于评估实地识别率或距离。[事件记录](docs/showcase/screen.csv) · [板级测试记录第 4 节](docs/phase7_esp32cam_bringup.md)
- **尚待验证**：电脑端已支持语音合成。开发板外接喇叭尚未听到测试音，惯性传感器通信不稳定。可佩戴整机尚未完成，当前原型不能用于独立通行或避障。

## 从图像到语音

| 环节 | 代码入口 | 实现 |
|---|---|---|
| 识别指定目标 | [matcher.py](src/matcher.py) | ORB 或 SIFT 匹配，用 RANSAC 估计单应性并投影参考区域 |
| 估计相对方位 | [geometry.py](src/geometry.py) | 根据目标框相对画面中心的偏移估计方位。距离估计依赖标定 |
| 判断是否提示 | [gating.py](src/gating.py) · [guide_state.py](src/guide_state.py) | 检查匹配质量和连续帧状态，控制提示、搜索与恢复 |
| 输出语音与画面 | [tts.py](src/tts.py) · [demo.py](tools/demo.py) | 电脑端合成语音、叠加状态并记录事件 |
| 采集视频 | [摄像头固件](firmware/lingmou_cam/) · [探针](tools/esp32cam_probe.py) | ESP32-S3 提供 JPEG 抓拍与 MJPEG 流 |

## 快速运行

使用 Python 3.10，在终端执行以下命令。回放使用仓库内的照片，无需开发板、GPU 或额外数据集。

~~~bash
git clone https://github.com/TANGJIHANG/lingmou-qiming.git
cd lingmou-qiming
python -m pip install numpy opencv-python Pillow PyYAML
python tools/replay_showcase.py
~~~

在 `results/showcase/` 查看 `replay.mp4` 和 `replay.csv`。演示默认静音。需要现场听提示时安装 `pyttsx3`，再运行 `python tools/replay_showcase.py --speak`。中文播报依赖本机语音包，语音不写入视频文件。

## 团队与下一步

北京邮电大学灵眸启明团队正在补采不同距离、不同时间的门店图像和相似负样本，计划分别统计误引导率、有效引导覆盖率及目标丢失后的停报延迟。

[团队协作计划](docs/team_task_plan.md) · [算法组](docs/team_b_task_plan.md) · [数据采集](docs/team_c_task_plan.md) · [成果与知识产权](docs/team_d_task_plan.md) · [原开发记录与复现说明](DEVELOPMENT.md)

公开仓库仅收录选定的脱敏街拍、演示和实验摘要。原始街拍视频、第三方数据集与完整本地输出不随仓库分发。
