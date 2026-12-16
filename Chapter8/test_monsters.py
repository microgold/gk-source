"""Small, reproducible encounters for Chapter 3."""

import json
import random
import unittest
from unittest.mock import patch

from deeper_down.ai import monster_phase, monster_take_turn
from deeper_down.combat import apply_damage
from deeper_down.creatures.bestiary import MONSTER_TYPES, create_monster
from deeper_down.creatures.player import Player
from deeper_down.game import try_move
from deeper_down.magic import cast_spell
from deeper_down.saving.save_error import SaveError
from deeper_down.saving.save_file import new_run, run_from_data, run_to_data
from deeper_down.world.routes import next_step
from deeper_down.world.tile import FLOOR, WALL, STAIRS_DOWN


def board(*rows):
    return [[WALL if cell == '#' else FLOOR for cell in row] for row in rows]


def spawn(name, x, y):
    template = next(entry for entry in MONSTER_TYPES if entry['name'] == name)
    return create_monster(template, x, y, 2)


class BehaviorTests(unittest.TestCase):
    def setUp(self):
        self.hero = Player(1, 1)
        self.tiles = board('#######', '#.....#', '#######')
        self.messages = []

    def act(self, monster):
        monster_take_turn(monster, self.hero, self.tiles, [monster], self.messages)

    def test_turn_the_corner(self):
        self.tiles = board('#######', '#.....#', '#####.#', '#####.#', '#######')
        self.hero.x = 5
        rat = spawn('Giant Rat', 1, 1)
        self.act(rat)
        self.assertEqual(rat.last_seen, (5, 1))
        self.hero.y = 3
        for x in (3, 4, 5):
            self.act(rat)
            self.assertEqual((rat.x, rat.y), (x, 1))
        self.act(rat)
        self.assertEqual((rat.x, rat.y), (5, 2))

    def test_unseen_and_invisible(self):
        self.tiles = board('#######', '#..#..#', '#.....#', '#######')
        rat = spawn('Giant Rat', 5, 1)
        self.act(rat)
        self.assertEqual((rat.x, rat.y), (5, 1))
        self.tiles[1][3] = FLOOR
        self.act(rat)
        self.hero.invisible_turns = 5
        self.hero.y = 2
        self.act(rat)
        self.assertEqual(rat.last_seen, (1, 1))
        for _ in range(4):
            self.act(rat)
        self.assertIsNone(rat.last_seen)
        self.assertEqual((rat.x, rat.y), (1, 1))

    def test_detour_and_blockers(self):
        tiles = board('#######', '#.#...#', '#.#.#.#', '#...#.#', '#######')
        start, goal = (1, 1), (5, 1)
        self.assertEqual(next_step(start, goal, tiles, {goal}), (1, 2))
        self.assertIsNone(next_step(start, goal, tiles, {(2, 3)}))
        tiles[3][2] = STAIRS_DOWN
        self.assertIsNone(next_step(start, goal, tiles, set()))

    def test_warrior_closes_and_hits(self):
        archer = spawn('Goblin Archer', 3, 1)
        self.act(archer)
        self.assertEqual((archer.x, archer.arrows), (4, 4))
        with patch('random.randint', return_value=1):
            for _ in range(2):
                self.assertTrue(try_move(self.hero, self.tiles, [archer], [], 1, 0, []))
                self.act(archer)
        self.assertEqual((self.hero.x, archer.x, archer.arrows), (3, 4, 3))
        # Even with the cooldown expired and a free exit, stay in melee.
        self.act(archer)
        self.assertEqual((archer.x, archer.arrows), (4, 3))
        hp = archer.hp
        with patch('random.randint', side_effect=[18, 1]):
            self.assertTrue(try_move(self.hero, self.tiles, [archer], [], 1, 0, []))
        self.assertLess(archer.hp, hp)

    def test_warrior_catches_wounded_goblin(self):
        goblin = spawn('Goblin', 2, 1)
        goblin.hp = 3
        self.act(goblin)
        self.assertEqual(goblin.x, 3)
        self.assertTrue(try_move(self.hero, self.tiles, [goblin], [], 1, 0, []))
        self.act(goblin)
        self.assertEqual(goblin.x, 3)
        with patch('random.randint', side_effect=[18, 1, 4]):
            self.assertTrue(try_move(self.hero, self.tiles, [goblin], [], 1, 0, []))
        self.assertFalse(goblin.alive)

    def test_retreat_interval(self):
        self.tiles = board('#########', '#.......#', '#########')
        for name in ('Goblin Archer', 'Goblin'):
            with self.subTest(name=name):
                self.hero.x = 1
                m = spawn(name, 4, 1)
                m.hp = 1
                for expected in (2, 1, 0, 2):
                    self.hero.x = m.x - 2
                    self.act(m)
                    self.assertEqual(m.retreat_cooldown, expected)
                if name == 'Goblin Archer':
                    self.assertEqual(m.arrows, 2)

    def test_archer_with_no_exit(self):
        archer = spawn('Goblin Archer', 3, 1)
        self.tiles[1][4] = WALL
        self.act(archer)
        self.assertEqual((archer.arrows, archer.retreat_cooldown), (3, 0))

    def test_fear_overrides_voluntary_retreat_cooldown(self):
        archer = spawn('Goblin Archer', 2, 1)
        archer.retreat_cooldown = 2
        archer.fear_turns = 2
        self.act(archer)
        self.act(archer)
        self.assertEqual((archer.x, archer.arrows), (4, 4))

    def test_wounded_goblin_and_skeleton(self):
        goblin = spawn('Goblin', 3, 1)
        goblin.hp = goblin.max_hp // 3
        self.act(goblin)
        self.assertEqual(goblin.x, 4)
        skeleton = spawn('Skeleton', 3, 1)
        skeleton.hp = 1
        self.act(skeleton)
        self.assertEqual((skeleton.x, skeleton.search_left), (2, 16))
        skeleton.fear_turns = 1
        self.act(skeleton)
        self.assertEqual(skeleton.x, 3)

    def test_give_rat_another_strategy(self):
        rat = spawn('Giant Rat', 3, 1)
        rat.strategy = 'timid'
        rat.hp = 1
        self.act(rat)
        self.assertEqual(rat.x, 4)

    def test_slime(self):
        slime = spawn('Green Slime', 3, 1)
        actors = [slime]
        xp = slime.xp
        apply_damage(self.hero, slime, 3, 'Ouch')
        monster_phase(self.hero, self.tiles, actors, [])
        self.assertEqual([m.hp for m in actors], [6, 5])
        self.assertEqual([m.x for m in actors], [3, 2])
        self.assertEqual(sum(m.xp for m in actors), xp)
        self.assertEqual(actors[1].gold_range, (0, 0))
        apply_damage(self.hero, slime, 1, 'Ouch')
        monster_phase(self.hero, self.tiles, actors, [])
        self.assertEqual(len(actors), 2)

    def test_lethal_or_no_room(self):
        for damage in (1, 14):
            slime = spawn('Green Slime', 2, 1)
            actors = [slime]
            self.tiles[1][3] = STAIRS_DOWN
            apply_damage(self.hero, slime, damage, 'Ouch')
            monster_phase(self.hero, self.tiles, actors, [])
            self.assertEqual(len(actors), 1)

    def test_fireball(self):
        hero = Player(1, 1, 'Wizard')
        hero.spells.append('Fireball')
        actors = [spawn('Green Slime', 4, 1)]
        with patch('random.randint', return_value=2):
            self.assertTrue(cast_spell(hero, 'Fireball', actors[0], self.tiles, actors, []))
        monster_phase(hero, self.tiles, actors, [])
        self.assertEqual([m.hp for m in actors], [5, 5])

    def test_blocked_search_expires(self):
        rat = spawn('Giant Rat', 5, 1)
        self.act(rat)
        self.tiles[1][3] = WALL
        for _ in range(rat.memory):
            self.act(rat)
        self.assertEqual((rat.x, rat.y), (4, 1))
        self.assertIsNone(rat.last_seen)
        self.assertEqual(rat.search_left, 0)

    def test_charmed_archer_splits_slime(self):
        archer = spawn('Goblin Archer', 2, 1)
        archer.charm_turns = 2
        slime = spawn('Green Slime', 5, 1)
        actors = [archer, slime]
        with patch('random.randint', side_effect=[15, 3]):
            monster_phase(self.hero, self.tiles, actors, self.messages)
        self.assertEqual([m.x for m in actors], [2, 5, 4])
        self.assertEqual([m.hp for m in actors[1:]], [6, 5])
        self.assertEqual((archer.arrows, archer.charm_turns), (3, 1))

    def test_resume_search(self):
        random.seed(42)
        run = new_run(self.hero)
        floor = run.dungeon.get_floor(1)
        monster = floor.monsters[0]
        monster.retreat_cooldown = 2
        monster.last_seen = floor.entrance
        monster.search_left = 3
        data = json.loads(json.dumps(run_to_data(run)))
        restored = run_from_data(data).dungeon.get_floor(1).monsters[0]
        self.assertEqual(restored.last_seen, floor.entrance)
        self.assertEqual(restored.search_left, 3)
        self.assertEqual(restored.strategy, monster.strategy)
        self.assertEqual(restored.retreat_cooldown, 2)
        raw = data['dungeon']['floors'][0]['monsters'][0]
        raw['retreat_cooldown'] = -1
        with self.assertRaises(SaveError):
            run_from_data(data)
        del raw['retreat_cooldown']
        legacy = run_from_data(data).dungeon.get_floor(1).monsters[0]
        self.assertEqual(legacy.retreat_cooldown, 0)
        data['dungeon']['floors'][0]['monsters'][0]['strategy'] = 'unknown'
        with self.assertRaises(SaveError):
            run_from_data(data)
