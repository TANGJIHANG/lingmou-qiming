#pragma once

// GOOUUU ESP32-S3-CAM / ESP32S3-EYE 兼容的 OV2640 DVP 引脚。
// 依据：GOOUUU ESP32-S3-CAM 引脚图与 profharris/GOOUUU_ESP32-S3-CAM README。
// 注意：摄像头复用 GPIO4-13、15-18；GPIO14 未被摄像头占用。

#define PWDN_GPIO_NUM   -1   // PWDN 常接地
#define RESET_GPIO_NUM  -1   // OV_RESET 与 EN 共用

#define XCLK_GPIO_NUM   15
#define SIOD_GPIO_NUM   4
#define SIOC_GPIO_NUM   5

#define Y9_GPIO_NUM     16   // D7
#define Y8_GPIO_NUM     17   // D6
#define Y7_GPIO_NUM     18   // D5
#define Y6_GPIO_NUM     12   // D4
#define Y5_GPIO_NUM     10   // D3
#define Y4_GPIO_NUM     8    // D2
#define Y3_GPIO_NUM     9    // D1
#define Y2_GPIO_NUM     11   // D0

#define VSYNC_GPIO_NUM  6
#define HREF_GPIO_NUM   7
#define PCLK_GPIO_NUM   13
