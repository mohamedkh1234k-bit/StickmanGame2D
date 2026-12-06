#!/bin/bash
# Run on Linux / macOS. Needs freeglut:  sudo apt install freeglut3-dev
set -e
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
.venv/bin/python test_algorithms.py
.venv/bin/python test_game.py
.venv/bin/python main.py "$@"
