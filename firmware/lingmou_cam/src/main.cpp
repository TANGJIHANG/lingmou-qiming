/**
 * 灵眸启明 · ESP32-S3-CAM 第一版 bring-up 固件
 *
 * 目标：
 *  1. 验证 GOOUUU ESP32-S3-CAM / OV2640 的摄像头初始化；
 *  2. 启动 Wi-Fi 热点（无需先知道实验室 Wi-Fi 密码）；
 *  3. 提供 MJPEG 视频流、单张抓拍和状态 JSON；
 *  4. 通过串口输出 PSRAM / Flash / 摄像头 / Wi-Fi 状态。
 *
 * 默认热点：LingmouCam，密码：lingmou2026
 * 视频流：http://192.168.4.1:81/stream
 * 抓拍：  http://192.168.4.1/capture
 * 状态：  http://192.168.4.1/status
 *
 * 注意：目前只验证“板载摄像头 + USB 供电 + Wi-Fi 推流”，
 *       还没有接 MAX98357、咪头、ICM42688 或电池。
 */

#include <Arduino.h>
#include <WiFi.h>
#include <esp32-hal-psram.h>
#include <esp_camera.h>
#include <esp_http_server.h>
#include <driver/i2s.h>
#include <math.h>

#include "camera_pins.h"

// ── 固件 / 网络配置 ─────────────────────────────────────────────────────────

static constexpr const char* kFirmwareVersion = "0.2.0";
static constexpr const char* kBoardName = "GOOUUU ESP32-S3-CAM";

static constexpr const char* kApSsid = "LingmouCam";
static constexpr const char* kApPassword = "lingmou2026";

static constexpr uint16_t kControlPort = 80;
static constexpr uint16_t kStreamPort = 81;
static constexpr uint16_t kControlCtrlPort = 32768;
static constexpr uint16_t kStreamCtrlPort = 32769;

// MAX98357A I2S 音频引脚（与接线文档一致）。
static constexpr int kI2sBclkPin = 14;
static constexpr int kI2sLrcPin = 21;
static constexpr int kI2sDinPin = 47;
static constexpr uint32_t kAudioSampleRate = 16000;
static constexpr float kToneAmplitude = 0.12f;

// ── 全局状态 ─────────────────────────────────────────────────────────────────

static httpd_handle_t gControlServer = nullptr;
static httpd_handle_t gStreamServer = nullptr;

static bool gPsramPresent = false;
static bool gAudioReady = false;
static framesize_t gFrameSize = FRAMESIZE_VGA;
static int gFrameWidth = 640;
static int gFrameHeight = 480;
static int gJpegQuality = 12;

// 仅用于 /status 的粗略统计，不是严格帧率测量。
static volatile float gStreamFps = 0.0f;
static uint32_t gLastStreamFrameMs = 0;
static uint32_t gStreamFrames = 0;

// ── 摄像头初始化 ─────────────────────────────────────────────────────────────

static bool initCamera() {
  camera_config_t config = {};

  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;

  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_sccb_sda = SIOD_GPIO_NUM;
  config.pin_sccb_scl = SIOC_GPIO_NUM;

  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;

  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;

  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_JPEG;

  gPsramPresent = psramFound();
  if (gPsramPresent) {
    // N16R8 版本优先用 PSRAM，VGA + 双缓冲，适合连续推流。
    config.frame_size = FRAMESIZE_VGA;
    config.fb_location = CAMERA_FB_IN_PSRAM;
    config.fb_count = 2;
    config.grab_mode = CAMERA_GRAB_LATEST;
    gFrameSize = FRAMESIZE_VGA;
    gFrameWidth = 640;
    gFrameHeight = 480;
    gJpegQuality = 12;
  } else {
    // 如果没有检测到 PSRAM，降级到 DRAM + 单缓冲的 QVGA，
    // 仍然可以验证摄像头和网络链路。
    config.frame_size = FRAMESIZE_QVGA;
    config.fb_location = CAMERA_FB_IN_DRAM;
    config.fb_count = 1;
    config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
    gFrameSize = FRAMESIZE_QVGA;
    gFrameWidth = 320;
    gFrameHeight = 240;
    gJpegQuality = 14;
  }
  config.jpeg_quality = gJpegQuality;

  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("摄像头初始化失败，err=0x%x\n", (unsigned)err);
    return false;
  }

  sensor_t* s = esp_camera_sensor_get();
  if (s) {
    Serial.printf("摄像头初始化成功：PID=0x%02X，%dx%d，JPEG质量=%d\n",
                  (unsigned)s->id.PID, gFrameWidth, gFrameHeight, gJpegQuality);
  } else {
    Serial.println("摄像头初始化成功，但读取 sensor_t 失败");
  }

  return true;
}

