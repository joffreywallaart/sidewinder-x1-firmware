#!/usr/bin/env bash
# Rebuild the Marlin firmware for the Sidewinder X1 (Waggster BLTouch) from scratch.
# Requires: git, python3 and PlatformIO (pio on PATH, or set PIO=/path/to/pio).
set -euo pipefail
cd "$(dirname "$0")"
PIO=${PIO:-pio}
MARLIN_TAG=2.1.2.10
CONFIG_BRANCH=release-2.1.2.10
mkdir -p vendor
[ -d vendor/Marlin ] || git clone --depth 1 --branch "$MARLIN_TAG" https://github.com/MarlinFirmware/Marlin.git vendor/Marlin
if [ ! -d vendor/Configurations ]; then
  git clone --depth 1 --branch "$CONFIG_BRANCH" --filter=blob:none --sparse https://github.com/MarlinFirmware/Configurations.git vendor/Configurations
  git -C vendor/Configurations sparse-checkout set "config/examples/Artillery"
fi
python3 -I scripts/make_config.py "vendor/Configurations/config/examples/Artillery/Sidewinder X1/V1" config
cp config/Configuration.h config/Configuration_adv.h config/_Bootscreen.h vendor/Marlin/Marlin/
(cd vendor/Marlin && "$PIO" run -e mega2560)
mkdir -p build
cp vendor/Marlin/.pio/build/mega2560/firmware.hex "build/marlin-${MARLIN_TAG}-sidewinder-x1-waggster-bltouch.hex"
echo "Built build/marlin-${MARLIN_TAG}-sidewinder-x1-waggster-bltouch.hex"
