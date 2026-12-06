/*
 * 项目名称：基于 LY-F2 的温湿度声速补偿超声波精密测距与近场预警仪 (DHT11 版)
 * 主控芯片：ATmega328P (LY-F2 v3.0，兼容 Arduino UNO R3)
 * 外设配置：
 *   - LCD1602 (16-pin 4-bit 并口): RS=12, E=11, D4=5, D5=4, D6=3, D7=2, RW=GND
 *   - HC-SR04 超声波测距模块: TRIG=9, ECHO=8
 *   - DHT11 温湿度传感器模块: DATA=A0 (数字单总线，每 2 秒采样一次)
 *   - 无源蜂鸣器: BUZZER=10 (使用 tone() 驱动)
 *   - 报警指示 LED: LED=13 (与板载 L 灯联动，外接 LED 需串 220Ω 电阻)
 *   - 交互按键 (INPUT_PULLUP): KEY_MODE=7, KEY_THR=6
 */

#include <LiquidCrystal.h>
#include <DHT.h>
#include <math.h>

// ==================== 引脚定义 ====================
const uint8_t PIN_LCD_RS = 12;
const uint8_t PIN_LCD_E  = 11;
const uint8_t PIN_LCD_D4 = 5;
const uint8_t PIN_LCD_D5 = 4;
const uint8_t PIN_LCD_D6 = 3;
const uint8_t PIN_LCD_D7 = 2;

const uint8_t PIN_TRIG   = 9;
const uint8_t PIN_ECHO   = 8;
const uint8_t PIN_DHT    = A0; // A0 复用为数字口 D14 接 DHT11 DATA
const uint8_t PIN_BUZZER = 10;
const uint8_t PIN_LED    = 13;

const uint8_t PIN_KEY_MODE = 7;
const uint8_t PIN_KEY_THR  = 6;

LiquidCrystal lcd(PIN_LCD_RS, PIN_LCD_E, PIN_LCD_D4, PIN_LCD_D5, PIN_LCD_D6, PIN_LCD_D7);
DHT dht(PIN_DHT, DHT11);

// ==================== 滤波与调度参数 ====================
const uint8_t  FILTER_WIN_SIZE     = 5;       // 去极值中位值平均滤波窗口大小
const uint32_t SAMPLE_INTERVAL_MS  = 50;      // 超声采样周期 (>=40ms 抑制混响)
const uint32_t DHT_INTERVAL_MS     = 2000;    // DHT11 最小安全采样周期 (2s)
const uint32_t LCD_INTERVAL_MS     = 250;     // LCD 刷新周期
const uint32_t SERIAL_INTERVAL_MS  = 200;     // 串口 CSV 上传周期
const uint32_t ECHO_TIMEOUT_US     = 25000UL; // 回波超时 25ms (约 4.3m)

// ==================== 运行状态变量 ====================
enum WorkMode : uint8_t {
  MODE_COMP = 0, // 温湿度声速补偿模式
  MODE_RAW  = 1, // 固定 340 m/s 对比模式
  MODE_HOLD = 2  // 读数锁定模式
};

const uint8_t THR_OPTIONS_CM[] = {15, 30, 50, 0}; // 0 表示关闭报警音（静默标定）
const uint8_t THR_COUNT = sizeof(THR_OPTIONS_CM) / sizeof(THR_OPTIONS_CM[0]);

WorkMode currentMode = MODE_COMP;
uint8_t thrIndex     = 1; // 默认阈值 30 cm

// 环形缓冲区：存储最近 5 次有效回波脉宽 (μs)
unsigned long echoBuffer[FILTER_WIN_SIZE] = {0};
uint8_t bufCount = 0;
uint8_t bufIndex = 0;

// 测量物理量
float         tempC       = 25.0f; // 默认初始室温，读到 DHT11 后自动更新
float         humPct      = 50.0f; // 默认相对湿度 (%)
bool          dhtValid    = false;
unsigned long rawEchoUs   = 0;
float         raw340Cm    = 0.0f;
float         filt340Cm   = 0.0f;
float         compCm      = 0.0f;
bool          echoValid   = false;
uint8_t       alarmLevel  = 0;

