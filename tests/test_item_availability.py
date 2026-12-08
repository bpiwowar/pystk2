import pickle
import unittest

import pystk2


class ItemAvailabilityTest(unittest.TestCase):
    def test_box_collection_and_respawn(self):
        pystk2.init(pystk2.GraphicsConfig.none())
        self.addCleanup(pystk2.clean)
        config = pystk2.RaceConfig(track="lighthouse", num_kart=4, seed=42)
        config.players[0].controller = pystk2.PlayerConfig.Controller.AI_CONTROL
        race = pystk2.Race(config)
        race.start()
        self.addCleanup(race.stop)
        world = pystk2.WorldState()
        previous = {}
        collected = set()
        for _ in range(500):
            race.step()
            world.update()
            for item in world.items:
                if item.type != pystk2.Item.Type.BONUS_BOX:
                    continue
                if previous.get(item.id) is True and item.available is False:
                    collected.add(item.id)
                    restored = pickle.loads(pickle.dumps(world))
                    same_box = next(box for box in restored.items if box.id == item.id)
                    self.assertIs(same_box.available, False)
                    self.assertIs(pickle.loads(pickle.dumps(item)).available, False)
                if item.id in collected and item.available is True:
                    return
                previous[item.id] = item.available
        self.fail("No collected box became available again")
