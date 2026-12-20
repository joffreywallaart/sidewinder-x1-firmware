#!/usr/bin/env python3
"""Generate the Marlin config for this Sidewinder X1 from the official example.

Starts from MarlinFirmware/Configurations (release-2.1.2.10)
config/examples/Artillery/Sidewinder X1/V1 and applies the changes below.
Every edit must match exactly once (or the Nth occurrence, when given),
so a changed upstream file fails loudly instead of silently.

Usage: make_config.py <stock_example_dir> <output_dir>
"""
import re
import sys
from pathlib import Path

# (pattern, replacement, occurrence) — occurrence is 1-based; None = must be unique
CONFIGURATION_H = [
    # Identity
    (r'^#define STRING_CONFIG_H_AUTHOR .*$',
     '#define STRING_CONFIG_H_AUTHOR "(Sidewinder X1, Waggster BLTouch)" // Who made the changes.', None),

    # Probe: BLTouch clone wired per the Waggster mod (signal D19 = Z+ header, servo D11 = SERVO0 default)
    (r'^//#define BLTOUCH$', '#define BLTOUCH', None),
    (r'^#define Z_MIN_PROBE_USES_Z_MIN_ENDSTOP_PIN', '//#define Z_MIN_PROBE_USES_Z_MIN_ENDSTOP_PIN', None),
    (r'^//#define Z_MIN_PROBE_PIN -1', '#define Z_MIN_PROBE_PIN 19 // Waggster mod: probe signal on Z+ (D19)', None),
    (r'^//#define USE_PROBE_FOR_Z_HOMING', '#define USE_PROBE_FOR_Z_HOMING', None),
    # Measured on this machine (see docs/calibration.md)
    (r'^#define NOZZLE_TO_PROBE_OFFSET \{ 10, 10, 0 \}',
     '#define NOZZLE_TO_PROBE_OFFSET { 28, -33.5, -1.8 } // Measured: pen-dot method; Z from paper test minus paper thickness (after probe remount), confirmed by first-layer test', None),

    # Calibrated values (see docs/calibration.md)
    (r'^#define DEFAULT_AXIS_STEPS_PER_UNIT   \{ 80, 80, 400, 445 \}',
     '#define DEFAULT_AXIS_STEPS_PER_UNIT   { 80, 80, 400, 406 } // E measured with the metal extruder gear', None),
    (r'^    #define DEFAULT_KP  14\.58', '    #define DEFAULT_KP  12.51 // M303 E0 S210 C8', None),
    (r'^    #define DEFAULT_KI   1\.14', '    #define DEFAULT_KI   0.97', None),
    (r'^    #define DEFAULT_KD  46\.57', '    #define DEFAULT_KD  40.47', None),
    (r'^  #define DEFAULT_BED_KP 244\.21', '  #define DEFAULT_BED_KP 27.53 // M303 E-1 S60 C8', None),
    (r'^  #define DEFAULT_BED_KI 45\.87', '  #define DEFAULT_BED_KI 3.20', None),
    (r'^  #define DEFAULT_BED_KD 325\.08', '  #define DEFAULT_BED_KD 157.88', None),
    (r'^//#define Z_MIN_PROBE_REPEATABILITY_TEST', '#define Z_MIN_PROBE_REPEATABILITY_TEST', None),

    # Magnetic build plate: Marlin refuses bed targets above BED_MAXTEMP - BED_OVERSHOOT (10) = 85 °C
    (r'^#define BED_MAXTEMP      150', '#define BED_MAXTEMP      95 // Magnetic build plate: max bed target 85 °C', None),

    # Allow going below Z0 while dialling in the Z-offset
    (r'^  #define MIN_SOFTWARE_ENDSTOP_Z', '  //#define MIN_SOFTWARE_ENDSTOP_Z', None),

    # Bed levelling: bilinear 5x5, restored after homing
    (r'^//#define AUTO_BED_LEVELING_BILINEAR', '#define AUTO_BED_LEVELING_BILINEAR', None),
    (r'^//#define RESTORE_LEVELING_AFTER_G28', '#define RESTORE_LEVELING_AFTER_G28', None),
    (r'^  #define GRID_MAX_POINTS_X 3$', '  #define GRID_MAX_POINTS_X 5', 1),  # first one = bilinear section
    (r'^//#define Z_SAFE_HOMING', '#define Z_SAFE_HOMING', None),

    # Pause / park support
    (r'^//#define NOZZLE_PARK_FEATURE', '#define NOZZLE_PARK_FEATURE', None),

    # The Waggster mod repurposes the print head LED wiring: no RGB LED
    (r'^#define RGB_LED$', '//#define RGB_LED // Waggster mod: LED wiring carries the probe', None),
    (r'^  #define PRINTER_EVENT_LEDS', '  //#define PRINTER_EVENT_LEDS', None),
]

