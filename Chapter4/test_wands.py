"""Run with python -m unittest test_wands from the Chapter4 folder."""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from deeper_down import screen
from deeper_down.ai import monster_phase
from deeper_down.creatures.bestiary import MONSTER_TYPES, create_monster
from deeper_down.creatures.player import CLASS_STATS, Player
from deeper_down.items.backpack import describe_item, drop_item, pick_up_item, show_inventory
from deeper_down.items.catalog import WAND_TYPES, create_item
from deeper_down.saving.save_error import SaveError
from deeper_down.saving.save_file import item_from_data, item_to_data, load_run, new_run, save_run
from deeper_down.wands import EFFECTS, choose_wand, zap_wand
from deeper_down.world.generation import spawn_items
from deeper_down.world.room import Room
from deeper_down.world.store import Store
from deeper_down.world.tile import FLOOR, WALL


def enemy(name):
    entry = next(t for t in MONSTER_TYPES if t['name'] == name)
    return create_monster(entry, 3, 1, 2)


class WandTests(unittest.TestCase):
    def setUp(self):
        self.player = Player(1, 1)
        self.player.mana = 0
        self.tiles = [[FLOOR] * 10 for _ in range(4)]
        self.targets = [enemy('Goblin')]
        self.messages = []
        self.wand = create_item('Wand of Sleep')
        self.wand.identified = False
        self.player.inventory.append(self.wand)

    def zap(self, wand):
        return zap_wand(self.player, wand, self.tiles, self.targets, self.messages)

    def menu(self, keys, pack=False):
        with patch.object(screen, 'clear_screen'), redirect_stdout(io.StringIO()), \
                patch.object(screen, 'get_key', side_effect=keys):
            if pack:
                return show_inventory(self.player, [], self.messages, self.zap)
            return choose_wand(self.player, self.messages, self.zap)

    def test_starters(self):
        self.assertEqual(set(EFFECTS), {t['name'] for t in WAND_TYPES})
        for name in CLASS_STATS:
            hero = new_run(Player(0, 0, name)).player
            wand = hero.inventory[-1]
            self.assertEqual(wand.name, 'Unidentified Wand [3]')
            self.assertNotIn(wand.base_name, describe_item(hero, wand))

    def test_cancel(self):
        self.assertFalse(self.menu('\x1b'))
        self.assertFalse(self.menu('2\x1b'))
        self.assertFalse(self.menu('2u\x1b', pack=True))
        self.assertEqual(self.wand.name, 'Unidentified Wand [3]')

    def test_no_legal_target(self):
        self.tiles[1][2] = WALL
        self.assertFalse(self.menu('2'))
        self.tiles[1][2] = FLOOR
        self.targets[0].x = 8
        self.assertFalse(self.menu('2'))
        self.targets[0].x = 3
        self.targets[0].charm_turns = 2
        self.assertFalse(self.menu('2'))
        self.assertEqual(self.wand.name, 'Unidentified Wand [3]')

    def test_backpack_sleep(self):
        self.targets[0].x = 2
        self.assertTrue(self.menu('2u1', pack=True))
        self.assertEqual(self.wand.name, 'Wand of Sleep [2]')
        self.assertEqual(self.player.mana, 0)
        self.assertEqual(self.targets[0].sleep_turns, 3)
        monster_phase(self.player, self.tiles, self.targets, self.messages)
        self.assertEqual(self.targets[0].sleep_turns, 2)

    def test_resistance_and_last_charge(self):
        self.targets = [enemy('Skeleton')]
        other = create_item('Wand of Sleep')
        self.player.inventory.append(other)
        for _ in range(3):
            self.assertTrue(self.menu('21'))
        self.assertEqual(self.targets[0].sleep_turns, 0)
        self.assertNotIn(self.wand, self.player.inventory)
        self.assertIn(other, self.player.inventory)
        self.assertEqual(other.charges, 3)
        self.assertFalse(self.zap(self.wand))

    def test_panic(self):
        self.player.inventory[1] = create_item('Wand of Panic')
        self.assertTrue(self.menu('21'))
        monster_phase(self.player, self.tiles, self.targets, self.messages)
        self.assertEqual(self.targets[0].x, 4)
        self.assertEqual(self.targets[0].fear_turns, 2)

    def test_sparks_and_slime(self):
        self.player.inventory[1] = create_item('Wand of Sparks')
        self.targets = [enemy('Green Slime')]
        with patch('random.randint', return_value=6):
            self.assertTrue(self.menu('21'))
        monster_phase(self.player, self.tiles, self.targets, self.messages)
        self.assertEqual([m.hp for m in self.targets], [4, 4])
        self.assertTrue(self.menu('21'))
        self.assertEqual(self.player.xp, 7)

    def test_found_and_bought(self):
        rooms = [Room(0, 0, 4, 4), Room(5, 0, 4, 4)]
        with patch('deeper_down.world.generation.choose_item_template', return_value=WAND_TYPES[0]):
            item = spawn_items(rooms, rooms[0], 1)[0]
        self.assertFalse(item.identified)
        for depth in (1, 5):
            store = Store(1, 1, depth)
            self.player.gold = 24
            index = next(i for i, t in enumerate(store.stock) if t['name'] == item.base_name)
            self.assertTrue(store.purchase(self.player, index, self.messages))
            self.assertTrue(self.player.inventory[-1].identified)

    def test_save_in_pack_and_on_floor(self):
        run = new_run(Player(0, 0))
        hero = run.player
        first = hero.inventory[-1]
        other = create_item(first.base_name)
        other.charges = 1
        hero.inventory.append(other)
        floor = run.dungeon.get_floor(1)
        drop_item(hero, 2, floor.items, [])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'wand.json'
            save_run(run, path)
            loaded = load_run(path)
        bag = loaded.player.inventory
        self.assertEqual(bag[-1].name, 'Unidentified Wand [3]')
        self.assertTrue(pick_up_item(loaded.player, loaded.dungeon.get_floor(1).items, []))
        self.assertEqual(bag[-1].name, other.name)
        self.assertEqual(bag[-2].base_name, other.base_name)

    def test_invalid_save(self):
        for field, value in [('charges', -1), ('charges', True), ('charges', 4),
                             ('charges', 0), ('identified', 'yes')]:
            with self.assertRaises(SaveError):
                item_from_data({**item_to_data(self.wand), field: value})