// ── MAX98357A I2S 音频 ──────────────────────────────────────────────────────

static bool initI2sAudio() {
  i2s_config_t config = {};
  config.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_TX);
  config.sample_rate = kAudioSampleRate;
  config.bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT;
  config.channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT;
  config.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  config.intr_alloc_flags = ESP_INTR_FLAG_LEVEL1;
  config.dma_buf_count = 8;
  config.dma_buf_len = 256;
  config.use_apll = false;
  config.tx_desc_auto_clear = true;
  config.bits_per_chan = I2S_BITS_PER_CHAN_DEFAULT;

  esp_err_t err = i2s_driver_install(I2S_NUM_0, &config, 0, nullptr);
  if (err != ESP_OK) {
    Serial.printf("I2S 驱动安装失败，err=0x%x\n", (unsigned)err);
    return false;
  }

  i2s_pin_config_t pins = {};
  pins.mck_io_num = I2S_PIN_NO_CHANGE;
  pins.bck_io_num = kI2sBclkPin;
  pins.ws_io_num = kI2sLrcPin;
  pins.data_out_num = kI2sDinPin;
  pins.data_in_num = I2S_PIN_NO_CHANGE;

  err = i2s_set_pin(I2S_NUM_0, &pins);
  if (err != ESP_OK) {
    Serial.printf("I2S 引脚设置失败，err=0x%x\n", (unsigned)err);
    i2s_driver_uninstall(I2S_NUM_0);
    return false;
  }

  err = i2s_set_clk(I2S_NUM_0, kAudioSampleRate,
                    I2S_BITS_PER_SAMPLE_16BIT, I2S_CHANNEL_STEREO);
  if (err != ESP_OK) {
    Serial.printf("I2S 时钟设置失败，err=0x%x\n", (unsigned)err);
    i2s_driver_uninstall(I2S_NUM_0);
    return false;
  }

  gAudioReady = true;
  Serial.printf("I2S 音频初始化成功：BCLK=GPIO%d，LRC=GPIO%d，DIN=GPIO%d，%u Hz\n",
                kI2sBclkPin, kI2sLrcPin, kI2sDinPin, (unsigned)kAudioSampleRate);
  return true;
}

static void playTone(float freqHz, uint32_t durationMs, float amplitude) {
  if (!gAudioReady) {
    return;
  }

  if (freqHz < 80.0f) freqHz = 80.0f;
  if (freqHz > 2000.0f) freqHz = 2000.0f;
  if (durationMs < 50) durationMs = 50;
  if (durationMs > 2000) durationMs = 2000;
  if (amplitude < 0.0f) amplitude = 0.0f;
  if (amplitude > 0.25f) amplitude = 0.25f;

  const uint32_t totalFrames = (kAudioSampleRate * durationMs) / 1000;
  const uint32_t fadeFrames = (kAudioSampleRate * 10) / 1000 + 1;
  const uint32_t chunkFrames = 256;
  static int16_t samples[chunkFrames * 2];
  const float twoPi = 6.28318530718f;
  float phase = 0.0f;
  uint32_t done = 0;

  while (done < totalFrames) {
    uint32_t n = totalFrames - done;
    if (n > chunkFrames) {
      n = chunkFrames;
    }
    for (uint32_t i = 0; i < n; ++i) {
      uint32_t index = done + i;
      float env = 1.0f;
      if (index < fadeFrames) {
        env = (float)index / (float)fadeFrames;
      } else if (totalFrames - index < fadeFrames) {
        env = (float)(totalFrames - index) / (float)fadeFrames;
      }
      float value = sinf(phase) * amplitude * env;
      int16_t sample = (int16_t)(value * 32767.0f);
      samples[2 * i] = sample;
      samples[2 * i + 1] = sample;
      phase += twoPi * freqHz / (float)kAudioSampleRate;
      if (phase >= twoPi) {
        phase -= twoPi;
      }
    }

    size_t written = 0;
    esp_err_t err = i2s_write(I2S_NUM_0, samples,
                              n * 2 * sizeof(int16_t), &written, portMAX_DELAY);
    if (err != ESP_OK) {
      Serial.printf("I2S 写入失败，err=0x%x\n", (unsigned)err);
      break;
    }
    done += n;
  }
}

