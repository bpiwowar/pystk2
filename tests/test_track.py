"""Tests for Track.update() state initialization and reset behavior."""

import pytest

import pystk2


@pytest.fixture(scope="module", autouse=True)
def engine():
    pystk2.init(pystk2.GraphicsConfig.none())
    yield
    pystk2.clean()


def test_default_track_is_initialized():
    track = pystk2.Track()
    assert track.length == 0.0
    assert track.path_nodes.shape == (0, 2, 3)
    assert track.path_width.shape == (0, 1)
    assert track.path_distance.shape == (0, 2)
    assert track.successors == []


def test_repeated_update_clears_successors():
    config = pystk2.RaceConfig(track="lighthouse", num_kart=1, seed=1)
    race = pystk2.Race(config)
    try:
        race.start()
        track = pystk2.Track()
        track.update()
        first_successors = list(track.successors)
        num_nodes = len(track.path_nodes)
        assert num_nodes > 0
        assert len(first_successors) == num_nodes

        track.update()
        assert len(track.successors) == num_nodes
        assert track.successors == first_successors
    finally:
        race.stop()
        del race


def test_update_on_track_without_drive_graph_resets_state():
    track = pystk2.Track()

    race = pystk2.Race(pystk2.RaceConfig(track="lighthouse", num_kart=1, seed=1))
    try:
        race.start()
        track.update()
        assert track.length > 0
        assert len(track.successors) > 0
    finally:
        race.stop()
        del race

    soccer_config = pystk2.RaceConfig(
        mode=pystk2.RaceConfig.RaceMode.SOCCER,
        track="soccer_field",
        num_kart=2,
        seed=1,
    )
    soccer_config.players.append(pystk2.PlayerConfig(team=1))
    race = pystk2.Race(soccer_config)
    try:
        race.start()
        track.update()
        assert track.length == 0.0
        assert track.path_nodes.shape == (0, 2, 3)
        assert track.path_width.shape == (0, 1)
        assert track.path_distance.shape == (0, 2)
        assert track.successors == []
    finally:
        race.stop()
        del race
