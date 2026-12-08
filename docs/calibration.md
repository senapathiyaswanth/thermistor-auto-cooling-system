# Calibration and troubleshooting

## Calibration

1. Before you power up, check the 5V, GND, A0, D9 and transistor connections.
2. Confirm the BC547 pin order (C, B, E) from its datasheet before you insert it.
3. Place the thermistor next to a reference thermometer at room temperature and compare the readings.
4. Warm the thermistor gently (hold it, or use warm air) and compare the readings at several temperatures.
5. If the error is consistent, adjust `BETA` or `R_NOMINAL` in the firmware, using the NTC datasheet
   or your measured reference points. Change `dashboard/thermistor_math.py` to match.
6. Check that the fan starts at about 35 °C and stops at about 32 °C as it cools.

To change the thresholds, edit `TEMP_ON` / `TEMP_OFF` in both the firmware and `thermistor_math.py`,
then upload the sketch again.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| Temperature reads far too low or high | NTC and 10 kΩ swapped in the divider | NTC goes on the upper arm (5V → A0), resistor on the lower arm (A0 → GND) |
| Temperature falls as you heat the sensor | Same as above | Swap the two divider parts |
| No serial lines and the fan is OFF | ADC is 0 or 1023: open or shorted sensor | Check the thermistor leads and the A0 wire |
| Fan never turns on | BC547 inserted the wrong way round, or the fan's black wire is not on the collector | Check C–B–E; the fan's − wire goes to the collector |
| Fan always on | Collector shorted to the emitter, or D9 stuck HIGH | Check the transistor and the wiring |
| Dashboard: `could not open port` | Serial Monitor is still open, or the port name is wrong | Close the Serial Monitor; run `python thermocool.py --list-ports` |
| Arduino resets when the fan starts | The fan draws too much current from USB 5 V | Use a smaller fan, or a separate supply with a common ground |
