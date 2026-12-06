# Running in GitHub Codespaces

1. On GitHub, click **Code** > **Codespaces** > **Create codespace on main**.
2. Wait for the setup to finish — it installs FreeGLUT, Xvfb and the
   Python packages (PyOpenGL + Pillow, the latter only for taking
   screenshots), then runs `test_algorithms.py` and `test_game.py`
   automatically.
3. In the Codespace terminal, take a screenshot of the game
   (Codespaces has no desktop window, so the game is tested headless):

```bash
xvfb-run -a python main.py --screenshot shot.png --frames 30
```

   Add `--start` to skip the menu, `--labels` for the algorithm
   labels view, `--jump` to catch the stickman mid-jump, or `--win`
   for the win screen:

```bash
xvfb-run -a python main.py --start --screenshot shot_game.png --frames 30
xvfb-run -a python main.py --start --jump --screenshot shot_jump.png --frames 12
xvfb-run -a python main.py --labels --screenshot shot_labels.png --frames 30
xvfb-run -a python main.py --win --screenshot shot_win.png --frames 30
```

4. To play interactively (keyboard + jumping), run it on your own
   computer instead — see the main README.
