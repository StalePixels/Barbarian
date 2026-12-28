#!/bin/sh
# Paints every picture, then writes the table of the pictures, the palettes, the
# masks, and the sheets to look at. PYTHON is a Python with Pillow and NumPy.
set -e
cd "$(dirname "$0")/../.."
: "${PYTHON:=python3}"
"$PYTHON" tools/art/palette.py
"$PYTHON" tools/map/pictures.py
"$PYTHON" tools/art/men.py & "$PYTHON" tools/art/arenas.py & "$PYTHON" tools/art/screens.py & wait
tools/masks.py palette common art/font/chars.png
tools/masks.py palette sprites art/men/b001.png
tools/masks.py palette loading art/loading/screen.png
tools/masks.py make
tools/masks.py check
"$PYTHON" tools/art/sheet.py
