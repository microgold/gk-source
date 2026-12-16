"""Tests for claiming victory, persistence and high scores."""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from deeper_down import config, game, screen
from deeper_down.boss import living_king
from deeper_down.combat import apply_damage, reward_kill
from deeper_down.creatures.player import Player
from deeper_down.ending import CROWN, VICTORY, exit_open, reached_exit
from deeper_down.saving.save_file import load_run, new_run, save_run
from deeper_down.world.tile import WALL
from deeper_down.scores import Score, high_scores, save_score


class VictoryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.save = Path(folder.name) / 'save.json'
        self.scores = Path(folder.name) / 'scores.txt'
        files = patch.multiple(config, SAVE_FILE=self.save, SCORE_FILE=self.scores)
        files.start()
        self.addCleanup(files.stop)
        self.hero = Player(0, 0)
        self.hero.level = 3
        self.run = new_run(self.hero)

    def play(self, keys):
        output = io.StringIO()
        with patch.object(screen, 'clear_screen'), redirect_stdout(output), \
                patch.object(screen, 'get_key', side_effect=keys):
            game.game_loop(self.run)
        return output.getvalue()

    def defeat_king(self):
        floor = self.run.dungeon.get_floor(config.FINAL_DEPTH)
        self.hero.max_depth_reached = self.hero.depth = config.FINAL_DEPTH
        self.hero.x, self.hero.y = floor.upstairs
        king = living_king(floor.monsters)
        self.assertFalse(exit_open(floor))
        self.assertFalse(floor.game_map[0][20].walkable)
        _, killed = apply_damage(self.hero, king, 100, 'Hit')
        reward_kill(self.hero, killed, [])
        floor.resolve_boss([])

    def test_v_no_longer_finishes(self):
        self.defeat_king()
        self.play('vqy')
        self.assertTrue(self.save.exists())
        self.assertFalse(self.scores.exists())

    def test_walk_out_after_reloading(self):
        self.defeat_king()
        self.hero.x, self.hero.y = 20, 5
        self.play('wwwwqy')
        self.assertFalse(self.scores.exists())
        self.run = load_run()
        player = self.run.player
        self.assertEqual((player.x, player.y), (20, 1))
        player.poison_turns = player.hp = 1
        with patch.object(game, 'monster_phase') as phase:
            output = self.play('w')
        phase.assert_not_called()
        self.assertEqual(player.hp, 1)
        self.assertIn(CROWN.splitlines()[4], output)
        self.assertIn(VICTORY.splitlines()[0], output)
        self.assertIn('5,700', output)
        self.assertFalse(self.save.exists())
        self.assertEqual(high_scores(), [Score('Victory', 'Warrior', 5, 100, 100)])

    def test_old_save_opens_exit(self):
        self.defeat_king()
        floor = self.run.dungeon.get_floor(5)
        floor.game_map[0][20] = WALL
        save_run(self.run)
        restored = load_run().dungeon.get_floor(5)
        tile = restored.game_map[0][20]
        self.assertEqual(tile.symbol, 'X')
        self.assertTrue(tile.walkable)
        self.assertFalse(tile.monster_walkable)

    def test_return_upstairs(self):
        self.defeat_king()
        floor = self.run.dungeon.get_floor(5)
        fourth = self.run.dungeon.travel(self.hero, floor, [])
        self.assertEqual(self.hero.depth, 4)
        self.assertFalse(reached_exit(self.hero, fourth))
        self.assertTrue(exit_open(floor))

    def test_death_after_battle(self):
        self.defeat_king()
        self.hero.hp = self.hero.poison_turns = 1
        output = self.play('.')
        self.assertIn('THE EXPEDITION IS OVER', output)
        self.assertFalse(reached_exit(self.hero, self.run.dungeon.get_floor(5)))
        self.assertEqual(high_scores()[0].points, 700)
        self.assertFalse(self.save.exists())

    def test_score_order_and_legacy(self):
        self.scores.write_text('1\n4,99\ninvalid\n2,-1\n')
        self.assertEqual(high_scores()[0].points, 499)
        for gold in range(5):
            save_score(Score('Fallen', 'Wizard', 5, gold, 100))
        self.assertEqual([s.points for s in high_scores()], [604, 603, 602, 601, 600])

    def test_unwritable_score_file(self):
        self.defeat_king()
        with patch.object(game, 'save_score', side_effect=OSError):
            self.hero.x, self.hero.y = 20, 1
            output = self.play('w')
        self.assertIn('Could not record', output)
        self.assertIn('5,700', output)
