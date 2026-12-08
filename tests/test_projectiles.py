import pickle

import numpy as np
import pystk2


def test_projectiles_in_a_race():
    pystk2.init(pystk2.GraphicsConfig.none())
    config = pystk2.RaceConfig(
        track="lighthouse", num_kart=4, seed=42, laps=3, step_size=1 / 120
    )
    config.players[0].controller = pystk2.PlayerConfig.Controller.AI_CONTROL
    race = pystk2.Race(config)
    world = pystk2.WorldState()
    try:
        race.start()
        world.update()
        assert not world.projectiles
        previous = {}
        moved = set()
        saw_launch_velocity = False
        saw_completed_flight = False
        for _ in range(18000):
            race.step()
            world.update(projectile_line_of_sight=True)
            shots = {p.id: p for p in world.projectiles}
            assert len(shots) == len(world.projectiles)
            for shot_id, p in shots.items():
                assert p.owner_id in {k.id for k in world.karts}
                assert len(p.line_of_sight) == len(world.karts)
                assert np.isfinite(p.velocity).all()
                if shot_id in previous:
                    old = previous[shot_id]
                    assert (p.type, p.owner_id) == (old.type, old.owner_id)
                    if np.linalg.norm(p.location - old.location) > 0.1:
                        moved.add(shot_id)
                else:
                    if (
                        p.type != pystk2.Powerup.Type.RUBBERBALL
                        and np.linalg.norm(p.velocity) > 1
                    ):
                        saw_launch_velocity = True
                    restored = pickle.loads(pickle.dumps(world))
                    saved = next(q for q in restored.projectiles if q.id == shot_id)
                    for copy in (saved, pickle.loads(pickle.dumps(p))):
                        assert (copy.id, copy.type, copy.owner_id) == (
                            p.id,
                            p.type,
                            p.owner_id,
                        )
                        np.testing.assert_array_equal(copy.location, p.location)
                        np.testing.assert_array_equal(copy.velocity, p.velocity)
                        assert copy.line_of_sight == p.line_of_sight
            if moved.intersection(previous.keys() - shots.keys()):
                saw_completed_flight = True
            if saw_launch_velocity and saw_completed_flight:
                break
            previous = shots
        assert saw_launch_velocity, "Expected a moving physics body on its first tick"
        assert saw_completed_flight

        race.restart()
        world.update()
        assert not world.projectiles
    finally:
        race.stop()
        del race
        pystk2.clean()
