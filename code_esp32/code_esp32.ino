/*
 * ESP32-S3 FreeRTOS Multi-Task Implementation
 * Converted from Arduino-style loop() to FreeRTOS tasks
 * 
 * Tasks:
 * - FSR Sensor Reading (Priority 2)
 * - Battery Monitoring (Priority 2)
 * - WiFi Manager (Priority 4)
 * - MQTT Manager (Priority 3)
 * - Audio Player (Priority 3)
 * - Touch & Deep Sleep (Priority 5)
 * - Config Portal (Priority 1, conditional)
 */

#include "driver/rtc_io.h"
#include "esp_sleep.h"
#include <ArduinoJson.h>
#include <DNSServer.h>
#include <PubSubClient.h>
#include <SD.h>
#include <SPI.h>
#include <WebServer.h>
#include <WiFi.h>
#include <Wire.h>

// Audio libraries (ESP8266Audio)
#include "AudioFileSourceSD.h"
#include "AudioGeneratorMP3.h"
#include "AudioGeneratorWAV.h"
#include "AudioOutputI2S.h"

// Comment/Uncomment để enable/disable từng module
#define ENABLE_TFT true
#define ENABLE_SD true
#define ENABLE_INA219 true
#define ENABLE_AUDIO true
#define ENABLE_FSR true
#define ENABLE_TOUCH true
#define ENABLE_DEEP_SLEEP true
#define ENABLE_WIFI true
#define ENABLE_MQTT true
#define ENABLE_CONFIG_PORTAL true

#if ENABLE_TFT
#include <Adafruit_GFX.h>
#include <Adafruit_ST7735.h>
#endif

#if ENABLE_INA219
#include <Adafruit_INA219.h>
#endif

// ===== PIN DEFINITIONS =====
// TFT Pins
#define TFT_CS 10
#define TFT_DC 13
#define TFT_RST 14
#define TFT_MOSI 11
#define TFT_SCLK 12
#define TFT_LED 21

// SD Card Pins (HSPI)
#define SD_CS 38
#define SD_MOSI 35
#define SD_MISO 37
#define SD_SCK 36

// INA219 Pins
#define INA219_SDA 8
#define INA219_SCL 9

// MAX98357 I2S Pins
#define I2S_BCLK 16
#define I2S_LRC 15
#define I2S_DOUT 17

// FSR Sensor Pins (FSR406)
#define FSR_1 1
#define FSR_2 2
#define FSR_3 3
#define FSR_4 4
#define FSR_5 5
#define FSR_6 6
#define FSR_7 7

// Touch Sensor Pin (TP223 Digital Touch Module)
#define TOUCH_PIN 18 // RTC_GPIO18 - hỗ trợ deep sleep wake-up

// ===== WiFi & MQTT CONFIGURATION (Defaults) =====
#define DEFAULT_WIFI_SSID "Z House"
#define DEFAULT_WIFI_PASSWORD "20242025"
#define DEFAULT_MQTT_SERVER "192.168.101.192"
#define DEFAULT_MQTT_PORT 1883
#define DEFAULT_MQTT_USER "mqttadmin"
#define DEFAULT_MQTT_PASSWORD "mqttadmin"
#define DEFAULT_MQTT_CLIENT_ID "ESP32-S3-FSR"
#define MQTT_TOPIC_FSR "esp32/fsrsensor"
#define MQTT_TOPIC_BATTERY "esp32/battery"
#define MQTT_TOPIC_RESULT "esp32/recognitionresult"

// ===== CONFIG PORTAL SETTINGS =====
#define AP_SSID "ESP32-FSR-Config"
#define AP_PASSWORD "12345678"
#define AP_TIMEOUT 300000 // 5 minutes
#define CONFIG_FILE "/config.txt"
#define DNS_PORT 53

// ===== SENSOR READING & AVERAGING CONFIGURATION =====
#define SENSOR_READ_INTERVAL 2000 // 2 seconds
#define AVERAGING_SAMPLES 15
#define MQTT_PUBLISH_INTERVAL (SENSOR_READ_INTERVAL * AVERAGING_SAMPLES) // 30 seconds

// ===== FSR CONFIGURATION =====
#define FSR_SAMPLE_COUNT 10
#define FSR_SAMPLE_DELAY 5

// ===== DEEP SLEEP CONFIGURATION =====
#define TOUCH_HOLD_TIME 100
#define SLEEP_IDLE_TIME 0
// Note: Audio files now use dynamic language suffix (e.g., /deepsleep_EN.mp3, /wakeup_VN.mp3)

// ===== FREERTOS CONFIGURATION =====
#define TASK_FSR_STACK_SIZE 4096
#define TASK_BATTERY_STACK_SIZE 3072
#define TASK_WIFI_STACK_SIZE 4096
#define TASK_MQTT_STACK_SIZE 6144
#define TASK_AUDIO_STACK_SIZE 8192
#define TASK_TOUCH_STACK_SIZE 3072
#define TASK_CONFIG_STACK_SIZE 6144

#define TASK_FSR_PRIORITY 2
#define TASK_BATTERY_PRIORITY 2
#define TASK_WIFI_PRIORITY 4
#define TASK_MQTT_PRIORITY 3
#define TASK_AUDIO_PRIORITY 3
#define TASK_TOUCH_PRIORITY 5
#define TASK_CONFIG_PRIORITY 1

#define MAX_RECONNECT_ATTEMPTS 10

// ===== EVENT GROUP BITS =====
#define EVENT_WIFI_CONNECTED (1 << 0)
#define EVENT_MQTT_CONNECTED (1 << 1)
#define EVENT_CONFIG_PORTAL (1 << 2)
#define EVENT_DEEP_SLEEP_REQ (1 << 3)
#define EVENT_SD_READY (1 << 4)
#define EVENT_AUDIO_READY (1 << 5)
#define EVENT_INA219_READY (1 << 6)

// ===== DATA STRUCTURES =====
typedef struct {
  float values[7];
  uint32_t timestamp;
} FSRData_t;

typedef struct {
  float voltage;
  uint32_t timestamp;
} BatteryData_t;

typedef struct {
  char filename[64];
  bool blocking;
} AudioRequest_t;

// ===== CONFIGURATION STRUCTURE =====
struct Config {
  String wifi_ssid;
  String wifi_password;
  String mqtt_server;
  int mqtt_port;
  String mqtt_user;
  String mqtt_password;
  String mqtt_client_id;
  float audio_volume;
  String audio_language; // "EN" or "VN"
};

Config config;

// ===== HARDWARE OBJECTS =====
#if ENABLE_TFT
Adafruit_ST7735 tft = Adafruit_ST7735(TFT_CS, TFT_DC, TFT_RST);
#endif

#if ENABLE_SD
SPIClass *hspi = NULL;
#endif