// HOLD 模式锁定快照
float         holdDistCm  = 0.0f;
float         holdTempC   = 25.0f;
float         holdHumPct  = 50.0f;

// 非阻塞定时器时间戳
uint32_t lastSampleMs = 0;
uint32_t lastDhtMs    = 0;
uint32_t lastLcdMs    = 0;
uint32_t lastSerialMs = 0;

// 按键消抖状态结构
struct ButtonState {
  uint8_t  pin;
  bool     stableState;
  bool     lastReading;
  uint32_t lastDebounceMs;
};

ButtonState btnMode = {PIN_KEY_MODE, HIGH, HIGH, 0};
ButtonState btnThr  = {PIN_KEY_THR,  HIGH, HIGH, 0};

// 蜂鸣器非阻塞状态
bool     beepState     = false;
uint32_t lastBeepMs    = 0;

// ==================== 工具函数 ====================

// 读取单次按键边沿（按下返回 true，内部上拉低电平有效）
bool checkButtonPressed(ButtonState &btn, uint32_t now) {
  bool reading = digitalRead(btn.pin);
  bool pressed = false;
  if (reading != btn.lastReading) {
    btn.lastDebounceMs = now;
  }
  if ((now - btn.lastDebounceMs) >= 30) {
    if (reading != btn.stableState) {
      btn.stableState = reading;
      if (btn.stableState == LOW) {
        pressed = true;
      }
    }
  }
  btn.lastReading = reading;
  return pressed;
}

// 采集 DHT11 温湿度 (每 2s 触发一次，库内部读取约 4~5ms)
void updateDht11() {
  float h = dht.readHumidity();
  float t = dht.readTemperature();
  if (isnan(h) || isnan(t)) {
    dhtValid = false;
    return; // 读取异常时保持上次有效温湿度继续补偿
  }
  dhtValid = true;
  tempC    = t;
  humPct   = h;
}

// 触发 HC-SR04 并返回脉宽 (μs)，超时返回 0
unsigned long measureEchoUs() {
  digitalWrite(PIN_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);
  return pulseIn(PIN_ECHO, HIGH, ECHO_TIMEOUT_US);
}

// 计算去极值中位值平均滤波后的脉宽
unsigned long computeFilteredEchoUs() {
  if (bufCount == 0) return 0;
  if (bufCount < 3) {
    unsigned long sum = 0;
    for (uint8_t i = 0; i < bufCount; i++) sum += echoBuffer[i];
    return sum / bufCount;
  }

  unsigned long sorted[FILTER_WIN_SIZE];
  for (uint8_t i = 0; i < bufCount; i++) sorted[i] = echoBuffer[i];
  for (uint8_t i = 1; i < bufCount; i++) {
    unsigned long key = sorted[i];
    int8_t j = i - 1;
    while (j >= 0 && sorted[j] > key) {
      sorted[j + 1] = sorted[j];
      j--;
    }
    sorted[j + 1] = key;
  }

  unsigned long sum = 0;
  for (uint8_t i = 1; i < bufCount - 1; i++) {
    sum += sorted[i];
  }
  return sum / (bufCount - 2);
}

// 温湿度双参数声速补偿公式:
//   v(T, RH) = 331.4 + 0.607 * T + 0.0124 * RH (m/s)
//   d(cm) = 0.5 * v(m/s) * t(us) * 1e-4
inline float echoUsToCm(unsigned long us, float speedMps) {
  return 0.5f * speedMps * (float)us * 1e-4f;
}

