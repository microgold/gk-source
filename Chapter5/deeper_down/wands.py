"""Wand effects and the two menus used to spend a charge."""

import random

from . import screen
from .combat import apply_damage, reward_kill
from .items.backpack import describe_item
from .status import refresh
from .ranged import choose_target
from .world.terrain import distance_between, has_line_of_sight


def sparks(player, target, messages):
    damage = random.randint(4, 9)
    text = f"Sparks hit {target.name} for {damage} damage."
    message, killed = apply_damage(player, target, damage, text)
    messages.append(message)
    reward_kill(player, killed, messages)


def sleep(player, target, messages):
    if target.undead or target.sleep_immune:
        messages.append(f"{target.name} resists sleep.")
        return
    refresh(target, 'sleep_turns', 3)
    messages.append(f"{target.name} falls asleep.")


def panic(player, target, messages):
    refresh(target, 'fear_turns', 3)
    messages.append(f"{target.name} panics!")


def frost(player, target, messages):
    damage = random.randint(2, 4)
    text = f"Frost hits {target.name} for {damage} cold damage."
    message, killed = apply_damage(player, target, damage, text)
    messages.append(message)
    if killed:
        reward_kill(player, killed, messages)
        return
    refresh(target, 'frozen_turns', 3)
    messages.append(f"{target.name} freezes solid for three actions.")


def confuse(player, target, messages):
    refresh(target, 'confused_turns', 3)
    messages.append(f"{target.name} looks confused.")


EFFECTS = {
    'Wand of Frost': frost,
    'Wand of Confusion': confuse,
    'Wand of Sparks': sparks,
    'Wand of Sleep': sleep,
    'Wand of Panic': panic,
}


def zap_wand(player, wand, game_map, monsters, messages, animate=None):
    if wand not in player.inventory or not wand.charges:
        messages.append("You need a charged wand.")
        return False

    targets = [m for m in monsters if m.alive and not m.friendly
               and distance_between(player, m) <= wand.reach
               and has_line_of_sight(game_map, (player.x, player.y), (m.x, m.y))]
    if not targets:
        messages.append(f"No visible enemy within {wand.reach} steps.")
        return False
    targets.sort(key=lambda m: (distance_between(player, m), m.y, m.x))
    target = choose_target(player, targets, title=wand.name)
    if target is None:
        return False

    wand.identified = True
    wand.charges -= 1
    if animate:
        animate(target)
    effect = EFFECTS[wand.base_name]
    effect(player, target, messages)
    if wand.charges == 0:
        player.inventory.remove(wand)
        messages.append(f"Your {wand.base_name} crumbles to dust.")
    else:
        unit = 'charge' if wand.charges == 1 else 'charges'
        messages.append(f"{wand.base_name}: {wand.charges} {unit} left.")
    return True


def choose_wand(player, messages, zap):
    choices = {str(i): item for i, item in enumerate(player.inventory, 1)
               if item.charges is not None}
    if not choices:
        messages.append("You have no wands.")
        return False
    while True:
        screen.clear_screen()
        print("WANDS  |  Choose a backpack number. Escape cancels.")
        for key, wand in choices.items():
            print(f"{key}. {describe_item(player, wand)}")
        key = screen.get_key()
        if key == '\x1b':
            return False
        if key in choices:
            return zap(choices[key])
