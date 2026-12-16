"""Writing a run to disk and reading it back.

SAVE_FILE is read as config.SAVE_FILE at call time, never imported by name,
because main() can point it somewhere else after this module is loaded.
"""

import json
import os
from pathlib import Path
import random
import tempfile

from .. import config
from ..boss import PHASES
from ..config import FINAL_DEPTH, HEIGHT, INVENTORY_CAPACITY, SAVE_VERSION, WIDTH
from ..creatures.monster import Monster
from ..creatures.player import CLASS_STATS, Player
from ..items.catalog import ITEM_TYPES, create_item, mystery_wand
from ..run import Run
from ..spellbook import SPELLS
from ..strategies import STRATEGIES
from ..world.dungeon import Dungeon
from ..world.floor import Floor
from ..world.room import Room
from ..world.store import Store
from ..world.terrain import is_monster_walkable, is_walkable
from ..world.tile import Tile
from .save_error import SaveError


PLAYER_FIELDS = ('x', 'y', 'class_name', 'spells', 'constitution', 'strength',
                 'dexterity', 'intelligence', 'level', 'level_hp_gained',
                 'level_mana_gained', 'hp', 'mana', 'alive', 'depth',
                 'max_depth_reached', 'invisible_turns', 'strength_turns',
                 'strength_bonus', 'killer', 'gold', 'xp', 'arrows', 'poison_turns')
MONSTER_FIELDS = ('x', 'y', 'name', 'symbol', 'hp', 'max_hp', 'weapon_damage',
                  'damage_bonus', 'attack_bonus', 'armor_class', 'alive', 'xp',
                  'gold_range', 'sleep_turns', 'sleep_immune', 'undead',
                  'rewards_claimed', 'charm_turns', 'fear_turns',
                  'summon_turns', 'summoned', 'reach', 'arrows',
                  'strategy', 'memory', 'search_left', 'last_seen', 'splits', 'retreat_cooldown',
                  'venom', 'frozen_turns', 'confused_turns', 'phase', 'smash_at', 'smash_wait')


def item_to_data(item):
    data = {'name': item.base_name, 'x': item.x, 'y': item.y,
            'magic_bonus': item.magic_bonus, 'enhancement': item.enhancement}
    if item.charges is not None:
        data['charges'] = item.charges
        data['identified'] = item.identified
    return data


def item_from_data(data):
    known = {entry['name'] for entry in ITEM_TYPES}
    if data['name'] not in known:
        raise SaveError('The save contains an unknown item template.')
    for key in ('magic_bonus', 'enhancement'):
        if type(data[key]) is not int or data[key] < 0:
            raise SaveError('Invalid item bonus.')
    item = create_item(data['name'], data['x'], data['y'], data['magic_bonus'])
    if item.charges is not None:
        require(integer(data.get('charges'), 1) and data['charges'] <= item.charges,
                'Invalid wand charge count.')
        require(type(data.get('identified')) is bool, 'Invalid wand identification.')
        item.charges = data['charges']
        item.identified = data['identified']
    item.enhancement = data['enhancement']
    return item


def run_to_data(run):
    player = run.player
    if not player.alive or player.hp <= 0:
        raise SaveError('A dead character cannot be saved.')
    equipment = {}
    for slot, equipped in player.equipment.items():
        if equipped is None:
            equipment[slot] = None
        else:
            equipment[slot] = next(index for index, item in enumerate(player.inventory)
                                   if item is equipped)
    floors = []
    for depth, floor in sorted(run.dungeon.floors.items()):
        floors.append({
            'depth': depth, 'name': floor.name,
            'tiles': [[{'symbol': tile.symbol, 'walkable': tile.walkable,
                        'monster_walkable': tile.monster_walkable}
                       for tile in row] for row in floor.game_map],
            'rooms': [[room.x1, room.y1, room.x2 - room.x1, room.y2 - room.y1]
                      for room in floor.rooms],
            'monsters': [{name: getattr(monster, name) for name in MONSTER_FIELDS}
                         for monster in floor.monsters],
            'items': [item_to_data(item) for item in floor.items],
            'entrance': floor.entrance, 'upstairs': floor.upstairs,
            'downstairs': floor.downstairs,
            'store': (None if floor.store is None else
                      {'x': floor.store.x, 'y': floor.store.y, 'depth': floor.store.depth,
                       'name': floor.store.name, 'stock': floor.store.stock}),
        })
    return {
        'version': SAVE_VERSION,
        'player': {'state': {name: getattr(player, name) for name in PLAYER_FIELDS},
                   'inventory': [item_to_data(item) for item in player.inventory],
                   'equipment': equipment},
        'dungeon': {'width': run.dungeon.width, 'height': run.dungeon.height, 'floors': floors},
        'messages': list(run.messages), 'shop_pending': run.shop_pending,
        'random_state': random.getstate(),
    }