// ── HTTP 响应 ────────────────────────────────────────────────────────────────

static esp_err_t rootHandler(httpd_req_t* req) {
  static const char kRootHtml[] = R"HTML(<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>灵眸启明 · ESP32-S3-CAM</title>
  <style>
    body { font-family: system-ui, "Microsoft YaHei", sans-serif; margin: 24px; color: #17212b; }
    h1 { font-size: 22px; }
    code { background: #f1f3f5; padding: 2px 6px; border-radius: 4px; }
    .box { border: 1px solid #d9dee5; border-radius: 8px; padding: 14px; margin: 14px 0; }
    img { max-width: 100%; border: 1px solid #d9dee5; border-radius: 6px; }
  </style>
</head>
<body>
  <h1>灵眸启明 · ESP32-S3-CAM</h1>
  <div class="box">
    <p>热点：<code>LingmouCam</code>，密码：<code>lingmou2026</code></p>
    <p><a href="/status">状态 JSON</a> · <a href="/capture">单张抓拍</a> · <a id="stream-link" href="#">MJPEG 流</a> · <a href="/tone">播放 440 Hz 测试音</a></p>
  </div>
  <img id="preview" alt="MJPEG 视频流" src="">
  <script>
    const streamUrl = window.location.protocol + "//" + window.location.hostname + ":81/stream";
    document.getElementById("preview").src = streamUrl;
    document.getElementById("stream-link").href = streamUrl;
  </script>
</body>
</html>
)HTML";

  httpd_resp_set_type(req, "text/html; charset=utf-8");
  httpd_resp_set_hdr(req, "Cache-Control", "no-store");
  return httpd_resp_send(req, kRootHtml, strlen(kRootHtml));
}

static String buildStatusJson() {
  String ip = WiFi.softAPIP().toString();
  String json;
  json.reserve(800);
  json += "{";
  json += "\"firmware\":\""; json += kFirmwareVersion; json += "\",";
  json += "\"board\":\""; json += kBoardName; json += "\",";
  json += "\"wifi_mode\":\"AP\",";
  json += "\"ap_ssid\":\""; json += kApSsid; json += "\",";
  json += "\"ip\":\""; json += ip; json += "\",";
  json += "\"stream_url\":\"http://"; json += ip; json += ":81/stream\",";
  json += "\"capture_url\":\"http://"; json += ip; json += "/capture\",";
  json += "\"tone_url\":\"http://"; json += ip; json += "/tone\",";
  json += "\"audio_ready\":"; json += gAudioReady ? "true" : "false"; json += ",";
  json += "\"psram\":\""; json += gPsramPresent ? "true" : "false"; json += "\",";
  json += "\"psram_mb\":"; json += String(ESP.getPsramSize() / 1048576.0, 1); json += ",";
  json += "\"flash_mb\":"; json += String((unsigned)(ESP.getFlashChipSize() / 1048576UL)); json += ",";
  json += "\"free_heap_kb\":"; json += String((unsigned)(ESP.getFreeHeap() / 1024UL)); json += ",";
  json += "\"frame_width\":"; json += String(gFrameWidth); json += ",";
  json += "\"frame_height\":"; json += String(gFrameHeight); json += ",";
  json += "\"jpeg_quality\":"; json += String(gJpegQuality); json += ",";
  json += "\"stream_fps\":"; json += String(gStreamFps, 1); json += ",";
  json += "\"ap_clients\":"; json += String((unsigned)WiFi.softAPgetStationNum()); json += ",";
  json += "\"uptime_ms\":"; json += String((unsigned long)millis());
  json += "}";
  return json;
}

static esp_err_t statusHandler(httpd_req_t* req) {
  String json = buildStatusJson();
  httpd_resp_set_type(req, "application/json; charset=utf-8");
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
  httpd_resp_set_hdr(req, "Cache-Control", "no-store");
  return httpd_resp_send(req, json.c_str(), json.length());
}

static esp_err_t captureHandler(httpd_req_t* req) {
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) {
    httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "capture failed");
    return ESP_FAIL;
  }
  if (fb->format != PIXFORMAT_JPEG) {
    esp_camera_fb_return(fb);
    httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "camera is not in JPEG mode");
    return ESP_FAIL;
  }

  httpd_resp_set_type(req, "image/jpeg");
  httpd_resp_set_hdr(req, "Content-Disposition", "inline; filename=lingmou-capture.jpg");
  httpd_resp_set_hdr(req, "Cache-Control", "no-store");
  esp_err_t res = httpd_resp_send(req, (const char*)fb->buf, fb->len);
  esp_camera_fb_return(fb);
  return res;
}

