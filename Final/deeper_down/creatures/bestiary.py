"""Monster templates and the rules for creating a single monster."""

from .monster import Monster


MONSTER_TYPES = [
    {'name': 'Giant Rat', 'symbol': 'r', 'hp': 6,
     'attack': 2, 'xp': 5, 'gold': (1, 4),
     'attack_bonus': 0, 'armor_class': 10},
    {'name': 'Goblin', 'strategy': 'timid', 'symbol': 'g', 'hp': 10,
     'attack': 3, 'xp': 10, 'gold': (3, 8),
     'attack_bonus': 1, 'armor_class': 11},
    {'name': 'Skeleton', 'memory': 16, 'symbol': 's', 'hp': 14,
     'attack': 4, 'xp': 15, 'gold': (5, 12),
     'attack_bonus': 2, 'armor_class': 12,
     'sleep_immune': True, 'undead': True},
    {'name': 'Cave Beetle', 'symbol': 'b', 'hp': 7,
     'attack': 2, 'xp': 8, 'gold': (0, 2),
     'attack_bonus': 0, 'armor_class': 14},
    {'name': 'Goblin Archer', 'symbol': 'a', 'hp': 8,
     'attack': 3, 'xp': 14, 'gold': (4, 9),
     'attack_bonus': 1, 'armor_class': 11,
     'min_depth': 2, 'reach': 5, 'arrows': 4, 'strategy': 'archer'},
    {'name': 'Green Slime', 'symbol': 'j', 'hp': 12,
     'attack': 3, 'xp': 12, 'gold': (2, 6),
     'attack_bonus': 0, 'armor_class': 9,
     'min_depth': 2, 'splits': True},
    {'name': 'Giant Spider', 'symbol': 'S', 'hp': 9,
     'attack': 2, 'xp': 15, 'gold': (2, 6),
     'attack_bonus': 1, 'armor_class': 11,
     'min_depth': 2, 'venom': 3},
    {'name': 'Wight', 'symbol': 'w', 'hp': 16,
     'attack': 5, 'xp': 20, 'gold': (7, 14),
     'attack_bonus': 2, 'armor_class': 13,
     'sleep_immune': True, 'undead': True, 'min_depth': 3},
]


def monsters_for_depth(depth):
    return [entry for entry in MONSTER_TYPES
            if entry.get('min_depth', 1) <= depth]


def create_monster(template, x, y, depth):
    extra_floors = depth - 1
    return Monster(
        x, y, template['name'], template['symbol'],
        hp=template['hp'] + 2 * extra_floors,
        attack=template['attack'] + extra_floors // 2,
        xp=template['xp'] + 2 * extra_floors,
        gold_range=template['gold'],
        attack_bonus=template['attack_bonus'],
        armor_class=template['armor_class'],
        sleep_immune=template.get('sleep_immune', False),
        undead=template.get('undead', False),
        reach=template.get('reach', 0),
        arrows=template.get('arrows', 0),
        strategy=template.get('strategy', 'chase'),
        memory=template.get('memory', 5),
        splits=template.get('splits', False),
        venom=template.get('venom', 0),
    )
