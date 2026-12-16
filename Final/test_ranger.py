"""Run with python -m unittest test_ranger from the Chapter2 folder."""
import io
import random
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from deeper_down import screen
from deeper_down.ai import monster_take_turn
from deeper_down.creatures.bestiary import MONSTER_TYPES, create_monster
from deeper_down.creatures.player import Player
from deeper_down.items.backpack import equip_item, pick_up_item
from deeper_down.items.catalog import create_item
from deeper_down.ranged import in_range, ranged_turn
from deeper_down.saving.save_file import new_run, run_from_data, run_to_data
from deeper_down.world.store import Store
from deeper_down.world.tile import FLOOR, WALL


class RangerTests(unittest.TestCase):
    def setUp(self):
        self.hero = Player(1, 1, 'Ranger')
        self.board = [[FLOOR] * 10 for _ in range(4)]
        entry = next(m for m in MONSTER_TYPES if m['name'] == 'Goblin Archer')
        self.enemy = create_monster(entry, 5, 1, 2)
        self.messages = []

    def fire(self, key='1'):
        with patch.object(screen, 'clear_screen'), patch.object(screen, 'get_key', return_value=key), redirect_stdout(io.StringIO()):
            return ranged_turn(self.hero, self.board, [self.enemy], self.messages)

    def test_classes(self):
        for name in ('Rogue', 'Warrior', 'Wizard'):
            self.hero = Player(1, 1, name)
            self.assertFalse(self.fire())
            self.assertIsNone(self.hero.equipment['bow'])
            self.assertEqual(self.hero.arrows, 0)
            items = [create_item('Longbow', 1, 1), create_item('12 Arrows', 1, 1)]
            for _ in range(2):
                self.assertTrue(pick_up_item(self.hero, items, self.messages))
            self.assertTrue(equip_item(self.hero, 1, self.messages))
            with patch('random.randint', return_value=1):
                self.assertTrue(self.fire())
            self.assertEqual(self.hero.arrows, 11)

    def test_bow_bonuses(self):
        bow = create_item('Longbow', magic_bonus=1)
        for name, bonuses in [('Ranger', (7, 2)), ('Rogue', (4, 1)),
                              ('Warrior', (1, 1)), ('Wizard', (2, 1))]:
            self.assertEqual(Player(1, 1, name).bow_bonuses(bow), bonuses)

    def test_legacy_save_and_purchase(self):
        run = new_run(Player(0, 0, 'Wizard'))
        data = run_to_data(run)
        del data['player']['equipment']['bow']
        run = run_from_data(data)
        hero = run.player
        self.assertIsNone(hero.equipment['bow'])
        hero.gold = 46
        shop = Store(1, 1, 1)
        for name in ('Longbow', '12 Arrows'):
            index = next(i for i, offer in enumerate(shop.stock) if offer['name'] == name)
            self.assertTrue(shop.purchase(hero, index, self.messages))
        self.assertTrue(equip_item(hero, len(hero.inventory) - 1, self.messages))
        restored = run_from_data(run_to_data(run)).player
        self.assertEqual(restored.equipment['bow'].name, 'Longbow')
        self.assertEqual((restored.arrows, restored.gold), (12, 0))

    def test_no_cost(self):
        self.assertFalse(self.fire('\x1b'))
        self.board[1][3] = WALL
        self.assertFalse(self.fire())
        self.board[1][3] = FLOOR
        self.enemy.charm_turns = 2
        self.assertFalse(self.fire())
        self.enemy.charm_turns = 0
        self.hero.equipment['bow'] = None
        self.assertFalse(self.fire())
        self.assertEqual(self.hero.arrows, 12)
        self.hero.equipment['bow'] = self.hero.inventory[1]
        self.hero.arrows = 0
        self.assertFalse(self.fire())

    def test_range(self):
        self.enemy.x = 2
        self.assertFalse(self.fire())
        self.enemy.x = 7
        self.assertFalse(self.fire())
        self.hero.inventory.append(create_item('Longbow'))
        self.assertTrue(equip_item(self.hero, 2, self.messages))
        self.assertTrue(in_range(self.hero, self.enemy, 7, self.board))
        self.assertEqual(self.hero.equipment['weapon'].name, 'Short Sword')
        self.assertTrue(self.fire())

    def test_miss_and_critical(self):
        self.enemy.hp = self.enemy.max_hp = 13
        hp = self.enemy.hp
        with patch('random.randint', return_value=1):
            self.assertTrue(self.fire())
        self.assertEqual(self.enemy.hp, hp)
        with patch('random.randint', side_effect=[20, 4]):
            self.assertTrue(self.fire())
        self.assertEqual(self.enemy.hp, hp - 10)
        self.assertEqual(self.hero.arrows, 10)
        with patch('random.randint', side_effect=[18, 3, 4]):
            self.assertTrue(self.fire())
        self.assertFalse(self.enemy.alive)
        self.assertEqual(self.hero.xp, self.enemy.xp)
        self.assertFalse(self.fire())

    def test_browse_shop_and_buy_arrows(self):
        for depth in (1, 5):
            with self.subTest(depth=depth):
                hero = Player(1, 1, 'Ranger')
                hero.gold = 6
                store = Store(1, 1, depth)
                with patch.object(screen, 'clear_screen'), \
                        patch.object(screen, 'get_key', side_effect=['1', '\r']), \
                        redirect_stdout(io.StringIO()) as output:
                    self.assertTrue(store.browse(hero, []))
                self.assertIn('Backpack: 2/9', output.getvalue())
                self.assertEqual((hero.gold, hero.arrows), (0, 24))

    def test_full_backpack_names_item_and_leaves_it_on_floor(self):
        self.hero.inventory.extend(create_item('Health Potion') for _ in range(7))
        potion = create_item('Health Potion', 1, 1)
        items = [potion]
        self.assertFalse(pick_up_item(self.hero, items, self.messages))
        self.assertEqual(self.messages, ["Your backpack is full. You can't pick up Health Potion."])
        self.assertEqual(items, [potion])
        self.assertEqual((potion.x, potion.y), (1, 1))

    def test_quiver(self):
        self.hero.inventory.extend(create_item('Health Potion') for _ in range(7))
        store = Store(1, 1, 1)
        self.hero.gold = 6
        self.assertTrue(store.purchase(self.hero, 0, self.messages))
        self.assertEqual(self.hero.gold, 0)
        self.assertTrue(pick_up_item(self.hero, [create_item('12 Arrows', 1, 1)], self.messages))
        self.assertEqual(self.hero.arrows, 36)
        self.assertEqual(len(self.hero.inventory), 9)

    def test_monster(self):
        def turn():
            monster_take_turn(self.enemy, self.hero, self.board, [self.enemy], self.messages)
        self.hero.invisible_turns = 2
        turn()
        self.assertEqual(self.enemy.arrows, 4)
        self.hero.invisible_turns = 0
        with patch('random.randint', return_value=1):
            for _ in range(4):
                turn()
        self.assertEqual(self.enemy.arrows, 0)
        self.assertEqual(self.enemy.x, 5)
        turn()
        self.assertEqual(self.enemy.x, 4)

    def test_resume(self):
        random.seed(12)
        run = new_run(self.hero)
        self.hero.arrows = 7
        floor = run.dungeon.get_floor(2)
        self.enemy.x, self.enemy.y = floor.monsters[0].x, floor.monsters[0].y
        self.enemy.arrows = 2
        floor.monsters[0] = self.enemy
        saved = run_from_data(run_to_data(run))
        self.assertEqual(saved.player.arrows, 7)
        self.assertIs(saved.player.equipment['bow'], saved.player.inventory[1])
        archer = saved.dungeon.get_floor(2).monsters[0]
        self.assertEqual((archer.arrows, archer.reach), (2, 5))
