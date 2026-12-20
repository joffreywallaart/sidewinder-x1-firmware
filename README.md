# Artillery Sidewinder X1: Marlin 2.1.2.10 + BLTouch (Waggster mod) and a new touchscreen theme

Standalone firmware for an Artillery Sidewinder X1 **V1** with a BLTouch probe
fitted using the **Waggster mod**. The printer runs on its own; no Klipper host or
computer is needed. Two parts:

- **Mainboard:** Marlin 2.1.2.10, built from the official X1 V1 example
  configuration with a small, scripted set of changes (BLTouch, 5×5 bed mesh,
  touchscreen support, `M600` filament change, bed temperature cap).
- **Touchscreen:** BIGTREETECH TouchScreenFirmware V28 for the MKS TFT28 V4.0,
  with a custom dark icon theme (**A-mono**) and a matching `config.ini`
  (runout sensor, bed size, mesh, no `G34`).

Everything here was built, flashed and tested on one printer in December 2026.

> [!WARNING]
> The ready-built hex contains the calibration values of **my** printer:
> probe offsets, Z-offset, extruder steps (metal extruder gear) and PID values.
> **On your printer they are wrong until you measure your own.** A wrong
> Z-offset can drive the nozzle into the bed. Follow
> [After flashing: calibrate your printer](#after-flashing-calibrate-your-printer)
> before you print.

## Contents

- [Is this for your printer?](#is-this-for-your-printer)
- [What's in this repository](#whats-in-this-repository)
- [Flashing the mainboard (Marlin)](#flashing-the-mainboard-marlin)
- [After flashing: calibrate your printer](#after-flashing-calibrate-your-printer)
- [Flashing the touchscreen](#flashing-the-touchscreen)
- [Using the printer](#using-the-printer)
- [Slicer (OrcaSlicer)](#slicer-orcaslicer)
- [Building from source](#building-from-source)
- [Troubleshooting and things to know](#troubleshooting-and-things-to-know)
- [Credits and licence](#credits-and-licence)

## Is this for your printer?

The Marlin hex only works on a printer that matches all of these:

| Part | Required |
|---|---|
| Printer | Artillery Sidewinder X1 **V1** (the Marlin config is based on `config/examples/Artillery/Sidewinder X1/V1`) |
| Mainboard | Stock ATmega2560 board (Marlin `BOARD_MKS_GEN_L`), CH340 USB, stock stepper drivers ([photo](docs/hardware/mainboard.jpg)) |
| Probe | BLTouch or a BLTouch-compatible clone |
| Probe wiring | **Waggster mod:** the probe's signals use the print head's LED wiring. Probe signal on **D19** (Z+ header), servo on **D11**. The print head LED no longer works after this mod; the firmware has the RGB LED turned off. |
| Touchscreen | MKS TFT28 **V4.0** ("TFT Controller V1.0", STM32F107) ([photo](docs/hardware/touchscreen-board.jpg)) |
| Runout sensor | Wired to the touchscreen (pin PB1), as on the stock X1 |

If your probe is wired differently, or you have no probe, don't flash the hex;
change [`make_config.py`](firmware/scripts/make_config.py) and build your own
(see [Building from source](#building-from-source)).

**The touchscreen part works without the probe.** Any X1 with the MKS TFT28 V4.0
screen can use the theme. The `config.ini` assumes Marlin with auto bed levelling
and `M600`, so check its settings if your mainboard runs stock firmware.

Other hardware on my printer (not required, but it affects the calibration values):
a metal extruder lever and gear, a hardened-steel Vulcan nozzle, and a magnetic
spring-steel sheet with textured PEI on top of the original glass bed.

## What's in this repository

| Path | Contents |
|---|---|
| [`firmware/build/`](firmware/build/) | Ready-to-flash Marlin hex |
| [`firmware/config/`](firmware/config/) | The generated `Configuration.h` / `Configuration_adv.h`, plus a [diff against the stock X1 V1 config](firmware/config/changes-vs-stock-X1-V1.diff) |
| [`firmware/build.sh`](firmware/build.sh) | Downloads Marlin and the example configs, applies the changes and builds the hex |
| [`firmware/scripts/`](firmware/scripts/) | Config generator, touchscreen SD-card and theme generators, test G-code generator, a small serial helper (`gcode.py`), and tests |
| [`firmware/tft/sdcard/`](firmware/tft/sdcard/) | Everything to copy to the touchscreen's SD card |
| [`firmware/tft/theme-amono/`](firmware/tft/theme-amono/) | The A-mono theme icons, with an [overview of every icon](firmware/tft/theme-amono/contact-sheet.png) |
| [`slicer/`](slicer/) | OrcaSlicer profile bundle (printer, filament, process), start and end G-code, 20 mm calibration cube |
| [`gcode/`](gcode/) | Test prints: first layer, filament runout |
| [`docs/`](docs/) | [Calibration notes](docs/calibration.md), board photos, first-layer test photos |

### Changes from the stock X1 V1 Marlin configuration

All changes are in [`make_config.py`](firmware/scripts/make_config.py), each with
a comment saying why:

- **BLTouch** on D19 (Waggster mod), used for Z homing, with safe homing in the bed centre.
- **Bilinear 5×5 bed mesh**, loaded again after every `G28`.
- **Probe repeatability test** (`M48`) enabled.
- **RGB LED off**: its wiring carries the probe.
- **Touchscreen support:** emergency parser, `ADVANCED_OK`, position and fan
  reporting, host action commands and prompts.
- **Filament change:** `M600` with a resume prompt on the touchscreen, `M701`/`M702` load and unload.
- **Babystepping also changes the probe Z-offset** (`BABYSTEP_ZPROBE_OFFSET`), so you
  can tune the first layer while printing and save it.
- **Bed capped at 85 °C** (`BED_MAXTEMP 95`) to protect a magnetic build plate.
- **Software Z min endstop off**, so you can go below Z0 while setting the Z-offset.
- **`G34` (Z auto-align) left off**: the X1's two Z leadscrews are linked by a belt.
- **My calibration values as defaults:** probe offset, Z-offset, E-steps, hotend and bed PID.

## Flashing the mainboard (Marlin)

The hex is
[`firmware/build/marlin-2.1.2.10-sidewinder-x1-waggster-bltouch.hex`](firmware/build/marlin-2.1.2.10-sidewinder-x1-waggster-bltouch.hex).

1. **Switch the printer off and unplug the touchscreen cable** (easiest at the back
   of the screen). The screen and USB share the mainboard's serial port. With the
   screen connected, even in its "Disconnect" mode, the upload times out.
2. Switch the printer on and connect it to your computer over USB.
3. Flash the hex over the normal bootloader. On Linux, for example:
   ```
   avrdude -p m2560 -c wiring -P /dev/ttyUSB0 -b 115200 -D -U flash:w:marlin-2.1.2.10-sidewinder-x1-waggster-bltouch.hex:i
   ```
   PrusaSlicer's firmware flasher (Configuration → Flash printer firmware) or
   the Arduino IDE work too. On Windows the port is a `COM` port.
4. Switch off, plug the touchscreen back in, switch on.

On Linux, add yourself to the `dialout` group. If `/dev/ttyUSB0` disappears as
soon as you plug in the printer, remove the `brltty` package; it grabs CH340 adapters.

## After flashing: calibrate your printer

Do these steps once, in this order. Send the G-codes from a terminal (Pronterface,
OctoPrint, the serial helper in `firmware/scripts/gcode.py`) or a G-code file;
the touchscreen also has menus for most of them. Unplug the touchscreen while USB
is connected, for the same reason as above.

1. **Load the firmware defaults:** `M502`, then `M500`.
2. **Probe X/Y offset.** If your probe sits on a different mount than the Waggster
   one, measure where the pin is relative to the nozzle and set it:
   `M851 X<x> Y<y>`. One way: put tape on the bed, make a dot with the nozzle
   tip, move until the probe pin is over the dot; the difference in X and Y
   is the offset. (Mine: X +28, Y −33.5.)
3. **Z-offset. Start safe.** First set `M851 Z0`: with that, Z0 is where the
   probe triggers, so the nozzle stays above the bed. Heat the bed (`M190 S60`)
   and the nozzle (`M109 S210`), then:
   ```
   G28                ; home, Z with the probe in the bed centre
   M420 S0            ; mesh off while measuring
   G1 Z0 F300         ; nozzle is now 1–3 mm above the bed
   ```
   Slide a sheet of paper under the nozzle and lower Z step by step (touchscreen
   **Move**, or `G91`, `G1 Z-0.05`, `G90`; bigger steps at first) until the paper
   drags slightly. Z goes negative; that's expected. Your Z-offset is the Z
   position you ended at, minus about 0.1 mm for the paper: set it with
   `M851 Z<value>`. Example: drag at Z −1.7 gives `M851 Z-1.8`.
   (Mine is −1.8, with the probe pin 2.5 mm above the nozzle tip when stowed.)
4. **Hotend PID:** `M303 E0 S210 C8 U1`
5. **Bed PID:** `M303 E-1 S60 C8 U1`
6. **Extruder steps.** Heat the nozzle, mark the filament 120 mm above the
   extruder inlet, extrude 100 mm slowly (`M83`, `G1 E100 F100`), then measure
   from the inlet to the mark again. Used = 120 − remaining.
   New steps = current steps (`M92` shows them) × 100 / used. Set with `M92 E<value>`.
   Stock X1 is 445; mine is 406 with a metal extruder gear.
7. **Bed mesh:** heat the bed to your print temperature, wait a few minutes for
   the plate to warm through, then `G28`, `G29`. On the touchscreen: **Leveling → ABL**.
8. **Save everything:** `M500`.
9. **Check the first layer:** print [`gcode/first_layer_test.gcode`](gcode/first_layer_test.gcode)
   (see [Test prints](#test-prints)) and fine-tune with babystep (below).

Optional checks: probe repeatability with `M48 P10` (mine: σ 0.013 mm), and
`M420 V` to show the saved mesh.

To make your own values the firmware defaults (so `M502` restores them), change
them in [`make_config.py`](firmware/scripts/make_config.py) and rebuild.

### Fine-tuning the Z-offset

- On the touchscreen: **Leveling → Probe Offset**. A more negative value means
  more squish. Change it in 0.02–0.05 mm steps and press **Save**.
- Or babystep during the first layer. Babystepping changes the probe Z-offset
  too, so press **Save** on the touchscreen (or send `M500`) afterwards to keep it.

## Flashing the touchscreen

1. Use an SD card of **8 GB or smaller**, with an **MBR** partition table and
   **FAT32**. Cards with a GPT partition table give "SD card reading error".
2. Copy the **contents** of [`firmware/tft/sdcard/`](firmware/tft/sdcard/)
   (`MKSTFT28.bin`, the `TFT28/` folder and `config.ini`) to the root of the card.
3. Put the card in the touchscreen and switch the printer on. The screen updates
   its icons, fonts, settings and firmware, then restarts. The files on the card are
   renamed to `.CUR` afterwards.

The firmware is the stock **BIGTREETECH V28 `MKS_TFT28_V4.0`** build. Do **not**
use the `MKS_TFT28_NEW_GENIUS` build: it swaps the runout pin and drives the runout
sensor's signal wire as an output, so runout detection never triggers.

### The A-mono theme

White icons on a dark background, no tiles. Orange is used only for things that
get hot or push filament (heat, nozzle, bed, extrude, load/unload) and for
Stop; Cooldown is light blue. The boot logo is a "Sidewinder X1" wordmark.
Every one of the stock theme's icons has a replacement, so no old icon shows up anywhere.
See the [contact sheet](firmware/tft/theme-amono/contact-sheet.png).

Only the icons, the boot logo and the colours in `config.ini` differ from stock;
the screen firmware and its fonts are unchanged. Glyphs are from
[Material Design Icons](https://pictogrammers.com/library/mdi/).

### `config.ini` changes

All changes and their reasons are listed in
[`make_tft_sdcard.py`](firmware/scripts/make_tft_sdcard.py). In short: serial speed
250000 (matches Marlin), bed size X −2…300, Y −5…310, Z 0…400, load the saved mesh
after homing, no `G34`, real `M600`, runout sensor on PB1 (normally closed),
bed limit 85 °C with 80 °C ABS/Nylon presets, power-off feature off, and the theme colours.

### Going back to a stock theme or firmware

- **BIGTREETECH's stock theme ("Unified Menu Material"):** download the V28 release
  (see [Touchscreen files](#touchscreen-files)) and run
  ```
  S="firmware/vendor/BTT-TFT/Copy to SD Card root directory to update"
  python3 -I firmware/scripts/make_tft_sdcard.py "$S" firmware/tft/sdcard unified
  ```
  then copy `firmware/tft/sdcard/` to the card as above. Other BIGTREETECH themes
  (`THEME_*` folders) work the same way: copy their `TFT28/` folder over the
  card's and set the colours in `config.ini` by hand.
- **Artillery's original screen firmware:**
  <https://github.com/artillery3d/sidewinder-x1-tft-firmware>

## Using the printer

1. Put sliced `.gcode` files on the touchscreen's SD card.
2. On the touchscreen: **Print → TFT SD → choose the file**.
3. With the start G-code from [`slicer/`](slicer/), the printer:
   - parks the head off the plate and heats the bed, with the nozzle at a 150 °C
     standby so it doesn't drip;
   - waits 3 minutes ("Warming plate") so the plate surface catches up with the bed heater;
   - homes Z with the probe and loads the saved mesh;
   - heats the nozzle at the park spot (about a minute);
   - pushes out a blob, wipes it off on the plate's front edge, draws a purge line and prints.

If the filament runs out, the touchscreen pauses the print and shows a warning.
Load new filament and resume.

### Test prints

On the SD card and in [`gcode/`](gcode/):

- [`first_layer_test.gcode`](gcode/first_layer_test.gcode): five single-layer squares
  (four corners and the centre), PLA at 215 °C nozzle / 70 °C bed, 0.25 mm layer,
  flow 0.96, with the start G-code above. Afterwards it waits 2 minutes so you can
  test the runout sensor; if you don't pull the filament, it just finishes.
  What a good first layer looks like: [photo 1](docs/photos/first-layer-test-final-1.jpg),
  [2](docs/photos/first-layer-test-final-2.jpg), [3](docs/photos/first-layer-test-final-3.jpg)
  (an earlier version of the test, at 210/60 °C and 0.2 mm).
  Regenerate it after changing the start G-code:
  `python3 -I firmware/scripts/make_first_layer_test.py gcode/first_layer_test.gcode`.
- [`runout_test.gcode`](gcode/runout_test.gcode): heats up and waits. Pull the
  filament out of the sensor; the screen should pause.

## Slicer (OrcaSlicer)

### Import the ready-made profiles

[`slicer/sidewinder-x1-modded.orca_printer`](slicer/sidewinder-x1-modded.orca_printer)
holds three OrcaSlicer presets:

- Printer: **Artillery Sidewinder X1 0.4 nozzle - modded**, with the start and end G-code below
- Filament: **SUNLU PLA+ 2.0 @Artillery X1**
- Process: **0.20mm Standard @Artillery X1 - custom**

1. In OrcaSlicer: **File → Import → Import Configs…** and choose the `.orca_printer` file.
2. Select the printer, filament and process presets above.

The presets build on OrcaSlicer's built-in Artillery Sidewinder X1, SUNLU PLA+ 2.0
and 0.20mm Standard profiles and only store what's different, so those built-in
profiles must be available (they are in a standard OrcaSlicer 2.x install).
The printer preset is set to a hardened-steel nozzle; change the nozzle type if yours is brass.

### Or set it up by hand

Start from OrcaSlicer's built-in **Artillery Sidewinder X1** printer profile and
replace the machine G-code with:

- Start: [`slicer/orcaslicer-start.gcode`](slicer/orcaslicer-start.gcode)
- End: [`slicer/orcaslicer-end.gcode`](slicer/orcaslicer-end.gcode)

Each file has a version number in its first comment line, which ends up in every
sliced file, so you can see which version a file was sliced with.

### Tuned settings

Tuned for SUNLU PLA+ with a 0.4 mm hardened-steel nozzle, each with a
calibration or test print. Use them as a starting point; other filament and
nozzles need their own tests.

| Setting | Value | How |
|---|---|---|
| Nozzle temperature | 215 °C | Temperature tower 225 → 205 °C, plus a snap test (205 °C layers broke by hand) |
| Bed temperature | 70 °C | At 60 °C prints came loose: the PEI surface runs 5–10 °C below the setpoint because of the glass underneath |
| Flow ratio | 0.96 | Flow ratio test (YOLO) |
| Retraction | 0.8 mm at 35 mm/s, Z hop 0.4 mm, wipe 1 mm | Retraction test 0 → 2 mm |
| Max volumetric speed | 18 mm³/s | Max flow test, no failures up to 20.9 mm³/s |
| Outer wall speed | 30 mm/s | At 60 mm/s a slanted ripple pattern showed after every corner |
| Inner wall / sparse infill / solid infill | 80 / 100 / 80 mm/s | Test prints |
| Acceleration | 1000 mm/s²; first layer and top surface 500 | Test prints |
| Top surface | One wall on top surfaces | |
| Cooling | Full fan from layer 4; slow down for layers under 8 s | |
| Elephant's foot compensation | 0.1 mm | |

## Building from source

Needs git, Python 3 and [PlatformIO](https://platformio.org/) (`pio` on your
`PATH`, or set `PIO=/path/to/pio`).

```
firmware/build.sh
```

This downloads Marlin 2.1.2.10 and the official example configurations into
`firmware/vendor/`, applies [`make_config.py`](firmware/scripts/make_config.py) to the
X1 V1 example, writes the result to `firmware/config/` and builds
`firmware/build/marlin-2.1.2.10-sidewinder-x1-waggster-bltouch.hex`.
Every edit in `make_config.py` must match exactly one line of the upstream file,
so if upstream changes, the script stops with an error instead of silently
building something different. Rebuilding gives the same hex as the one in
`firmware/build/`, apart from the build timestamp.

Common changes:

| What | Where in `make_config.py` |
|---|---|
| Probe offset and Z-offset | `NOZZLE_TO_PROBE_OFFSET` |
| Extruder steps | `DEFAULT_AXIS_STEPS_PER_UNIT` |
| PID values | `DEFAULT_KP/KI/KD`, `DEFAULT_BED_KP/KI/KD` |
| Bed temperature limit | `BED_MAXTEMP` (the highest target is `BED_MAXTEMP` − 10). Raise it if you print ABS on the glass bed; then also raise `max_temp … BED:` in `make_tft_sdcard.py`. |
| Mesh size | `GRID_MAX_POINTS_X` |

### Touchscreen files

The SD-card folder is made by [`make_tft_sdcard.py`](firmware/scripts/make_tft_sdcard.py)
from the BIGTREETECH V28 release files (tag `Vx.x.28`). Download only the
release folder into `firmware/vendor/BTT-TFT` (ignored by git):

```
git clone --depth 1 --branch Vx.x.28 --filter=blob:none --sparse https://github.com/bigtreetech/BIGTREETECH-TouchScreenFirmware.git firmware/vendor/BTT-TFT
git -C firmware/vendor/BTT-TFT sparse-checkout set "Copy to SD Card root directory to update"
```

The theme icons are made by
[`make_tft_theme.py`](firmware/scripts/make_tft_theme.py) from the MDI SVG icons
(needs a Python venv with `cairosvg` and `Pillow`):

```
mkdir -p /tmp/mdi-dl && curl -fL https://registry.npmjs.org/@mdi/svg/-/svg-7.4.47.tgz | tar xz -C /tmp/mdi-dl
S="firmware/vendor/BTT-TFT/Copy to SD Card root directory to update"
path/to/venv/bin/python -I firmware/scripts/make_tft_theme.py "$S/THEME_Unified Menu Material theme/TFT28" /tmp/mdi-dl/package/svg firmware/tft/theme-amono/TFT28
python3 -I firmware/scripts/make_tft_sdcard.py "$S" firmware/tft/sdcard
```

`make_tft_theme.py` makes one icon for every icon in the stock Unified theme, with
the same name and size, and stops if any is missing or the wrong size.

### Tests

```
python3 -I firmware/scripts/test_slicer_gcode.py      # start/end G-code lint
python3 -I firmware/scripts/test_first_layer_test.py
python3 -I firmware/scripts/test_make_config.py       # needs firmware/vendor/ (run build.sh once)
python3 -I firmware/scripts/test_make_tft_sdcard.py    # needs the BTT V28 download above
```

The slicer G-code lint checks that every extruding move is in relative E mode
(Marlin's `G90` also switches E to absolute), that no move is longer than
`EXTRUDE_MAXLENGTH`, and that the version number changes with the file. To run
these tests before every commit: `git config core.hooksPath .githooks`.

## Troubleshooting and things to know

- **Use the probe only with the printer upright.** On its side the pin slides
  back and causes false triggers.
- **Don't use `G34`.** The two Z leadscrews are linked by a belt; it is disabled
  in the firmware and on the touchscreen.
- **Bed temperature on a magnetic PEI plate:** keep it at or below about 80 °C.
  The firmware won't go above 85 °C. If the bed ever reads above 95 °C the printer
  stops with a MAXTEMP error; that's the thermal protection working.
- **Keep the PEI clean.** Wipe it with isopropyl alcohol; fingerprints make the
  first layer patchy.
- **Probe mount:** tighten it gently. If the probe slides down, the nozzle can hit the
  print. After any change to the mount, redo the Z-offset.
- **"echo: too long extrusion prevented" on the screen:** an extrusion move ran in
  absolute E mode. In Marlin, `G90` also makes E absolute; put `M83` after every
  `G90` in custom G-code. The slicer G-code here already does.
- **Banding on walls that run front to back:** check the Y rail and bed wheels
  for dirt. On my printer, gunk on the rail made the bed catch in the middle of its travel.
- **Saved settings after reflashing** are kept unless the settings layout changed;
  then Marlin says so at boot. Send `M502`, `M500` and redo the calibration.

## Credits and licence

- [Marlin](https://github.com/MarlinFirmware/Marlin) 2.1.2.10 and the
  [Marlin example configurations](https://github.com/MarlinFirmware/Configurations)
  (`release-2.1.2.10`), GPL-3.0.
- [BIGTREETECH TouchScreenFirmware](https://github.com/bigtreetech/BIGTREETECH-TouchScreenFirmware)
  V28, GPL-3.0. `MKSTFT28.bin` is the unmodified `MKS_TFT28_V4.0.28.x.bin` from that release.
- The Waggster BLTouch mod by Steve Wagg (CdRsKuLL). Wiring and config references:
  [gujadin/custom-asx1-config-bltouch-waggster](https://gitlab.com/gujadin/custom-asx1-config-bltouch-waggster)
  and [sdkrocks/SWX1-klipper-waggster](https://github.com/sdkrocks/SWX1-klipper-waggster).
- Touchscreen runout settings follow digant73's X1 configuration for the BIGTREETECH firmware.
- Icons: [Material Design Icons](https://pictogrammers.com/library/mdi/) by
  Pictogrammers (Pictogrammers Free License, icons under Apache-2.0); see
  [`MDI-LICENSE`](firmware/tft/theme-amono/MDI-LICENSE).

This repository is licensed under the [GNU General Public License v3.0](LICENSE).
Artillery and Sidewinder are trademarks of their owner; this project is not
affiliated with Artillery.

No warranty: flashing firmware and changing printer settings is at your own risk.