CONFIGURATION_ADV_H = [
    # Required/recommended by BIGTREETECH TouchScreenFirmware
    (r'^//#define EMERGENCY_PARSER', '#define EMERGENCY_PARSER', None),
    (r'^//#define ADVANCED_OK', '#define ADVANCED_OK', None),
    (r'^//#define SERIAL_FLOAT_PRECISION 4', '#define SERIAL_FLOAT_PRECISION 4', None),
    (r'^//#define AUTO_REPORT_POSITION', '#define AUTO_REPORT_POSITION', None),
    (r'^  //#define M115_GEOMETRY_REPORT', '  #define M115_GEOMETRY_REPORT', None),
    (r'^//#define M114_DETAIL', '#define M114_DETAIL', None),
    (r'^//#define REPORT_FAN_CHANGE', '#define REPORT_FAN_CHANGE', None),
    (r'^//#define HOST_ACTION_COMMANDS', '#define HOST_ACTION_COMMANDS', None),
    (r'^  //#define HOST_PROMPT_SUPPORT', '  #define HOST_PROMPT_SUPPORT', None),

    # M600 filament change / M701-M702 load-unload; resume prompt shown on the Touchscreen
    (r'^//#define ADVANCED_PAUSE_FEATURE', '#define ADVANCED_PAUSE_FEATURE', None),
    (r'^  //#define PARK_HEAD_ON_PAUSE', '  #define PARK_HEAD_ON_PAUSE', None),
    (r'^  //#define FILAMENT_LOAD_UNLOAD_GCODES', '  #define FILAMENT_LOAD_UNLOAD_GCODES', None),

    # Babystepping Z also changes the probe Z-offset (M851), so Save/M500 keeps it
    (r'^  //#define BABYSTEP_ZPROBE_OFFSET', '  #define BABYSTEP_ZPROBE_OFFSET', None),

    # Z_STEPPER_AUTO_ALIGN (G34) deliberately left OFF: the two Z leadscrews are
    # linked by a belt, so driving them independently would fight the belt.
]


def apply(text, edits, name):
    lines = text.split('\n')
    for pattern, repl, occurrence in edits:
        rx = re.compile(pattern)
        hits = [i for i, l in enumerate(lines) if rx.search(l)]
        if occurrence is None:
            if len(hits) != 1:
                sys.exit(f'{name}: pattern {pattern!r} matched {len(hits)} lines, expected 1')
            idx = hits[0]
        else:
            if len(hits) < occurrence:
                sys.exit(f'{name}: pattern {pattern!r} has only {len(hits)} matches')
            idx = hits[occurrence - 1]
        lines[idx] = rx.sub(repl, lines[idx])
    return '\n'.join(lines)


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for fname, edits in (('Configuration.h', CONFIGURATION_H),
                         ('Configuration_adv.h', CONFIGURATION_ADV_H)):
        text = (src / fname).read_text()
        (out / fname).write_text(apply(text, edits, fname))
    bs = src / '_Bootscreen.h'
    if bs.exists():
        (out / '_Bootscreen.h').write_bytes(bs.read_bytes())
    print(f'Wrote config to {out}')


if __name__ == '__main__':
    main()
