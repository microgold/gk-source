"""Ranged turns for adventurers and Goblin Archers."""

import random

from . import screen
from .status import MONSTER_EFFECTS, status_text
from .combat import apply_damage, attacker_name, defender_name, reward_kill
from .world.terrain import distance_between, has_line_of_sight


def in_range(source, target, reach, game_map):
    distance = distance_between(source, target)
    return (2 <= distance <= reach
            and has_line_of_sight(game_map, (source.x, source.y),
                                  (target.x, target.y)))


def shoot(source, target, accuracy, power, bonus, messages, animate=None):
    source.arrows -= 1
    if animate:
        animate(source, target)

    roll = random.randint(1, 20)
    total = roll + accuracy
    hit = roll == 20 or (roll != 1 and total >= target.armor_class)
    name = attacker_name(source)
    victim = defender_name(target)
    result = f"({roll} {accuracy:+d} = {total} vs AC {target.armor_class})"
    if not hit:
        verb = "miss" if name == "You" else "misses"
        messages.append(f"{name} {verb} {victim}. {result}")
        return None

    damage = random.randint(1, power) + bonus
    if roll == 20:
        damage *= 2
    verb = "hit" if name == "You" else "hits"
    text = f"{name} {verb} {victim} for {damage} ranged damage. {result}"
    if roll == 20:
        text += " Critical hit!"
    message, killed = apply_damage(source, target, damage, text)
    messages.append(message)
    return killed


def choose_target(player, targets, title=None):
    page = 0
    while True:
        screen.clear_screen()
        heading = title or f"BOW  |  {player.arrows} arrows"
        print(f"{heading}  |  Page {page + 1}")
        visible = targets[page * 9:page * 9 + 9]
        for number, target in enumerate(visible, 1):
            print(f"{number}. {target.name} ({target.x}, {target.y})  "
                  f"HP {target.hp}  Distance {distance_between(player, target)}  "
                  f"{status_text(target, MONSTER_EFFECTS)}")
        print("Number to select. Escape cancels. n/p changes page.")
        key = screen.get_key()
        if key == '\x1b':
            return None
        if key == 'n' and (page + 1) * 9 < len(targets):
            page += 1
        elif key == 'p' and page:
            page -= 1
        elif len(key) == 1 and key in '123456789':
            index = int(key) - 1
            if index < len(visible):
                return visible[index]


def ranged_turn(player, game_map, monsters, messages, animate=None):
    bow = player.equipment['bow']
    if bow is None:
        messages.append("Equip a bow in your backpack first.")
        return False
    if player.arrows == 0:
        messages.append("Your quiver is empty.")
        return False

    targets = [m for m in monsters if m.alive and not m.friendly
               and in_range(player, m, bow.reach, game_map)]
    if not targets:
        messages.append(f"No visible enemy at distance 2-{bow.reach}.")
        return False
    targets.sort(key=lambda m: (distance_between(player, m), m.y, m.x))
    target = choose_target(player, targets)
    if target is None:
        return False

    accuracy, damage = player.bow_bonuses(bow)
    killed = shoot(player, target, accuracy, bow.weapon_damage,
                   damage, messages, animate)
    reward_kill(player, killed, messages)
    return True