static esp_err_t toneHandler(httpd_req_t* req) {
  if (!gAudioReady) {
    httpd_resp_set_status(req, "503 Service Unavailable");
    httpd_resp_set_type(req, "application/json; charset=utf-8");
    return httpd_resp_send(req, "{\"ok\":false,\"error\":\"i2s not ready\"}",
                           HTTPD_RESP_USE_STRLEN);
  }

  playTone(440.0f, 600, kToneAmplitude);

  static const char kBody[] = "{\"ok\":true,\"freq_hz\":440,\"duration_ms\":600}";
  httpd_resp_set_type(req, "application/json; charset=utf-8");
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
  httpd_resp_set_hdr(req, "Cache-Control", "no-store");
  return httpd_resp_send(req, kBody, HTTPD_RESP_USE_STRLEN);
}

// ── MJPEG 推流 ───────────────────────────────────────────────────────────────

static esp_err_t streamHandler(httpd_req_t* req) {
  static const char kBoundary[] = "\r\n--frame\r\n";
  static const char kPart[] = "Content-Type: image/jpeg\r\nContent-Length: %u\r\n\r\n";

  httpd_resp_set_type(req, "multipart/x-mixed-replace;boundary=frame");
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
  httpd_resp_set_hdr(req, "Cache-Control", "no-store");

  char part[80];
  esp_err_t res = ESP_OK;

  while (true) {
    camera_fb_t* fb = esp_camera_fb_get();
    if (!fb) {
      Serial.println("视频流取帧失败");
      res = ESP_FAIL;
      break;
    }
    if (fb->format != PIXFORMAT_JPEG) {
      Serial.println("视频流帧格式不是 JPEG");
      esp_camera_fb_return(fb);
      res = ESP_FAIL;
      break;
    }

    res = httpd_resp_send_chunk(req, kBoundary, strlen(kBoundary));
    if (res == ESP_OK) {
      int len = snprintf(part, sizeof(part), kPart, (unsigned)fb->len);
      res = httpd_resp_send_chunk(req, part, len);
    }
    if (res == ESP_OK) {
      res = httpd_resp_send_chunk(req, (const char*)fb->buf, fb->len);
    }

    esp_camera_fb_return(fb);

    if (res == ESP_OK) {
      uint32_t now = millis();
      if (gLastStreamFrameMs != 0) {
        float dt = (now - gLastStreamFrameMs) / 1000.0f;
        if (dt > 0.0f) {
          gStreamFps = gStreamFps * 0.8f + (1.0f / dt) * 0.2f;
        }
      }
      gLastStreamFrameMs = now;
      gStreamFrames++;
    } else {
      break;
    }
  }

  Serial.printf("视频流结束（frames=%lu）\n", (unsigned long)gStreamFrames);
  return res;
}

// ── HTTP 服务器 ─────────────────────────────────────────────────────────────

static const httpd_uri_t kControlUris[] = {
  {"/", HTTP_GET, rootHandler, nullptr},
  {"/status", HTTP_GET, statusHandler, nullptr},
  {"/capture", HTTP_GET, captureHandler, nullptr},
  {"/tone", HTTP_GET, toneHandler, nullptr},
};

