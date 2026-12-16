"""The Item class: anything you can pick up, carry, use, or wear."""


class Item:
    def __init__(self, x, y, name, symbol, effect=None, slot=None,
                 weapon_damage=0, armor_bonus=0, magic_bonus=0, reach=0, charges=None):
        self.x = x
        self.y = y
        self.base_name = name
        self.symbol = symbol
        self.effect = effect
        self.slot = slot
        self.reach = reach
        self.charges = charges
        self.identified = True
        self.weapon_damage = weapon_damage
        self.armor_bonus = armor_bonus
        self.enhancement = 0
        self.magic_bonus = magic_bonus

    @property
    def name(self):
        if self.charges is not None:
            label = self.base_name if self.identified else 'Unidentified Wand'
            return f"{label} [{self.charges}]"
        if self.magic_bonus:
            return f"{self.base_name} +{self.magic_bonus}"
        return self.base_name
