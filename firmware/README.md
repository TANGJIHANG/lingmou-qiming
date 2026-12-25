# ESP32-S3-CAM 固件工程

当前工程只做第一阶段的**板级 bring-up**：

- ESP32-S3-CAM 摄像头初始化（OV2640，DVP 8 位）
- 开发板自建 Wi-Fi 热点
- MJPEG 视频流
- 单张 JPEG 抓拍
- `/status` 状态 JSON（PSRAM、Flash、分辨率、帧率、IP 等）
- MAX98357 I2S 测试音（`/tone`，串口输入 `t`）

> 状态（2026-12-22）：固件 0.1.0 已上板验证 PSRAM 8 MB、Flash 16 MB、
> OV2640 640×480、`/status`、`/capture`、`/stream`；固件 0.2.0 已烧录、I2S 初始化成功、
> `/tone` 返回 200，**MAX98357 是否实际出声尚待用户确认**。

## 上板实测（2026-12-22，COM9 / CH340）

- 串口：`PSRAM: yes`（8,386,279 bytes）、`Flash size: 16 MB`、摄像头 PID=0x26（OV2640）
- `/capture` 20 次：median 46.81 ms、mean 53.61 ms、p95 105.18 ms，640×480
- `/stream` 30 帧：首帧 50.36 ms，近似 25.19 fps，640×480
- 测试网络：开发板 SoftAP `LingmouCam`；电脑通过手机 USB 网络共享保留外网，
  因此模型连接不会因切换 WLAN 而中断

`tools/demo.py --source stream` 已用实时流做过 5 帧冒烟测试，能正常接入；
真实门脸识别需要把板子对准目标并先获取参考图，尚未完成。

同一天还做了一次屏幕目标识别：用 ESP32 抓拍笔记本屏幕上的店铺门脸图作为参考，
运行 80 帧，`guiding` 74 帧、`idle` 2 帧、`searching` 4 帧，目标阶段约 700–808 inliers。
该次输入吞吐异常偏低（约 1.9 fps），复位开发板后原始流恢复到约 24 fps；原因待定位。
重新对准后的干净复测为 `guiding` 78/80 帧、约 318–353 inliers、纯计算 median 8 ms；
这说明识别链路能跑通，但还不是真实门脸测试，也不是完整端到端时延结果。
> MAX98357 与 1811 喇叭已接到开发板（待上电听声复核）；ICM42688 模块已焊好排针并
> 插在面包板上，当前为完整丝印面朝上、芯片朝下，尚未接线/上电；电池/升压板仍未接入。
> 当前先用 USB 供电调试。

## 1. 硬件

- 开发板：果云 GOOUUU **ESP32-S3-CAM**，ESP32-S3-WROOM-1 **N16R8**（16 MB Flash / 8 MB Octal PSRAM）
- 摄像头：板载 24P FPC 摄像头座，当前配 **OV2640**
- 板级定义：`boards/lingmou_esp32s3_cam.json`（DIO Flash + OPI PSRAM，16 MB 分区）
- 两个 USB-C 口：
  - **TTL / UART**：CH340C，用于烧录、串口日志
  - **OTG**：ESP32-S3 原生 USB（GPIO19/20）
  - **第一次烧录请用 TTL 口**，不要用 OTG 口

