#!/bin/sh
# original.sh: one run of the original in MAME's 48K Spectrum. The variables are
# those of original.lua. PINESY is the emulator, BARBARIAN_ROMS the folder of its
# ROM sets.
: "${PINESY:=/Applications/Pinesy.app/Contents/MacOS/Pinesy}"
: "${BARBARIAN_ROMS:?the folder that has the spectrum ROM set of MAME}"
here=$(cd "$(dirname "$0")" && pwd); mkdir -p "$here/../../build/test"
w=$(mktemp -d "$here/../../build/test/run.XXXXXX")
SDL_VIDEODRIVER=dummy timeout -k 5 "${BARBARIAN_TIME:-55}" "$PINESY" -- spectrum -rompath "$BARBARIAN_ROMS" -video none -sound none -nothrottle \
 -skip_gameinfo -noplugins -autoboot_script "$here/original.lua" -autoboot_delay 0 -seconds_to_run 900 -cfg_directory "$w" -nvram_directory "$w" \
 -snapshot_directory "$w" > "$w/out" 2>&1
grep -v '^Average' "$w/out" | tail -3; rm -r "$w"
