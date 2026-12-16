"""Every kind of item in the game, what each one does, and how to make one."""

import random

from ..progression import increase_stat
from .item import Item


def create_item(name, x=None, y=None, magic_bonus=0):
    template = next(t for t in ITEM_TYPES if t['name'] == name)
    return Item(
        x, y, name, template['symbol'], template.get('effect'),
        template.get('slot'), template.get('weapon_damage', 0),
        template.get('armor_bonus', 0), magic_bonus, template.get('reach', 0),
        template.get('charges'),
    )


def heal_effect(player, amount):
    def apply(player):
        if player.hp >= player.max_hp:
            return False, "You are already at full health."
        healed = min(amount, player.max_hp - player.hp)
        player.hp += healed
        return True, f"You feel better. Healed {healed} HP."
    return apply


def antidote_effect():
    def apply(player):
        if not player.poison_turns:
            return False, "You aren't poisoned. Keep the antidote."
        player.poison_turns = 0
        return True, "The antidote clears the poison."
    return apply


def mana_effect(amount=6):
    def apply(player):
        if player.mana >= player.max_mana:
            return False, "Your mana is already full."
        restored = min(amount, player.max_mana - player.mana)
        player.mana += restored
        return True, f"You recover {restored} mana."
    return apply


def attack_boost_effect(player, amount):
    def apply(player):
        weapon = player.equipment['weapon']
        if weapon is None:
            return False, "Equip a weapon before using a whetstone."
        weapon.enhancement += amount
        return True, (
            f"You sharpen {weapon.name}. Its maximum damage roll "
            f"increases by {amount}."
        )
    return apply


def stat_boost_effect(stat_name):
    def apply(player):
        increased, message = increase_stat(player, stat_name)
        if not increased:
            return False, message + " The potion is not consumed."
        return True, message + " The increase lasts for this run."
    return apply


def learn_spell_effect(spell_name):
    def apply(player):
        if spell_name in player.spells:
            return False, f"You already know {spell_name}. The scroll is kept."
        player.spells.append(spell_name)
        return True, f"You learn {spell_name}! Press c to cast."
    return apply


def invisibility_effect(turns=10):
    def apply(player):
        if player.invisible_turns >= turns:
            return False, "Your invisibility is already at full duration."
        player.invisible_turns = turns
        return True, f"You fade from sight. ({turns} turns remaining)"
    return apply


WAND_TYPES = [
    {'name': 'Wand of Frost', 'symbol': '~', 'reach': 6, 'charges': 3},
    {'name': 'Wand of Confusion', 'symbol': '~', 'reach': 6, 'charges': 3},
    {'name': 'Wand of Sparks', 'symbol': '~', 'reach': 6, 'charges': 3},
    {'name': 'Wand of Sleep', 'symbol': '~', 'reach': 6, 'charges': 3},
    {'name': 'Wand of Panic', 'symbol': '~', 'reach': 6, 'charges': 3},
]


def mystery_wand():
    template = random.choice(WAND_TYPES)
    wand = create_item(template['name'])
    wand.identified = False
    return wand


