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
            self.offer('Antidote', 5, quantity=None),
            self.offer('Wand of Frost', 24),
            self.offer('Wand of Confusion', 18),
            self.offer('Wand of Sparks', 24),
            self.offer('Wand of Sleep', 18),
            self.offer('Wand of Panic', 18),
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
        if not receive_item(player, item, messages, buying=True):
            return False
        player.gold -= entry['price']
        if entry['quantity'] is not None:
            entry['quantity'] -= 1
        messages.append(f"You buy {item.name} for {entry['price']} gold.")
        return True

    def browse(self, player, messages):
        # Older saves keep the original stock order. Display the new order
        # while passing the original stock index to purchase().
        first = ('12 Arrows', 'Shortbow', 'Longbow', 'Health Potion', 'Mana Potion', 'Antidote')
        priority = {name: rank for rank, name in enumerate(first)}
        offers = sorted(range(len(self.stock)),
                        key=lambda i: priority.get(self.stock[i]['name'], len(first)))
        keys = '123456789abcdefghijklmnopqrstuvwxyz'[:len(offers)]
        selected = None
        detail = "Browsing is free. Buying ends your turn."
        while True:
            screen.clear_screen()
            print(f"{self.name.upper()} - Floor {self.depth}")
            print(f"Gold: {player.gold}  Backpack: {len(player.inventory)}/{INVENTORY_CAPACITY}")
            print(f"1-9, a-{keys[-1]}: inspect   Enter: buy   Escape: leave")
            rows = []
            for key, index in zip(keys, offers):
                entry = self.stock[index]
                name = entry['name'] + (f" +{entry['magic_bonus']}" if entry['magic_bonus'] else '')
                quantity = entry['quantity']
                stock = 'inf' if quantity is None else (f'x{quantity}' if quantity else 'SOLD')
                marker = '>' if selected == index else '-'
                rows.append(f"{marker} {key}. {name:<23} {entry['price']:>3}g {stock}")
            split = (len(rows) + 1) // 2
            for i, left in enumerate(rows[:split]):
                right = rows[i + split] if i + split < len(rows) else ''
                print(f"{left:<38} | {right}" if right else left)
            print(detail)
            key = screen.get_key()
            if key == '\x1b':
                return False
            if len(key) == 1 and key in keys:
                selected = offers[keys.index(key)]
                entry = self.stock[selected]
                item = create_item(entry['name'], magic_bonus=entry['magic_bonus'])
                detail = describe_item(player, item)
            elif key in ('\r', '\n') and selected is not None:
                if self.purchase(player, selected, messages):
                    return True
                detail = messages[-1]
