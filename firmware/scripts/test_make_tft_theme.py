#!/usr/bin/env python3
"""Tests for make_tft_theme.py: generate the theme once, then check it against
the stock Unified theme and the firmware's drawing positions (TFT_320X240.h,
StatusScreen.c, PrintingMenu.c).

Needs a Python venv with cairosvg and Pillow, and an MDI download (@mdi/svg 7.4.47):
  MDI_ICONS=/tmp/mdi-dl/package/svg \
    path/to/venv/bin/python -I firmware/scripts/test_make_tft_theme.py
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_tft_theme  # noqa: E402

from PIL import Image  # noqa: E402

REPO = HERE.parent.parent
STOCK = (REPO / 'firmware/vendor/BTT-TFT/Copy to SD Card root directory to update'
         / 'THEME_Unified Menu Material theme/TFT28')
ICONS = Path(os.environ.get('MDI_ICONS', '/tmp/mdi-dl/package/svg'))

BG = (0x12, 0x14, 0x17)      # menu_background_color in make_tft_sdcard.THEME_COLOURS
ORANGE = (0xFF, 0x8A, 0x3D)


def lum(c):
    return (c[0] * 299 + c[1] * 587 + c[2] * 114) // 1000


def is_orange(c):
    return c[0] > 200 and 100 < c[1] < 170 and c[2] < 110


class GeneratedTheme(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / 'TFT28'
        make_tft_theme.build_theme(STOCK, ICONS, cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def img(self, name):
        return Image.open(self.out / 'bmp' / f'{name}.bmp')

    def test_same_bmp_names_as_stock(self):
        stock = sorted(p.name for p in (STOCK / 'bmp').glob('*.bmp'))
        ours = sorted(p.name for p in (self.out / 'bmp').glob('*.bmp'))
        self.assertEqual(len(stock), 143)  # 141 icons + logo + logo_portrait
        self.assertEqual(ours, stock)

    def test_dimensions_and_format_match_stock(self):
        for p in (STOCK / 'bmp').glob('*.bmp'):
            ours = self.out / 'bmp' / p.name
            with Image.open(p) as s, Image.open(ours) as o:
                self.assertEqual(o.size, s.size, p.name)
            raw = ours.read_bytes()
            self.assertEqual(raw[:2], b'BM', p.name)
            self.assertEqual(int.from_bytes(raw[10:14], 'little'), 54, p.name)  # pixel offset
            self.assertEqual(int.from_bytes(raw[28:30], 'little'), 24, p.name)  # bpp
            self.assertEqual(int.from_bytes(raw[30:34], 'little'), 0, p.name)   # BI_RGB

    def test_stock_fonts_are_copied(self):
        for p in (STOCK / 'font').iterdir():
            self.assertEqual((self.out / 'font' / p.name).read_bytes(), p.read_bytes())

    def test_tile_corners_are_menu_background(self):
        for name in ('home', 'heat', 'status_bed', 'printing_fan', 'infobox', 'back'):
            im = self.img(name).convert('RGB')
            self.assertEqual(im.getpixel((0, 0)), BG, name)
            self.assertEqual(im.getpixel((im.width - 1, 0)), BG, name)

    def test_no_tile_behind_glyphs(self):
        # former tile area outside the glyph is plain screen background
        for name in ('home', 'heat', 'back', 'settings'):
            im = self.img(name).convert('RGB')
            for xy in ((6, 35), (63, 35), (35, 5), (35, 64)):
                self.assertEqual(im.getpixel(xy), BG, (name, xy))
        for name in ('status_nozzle', 'status_fan'):
            im = self.img(name).convert('RGB')
            self.assertEqual(im.getpixel((62, 35)), BG, name)   # between title and value pill
        for name in ('printing_bed', 'printing_fan', 'infobox'):
            im = self.img(name).convert('RGB')
            self.assertEqual(im.getpixel((im.width // 2, 10)), BG, name)

    def test_status_tiles_have_light_value_strip_under_black_values(self):
        # values are drawn BLACK, centred at y=55 (SS_ICON_VAL_Y0), 16 px font
        for name in ('status_nozzle', 'status_bed', 'status_fan',
                     'status_speed', 'status_flow', 'status_chamber'):
            im = self.img(name).convert('RGB')
            for x in (12, 35, 58):
                for y in (48, 55, 62):
                    self.assertGreater(lum(im.getpixel((x, y))), 170, (name, x, y))
            # white title "T0"/"Bed"/"F0 " is right-aligned at x=66, y=5..21
            self.assertLess(lum(im.getpixel((50, 12))), 60, name)

    def test_infobox_body_is_white_and_top_dark(self):
        # firmware fills x 2..148, y 45..66 with WHITE and writes black text
        im = self.img('infobox').convert('RGB')
        self.assertEqual(im.getpixel((75, 55)), (255, 255, 255))
        self.assertEqual(im.getpixel((3, 65)), (255, 255, 255))
        self.assertLess(lum(im.getpixel((75, 20))), 60)  # white title area

    def test_printing_tiles_keep_text_area_dark(self):
        # title and value are drawn in menu_font_color (white) from x=37
        for name in ('printing_bed', 'printing_nozzle', 'printing_timer',
                     'printing_zlayer', 'printing_fan', 'printing_speed', 'printing_flow'):
            im = self.img(name).convert('RGB')
            for x in range(38, im.width - 4, 6):
                for y in (8, 18, 26):
                    self.assertLess(lum(im.getpixel((x, y))), 60, (name, x, y))

    def test_accent_rule(self):
        def has_orange(name):
            im = self.img(name).convert('RGB')
            return any(is_orange(c) for _, c in im.getcolors(1 << 16))
        for name in ('heat', 'preheat', 'nozzle', 'bed', 'extrude', 'load',
                     'unload', 'status_nozzle', 'status_bed', 'stop', 'global_nozzle'):
            self.assertTrue(has_orange(name), name)
        for name in ('home', 'move', 'settings', 'fan', 'back', 'print',
                     'leveling', 'status_fan', 'printing_speed', 'pause',
                     'nozzle_up', 'nozzle_down'):  # Z moves, not heat
            self.assertFalse(has_orange(name), name)

    def test_cooldown_is_blue_not_orange(self):
        colours = [c for _, c in self.img('cooldown').convert('RGB').getcolors(1 << 16)]
        self.assertTrue(any(c[2] > 200 and c[0] < 140 and c[2] - c[0] > 100 for c in colours))
        self.assertFalse(any(is_orange(c) for c in colours))

    def test_logos_have_dark_background(self):
        for name in ('logo', 'logo_portrait'):
            im = self.img(name).convert('RGB')
            self.assertEqual(im.getpixel((0, 0)), BG, name)


if __name__ == '__main__':
    unittest.main()
