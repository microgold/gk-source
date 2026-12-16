"""Read and validate the Goblin King's private floor."""

from pathlib import Path
import random

from ..boss import goblin_king
from ..config import FINAL_DEPTH
from ..items.catalog import create_item
from .store import Store
from .tile import FLOOR, GATE, SHOP, STAIRS_UP, WALL


LAYOUT = Path(__file__).with_name('throne.txt')
TILES = {'#': WALL, '.': FLOOR, '<': STAIRS_UP, '$': SHOP, '+': GATE,
         'K': FLOOR, '?': FLOOR, '*': FLOOR}
SUPPLIES = ('Health Potion', 'Mana Potion', '12 Arrows', 'Wand of Frost',
            'Wand of Sparks', 'Whetstone')
PRIZES = ('Potion of Strength', 'Potion of Dexterity',
          'Potion of Intelligence', 'Potion of Constitution')


def reachable(rows, start, locked):
    seen = {start}
    pending = [start]
    while pending:
        x, y = pending.pop()
        for point in ((x, y - 1), (x, y + 1), (x - 1, y), (x + 1, y)):
            nx, ny = point
            if point not in seen and rows[ny][nx] not in locked:
                seen.add(point)
                pending.append(point)
    return seen


def parse_layout(rows, width, height):
    if len(rows) != height or any(len(row) != width for row in rows):
        raise ValueError(f"Throne room must be {width} by {height}.")
    markers = {symbol: [] for symbol in '<$K+*?'}
    for y, row in enumerate(rows):
        for x, symbol in enumerate(row):
            if symbol not in TILES:
                raise ValueError(f"Unknown symbol {symbol!r} at ({x}, {y}).")
            if x in (0, width - 1) or y in (0, height - 1):
                if symbol != '#':
                    raise ValueError("The outer wall must be solid.")
            if symbol in markers:
                markers[symbol].append((x, y))
    for symbol in '<$K+*':
        if len(markers[symbol]) != 1:
            raise ValueError(f"Expected exactly one {symbol} in the throne room.")
    if len(markers['?']) > len(SUPPLIES):
        raise ValueError("Too many supply spots for distinct items.")

    start = markers['<'][0]
    before = reachable(rows, start, '#+')
    for symbol in 'K$?':
        if not before.issuperset(markers[symbol]):
            raise ValueError(f"Cannot reach {symbol} before opening the gate.")
    prize = markers['*'][0]
    after = reachable(rows, start, '#')
    approach = (width // 2, 1)
    if approach in before or approach not in after:
        raise ValueError("The north exit must be accessible through the treasury.")
    if prize in before or prize not in after:
        raise ValueError("The prize must be reachable only through the gate.")
    return markers


def build_throne(floor, width, height):
    rows = LAYOUT.read_text(encoding='ascii').splitlines()
    markers = parse_layout(rows, width, height)
    floor.name = "Grubnak's Throne Room"
    floor.rooms = []
    floor.game_map = [[TILES[symbol] for symbol in row] for row in rows]
    floor.entrance = floor.upstairs = markers['<'][0]
    floor.downstairs = None
    floor.store = Store(*markers['$'][0], FINAL_DEPTH)
    floor.monsters = [goblin_king(*markers['K'][0])]

    spots = markers['?']
    supplies = random.sample(SUPPLIES, len(spots))
    floor.items = [create_item(name, x, y)
                   for name, (x, y) in zip(supplies, spots)]
    floor.items.append(create_item(random.choice(PRIZES), *markers['*'][0]))