#if ENABLE_INA219
Adafruit_INA219 ina219;
#endif

#if ENABLE_AUDIO
AudioOutputI2S *audioOut = nullptr;
#endif

#if ENABLE_WIFI && ENABLE_MQTT
WiFiClient espClient;
PubSubClient mqttClient(espClient);
#endif

#if ENABLE_CONFIG_PORTAL
WebServer webServer(80);
DNSServer dnsServer;
#endif

// ===== FREERTOS HANDLES =====
TaskHandle_t xTaskFSRHandle = NULL;
TaskHandle_t xTaskBatteryHandle = NULL;
TaskHandle_t xTaskWiFiHandle = NULL;
TaskHandle_t xTaskMQTTHandle = NULL;
TaskHandle_t xTaskAudioHandle = NULL;
TaskHandle_t xTaskTouchHandle = NULL;
TaskHandle_t xTaskConfigHandle = NULL;

// ===== SYNCHRONIZATION PRIMITIVES =====
SemaphoreHandle_t xMutexSD = NULL;
SemaphoreHandle_t xMutexI2S = NULL;
SemaphoreHandle_t xMutexTFT = NULL;
SemaphoreHandle_t xMutexConfig = NULL;

QueueHandle_t xQueueFSRData = NULL;
QueueHandle_t xQueueBatteryData = NULL;
QueueHandle_t xQueueAudioRequest = NULL;

EventGroupHandle_t xEventGroupSystem = NULL;

// ===== GLOBAL VARIABLES =====
int fsrPins[7] = {FSR_1, FSR_2, FSR_3, FSR_4, FSR_5, FSR_6, FSR_7};
bool wokeFromSleep = false;
unsigned long configPortalStartTime = 0;
int sittingUprightCount = 0; // Counter for consecutive Sitting_upright detections
int batteryLowCount = 0; // Counter for consecutive low battery readings

// ===== FORWARD DECLARATIONS =====
void taskFSRSensor(void *pvParameters);
void taskBatteryMonitor(void *pvParameters);
void taskWiFiManager(void *pvParameters);
void taskMQTTManager(void *pvParameters);
void taskAudioPlayer(void *pvParameters);
void taskTouchSleep(void *pvParameters);
void taskConfigPortal(void *pvParameters);

void setupHardware();
void checkWakeupReason();
void setupDeepSleep();
bool loadConfig();
void loadDefaultConfig();
bool saveConfig();
float readFSRAverage(int pin);
void playAudioFileInternal(const char *filename);
void beepError(int beeps);
void mqttCallback(char *topic, byte *payload, unsigned int length);

// ===== HARDWARE SETUP FUNCTIONS =====
void setupHardware() {
  Serial.begin(115200);
  delay(2000);

  Serial.println("========================================");
  Serial.println("ESP32-S3 FreeRTOS Starting...");
  Serial.println("========================================\n");

  // Configure ADC for FSR406
#if ENABLE_FSR
  analogReadResolution(12);
  analogSetAttenuation(ADC_11db);
  for (int i = 0; i < 7; i++) {
    pinMode(fsrPins[i], INPUT);
  }
  Serial.println("✓ FSR406 Sensors: 7 sensors ready");
#endif

  // Setup Touch Sensor
#if ENABLE_TOUCH
  pinMode(TOUCH_PIN, INPUT);
  Serial.println("✓ Touch Sensor: Ready on GPIO 18");
#endif

  // Setup SD Card
#if ENABLE_SD
  Serial.println("Setting up SD Card...");
  hspi = new SPIClass(HSPI);
  hspi->begin(SD_SCK, SD_MISO, SD_MOSI, SD_CS);

  if (!SD.begin(SD_CS, *hspi)) {
    Serial.println("✗ SD Card: FAILED");
    beepError(3);
  } else {
    Serial.println("✓ SD Card: OK");
    xEventGroupSetBits(xEventGroupSystem, EVENT_SD_READY);
    
    // Load configuration
    if (loadConfig()) {
      Serial.println("✓ Configuration loaded");
    } else {
      loadDefaultConfig();
    }
  }
#else
  loadDefaultConfig();
#endif

  // Setup INA219
#if ENABLE_INA219
  Serial.println("Setting up INA219...");
  Wire.begin(INA219_SDA, INA219_SCL);
  delay(100); // Wait for I2C bus to stabilize
  
  if (!ina219.begin()) {
    Serial.println("✗ INA219: FAILED");
    beepError(3);
  } else {
    ina219.setCalibration_32V_2A();
    Serial.println("✓ INA219: OK");
    xEventGroupSetBits(xEventGroupSystem, EVENT_INA219_READY);
  }
#endif

  // Setup Audio
#if ENABLE_AUDIO
  if (xEventGroupGetBits(xEventGroupSystem) & EVENT_SD_READY) {
    Serial.println("Setting up Audio (MAX98357)...");
    audioOut = new AudioOutputI2S();
    audioOut->SetPinout(I2S_BCLK, I2S_LRC, I2S_DOUT);
    audioOut->SetGain(config.audio_volume);
    delay(500); // Wait for I2S to stabilize and prevent brownout
    Serial.printf("✓ Audio: Ready (Volume: %.1fx)\n", config.audio_volume);
    xEventGroupSetBits(xEventGroupSystem, EVENT_AUDIO_READY);
  } else {
    Serial.println("⚠️  Audio disabled (SD card required)");
  }
#endif

  // Setup Deep Sleep
#if ENABLE_DEEP_SLEEP && ENABLE_TOUCH
  setupDeepSleep();
#endif

  Serial.println("========================================\n");
}

#if ENABLE_DEEP_SLEEP
void checkWakeupReason() {
  esp_sleep_wakeup_cause_t wakeup_reason = esp_sleep_get_wakeup_cause();

  Serial.println("\n========================================");
  Serial.println("WAKE-UP INFORMATION");
  Serial.println("========================================");

  switch (wakeup_reason) {
  case ESP_SLEEP_WAKEUP_EXT0:
    Serial.println("✓ Woke up from: TOUCH SENSOR (EXT0)");
    wokeFromSleep = true;
    break;
  case ESP_SLEEP_WAKEUP_TIMER:
    Serial.println("✓ Woke up from: TIMER");
    wokeFromSleep = true;
    break;
  case ESP_SLEEP_WAKEUP_UNDEFINED:
  default:
    Serial.println("✓ Normal boot (Power on / Reset)");
    wokeFromSleep = false;
    break;
  }
  Serial.println("========================================\n");
}

