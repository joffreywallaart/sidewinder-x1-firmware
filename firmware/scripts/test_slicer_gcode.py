#!/usr/bin/env python3
"""Lint the OrcaSlicer machine G-code in slicer/ (start and end).

Run: python3 -I firmware/scripts/test_slicer_gcode.py  (also run by .githooks/pre-commit)

Checks:
- Extrusion mode. Every extruding move must run in relative E mode. Marlin's G90
  also switches E to absolute, so an M83 has to follow every G90 before the next
  E move (2026-12-15: a dropped M83 turned the 12 mm prime into a rejected
  "too long extrusion" and a 12.8 mm retract, emptying the nozzle).
- Extrusion length. No single E move longer than EXTRUDE_MAXLENGTH from
  firmware/config/Configuration.h; Marlin silently drops those.
- Version. The first line carries "vN (YYYY-MM-DD)"; a file that differs from
  git HEAD must have a different version line.
"""
import re
import subprocess
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
SLICER = REPO / 'slicer'
CONFIG = REPO / 'firmware/config/Configuration.h'

# E mode when each file starts running. Start G-code: Marlin's default and what the
# Touchscreen sends on connect (M82) is absolute. End G-code runs after OrcaSlicer's
# print body, which sets M83 ("use relative E distances" in the printer profile).
FILES = {
    'orcaslicer-start.gcode': 'absolute',
    'orcaslicer-end.gcode': 'relative',
}

VERSION = re.compile(r'^; ---- .* v(\d+) \(\d{4}-\d{2}-\d{2}\) ----$')


def extrude_maxlength():
    m = re.search(r'^\s*#define EXTRUDE_MAXLENGTH\s+(\d+)', CONFIG.read_text(), re.M)
    return float(m.group(1))


def lint(text, e_mode, max_e):
    """Problems as 'line N: message' strings; empty if the G-code is fine."""
    problems = []
    for n, raw in enumerate(text.splitlines(), 1):
        code = raw.split(';', 1)[0].strip()
        if not code:
            continue
        words = code.split()
        cmd = words[0].upper()
        if cmd in ('G90', 'M82'):
            e_mode = 'absolute'
        elif cmd in ('G91', 'M83'):
            e_mode = 'relative'
        elif cmd in ('G0', 'G1'):
            e = [w for w in words[1:] if w.upper().startswith('E')]
            if not e:
                continue
            if e_mode != 'relative':
                problems.append(f'line {n}: E move in absolute mode (add M83 after the last G90): {code}')
            try:
                length = abs(float(e[0][1:]))
            except ValueError:
                continue  # placeholder such as E[retraction_length]
            if length > max_e:
                problems.append(f'line {n}: E move {length} mm > EXTRUDE_MAXLENGTH {max_e}: {code}')
    return problems


def head_version_of(name):
    """(content, first line) of slicer/<name> at git HEAD, or None if unavailable."""
    r = subprocess.run(['git', '-C', str(REPO), 'show', f'HEAD:slicer/{name}'],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return None
    return r.stdout, r.stdout.splitlines()[0] if r.stdout else ''


class Lint(unittest.TestCase):
    def test_catches_the_dropped_m83(self):
        buggy = 'G90\nM83\nG28 Z\nG90\nG0 Z5\nG1 E12 F150\n'
        self.assertEqual(len(lint(buggy, 'absolute', 200)), 1)
        self.assertEqual(lint(buggy.replace('G1 E12', 'M83\nG1 E12'), 'absolute', 200), [])

    def test_catches_g91_g90_without_m83(self):
        self.assertEqual(len(lint('G91\nG1 E-2\nG90\nG1 E1\n', 'relative', 200)), 1)

    def test_catches_too_long_extrusion(self):
        self.assertEqual(len(lint('M83\nG1 E250\n', 'absolute', 200)), 1)


class SlicerGcode(unittest.TestCase):
    def test_extrusion_mode_and_length(self):
        max_e = extrude_maxlength()
        for name, e_mode in FILES.items():
            with self.subTest(name):
                self.assertEqual(lint((SLICER / name).read_text(), e_mode, max_e), [])

    def test_start_soaks_before_homing_z(self):
        # Z homed before the soak would miss the plate's movement while it warms up;
        # the Z-offset and mesh were also measured on a soaked bed (docs/calibration.md)
        code = [l.split(';')[0].strip() for l in
                (SLICER / 'orcaslicer-start.gcode').read_text().splitlines()]
        bed = next(i for i, c in enumerate(code) if c.startswith('M190'))
        home = next(i for i, c in enumerate(code) if c.startswith('G28') and c != 'G28 X Y')
        self.assertIn('G4 S180', code[bed:home])

    def test_version_line(self):
        for name in FILES:
            with self.subTest(name):
                first = (SLICER / name).read_text().splitlines()[0]
                self.assertRegex(first, VERSION)

    def test_version_bumped_when_changed(self):
        for name in FILES:
            with self.subTest(name):
                head = head_version_of(name)
                if head is None:
                    self.skipTest('no git HEAD copy')
                old_text, old_first = head
                text = (SLICER / name).read_text()
                if text != old_text:
                    self.assertNotEqual(text.splitlines()[0], old_first,
                                        f'slicer/{name} changed: bump its version line')


if __name__ == '__main__':
    unittest.main()
