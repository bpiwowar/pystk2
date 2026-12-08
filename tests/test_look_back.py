import pickle
import struct

import pystk2


def test_action_pickle():
    assert not pystk2.Action().look_back
    restored = pickle.loads(pickle.dumps(pystk2.Action(look_back=True, fire=True)))
    assert restored.look_back and restored.fire

    # Original action format: two floats and the five buttons ending in fire.
    legacy = pystk2.Action.__new__(pystk2.Action)
    legacy.__setstate__((struct.pack("=ff5?", 0, 0, False, False, False, False, True),))
    assert legacy.fire and not legacy.look_back


def test_rear_bubblegum():
    pystk2.init(pystk2.GraphicsConfig.none())
    config = pystk2.RaceConfig(track="lighthouse", num_kart=1, seed=42)
    config.players[0].kart = "tux"
    race = pystk2.Race(config)
    world = pystk2.WorldState()

    def step(**buttons):
        race.step(pystk2.Action(**buttons))
        world.update()

    try:
        race.start()
        for _ in range(65):
            step()
        kart = world.karts[0]
        start, rotation = kart.location.copy(), kart.rotation.copy()
        boxes = (i for i in world.items if i.type == pystk2.Item.Type.BONUS_BOX)
        box = min(boxes, key=lambda i: sum((i.location - start) ** 2))
        world.set_kart_location(0, box.location, rotation)
        for _ in range(500):
            step()
            powerup = world.karts[0].powerup
            if powerup.type == pystk2.Powerup.Type.BUBBLEGUM:
                break
            if powerup.num:
                step(fire=True)
        else:
            raise AssertionError("No bubblegum collected")

        # Return to level ground and let the kart settle before dropping the gum.
        world.set_kart_location(0, start, rotation)
        for _ in range(30):
            step()
        before = {i.id for i in world.items}
        step(look_back=True, fire=True)
        assert race.get_kart_action(0).look_back
        assert world.karts[0].shield_time == 0
        assert any(
            i.id not in before and i.type == pystk2.Item.Type.BUBBLEGUM
            for i in world.items
        )
        step()
        assert not race.get_kart_action(0).look_back
    finally:
        race.stop()
        del race
        pystk2.clean()