void setupDeepSleep() {
  Serial.println("Setting up Deep Sleep Wake-up...");
  
  rtc_gpio_init((gpio_num_t)TOUCH_PIN);
  rtc_gpio_set_direction((gpio_num_t)TOUCH_PIN, RTC_GPIO_MODE_INPUT_ONLY);
  rtc_gpio_pulldown_en((gpio_num_t)TOUCH_PIN);
  rtc_gpio_pullup_dis((gpio_num_t)TOUCH_PIN);
  
  esp_sleep_enable_ext0_wakeup((gpio_num_t)TOUCH_PIN, 1);
  
  Serial.println("✓ Deep Sleep: Configured");
  Serial.println("  Wake-up: Touch GPIO 18 (HIGH)\n");
}
#endif

// ===== CONFIGURATION FUNCTIONS =====
void loadDefaultConfig() {
  config.wifi_ssid = DEFAULT_WIFI_SSID;
  config.wifi_password = DEFAULT_WIFI_PASSWORD;
  config.mqtt_server = DEFAULT_MQTT_SERVER;
  config.mqtt_port = DEFAULT_MQTT_PORT;
  config.mqtt_user = DEFAULT_MQTT_USER;
  config.mqtt_password = DEFAULT_MQTT_PASSWORD;
  config.mqtt_client_id = DEFAULT_MQTT_CLIENT_ID;
  config.audio_volume = 0.5; // Reduced to prevent brownout
  config.audio_language = "EN"; // Default to English
  Serial.println("✓ Loaded default configuration");
}

#if ENABLE_CONFIG_PORTAL
bool loadConfig() {
  if (!(xEventGroupGetBits(xEventGroupSystem) & EVENT_SD_READY)) {
    return false;
  }

  if (!SD.exists(CONFIG_FILE)) {
    Serial.println("⚠️  Config file not found");
    return false;
  }

  File file = SD.open(CONFIG_FILE, FILE_READ);
  if (!file) {
    Serial.println("✗ Failed to open config file");
    return false;
  }

  while (file.available()) {
    String line = file.readStringUntil('\n');
    line.trim();

    if (line.length() == 0 || line.startsWith("#"))
      continue;

    int separatorIndex = line.indexOf('=');
    if (separatorIndex == -1)
      continue;

    String key = line.substring(0, separatorIndex);
    String value = line.substring(separatorIndex + 1);
    key.trim();
    value.trim();

    if (key == "WIFI_SSID")
      config.wifi_ssid = value;
    else if (key == "WIFI_PASSWORD")
      config.wifi_password = value;
    else if (key == "MQTT_SERVER")
      config.mqtt_server = value;
    else if (key == "MQTT_PORT")
      config.mqtt_port = value.toInt();
    else if (key == "MQTT_USER")
      config.mqtt_user = value;
    else if (key == "MQTT_PASSWORD")
      config.mqtt_password = value;
    else if (key == "MQTT_CLIENT_ID")
      config.mqtt_client_id = value;
    else if (key == "AUDIO_VOLUME")
      config.audio_volume = value.toFloat();
    else if (key == "AUDIO_LANGUAGE")
      config.audio_language = value;
  }

  file.close();
  return true;
}

bool saveConfig() {
  if (!(xEventGroupGetBits(xEventGroupSystem) & EVENT_SD_READY)) {
    Serial.println("✗ Cannot save config: SD card not available");
    return false;
  }

  File file = SD.open(CONFIG_FILE, FILE_WRITE);
  if (!file) {
    Serial.println("✗ Failed to create config file");
    return false;
  }

  file.println("# ESP32-S3 FSR Configuration File");
  file.println("# Generated automatically - Edit with care");
  file.println();
  file.println("WIFI_SSID=" + config.wifi_ssid);
  file.println("WIFI_PASSWORD=" + config.wifi_password);
  file.println("MQTT_SERVER=" + config.mqtt_server);
  file.println("MQTT_PORT=" + String(config.mqtt_port));
  file.println("MQTT_USER=" + config.mqtt_user);
  file.println("MQTT_PASSWORD=" + config.mqtt_password);
  file.println("MQTT_CLIENT_ID=" + config.mqtt_client_id);
  file.println("AUDIO_VOLUME=" + String(config.audio_volume));
  file.println("AUDIO_LANGUAGE=" + config.audio_language);

  file.close();
  Serial.println("✓ Configuration saved to SD card");
  return true;
}
#endif

// ===== UTILITY FUNCTIONS =====
void beepError(int beeps) {
#if ENABLE_AUDIO
  if (audioOut == nullptr) {
    AudioOutputI2S *tempOut = new AudioOutputI2S();
    tempOut->SetPinout(I2S_BCLK, I2S_LRC, I2S_DOUT);
    tempOut->SetGain(0.5); // Reduced to prevent brownout
    delay(100); // Stabilize before beeping
    tempOut->begin();

    const int sampleRate = 16000;
    const int frequency = 1000;
    const int duration = 300;
    const int samples = (sampleRate * duration) / 1000;

    for (int b = 0; b < beeps; b++) {
      for (int i = 0; i < samples; i++) {
        float angle = 2.0 * PI * frequency * i / sampleRate;
        int16_t beepSample = (int16_t)(sin(angle) * 8000);
        int16_t stereo[2] = {beepSample, beepSample};
        tempOut->ConsumeSample(stereo);
      }

      int16_t silence[2] = {0, 0};
      for (int i = 0; i < samples; i++) {
        tempOut->ConsumeSample(silence);
      }
    }

    tempOut->stop();
    delete tempOut;
  }
#endif
}

#if ENABLE_FSR
float readFSRAverage(int pin) {
  long sum = 0;
  for (int i = 0; i < FSR_SAMPLE_COUNT; i++) {
    sum += analogRead(pin);
    vTaskDelay(pdMS_TO_TICKS(FSR_SAMPLE_DELAY));
  }
  return (float)sum / FSR_SAMPLE_COUNT;
}
#endif

