"""Building a new floor: rooms, corridors, monsters, loot, and stairs."""

import random

from ..config import STAT_POTION_CHANCE
from ..creatures.monster import Monster
from ..items.catalog import ITEM_TYPES, create_item
from .room import Room
from .store import Store
from .tile import FLOOR, STAIRS_DOWN
from .terrain import create_empty_map


MONSTER_TYPES = [
    {'name': 'Giant Rat', 'symbol': 'r', 'hp': 6,
        'attack': 2, 'xp': 5,  'gold': (1, 4), 'attack_bonus': 0, 'armor_class': 10},
    {'name': 'Goblin',    'symbol': 'g', 'hp': 10,
        'attack': 3, 'xp': 10, 'gold': (3, 8), 'attack_bonus': 1, 'armor_class': 11},
    {'name': 'Skeleton',  'symbol': 's', 'hp': 14,
        'attack': 4, 'xp': 15, 'gold': (5, 12), 'attack_bonus': 2, 'armor_class': 12, 'sleep_immune': True, 'undead': True},
]


DUNGEON_ADJECTIVES = [
    "Sunken", "Forgotten", "Cursed", "Ancient", "Blighted",
    "Hollow", "Forsaken", "Rotting", "Silent", "Endless"
]

DUNGEON_NOUNS = [
    "Tomb", "Vaults", "Warrens", "Crypts", "Halls",
    "Passages", "Caverns", "Depths", "Tunnels", "Ruins"
]


def generate_dungeon_name():
    adj = random.choice(DUNGEON_ADJECTIVES)
    noun = random.choice(DUNGEON_NOUNS)
    return f"The {adj} {noun}"


def carve_room(game_map, x1, y1, x2, y2):
    for y in range(y1, y2):
        for x in range(x1, x2):
            game_map[y][x] = FLOOR


def generate_rooms(game_map, max_rooms, room_min_size, room_max_size, map_width, map_height):
    rooms = []

    # max_rooms is the target, not the number of placement attempts.
    # A collision should reject one candidate, not consume a room slot.
    for _ in range(max_rooms * 50):
        if len(rooms) >= max_rooms:
            break
        width = random.randint(room_min_size, room_max_size)
        height = random.randint(room_min_size, room_max_size)
        x = random.randint(1, map_width - width - 1)
        y = random.randint(1, map_height - height - 1)

        new_room = Room(x, y, width, height)

        if any(new_room.intersects(other) for other in rooms):
            continue

        carve_room(game_map, new_room.x1, new_room.y1,
                   new_room.x2, new_room.y2)
        rooms.append(new_room)

    return rooms


def carve_horizontal_corridor(game_map, x1, x2, y):
    for x in range(min(x1, x2), max(x1, x2) + 1):
        game_map[y][x] = FLOOR


def carve_vertical_corridor(game_map, y1, y2, x):
    for y in range(min(y1, y2), max(y1, y2) + 1):
        game_map[y][x] = FLOOR


def connect_rooms(game_map, rooms):
    for i in range(1, len(rooms)):
        prev_x, prev_y = rooms[i - 1].center()
        curr_x, curr_y = rooms[i].center()

        if random.random() < 0.5:
            carve_horizontal_corridor(game_map, prev_x, curr_x, prev_y)
            carve_vertical_corridor(game_map, prev_y, curr_y, curr_x)
        else:
            carve_vertical_corridor(game_map, prev_y, curr_y, prev_x)
            carve_horizontal_corridor(game_map, prev_x, curr_x, curr_y)


def spawn_monsters(rooms, player_start_room, spawn_chance, depth=1):
    monsters = []

    for room in rooms:
        if room is player_start_room:
            continue

        if random.random() < spawn_chance:
            template = random.choice(MONSTER_TYPES)
            x, y = room.center()
            scaled_hp = template['hp'] + (depth - 1) * 2
            scaled_attack = template['attack'] + (depth - 1) // 2
            monster = Monster(x, y, template['name'], template['symbol'],
                              scaled_hp, scaled_attack,
                              template['xp'] + 2 * (depth - 1), template['gold'],
                              template['attack_bonus'], template['armor_class'],
                              template.get('sleep_immune', False), template.get('undead', False))
            monsters.append(monster)

    return monsters


def magic_item_chance(depth):
    """Chance to upgrade a spawned piece of gear, not every floor tile."""
    return min(max(1, depth), 10) / 100


def choose_item_template():
    # Roll for the rare category first, so adding four potion types does not
    # make them four equally common entries in the ordinary loot pool.
    rare = random.random() < STAT_POTION_CHANCE
    pool = [template for template in ITEM_TYPES
            if template.get('rare_stat_potion', False) == rare]
    return random.choice(pool)


def spawn_items(rooms, player_start_room, spawn_chance=0.5, depth=1):
    items = []

    for room in rooms:
        if room is player_start_room:
            continue

        if random.random() < spawn_chance:
            template = choose_item_template()
            x, y = room.center()
            x += random.randint(-1, 1)
            y += random.randint(-1, 1)
            item = create_item(template['name'], x, y)
            if item.slot is not None and random.random() < magic_item_chance(depth):
                item.magic_bonus = 1
            items.append(item)

    return items


def place_stairs(game_map, rooms):
    last_room = rooms[-1]
    x, y = last_room.center()
    game_map[y][x] = STAIRS_DOWN
    return x, y


def generate_floor(width, height, depth):
    game_map = create_empty_map(width, height)
    rooms = generate_rooms(game_map, max_rooms=10, room_min_size=4, room_max_size=8,
                           map_width=width, map_height=height)
    connect_rooms(game_map, rooms)

    monsters = spawn_monsters(rooms, rooms[0], spawn_chance=min(
        0.5 + depth * 0.05, 0.9), depth=depth)
    items = spawn_items(rooms, rooms[0], depth=depth)
    stairs_x, stairs_y = place_stairs(game_map, rooms)

    stairs = stairs_x, stairs_y
    store = Store.on_floor(game_map, rooms, monsters, items, stairs, depth)
    return game_map, rooms, monsters, items, stairs, store


def find_available_player_spawn(game_map, rooms):
    x, y = rooms[0].center()
    return x, y
