"""Melee attacks, damage, and the rewards for a kill."""

import random

from .creatures.player import Player
from .items.backpack import drop_item
from .progression import check_level_up
from .status import refresh


def attacker_name(entity):
    return "You" if isinstance(entity, Player) else entity.name


def defender_name(entity):
    return "you" if isinstance(entity, Player) else entity.name


def apply_damage(attacker, defender, damage, message):
    if not defender.alive:
        return "That fight is already over.", None
    if isinstance(attacker, Player) and getattr(defender, 'charm_turns', 0) > 0:
        defender.charm_turns = 0
        message += f" {defender.name}'s charm breaks!"
    if getattr(defender, 'sleep_turns', 0) > 0:
        defender.sleep_turns = 0
        message += f" {defender.name} wakes from the damage!"
    defender.hp = max(0, defender.hp - damage)
    if getattr(defender, 'splits', False) and defender.hp >= 2 and damage > 0:
        defender.split_pending = True
    killed = None
    if defender.hp == 0:
        defender.alive = False
        killed = defender
        if getattr(defender, 'summoned', False):
            message += " Your guardian is slain!"
        else:
            message += f" {defender_name(defender)} falls."
        if isinstance(defender, Player):
            defender.killer = ('your own magic' if isinstance(attacker, Player)
                               else attacker.name)
    return message, killed


def reward_kill(player, monster, messages):
    if not player.alive or monster is None or monster.alive or monster.rewards_claimed:
        return
    monster.rewards_claimed = True
    gold = random.randint(*monster.gold_range)
    player.gold += gold
    player.xp += monster.xp
    messages.append(f"You find {gold} gold. (Total: {player.gold}) +{monster.xp} XP.")
    check_level_up(player, messages)


def attack(attacker, defender, items=None):
    if not attacker.alive or not defender.alive:
        return "That fight is already over.", None
    roll = random.randint(1, 20)
    total = roll + attacker.attack_bonus
    hit = roll == 20 or (roll != 1 and total >= defender.armor_class)
    name = attacker_name(attacker)
    verb = 'hit' if isinstance(attacker, Player) else 'hits'
    roll_text = (
        f"(roll {roll} {attacker.attack_bonus:+d} = {total} "
        f"vs AC {defender.armor_class})"
    )
    if roll == 1 and isinstance(attacker, Player) and items is not None:
        weapon = attacker.equipment['weapon']
        if weapon is not None and random.random() < 0.5:
            drop_messages = []
            drop_item(attacker, attacker.inventory.index(weapon), items, drop_messages)
            return (f"You fumble and drop {weapon.name}! {roll_text}", None)
    if not hit:
        miss_verb = 'miss' if isinstance(attacker, Player) else 'misses'
        return f"{name} {miss_verb} {defender_name(defender)}. {roll_text}", None

    damage = max(
        1, random.randint(1, attacker.weapon_damage) + attacker.damage_bonus
    )
    if roll == 20:
        damage *= 2
    message = (
        f"{name} {verb} {defender_name(defender)} "
        f"for {damage} damage. {roll_text}"
    )
    if roll == 20:
        message += " Critical hit: double damage!"
    message, killed = apply_damage(attacker, defender, damage, message)
    venom = getattr(attacker, 'venom', 0)
    if venom and isinstance(defender, Player) and defender.alive:
        refresh(defender, 'poison_turns', venom)
        message += " You are poisoned!"
    return message, killed
