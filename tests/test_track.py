"""Tests for Track.update(), DriveGraph metadata, reverse mode, and pickling."""

import pickle
import struct

import numpy as np
import pytest

import pystk2


@pytest.fixture(scope="module", autouse=True)
def engine():
    pystk2.init(pystk2.GraphicsConfig.none())
    yield
    pystk2.clean()


def _load_track(track_name: str, *, reverse: bool = False) -> pystk2.Track:
    config = pystk2.RaceConfig(track=track_name, reverse=reverse, num_kart=1, seed=1)
    race = pystk2.Race(config)
    try:
        race.start()
        track = pystk2.Track()
        track.update()
        return track
    finally:
        race.stop()
        del race


def test_default_track_is_initialized():
    track = pystk2.Track()
    assert track.length == 0.0
    assert track.start_node == -1
    assert track.is_reverse is False
    assert track.path_nodes.shape == (0, 2, 3)
    assert track.path_width.shape == (0, 1)
    assert track.path_distance.shape == (0, 2)
    assert track.path_ignored.shape == (0,)
    assert track.path_invisible.shape == (0,)
    assert track.path_ai_ignore.shape == (0,)
    assert track.successors == []
    assert track.predecessors == []
    assert track.successor_distances == []


def test_repeated_update_clears_graph_lists():
    config = pystk2.RaceConfig(track="lighthouse", num_kart=1, seed=1)
    race = pystk2.Race(config)
    try:
        race.start()
        track = pystk2.Track()
        track.update()
        first_successors = list(track.successors)
        first_predecessors = list(track.predecessors)
        first_distances = list(track.successor_distances)
        num_nodes = len(track.path_nodes)
        assert num_nodes > 0
        assert len(first_successors) == num_nodes

        track.update()
        assert track.successors == first_successors
        assert track.predecessors == first_predecessors
        assert track.successor_distances == first_distances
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
        assert track.start_node == 0
        assert len(track.successors) > 0
        assert len(track.predecessors) > 0
        assert len(track.successor_distances) > 0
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
        assert track.start_node == -1
        assert track.is_reverse is False
        assert track.path_nodes.shape == (0, 2, 3)
        assert track.path_width.shape == (0, 1)
        assert track.path_distance.shape == (0, 2)
        assert track.path_ignored.shape == (0,)
        assert track.path_invisible.shape == (0,)
        assert track.path_ai_ignore.shape == (0,)
        assert track.successors == []
        assert track.predecessors == []
        assert track.successor_distances == []
    finally:
        race.stop()
        del race


def test_branched_track_graph_metadata_and_distances():
    track = _load_track("black_forest", reverse=False)
    n = len(track.path_nodes)
    assert n > 0
    assert track.start_node == 0
    assert track.is_reverse is False
    assert track.path_ignored.shape == (n,) and track.path_ignored.dtype == np.bool_
    assert track.path_invisible.shape == (n,) and track.path_invisible.dtype == np.bool_
    assert track.path_ai_ignore.shape == (n,) and track.path_ai_ignore.dtype == np.bool_
    assert len(track.predecessors) == n
    assert len(track.successor_distances) == n

    # Predecessors must be the exact transpose of successors, and
    # successor_distances must match lower_center-to-lower_center 3D distance.
    expected_preds = [set() for _ in range(n)]
    for u, (succs, dists) in enumerate(zip(track.successors, track.successor_distances)):
        assert len(succs) == len(dists)
        for v, d in zip(succs, dists):
            expected_preds[v].add(u)
            expected_d = float(np.linalg.norm(track.path_nodes[u, 0] - track.path_nodes[v, 0]))
            assert d == pytest.approx(expected_d, rel=1e-5, abs=1e-4)

    for v in range(n):
        assert set(track.predecessors[v]) == expected_preds[v]

    # Railroad branch (515 -> 1696..1785 -> 751) has a large distance_from_start
    # jump at the merge node while successor_distances gives the true step length.
    assert 1696 in track.successors[515]
    merge_idx = track.successors[1785].index(751)
    assert track.successor_distances[1785][merge_idx] < 5.0
    assert track.path_distance[751, 0] - track.path_distance[1785, 0] > 100.0


def test_reverse_track_start_node_and_ignored_quads():
    fwd = _load_track("gran_paradiso_island", reverse=False)
    rev = _load_track("gran_paradiso_island", reverse=True)

    assert fwd.is_reverse is False
    assert fwd.start_node == 0
    assert not fwd.path_ignored.any()

    assert rev.is_reverse is True
    assert rev.start_node == rev.successors[0][0]
    assert rev.start_node != 0
    # One-way forward ramp quads are flagged ignored/invisible/ai_ignore in reverse.
    assert rev.path_ignored.sum() == 32
    np.testing.assert_array_equal(rev.path_ignored, rev.path_invisible)
    np.testing.assert_array_equal(rev.path_ignored, rev.path_ai_ignore)


def test_track_pickle_roundtrip_and_legacy_compat():
    track = _load_track("gran_paradiso_island", reverse=True)
    restored = pickle.loads(pickle.dumps(track))

    assert restored.length == pytest.approx(track.length)
    assert restored.start_node == track.start_node
    assert restored.is_reverse is True
    np.testing.assert_array_equal(restored.path_nodes, track.path_nodes)
    np.testing.assert_array_equal(restored.path_width, track.path_width)
    np.testing.assert_array_equal(restored.path_distance, track.path_distance)
    np.testing.assert_array_equal(restored.path_ignored, track.path_ignored)
    np.testing.assert_array_equal(restored.path_invisible, track.path_invisible)
    np.testing.assert_array_equal(restored.path_ai_ignore, track.path_ai_ignore)
    assert restored.successors == track.successors
    assert restored.predecessors == track.predecessors
    assert restored.successor_distances == track.successor_distances

    # Build a legacy-format pickle payload (without trailing pickle_extra bytes)
    # and verify it still unpickles cleanly.
    buf = bytearray()
    buf += struct.pack("<f", track.length)
    for arr in (track.path_nodes, track.path_width, track.path_distance):
        buf += struct.pack("<I", arr.ndim)
        for dim in arr.shape:
            buf += struct.pack("<I", dim)
        buf += np.ascontiguousarray(arr, dtype=np.float32).tobytes()
    buf += struct.pack("<I", len(track.successors))
    for succs in track.successors:
        buf += struct.pack("<I", len(succs))
        for s in succs:
            buf += struct.pack("<i", s)

    legacy = pickle.loads(pickle.dumps((bytes(buf),)))
    reconstructed = pystk2.Track.__new__(pystk2.Track)
    reconstructed.__setstate__(legacy)
    assert reconstructed.length == pytest.approx(track.length)
    assert reconstructed.successors == track.successors
    assert reconstructed.predecessors == []
    assert reconstructed.successor_distances == []
    assert reconstructed.start_node == -1
    assert reconstructed.is_reverse is False

    # Verify RaceConfig preserves reverse/num_cameras/overlay across pickling
    # (needed when passing configs to subprocesses such as PySTKProcess).
    cfg = pystk2.RaceConfig(
        track="gran_paradiso_island",
        reverse=True,
        num_cameras=2,
        overlay=False,
    )
    restored_cfg = pickle.loads(pickle.dumps(cfg))
    assert restored_cfg.reverse is True
    assert restored_cfg.num_cameras == 2
    assert restored_cfg.overlay is False
