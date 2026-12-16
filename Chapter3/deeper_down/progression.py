"""Stats, experience, and leveling up."""

from copy import copy

from . import screen
from .config import STAT_CAP, STAT_NAMES
from .spellbook import WIZARD_SPELL_LEVELS


def stat_modifier(score):
    return score - 10


XP_THRESHOLDS = [0, 50, 120, 220, 350, 520, 750]


def xp_for_next_level(level):
    if level < len(XP_THRESHOLDS):
        return XP_THRESHOLDS[level]
    return XP_THRESHOLDS[-1] + (level - len(XP_THRESHOLDS) + 1) * 300


def increase_stat(player, stat_name):
    """Increase one score, preserving wounds and previously spent mana."""
    if stat_name not in STAT_NAMES:
        return False, "That is not a character stat."
    score = getattr(player, stat_name)
    if score >= STAT_CAP:
        return False, f"{stat_name.title()} is already at the cap of {STAT_CAP}."
    old_max_hp = player.max_hp
    old_max_mana = player.max_mana
    setattr(player, stat_name, score + 1)
    player.hp += player.max_hp - old_max_hp
    player.mana += player.max_mana - old_max_mana
    return True, f"{stat_name.title()} increases from {score} to {score + 1}."


def choose_level_stat(player, messages):
    selected = None
    detail = "Choose a stat to preview its effect."
    while True:
        screen.clear_screen()
        print(f"LEVEL {player.level}: CHOOSE YOUR INCREASE")
        for message in messages[-4:]:
            print(message)
        print()
        print("Current character:")
        screen.show_character_stats(player)
        print()
        for number, stat_name in enumerate(STAT_NAMES, start=1):
            score = getattr(player, stat_name)
            change = 'at cap' if score >= STAT_CAP else f'{score} -> {score + 1}'
            print(f"{number}. {stat_name.title()}: {change}")
        print("1-4: preview  Enter: confirm  Escape: clear selection")
        print("The dungeon waits. Choose one increase to continue.")
        print(detail)
        if selected is not None:
            preview = copy(player)
            increase_stat(preview, selected)
            print()
            print("After your selected increase:")
            screen.show_character_stats(preview)
        key = screen.get_key()
        if key == '\x1b':
            selected = None
            detail = "Selection cleared. Your point has not been spent."
        elif len(key) == 1 and key in '1234':
            stat_name = STAT_NAMES[int(key) - 1]
            if getattr(player, stat_name) >= STAT_CAP:
                selected = None
                detail = f"{stat_name.title()} is at its cap; choose another stat."
            else:
                selected = stat_name
                detail = f"Previewing {stat_name.title()}. Enter confirms."
        elif key in ('\r', '\n') and selected is not None:
            increased, message = increase_stat(player, selected)
            if increased:
                messages.append(message)
                return


def check_level_up(player, messages):
    if not player.alive:
        return
    while player.xp >= xp_for_next_level(player.level):
        hp_gain = player.hp_per_level
        mana_gain = player.mana_per_level
        player.level += 1
        player.level_hp_gained += hp_gain
        player.level_mana_gained += mana_gain
        player.mana = min(player.max_mana, player.mana + mana_gain)
        player.hp = min(player.max_hp, player.hp + hp_gain)
        messages.append(
            f"You reached level {player.level}! "
            f"You gain {hp_gain} maximum and current HP "
            f"(CON {player.constitution}); maximum HP is now {player.max_hp}. "
            f"Mana increases by {mana_gain} (INT {player.intelligence}); "
            f"maximum mana is now {player.max_mana}."
        )
        learned = WIZARD_SPELL_LEVELS.get(player.level)
        if player.class_name == 'Wizard' and learned and learned not in player.spells:
            player.spells.append(learned)
            messages.append(f"Your studies bear fruit: you learn {learned}! Press c to cast.")
        if any(getattr(player, name) < STAT_CAP for name in STAT_NAMES):
            choose_level_stat(player, messages)
        else:
            messages.append(
                "All stats are at 18. You gain the level's HP and mana, but no stat point."
            )