ITEM_TYPES = [
    {'name': 'Royal Mace', 'symbol': ')', 'slot': 'weapon', 'weapon_damage': 8,
     'boss_only': True},
    *WAND_TYPES,
    {'name': 'Antidote', 'symbol': '!', 'effect': antidote_effect},
    {'name': 'Shortbow', 'symbol': ')', 'slot': 'bow',
     'weapon_damage': 4, 'reach': 5},
    {'name': 'Longbow', 'symbol': ')', 'slot': 'bow',
     'weapon_damage': 6, 'reach': 7},
    {'name': '12 Arrows', 'symbol': '='},
    {'name': 'Health Potion', 'symbol': '!',
     'effect': lambda: heal_effect(None, 8)},
    {'name': 'Mana Potion', 'symbol': '!',
     'effect': lambda: mana_effect(6)},
    {'name': 'Scroll of Magic Missile', 'symbol': '?',
     'effect': lambda: learn_spell_effect('Magic Missile')},
    {'name': 'Scroll of Sleep', 'symbol': '?',
     'effect': lambda: learn_spell_effect('Sleep')},
    {'name': 'Scroll of Fireball', 'symbol': '?',
     'effect': lambda: learn_spell_effect('Fireball')},
    {'name': 'Scroll of Summon Ally', 'symbol': '?',
     'effect': lambda: learn_spell_effect('Summon Ally')},
    {'name': 'Scroll of Teleport', 'symbol': '?',
     'effect': lambda: learn_spell_effect('Teleport')},
    {'name': 'Scroll of Strength', 'symbol': '?',
     'effect': lambda: learn_spell_effect('Strength')},
    {'name': 'Scroll of Charm Monster', 'symbol': '?',
     'effect': lambda: learn_spell_effect('Charm Monster')},
    {'name': 'Scroll of Turn Undead', 'symbol': '?',
     'effect': lambda: learn_spell_effect('Turn Undead')},
    {'name': 'Whetstone', 'symbol': '/',
     'effect': lambda: attack_boost_effect(None, 1)},
    {'name': 'Shadow Cloak', 'symbol': '*',
     'effect': lambda: invisibility_effect(10)},
    {'name': 'Short Sword', 'symbol': ')', 'slot': 'weapon', 'weapon_damage': 4},
    {'name': 'Long Sword', 'symbol': ')', 'slot': 'weapon', 'weapon_damage': 6},
    {'name': 'Battle Axe', 'symbol': ')', 'slot': 'weapon', 'weapon_damage': 8},
    {'name': 'Leather Armor', 'symbol': '[', 'slot': 'armor', 'armor_bonus': 1},
    {'name': 'Chain Armor', 'symbol': '[', 'slot': 'armor', 'armor_bonus': 2},
    {'name': 'Iron Shield', 'symbol': 'o', 'slot': 'shield', 'armor_bonus': 1},
    {'name': 'Potion of Constitution', 'symbol': '!', 'rare_stat_potion': True,
     'effect': lambda: stat_boost_effect('constitution')},
    {'name': 'Potion of Strength', 'symbol': '!', 'rare_stat_potion': True,
     'effect': lambda: stat_boost_effect('strength')},
    {'name': 'Potion of Dexterity', 'symbol': '!', 'rare_stat_potion': True,
     'effect': lambda: stat_boost_effect('dexterity')},
    {'name': 'Potion of Intelligence', 'symbol': '!', 'rare_stat_potion': True,
     'effect': lambda: stat_boost_effect('intelligence')},
]


ITEM_DESCRIPTIONS = {
    'Antidote': 'Cures poison. Kept if you are healthy.',
    'Wand of Frost': 'Deals 2 to 4 cold damage and freezes for three actions. Damage does not thaw it.',
    'Wand of Confusion': 'Makes a monster wander for three actions.',
    'Wand of Sparks': 'Deals 4 to 9 damage.',
    'Wand of Sleep': 'Puts a susceptible enemy to sleep for three actions.',
    'Wand of Panic': 'Makes an enemy flee for three actions.',
    'Scroll of Magic Missile': 'Learn a 2-mana, range-6 damage spell. Kept if known.',
    'Scroll of Sleep': 'Learn a 3-mana, range-5 control spell. Undead are immune.',
    'Scroll of Fireball': 'Learn Fireball for this run. Kept if already known.',
    'Scroll of Summon Ally': 'Learn Summon Ally for this run. Kept if already known.',
    'Scroll of Teleport': 'Learn Teleport for this run. Kept if already known.',
    'Scroll of Strength': 'Learn Strength for this run. Kept if already known.',
    'Scroll of Charm Monster': 'Learn Charm Monster for this run. Kept if already known.',
    'Scroll of Turn Undead': 'Learn Turn Undead for this run. Kept if already known.',
    'Health Potion': 'Restores health when used.',
    'Mana Potion': 'Restores up to 6 mana, capped at maximum. Kept if mana is full.',
    'Potion of Constitution': (
        '+1 constitution for this run (cap 18). +2 current and maximum HP; '
        'may improve future level HP. Earlier level gains stay unchanged.'
    ),
    'Potion of Strength': '+1 strength for this run (cap 18): +1 melee damage.',
    'Potion of Dexterity': (
        '+1 dexterity for this run (cap 18): +1 to hit; '
        'AC increases only at each two-point boundary above 10.'
    ),
    'Potion of Intelligence': (
        '+1 intelligence for this run (cap 18). '
        '+2 current and maximum mana, preserving spent mana.'
    ),
    'Whetstone': 'Sharpens your weapon when used.',
    'Iron Shield': 'Equip for +1 AC. Only one shield can be equipped.',
    'Shadow Cloak': 'Grants temporary invisibility when used.',
}