// 更新三级声光预警（完全非阻塞）
void updateAlarm(uint32_t now) {
  uint8_t thr = THR_OPTIONS_CM[thrIndex];
  float activeDist = (currentMode == MODE_RAW) ? filt340Cm : compCm;

  if (thr == 0 || !echoValid || currentMode == MODE_HOLD) {
    alarmLevel = 0;
    if (beepState) {
      noTone(PIN_BUZZER);
      digitalWrite(PIN_LED, LOW);
      beepState = false;
    }
    return;
  }

  if (activeDist <= (float)thr * 0.5f) {
    alarmLevel = 2; // 近场危险：急鸣 (60ms响 / 90ms停, 2400Hz)
  } else if (activeDist <= (float)thr) {
    alarmLevel = 1; // 警戒区：缓鸣 (80ms响 / 420ms停, 1500Hz)
  } else {
    alarmLevel = 0; // 安全区
  }

  if (alarmLevel == 0) {
    if (beepState) {
      noTone(PIN_BUZZER);
      digitalWrite(PIN_LED, LOW);
      beepState = false;
    }
    return;
  }

  uint32_t onMs  = (alarmLevel == 2) ? 60  : 80;
  uint32_t offMs = (alarmLevel == 2) ? 90  : 420;
  uint16_t freq  = (alarmLevel == 2) ? 2400 : 1500;

  if (beepState && (now - lastBeepMs >= onMs)) {
    noTone(PIN_BUZZER);
    digitalWrite(PIN_LED, LOW);
    beepState = false;
    lastBeepMs = now;
  } else if (!beepState && (now - lastBeepMs >= offMs)) {
    tone(PIN_BUZZER, freq);
    digitalWrite(PIN_LED, HIGH);
    beepState = true;
    lastBeepMs = now;
  }
}

// 刷新 LCD1602 双行显示 (每行严格 16 字符覆盖，无闪烁)
void updateLcd() {
  char line1[17];
  char line2[17];

  float showDist = 0.0f;
  float showTemp = tempC;
  float showHum  = humPct;
  bool  valid    = echoValid;

  if (currentMode == MODE_HOLD) {
    showDist = holdDistCm;
    showTemp = holdTempC;
    showHum  = holdHumPct;
    valid    = true;
  } else if (currentMode == MODE_RAW) {
    showDist = filt340Cm;
  } else {
    showDist = compCm;
  }

  char distStr[8];
  if (!valid) {
    snprintf(distStr, sizeof(distStr), "---.-");
  } else {
    dtostrf(showDist, 5, 1, distStr);
  }

  // 第 1 行 (16列): "D: 35.4cm 24C45%"
  if (!dhtValid) {
    snprintf(line1, sizeof(line1), "D:%scm --C--%%", distStr);
  } else {
    int tInt = (int)roundf(showTemp);
    int hInt = (int)roundf(showHum);
    snprintf(line1, sizeof(line1), "D:%scm %2dC%2d%%", distStr, tInt, hInt);
  }

  // 第 2 行 (16列): "THR:30cm [COMP] "
  const char *modeTag = (currentMode == MODE_COMP) ? "COMP"
                      : (currentMode == MODE_RAW)  ? "RAW "
                                                   : "HOLD";
  uint8_t thr = THR_OPTIONS_CM[thrIndex];
  if (thr == 0) {
    snprintf(line2, sizeof(line2), "THR:OFF  [%s] ", modeTag);
  } else {
    snprintf(line2, sizeof(line2), "THR:%2dcm [%s] ", thr, modeTag);
  }

  for (uint8_t i = strlen(line1); i < 16; i++) line1[i] = ' ';
  for (uint8_t i = strlen(line2); i < 16; i++) line2[i] = ' ';
  line1[16] = '\0';
  line2[16] = '\0';

  lcd.setCursor(0, 0);
  lcd.print(line1);
  lcd.setCursor(0, 1);
  lcd.print(line2);
}

// 串口输出 CSV 帧供上位机采集分析
void sendSerialCsv(uint32_t now) {
  const char *modeTag = (currentMode == MODE_COMP) ? "COMP"
                      : (currentMode == MODE_RAW)  ? "RAW"
                                                   : "HOLD";
  Serial.print(now);
  Serial.print(',');
  Serial.print(humPct, 1);
  Serial.print(',');
  Serial.print(tempC, 1);
  Serial.print(',');
  Serial.print(rawEchoUs);
  Serial.print(',');
  Serial.print(raw340Cm, 2);
  Serial.print(',');
  Serial.print(filt340Cm, 2);
  Serial.print(',');
  Serial.print(compCm, 2);
  Serial.print(',');
  Serial.print(THR_OPTIONS_CM[thrIndex]);
  Serial.print(',');
  Serial.print(modeTag);
  Serial.print(',');
  Serial.println(alarmLevel);
}