#if ENABLE_AUDIO
void playAudioFileInternal(const char *filename) {
  if (!(xEventGroupGetBits(xEventGroupSystem) & EVENT_SD_READY)) {
    Serial.println("❌ SD card not available!");
    return;
  }

  if (!SD.exists(filename)) {
    Serial.printf("❌ File not found: %s\n", filename);
    return;
  }

  String fname = String(filename);
  fname.toLowerCase();

  bool isMp3 = fname.endsWith(".mp3");
  bool isWav = fname.endsWith(".wav");

  if (!isMp3 && !isWav) {
    Serial.println("❌ Only .mp3 and .wav supported!");
    return;
  }

  Serial.printf("🎵 Playing: %s\n", filename);
  
  // Delay to prevent brownout when starting audio
  vTaskDelay(pdMS_TO_TICKS(100));

  AudioFileSourceSD *audioFile = new AudioFileSourceSD(filename);
  if (!audioFile->isOpen()) {
    Serial.println("❌ Cannot open file!");
    delete audioFile;
    return;
  }

  AudioGeneratorMP3 *mp3 = nullptr;
  AudioGeneratorWAV *wav = nullptr;
  bool success = false;

  if (isMp3) {
    mp3 = new AudioGeneratorMP3();
    success = mp3->begin(audioFile, audioOut);
  } else {
    wav = new AudioGeneratorWAV();
    success = wav->begin(audioFile, audioOut);
  }

  if (!success) {
    Serial.println("❌ Decoder failed!");
    if (mp3) delete mp3;
    if (wav) delete wav;
    delete audioFile;
    return;
  }

  Serial.println("▶️  Playing...");
  unsigned long startTime = millis();
  unsigned long timeout = 30000;

  while (true) {
    bool running = false;

    if (mp3 && mp3->isRunning()) {
      running = mp3->loop();
    } else if (wav && wav->isRunning()) {
      running = wav->loop();
    }

    if (!running) {
      Serial.println("✓ Audio finished!");
      break;
    }

    if (millis() - startTime > timeout) {
      Serial.println("⚠️  Audio timeout!");
      break;
    }

    vTaskDelay(pdMS_TO_TICKS(1));
  }

  if (mp3) {
    if (mp3->isRunning()) mp3->stop();
    delete mp3;
  }

  if (wav) {
    if (wav->isRunning()) wav->stop();
    delete wav;
  }

  audioFile->close();
  delete audioFile;
}
#endif

// ===== FREERTOS TASK IMPLEMENTATIONS =====

#if ENABLE_FSR
void taskFSRSensor(void *pvParameters) {
  FSRData_t fsrData;
  float samples[7][AVERAGING_SAMPLES];
  int sampleIndex = 0;
  int sampleCount = 0;
  TickType_t xLastWakeTime = xTaskGetTickCount();

  Serial.println("[FSR Task] Started");

  while (1) {
    // Read all 7 sensors with averaging
    for (int i = 0; i < 7; i++) {
      samples[i][sampleIndex] = readFSRAverage(fsrPins[i]);
    }

    sampleCount++;

    // Every 15 samples, calculate average and send to queue
    if (sampleCount >= AVERAGING_SAMPLES) {
      for (int i = 0; i < 7; i++) {
        float sum = 0;
        for (int j = 0; j < AVERAGING_SAMPLES; j++) {
          sum += samples[i][j];
        }
        fsrData.values[i] = sum / AVERAGING_SAMPLES;
      }
      fsrData.timestamp = millis();

      // Send to queue (non-blocking)
      if (xQueueSend(xQueueFSRData, &fsrData, 0) != pdTRUE) {
        Serial.println("[FSR Task] Queue full, data dropped");
      }

      sampleCount = 0;
    }

    sampleIndex = (sampleIndex + 1) % AVERAGING_SAMPLES;

    vTaskDelayUntil(&xLastWakeTime, pdMS_TO_TICKS(SENSOR_READ_INTERVAL));
  }
}
#endif

#if ENABLE_INA219
void taskBatteryMonitor(void *pvParameters) {
  BatteryData_t batteryData;
  float samples[AVERAGING_SAMPLES];
  int sampleIndex = 0;
  int sampleCount = 0;
  TickType_t xLastWakeTime = xTaskGetTickCount();

  Serial.println("[Battery Task] Started");

  // Wait for INA219 to be ready
  xEventGroupWaitBits(xEventGroupSystem, EVENT_INA219_READY,
                      pdFALSE, pdTRUE, portMAX_DELAY);

  // Wait for MQTT connection before starting monitoring
  Serial.println("[Battery Task] Waiting for MQTT connection...");
  xEventGroupWaitBits(xEventGroupSystem, EVENT_MQTT_CONNECTED,
                      pdFALSE, pdTRUE, portMAX_DELAY);
  Serial.println("[Battery Task] MQTT connected, starting monitoring");

  while (1) {
    // Read battery voltage
    samples[sampleIndex] = ina219.getBusVoltage_V();
    sampleCount++;

    // Every 15 samples, calculate average and send to queue
    if (sampleCount >= AVERAGING_SAMPLES) {
      float sum = 0;
      for (int j = 0; j < AVERAGING_SAMPLES; j++) {
        sum += samples[j];
      }
      batteryData.voltage = sum / AVERAGING_SAMPLES;
      batteryData.timestamp = millis();

      // Send to queue (non-blocking)
      if (xQueueSend(xQueueBatteryData, &batteryData, 0) != pdTRUE) {
        Serial.println("[Battery Task] Queue full, data dropped");
      }

      // ===== LOW BATTERY WARNING LOGIC =====
      if (batteryData.voltage < 3.8) {
        batteryLowCount++;
        Serial.printf("[Battery Task] ⚠️  Low voltage: %.3fV (count: %d/5)\n", 
                      batteryData.voltage, batteryLowCount);
        
        if (batteryLowCount >= 5) {
          Serial.println("\n🔋 [Battery Warning] Voltage below 3.8V for 5 consecutive readings!");
          Serial.println("  Playing battery_low.mp3...");
          
#if ENABLE_AUDIO
          // Send audio request to audio task with language suffix
          AudioRequest_t audioReq;
          String lang = (config.audio_language.length() > 0) ? config.audio_language : "EN";
          String batteryFile = "/battery_low_" + lang + ".mp3";
          strncpy(audioReq.filename, batteryFile.c_str(), sizeof(audioReq.filename) - 1);
          audioReq.blocking = false;
          
          if (xQueueSend(xQueueAudioRequest, &audioReq, pdMS_TO_TICKS(1000)) == pdTRUE) {
            Serial.println("  🔊 Battery warning audio queued");
          } else {
            Serial.println("  ✗ Audio queue full");
          }
#endif
          
          // Reset counter to 1 (not 0) to start new cycle
          // If next reading is still low, it will count as 2/5, 3/5, etc.
          batteryLowCount = 1;
          Serial.println("  ℹ️  Counter reset to 1, starting new warning cycle\n");
        }
      } else if (batteryData.voltage > 3.9) {
        // Reset counter when voltage recovers above 3.9V
        if (batteryLowCount > 0) {
          Serial.printf("[Battery Task] ✓ Voltage recovered: %.3fV (resetting counter)\n", 
                        batteryData.voltage);
          batteryLowCount = 0;
        }
      }

      sampleCount = 0;
    }

    sampleIndex = (sampleIndex + 1) % AVERAGING_SAMPLES;

    vTaskDelayUntil(&xLastWakeTime, pdMS_TO_TICKS(SENSOR_READ_INTERVAL));
  }
}
#endif

