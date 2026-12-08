/*
 * Thermistor Sensor Based Automatic Air Cooling System
 * ----------------------------------------------------
 * Board   : Arduino UNO (ATmega328P)
 * Sensor  : 10K NTC thermistor (Beta = 3950) in a voltage divider with a 10 kΩ resistor
 * Actuator: 5 V brushless DC fan switched low-side by a BC547 NPN transistor
 *
 * Wiring
 *   5V  -> NTC leg 1, fan red (+)
 *   A0  -> NTC leg 2 / 10 kΩ junction (sensor node)
 *   GND -> 10 kΩ resistor, BC547 emitter
 *   D9  -> 1 kΩ resistor -> BC547 base
 *   BC547 collector -> fan black (−)
 *
 * Control
 *   Fan ON  when T >= 35 °C
 *   Fan OFF when T <= 32 °C   (3 °C hysteresis band in between)
 *
 * Serial output (9600 baud, 8N1), one line per second:
 *   <temperatureC>,<fanState>    e.g.  80.09,1
 *
 * License: MIT (see LICENSE)
 */

#include <math.h>

// ---- Pins ------------------------------------------------------------------
const int ntcPin = A0;            // NTC divider output
const int fanPin = 9;             // BC547 base through 1 kΩ resistor

// ---- Thermistor constants --------------------------------------------------
const float R_FIXED   = 10000.0;  // fixed divider resistor (Ω)
const float R_NOMINAL = 10000.0;  // NTC resistance at 25 °C (Ω), from datasheet
const float T_NOMINAL = 298.15;   // 25 °C in Kelvin
const float BETA      = 3950.0;   // Beta constant of the NTC (K)

// ---- Control thresholds ----------------------------------------------------
const float TEMP_ON  = 35.0;      // fan turns ON  (°C)
const float TEMP_OFF = 32.0;      // fan turns OFF (°C) -> 3 °C hysteresis

const unsigned long SAMPLE_INTERVAL_MS = 1000;

bool fanState = false;

void setup() {
  pinMode(fanPin, OUTPUT);
  digitalWrite(fanPin, LOW);
  Serial.begin(9600);
}

void loop() {
  int adc = analogRead(ntcPin);

  // ADC = 0 or 1023 means an open or shorted sensor: fail safe, fan OFF.
  if (adc <= 0 || adc >= 1023) {
    fanState = false;
    digitalWrite(fanPin, LOW);
    delay(SAMPLE_INTERVAL_MS);
    return;
  }

  // ADC count -> thermistor resistance (NTC on the upper arm of the divider)
  float rNtc = R_FIXED * (1023.0 / adc - 1.0);

  // Beta-parameter equation: 1/T = 1/T0 + (1/B) * ln(R/R0)
  float tempK = 1.0 / ((1.0 / T_NOMINAL) + (log(rNtc / R_NOMINAL) / BETA));
  float temperatureC = tempK - 273.15;

  // ON/OFF control with hysteresis
  if (temperatureC >= TEMP_ON)  fanState = true;
  if (temperatureC <= TEMP_OFF) fanState = false;

  digitalWrite(fanPin, fanState ? HIGH : LOW);

  // Format for THERMOCOOL dashboard: temperature,fanState
  Serial.print(temperatureC, 2);
  Serial.print(",");
  Serial.println(fanState ? 1 : 0);

  delay(SAMPLE_INTERVAL_MS);
}