摄像头引脚与 [GOOUUU ESP32-S3-CAM 引脚图](https://www.16302.com/devboard/goouuu_esp32s3_cam) 和 ESP32S3_EYE 兼容定义一致，见 `lingmou_cam/include/camera_pins.h`。

## 2. 编译与烧录

首次使用先安装 Python 侧工具：

```powershell
$py = "C:\Users\LEGION\AppData\Local\Programs\Python\Python310\python.exe"
& $py -m pip install -r "D:\资料\大挑\灵眸启明\firmware\requirements.txt"
```

首次编译会自动下载 ESP32 Arduino 工具链（较大），需要联网。

先确认 Windows 能看到 CH340C 串口：

```powershell
Get-CimInstance Win32_SerialPort | Select-Object DeviceID,Name
```

找到类似 `USB-SERIAL CH340 (COM5)` 的端口后：

```powershell
$py = "C:\Users\LEGION\AppData\Local\Programs\Python\Python310\python.exe"

# 编译
& $py -m platformio run -d "D:\资料\大挑\灵眸启明\firmware\lingmou_cam"

# 烧录（把 COM5 换成实际端口）
& $py -m platformio run -d "D:\资料\大挑\灵眸启明\firmware\lingmou_cam" -t upload --upload-port COM5

# 看串口日志
& $py -m platformio device monitor -d "D:\资料\大挑\灵眸启明\firmware\lingmou_cam" -p COM5 -b 115200
```

如果自动复位不成功：按住板上的 **BOOT**，点按一下 **RST**，再松开 BOOT，重新执行烧录。

## 3. 启动后使用

烧录后开发板会建立一个 2.4 GHz 热点：

- SSID：`LingmouCam`
- 密码：`lingmou2026`
- 开发板 IP：`192.168.4.1`

用笔记本连接这个热点后，浏览器打开：

- 控制页：`http://192.168.4.1/`
- 状态：`http://192.168.4.1/status`
- 抓拍：`http://192.168.4.1/capture`
- MJPEG 视频流：`http://192.168.4.1:81/stream`
- 测试音：`http://192.168.4.1/tone`

串口日志应明确打印：

- `PSRAM: yes/no`
- `Flash size: xx MB`
- `摄像头初始化成功：PID=...，640x480，JPEG质量=12`
- Wi-Fi AP 状态和 IP 地址
- `I2S 音频初始化成功：BCLK=GPIO14，LRC=GPIO21，DIN=GPIO47，16000 Hz`

## 4. 用 Python 探针测试

```powershell
& $py "D:\资料\大挑\灵眸启明\tools\esp32cam_probe.py"
```

它会读取 `/status`、连续抓拍 `/capture`、尝试用 OpenCV 打开 `/stream`，结果写入
`results/phase7_esp32cam/`。

注意：`/capture` 的耗时是“采集 + 编码 + HTTP 往返”，不等于完整的“识别 + 语音播报”端到端延迟。

## 5. 引脚与后续接线约束

当前已占用：

- OV2640 DVP：GPIO4-13、15-18（摄像头座内部连接）
- USB OTG：GPIO19/20
- CH340C 串口：GPIO43/44
- WS2812 板载 RGB：GPIO48
- 若 PSRAM 为 8 MB Octal，则 GPIO35-42 也不应外接

已接线但待上板验证：

- MAX98357 I2S：BCLK=GPIO14，LRC=GPIO21，DIN=GPIO47；VIN=5V，GND 共地（固件 0.2.0）

暂未接线：

- ICM42688 I2C：SDA=GPIO1，SCL=GPIO2；VCC=3.3V，GND 共地，AD0=GND（模块已插面包板，待接）
- 电池/充电/升压：TP4056 + MT3608 在独立验证后再接入 5V 引脚

安全提醒：当前 TP4056 模块标称 1 A 充电；500 mAh 的 601452 电池建议充电电流约 250 mA
（0.5C）。接电池前需要确认/修改充电电流设置，不能直接把 1 A 充电长期接到 500 mAh 电池上。
MT3608 必须先空载调到 5.0 V，再连接开发板 5V 引脚。

正式接线前需要按实际开发板丝印、照片和电压再次核对；尤其是 5V 供电、电池极性和共地。

## 6. 下一步

1. 接回 TTL USB-C，确认 COM 端口，烧录 0.2.0；
2. 串口确认 `I2S 音频初始化成功`，访问 `/tone` 或串口输入 `t` 听 440 Hz；
3. 摄像头/视频流和识别链路继续保存/复测；
4. 给找到的 ICM42688 焊排针、接 I2C，再做 I2C 扫描和姿态验证；
5. 音频/IMU 稳定后再接电池和 MT3608，先确认 TP4056 限流与 5V 输出。