#if ENABLE_WIFI
void taskWiFiManager(void *pvParameters) {
  int reconnectAttempts = 0;
  TickType_t reconnectDelay = pdMS_TO_TICKS(5000);

  Serial.println("[WiFi Task] Started");

  // Initial connection
  WiFi.mode(WIFI_STA);
  WiFi.begin(config.wifi_ssid.c_str(), config.wifi_password.c_str());

  Serial.printf("[WiFi Task] Connecting to %s...\n", config.wifi_ssid.c_str());

  while (1) {
    if (WiFi.status() == WL_CONNECTED) {
      // WiFi connected
      if (!(xEventGroupGetBits(xEventGroupSystem) & EVENT_WIFI_CONNECTED)) {
        xEventGroupSetBits(xEventGroupSystem, EVENT_WIFI_CONNECTED);
        Serial.println("[WiFi Task] ✓ Connected");
        Serial.printf("[WiFi Task] IP: %s\n", WiFi.localIP().toString().c_str());
        reconnectAttempts = 0;

#if ENABLE_CONFIG_PORTAL
        // Stop config portal if active
        if (xEventGroupGetBits(xEventGroupSystem) & EVENT_CONFIG_PORTAL) {
          xEventGroupClearBits(xEventGroupSystem, EVENT_CONFIG_PORTAL);
          if (xTaskConfigHandle != NULL) {
            vTaskDelete(xTaskConfigHandle);
            xTaskConfigHandle = NULL;
          }
        }
#endif
      }
      vTaskDelay(pdMS_TO_TICKS(10000)); // Check every 10s when connected
    } else {
      // WiFi disconnected
      xEventGroupClearBits(xEventGroupSystem, EVENT_WIFI_CONNECTED);

      reconnectAttempts++;
      Serial.printf("[WiFi Task] Reconnecting... (Attempt %d/%d)\n",
                    reconnectAttempts, MAX_RECONNECT_ATTEMPTS);

      if (reconnectAttempts >= MAX_RECONNECT_ATTEMPTS) {
#if ENABLE_CONFIG_PORTAL
        Serial.println("[WiFi Task] Max attempts reached, starting config portal");
        xEventGroupSetBits(xEventGroupSystem, EVENT_CONFIG_PORTAL);
        
        // Create config portal task if not exists
        if (xTaskConfigHandle == NULL) {
          xTaskCreate(taskConfigPortal, "ConfigPortal", TASK_CONFIG_STACK_SIZE,
                      NULL, TASK_CONFIG_PRIORITY, &xTaskConfigHandle);
        }
#endif
        vTaskSuspend(NULL); // Suspend this task until config portal completes
      }

      WiFi.begin(config.wifi_ssid.c_str(), config.wifi_password.c_str());
      vTaskDelay(reconnectDelay);
    }
  }
}
#endif

#if ENABLE_MQTT
void mqttCallback(char *topic, byte *payload, unsigned int length) {
  String message = "";
  for (unsigned int i = 0; i < length; i++) {
    message += (char)payload[i];
  }

  Serial.println("\n📨 [MQTT] Message Received:");
  Serial.printf("  Topic: %s\n", topic);
  Serial.printf("  Payload: %s\n", message.c_str());

  JsonDocument doc;
  DeserializationError error = deserializeJson(doc, message);

  if (error) {
    Serial.println("  ✗ JSON parsing failed!");
    return;
  }

  String label = doc["label"].as<String>();
  bool warning = doc["warning"].as<bool>();

  Serial.printf("  Label: %s\n", label.c_str());
  Serial.printf("  Warning: %s\n", warning ? "YES" : "NO");

  // ===== AUTO-SLEEP LOGIC FOR SITTING_UPRIGHT =====
  if (label == "Sitting_upright") {
    sittingUprightCount++;
    Serial.printf("  ✓ Sitting upright count: %d/5\n", sittingUprightCount);
    
    if (sittingUprightCount >= 5) {
      Serial.println("\n🌙 [Auto-Sleep] 5 consecutive Sitting_upright detected!");
      Serial.println("  Entering 1-minute sleep...");
      
      // Reset counter
      sittingUprightCount = 0;
      
      // Configure timer wake-up (60 seconds)
      esp_sleep_enable_timer_wakeup(60 * 1000000ULL); // 60 seconds in microseconds
      
      Serial.println("  Wake-up: Timer (60 seconds)");
      Serial.flush();
      
      // Enter light sleep (keeps WiFi/MQTT connection)
      esp_light_sleep_start();
      
      Serial.println("\n☀️  [Auto-Sleep] Woke up from 1-minute sleep!");
      return;
    }
  } else {
    // Reset counter if not Sitting_upright
    if (sittingUprightCount > 0) {
      Serial.printf("  ⚠️  Posture changed, resetting counter (was %d)\n", sittingUprightCount);
      sittingUprightCount = 0;
    }
  }

  if (!warning) {
    Serial.println("  ℹ️  No warning - skipping audio\n");
    return;
  }

  // Map label to audio file with language suffix
  String audioFile = "";
  String lang = (config.audio_language.length() > 0) ? config.audio_language : "EN"; // Fallback to EN

  if (label == "Upper_body_hunched") {
    audioFile = "/Upper_body_hunched_" + lang + ".mp3";
  } else if (label == "Leaning_backward") {
    audioFile = "/Leaning_backward_" + lang + ".mp3";
  } else if (label == "Leaning_left") {
    audioFile = "/Leaning_left_" + lang + ".mp3";
  } else if (label == "Leaning_right") {
    audioFile = "/Leaning_right_" + lang + ".mp3";
  } else if (label == "Sitting_at_front_edge") {
    audioFile = "/Sitting_at_front_edge_" + lang + ".mp3";
  } else if (label == "Leaning_forward") {
    audioFile = "/Leaning_forward_" + lang + ".mp3";
  } else if (label == "Left_leg_crossed") {
    audioFile = "/Left_leg_crossed_" + lang + ".mp3";
  } else if (label == "Right_leg_crossed") {
    audioFile = "/Right_leg_crossed_" + lang + ".mp3";
  } else {
    Serial.printf("  ⚠️  Unknown label: %s\n\n", label.c_str());
    return;
  }

#if ENABLE_AUDIO
  // Send audio request to audio task
  AudioRequest_t audioReq;
  strncpy(audioReq.filename, audioFile.c_str(), sizeof(audioReq.filename) - 1);
  audioReq.blocking = false;

  if (xQueueSend(xQueueAudioRequest, &audioReq, 0) == pdTRUE) {
    Serial.printf("  🔊 Audio request queued: %s\n", audioFile.c_str());
  } else {
    Serial.println("  ✗ Audio queue full\n");
  }
#endif
}

