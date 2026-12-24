# 阶段 8：MAX98357 音频 / ICM42688 IMU bring-up

日期：2026-12-22  
状态：固件 0.2.0 已烧录到 COM9，串口确认 I2S 初始化成功、`/tone` 返回 HTTP 200；
MAX98357 是否实际出声尚待用户确认。ICM42688 模块已于 2026-12-23 找到，待接线和上电验证。

## 1. MAX98357A 接线

使用 2.54 mm 母对母杜邦线（开发板与功放都是公排针时）。照片中绿色喇叭端子朝上、
7 针排针朝下时，MAX98357 排针从左到右为：

```
LRC  BCLK  DIN  GAIN  SD  GND  VIN
```

| MAX98357A | ESP32-S3-CAM |
|---|---|
| LRC | GPIO21（丝印 G21） |
| BCLK | GPIO14（丝印 G14） |
| DIN | GPIO47（丝印 G47） |
| VIN | 5V（左排针最下方，RST 一侧） |
| GND | GND（右排针最下方，TTL 一侧） |
| GAIN | 悬空（默认约 9 dB） |
| SD | 悬空（默认 L+R 混合单声道） |

1811 喇叭接绿色端子：PCB 丝印 ⊖ 接喇叭负极，⊕ 接正极。
MAX98357 的扬声器输出是 BTL 桥接输出，**不能把任何一端接 GND**。

注意：

- 先拔掉 TTL USB 再接线；目前只用 USB 5V 测试，不要接电池、TP4056、MT3608。
- 功放峰值电流较大；若接上后 ESP32 重启，先降低音量，或给功放独立 5V（必须共地）。
- 官方模块默认 GAIN 悬浮约 9 dB、SD 悬浮为 (L+R)/2 混合；3.3V I2S 逻辑可直接接，
  功放可用 5V 供电。参考：
  [Adafruit MAX98357 pinouts](https://learn.adafruit.com/adafruit-max98357-i2s-class-d-mono-amp/pinouts)。

## 2. 固件支持（版本 0.2.0）

`firmware/lingmou_cam/src/main.cpp` 增加：

- I2S 初始化：BCLK=GPIO14、LRC=GPIO21、DIN=GPIO47
- 采样率 16000 Hz、16 bit、双声道（左右写同一份单声道数据）
- `GET /tone`：播放 440 Hz / 600 ms 低幅度测试音，返回 JSON
- 串口输入 `t`：同样播放 440 Hz / 600 ms 测试音
- `/status` 增加 `audio_ready` 和 `tone_url`
- `/` 控制页增加“播放 440 Hz 测试音”链接

当前固件不自动播放启动音，避免接线/上电时突然出声。

本地编译结果（2026-12-22）：

- `platformio run`：`SUCCESS`
- RAM：48,592 / 327,680 bytes（14.8%）
- Flash：803,613 / 6,553,600 bytes（12.3%）
- 编译通过不代表上板音频已经成功。

上板日志（2026-12-22，COM9，固件 0.2.0）：

- 串口：`I2S 音频初始化成功：BCLK=GPIO14，LRC=GPIO21，DIN=GPIO47，16000 Hz`
- `GET http://192.168.4.1/tone` 返回 HTTP 200；
  `{"ok":true,"freq_hz":440,"duration_ms":600}`
- 用笔记本自带麦克风录 3 秒、期间触发测试音：未能从录音中检出明显的 440 Hz 峰值；
  可能是麦克风离喇叭太远/未拾音，也可能是功放/喇叭链路还没有出声。**需要用户现场听声确认**。

## 3. 上板测试步骤

1. 断电检查 5V/GND 是否短路，确认喇叭接在绿色端子而不是排针；
2. 接 TTL Type-C 到电脑，确认 CH340 COM 口；
3. 烧录 0.2.0 固件，串口 115200 查看：
   - `I2S 音频初始化成功：BCLK=GPIO14，LRC=GPIO21，DIN=GPIO47，16000 Hz`
4. 浏览器打开 `http://192.168.4.1/tone`，或在串口输入 `t`；
5. 能听到低音量的 440 Hz 蜂鸣即为功放/喇叭链路通；
6. 如果没有声音，依次检查：
   - MAX98357 的 VIN 是否 5V、GND 是否共地；
   - SD 是否被误接 GND（会 shutdown）；
   - 喇叭是否接在绿色端子，端子螺丝是否压紧裸线；
   - I2S 三根线是否对应 LRC=G21、BCLK=G14、DIN=G47；
   - 代码里的 I2S 引脚是否与接线一致。

测试时按“单个流客户端”操作 `/stream`；如之前观察到的帧率骤降复发，先复位开发板再测。

## 4. ICM42688 IMU 接线（2026-12-23 找到模块，待上板）

模块是一块 8 针 ICM-42688-P 小板，silkscreen 为缩写。按照片和常见的
8 针 I42688-A 定义，暂按以下方式接（**以模块背面完整丝印/实物为准**）：

| 小板标记 | 功能 | ESP32-S3-CAM |
|---|---|---|
| V | 3V3（VDD/VDDIO） | 3V3 |
| G | GND | GND |
| L | CLK / SCL | GPIO2（G2） |
| A | MOSI / SDA | GPIO1（G1） |
| C | CS | 3V3（I²C 模式，CS 拉高） |
| S | FSY/FSYNC | GND（不用同步时接地） |
| M（丝印可能像 I） | MISO / AD0 | GND（I²C 地址 0x68） |
| I（或 J） | INT | 悬空（可选） |

注意：

- **只用 3.3V**，不要接 5V；ICM-42688-P 的 VDD/VDDIO 范围是 1.7–3.6V。
- 小板 8 个孔目前没有焊排针；需要先焊 2×4 公排针或直接焊细线，才能用杜邦线连接。
- 模块本身可能没有 I²C 上拉电阻。若 I²C 扫描不稳定，在 L（SCL）和 A（SDA）到 3.3V
  各加 4.7 kΩ；ESP32 内部上拉只能临时使用。参考：
  [I42688-A pinout](https://github.com/vdoom/boards/tree/main/i42688-a)。
- 下一步固件计划：`Wire` 使用 GPIO1/2，I²C 100 kHz，扫描地址 `0x68/0x69`，
  读取 WHO_AM_I（`0x75`，预期 `0x47`），再加入加速度/角速度读取。
- 当前尚未写 IMU 读取固件，也未做 I²C 上板验证。