static const httpd_uri_t kStreamUris[] = {
  {"/stream", HTTP_GET, streamHandler, nullptr},
};

static httpd_handle_t startHttpServer(uint16_t port, uint16_t ctrlPort,
                                     const httpd_uri_t* uris, size_t uriCount) {
  httpd_config_t config = HTTPD_DEFAULT_CONFIG();
  config.server_port = port;
  config.ctrl_port = ctrlPort;
  config.stack_size = 8192;
  config.max_uri_handlers = uriCount + 2;
  config.lru_purge_enable = true;

  httpd_handle_t server = nullptr;
  esp_err_t err = httpd_start(&server, &config);
  if (err != ESP_OK) {
    Serial.printf("HTTP 服务器端口 %u 启动失败，err=0x%x\n", (unsigned)port, (unsigned)err);
    return nullptr;
  }

  for (size_t i = 0; i < uriCount; ++i) {
    err = httpd_register_uri_handler(server, &uris[i]);
    if (err != ESP_OK) {
      Serial.printf("HTTP URI %s 注册失败，err=0x%x\n", uris[i].uri, (unsigned)err);
    }
  }
  return server;
}

static void startWifiAp() {
  WiFi.persistent(false);
  WiFi.mode(WIFI_AP);
  delay(100);
  bool ok = WiFi.softAP(kApSsid, kApPassword);
  WiFi.setSleep(false);

  IPAddress ip = WiFi.softAPIP();
  Serial.printf("Wi-Fi AP %s：SSID=%s，password=%s，IP=%s\n",
                ok ? "已启动" : "启动失败", kApSsid, kApPassword, ip.toString().c_str());
}

// ── Arduino 入口 ─────────────────────────────────────────────────────────────

void setup() {
  Serial.begin(115200);
  uint32_t serialWaitStart = millis();
  while (!Serial && (millis() - serialWaitStart) < 3000) {
    delay(10);
  }
  delay(500);

  Serial.println();
  Serial.println("========================================");
  Serial.printf("%s · firmware %s\n", kBoardName, kFirmwareVersion);
  Serial.println("========================================");

  Serial.printf("PSRAM: %s，total=%u bytes，free=%u bytes\n",
                psramFound() ? "yes" : "no",
                (unsigned)ESP.getPsramSize(),
                (unsigned)ESP.getFreePsram());
  Serial.printf("Flash size: %u MB\n", (unsigned)(ESP.getFlashChipSize() / 1048576UL));
  Serial.printf("Chip: %s，CPU %u MHz\n",
                ESP.getChipModel(), (unsigned)getCpuFrequencyMhz());

  if (!initCamera()) {
    Serial.println("摄像头初始化失败：3 秒后重启，请检查 24P FPC 排线是否插好");
    delay(3000);
    ESP.restart();
  }

  if (!initI2sAudio()) {
    Serial.println("I2S 音频初始化失败：摄像头功能继续，但 /tone 不可用");
  }

  startWifiAp();
  gControlServer = startHttpServer(kControlPort, kControlCtrlPort,
                                   kControlUris, sizeof(kControlUris) / sizeof(kControlUris[0]));
  gStreamServer = startHttpServer(kStreamPort, kStreamCtrlPort,
                                  kStreamUris, sizeof(kStreamUris) / sizeof(kStreamUris[0]));

  if (!gControlServer || !gStreamServer) {
    Serial.println("HTTP 服务器启动失败，3 秒后重启");
    delay(3000);
    ESP.restart();
  }

  Serial.println("----------------------------------------");
  Serial.println("摄像头节点就绪。");
  Serial.printf("状态：  http://%s/status\n", WiFi.softAPIP().toString().c_str());
  Serial.printf("抓拍：  http://%s/capture\n", WiFi.softAPIP().toString().c_str());
  Serial.printf("视频流：http://%s:%u/stream\n", WiFi.softAPIP().toString().c_str(),
                (unsigned)kStreamPort);
  Serial.println("----------------------------------------");
}

void loop() {
  if (Serial.available()) {
    int c = Serial.read();
    if (c == 't' || c == 'T') {
      Serial.println("串口触发测试音：440 Hz / 600 ms");
      playTone(440.0f, 600, kToneAmplitude);
    }
  }
  delay(10);
}
