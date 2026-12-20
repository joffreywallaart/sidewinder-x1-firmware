#!/usr/bin/env python3
"""Check gcode/first_layer_test.gcode against the tuned profile and the printer.

Run: python3 -I firmware/scripts/test_first_layer_test.py  (also run by .githooks/pre-commit)
"""
import math
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_slicer_gcode import REPO, extrude_maxlength, lint  # noqa: E402

GCODE = REPO / 'gcode/first_layer_test.gcode'


def words(line):
    return {k: float(v) for k, v in re.findall(r'([A-Z])(-?\d+(?:\.\d+)?)', line.split(';')[0])}


class FirstLayerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = GCODE.read_text()
        cls.squares = cls.text.split('; square at')[1:]
        cls.squares[-1] = cls.squares[-1].split('; ---- runout test')[0]

    def test_committed_file_is_up_to_date(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'out.gcode'
            subprocess.run([sys.executable, '-I', str(HERE / 'make_first_layer_test.py'), str(out)],
                           check=True, capture_output=True)
            self.assertEqual(out.read_text(), self.text, 'rerun make_first_layer_test.py')

    def test_extrusion_mode_and_length(self):
        self.assertEqual(lint(self.text, 'absolute', extrude_maxlength()), [])

    def test_no_slicer_placeholders_left(self):
        code = '\n'.join(l.split(';')[0] for l in self.text.splitlines())
        self.assertNotRegex(code, r'[\[\]{}]')

    def test_temperatures(self):
        self.assertRegex(self.text, r'(?m)^M190 S70\b')
        self.assertRegex(self.text, r'(?m)^M109 S215\b')

    def test_squares_height_speed_and_flow(self):
        self.assertEqual(len(self.squares), 5)
        for sq in self.squares:
            x = y = z = f = None
            volume = 0
            feedrates = []
            for line in sq.splitlines()[1:]:
                w = words(line)
                nx, ny = w.get('X', x), w.get('Y', y)
                f = w.get('F', f)
                z = w.get('Z', z)
                if w.get('E', 0) > 0 and (nx, ny) != (x, y):
                    self.assertEqual(z, 0.25, line)
                    feedrates.append(f)
                    volume += w['E'] * math.pi * (1.75 / 2) ** 2
                x, y = nx, ny
            self.assertEqual(feedrates[:4], [45 * 60] * 4)  # outline
            self.assertEqual(set(feedrates[4:]), {35 * 60})  # fill
            # a full 30 x 30 x 0.25 mm square at flow ratio 0.96
            self.assertAlmostEqual(volume / (30 * 30 * 0.25 * 0.96), 1, delta=0.02)

    def test_heaters_off_at_end(self):
        tail = self.text[self.text.index('M117 Test finished'):]
        self.assertIn('M104 S0', tail)
        self.assertIn('M140 S0', tail)


if __name__ == '__main__':
    unittest.main()
