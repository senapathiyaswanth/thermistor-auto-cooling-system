# Results

The assembled prototype switched the fan **ON** automatically once the thermistor passed **35 °C** and
switched it **OFF** after the temperature fell below **32 °C**. Throughout the tests, the THERMOCOOL
dashboard showed the live temperature, fan status and temperature history.

## Sample outputs

| # | Live temperature | Fan | Last serial line | Test condition |
|---|------------------|-----|------------------|----------------|
| 1 | 24.43 °C | STOPPED | `24.43,0` | Sensor cooled down to room temperature |
| 2 | 53.34 °C | RUNNING | `53.34,1` | Heat applied after a long idle period |
| 3 | 48.97 °C | RUNNING | `48.97,1` | Two heating cycles with fan cooling between them |
| 4 | 54.67 °C | RUNNING | `54.67,1` | Live demonstration with three heating cycles |
| 5 | 80.09 °C | RUNNING | `80.09,1` | High-temperature test |
| 6 | 87.72 °C | RUNNING | `87.72,1` | Sustained heating test |

| 1 · Fan stopped after cooling | 2 · Fan switched on while heating |
|---|---|
| ![](../media/images/dashboard-01-fan-stopped-24.43C.jpg) | ![](../media/images/dashboard-02-fan-on-53.34C.jpg) |
| **3 · Repeated heating and fan cooling** | **4 · Live demo on a laptop** |
| ![](../media/images/dashboard-03-heating-cycles-48.97C.jpg) | ![](../media/images/live-demo-laptop.jpg) |
| **5 · High-temperature test** | **6 · Sustained heating test** |
| ![](../media/images/dashboard-04-high-temp-80.09C.jpg) | ![](../media/images/dashboard-05-sustained-87.72C.jpg) |

**Observations**

- **1:** the temperature fell from about 40 °C, crossed the 35 °C and 32 °C lines and settled at 24.43 °C. The fan switched OFF below 32 °C.
- **2:** the reading stayed between 24 °C and 31 °C with the fan OFF, then rose sharply. The fan started as soon as it crossed 35 °C.
- **3 and 4:** after each peak of about 54 °C, the fan cooled the sensor down towards the 32 °C line before heat was applied again. The fan stayed ON between cycles because the temperature never fell to 32 °C, which shows the hysteresis band working.
- **5 and 6:** the live panel shows the true 80–88 °C value. On the original dashboard the graph was fixed at 0–60 °C, so the line flattened at the top. The Python dashboard in this repo extends the axis in 15 °C steps instead.

## Verification by calculation

For each reading, the ADC count was worked back from the displayed temperature. Every count came out as
a whole number, which confirms it is the value the Arduino converted. The full chain was then recalculated
forwards (these checks run automatically in `tests/test_thermistor_math.py`).

| # | Shown (°C) | ADC | V<sub>A0</sub> (V) | R<sub>NTC</sub> (Ω) | Calculated (°C) | Expected fan | Observed |
|---|-----------|-----|-----------|-----------|-----------------|--------------|----------|
| 1 | 24.43 | 505 | 2.468 | 10 257 | 24.43 | OFF | STOPPED ✅ |
| 2 | 48.97 | 745 | 3.641 | 3 732 | 48.97 | ON | RUNNING ✅ |
| 3 | 53.34 | 777 | 3.798 | 3 166 | 53.34 | ON | RUNNING ✅ |
| 4 | 80.09 | 908 | 4.438 | 1 267 | 80.09 | ON | RUNNING ✅ |
| 5 | 87.72 | 930 | 4.545 | 1 000 | 87.72 | ON | RUNNING ✅ |

In all five readings the calculated temperature matches the dashboard value to two decimal places, and the
observed fan state matches the 35 °C / 32 °C logic. As the temperature rises, R<sub>NTC</sub> falls from about
10.3 kΩ to 1.0 kΩ and V<sub>A0</sub> rises from 2.47 V to 4.55 V, which confirms the thermistor's negative
temperature coefficient.

## Objectives

| Objective | Method / result | Status |
|-----------|-----------------|--------|
| Build a low-cost Arduino cooling prototype | Arduino UNO, NTC divider, BC547 driver and 5 V fan on a breadboard | ✅ Achieved |
| Measure temperature | ADC on A0 converted with the Beta equation (B = 3950) | ✅ 5 readings verified by calculation |
| Switch the fan automatically | D9 drives the BC547 through 1 kΩ; fan ON at 35 °C | ✅ Fan RUNNING above the threshold |
| Prevent rapid switching | 3 °C hysteresis (OFF at 32 °C) | ✅ Fan STOPPED after cooling to 24.43 °C |
| Real-time monitoring | `temperature,fanState` at 9600 baud → THERMOCOOL dashboard | ✅ Achieved |
