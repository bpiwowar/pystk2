"""Headless integration tests (no rendering, so no GPU or display needed)."""

import numpy as np
import pytest

import pystk2


@pytest.fixture(scope="module", autouse=True)
def engine():
    # The engine can only be initialized once per process
    pystk2.init(pystk2.GraphicsConfig.none())
    yield
    pystk2.clean()


def run_race(seed: int = 1, steps: int = 100) -> np.ndarray:
    """Run a two-kart race, returning kart positions (steps x karts x 3)."""
    ai = pystk2.PlayerConfig.Controller.AI_CONTROL
    config = pystk2.RaceConfig(track="lighthouse", num_kart=2, seed=seed)
    config.players[0].controller = ai
    config.players.append(pystk2.PlayerConfig(controller=ai))

    race = pystk2.Race(config)
    try:
        race.start()
        world = pystk2.WorldState()
        positions = []
        for _ in range(steps):
            race.step()
            world.update()
            positions.append([list(kart.location) for kart in world.karts])
    finally:
        race.stop()
        del race
    return np.array(positions)


def test_assets_available():
    assert "lighthouse" in pystk2.list_tracks()
    assert len(pystk2.list_karts()) > 0


def test_ai_karts_move():
    positions = run_race()
    assert positions.shape == (100, 2, 3)
    assert np.isfinite(positions).all()
    distances = np.linalg.norm(positions[-1] - positions[0], axis=-1)
    assert (distances > 1).all()


def test_many_players_without_rendering():
    """The limit on the number of cameras only applies when rendering."""
    config = pystk2.RaceConfig(track="lighthouse", num_kart=10)
    while len(config.players) < 10:
        config.players.append(pystk2.PlayerConfig())

    race = pystk2.Race(config)
    try:
        race.start()
        race.step([pystk2.Action(acceleration=1.0)] * 10)
    finally:
        race.stop()
        del race


def test_same_seed_is_reproducible():
    np.testing.assert_allclose(run_race(seed=42), run_race(seed=42))