// ==================== Arduino 主流程 ====================
void setup() {
  pinMode(PIN_TRIG, OUTPUT);
  pinMode(PIN_ECHO, INPUT);
  pinMode(PIN_BUZZER, OUTPUT);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_KEY_MODE, INPUT_PULLUP);
  pinMode(PIN_KEY_THR, INPUT_PULLUP);

  digitalWrite(PIN_TRIG, LOW);
  digitalWrite(PIN_LED, LOW);

  Serial.begin(115200);
  dht.begin();
  lcd.begin(16, 2);
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print("Ultrasonic+DHT11");
  lcd.setCursor(0, 1);
  lcd.print("LY-F2 Initializing");

  // 上电短鸣提示并等待 DHT11 首次上电稳定 (~1s)
  tone(PIN_BUZZER, 2000, 80);
  delay(1000);
  updateDht11();
  lastDhtMs = millis();

  // 打印 CSV 表头
  Serial.println("time_ms,hum_pct,temp_C,raw_us,raw_340_cm,filt_340_cm,comp_cm,thr_cm,mode,alarm_lvl");
  lcd.clear();
}

void loop() {
  uint32_t now = millis();

  // 1. 按键扫描（非阻塞消抖）
  if (checkButtonPressed(btnMode, now)) {
    if (currentMode == MODE_COMP) {
      currentMode = MODE_RAW;
    } else if (currentMode == MODE_RAW) {
      holdDistCm  = compCm;
      holdTempC   = tempC;
      holdHumPct  = humPct;
      currentMode = MODE_HOLD;
    } else {
      currentMode = MODE_COMP;
    }
    tone(PIN_BUZZER, 1800, 30);
    updateLcd();
  }

  if (checkButtonPressed(btnThr, now)) {
    thrIndex = (thrIndex + 1) % THR_COUNT;
    tone(PIN_BUZZER, 2200, 30);
    updateLcd();
  }

  // 2. 每 2s 更新一次 DHT11 温湿度（避开高频中断，符合器件最小采样间隔）
  if (now - lastDhtMs >= DHT_INTERVAL_MS) {
    lastDhtMs = now;
    updateDht11();
  }

  // 3. 周期性超声测距 + 去极值滤波 + 温湿度声速双补偿
  if (now - lastSampleMs >= SAMPLE_INTERVAL_MS) {
    lastSampleMs = now;

    unsigned long us = measureEchoUs();

    // 有效脉宽范围过滤: ~115 us (2cm) 至 20000 us (约 345cm)
    if (us >= 115 && us <= 20000) {
      echoValid = true;
      rawEchoUs = us;
      raw340Cm  = echoUsToCm(us, 340.0f);

      echoBuffer[bufIndex] = us;
      bufIndex = (bufIndex + 1) % FILTER_WIN_SIZE;
      if (bufCount < FILTER_WIN_SIZE) bufCount++;

      unsigned long filtUs = computeFilteredEchoUs();
      float soundSpeed = 331.4f + 0.607f * tempC + 0.0124f * humPct;
      filt340Cm = echoUsToCm(filtUs, 340.0f);
      compCm    = echoUsToCm(filtUs, soundSpeed);
    } else {
      echoValid = false;
      rawEchoUs = us;
    }
  }

  // 4. 三级声光预警控制
  updateAlarm(now);

  // 5. 刷新 LCD1602
  if (now - lastLcdMs >= LCD_INTERVAL_MS) {
    lastLcdMs = now;
    updateLcd();
  }

  // 6. 串口输出 CSV 数据流
  if (now - lastSerialMs >= SERIAL_INTERVAL_MS) {
    lastSerialMs = now;
    sendSerialCsv(now);
  }
}
