"""The throne room, treasure and return trip."""

import tempfile
import unittest
from pathlib import Path

from deeper_down.ai import monster_phase
from deeper_down.boss import living_king
from deeper_down.combat import apply_damage, reward_kill
from deeper_down.config import WIDTH, HEIGHT
from deeper_down.creatures.player import Player
from deeper_down.game import try_move
from deeper_down.saving.save_error import SaveError
from deeper_down.saving.save_file import new_run, save_run, load_run, run_from_data, run_to_data
from deeper_down.world.terrain import has_line_of_sight, is_walkable
from deeper_down.world.throne import LAYOUT, PRIZES, SUPPLIES, parse_layout


class ThroneTests(unittest.TestCase):
    def setUp(self):
        self.hero = Player(0, 0)
        self.hero.level = 3
        self.run = new_run(self.hero)
        self.floor = self.run.dungeon.get_floor(5)
        self.king = living_king(self.floor.monsters)
        self.messages = []

    def test_arrival(self):
        floor = self.floor
        self.assertEqual((self.king.x, self.king.y), (WIDTH // 2, HEIGHT // 2))
        self.assertEqual(floor.monsters, [self.king])
        self.assertIsNone(floor.downstairs)
        self.assertEqual(floor.store.depth, 5)
        self.hero.x, self.hero.y = floor.upstairs
        monster_phase(self.hero, floor.game_map, floor.monsters, self.messages)
        self.assertIsNone(self.king.last_seen)
        self.assertFalse(has_line_of_sight(floor.game_map, (15, 6), (15, 9)))
        with self.assertRaises(ValueError):
            self.run.dungeon.get_floor(6)

    def test_supplies(self):
        items = self.floor.items
        supplies = [i for i in items if i.base_name in SUPPLIES]
        self.assertEqual(len(set(i.base_name for i in supplies)), 3)
        self.assertEqual(sum(i.y >= 16 for i in supplies), 2)
        self.assertEqual(sum(i.base_name in PRIZES for i in items), 1)

    def test_layout_errors(self):
        raw = LAYOUT.read_text()
        for bad in [raw.replace('K', '.'), raw.replace('K', 'Z'),
                    raw.replace('.', 'K', 1), raw[1:], raw.replace('#', '.', 1),
                    raw.replace('#+#', '.+#'), raw.replace('....*....', '####*####').replace(
                        '.........', '#########')]:
            with self.subTest(layout=bad), self.assertRaises(ValueError):
                parse_layout(bad.splitlines(), WIDTH, HEIGHT)

    def test_return_trip(self):
        dungeon = self.run.dungeon
        fourth = dungeon.get_floor(4)
        self.hero.depth = 4
        self.hero.x, self.hero.y = fourth.downstairs
        floor = dungeon.travel(self.hero, fourth, self.messages)
        self.assertIs(floor, self.floor)
        floor.items.pop()
        self.assertIs(dungeon.travel(self.hero, floor, self.messages), fourth)
        self.assertEqual((self.hero.x, self.hero.y), fourth.downstairs)
        self.assertIs(dungeon.travel(self.hero, fourth, self.messages), floor)
        self.assertEqual(len(floor.items), 3)

    def test_gate_and_rewards(self):
        floor = self.floor
        self.hero.depth = self.hero.max_depth_reached = 5
        self.hero.x, self.hero.y = 20, 5
        self.assertFalse(try_move(self.hero, floor.game_map, floor.monsters,
                                  floor.items, 0, -1, self.messages))
        self.assertIn('locked', self.messages[-1])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'save.json'
            save_run(self.run, path)
            run = load_run(path)
            floor = run.dungeon.get_floor(5)
            self.assertFalse(is_walkable(floor.game_map, 20, 4))
            king = living_king(floor.monsters)
            _, killed = apply_damage(run.player, king, 100, 'Hit!')
            reward_kill(run.player, killed, self.messages)
            floor.resolve_boss(self.messages)
            save_run(run, path)
            restored = load_run(path)
        floor = restored.dungeon.get_floor(5)
        floor.resolve_boss(self.messages)
        self.assertEqual((restored.player.gold, restored.player.xp), (100, 100))
        self.assertEqual(sum(i.name == 'Royal Mace +2' for i in floor.items), 1)
        self.assertTrue(try_move(restored.player, floor.game_map, floor.monsters,
                                 floor.items, 0, -1, self.messages))
        self.assertEqual(sum('gate opens' in m for m in self.messages), 1)

    def test_invalid_save(self):
        self.floor.downstairs = (10, 12)
        with self.assertRaises(SaveError):
            run_from_data(run_to_data(self.run))
