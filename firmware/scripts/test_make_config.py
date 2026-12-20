#!/usr/bin/env python3
"""Tests for make_config.py.

Run: python3 -I firmware/scripts/test_make_config.py
(needs the stock example in firmware/vendor/Configurations, see build.sh)
"""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
STOCK = REPO / 'firmware/vendor/Configurations/config/examples/Artillery/Sidewinder X1/V1'


def define(text, name):
    """Value of an active #define, or None if it is commented out or missing."""
    m = re.search(rf'^\s*#define {name}\b[ \t]*([^/\n]*)', text, re.M)
    return m.group(1).strip() if m else None


class MakeConfig(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name)
        subprocess.run([sys.executable, '-I', str(HERE / 'make_config.py'), str(STOCK), str(out)],
                       check=True, capture_output=True)
        cls.h = (out / 'Configuration.h').read_text()
        cls.adv = (out / 'Configuration_adv.h').read_text()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_bed_target_capped_at_85_for_the_build_plate(self):
        self.assertEqual(int(define(self.h, 'BED_MAXTEMP')) - int(define(self.h, 'BED_OVERSHOOT')), 85)

    def test_babystepping_adjusts_the_probe_z_offset(self):
        self.assertEqual(define(self.adv, 'BABYSTEPPING'), '')
        self.assertEqual(define(self.adv, 'BABYSTEP_ZPROBE_OFFSET'), '')

    def test_calibrated_probe_offset(self):
        self.assertEqual(define(self.h, 'NOZZLE_TO_PROBE_OFFSET'), '{ 28, -33.5, -1.8 }')


if __name__ == '__main__':
    unittest.main()
