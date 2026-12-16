# Chapter 4 - Wands

Use Python 3.10 or newer. From this folder run

```bash
python -m pip install -r requirements-graphics.txt
python rogue.py --graphics
```

For terminal play, run `python rogue.py`. Start fresh in this folder. Save version 4 records each wand's identity and charges. Leave Chapter 3 saves in their original folder.

Every class starts with one unidentified wand. Look for `~` on the floor. Both shops sell identified wands.

- Press **z**, then the backpack number of your wand. Alternatively press **i**, the item number, and **u**.
- Choose a visible hostile monster up to six steps away, including adjacent enemies. Escape cancels before use.
- A confirmed use reveals the wand, costs a turn and one of three charges, and uses no mana. Resistance still costs a charge. The last use removes the wand.

| Wand | Effect | Gold |
| --- | --- | ---: |
| Sparks | Deals 4 to 9 damage | 24 |
| Sleep | Three actions of sleep unless immune | 18 |
| Panic | Three actions of fear | 18 |

Run `python -m unittest` for all chapter tests or `python -m unittest test_wands` for the wand tests.
