# 阶段 7：ESP32-S3-CAM 硬件原型 Bring-up（进行中）

> 日期：2026-12-22。  
> 状态：**固件工程与工具链已准备，尚未上板烧录，尚无实机结果。**  
> 本文件只记录硬件事实、假设和待测项；所有实测数据待开发板连接后补填。

## 1. 已到货的关键物料

- ESP32-S3-CAM 开发板（果云 GOOUUU / 卖家“信泰微电子”），型号标注 N16R8，带 OV2640 摄像头
- MAX98357 I2S 功放模块、1811 腔体喇叭（8Ω 1W）
- ICM-42688 模块（国产芯片版）
- 3.7V 500mAh 聚合物锂电池、TP4056 Type-C 充电保护模块、MT3608 升压模块
- USB-A → Type-C 数据线、PH2.0 端子线、杜邦线、排针、拨动开关、M2 螺丝等
- 骑行眼镜框

## 2. 开发板事实与引脚

### 2.1 板子信息

根据 [果云 GOOUUU ESP32-S3-CAM 引脚图](https://www.16302.com/devboard/goouuu_esp32s3_cam)：

- 主控：ESP32-S3-WROOM-1 N16R8（16 MB Flash，8 MB Octal PSRAM）
- 40 针（2×20）2.54 mm 排针
- 摄像头：24P FPC，OV2640，SCCB + 8 位 DVP
- 双 Type-C：
  - TTL：CH340C USB-UART，DTR/RTS 自动复位，用于烧录/日志
  - OTG：原生 USB，GPIO19/20
- microSD：1-bit SDIO（CMD=38，CLK=39，DAT0=40）
- 板载 WS2812 RGB：GPIO48（5V 供电）
- BOOT 按键：GPIO0，RST 按键：EN

> 注意：网上有资料显示部分批次原理图 BOM 标 N8、无 PSRAM；实际是否带 8 MB PSRAM 必须用串口日志和 `ESP.getPsramSize()` 验证。如果读不到 PSRAM，固件会自动降级到 QVGA + DRAM，但仍需重新确认物料型号。

### 2.2 摄像头 DVP 引脚

| 信号 | GPIO | 说明 |
|---|---:|---|
| XCLK | 15 | 摄像头时钟 |
| SIOD / SDA | 4 | SCCB |
| SIOC / SCL | 5 | SCCB |
| VSYNC | 6 | 场同步 |
| HREF | 7 | 行同步 |
| PCLK | 13 | 像素时钟 |
| D0 / Y2 | 11 | 像素数据 |
| D1 / Y3 | 9 | 像素数据 |
| D2 / Y4 | 8 | 像素数据 |
| D3 / Y5 | 10 | 像素数据 |
| D4 / Y6 | 12 | 像素数据 |
| D5 / Y7 | 18 | 像素数据 |
| D6 / Y8 | 17 | 像素数据 |
| D7 / Y9 | 16 | 像素数据 |
| PWDN | — | 常接地，不接 GPIO |
| RESET | — | 与 EN 共网络，不接 GPIO |

### 2.3 后续外设候选引脚（未接线）

- MAX98357：BCLK=GPIO14，LRC=GPIO21，DIN=GPIO47
- ICM42688：SDA=GPIO1，SCL=GPIO2
- 这些引脚必须避开摄像头、USB、SD 卡、PSRAM、RGB、Strapping（GPIO0/3/45/46）。

## 3. 当前固件

工程路径：`firmware/lingmou_cam/`

- 框架：Arduino + PlatformIO
- 平台：`espressif32@6.9.0`（首次编译时需要联网下载）
- 板级定义：`firmware/lingmou_cam/boards/lingmou_esp32s3_cam.json`
  （N16R8，DIO Flash + OPI PSRAM，使用 `default_16MB.csv` 分区）
- 摄像头库：`espressif/esp32-camera@^2.0.4`
- 当前功能：
  - 启动 Wi-Fi AP：`LingmouCam` / `lingmou2026`
  - `/stream`：MJPEG（端口 81）
  - `/capture`：单张 JPEG
  - `/status`：JSON
  - `/`：简单控制页
- **编译与上板状态（2026-12-22）**：PlatformIO 6.2.0 编译通过，并已通过
  TTL Type-C（CH340，COM9）烧录、启动；串口和摄像头链路已验证，详见 4.0。

## 4. Bring-up 步骤与判定标准

### 4.0 首轮实机验证（2026-12-22）

已通过 TTL Type-C（CH340，COM9）烧录并启动：

- `PSRAM: yes`，total 8,386,279 bytes（8 MB OPI PSRAM）
- Flash 16 MB
- 摄像头初始化成功：PID=0x26（OV2640），640×480，JPEG 质量 12
- 热点 `LingmouCam` 启动，`/status` 返回 HTTP 200，`/capture`、`/stream` 可用

测试时的网络方式：电脑通过**手机 USB 网络共享**保持外网，WLAN 连接 `LingmouCam`，
这样模型连接不会中断；测试结束后恢复。

实测（`tools/esp32cam_probe.py`，最近一次结果在 `results/phase7_esp32cam/summary.json`）：

- `/capture` 20 次：mean 82.51 ms、median 70.91 ms、p95 144.20 ms、min 42.91 ms、max 163.64 ms；
  640×480 JPEG（多轮测试 median 46.8–70.9 ms，随无线链路波动）
- `/stream` 30 帧：首帧 76.01 ms，近似 24.46 fps，帧间隔 mean 40.88 ms；640×480
  （另一轮约 25.19 fps）
- `/status`：PSRAM 8.0 MB、Flash 16 MB、free heap 235 KB

注意：`/capture` 耗时是“采集 + JPEG 编码 + HTTP 传输”，不是完整识别/语音端到端延迟；
流帧率是 OpenCV 读帧近似值。

已将 ESP32 的 MJPEG 流接入现有 `tools/demo.py` 做冒烟测试（2026-12-22）：
`--source stream --input http://192.168.4.1:81/stream --max-frames 5` 能正常处理 5 帧；
该次纯计算 median 5.9 ms、p95 17.5 ms。但当时相机没有对准门脸参考目标，
这只是**采集与处理链路冒烟测试**，不代表真实门脸识别通过或端到端延迟结果。

### 4.1 真实摄像头识别（屏幕上的店铺门脸图，2026-12-22）

- 参考图：`data/ref/phase7/phase7_target_ref.jpg`（用 ESP32 摄像头现场抓拍的笔记本屏幕，
  屏幕上是一张店铺门脸照片）
- 运行：`tools/demo.py --reference <该参考图> --source stream
  --input http://192.168.4.1:81/stream`（`--max-frames 80`，`--hud-mode clean`）
- 首次结果：80 帧中 `guiding` 74 帧、`idle` 2 帧、`searching` 4 帧；目标阶段的
  `n_inliers` 约 700–808；输出 `results/phase7_esp32cam/screen_target_live/`。
  该次输入吞吐异常低（80 帧约 42.8 s，约 1.9 fps）；复位开发板后原始 MJPEG 流恢复
  （80 帧约 24.1 fps），原因尚待定位。
- **重新对准后干净复测**：80 帧约 4.8 s；`guiding` 78 帧、`idle` 2 帧；
  `n_inliers` 约 318–353；第 2 帧触发“目标在你正前方”；纯计算 median 7.9 ms、p95 8.5 ms；
  输出 `results/phase7_esp32cam/screen_target_live_clean/`。
- 这次屏幕目标的 `distance_m` 为 0.0（距离换算对该屏幕目标无效，需要真实门脸重新标定），
  因此不能把该数值当作实际距离。

结论边界：这证明 **ESP32 摄像头画面已经能进入现有 ORB 识别/引导状态机**，
但目标只是屏幕上的门脸图，且尚未测完整端到端时延，不能当作真实门脸 / 实地测试结果。

### 4.2 语音播报与状态机（屏幕目标，2026-12-22）

- 同一参考图/流，增加 `--speak`，运行 40 帧（`screen_target_speak_test2/`）。
- 触发播报的首帧：第 2 帧“目标在你正前方。”（约 372 inliers）；
  之后出现“目标暂时看不到，请稍向左转……”和“已到达，门在你正前方。”。
- 该次状态统计：`idle` 2、`guiding` 9、`searching` 17、`arrived` 12；
  纯计算（不含采集/显示/TTS）median 7.3 ms、p95 11.2 ms。
- 屏幕目标仍不稳定，且 `distance_m`（约 2.28 m）明显不是实际屏幕距离，
  说明必须先对真实门脸重新获取参考图并标定距离，不能把这个“已到达”当真。
- 一次过曝情况下（屏幕高光）曾出现全 `idle`、未触发播报；等待自动曝光恢复后重试成功。
  这提醒实际使用时要避免强光/反光导致画面过曝。
- pyttsx3 调用过程无报错；**从摄像头曝光到扬声器出声起点的端到端时延仍未测量**，
  不能用前面的纯计算时间代替。

当前固件是 **SoftAP-only**，热点本身没有外网；`BUPT-mobile` 是 WPA2-Enterprise（802.1X），
简单 WPA2-PSK 固件不能直接连接。后续若要长期使用，应给固件加 STA 配网，连接手机 2.4 GHz
热点或家用路由器。

1. **连接与烧录**
   - 使用 TTL Type-C 口（CH340C）连接笔记本；
   - 确认串口（如 COM5）；
   - 编译并烧录，串口 115200 输出启动日志。
2. **板子自检**
   - 日志打印 `PSRAM: yes` 和 `Flash size: 16 MB`（与 N16R8 相符）；
   - 日志打印摄像头成功初始化，分辨率 640×480；
   - 摄像头无 FPC 松动/接触不良。
3. **网络与视频流**
   - 笔记本连接 `LingmouCam`；
   - `/status` 返回 JSON；
   - `/capture` 返回 JPEG；
   - `/stream` 在浏览器或 OpenCV 中可见；
   - 用 `tools/esp32cam_probe.py` 记录抓拍耗时、流帧率，存到 `results/phase7_esp32cam/`。
4. **接入现有 Python 管线**
   - 用网络摄像头作为输入，复核 ORB/SIFT 在真实画面上的表现；
   - 记录采集、识别、语音播报各段延迟；
   - 此时才把结果写入报告，明确“实机测试”与“旧离线结果”的区别。
5. **音频/IMU/电源**
   - 摄像头链路稳定后再接 MAX98357、ICM42688；
   - 电池供电前先单独验证 TP4056 和 MT3608 输出电压，禁止带板盲目上电。
   - 本项目买的 TP4056 模块为 1 A 版本，而电池是 601452 500 mAh；500 mAh 电池按 0.5C 充电也
     只有约 250 mA。接电池前必须确认/调整 TP4056 的充电电流设定（改 Rprog 或用限流充电板），
     不要把 1 A 充电直接长时间接在 500 mAh 电池上。
   - MT3608 是可调升压板，接 ESP32 的 5V 引脚前先空载调压到 5.0 V，并核对电池极性。

## 5. 待用户配合

- 将 ESP32-S3-CAM 用 USB-A→Type-C 数据线接到笔记本的 **TTL** 口；
- 拍一张开发板正面和背面的照片（确认丝印、Type-C 标识、排针焊接情况、摄像头 FPC 连接）；
- 如果 Windows 不识别串口，需要安装 CH340 驱动；
- 确认是否已经给 40 针排针焊好；如果没焊，需要先焊接排针再接入外设。

## 6. 当前未完成项

- [ ] 上板烧录与串口验证
- [ ] PSRAM/Flash 实测
- [ ] 摄像头实际分辨率、帧率、FOV
- [ ] 真实画面下的识别/方位/距离复核
- [ ] MAX98357 + 喇叭音频链路
- [ ] ICM42688 I2C 读取与姿态数据
- [ ] 电池/充电/升压/开关电源链路
- [ ] 3D 打印摄像头支架/外壳（需要摄像头和镜框实物尺寸）

## 7. 参考

- 果云 GOOUUU ESP32-S3-CAM 引脚图：https://www.16302.com/devboard/goouuu_esp32s3_cam
- GOOUUU ESP32-S3-CAM 引脚说明：https://github.com/profharris/GOOUUU_ESP32-S3-CAM
