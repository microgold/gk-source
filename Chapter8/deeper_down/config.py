"""Settings shared by every part of the game.

Nothing in here imports from the rest of the package, so any module can
import it without creating a loop.
"""

from pathlib import Path

# The project folder (the one holding rogue.py), not this package folder.
# Saves and high scores stay where Book II kept them.
ROOT = Path(__file__).resolve().parent.parent
SAVE_FILE = ROOT / 'saved_run.json'
SCORE_FILE = ROOT / 'high_scores.txt'
SAVE_VERSION = 7
FINAL_DEPTH = 5
AUTOSAVE_TURNS = 20

WIDTH = 40
HEIGHT = 20
INVENTORY_CAPACITY = 9
ANIMATE_SPELLS = True
MISSILE_FRAME_SECONDS = 0.15
MISSILE_IMPACT_SECONDS = 0.35
STAT_POTION_CHANCE = 0.03
STAT_CAP = 18
STAT_NAMES = ('constitution', 'strength', 'dexterity', 'intelligence')
