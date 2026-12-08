# Communication flow and protocol

```mermaid
flowchart LR
    A[NTC thermistor<br/>10k divider] -->|analog 0-5 V| B[Arduino UNO<br/>10-bit ADC on A0]
    B -->|Beta equation +<br/>hysteresis| C{T ≥ 35 °C?<br/>T ≤ 32 °C?}
    C -->|D9 HIGH / LOW| D[BC547 NPN<br/>low-side switch]
    D --> E[5 V DC fan]
    B -->|USB serial 9600 8N1<br/>temperature,fanState| F[THERMOCOOL<br/>dashboard]
```

![Communication flow](../media/images/communication-flow.jpg)

## Signals and protocols

| Signal / protocol | Between | Type | Details |
|-------------------|---------|------|---------|
| Analog voltage | NTC divider → A0 | Analog | 0–5 V; rises as temperature rises |
| ADC conversion | Inside the ATmega328P | 10-bit A/D | 0–1023 counts, 5 V reference; `analogRead()` |
| GPIO output | D9 → BC547 base | Digital, 5 V TTL | HIGH = fan ON, LOW = fan OFF; `digitalWrite()` |
| Transistor switching | BC547 → fan | Low-side current switch | Small base current through 1 kΩ controls the fan current |
| UART serial | ATmega328P ↔ USB-serial chip | Asynchronous serial | 9600 baud, 8 data bits, no parity, 1 stop bit (8N1) |
| USB | Arduino ↔ computer | USB virtual COM port | Appears as e.g. `COM7`; also supplies 5 V power |
| Data format | Arduino → dashboard | ASCII CSV, one line per second | `temperature,fanState`, e.g. `80.09,1` |
| pySerial | Dashboard | Python serial library | Opens the port at 9600 baud and reads each line |
| Program upload | Arduino IDE → board | STK500 via bootloader over USB | Used only to load the sketch |

## Line format

```
<temperature °C, 2 decimals>,<fan state 0|1>\r\n
```

| Example | Meaning |
|---------|---------|
| `24.43,0` | 24.43 °C, fan OFF |
| `53.34,1` | 53.34 °C, fan ON |

If the ADC reads exactly 0 or 1023 (an open or shorted sensor), the firmware forces the fan OFF and
sends nothing for that cycle. When no line arrives for 3 s, the dashboard shows **NO DATA**.

> Only one program can open a serial port at a time. Close the Arduino Serial Monitor before you start the dashboard.
