# Hardware

## Bill of materials

| # | Component | Qty | Role in the project | Notes |
|---|-----------|:---:|---------------------|-------|
| 1 | Arduino UNO (ATmega328P) | 1 | ADC reading, temperature calculation, fan control, serial output | USB to the computer; uses A0 and D9 |
| 2 | NTC thermistor, 10 kΩ @ 25 °C, β = 3950 | 1 | Temperature sensor | Upper arm of the divider, between 5 V and A0 |
| 3 | Resistor, 10 kΩ | 1 | Lower arm of the voltage divider | Between A0 and GND |
| 4 | Resistor, 1 kΩ | 1 | Base current limiting resistor | Between D9 and the BC547 base |
| 5 | BC547 NPN transistor | 1 | Low-side switch for the fan | C → fan (−), E → GND; I<sub>C</sub> max 100 mA |
| 6 | 5 V brushless DC fan, 2-wire | 1 | Cooling element | Red → 5 V, black → BC547 collector |
| 7 | Breadboard and jumper wires | 1 set | Prototyping and power distribution | Check the rails for continuity |

A computer runs the THERMOCOOL dashboard for monitoring.

## Circuit

![Circuit overview](../media/images/circuit-overview.jpg)

> **Note:** this overview sheet was made during an early design iteration that used 40 °C / 37 °C
> thresholds. The wiring is unchanged; the final firmware switches at **35 °C ON / 32 °C OFF**.

### Arduino pin map

| Arduino pin | Connected to | Function |
|-------------|--------------|----------|
| 5V  | NTC thermistor, fan red (+) wire, + rail | Supply for sensor and fan |
| GND | 10 kΩ resistor, BC547 emitter, − rail | Common ground |
| A0  | NTC / 10 kΩ junction (sensor node) | Temperature input |
| D9  | BC547 base through 1 kΩ resistor | Fan ON/OFF control |
| USB | Computer (e.g. COM7) | Program upload, serial data, 5 V power |

### Sensor: NTC voltage divider

```
 5V ──[ NTC 10k ]──┬──[ 10k ]── GND
                   │
                   └──► A0
```

| Part / terminal | Connect to |
|-----------------|------------|
| NTC leg 1 | Arduino 5V |
| NTC leg 2 | Sensor node → Arduino A0 |
| 10 kΩ leg 1 | Sensor node / A0 |
| 10 kΩ leg 2 | Arduino GND |

As the temperature rises, the NTC resistance falls, so the voltage at A0 (and the ADC count) rises.

### Actuator: BC547 low-side fan driver

```
 5V ──(+) FAN (−)──┐
                   C
 D9 ──[ 1k ]──── B   BC547 (NPN)
                   E
                   │
                  GND
```

| Part / terminal | Connect to |
|-----------------|------------|
| Arduino D9 | One end of the 1 kΩ resistor |
| 1 kΩ (other end) | BC547 base (B) |
| BC547 emitter (E) | Arduino GND |
| BC547 collector (C) | Fan black / negative wire |
| Fan red / positive wire | Arduino 5V |

An Arduino pin can safely supply only about 20 mA, which is not enough to run the fan, so the
transistor carries the fan current. With the flat face of the BC547 towards you and the leads pointing
down, the usual pin order is **C – B – E** (left to right). Confirm it from the datasheet of your part.
**Never connect the fan directly to D9.**

## Prototype

| Top view | Side view |
|----------|-----------|
| ![Top view](../media/images/prototype-top-view.jpg) | ![Side view](../media/images/prototype-side-view.jpg) |

## Optional simulation

Before you build it, you can check the wiring and the logic in Tinkercad Circuits or Proteus.
A simulator will not reproduce the exact thermistor curve, the fan current or the thermal response,
so you still need to test the physical circuit.
