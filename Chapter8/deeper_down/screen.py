"""The terminal front end.

Every module that draws or reads keys goes through this module by name:
    from . import screen
    screen.get_key()
The PyGame front end replaces these functions on this module while it runs,
and every caller picks up the replacement on its next call.
"""

import os
import sys
import time

from colorama import Fore, Style, init

from .config import ANIMATE_SPELLS, MISSILE_FRAME_SECONDS, MISSILE_IMPACT_SECONDS
from .ending import print_results
from .status import PLAYER_EFFECTS, status_text
from .world.terrain import missile_path

init()


def show_results(results):
    clear_screen()
    print_results(results)


TILE_COLORS = {
    '#': Fore.BLACK,
    '.': Fore.YELLOW,
    '>': Fore.CYAN,
    '<': Style.BRIGHT + Fore.CYAN,
    '$': Style.BRIGHT + Fore.YELLOW,
    'X': Style.BRIGHT + Fore.YELLOW,
}

ENTITY_COLORS = {
    '@': Style.BRIGHT + Fore.GREEN,
    '!': Style.BRIGHT + Fore.BLUE,
    '/': Style.BRIGHT + Fore.BLUE,
    '=': Style.BRIGHT + Fore.YELLOW,
    '*': Style.BRIGHT + Fore.CYAN,
    ')': Fore.CYAN,
    '[': Fore.BLUE,
    'o': Fore.BLUE,
    '~': Style.BRIGHT + Fore.CYAN,
    '?': Style.BRIGHT + Fore.MAGENTA,
    'h': Style.BRIGHT + Fore.GREEN,
}

if os.name == 'nt':
    import msvcrt

    def get_key():
        key = msvcrt.getch()
        if key in (b'\x00', b'\xe0'):
            msvcrt.getch()
            return ''
        return key.decode('utf-8', errors='ignore').lower()
else:
    import tty
    import termios

    def get_key():
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            return sys.stdin.read(1).lower()
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)


def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')


def render_map(game_map, player, monsters, items=None, projectile=None, blast=None):
    if items is None:
        items = []
    monster_positions = {(m.x, m.y): m for m in monsters if m.alive}
    item_positions = {(i.x, i.y): i.symbol for i in items}

    for y, row in enumerate(game_map):
        line = ''
        for x, tile in enumerate(row):
            if x == player.x and y == player.y:
                symbol = '@'
                color = Style.DIM + \
                    Fore.GREEN if player.is_invisible else ENTITY_COLORS.get(
                        '@', Fore.WHITE)
            elif (x, y) == projectile:
                symbol = '*'
                color = Style.BRIGHT + Fore.CYAN
            elif (x, y) in monster_positions:
                actor = monster_positions[(x, y)]
                symbol = actor.symbol
                if actor.friendly:
                    color = Style.BRIGHT + Fore.GREEN
                elif actor.frozen_turns:
                    color = Style.BRIGHT + Fore.CYAN
                elif actor.confused_turns:
                    color = Style.BRIGHT + Fore.YELLOW
                elif actor.undead:
                    color = Style.BRIGHT + Fore.MAGENTA
                else:
                    color = Style.BRIGHT + Fore.RED
            elif (x, y) in item_positions:
                symbol = item_positions[(x, y)]
                color = ENTITY_COLORS.get(symbol, Fore.WHITE)
            else:
                symbol = tile.symbol
                color = TILE_COLORS.get(symbol, Fore.WHITE)
            if blast is not None and (x, y) in blast:
                color = Style.BRIGHT + Fore.RED
            line += color + symbol + Style.RESET_ALL
        print(line)


def show_character_stats(player):
    print(
        f"{player.class_name}  CON {player.constitution}  "
        f"STR {player.strength}  DEX {player.dexterity}  "
        f"INT {player.intelligence}"
    )
    low = max(1, 1 + player.damage_bonus)
    high = max(1, player.weapon_damage + player.damage_bonus)
    print(
        f"HP: {player.hp}/{player.max_hp}  "
        f"Mana: {player.mana}/{player.max_mana}"
    )
    print(
        f"Melee: {low}-{high}  "
        f"To hit: {player.attack_bonus:+d}  AC: {player.armor_class}"
    )
    print(
        f"HP at next level: +{player.hp_per_level} "
        "(before that level\'s stat choice)"
    )
    print(f"Mana at next level: +{player.mana_per_level} (before the stat choice)")
    gear = '  '.join(
        f"{slot.title()}: {item.name if item is not None else 'none'}"
        for slot, item in player.equipment.items()
    )
    print(gear)
    effects = status_text(player, PLAYER_EFFECTS)
    if effects:
        print(f"Status: {effects}")
    print(f"Arrows: {player.arrows}  (f to fire)")
    if player.strength_turns:
        print(f"Strength spell: +{player.strength_bonus} melee damage, {player.strength_turns} phases left")
    print("Spells: " + (", ".join(player.spells) if player.spells else "none yet"))


def animate_projectile(player, target, game_map, monsters, items, source=None, wand=False):
    # Skip animation in redirected output and automated/non-terminal runs.
    if not ANIMATE_SPELLS or not sys.stdout.isatty():
        return
    origin = source if source is not None else player
    path = missile_path((origin.x, origin.y), (target.x, target.y))
    for position in path[1:]:
        clear_screen()
        render_map(game_map, player, monsters, items, projectile=position)
        if wand:
            print(f"Wand -> {target.name}")
        elif source is None:
            print(f"Magic Missile -> {target.name}  Mana: {player.mana}/{player.max_mana}")
        else:
            print(f"Arrow from {getattr(source, 'name', 'you')} to {getattr(target, 'name', 'you')}")
        sys.stdout.flush()
        delay = (MISSILE_IMPACT_SECONDS if position == path[-1]
                 else MISSILE_FRAME_SECONDS)
        time.sleep(delay)


def show_title_screen():
    print(Fore.GREEN + "=" * 40)
    print("           THE DEEPER DOWN")
    print("        A Python Roguelike")
    print("=" * 40)
    print()
    print("Move with w/a/s/d. Walk into monsters to fight them.")
    print("Defeat Grubnak on floor 5, then walk onto X in the treasury to win.")
    print("Find > to descend or < to ascend. Press Enter while on stairs.")
    print("Visited floors and shop stock persist during this run. Death is permanent.")
    print("Stores ($) on floors 1 and 5. Step onto one to enter; b reopens it.")
    print("i: inventory; 1-9: select; u: use/equip; r: remove; d: drop.")
    print("g: pick up one item here. .: wait.")
    print("Gear stays in the nine-slot backpack. Escape closes inventory.")
    print("Each level: constitution-based HP and one stat choice (maximum score 18).")
    print("Rare stat potions grant +1 for this run, also capped at 18.")
    print("Items: = 12 arrows, / whetstone.")
    print("z: choose a wand (~). Select a target to spend one charge.")
    print("Bow: f to choose a target. Escape cancels.")
    print("c: cast; Fireball and dangerous Teleport require confirmation.")
    print("Natural 20: double melee damage. Natural 1: may drop your weapon.")
    print()
    input("Press Enter to descend into the dungeon..." + Style.RESET_ALL)
