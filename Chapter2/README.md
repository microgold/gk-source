# Chapter 2 - Ranged Combat

Use Python 3.10 or newer. Run these commands from this folder.

```bash
python -m pip install -r requirements-graphics.txt
python rogue.py --graphics
```

For the terminal, run `python rogue.py`. Start a new run here. Chapter 2 uses save version 2 and keeps its own scores and save beside `rogue.py`. Leave older saves in their original chapters.

Choose **4** and press **Enter** for a Ranger. Press **f** to see eligible enemies, then a number to fire or **Escape** to cancel. With more than nine targets, use **n** and **p** to change pages. Walk into an adjacent enemy for melee.

Every class can collect arrows, equip bows, and fire. Only the Ranger gets +2 to hit and +1 damage with bows. The Ranger starts with 12 arrows and a shortbow (distance 2-5). Shops sell 12 arrows for 6 gold and a longbow (distance 2-7) for 40. Use **i**, the item number, then **u** to equip a new bow. The letter **a** marks a Goblin Archer, eligible from floor 2.

Run `python -m unittest test_ranger` for the chapter checks or `python check_bestiary.py` to list monsters by floor.
