"""Thermistor and control math shared by the dashboard, the demo mode and the tests.

The equations mirror the Arduino firmware exactly
(``firmware/thermistor_cooling/thermistor_cooling.ino``).
"""

from __future__ import annotations

import math

VCC = 5.0                 # supply / ADC reference voltage (V)
ADC_MAX = 1023            # 10-bit ADC full scale
R_FIXED = 10_000.0        # fixed divider resistor (ohm)
R_NOMINAL = 10_000.0      # NTC resistance at 25 degC (ohm)
T_NOMINAL_K = 298.15      # 25 degC in kelvin
BETA = 3950.0             # Beta constant of the NTC (K)
KELVIN_OFFSET = 273.15

TEMP_ON = 35.0            # fan turns ON at or above this (degC)
TEMP_OFF = 32.0           # fan turns OFF at or below this (degC)
HYSTERESIS = TEMP_ON - TEMP_OFF


def adc_to_voltage(adc: int) -> float:
    """Voltage at A0 for a given ADC count."""
    return adc * VCC / ADC_MAX


def adc_to_resistance(adc: int) -> float:
    """NTC resistance (ohm) from the ADC count, NTC on the upper arm of the divider."""
    if not 0 < adc < ADC_MAX:
        raise ValueError(f"ADC count {adc} indicates an open or shorted sensor")
    return R_FIXED * (ADC_MAX / adc - 1.0)


def resistance_to_celsius(r_ntc: float) -> float:
    """Beta-parameter equation: 1/T = 1/T0 + (1/B) * ln(R/R0)."""
    inv_t = 1.0 / T_NOMINAL_K + math.log(r_ntc / R_NOMINAL) / BETA
    return 1.0 / inv_t - KELVIN_OFFSET


def adc_to_celsius(adc: int) -> float:
    """Full conversion chain used by the firmware: ADC count -> degC."""
    return resistance_to_celsius(adc_to_resistance(adc))


def celsius_to_adc(temp_c: float) -> float:
    """Inverse conversion: the (fractional) ADC count expected at ``temp_c``."""
    t_k = temp_c + KELVIN_OFFSET
    r_ntc = R_NOMINAL * math.exp(BETA * (1.0 / t_k - 1.0 / T_NOMINAL_K))
    return ADC_MAX * R_FIXED / (R_FIXED + r_ntc)


def next_fan_state(temp_c: float, fan_on: bool) -> bool:
    """ON/OFF control with hysteresis, identical to the firmware."""
    if temp_c >= TEMP_ON:
        return True
    if temp_c <= TEMP_OFF:
        return False
    return fan_on


def parse_line(line: str) -> tuple[float, bool] | None:
    """Parse one serial line ``"<temperature>,<fanState>"``; return None if malformed."""
    parts = line.strip().split(",")
    if len(parts) != 2:
        return None
    try:
        temp = float(parts[0])
        state = int(parts[1])
    except ValueError:
        return None
    if state not in (0, 1):
        return None
    return temp, bool(state)
