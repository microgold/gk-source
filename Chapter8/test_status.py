"""Chapter 5 timing, combat, inventory and persistence checks."""

import io
import json
import random
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from deeper_down import game, screen
from deeper_down.ai import monster_take_turn
from deeper_down.combat import apply_damage, attack
from deeper_down.creatures.bestiary import MONSTER_TYPES, create_monster
from deeper_down.creatures.player import Player
from deeper_down.items.backpack import use_item
from deeper_down.items.catalog import create_item
from deeper_down.saving.save_error import SaveError
from deeper_down.saving.save_file import new_run, run_from_data, run_to_data
from deeper_down.status import PLAYER_EFFECTS, poison_tick, refresh, status_text
from deeper_down.wands import confuse, frost, panic, sleep
from deeper_down.world.store import Store
from deeper_down.world.tile import FLOOR, STAIRS_DOWN, WALL


def spawn(name):
    entry = next(t for t in MONSTER_TYPES if t['name'] == name)
    return create_monster(entry, 2, 1, 2)


class StatusTests(unittest.TestCase):
    def setUp(self):
        self.hero = Player(1, 1)
        self.enemy = spawn('Goblin')
        self.tiles = [[WALL] * 6, [WALL] + [FLOOR] * 4 + [WALL], [WALL] * 6]
        self.messages = []

    def act(self):
        monster_take_turn(self.enemy, self.hero, self.tiles, [self.enemy], self.messages)

    def test_spider_bite(self):
        spider = spawn('Giant Spider')
        with patch('random.randint', return_value=1):
            attack(spider, self.hero)
        self.assertEqual(self.hero.poison_turns, 0)
        with patch('random.randint', side_effect=[18, 1, 18, 1]):
            attack(spider, self.hero)
            poison_tick(self.hero, self.messages)
            attack(spider, self.hero)
        self.assertEqual(self.hero.poison_turns, 3)
        hp = self.hero.hp
        for _ in range(4):
            poison_tick(self.hero, self.messages)
        self.assertEqual(self.hero.hp, hp - 3)
        self.assertEqual(self.hero.poison_turns, 0)

    def test_shop_offers(self):
        for depth in (1, 5):
            hero = Player(1, 1)
            store = Store(1, 1, depth)
            hero.gold = 47
            for name, price in [('Antidote', 5), ('Wand of Frost', 24),
                                ('Wand of Confusion', 18)]:
                index = next(i for i, entry in enumerate(store.stock) if entry['name'] == name)
                self.assertEqual(store.stock[index]['price'], price)
                self.assertTrue(store.purchase(hero, index, self.messages))
                self.assertEqual(hero.inventory[-1].base_name, name)
            self.assertEqual(hero.gold, 0)

    def test_antidote(self):
        self.hero.inventory.append(create_item('Antidote'))
        self.assertFalse(use_item(self.hero, 1, self.messages))
        self.hero.poison_turns = 1
        self.hero.hp = 1
        self.assertTrue(use_item(self.hero, 1, self.messages))
        poison_tick(self.hero, self.messages)
        self.assertEqual((self.hero.hp, self.hero.poison_turns), (1, 0))

    def test_priority(self):
        m = self.enemy
        for effect in (confuse, panic, frost, sleep):
            effect(self.hero, m, self.messages)
        for _ in range(3):
            self.act()
        self.assertEqual((m.sleep_turns, m.frozen_turns, m.fear_turns, m.confused_turns),
                         (0, 3, 3, 3))
        self.act()
        self.act()
        self.act()
        self.assertEqual((m.x, m.frozen_turns, m.fear_turns), (2, 0, 3))
        self.act()
        self.assertEqual((m.x, m.fear_turns, m.confused_turns), (3, 2, 3))
        self.act()
        self.act()
        self.act()
        self.assertEqual((m.x, m.confused_turns), (3, 2))

    def test_damage_wakes_but_does_not_thaw(self):
        sleep(self.hero, self.enemy, [])
        frost(self.hero, self.enemy, [])
        self.assertEqual(self.enemy.sleep_turns, 0)
        self.assertIn(self.enemy.max_hp - self.enemy.hp, (2, 3, 4))
        apply_damage(self.hero, self.enemy, 1, 'Hit')
        self.act()
        self.assertEqual((self.enemy.sleep_turns, self.enemy.frozen_turns), (0, 2))
        self.assertEqual(self.hero.hp, self.hero.max_hp)

    def test_frost_kill(self):
        self.enemy.hp = 2
        frost(self.hero, self.enemy, self.messages)
        self.assertFalse(self.enemy.alive)
        self.assertEqual(self.enemy.frozen_turns, 0)
        self.assertEqual(self.hero.xp, self.enemy.xp)
        self.assertGreater(self.hero.gold, 0)

    def test_confusion_trapped(self):
        self.tiles[1][3] = STAIRS_DOWN
        confuse(self.hero, self.enemy, [])
        self.act()
        self.assertEqual(self.enemy.x, 2)
        self.assertEqual(self.hero.hp, self.hero.max_hp)
        self.assertEqual(self.enemy.confused_turns, 2)

    def test_archer_can_neither_move_nor_shoot_when_frozen(self):
        self.enemy = spawn('Goblin Archer')
        self.enemy.x = 4
        frost(self.hero, self.enemy, [])
        self.act()
        self.act()
        self.act()
        self.assertEqual((self.enemy.x, self.enemy.arrows), (4, 4))
        self.act()
        self.assertEqual(self.enemy.arrows, 3)

    def test_status_line_and_refresh(self):
        self.hero.invisible_turns = 2
        self.hero.strength_turns = 5
        refresh(self.hero, 'poison_turns', 3)
        refresh(self.hero, 'poison_turns', 1)
        self.assertEqual(status_text(self.hero, PLAYER_EFFECTS),
                         'Poisoned (3)  Invisible (2)  Strength (5)')

    def test_paid_turns_only(self):
        run = new_run(self.hero)
        self.hero.poison_turns = 3
        with patch.object(game, 'save_run'), patch.object(game, 'monster_phase') as phase, \
                patch.object(screen, 'clear_screen'), redirect_stdout(io.StringIO()), \
                patch.object(screen, 'get_key', side_effect='i\x1bz\x1bqn.qy'):
            game.game_loop(run)
        self.assertEqual(phase.call_count, 1)
        self.assertEqual(self.hero.poison_turns, 2)

    def test_poison_death_before_monsters(self):
        run = new_run(self.hero)
        self.hero.poison_turns = self.hero.hp = 1
        with patch.object(game, 'save_run'), patch.object(game, 'delete_save') as delete, \
                patch.object(game, 'monster_phase') as phase, patch.object(game, 'save_score'), \
                patch.object(screen, 'clear_screen'), redirect_stdout(io.StringIO()), \
                patch.object(screen, 'get_key', side_effect='.'):
            game.game_loop(run)
        delete.assert_called_once()
        phase.assert_not_called()
        self.assertEqual(self.hero.killer, 'poison')

    def test_save_and_validate(self):
        random.seed(42)
        run = new_run(self.hero)
        self.hero.poison_turns = 2
        m = run.dungeon.get_floor(1).monsters[0]
        m.frozen_turns, m.confused_turns, m.venom = 1, 3, 3
        data = json.loads(json.dumps(run_to_data(run)))
        restored = run_from_data(data)
        self.assertEqual(restored.player.poison_turns, 2)
        actor = restored.dungeon.get_floor(1).monsters[0]
        self.assertEqual((actor.frozen_turns, actor.confused_turns, actor.venom), (1, 3, 3))
        data['dungeon']['floors'][0]['monsters'][0]['confused_turns'] = -1
        with self.assertRaises(SaveError):
            run_from_data(data)
