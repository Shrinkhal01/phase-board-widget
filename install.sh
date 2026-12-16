#!/bin/bash
# Phase Board: link the widget into Übersicht, then do a first scan.
cd "$(dirname "$0")" || exit 1

WIDGETS="$HOME/Library/Application Support/Übersicht/widgets"
mkdir -p "$WIDGETS"
ln -sfn "$PWD/ubersicht/phase-board.widget" "$WIDGETS/phase-board.widget"
echo "Linked widget into: $WIDGETS"

/usr/bin/python3 backend/phases.py --print
echo
echo "If the card does not show: Übersicht menu bar icon > Refresh All Widgets"
