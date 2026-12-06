"""
test_game.py — quick logic tests for the game rules (game.py only).
Run:  python test_game.py
No window, no OpenGL needed.
"""

from game import (
    COIN_POSITIONS, GRAVITY, JUMP_V, ROCK_POSITIONS, START_X, Game,
)


def _walk_to(game, target_x, dt=0.05):
    """Walk the player to target_x (teleports x, keeps physics honest
    for the vertical part — used to reach coins/rocks in tests)."""
    game.player_x = target_x


def test_collect_coin_adds_score():
    g = Game()
    g.start()  # the game opens on the menu; SPACE starts it
    assert g.score == 0 and g.coins_collected == 0
    # walk into the first ground coin
    _walk_to(g, COIN_POSITIONS[0][0])
    g.update(0.05, set())
    assert g.coins_collected == 1, "touching a coin must collect it"
    assert g.score == 10, "one coin is +10 points"
    # walking over the same spot again must not pay twice
    g.update(0.05, set())
    assert g.coins_collected == 1 and g.score == 10


def test_air_coin_needs_jump():
    g = Game()
    g.start()  # the game opens on the menu; SPACE starts it
    # stand under the first air coin: on the ground it is out of reach
    _walk_to(g, COIN_POSITIONS[4][0])
    g.update(0.05, set())
    assert g.coins_collected == 0, "air coin must not be reachable on foot"
    # jump: at the top of the jump the coin is within reach
    g.jump()
    for _ in range(40):
        g.update(0.05, set())
        if g.coins_collected:
            break
    assert g.coins_collected == 1, "the jump must reach the air coin"


def test_jump_physics():
    g = Game()
    g.start()  # the game opens on the menu; SPACE starts it
    g.jump()
    assert not g.on_ground and g.vy == JUMP_V
    highest = 0.0
    for _ in range(100):
        g.update(0.05, set())
        highest = max(highest, g.feet_y)
        if g.on_ground:
            break
    assert g.on_ground and g.feet_y == 0.0, "the jump must land back"
    # jump height: v^2 / (2*g) = 70^2 / 200 = 24.5 on paper
    # (about 22.75 in the frame-by-frame simulation)
    assert 21.0 < highest < 24.0, f"jump height {highest} is wrong"
    # no double jump while in the air
    g.jump()
    vy_before = g.vy
    g.update(0.05, set())
    g.jump()                       # ignored: not on the ground
    assert g.vy < vy_before, "a second jump mid-air must be ignored"


def test_jump_is_snappy():
    """The jump must be quick, not floaty: up and down in about
    1.4 seconds (air time = 2 * v0 / g = 2 * 70 / 100 = 1.4 s)."""
    g = Game()
    g.start()  # the game opens on the menu; SPACE starts it
    g.jump()
    steps = 0
    while not g.on_ground and steps < 100:
        g.update(0.05, set())
        steps += 1
    assert g.on_ground, "the jump must land"
    assert steps <= 28, f"jump took {steps * 0.05:.2f}s — too floaty"


def test_jump_clears_rock():
    """The bug the player hit: a running jump over a rock must
    clear it without losing a life.  The jump carries 14 units
    (1.4 s x 10 units/s) and a rock's danger zone is only about
    9.7 units wide, so a jump started a few units before the
    rock lands safely past it — from several takeoff spots."""
    for rock_x in ROCK_POSITIONS:
        for offset in (-8.0, -6.0, -5.0):
            g = Game()
            g.start()
            g.player_x = rock_x + offset
            g.jump()
            while not g.on_ground:
                g.update(0.05, {"right"})
            assert g.lives == 3, (
                f"jump from {offset} before rock at {rock_x} "
                f"lost a life (landed at {g.player_x:.1f})")
            assert g.player_x > rock_x, "the jump must pass the rock"


def test_rock_costs_a_life_and_invincibility():
    g = Game()
    g.start()  # the game opens on the menu; SPACE starts it
    assert g.lives == 3
    _walk_to(g, ROCK_POSITIONS[0])
    g.update(0.05, set())
    assert g.lives == 2, "touching a rock costs 1 life"
    assert g.invincible > 0, "a hit must start invincibility"
    # standing on the rock during invincibility costs nothing more
    for _ in range(10):
        g.update(0.05, set())
    assert g.lives == 2, "invincibility must block repeated hits"


def test_collect_all_coins_wins():
    g = Game()
    g.start()  # the game opens on the menu; SPACE starts it
    for i, (x, y) in enumerate(COIN_POSITIONS):
        _walk_to(g, x)
        g.feet_y = 0.0
        g.on_ground = True
        if y > 25:                 # air coin: fake a jump to its height
            g.feet_y = 10.0
            g.on_ground = False
            g.vy = 0.0
        g.update(0.05, set())
        g.feet_y = 0.0
        g.on_ground = True
        g.vy = 0.0
    assert g.coins_collected == 8, "all 8 coins must be collectable"
    assert g.score == 80
    assert g.state == "won", "8/8 coins must win the game"


def test_losing_all_lives_loses():
    g = Game()
    g.start()  # the game opens on the menu; SPACE starts it
    g.lives = 1
    _walk_to(g, ROCK_POSITIONS[0])
    g.update(0.05, set())
    assert g.lives == 0
    assert g.state == "lost", "0 lives must lose the game"


def test_restart_after_win_or_lose():
    g = Game()
    g.start()  # the game opens on the menu; SPACE starts it
    g.debug_win()
    assert g.state == "won"
    g.reset()
    assert g.state == "menu" and g.score == 0
    assert g.coins_collected == 0 and g.lives == 3
    assert g.player_x == START_X and g.feet_y == 0.0
    g.start()
    assert g.state == "playing", "SPACE after reset must start the game"


def test_game_opens_on_the_menu():
    g = Game()
    assert g.state == "menu", "the game must open on the start screen"
    g.start()
    assert g.state == "playing", "SPACE / Enter starts the game"
    g.start()
    assert g.state == "playing", "starting twice must stay playing"


def test_menu_freezes_the_game():
    g = Game()
    assert g.state == "menu"
    # walking into a coin while still on the menu must collect nothing
    _walk_to(g, COIN_POSITIONS[0][0])
    g.update(0.5, {"right"})
    assert g.coins_collected == 0, "the menu must not collect coins"
    assert g.player_x == COIN_POSITIONS[0][0], "teleport was direct"
    # jumping on the menu must do nothing
    g.jump()
    assert g.on_ground and g.vy == 0.0, "no jumping before the game starts"


def test_labels_toggle_does_not_change_game_state():
    # the H / F1 labels are display only: toggling them must never
    # change the game (menu, score, lives, or state)
    import main
    before_state = main.game.state
    before_score = main.game.score
    before_lives = main.game.lives
    main.toggle_labels()
    main.toggle_labels()
    assert main.game.state == before_state
    assert main.game.score == before_score
    assert main.game.lives == before_lives


def test_pause_freezes_the_game():
    g = Game()
    g.start()  # the game opens on the menu; SPACE starts it
    g.toggle_pause()
    assert g.state == "paused"
    _walk_to(g, COIN_POSITIONS[0][0])
    g.update(0.5, {"right"})
    assert g.coins_collected == 0, "a paused game must not collect"
    assert g.player_x == COIN_POSITIONS[0][0], "teleport was direct"
    g.toggle_pause()
    assert g.state == "playing"


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items())
             if k.startswith("test_")]
    for t in tests:
        t()
        print(f"PASS {t.__name__}")
    print(f"\nAll {len(tests)} tests passed.")
