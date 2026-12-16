"""The Tile class and the different kinds of tile a floor is made of."""


class Tile:
    def __init__(self, symbol, walkable, monster_walkable=None):
        self.symbol = symbol
        self.walkable = walkable
        self.monster_walkable = walkable if monster_walkable is None else monster_walkable


EXIT = Tile('X', walkable=True, monster_walkable=False)
GATE = Tile('+', walkable=False)
WALL = Tile('#', walkable=False)
FLOOR = Tile('.', walkable=True)
STAIRS_DOWN = Tile('>', walkable=True, monster_walkable=False)
STAIRS_UP = Tile('<', walkable=True, monster_walkable=False)
ENTRANCE = Tile('.', walkable=True, monster_walkable=False)
SHOP = Tile('$', walkable=True)