def require(condition, message):
    if not condition:
        raise SaveError(message)


def integer(value, minimum=None):
    return type(value) is int and (minimum is None or value >= minimum)


def coordinate(value, width, height):
    require(isinstance(value, (list, tuple)) and len(value) == 2,
            'Invalid floor coordinate.')
    x, y = value
    require(integer(x, 0) and integer(y, 0) and x < width and y < height,
            'Coordinate is outside the floor.')
    return x, y


def tuples(value):
    return tuple(tuples(item) for item in value) if isinstance(value, list) else value


def run_from_data(data):
    """Reconstruct known classes and item factories; never execute saved code."""
    try:
        require(data['version'] == SAVE_VERSION, 'Unsupported save version.')
        dimensions = data['dungeon']
        width, height = dimensions['width'], dimensions['height']
        require(integer(width, 1) and integer(height, 1), 'Invalid map dimensions.')
        raw_player = data['player']
        state = raw_player['state']
        require(state['class_name'] in CLASS_STATS, 'Unknown character class.')
        require(state['alive'] is True and integer(state['hp'], 1), 'This character is dead.')
        for name in PLAYER_FIELDS:
            if name not in ('class_name', 'spells', 'alive', 'killer'):
                require(integer(state[name], 0), f'Invalid player field: {name}.')
        require(state['level'] >= 1 and state['depth'] >= 1, 'Invalid character level or floor.')
        require(state['max_depth_reached'] >= state['depth'], 'Invalid deepest floor.')
        require(state['killer'] is None or isinstance(state['killer'], str), 'Invalid killer name.')
        require(isinstance(state['spells'], list) and all(name in SPELLS for name in state['spells'])
                and len(set(state['spells'])) == len(state['spells']), 'Invalid spellbook.')
        player = Player(0, 0, state['class_name'])
        for name in PLAYER_FIELDS:
            setattr(player, name, state[name])
        player.inventory = [item_from_data(item) for item in raw_player['inventory']]
        require(len(player.inventory) <= INVENTORY_CAPACITY, 'Backpack is too large.')
        require(all(item.x is None and item.y is None for item in player.inventory),
                'Carried items cannot occupy floor tiles.')
        equipment = raw_player['equipment']
        if player.class_name != 'Ranger' and set(equipment) == {'weapon', 'armor', 'shield'}:
            equipment = dict(equipment, bow=None)
        require(set(equipment) == set(player.equipment), 'Invalid equipment slots.')
        player.equipment = {}
        for slot, index in equipment.items():
            require(index is None or (integer(index, 0) and index < len(player.inventory)),
                    'Invalid equipped item reference.')
            item = player.inventory[index] if index is not None else None
            require(item is None or item.slot == slot, 'Equipment is in the wrong slot.')
            player.equipment[slot] = item
        require(0 < player.hp <= player.max_hp and 0 <= player.mana <= player.max_mana,
                'Character resources exceed their limits.')
        dungeon = Dungeon(width, height)
        for raw_floor in dimensions['floors']:
            depth = raw_floor['depth']
            require(integer(depth, 1) and depth <= FINAL_DEPTH and depth not in dungeon.floors, 'Invalid or duplicate floor.')
            floor = Floor.__new__(Floor)
            floor.depth, floor.name = depth, raw_floor['name']
            require(isinstance(floor.name, str), 'Invalid floor name.')
            tiles = raw_floor['tiles']
            require(len(tiles) == height and all(len(row) == width for row in tiles), 'Map dimensions changed.')
            floor.game_map = []
            for row in tiles:
                restored = []
                for tile in row:
                    require(isinstance(tile['symbol'], str) and len(tile['symbol']) == 1
                            and type(tile['walkable']) is bool and type(tile['monster_walkable']) is bool,
                            'Invalid tile.')
                    restored.append(Tile(tile['symbol'], tile['walkable'], tile['monster_walkable']))
                floor.game_map.append(restored)
            floor.rooms = [Room(*room) for room in raw_floor['rooms']]
            floor.entrance = coordinate(raw_floor['entrance'], width, height)
            floor.upstairs = (None if raw_floor['upstairs'] is None else
                              coordinate(raw_floor['upstairs'], width, height))
            landings = [floor.entrance]
            if depth == FINAL_DEPTH:
                require(raw_floor['downstairs'] is None, 'Unexpected final staircase.')
                floor.downstairs = None
            else:
                floor.downstairs = coordinate(raw_floor['downstairs'], width, height)
                landings.append(floor.downstairs)
            require(floor.entrance != floor.downstairs, 'Stair landings overlap.')
            require(floor.upstairs == (floor.entrance if depth > 1 else None), 'Invalid upstairs connection.')
            for x, y in landings:
                require(is_walkable(floor.game_map, x, y)
                        and not is_monster_walkable(floor.game_map, x, y), 'Invalid reserved landing.')
            floor.monsters = []
            occupied = set()
            for raw in raw_floor['monsters']:
                # Earlier saves in this chapter predate the retreat timer.
                if 'retreat_cooldown' not in raw:
                    raw = dict(raw, retreat_cooldown=0)
                for name in MONSTER_FIELDS:
                    require(name in raw, f'Missing creature field: {name}.')
                for name in ('alive', 'sleep_immune', 'undead', 'rewards_claimed', 'summoned', 'splits'):
                    require(type(raw[name]) is bool, 'Invalid creature flag.')
                for name in MONSTER_FIELDS:
                    if name not in ('name', 'symbol', 'gold_range', 'alive', 'sleep_immune',
                                    'undead', 'rewards_claimed', 'summoned', 'splits',
                                    'strategy', 'last_seen', 'phase', 'smash_at'):
                        require(integer(raw[name]), 'Invalid creature stat.')
                require(isinstance(raw['strategy'], str) and raw['strategy'] in STRATEGIES,
                        'Unknown monster strategy.')
                require(0 <= raw['smash_wait'] <= 2, 'Invalid smash timer.')
                if raw['strategy'] == 'king':
                    require(depth == FINAL_DEPTH and raw['phase'] in PHASES
                            and (raw['phase'] == 'fallen') == (not raw['alive']),
                            'Invalid boss phase.')
                    if raw['smash_at'] is not None:
                        x, y = coordinate(raw['smash_at'], width, height)
                        require(raw['alive'] and abs(x - raw['x']) + abs(y - raw['y']) == 1,
                                'Invalid smash target.')
                else:
                    require(raw['phase'] is None and raw['smash_at'] is None
                            and raw['smash_wait'] == 0, 'Unexpected boss state.')
                require(0 <= raw['retreat_cooldown'] <= 2, 'Invalid retreat cooldown.')
                require(0 <= raw['search_left'] <= raw['memory'], 'Invalid search duration.')
                require((raw['last_seen'] is None) == (raw['search_left'] == 0),
                        'Invalid monster memory.')
                if raw['last_seen'] is not None:
                    coordinate(raw['last_seen'], width, height)
                for field in ('venom', 'frozen_turns', 'confused_turns', 'sleep_turns', 'fear_turns'):
                    require(raw[field] >= 0, 'Invalid status duration.')
                require(raw['reach'] >= 0 and raw['arrows'] >= 0, 'Invalid monster range or arrows.')
                point = coordinate((raw['x'], raw['y']), width, height)
                require(isinstance(raw['name'], str) and isinstance(raw['symbol'], str)
                        and len(raw['symbol']) == 1 and raw['max_hp'] > 0
                        and 0 <= raw['hp'] <= raw['max_hp'] and raw['weapon_damage'] >= 1,
                        'Invalid creature data.')
                gold = raw['gold_range']
                require(len(gold) == 2 and all(integer(n, 0) for n in gold) and gold[0] <= gold[1],
                        'Invalid creature treasure.')
                monster = Monster(raw['x'], raw['y'], raw['name'], raw['symbol'], raw['max_hp'],
                                       raw['weapon_damage'], raw['xp'], tuple(gold),
                                       raw['attack_bonus'], raw['armor_class'], raw['sleep_immune'], raw['undead'])
                for name in MONSTER_FIELDS:
                    value = raw[name]
                    if name in ('gold_range', 'last_seen', 'smash_at') and value is not None:
                        value = tuple(value)
                    setattr(monster, name, value)
                if monster.alive:
                    require(monster.hp > 0 and point not in occupied
                            and is_monster_walkable(floor.game_map, *point), 'Invalid creature position.')
                    occupied.add(point)
                floor.monsters.append(monster)
            if depth == FINAL_DEPTH:
                kings = [m for m in floor.monsters if m.strategy == 'king']
                require(len(kings) == 1, 'Expected one Goblin King.')
                # Earlier version 7 saves have no exit, even after the fight.
                if not kings[0].alive:
                    floor.open_exit()
                gates = [tile for row in floor.game_map for tile in row if tile.symbol == '+']
                require(len(gates) == int(kings[0].alive) and all(not t.walkable for t in gates),
                        'Invalid treasury gate.')
                require(not any(t.symbol == '>' for row in floor.game_map for t in row),
                        'Unexpected downstairs tile.')
            floor.items = [item_from_data(item) for item in raw_floor['items']]
            for item in floor.items:
                coordinate((item.x, item.y), width, height)
                require(is_walkable(floor.game_map, item.x, item.y), 'Item is inside a wall.')
            raw_store = raw_floor['store']
            floor.store = None
            if raw_store is not None:
                x, y = coordinate((raw_store['x'], raw_store['y']), width, height)
                require(raw_store['depth'] == depth and depth in (1, 5), 'Invalid store floor.')
                require(floor.game_map[y][x].symbol == '$', 'Store tile is missing.')
                store = Store(x, y, depth)
                store.name = raw_store['name']
                require(isinstance(store.name, str), 'Invalid store name.')
                for entry in raw_store['stock']:
                    require(entry['name'] in {t['name'] for t in ITEM_TYPES}
                            and integer(entry['price'], 0) and integer(entry['magic_bonus'], 0)
                            and (entry['quantity'] is None or integer(entry['quantity'], 0)), 'Invalid shop offer.')
                store.stock = raw_store['stock']
                floor.store = store
            dungeon.floors[depth] = floor
        require(player.depth in dungeon.floors, 'Current floor is missing.')
        current = dungeon.floors[player.depth]
        position = coordinate((player.x, player.y), width, height)
        require(is_walkable(current.game_map, *position)
                and all(not m.alive or (m.x, m.y) != position for m in current.monsters), 'Player landing is blocked.')
        require(type(data['shop_pending']) is bool and isinstance(data['messages'], list)
                and all(isinstance(message, str) for message in data['messages']), 'Invalid pending messages.')
        rng_state = tuples(data['random_state'])
        random.Random().setstate(rng_state)  # Validate without changing the live RNG.
        return Run(player, dungeon, data['messages'], data['shop_pending'], rng_state)
    except SaveError:
        raise
    except (KeyError, TypeError, ValueError, AttributeError, IndexError, StopIteration) as exc:
        raise SaveError(f'The save is incomplete or invalid: {exc}') from exc


def save_run(run, path=None):
    path = config.SAVE_FILE if path is None else Path(path)
    temporary = None
    try:
        data = run_to_data(run)
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=path.parent,
                                         prefix='.saved_run-', suffix='.tmp', delete=False) as handle:
            temporary = Path(handle.name)
            json.dump(data, handle, indent=2, allow_nan=False)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except (OSError, TypeError, ValueError, StopIteration) as exc:
        raise SaveError(f'Could not save the run: {exc}') from exc
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def load_run(path=None):
    path = config.SAVE_FILE if path is None else Path(path)
    try:
        return run_from_data(json.loads(path.read_text(encoding='utf-8')))
    except (OSError, ValueError) as exc:
        raise SaveError(f'Could not read the saved run: {exc}') from exc


def delete_save(path=None):
    path = config.SAVE_FILE if path is None else Path(path)
    path.unlink(missing_ok=True)


def new_run(player, width=None, height=None):
    player.inventory.append(mystery_wand())
    dungeon = Dungeon(width or WIDTH, height or HEIGHT)
    floor = dungeon.get_floor(player.depth)
    player.x, player.y = floor.entrance
    player.max_depth_reached = max(player.max_depth_reached, player.depth)
    return Run(player, dungeon)
