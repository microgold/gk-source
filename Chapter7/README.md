# Chapter 7 - The Boss Floor

Start a new game here. Version 7 saves allow a final floor without a downward staircase. Leave Chapter 6 saves in their own folder.

```bash
python -m pip install -r requirements-graphics.txt
python rogue.py --graphics
```

Use `python rogue.py` for terminal play. Press **q**, then **y** to save and quit.

Run `python preview_throne.py` for a terminal preview of floor 5 without touching your run. Edit `deeper_down/world/throne.txt` to redesign it. Changes apply when the floor is first built.

The shop and two supply spots are near the entrance. A third supply is on the east side. Grubnak starts alone at the center and can still call for help. Step off a flashing tile when the smash warning appears. The king awards 100 gold and 100 XP and drops the Royal Mace +2. His defeat also opens the northern treasury. Use **<** and Enter to go back upstairs. Victory comes in Chapter 8.

Run `python -m unittest` for all tests or `python -m unittest test_throne` for the new examples.