void taskMQTTManager(void *pvParameters) {
  FSRData_t fsrData;
  BatteryData_t batteryData;
  int reconnectAttempts = 0;

  Serial.println("[MQTT Task] Started");

  mqttClient.setCallback(mqttCallback);

  while (1) {
    // Wait for WiFi connection
    xEventGroupWaitBits(xEventGroupSystem, EVENT_WIFI_CONNECTED,
                        pdFALSE, pdTRUE, portMAX_DELAY);

    // Connect to MQTT if not connected
    if (!mqttClient.connected()) {
      xEventGroupClearBits(xEventGroupSystem, EVENT_MQTT_CONNECTED);

      Serial.printf("[MQTT Task] Connecting to %s:%d...\n",
                    config.mqtt_server.c_str(), config.mqtt_port);

      mqttClient.setServer(config.mqtt_server.c_str(), config.mqtt_port);
      mqttClient.setBufferSize(512); // Increase buffer for larger payloads


      if (mqttClient.connect(config.mqtt_client_id.c_str(),
                             config.mqtt_user.c_str(),
                             config.mqtt_password.c_str())) {
        xEventGroupSetBits(xEventGroupSystem, EVENT_MQTT_CONNECTED);
        Serial.println("[MQTT Task] ✓ Connected");

        if (mqttClient.subscribe(MQTT_TOPIC_RESULT)) {
          Serial.printf("[MQTT Task] ✓ Subscribed to: %s\n", MQTT_TOPIC_RESULT);
        }

        reconnectAttempts = 0;
      } else {
        reconnectAttempts++;
        Serial.printf("[MQTT Task] ✗ Failed (rc=%d), attempt %d\n",
                      mqttClient.state(), reconnectAttempts);
        
        // Trigger config portal after max attempts
        if (reconnectAttempts >= MAX_RECONNECT_ATTEMPTS) {
#if ENABLE_CONFIG_PORTAL
          Serial.println("[MQTT Task] Max attempts reached, starting config portal");
          xEventGroupSetBits(xEventGroupSystem, EVENT_CONFIG_PORTAL);
          
          // Suspend WiFi and Battery tasks to prevent interference
          if (xTaskWiFiHandle != NULL) {
            vTaskSuspend(xTaskWiFiHandle);
          }
          if (xTaskBatteryHandle != NULL) {
            vTaskSuspend(xTaskBatteryHandle);
          }
          
          // Create config portal task if not exists
          if (xTaskConfigHandle == NULL) {
            xTaskCreate(taskConfigPortal, "ConfigPortal", TASK_CONFIG_STACK_SIZE,
                        NULL, TASK_CONFIG_PRIORITY, &xTaskConfigHandle);
          }
#endif
          vTaskSuspend(NULL); // Suspend this task until config portal completes
        }
        
        vTaskDelay(pdMS_TO_TICKS(5000));
        continue;
      }
    }

    // Process MQTT loop
    mqttClient.loop();

    // Check for FSR data in queue
    if (xQueueReceive(xQueueFSRData, &fsrData, 0) == pdTRUE) {
      String jsonPayload = "{";
      for (int i = 0; i < 7; i++) {
        jsonPayload += "\"sensor" + String(i + 1) + "\":" + String(fsrData.values[i], 2);
        if (i < 6) jsonPayload += ",";
      }
      jsonPayload += "}";

      if (mqttClient.publish(MQTT_TOPIC_FSR, jsonPayload.c_str())) {
        Serial.println("[MQTT Task] ✓ Published FSR data");
      } else {
        Serial.println("[MQTT Task] ✗ FSR publish failed");
      }
    }

    // Check for battery data in queue
    if (xQueueReceive(xQueueBatteryData, &batteryData, 0) == pdTRUE) {
      String jsonPayload = "{\"voltage\":" + String(batteryData.voltage, 3) + "}";

      if (mqttClient.publish(MQTT_TOPIC_BATTERY, jsonPayload.c_str())) {
        Serial.printf("[MQTT Task] ✓ Published battery: %.3fV\n", batteryData.voltage);
      } else {
        Serial.println("[MQTT Task] ✗ Battery publish failed");
      }
    }

    vTaskDelay(pdMS_TO_TICKS(100)); // MQTT loop rate
  }
}
#endif

#if ENABLE_AUDIO
void taskAudioPlayer(void *pvParameters) {
  AudioRequest_t audioReq;

  Serial.println("[Audio Task] Started");

  // Wait for audio to be ready
  xEventGroupWaitBits(xEventGroupSystem, EVENT_AUDIO_READY,
                      pdFALSE, pdTRUE, portMAX_DELAY);

  while (1) {
    // Wait for audio request
    if (xQueueReceive(xQueueAudioRequest, &audioReq, portMAX_DELAY) == pdTRUE) {
      Serial.printf("[Audio Task] Playing: %s\n", audioReq.filename);

      // Take SD mutex
      if (xSemaphoreTake(xMutexSD, pdMS_TO_TICKS(2000)) == pdTRUE) {
        // Take I2S mutex
        if (xSemaphoreTake(xMutexI2S, pdMS_TO_TICKS(2000)) == pdTRUE) {
          playAudioFileInternal(audioReq.filename);
          xSemaphoreGive(xMutexI2S);
        } else {
          Serial.println("[Audio Task] Failed to take I2S mutex");
        }
        xSemaphoreGive(xMutexSD);
      } else {
        Serial.println("[Audio Task] Failed to take SD mutex");
      }
    }
  }
}
#endif

#if ENABLE_TOUCH && ENABLE_DEEP_SLEEP
void taskTouchSleep(void *pvParameters) {
  bool touchPressedLast = false;
  unsigned long touchPressStart = 0;

  Serial.println("[Touch Task] Started");

  while (1) {
    bool touchPressed = (digitalRead(TOUCH_PIN) == HIGH);

    if (touchPressed && !touchPressedLast) {
      touchPressStart = millis();
      touchPressedLast = true;
      Serial.println("[Touch Task] Touch detected");
    } else if (!touchPressed && touchPressedLast) {
      touchPressedLast = false;
    }

    if (touchPressed && touchPressedLast) {
      unsigned long holdTime = millis() - touchPressStart;

      if (holdTime >= TOUCH_HOLD_TIME) {
        Serial.println("[Touch Task] Entering deep sleep...");

#if ENABLE_AUDIO
        // Request sleep audio with language suffix
        AudioRequest_t audioReq;
        String lang = (config.audio_language.length() > 0) ? config.audio_language : "EN";
        String sleepFile = "/deepsleep_" + lang + ".mp3";
        strncpy(audioReq.filename, sleepFile.c_str(), sizeof(audioReq.filename) - 1);
        audioReq.blocking = true;

        if (xQueueSend(xQueueAudioRequest, &audioReq, pdMS_TO_TICKS(1000)) == pdTRUE) {
          // Wait for audio to finish (estimate based on typical file length)
          vTaskDelay(pdMS_TO_TICKS(5000));
        }
#endif

#if ENABLE_TFT
        // Turn off TFT backlight
        digitalWrite(TFT_LED, LOW);
#endif

        Serial.println("[Touch Task] Goodnight! Zzz...");
        Serial.flush();

        // Enter deep sleep
        esp_deep_sleep_start();
      }
    }

    vTaskDelay(pdMS_TO_TICKS(50)); // Check every 50ms
  }
}
#endif

