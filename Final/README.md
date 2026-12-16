# Chapter 8 - Winning the Game

Start here for the complete game. Launch it from this folder.

```bash
python -m pip install -r requirements-graphics.txt
python rogue.py --graphics
```

Use `python rogue.py` for terminal play. A new game starts on floor 1. For a Chapter 7 character, use a copy of the version 7 save in this folder. Victory and death remove the active save. Keep the original in Chapter 7.

Defeat Grubnak on floor 5 and survive the turn. Collect the Royal Mace +2 if you wish, then head north through the treasury. Stepping onto the gold **X** immediately ends the run and displays the victory screen. The **<** stairs still lead to floor 4. You can still die while exploring. Pressing **Q** and then **Y** saves and quits without recording a score.

The Hall of Heroes shows the top five runs from `high_scores.txt`. Each score includes 100 points per floor of maximum depth, total XP, remaining gold and a 5,000-point bonus for victory.

## Preview and test

```bash
python preview_victory.py --graphics
python preview_victory.py
python preview_throne.py
python -m unittest
```

The victory previews use sample results and leave your saves and high scores alone. In the Pygame preview, press Enter or Escape to close.
