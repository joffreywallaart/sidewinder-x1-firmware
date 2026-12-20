#!/usr/bin/env python3
"""Assemble the Touchscreen SD-card contents for this Sidewinder X1.

Takes BIGTREETECH-TouchScreenFirmware V28 (release Vx.x.28) files:
  - MKS_TFT28_V4.0.28.x.bin  (MKS TFT28 V4.0 / "TFT Controller V1.0", STM32F107;
    filament runout on PB1, which is where the X1's runout sensor is wired.
    Do NOT use MKS_TFT28_NEW_GENIUS: it swaps the pins and drives PB1 as the
    power-supply output, fighting the runout sensor.)
  - config.ini template
and a Touchscreen theme (icons + fonts):
  - amono (default): firmware/tft/theme-amono/TFT28, made by make_tft_theme.py,
    plus the matching THEME_COLOURS in config.ini
  - unified: BTT's stock "THEME_Unified Menu Material theme/TFT28" with the
    stock colours (the rollback)
and writes <out>/MKSTFT28.bin, <out>/config.ini, <out>/TFT28/.

Every config edit must match exactly one line, so a changed template fails loudly.

Usage: make_tft_sdcard.py <btt_sdcard_root_dir> <out_dir> [amono|unified]
"""
import re
import shutil
import sys
from pathlib import Path

CONFIG_EDITS = [
    # Must match Marlin BAUDRATE 250000 (P1 code 8 = 250000)
    (r'^serial_port:.*$', 'serial_port:P1:8 P2:0 P3:0 P4:0'),
    # Machine travel, same as Marlin X/Y/Z MIN_POS / MAX_POS
    (r'^size_min:.*$', 'size_min:X-2 Y-5 Z0'),
    (r'^size_max:.*$', 'size_max:X300 Y310 Z400'),
    # Load the saved mesh after homing; probe is used for Z homing
    (r'^auto_load_leveling:.*$', 'auto_load_leveling:1'),
    (r'^probing_z_offset:.*$', 'probing_z_offset:0'),
    # Belt-linked Z leadscrews: never offer G34
    (r'^z_steppers_alignment:.*$', 'z_steppers_alignment:0'),
    # Marlin has ADVANCED_PAUSE_FEATURE, so use its real M600
    (r'^emulated_m600:.*$', 'emulated_m600:0'),
    # Runout sensor on the Touchscreen (PB1); polarity from digant73's X1 config
    (r'^fil_runout:.*$', 'fil_runout:1'),
    (r'^fil_runout_inverted:.*$', 'fil_runout_inverted:0'),
    (r'^fil_runout_nc:.*$', 'fil_runout_nc:1'),
    (r'^fil_runout_noise_threshold:.*$', 'fil_runout_noise_threshold:200'),
    # Bed capped like Marlin (BED_MAXTEMP 95 - BED_OVERSHOOT 10) for the magnetic build plate
    (r'^(max_temp:.*\bBED:)\d+', r'\g<1>85'),  # only the BED value; hotend/chamber stay stock
    (r'^preheat_temp_3:.*$', 'preheat_temp_3:T230 B80'),  # ABS (stock B90)
    (r'^preheat_temp_6:.*$', 'preheat_temp_6:T250 B80'),  # NYLON (stock B90)
    # Nothing is wired to the PS_ON pin (PB0) on the X1
    (r'^ps_auto_shutdown:.*$', 'ps_auto_shutdown:0'),
]

# A-mono colours for every colour key in Touch Mode Colors and Marlin Mode.
# Values must match SCREEN_BG / ACCENT in make_tft_theme.py,
# so icon corners blend into the background (both go through RGB565 the same way).
THEME_COLOURS = [
    (r'^title_background_color:.*$', 'title_background_color:0x121417'),  # screen background
    (r'^menu_background_color:.*$', 'menu_background_color:0x121417'),
    (r'^menu_font_color:.*$', 'menu_font_color:0'),                        # WHITE
    (r'^reminder_font_color:.*$', 'reminder_font_color:0xFF8A3D'),          # Accent
    (r'^status_font_color:.*$', 'status_font_color:0x9AA3AE'),              # muted grey, like the labels
    (r'^status_xyz_bg_color:.*$', 'status_xyz_bg_color:0x121417'),          # position bar = background
    # list views (firmware-drawn buttons): dark grey so the buttons stay visible
    (r'^list_border_color:.*$', 'list_border_color:0x30353C'),
    (r'^list_button_bg_color:.*$', 'list_button_bg_color:0x23272D'),
    # mesh_min_color (YELLOW) / mesh_max_color (RED) stay stock: they are a data
    # scale in the Mesh Editor, not theme colours, and both read well on dark.
    # terminal_color_scheme stays 0 (Material Dark).
    (r'^marlin_background_color:.*$', 'marlin_background_color:0x121417'),
    (r'^marlin_font_color:.*$', 'marlin_font_color:0'),                    # WHITE
]

AMONO = Path(__file__).resolve().parent.parent / 'tft' / 'theme-amono' / 'TFT28'
# theme name -> (folder, given the BTT root; config.ini colour edits)
THEMES = {
    'amono': (lambda src: AMONO, THEME_COLOURS),
    'unified': (lambda src: src / 'THEME_Unified Menu Material theme' / 'TFT28', []),
}


def build_sdcard(src, out, theme='amono'):
    src, out = Path(src), Path(out)
    folder, colours = THEMES[theme]
    theme_dir = folder(src)
    if not (theme_dir / 'bmp').is_dir():
        sys.exit(f'theme folder {theme_dir} missing (run make_tft_theme.py first)')
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    shutil.copyfile(src / 'MKS_TFT28_V4.0.28.x.bin', out / 'MKSTFT28.bin')
    shutil.copytree(theme_dir, out / 'TFT28')

    lines = (src / 'config.ini').read_text().split('\n')
    for pattern, repl in CONFIG_EDITS + colours:
        rx = re.compile(pattern)
        hits = [i for i, l in enumerate(lines) if rx.match(l)]
        if len(hits) != 1:
            sys.exit(f'config.ini: {pattern!r} matched {len(hits)} lines, expected 1')
        lines[hits[0]] = rx.sub(repl, lines[hits[0]], count=1)
    (out / 'config.ini').write_text('\n'.join(lines))


def main():
    if len(sys.argv) not in (3, 4) or (len(sys.argv) == 4 and sys.argv[3] not in THEMES):
        sys.exit(__doc__)
    theme = sys.argv[3] if len(sys.argv) == 4 else 'amono'
    build_sdcard(sys.argv[1], sys.argv[2], theme)
    print(f'Wrote Touchscreen SD-card files ({theme} theme) to {sys.argv[2]}')


if __name__ == '__main__':
    main()
