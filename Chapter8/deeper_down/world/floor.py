"""The Floor class: one level of the dungeon and everything on it."""

from collections import deque

from ..boss import drop_treasure
from ..config import FINAL_DEPTH
from .throne import build_throne
from .generation import generate_dungeon_name, generate_floor
from .terrain import is_walkable
from .tile import ENTRANCE, EXIT, FLOOR, GATE, STAIRS_DOWN, STAIRS_UP


class Floor:
    """One generated floor and the mutable objects that remain on it."""

    def __init__(self, width, height, depth):
        self.depth = depth
        if depth == FINAL_DEPTH:
            build_throne(self, width, height)
            return

        self.name = generate_dungeon_name()
        (self.game_map, self.rooms, self.monsters, self.items,
         self.downstairs, self.store) = generate_floor(width, height, depth)
        self.entrance = self.rooms[0].center()
        self.upstairs = self.entrance if depth > 1 else None
        if self.downstairs == self.entrance:
            # A one-room dungeon still needs two distinct travel endpoints.
            queue = deque([self.entrance])
            reachable = {self.entrance}
            while queue:
                x, y = queue.popleft()
                for dx, dy in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
                    point = x + dx, y + dy
                    if point not in reachable and is_walkable(self.game_map, *point):
                        reachable.add(point)
                        queue.append(point)
            shop_position = (self.store.x, self.store.y) if self.store else None
            candidates = reachable - {self.entrance, shop_position}
            if not candidates:
                raise ValueError("A floor needs two distinct stair landing tiles.")
            self.downstairs = max(sorted(candidates), key=lambda point:
                abs(point[0] - self.entrance[0]) + abs(point[1] - self.entrance[1]))
        x, y = self.entrance
        self.game_map[y][x] = STAIRS_UP if self.upstairs else ENTRANCE
        x, y = self.downstairs
        self.game_map[y][x] = STAIRS_DOWN
        reserved = {self.entrance, self.downstairs}
        occupied = reserved | {(m.x, m.y) for m in self.monsters}
        occupied.update((item.x, item.y) for item in self.items)
        if self.store is not None:
            occupied.add((self.store.x, self.store.y))
        for entity in self.monsters + self.items:
            if (entity.x, entity.y) not in reserved:
                continue
            candidates = [(x, y) for y, row in enumerate(self.game_map)
                          for x, tile in enumerate(row)
                          if tile.monster_walkable and (x, y) not in occupied]
            if not candidates:
                raise ValueError("A floor needs space beside its stair landings.")
            # Keep the object and its rolled stats, preferably in the same room.
            point = min(candidates, key=lambda point:
                        (abs(point[0] - entity.x) + abs(point[1] - entity.y),
                         point[1], point[0]))
            entity.x, entity.y = point
            occupied.add(point)

    def open_exit(self):
        north_wall = self.game_map[0]
        north_wall[len(north_wall) // 2] = EXIT

    def resolve_boss(self, messages):
        if not drop_treasure(self.monsters, self.items, messages):
            return
        for row in self.game_map:
            for x, tile in enumerate(row):
                if tile.symbol == GATE.symbol:
                    row[x] = FLOOR
                    self.open_exit()
                    messages.append("The treasury gate opens! Walk north onto X to win.")
                    return