#if ENABLE_CONFIG_PORTAL
// Web server handlers (simplified versions)
void handleRoot() {
  if (!(xEventGroupGetBits(xEventGroupSystem) & EVENT_SD_READY) || !SD.exists("/web/index.html")) {
    webServer.send(200, "text/html",
                   "<h1>Error: Web files not found on SD card</h1>");
    return;
  }

  File file = SD.open("/web/index.html");
  if (file) {
    webServer.streamFile(file, "text/html");
    file.close();
  }
}

void handleCSS() {
  if (!(xEventGroupGetBits(xEventGroupSystem) & EVENT_SD_READY) || !SD.exists("/web/style.css")) {
    webServer.send(404, "text/plain", "CSS not found");
    return;
  }

  File file = SD.open("/web/style.css");
  if (file) {
    webServer.streamFile(file, "text/css");
    file.close();
  }
}

void handleJS() {
  if (!(xEventGroupGetBits(xEventGroupSystem) & EVENT_SD_READY) || !SD.exists("/web/script.js")) {
    webServer.send(404, "text/plain", "JS not found");
    return;
  }

  File file = SD.open("/web/script.js");
  if (file) {
    webServer.streamFile(file, "application/javascript");
    file.close();
  }
}

void handleGetConfig() {
  Serial.println("[Config API] GET /api/config called");
  
  JsonDocument doc;
  doc["wifi_ssid"] = config.wifi_ssid;
  doc["wifi_password"] = config.wifi_password;
  doc["mqtt_server"] = config.mqtt_server;
  doc["mqtt_port"] = config.mqtt_port;
  doc["mqtt_user"] = config.mqtt_user;
  doc["mqtt_password"] = config.mqtt_password;
  doc["mqtt_client_id"] = config.mqtt_client_id;
  doc["audio_volume"] = config.audio_volume;
  doc["audio_language"] = config.audio_language;

  String jsonString;
  serializeJson(doc, jsonString);
  
  Serial.printf("[Config API] Sending: %s\n", jsonString.c_str());
  
  webServer.sendHeader("Access-Control-Allow-Origin", "*");
  webServer.send(200, "application/json", jsonString);
}

void handleSaveConfig() {
  if (webServer.method() != HTTP_POST) {
    webServer.send(405, "application/json",
                   "{\"success\":false,\"message\":\"Method not allowed\"}");
    return;
  }

  String body = webServer.arg("plain");
  JsonDocument doc;

  if (deserializeJson(doc, body)) {
    webServer.send(400, "application/json",
                   "{\"success\":false,\"message\":\"Invalid JSON\"}");
    return;
  }

  config.wifi_ssid = doc["wifi_ssid"].as<String>();
  config.wifi_password = doc["wifi_password"].as<String>();
  config.mqtt_server = doc["mqtt_server"].as<String>();
  config.mqtt_port = doc["mqtt_port"].as<int>();
  config.mqtt_user = doc["mqtt_user"].as<String>();
  config.mqtt_password = doc["mqtt_password"].as<String>();
  config.mqtt_client_id = doc["mqtt_client_id"].as<String>();
  config.audio_volume = doc["audio_volume"].as<float>();
  config.audio_language = doc["audio_language"].as<String>();

  if (saveConfig()) {
    webServer.send(200, "application/json",
                   "{\"success\":true,\"message\":\"Configuration saved\"}");
    
    Serial.println("[Config API] Configuration saved, restarting in 3 seconds...");
    vTaskDelay(pdMS_TO_TICKS(3000));
    
    // Turn off TFT before restart
#if ENABLE_TFT
    if (xSemaphoreTake(xMutexTFT, pdMS_TO_TICKS(1000)) == pdTRUE) {
      tft.fillScreen(ST77XX_BLACK);
      tft.enableDisplay(false);
      digitalWrite(TFT_LED, LOW);  // Turn off backlight
      digitalWrite(TFT_CS, HIGH);
      xSemaphoreGive(xMutexTFT);
      Serial.println("[Config API] TFT turned off");
    }
#endif
    
    Serial.println("[Config API] Restarting ESP32...");
    ESP.restart();
  } else {
    webServer.send(500, "application/json",
                   "{\"success\":false,\"message\":\"Failed to save config\"}");
  }
}

