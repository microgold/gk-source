# The Deeper Down: Source Code for Book III

This is the source code for *Build Your Own RPG Dungeon Crawler in Python III* by Mike Gold. Each numbered chapter folder holds a complete, playable copy of the game as it stands at that point in the book.

## What You Need

Python 3.10 or newer, plus two libraries.

```bash
python -m pip install colorama pygame
```

Each folder also has a `requirements-graphics.txt` if you'd rather install from that.

```bash
python -m pip install -r requirements-graphics.txt
```

## Play the Finished Game

Open `Final` for the latest game. It starts as an independent copy of `Chapter8`, so we can add features here while keeping `Chapter8` as the version in the book.

```bash
cd Final
python rogue.py --graphics
python rogue.py
```

The first command opens the Pygame window. The second plays in the terminal. Defeat Grubnak the Goblin King on floor 5, then walk out through the gold **X** above his treasury to win. The giant rat will do its best to stop you.

## The Folders

| Folder | Where it fits | What's new |
| --- | --- | --- |
| `Chapter00` | Starting game | Book II's game split into the `deeper_down` package. Three monsters, no way to win. |
| `Chapter1` | Monsters as Data | The bestiary, the Cave Beetle and the Wight. |
| `Chapter2` | Ranged Combat | The Ranger, bows, arrows and the Goblin Archer. |
| `Chapter3` | Monsters That Think | Strategies, memory, path finding and the Green Slime. |
| `Chapter4` | Wands | Sparks, Sleep and Panic, with charges and unidentified wands. |
| `Chapter5` | Status Effects | The Giant Spider, poison, antidotes, Frost and Confusion. |
| `Chapter6` | Long Live the Goblin King | Grubnak, his phases and his smash attack. |
| `Chapter7` | The Boss Floor | The throne room on floor 5, drawn in a text file. |
| `Chapter8` | Winning the Game | The exit, the victory screen and the Hall of Heroes. |
| `Final` | Latest playable version | Future changes build on the complete Chapter 8 game. |

Each chapter in the book ends with a "Files Changed in This Chapter" table that lists exactly what differs from the previous folder.

## Following Along

1. Copy `Chapter00` to a folder of your own. That's your working copy.
2. Make the changes as you read each chapter.
3. When something doesn't behave the way the book says, compare your copy with the folder for that chapter.

To work through Chapter 3, for example, start from a copy of `Chapter2` and use `Chapter3` to check your work. Leave the numbered folders as they are, so you always have a working version to compare against.

## Saves and High Scores

Each folder keeps its own `saved_run.json` and `high_scores.txt` beside `rogue.py`. Most chapters change what goes into the save, so a run saved in one folder usually won't load in the next. Start a new character when you move to a new chapter.

Press **q**, then **y** to save and quit. Any other key at the prompt keeps you in the game without spending a turn. Death or victory removes the save. To keep a save somewhere else, pass its location.

```bash
python rogue.py --graphics --save my_run.json
```

## Tests and Previews

From Chapter 2 onward, each folder includes tests for that chapter's features. Run them from inside the chapter folder.

```bash
cd Chapter8
python -m unittest
```

A few folders also have small programs that show you something without playing through the dungeon.

| Program | First folder | What it shows |
| --- | --- | --- |
| `check_bestiary.py` | `Chapter1` | The monsters eligible on floors 1 to 3 and their stats. |
| `preview_throne.py` | `Chapter7` | The throne room and its randomly chosen supplies. |
| `preview_victory.py` | `Chapter8` | The victory screen with sample scores. Add `--graphics` for the Pygame version. |

None of these programs touch your saved game or your high scores.

## If Something Goes Wrong

- **`ModuleNotFoundError: No module named 'pygame'` or `'colorama'`.** Install the libraries with the `pip` command above, using the same Python you use to run the game.
- **The tests report "Ran 0 tests."** Change into the chapter folder before running `python -m unittest`.
- **"Unsupported save version."** That save came from a different chapter. Start a new character, or go back to the folder that made it.
