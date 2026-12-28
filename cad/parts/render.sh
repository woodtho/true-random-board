#!/bin/sh
# Renders the finished board and the case. Usage: render.sh <scratch folder> <python with build123d>
set -e
HERE=$(cd "$(dirname "$0")" && pwd -W 2>/dev/null || pwd); S=$1; PY=$2; K="$LOCALAPPDATA/Programs/KiCad/10.0/bin"; O="$HERE/../../docs/img"
mkdir -p "$S"
"$PY" -X utf8 "$HERE/models.py" "$S" >/dev/null; "$PY" -X utf8 "$HERE/case_models.py" "$S"
"$K/python.exe" "$HERE/attach.py" "$S" "$HERE/../../pcb/trng.kicad_pcb"
R() { f=$1; o=$2; shift 2; "$K/kicad-cli.exe" pcb render --use-board-stackup-colors --quality high --background opaque "$@" -o "$S/$o.png" "$S/$f.kicad_pcb" >/dev/null; echo "$o"; }
R full board-front --side top --rotate "-42,0,18" --perspective --zoom 0.68 -w 2000 -h 1500
R full board-top --side top --zoom 0.93 -w 1700 -h 1700
R full board-side --side top --rotate "-62,0,-35" --perspective --zoom 0.68 -w 2000 -h 1300
R full board-back --side bottom --zoom 0.93 -w 1700 -h 1700
R bare board-bare --side top --zoom 0.93 -w 1700 -h 1700
R case case-front --side top --rotate "-42,0,18" --perspective --zoom 0.62 -w 2000 -h 1500
R case case-usb --side top --rotate "-55,0,-40" --perspective --zoom 0.62 -w 2000 -h 1500
R case-exploded case-exploded --side top --rotate "-68,0,22" --perspective --zoom 0.5 -w 1600 -h 1700
R case-open case-open --side top --rotate "-45,0,18" --perspective --zoom 0.62 -w 2000 -h 1500
R case case-under --side bottom --zoom 0.88 -w 1700 -h 1700
R case case-top --side top --zoom 0.88 -w 1700 -h 1700
