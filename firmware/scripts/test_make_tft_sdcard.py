#!/usr/bin/env python3
"""Tests for make_tft_sdcard.py theme selection and theme colours.

Run: python3 -I firmware/scripts/test_make_tft_sdcard.py
(needs the BIGTREETECH V28 files in firmware/vendor/BTT-TFT and a generated
firmware/tft/theme-amono/TFT28)
"""
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_tft_sdcard  # noqa: E402

REPO = HERE.parent.parent
BTT = REPO / 'firmware/vendor/BTT-TFT/Copy to SD Card root directory to update'
AMONO = REPO / 'firmware/tft/theme-amono/TFT28'
UNIFIED = BTT / 'THEME_Unified Menu Material theme/TFT28'


def config(out):
    return dict(l.split(':', 1) for l in (out / 'config.ini').read_text().split('\n')
                if l and not l.startswith('#') and ':' in l)


class SdCard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name) / 'sd'

    def tearDown(self):
        self.tmp.cleanup()

    def test_default_is_amono_theme_with_its_colours(self):
        make_tft_sdcard.build_sdcard(BTT, self.out)
        self.assertEqual((self.out / 'TFT28/bmp/heat.bmp').read_bytes(),
                         (AMONO / 'bmp/heat.bmp').read_bytes())
        c = config(self.out)
        self.assertEqual(c['title_background_color'], '0x121417')
        self.assertEqual(c['menu_background_color'], '0x121417')
        self.assertEqual(c['reminder_font_color'], '0xFF8A3D')
        self.assertEqual(c['status_xyz_bg_color'], '0x121417')  # position bar = background
        self.assertEqual(c['list_border_color'], '0x30353C')
        self.assertEqual(c['list_button_bg_color'], '0x23272D')
        self.assertEqual(c['serial_port'], 'P1:8 P2:0 P3:0 P4:0')  # machine edits still applied

    def test_bed_limited_to_marlin_max_target_in_every_theme(self):
        # Marlin BED_MAXTEMP 95 - BED_OVERSHOOT 10 = 85 (magnetic build plate)
        for theme in make_tft_sdcard.THEMES:
            with self.subTest(theme=theme):
                make_tft_sdcard.build_sdcard(BTT, self.out, theme)
                c = config(self.out)
                self.assertIn('BED:85 ', c['max_temp'])
                beds = [int(v.split('B')[1]) for k, v in c.items()
                        if k.startswith('preheat_temp_')]
                self.assertEqual(len(beds), 6)
                self.assertLessEqual(max(beds), 80)

    def test_unified_rollback_uses_stock_icons_and_colours(self):
        make_tft_sdcard.build_sdcard(BTT, self.out, theme='unified')
        self.assertEqual((self.out / 'TFT28/bmp/heat.bmp').read_bytes(),
                         (UNIFIED / 'bmp/heat.bmp').read_bytes())
        c = config(self.out)
        self.assertEqual(c['menu_background_color'], '1')
        self.assertEqual(c['status_xyz_bg_color'], '15')
        self.assertEqual(c['serial_port'], 'P1:8 P2:0 P3:0 P4:0')


if __name__ == '__main__':
    unittest.main()
