# Chapter 3 - Monsters That Think

Start a fresh run in this folder. Keep Chapter 2 saves in their original folder. This chapter uses save version 3.

```bash
python -m pip install -r requirements-graphics.txt
python rogue.py --graphics
```

Run `python rogue.py` for the terminal. Press **q**, then **y** to save and quit. To run all tests, use `python -m unittest`.

- Most enemies search for five turns after losing sight of you. Skeletons search for up to sixteen. Turning a corner can still shake a pursuer.
- Goblins try to retreat at one-third health or below. Goblin Archers with arrows can back up at distance two and fight in melee at distance one. After a voluntary retreat, each monster must wait two actions before retreating again. Magical fear bypasses that limit.
- Green Slimes (`j`) appear from floor 2 and can split once after surviving damage. Both halves wait until the next phase.

To experiment, change a template's `strategy` in `deeper_down/creatures/bestiary.py`. The choices in `deeper_down/strategies.py` are `chase`, `timid`, and `archer`. An archer also needs `reach` and `arrows`. Use `memory` for search turns and `splits` for the on-damage reaction. Changes apply to newly created monsters.
