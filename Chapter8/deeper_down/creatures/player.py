"""The Player class and the starting stats for each adventurer class."""

from ..items.catalog import create_item
from ..progression import stat_modifier


CLASS_STATS = {
    'Warrior': {'constitution': 12, 'strength': 13,
                'dexterity': 10, 'intelligence': 9},
    'Rogue': {'constitution': 10, 'strength': 11,
              'dexterity': 13, 'intelligence': 10},
    'Wizard': {'constitution': 10, 'strength': 8,
               'dexterity': 11, 'intelligence': 15},
    'Ranger': {'constitution': 11, 'strength': 10,
               'dexterity': 14, 'intelligence': 10},
}


class Player:
    def __init__(self, x, y, class_name='Warrior'):
        stats = CLASS_STATS[class_name]
        self.x = x
        self.y = y
        self.class_name = class_name
        self.spells = ['Magic Missile'] if class_name == 'Wizard' else []
        self.constitution = stats['constitution']
        self.strength = stats['strength']
        self.dexterity = stats['dexterity']
        self.intelligence = stats['intelligence']
        self.level = 1
        self.level_hp_gained = 0
        self.level_mana_gained = 0
        self.equipment = {'weapon': None, 'armor': None, 'shield': None}
        self.hp = self.max_hp
        self.mana = self.max_mana
        self.alive = True
        self.depth = 1
        self.max_depth_reached = 1
        self.poison_turns = 0
        self.invisible_turns = 0
        self.strength_turns = 0
        self.strength_bonus = 3
        self.killer = None
        self.gold = 0
        self.xp = 0
        starter = create_item('Short Sword')
        self.inventory = [starter]
        self.equipment['weapon'] = starter
        self.equipment['bow'] = None
        self.arrows = 0
        if class_name == 'Ranger':
            bow = create_item('Shortbow')
            self.inventory.append(bow)
            self.equipment['bow'] = bow
            self.arrows = 12

    def bow_bonuses(self, bow):
        accuracy = stat_modifier(self.dexterity) + bow.magic_bonus
        damage = bow.magic_bonus
        if self.class_name == 'Ranger':
            accuracy += 2
            damage += 1
        return accuracy, damage

    @property
    def max_hp(self):
        return 20 + self.level_hp_gained + 2 * stat_modifier(self.constitution)

    @property
    def hp_per_level(self):
        return 5 + stat_modifier(self.constitution) // 2

    @property
    def max_mana(self):
        return 6 + self.level_mana_gained + 2 * stat_modifier(self.intelligence)

    @property
    def mana_per_level(self):
        return max(1, 2 + stat_modifier(self.intelligence) // 2)

    @property
    def attack_bonus(self):
        weapon = self.equipment['weapon']
        magic = weapon.magic_bonus if weapon is not None else 0
        return stat_modifier(self.dexterity) + magic

    @property
    def damage_bonus(self):
        weapon = self.equipment['weapon']
        magic = weapon.magic_bonus if weapon is not None else 0
        return stat_modifier(self.strength) + magic + (self.strength_bonus if self.strength_turns > 0 else 0)

    @property
    def weapon_damage(self):
        weapon = self.equipment['weapon']
        if weapon is None:
            return 1
        return weapon.weapon_damage + weapon.enhancement

    @property
    def armor_bonus(self):
        return sum(
            item.armor_bonus + item.magic_bonus
            for slot, item in self.equipment.items()
            if slot in ('armor', 'shield') and item is not None
        )

    @property
    def armor_class(self):
        return 10 + stat_modifier(self.dexterity) // 2 + self.armor_bonus

    @property
    def is_invisible(self):
        return self.invisible_turns > 0
