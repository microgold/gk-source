"""The Store class: the shops on floors 1 and 5."""

from collections import deque

from .. import screen
from ..config import INVENTORY_CAPACITY
from ..items.backpack import describe_item, receive_item
from ..items.catalog import create_item
from .terrain import is_walkable
from .tile import SHOP


class Store:
    """Persistent stock for one floor; buying never auto-uses or equips an item."""

    def __init__(self, x, y, depth):
        self.x = x
        self.y = y
        self.depth = depth
        self.name = "The Last Sensible Purchase" if depth == 1 else "Five Floors Under"
        self.stock = [
            self.offer('12 Arrows', 6, quantity=None),
            self.offer('Shortbow', 18),
            self.offer('Longbow', 40),
            self.offer('Health Potion', 8, quantity=None),
            self.offer('Mana Potion', 10, quantity=None),
            self.offer('Whetstone', 12, quantity=3),
            self.offer('Iron Shield', 20),
            self.offer('Long Sword', 45),
            self.offer('Chain Armor', 60),
            self.offer('Scroll of Magic Missile', 30),
            self.offer('Scroll of Sleep', 35),
            self.offer('Scroll of Strength', 45),
        ]
        if depth == 5:
            self.stock += [
                self.offer('Long Sword', 140, magic_bonus=1),
                self.offer('Battle Axe', 200, magic_bonus=1),
                self.offer('Chain Armor', 160, magic_bonus=1),
                self.offer('Iron Shield', 100, magic_bonus=1),
                self.offer('Scroll of Fireball', 70),
                self.offer('Scroll of Summon Ally', 75),
                self.offer('Potion of Constitution', 120),
                self.offer('Potion of Intelligence', 120),
            ]

    @staticmethod
    def offer(name, price, quantity=1, magic_bonus=0):
        return {'name': name, 'price': price, 'quantity': quantity,
                'magic_bonus': magic_bonus}

    @classmethod
    def on_floor(cls, game_map, rooms, monsters, items, stairs, depth):
        if depth not in (1, 5):
            return None
        start = rooms[0].center()
        occupied = {(m.x, m.y) for m in monsters if m.alive}
        occupied.update((item.x, item.y) for item in items)
        occupied.update([start, stairs])
        # Search connected floor tiles rather than guessing a random coordinate.
        queue = deque([start])
        seen = {start}
        while queue:
            x, y = queue.popleft()
            if (x, y) not in occupied:
                game_map[y][x] = SHOP
                return cls(x, y, depth)
            for dx, dy in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
                point = x + dx, y + dy
                if point not in seen and is_walkable(game_map, *point):
                    seen.add(point)
                    queue.append(point)
        raise ValueError("The generated floor has no reachable tile for its store.")

    def purchase(self, player, index, messages):
        if not 0 <= index < len(self.stock):
            messages.append("Choose an item listed in the store.")
            return False
        entry = self.stock[index]
        if entry['quantity'] == 0:
            messages.append("That item is sold out.")
            return False
        if player.gold < entry['price']:
            messages.append(f"You need {entry['price']} gold; you have {player.gold}.")
            return False
        item = create_item(entry['name'], magic_bonus=entry['magic_bonus'])
        if not receive_item(player, item, messages):
            return False
        player.gold -= entry['price']
        if entry['quantity'] is not None:
            entry['quantity'] -= 1
        messages.append(f"You buy {item.name} for {entry['price']} gold.")
        return True

    def browse(self, player, messages):
        page = 0
        selected = None
        detail = "Choose a number to inspect an offer. Enter buys it."
        while True:
            screen.clear_screen()
            print(f"{self.name.upper()} - Floor {self.depth}")
            print(f"Gold: {player.gold}  Backpack: {len(player.inventory)}/{INVENTORY_CAPACITY}")
            print(f"Page {page + 1}/{(len(self.stock) + 8) // 9}")
            for local, entry in enumerate(self.stock[page * 9:page * 9 + 9], start=1):
                index = page * 9 + local - 1
                name = entry['name'] + (f" +{entry['magic_bonus']}" if entry['magic_bonus'] else '')
                quantity = 'always available' if entry['quantity'] is None else f"stock {entry['quantity']}"
                marker = '>' if selected == index else ' '
                print(f"{marker} {local}. {name}: {entry['price']} gold ({quantity})")
            print(detail)
            print("1-9: inspect  Enter: buy  n/p: pages  Escape: leave")
            print("Browsing is free. A purchase closes the shop and monsters get a turn.")
            key = screen.get_key()
            if key == '\x1b':
                return False
            if key == 'n' and (page + 1) * 9 < len(self.stock):
                page += 1
                selected = None
            elif key == 'p' and page > 0:
                page -= 1
                selected = None
            elif len(key) == 1 and key in '123456789':
                index = page * 9 + int(key) - 1
                if index < len(self.stock):
                    selected = index
                    entry = self.stock[index]
                    item = create_item(entry['name'], magic_bonus=entry['magic_bonus'])
                    detail = describe_item(player, item)
                else:
                    selected = None
                    detail = "There is no offer at that number on this page."
            elif key in ('\r', '\n') and selected is not None:
                if self.purchase(player, selected, messages):
                    return True
                detail = messages[-1]
