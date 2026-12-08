<div align="center">

# 🌡️ Thermistor Sensor Based Automatic Air Cooling System

**An Arduino UNO closed-loop cooling controller with a 10K NTC thermistor, BC547 fan driver,
hysteresis control and THERMOCOOL, a real-time Python dashboard.**

[![Arduino](https://img.shields.io/badge/Arduino-UNO-00979D?logo=arduino&logoColor=white)](firmware/thermistor_cooling/thermistor_cooling.ino)
[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)](dashboard/thermocool.py)
[![Tests](https://img.shields.io/badge/tests-22%20passing-brightgreen)](tests/test_thermistor_math.py)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

*Mini project for 21MHC303J – Measurement Sensors and Interfaces · Dept. of Mechatronics Engineering,
SRM Institute of Science and Technology, Kattankulathur · Nov 2026*

<img src="media/images/prototype-top-view.jpg" width="49%" alt="Hardware prototype"/>
<img src="media/images/dashboard-05-sustained-87.72C.jpg" width="49%" alt="THERMOCOOL dashboard"/>

</div>

---

## 📖 Overview

Electronics, batteries and motors lose efficiency and fail early when they overheat. A fan that runs all the
time wastes energy and wears out, and a fan switched by hand relies on someone noticing the heat.

This project closes the loop automatically:

1. A **10K NTC thermistor** in a voltage divider turns temperature into a voltage on **A0**.
2. The **Arduino UNO** converts the 10-bit ADC reading into °C with the **Beta-parameter equation**.
3. At **≥ 35 °C** pin **D9** goes HIGH and drives a **BC547** transistor that switches a **5 V fan**.
4. A **3 °C hysteresis** band keeps the fan ON until the temperature falls to **≤ 32 °C**, so it doesn't chatter.
5. Every second the Arduino sends `temperature,fanState` over USB serial to the **THERMOCOOL** dashboard.

## ✨ Features

- 🔁 **Closed-loop ON/OFF control** with software hysteresis (35 °C ON / 32 °C OFF)
- 🧮 **Beta-equation temperature conversion**, verified against 5 real readings to 0.01 °C
- 🛡️ **Fail-safe**: an open or shorted sensor (ADC 0 or 1023) forces the fan OFF
- ⚡ **Transistor driver** protects the Arduino pin (4.3 mA base current against the 20 mA pin limit)
- 📊 **THERMOCOOL dashboard**: live temperature, fan status, history graph and cooling logic
- 🧪 **Demo mode**: run the dashboard with simulated data, no hardware needed
- 📝 **CSV logging** of every reading for later analysis
- ✅ **Unit tests** for the conversion chain, the hysteresis and the serial parser

## 🎥 Demo

<div align="center">
<img src="media/images/demo.gif" width="240" alt="Demo: heating the thermistor switches the fan on"/>

▶️ Full video: [`media/video/demo.mp4`](media/video/demo.mp4) ·
[Google Drive](https://drive.google.com/file/d/1Izmev62TIxbNodbknawQrCX2f9AYrgWd/view?usp=drivesdk)
</div>

## 🏗️ System architecture

```mermaid
flowchart LR
    A[NTC thermistor<br/>+ 10k divider] -->|analog 0-5 V| B[Arduino UNO<br/>ADC · Beta eq. · hysteresis]
    B -->|D9 HIGH/LOW| C[BC547 NPN<br/>low-side switch]
    C --> D[5 V DC fan]
    B -->|USB serial 9600 8N1<br/>'temperature,fanState'| E[THERMOCOOL<br/>Python dashboard]
```

| Unit | Parts |
|------|-------|
| **Sensing** | 10K NTC thermistor (β = 3950) + 10 kΩ divider resistor |
| **Processing** | Arduino UNO (ATmega328P, 10-bit ADC) |
| **Actuation** | 1 kΩ base resistor + BC547 NPN + 5 V brushless DC fan |
| **Monitoring** | USB serial link + THERMOCOOL dashboard |

## 🔌 Hardware

| # | Component | Qty |
|---|-----------|:---:|
| 1 | Arduino UNO | 1 |
| 2 | NTC thermistor, 10 kΩ, β = 3950 | 1 |
| 3 | Resistor, 10 kΩ | 1 |
| 4 | Resistor, 1 kΩ | 1 |
| 5 | BC547 NPN transistor | 1 |
| 6 | 5 V brushless DC fan (2-wire) | 1 |
| 7 | Breadboard and jumper wires | 1 set |

| Arduino pin | Connected to | Function |
|-------------|--------------|----------|
| `5V` | NTC leg 1, fan red (+) | Supply |
| `A0` | NTC leg 2 / 10 kΩ junction | Temperature input |
| `GND` | 10 kΩ resistor, BC547 emitter | Common ground |
| `D9` | 1 kΩ → BC547 base | Fan ON/OFF |
| — | BC547 collector → fan black (−) | Low-side switch |

➡️ Full wiring, schematic and driver details: **[docs/hardware.md](docs/hardware.md)**

## 🧮 How it works

$$R_{NTC} = R_{FIXED}\left(\frac{1023}{ADC}-1\right) \qquad
\frac{1}{T} = \frac{1}{T_0} + \frac{1}{B}\ln\!\left(\frac{R_{NTC}}{R_0}\right)$$

with R<sub>FIXED</sub> = R<sub>0</sub> = 10 kΩ, T<sub>0</sub> = 298.15 K and B = 3950 K.
The switching points fall at ADC ≈ **620** (35 °C, ON) and ≈ **589** (32 °C, OFF).

➡️ Derivations, transistor saturation check and sensor comparison: **[docs/theory-and-calculations.md](docs/theory-and-calculations.md)**

## 🚀 Getting started

### 1. Flash the firmware

1. Wire the circuit as shown in [docs/hardware.md](docs/hardware.md).
2. Open [`firmware/thermistor_cooling/thermistor_cooling.ino`](firmware/thermistor_cooling/thermistor_cooling.ino) in the Arduino IDE.
3. Select **Board → Arduino UNO** and your port, then click **Upload**.
4. *(Optional)* Open the Serial Monitor at **9600 baud** to see lines like `24.43,0`, then **close it** before you start the dashboard.

### 2. Run the THERMOCOOL dashboard

Requires Python 3.9+ with Tkinter (included with the python.org installers).

```bash
git clone https://github.com/senapathiyaswanth/thermistor-auto-cooling-system.git
cd thermistor-auto-cooling-system/dashboard
pip install -r requirements.txt

python thermocool.py --list-ports          # find your Arduino's port
python thermocool.py --port COM7           # Windows
python thermocool.py --port /dev/ttyACM0   # Linux / macOS
python thermocool.py --demo                # no hardware: simulated data
python thermocool.py --port COM7 --log readings.csv   # also save readings to CSV
```

<div align="center"><img src="media/images/thermocool-dashboard-demo.png" width="80%" alt="THERMOCOOL dashboard running in demo mode"/></div>

### 3. Run the tests

```bash
pip install pytest
pytest
```

## 📈 Results

| Live temperature | Fan | Serial line | Condition |
|------------------|-----|-------------|-----------|
| 24.43 °C | STOPPED | `24.43,0` | Cooled to room temperature |
| 53.34 °C | RUNNING | `53.34,1` | Heat applied after idle |
| 48.97 °C | RUNNING | `48.97,1` | Repeated heating and cooling |
| 54.67 °C | RUNNING | `54.67,1` | Live demo, three heating cycles |
| 80.09 °C | RUNNING | `80.09,1` | High-temperature test |
| 87.72 °C | RUNNING | `87.72,1` | Sustained heating test |

All five readings checked by hand matched the Beta-equation calculation to **two decimal places**, and every
observed fan state matched the 35 °C / 32 °C logic.

➡️ Screenshots, observations and the full verification table: **[docs/results.md](docs/results.md)**

## 📁 Repository structure

```
thermistor-auto-cooling-system/
├── firmware/
│   └── thermistor_cooling/
│       └── thermistor_cooling.ino   # Arduino UNO sketch: sensing, control, serial output
├── dashboard/
│   ├── thermocool.py                # THERMOCOOL real-time dashboard (Tkinter + pySerial)
│   ├── thermistor_math.py           # shared conversion and hysteresis logic
│   └── requirements.txt
├── tests/
│   └── test_thermistor_math.py      # checks against the recorded hardware readings
├── docs/
│   ├── hardware.md                  # BOM, pin map, schematics, prototype photos
│   ├── theory-and-calculations.md   # equations, transistor check, sensor comparison
│   ├── communication-protocol.md    # signal flow, serial format
│   ├── calibration.md               # calibration steps and troubleshooting
│   └── results.md                   # test outputs and verification
├── media/
│   ├── images/                      # prototype photos, circuit sheet, dashboard captures
│   └── video/demo.mp4
├── LICENSE
└── README.md
```

## ⚠️ Limitations

- ON/OFF only: the fan runs at full speed or not at all.
- The BC547 is rated for 100 mA, so it can only drive small fans; the fan also shares the USB 5 V supply.
- Accuracy depends on the Beta value, the resistor tolerance and the 5 V reference.
- The thresholds are set in code, and a single sensor measures only its own location.

## 🔭 Future enhancements

- [ ] PWM speed control on D9, proportional to temperature
- [ ] A potentiometer or keypad to adjust the thresholds without re-flashing
- [ ] A 1N4007 flyback diode across the fan
- [ ] A logic-level MOSFET and a separate 12 V supply for larger fans (e.g. go-kart BLDC motor cooling)
- [ ] An LCD or OLED display for standalone use
- [ ] Multi-zone cooling with several thermistors and fans
- [ ] ESP32 Wi-Fi or Bluetooth for remote monitoring on a phone

**Applications:** EV battery packs, go-kart motor controllers, CPU and PSU cooling, inverters and chargers,
server racks and electrical panels, 3D printers, greenhouses and poultry sheds.

## 👥 Team

| Name | Role |
|------|------|
| **Senapathi Yaswanth** | Team member |
| **P. V. Raghavesh** | Team member |
| **C. Santosh Kumar** | Team member |

**Guide:** Ms. T. Praveena Gopinath, Associate Professor, Dept. of Mechatronics Engineering
**Head of Department:** Dr. T. Muthuramalingam

## 🙏 Acknowledgements

Thanks to the Department of Mechatronics Engineering, SRM Institute of Science and Technology, for the facilities and support.

## 📚 References

1. J. Fraden, *Handbook of Modern Sensors*, 5th ed., Springer, 2016.
2. J. S. Steinhart and S. R. Hart, "Calibration curves for thermistors," *Deep-Sea Research*, vol. 15, no. 4, pp. 497–503, 1968.
3. P. Horowitz and W. Hill, *The Art of Electronics*, 3rd ed., Cambridge University Press, 2015.
4. M. Margolis, B. Jepson and N. R. Weldin, *Arduino Cookbook*, 3rd ed., O'Reilly, 2020.
5. [ATmega328P datasheet](https://www.microchip.com/en-us/product/ATmega328P), Microchip Technology.
6. [Arduino UNO R3 documentation](https://docs.arduino.cc/hardware/uno-rev3/) and [language reference](https://docs.arduino.cc/language-reference/).
7. onsemi, *BC546/BC547/BC548 NPN amplifier transistors* datasheet.
8. [pySerial documentation](https://pyserial.readthedocs.io/) · [Python 3 documentation](https://docs.python.org/3/).

## 📄 License

Released under the [MIT License](LICENSE).
