# Chapter 6 - Long Live the Goblin King

Start a fresh run in this folder. Save version 6 remembers the boss phase and the square Grubnak is aiming at. Keep earlier saves in their own chapter folders.

```bash
python -m pip install -r requirements-graphics.txt
python rogue.py --graphics
```

Run `python rogue.py` for terminal play. Press **q**, then **y** to save and quit.

Find the gold **K** near the downstairs on floor 5. Watch the upper right for Grubnak's health and phase. When **MOVE!** appears, step off the flashing red square or interrupt the attack with Frost. It deals 2 to 4 cold damage and freezes for three enemy actions, giving you two follow-up turns. Look for the Royal Mace +2 where he falls and press **g** to pick it up.

The staircase still works in this chapter. The throne room comes next.

Run `python -m unittest` for the full suite or `python -m unittest test_boss` to try the encounter rules without traveling five floors. See `deeper_down/boss.py` for the state machine.