void taskConfigPortal(void *pvParameters) {
  Serial.println("[Config Task] Started");
  Serial.println("[Config Task] Starting Access Point...");

  // Start WiFi AP first
  WiFi.mode(WIFI_AP);
  WiFi.softAP(AP_SSID, AP_PASSWORD);

  IPAddress IP = WiFi.softAPIP();
  Serial.printf("[Config Task] AP SSID: %s\n", AP_SSID);
  Serial.printf("[Config Task] AP Password: %s\n", AP_PASSWORD);
  Serial.printf("[Config Task] IP: %s\n", IP.toString().c_str());

#if ENABLE_AUDIO
  // Play notification audio BEFORE starting TFT (to avoid brownout)
  if (xEventGroupGetBits(xEventGroupSystem) & EVENT_AUDIO_READY) {
    AudioRequest_t audioReq;
    // Fallback to EN if language not set
    String lang = (config.audio_language.length() > 0) ? config.audio_language : "EN";
    String notconnectFile = "/notconnect_" + lang + ".mp3";
    strncpy(audioReq.filename, notconnectFile.c_str(), sizeof(audioReq.filename) - 1);
    audioReq.blocking = false;
    xQueueSend(xQueueAudioRequest, &audioReq, 0);
    
    // Wait for audio to finish (estimate 6 seconds)
    vTaskDelay(pdMS_TO_TICKS(6000));
  }
#endif

  // Now safe to start TFT (audio finished, less power draw)
#if ENABLE_TFT
  if (xSemaphoreTake(xMutexTFT, pdMS_TO_TICKS(1000)) == pdTRUE) {
    SPI.begin(TFT_SCLK, -1, TFT_MOSI, TFT_CS);
    vTaskDelay(pdMS_TO_TICKS(50)); // Delay for SPI stabilization
    
    pinMode(TFT_LED, OUTPUT);
    digitalWrite(TFT_LED, HIGH);
    
    tft.initR(INITR_BLACKTAB);
    tft.setRotation(1);
    tft.fillScreen(ST77XX_BLACK);
    tft.setTextSize(1);
    tft.setTextColor(ST77XX_YELLOW);

    tft.setCursor(5, 5);
    tft.println("WiFi Config");

    tft.setTextColor(ST77XX_WHITE);
    tft.setCursor(5, 25);
    tft.println("SSID:");
    tft.setTextColor(ST77XX_CYAN);
    tft.setCursor(5, 35);
    tft.println(AP_SSID);

    tft.setTextColor(ST77XX_WHITE);
    tft.setCursor(5, 55);
    tft.println("Password:");
    tft.setTextColor(ST77XX_CYAN);
    tft.setCursor(5, 65);
    tft.println(AP_PASSWORD);

    tft.setTextColor(ST77XX_WHITE);
    tft.setCursor(5, 85);
    tft.println("Open browser:");
    tft.setTextColor(ST77XX_GREEN);
    tft.setCursor(5, 95);
    tft.println(IP.toString());

    tft.setTextColor(ST77XX_RED);
    tft.setCursor(5, 115);
    tft.println("Timeout: 5:00");
    
    xSemaphoreGive(xMutexTFT);
  }
#endif

  dnsServer.start(DNS_PORT, "*", IP);

  webServer.on("/", handleRoot);
  webServer.on("/style.css", handleCSS);
  webServer.on("/script.js", handleJS);
  webServer.on("/api/config", HTTP_GET, handleGetConfig);
  webServer.on("/api/save", HTTP_POST, handleSaveConfig);
  webServer.begin();
  
  Serial.println("[Config Task] Web server started");


  configPortalStartTime = millis();



  while (1) {
    dnsServer.processNextRequest();
    webServer.handleClient();

    // Update TFT timeout display every second
    static unsigned long lastTftUpdate = 0;
    if (millis() - lastTftUpdate >= 1000) {
      lastTftUpdate = millis();
      unsigned long elapsed = millis() - configPortalStartTime;
      unsigned long remaining = (AP_TIMEOUT - elapsed) / 1000;

#if ENABLE_TFT
      if (xSemaphoreTake(xMutexTFT, pdMS_TO_TICKS(100)) == pdTRUE) {
        tft.fillRect(60, 115, 100, 10, ST77XX_BLACK);
        tft.setCursor(60, 115);
        tft.setTextColor(ST77XX_RED);
        tft.printf("%d:%02d", remaining / 60, remaining % 60);
        xSemaphoreGive(xMutexTFT);
      }
#endif
    }

    // Check timeout
    if (millis() - configPortalStartTime >= AP_TIMEOUT) {
      Serial.println("[Config Task] Timeout! Rebooting...");
#if ENABLE_TFT
      if (xSemaphoreTake(xMutexTFT, pdMS_TO_TICKS(1000)) == pdTRUE) {
        tft.fillScreen(ST77XX_BLACK);
        digitalWrite(TFT_LED, LOW);
        xSemaphoreGive(xMutexTFT);
      }
#endif
      vTaskDelay(pdMS_TO_TICKS(1000));
      ESP.restart();
    }

    vTaskDelay(pdMS_TO_TICKS(10));
  }
}
#endif

// ===== SETUP =====
void setup() {
#if ENABLE_DEEP_SLEEP
  checkWakeupReason();
#endif

  // Create synchronization primitives
  xMutexSD = xSemaphoreCreateMutex();
  xMutexI2S = xSemaphoreCreateMutex();
  xMutexTFT = xSemaphoreCreateMutex();
  xMutexConfig = xSemaphoreCreateMutex();

  xQueueFSRData = xQueueCreate(2, sizeof(FSRData_t));
  xQueueBatteryData = xQueueCreate(2, sizeof(BatteryData_t));
  xQueueAudioRequest = xQueueCreate(5, sizeof(AudioRequest_t));

  xEventGroupSystem = xEventGroupCreate();

  // Setup hardware
  setupHardware();

  // Play wake-up audio if woke from sleep
#if ENABLE_AUDIO && ENABLE_DEEP_SLEEP
  if (wokeFromSleep && (xEventGroupGetBits(xEventGroupSystem) & EVENT_AUDIO_READY)) {
    Serial.println("\n🔔 Playing wake-up audio...");
    
    if (xSemaphoreTake(xMutexSD, pdMS_TO_TICKS(2000)) == pdTRUE) {
      if (xSemaphoreTake(xMutexI2S, pdMS_TO_TICKS(2000)) == pdTRUE) {
        String lang = (config.audio_language.length() > 0) ? config.audio_language : "EN";
        String wakeupFile = "/wakeup_" + lang + ".mp3";
        playAudioFileInternal(wakeupFile.c_str());
        xSemaphoreGive(xMutexI2S);
      }
      xSemaphoreGive(xMutexSD);
    }
    
    Serial.println("✓ Wake-up audio completed!\n");
  }
#endif

  // Create FreeRTOS tasks
  Serial.println("Creating FreeRTOS tasks...");

#if ENABLE_FSR
  xTaskCreate(taskFSRSensor, "FSR_Sensor", TASK_FSR_STACK_SIZE,
              NULL, TASK_FSR_PRIORITY, &xTaskFSRHandle);
#endif

#if ENABLE_INA219
  xTaskCreate(taskBatteryMonitor, "Battery", TASK_BATTERY_STACK_SIZE,
              NULL, TASK_BATTERY_PRIORITY, &xTaskBatteryHandle);
#endif

#if ENABLE_WIFI
  xTaskCreate(taskWiFiManager, "WiFi", TASK_WIFI_STACK_SIZE,
              NULL, TASK_WIFI_PRIORITY, &xTaskWiFiHandle);
#endif

#if ENABLE_MQTT
  xTaskCreate(taskMQTTManager, "MQTT", TASK_MQTT_STACK_SIZE,
              NULL, TASK_MQTT_PRIORITY, &xTaskMQTTHandle);
#endif

#if ENABLE_AUDIO
  xTaskCreate(taskAudioPlayer, "Audio", TASK_AUDIO_STACK_SIZE,
              NULL, TASK_AUDIO_PRIORITY, &xTaskAudioHandle);
#endif

#if ENABLE_TOUCH && ENABLE_DEEP_SLEEP
  xTaskCreate(taskTouchSleep, "Touch_Sleep", TASK_TOUCH_STACK_SIZE,
              NULL, TASK_TOUCH_PRIORITY, &xTaskTouchHandle);
#endif

  Serial.println("✓ All tasks created");
  Serial.println("========================================");
  Serial.println("FreeRTOS Scheduler Starting...");
  Serial.println("========================================\n");

  // Delete setup task - FreeRTOS scheduler takes over
  vTaskDelete(NULL);
}

// ===== LOOP =====
void loop() {
  // Empty - FreeRTOS tasks handle everything
  // This function should never be called
}
