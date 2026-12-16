"""Run with python -m unittest test_boss from Source/Chapter6."""

import tempfile
import unittest
from pathlib import Path

from deeper_down.ai import monster_phase, monster_take_turn
from deeper_down.boss import drop_treasure, goblin_king, king_action, living_king, smash_warning
from deeper_down.combat import apply_damage, reward_kill
from deeper_down.creatures.player import Player
from deeper_down.saving.save_error import SaveError
from deeper_down.saving.save_file import load_run, new_run, run_from_data, run_to_data, save_run
from deeper_down.wands import frost
from deeper_down.world.tile import FLOOR, WALL


class BossTests(unittest.TestCase):
    def setUp(self):
        self.board = [[FLOOR] * 7 for _ in range(7)]
        self.hero = Player(3, 4)
        self.king = goblin_king(3, 3)
        self.monsters = [self.king]
        self.messages = []

    def turn(self):
        monster_take_turn(self.king, self.hero, self.board, self.monsters, self.messages)

    def test_thresholds(self):
        for phase, hp, expected in [('hunt', 71, 'advance'), ('hunt', 70, 'guards'),
                                    ('guarded', 41, 'advance'), ('guarded', 40, 'rage'),
                                    ('enraged', 20, 'advance'), ('enraged', 19, 'archer')]:
            self.king.phase, self.king.hp = phase, hp
            self.assertEqual(king_action(self.king, 2, True), expected)

    def test_big_hit(self):
        self.king.hp = 15
        monster_phase(self.hero, self.board, self.monsters, self.messages)
        self.assertEqual(self.king.phase, 'guarded')
        self.assertEqual([(m.x, m.y) for m in self.monsters[1:]], [(3, 2), (2, 3)])
        self.turn()
        self.assertEqual((self.king.phase, self.king.damage_bonus), ('enraged', 2))
        self.turn()
        self.assertEqual(self.king.phase, 'flee')
        self.assertEqual([m.name for m in self.monsters[1:]], ['Goblin', 'Goblin', 'Goblin Archer'])
        self.turn()
        self.assertEqual(len(self.monsters), 4)

    def test_no_room(self):
        for x, y in [(3, 2), (2, 3), (4, 3)]:
            self.board[y][x] = WALL
        self.king.hp = 70
        self.turn()
        self.turn()
        self.assertEqual(len(self.monsters), 1)
        self.assertEqual(self.king.smash_at, (3, 4))

    def test_warning_follows_tile(self):
        self.assertFalse(smash_warning(self.king, self.hero))
        self.turn()
        self.assertEqual(smash_warning(self.king, self.hero), 'MOVE! Smash for 9 HP')
        self.king.damage_bonus = 2
        self.assertIn('11 HP', smash_warning(self.king, self.hero))
        self.hero.y += 1
        self.assertFalse(smash_warning(self.king, self.hero))
        self.turn()
        self.assertFalse(smash_warning(self.king, self.hero))

    def test_dodge(self):
        hp = self.hero.hp
        self.turn()
        self.assertEqual(self.king.smash_at, (3, 4))
        self.hero.y += 1
        self.turn()
        self.assertEqual(self.hero.hp, hp)
        self.assertIsNone(self.king.smash_at)
        self.assertEqual(self.king.smash_wait, 2)

    def test_interrupt(self):
        self.turn()
        frost(self.hero, self.king, self.messages)
        for remaining in (2, 1, 0):
            self.turn()
            self.assertEqual(self.king.frozen_turns, remaining)
            self.assertIsNone(self.king.smash_at)
        self.turn()
        self.assertEqual(self.hero.hp, self.hero.max_hp)

    def test_retreat(self):
        self.king.phase = 'flee'
        self.king.hp = 12
        self.turn()
        self.assertEqual(self.king.retreat_cooldown, 2)
        self.turn()
        self.assertEqual((self.king.x, self.king.y), (3, 3))

    def test_save_mid_smash_and_after_defeat(self):
        self.hero.level = 3  # Keep this reward below the next stat choice.
        run = new_run(self.hero)
        self.assertIsNone(living_king(run.dungeon.get_floor(1).monsters))
        floor = run.dungeon.get_floor(5)
        king = living_king(floor.monsters)
        self.assertNotIn((king.x, king.y), (floor.entrance, floor.downstairs))
        self.assertEqual(sum(m.strategy == 'king' for m in floor.monsters), 1)
        self.hero.depth = self.hero.max_depth_reached = 5
        self.hero.x, self.hero.y = floor.downstairs
        floor.monsters = [king]
        king.x, king.y = next((x, y) for y, row in enumerate(floor.game_map)
                              for x, tile in enumerate(row) if tile.monster_walkable
                              and abs(x - self.hero.x) + abs(y - self.hero.y) == 1)
        king.hp, king.phase, king.damage_bonus = 35, 'enraged', 2
        monster_phase(self.hero, floor.game_map, floor.monsters, self.messages)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'run.json'
            save_run(run, path)
            run = load_run(path)
        floor = run.dungeon.get_floor(5)
        king = living_king(floor.monsters)
        self.assertEqual(king.smash_at, floor.downstairs)
        hp = run.player.hp
        monster_phase(run.player, floor.game_map, floor.monsters, self.messages)
        self.assertEqual(hp - run.player.hp, 11)
        _, killed = apply_damage(run.player, king, 35, 'Hit!')
        reward_kill(run.player, killed, self.messages)
        gold = run.player.gold
        drop_treasure(floor.monsters, floor.items, self.messages)
        run = run_from_data(run_to_data(run))
        floor = run.dungeon.get_floor(5)
        self.assertIsNone(living_king(floor.monsters))
        reward_kill(run.player, floor.monsters[0], self.messages)
        self.assertEqual(run.player.gold, gold)
        drop_treasure(floor.monsters, floor.items, self.messages)
        self.assertEqual(sum(i.name == 'Royal Mace +2' for i in floor.items), 1)

    def test_dies_during_windup(self):
        self.turn()
        apply_damage(self.hero, self.king, 100, 'Hit!')
        items = []
        drop_treasure(self.monsters, items, self.messages)
        self.assertIsNone(self.king.smash_at)
        self.assertEqual(self.king.phase, 'fallen')
        self.assertEqual(items[0].name, 'Royal Mace +2')

    def test_invalid_phase(self):
        run = new_run(self.hero)
        living_king(run.dungeon.get_floor(5).monsters).phase = 'on vacation'
        with self.assertRaises(SaveError):
            run_from_data(run_to_data(run))
