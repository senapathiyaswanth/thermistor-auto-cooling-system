# Theory and calculations

The firmware and the dashboard use the same equations (`firmware/thermistor_cooling/thermistor_cooling.ino`,
`dashboard/thermistor_math.py`). `tests/test_thermistor_math.py` checks them against the readings recorded on the hardware.

## Constants

| Symbol | Meaning | Value |
|--------|---------|-------|
| V<sub>CC</sub> | Supply / ADC reference voltage | 5 V |
| R<sub>FIXED</sub> | Fixed divider resistor | 10 000 Ω |
| R<sub>0</sub> | NTC resistance at 25 °C | 10 000 Ω |
| T<sub>0</sub> | Reference temperature | 298.15 K (25 °C) |
| B | Beta constant of the NTC | 3950 K |
| ADC range | 10-bit converter | 0 – 1023 |
| T<sub>ON</sub> / T<sub>OFF</sub> | Fan switching thresholds | 35 °C / 32 °C |

## 1. Voltage divider and ADC

With the NTC on the upper arm and the fixed resistor on the lower arm:

$$V_{A0} = V_{CC}\cdot\frac{R_{FIXED}}{R_{FIXED}+R_{NTC}} \qquad V_{A0} = \frac{ADC \cdot 5}{1023}$$

At 25 °C, R<sub>NTC</sub> = 10 kΩ → V<sub>A0</sub> = 2.5 V → ADC ≈ 512.

## 2. Thermistor resistance and temperature

$$R_{NTC} = R_{FIXED}\left(\frac{1023}{ADC}-1\right)$$

Beta-parameter equation:

$$\frac{1}{T} = \frac{1}{T_0} + \frac{1}{B}\ln\!\left(\frac{R_{NTC}}{R_0}\right) \qquad T(^\circ C) = T(K) - 273.15$$

## 3. Transistor base current

$$I_B = \frac{V_{D9}-V_{BE}}{R_B} = \frac{5-0.7}{1000} = 4.3\ \text{mA}$$

This is well under the ~20 mA limit of an Arduino pin. With a minimum h<sub>FE</sub> ≈ 110,
the available collector current is 110 × 4.3 mA ≈ 473 mA, far more than the fan needs (and more than the
BC547's 100 mA rating), so the transistor is driven hard into saturation and acts as a closed switch.

## 4. Hysteresis

Fan ON when T ≥ T<sub>ON</sub>, OFF when T ≤ T<sub>OFF</sub>, where T<sub>OFF</sub> = T<sub>ON</sub> − H.
Between the two limits the fan keeps its previous state.

T<sub>ON</sub> = 35 °C, H = 3 °C → T<sub>OFF</sub> = 32 °C.
The matching ADC counts are about **620** (fan ON) and **589** (fan OFF).

| Measured temperature | D9 / BC547 | Fan | Reason |
|----------------------|-----------|-----|--------|
| Below 32 °C | LOW / OFF | OFF | Below reset point |
| 32 °C to below 35 °C | Unchanged | Keeps previous state | Hysteresis band |
| 35 °C or higher | HIGH / ON | ON | Threshold reached |
| Cooling down to 32 °C | LOW / OFF | OFF | Reset point reached |

## 5. Worked example: 87.72 °C

| Step | Value |
|------|-------|
| ADC count | 930 |
| V<sub>A0</sub> = 930 × 5 / 1023 | 4.545 V |
| R<sub>NTC</sub> = 10000 × (1023/930 − 1) | 1 000 Ω |
| ln(R<sub>NTC</sub>/R<sub>0</sub>) = ln(0.1) | −2.3026 |
| 1/T = 0.00335402 − 2.3026/3950 | 0.00277109 K⁻¹ |
| T = 360.87 K − 273.15 | **87.72 °C** → fan ON |

All five recorded readings are worked through in [results.md](results.md#verification-by-calculation).

## Why an NTC thermistor?

| Sensor | Principle | Trade-off |
|--------|-----------|-----------|
| **NTC thermistor** | Resistance falls as temperature rises | Very cheap and sensitive near 25 °C; non-linear, so it needs the Beta or Steinhart–Hart equation |
| LM35 | Output of 10 mV/°C | Linear and simple; limited range, needs a stable supply |
| DS18B20 | Digital 1-Wire | Calibrated, waterproof versions available; needs a library and timing |
| DHT11 / DHT22 | Temperature and humidity module | Slow update rate, moderate accuracy |
| Thermocouple | Seebeck voltage | Very wide range; needs an amplifier and cold-junction compensation |
| RTD (PT100) | Platinum resistance | High accuracy; expensive, needs precise excitation |

The NTC reads straight into the Arduino's analog input with a single resistor, which is enough for a
low-cost prototype that teaches the whole chain from sensing to actuation.
