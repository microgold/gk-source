"""The spell table and how a caster's level changes each spell.

This is data plus one pure function. It imports nothing from the game, so
progression, magic, and the save system can all read it safely.
"""


SPELLS = {
    'Magic Missile': {'mana': 2, 'range': 6, 'description': 'Automatic hit: 1d6 + 2 damage.'},
    'Sleep': {'mana': 3, 'range': 5, 'description': 'One living enemy skips three actions.'},
    'Fireball': {'mana': 5, 'range': 6, 'description': '2d6 damage, radius 1. HURTS YOU AND ALLIES. Confirm blast.'},
    'Summon Ally': {'mana': 5, 'range': 0, 'self': True, 'description': 'A guardian fights for you for six actions. One at a time.'},
    'Teleport': {'mana': 4, 'range': 0, 'self': True, 'description': 'Random interior destination. WALL LANDINGS ARE FATAL. Confirmation required.'},
    'Strength': {'mana': 3, 'range': 0, 'self': True, 'description': '+3 melee damage for ten monster phases. Refresh, never stack.'},
    'Charm Monster': {'mana': 4, 'range': 5, 'description': 'A living enemy fights for you for five actions. Your damage breaks charm.'},
    'Turn Undead': {'mana': 3, 'range': 6, 'self': True, 'description': 'Visible undead within six tiles flee for four actions. No kill XP.'},
}

WIZARD_SPELL_LEVELS = {
    2: 'Sleep', 3: 'Strength', 4: 'Fireball', 5: 'Summon Ally',
    6: 'Teleport', 7: 'Charm Monster', 8: 'Turn Undead',
}


def spell_details(player, spell_name):
    """Derive current Wizard effects without mutating the shared spell table."""
    details = SPELLS[spell_name].copy()
    growth = max(0, player.level - 1) if player.class_name == 'Wizard' else 0
    details['damage_bonus'] = growth
    durations = {'Sleep': 3 + growth // 2, 'Summon Ally': 6 + growth,
                 'Strength': 10 + growth, 'Charm Monster': 5 + growth // 2,
                 'Turn Undead': 4 + growth // 2}
    details['duration'] = durations.get(spell_name, 0)
    details['strength_bonus'] = 3 + growth // 3
    if spell_name == 'Magic Missile':
        details['description'] = f"Automatic hit: 1d6 + {2 + growth} damage."
    elif spell_name == 'Fireball':
        details['description'] = f"2d6 + {growth} damage, radius 1. HURTS YOU AND ALLIES."
    elif spell_name in ('Sleep', 'Summon Ally', 'Charm Monster', 'Turn Undead'):
        effect = {'Sleep': 'Sleep', 'Summon Ally': 'Guardian',
                  'Charm Monster': 'Charm', 'Turn Undead': 'Undead flee'}[spell_name]
        details['description'] = f"{effect}: {details['duration']} actions."
    elif spell_name == 'Strength':
        details['description'] = (
            f"+{details['strength_bonus']} melee damage for {details['duration']} phases."
        )
    return details
