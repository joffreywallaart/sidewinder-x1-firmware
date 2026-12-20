# Calibration values of the reference printer

These are the values measured on the printer this firmware was made for
(December 2026), after flashing Marlin 2.1.2.10. They are the defaults in the
ready-built hex, so `M502` + `M500` restores them.

**They are a reference, not values to copy.** Probe offsets depend on the mount,
E-steps on the extruder gear, PID on the heater and thermistor. Measure your own;
see [After flashing: calibrate your printer](../README.md#after-flashing-calibrate-your-printer).

| Setting | Value | How it was measured |
|---|---|---|
| Probe X/Y offset | `M851 X28 Y-33.5` | Pen dot on taped paper; nozzle over the dot at X156 Y161, probe pin over the dot at X128 Y194.5 |
| Z-offset | `M851 Z-1.8` | Probe mounted with the stowed pin 2.5 mm above the nozzle tip (set with a printed 2.5 mm spacer). Paper test in the bed centre, nozzle 210 °C, bed 60 °C after a 3-minute soak, mesh off: paper drag at −1.7, minus 0.1 mm for the paper. Confirmed with `gcode/first_layer_test.gcode` |
| Hotend PID (210 °C) | `M301 P12.51 I0.97 D40.47` | `M303 E0 S210 C8 U1` |
| Bed PID (60 °C) | `M304 P27.53 I3.20 D157.88` | `M303 E-1 S60 C8 U1` |
| Extruder steps | `M92 E406` (stock 445) | Metal extruder lever and gear. 100 mm requested at 1.7 mm/s, 210 °C: 109.6 mm fed at 445; 100.0 mm at 406 |
| Bed mesh | 5×5 bilinear, range 0.25 mm (−0.083 … +0.170) | `G28` + `G29`, bed at 60 °C after a 3-minute soak |
| Probe repeatability | σ 0.013 mm, range 0.030 mm | `M48 P10 X150 Y155` |
| Filament runout | Touchscreen pauses and shows a warning | `gcode/runout_test.gcode` with the `MKS_TFT28_V4.0` V28 screen build |

## Notes

- **Probe mount:** tighten it gently. Overtightening once let the probe slide down
  and knock a print off the plate. After any change to the mount, redo the Z-offset.
- **Bed temperature:** the bed sensor sits under the glass and magnetic PEI sheet, so
  the plate surface runs 5–10 °C below the setpoint and lags behind it. That's why
  the start G-code waits 3 minutes after the bed is at temperature, and why PLA
  needs a 70 °C setpoint on this plate.
- The two Z leadscrews are linked by a belt, so `G34` (Z auto-align) must not be used.
- Test and use the probe only with the printer upright; on its side the pin slides
  back and causes false triggers.
- The filament runout sensor is wired to the touchscreen (PB1), not the mainboard.
  Use the `MKS_TFT28_V4.0` screen build; `MKS_TFT28_NEW_GENIUS` swaps PB0/PB1 and
  drives PB1 as a power-supply output, so runout never triggers.
