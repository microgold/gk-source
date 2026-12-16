# Chapter 5 - Status Effects

Start a fresh run here. Save version 5 includes status counters. Keep earlier runs in their own chapter folders.

```bash
python -m pip install -r requirements-graphics.txt
python rogue.py --graphics
```

Run `python rogue.py` for terminal play. Press **q**, then **y** to save and quit.

- Giant Spiders (`S`) can appear from floor 2. A bite that hits and leaves you alive starts or refreshes three turns of poison. You lose 1 HP after each completed action. Escape from a menu costs nothing.
- Antidotes (`!`) cost 5 gold at either shop and can appear as loot. Use **i**, the item number, then **u**. A cure takes effect before poison damage.
- Use **z** to choose a wand and a monster. Frost costs 24 gold and deals 2 to 4 cold damage and freezes for three actions. Confusion costs 18 gold and makes a monster wander for three actions. Both can also appear as unidentified wands.
- Check the top of the window or the terminal stats for player counters. The target menus show monster counters. Sleep, frost, fear and confusion resolve in that order, one at a time.

Run `python -m unittest` for all tests or `python -m unittest test_status` for the new examples. See `deeper_down/status.py` for counters and `deeper_down/ai.py` for monster turn order.
