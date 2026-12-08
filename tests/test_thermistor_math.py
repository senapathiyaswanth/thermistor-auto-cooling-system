"""Verify the conversion chain against the readings recorded in the project report."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))

import thermistor_math as tm  # noqa: E402

# (ADC count, dashboard temperature degC, expected fan state) - report section 4.4
REPORT_READINGS = [
    (505, 24.43, False),
    (745, 48.97, True),
    (777, 53.34, True),
    (908, 80.09, True),
    (930, 87.72, True),
]


@pytest.mark.parametrize("adc, shown_c, _", REPORT_READINGS)
def test_adc_to_celsius_matches_dashboard(adc, shown_c, _):
    assert round(tm.adc_to_celsius(adc), 2) == pytest.approx(shown_c, abs=0.01)


@pytest.mark.parametrize("adc, shown_c, fan_on", REPORT_READINGS)
def test_fan_state_matches_observation(adc, shown_c, fan_on):
    # Coming from either state, these readings are outside the hysteresis band.
    for previous in (False, True):
        assert tm.next_fan_state(tm.adc_to_celsius(adc), previous) is fan_on


def test_divider_midpoint_at_25c():
    assert tm.adc_to_resistance(512) == pytest.approx(10_000, rel=0.01)
    assert tm.adc_to_celsius(512) == pytest.approx(25.0, abs=0.1)


def test_switching_point_adc_counts():
    assert round(tm.celsius_to_adc(tm.TEMP_ON)) == 620
    assert round(tm.celsius_to_adc(tm.TEMP_OFF)) == 589


def test_round_trip():
    for temp in (0.0, 25.0, 35.0, 60.0, 90.0):
        assert tm.adc_to_celsius(tm.celsius_to_adc(temp)) == pytest.approx(temp, abs=1e-6)


def test_hysteresis_band_keeps_previous_state():
    assert tm.next_fan_state(33.5, True) is True
    assert tm.next_fan_state(33.5, False) is False
    assert tm.next_fan_state(35.0, False) is True
    assert tm.next_fan_state(32.0, True) is False


@pytest.mark.parametrize("adc", [0, 1023])
def test_sensor_fault_is_rejected(adc):
    with pytest.raises(ValueError):
        tm.adc_to_resistance(adc)


@pytest.mark.parametrize(
    "line, expected",
    [
        ("80.09,1\r\n", (80.09, True)),
        ("24.43,0", (24.43, False)),
        ("garbage", None),
        ("12.3,2", None),
        ("abc,1", None),
        ("", None),
    ],
)
def test_parse_line(line, expected):
    assert tm.parse_line(line) == expected
