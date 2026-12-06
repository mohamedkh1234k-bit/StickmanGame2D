@echo off
REM Run on Windows. freeglut.dll (64-bit) is already included
REM next to main.py, so no extra setup is needed.
python -m venv .venv
.venv\Scripts\pip install -q -r requirements.txt
.venv\Scripts\python test_algorithms.py
.venv\Scripts\python test_game.py
.venv\Scripts\python main.py %*
