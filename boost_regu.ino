/*
 * ============================================================================
 *  Project     : Closed-Loop DC-DC Boost Regulator (50 kHz PI Controller)
 *  File        : boost_regulator_final.ino
 *  Author      : Ahmed Diaa Lashin
 *  Department  : Electronics & Communications Engineering (3rd Year)
 *  University  : Al-Azhar University
 *  Date        : December 2026
 * ============================================================================
 */



#include <LiquidCrystal.h>

LiquidCrystal lcd(12, 11, 5, 4, 3, 2);

const int pwmPin  = 9;
const int vinPin  = A0;
const int voutPin = A1;

const float V_TARGET    = 15.0;
const float V_REF       = 5.0;
const float VIN_RATIO   = 5.7;
const float VOUT_RATIO  = 5.7;

const float VIN_MIN_UV  = 4.0;
const float VIN_UV_REC  = 4.5;
const float VIN_MAX_OV  = 13.5;
const float VIN_OV_REC  = 13.0;
const float VOUT_MAX_OV = 16.5;
const float VOUT_OV_REC = 15.5;

const int ICR_TOP  = 319;
const int MAX_DUTY = 255;

const unsigned long CONTROL_INTERVAL_US = 2000;
const unsigned long SERIAL_INTERVAL_MS  = 50;
const unsigned long LCD_INTERVAL_MS     = 200;

float Kp = 1.4;
float Ki = 80.0;
float integral = 0.0;
float dutyCounts = 0.0;

int faultCode = 0;
float lastVin = 0.0;
float lastVout = 0.0;
float lastError = 0.0;

unsigned long lastControlUs = 0;
unsigned long lastSerialMs  = 0;
unsigned long lastLcdMs     = 0;

float readVoltage(int pin, float ratio) {
  long sum = 0;
  for (int i = 0; i < 4; i++) {
    sum += analogRead(pin);
  }
  float avg = sum / 4.0;
  return (avg * V_REF / 1024.0) * ratio;
}

void setup() {
  Serial.begin(115200);
  pinMode(pwmPin, OUTPUT);
  lcd.begin(16, 2);
  lcd.print("Boost 15V 50kHz");

  TCCR1A = (1 << COM1A1) | (1 << WGM11);
  TCCR1B = (1 << WGM13) | (1 << WGM12) | (1 << CS10);
  ICR1 = ICR_TOP;
  OCR1A = 0;

  delay(250);
  lcd.clear();
  lastControlUs = micros();
}

void loop() {
  unsigned long nowUs = micros();

  if (nowUs - lastControlUs >= CONTROL_INTERVAL_US) {
    float dt = (nowUs - lastControlUs) / 1000000.0;
    lastControlUs = nowUs;

    lastVin  = readVoltage(vinPin, VIN_RATIO);
    lastVout = readVoltage(voutPin, VOUT_RATIO);

    if (faultCode == 0) {
      if (lastVin < VIN_MIN_UV) {
        faultCode = 1;
      } else if (lastVin > VIN_MAX_OV) {
        faultCode = 2;
      } else if (lastVout > VOUT_MAX_OV) {
        faultCode = 3;
      }
    } else {
      if (lastVin >= VIN_UV_REC && lastVin <= VIN_OV_REC && lastVout <= VOUT_OV_REC) {
        faultCode = 0;
      }
    }

    if (faultCode != 0) {
      integral = 0.0;
      dutyCounts = 0.0;
      lastError = 0.0;
    } else {
      lastError = V_TARGET - lastVout;
      integral += lastError * dt;
      integral = constrain(integral, 0.0, MAX_DUTY / Ki);

      dutyCounts = (Kp * lastError) + (Ki * integral);
      dutyCounts = constrain(dutyCounts, 0.0, (float)MAX_DUTY);
    }

    OCR1A = (uint16_t)dutyCounts;
  }

  unsigned long nowMs = millis();

  if (nowMs - lastSerialMs >= SERIAL_INTERVAL_MS) {
    lastSerialMs = nowMs;
    float dutyPercent = (dutyCounts * 100.0) / ICR_TOP;

    Serial.print(nowMs / 1000.0, 3);
    Serial.print(",");
    Serial.print(lastVin, 2);
    Serial.print(",");
    Serial.print(lastVout, 2);
    Serial.print(",");
    Serial.print(dutyPercent, 1);
    Serial.print(",");
    Serial.print(lastError, 2);
    Serial.print(",");
    Serial.println(faultCode);
  }

  if (nowMs - lastLcdMs >= LCD_INTERVAL_MS) {
    lastLcdMs = nowMs;
    float dutyPercent = (dutyCounts * 100.0) / ICR_TOP;

    if (faultCode == 1) {
      lcd.setCursor(0, 0);
      lcd.print("In:");
      lcd.print(lastVin, 1);
      lcd.print("V LOW VOLT ");
      lcd.setCursor(0, 1);
      lcd.print("NO REGULATION!  ");
    } else if (faultCode == 2) {
      lcd.setCursor(0, 0);
      lcd.print("In:");
      lcd.print(lastVin, 1);
      lcd.print("V HI VOLT ");
      lcd.setCursor(0, 1);
      lcd.print("NO REGULATION!  ");
    } else if (faultCode == 3) {
      lcd.setCursor(0, 0);
      lcd.print("Out:");
      lcd.print(lastVout, 1);
      lcd.print("V HI VOLT ");
      lcd.setCursor(0, 1);
      lcd.print("NO REGULATION!  ");
    } else {
      lcd.setCursor(0, 0);
      lcd.print("In:");
      lcd.print(lastVin, 1);
      lcd.print("V F:50kHz  ");
      lcd.setCursor(0, 1);
      lcd.print("Out:");
      lcd.print(lastVout, 1);
      lcd.print("V D:");
      lcd.print(dutyPercent, 0);
      lcd.print("%   ");
    }
  }
}
