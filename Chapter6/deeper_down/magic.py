"""Casting spells: targeting, risk checks, and effects."""

import random

from . import screen
from .status import MONSTER_EFFECTS, refresh, status_text
from .combat import apply_damage, defender_name, reward_kill
from .creatures.monster import Monster
from .spellbook import SPELLS, spell_details
from .world.terrain import (distance_between, has_line_of_sight,
                            is_monster_walkable, is_walkable)


def summon_positions(player, game_map, monsters):
    occupied = {(m.x, m.y) for m in monsters if m.alive}
    return [(player.x + dx, player.y + dy)
            for dx, dy in [(0, -1), (0, 1), (-1, 0), (1, 0)]
            if is_monster_walkable(game_map, player.x + dx, player.y + dy)
            and (player.x + dx, player.y + dy) not in occupied]


def teleport_positions(player, game_map, monsters):
    occupied = {(m.x, m.y) for m in monsters if m.alive}
    occupied.add((player.x, player.y))
    # Deliberately includes walls: the confirmation shows the exact risk.
    return [(x, y) for y in range(1, len(game_map) - 1)
            for x in range(1, len(game_map[y]) - 1) if (x, y) not in occupied]


def turn_targets(player, game_map, monsters):
    return [m for m in monsters if m.alive and not m.friendly and m.undead
            and distance_between(player, m) <= SPELLS['Turn Undead']['range']
            and has_line_of_sight(game_map, (player.x, player.y), (m.x, m.y))]


def fireball_tiles(target, game_map):
    return {(target.x + dx, target.y + dy)
            for dx, dy in [(0, 0), (0, -1), (0, 1), (-1, 0), (1, 0)]
            if is_walkable(game_map, target.x + dx, target.y + dy)
            and has_line_of_sight(game_map, (target.x, target.y),
                                  (target.x + dx, target.y + dy))}


def fireball_victims(player, target, game_map, monsters):
    tiles = fireball_tiles(target, game_map)
    return [actor for actor in [player] + list(monsters)
            if actor.alive and (actor.x, actor.y) in tiles]


def confirm_spell_risk(player, spell_name, target, game_map, monsters):
    screen.clear_screen()
    if spell_name == 'Fireball':
        tiles = fireball_tiles(target, game_map)
        screen.render_map(game_map, player, monsters, blast=tiles)
        bonus = spell_details(player, spell_name)['damage_bonus']
        print(f"FIREBALL: red tiles take 2d6 + {bonus} damage, including you and allies.")
        for victim in fireball_victims(player, target, game_map, monsters):
            label = 'YOU' if victim is player else victim.name
            print(f"In blast: {label} at ({victim.x}, {victim.y})")
    elif spell_name == 'Teleport':
        destinations = teleport_positions(player, game_map, monsters)
        walls = sum(not is_walkable(game_map, x, y) for x, y in destinations)
        risk = 100 * walls / len(destinations) if destinations else 0
        print(f"TELEPORT: {risk:.1f}% of possible destinations are walls.")
        print("Landing in a wall is FATAL. Destination is random, not chosen.")
    else:
        return True
    print("y: cast and accept the risk. Any other key: cancel without cost.")
    return screen.get_key() == 'y'


def attempt_cast(player, spell_name, target, game_map, monsters, messages, animate=None):
    error = spell_target_error(player, spell_name, target, game_map, monsters)
    if error is not None:
        messages.append(error)
        return False
    if (spell_name in ('Fireball', 'Teleport')
            and not confirm_spell_risk(player, spell_name, target, game_map, monsters)):
        return False
    return cast_spell(player, spell_name, target, game_map, monsters, messages, animate)


def spell_target_error(player, spell_name, target, game_map, monsters):
    if not player.alive:
        return "You cannot cast after the run has ended."
    if spell_name not in SPELLS or spell_name not in player.spells:
        return "You have not learned that spell."
    spell = spell_details(player, spell_name)
    if player.mana < spell['mana']:
        return f"Not enough mana for {spell_name}."
    if spell.get('self'):
        if (spell_name == 'Strength' and player.strength_turns >= spell['duration']
                and player.strength_bonus >= spell['strength_bonus']):
            return "Strength is already at full duration."
        if spell_name == 'Summon Ally':
            if any(m.alive and m.summoned for m in monsters):
                return "You already have a summoned guardian."
            if not summon_positions(player, game_map, monsters):
                return "There is no empty adjacent floor for a guardian."
        if spell_name == 'Turn Undead' and not turn_targets(player, game_map, monsters):
            return "No hostile undead are in range and line of sight."
        if spell_name == 'Teleport' and not teleport_positions(player, game_map, monsters):
            return "There is nowhere else to teleport."
        return None
    if target not in monsters or not target.alive or target.hp <= 0:
        return "Choose a living monster on this floor."
    if target.friendly:
        return "That creature is your ally."
    distance = distance_between(player, target)
    if distance > spell['range']:
        return f"{target.name} is out of range ({distance}/{spell['range']})."
    if not has_line_of_sight(game_map, (player.x, player.y), (target.x, target.y)):
        return "A wall blocks the spell's line of sight."
    if spell_name in ('Sleep', 'Charm Monster'):
        if target.undead or target.sleep_immune:
            return f"{target.name} is immune to {spell_name}."
        if spell_name == 'Sleep' and target.sleep_turns >= spell['duration']:
            return f"{target.name} is already asleep for the full duration."
    return None


def cast_spell(player, spell_name, target, game_map, monsters, messages,
               animate=None):
    error = spell_target_error(player, spell_name, target, game_map, monsters)
    if error is not None:
        messages.append(error)
        return False
    details = spell_details(player, spell_name)
    player.mana -= details['mana']
    if spell_name == 'Magic Missile':
        if animate is not None:
            animate(target)
        damage = random.randint(1, 6) + 2 + details['damage_bonus']
        message, killed = apply_damage(
            player, target, damage,
            f"Your Magic Missile hits {target.name} for {damage} damage.",
        )
        messages.append(message)
        reward_kill(player, killed, messages)
    elif spell_name == 'Sleep':
        refresh(target, 'sleep_turns', details['duration'])
        messages.append(f"{target.name} falls asleep for {target.sleep_turns} actions.")
    elif spell_name == 'Fireball':
        damage = random.randint(1, 6) + random.randint(1, 6) + details['damage_bonus']
        victims = fireball_victims(player, target, game_map, monsters)
        killed_monsters = []
        for victim in victims:
            message, killed = apply_damage(
                player, victim, damage,
                f"Fireball hits {defender_name(victim)} for {damage} damage.",
            )
            messages.append(message)
            if isinstance(killed, Monster):
                killed_monsters.append(killed)
        for killed in killed_monsters:
            reward_kill(player, killed, messages)
    elif spell_name == 'Strength':
        player.strength_turns = details['duration']
        player.strength_bonus = details['strength_bonus']
        messages.append(
            f"Magical strength: +{player.strength_bonus} melee damage "
            f"for {player.strength_turns} phases."
        )
    elif spell_name == 'Summon Ally':
        x, y = random.choice(summon_positions(player, game_map, monsters))
        ally = Monster(x, y, 'Summoned Guardian', 'h', 12, 6, 0, (0, 0),
                       attack_bonus=2, armor_class=12)
        ally.summoned = True
        ally.summon_turns = details['duration']
        ally.rewards_claimed = True
        monsters.append(ally)
        messages.append(f"A guardian arrives to fight for {ally.summon_turns} actions!")
    elif spell_name == 'Charm Monster':
        target.last_seen = None
        target.search_left = 0
        target.charm_turns = details['duration']
        target.sleep_turns = 0
        messages.append(f"{target.name} joins you for {target.charm_turns} actions. Your damage breaks charm.")
    elif spell_name == 'Turn Undead':
        for undead in turn_targets(player, game_map, monsters):
            refresh(undead, 'fear_turns', details['duration'])
            messages.append(f"{undead.name} recoils and will flee for {undead.fear_turns} actions!")
    elif spell_name == 'Teleport':
        player.x, player.y = random.choice(teleport_positions(player, game_map, monsters))
        if not is_walkable(game_map, player.x, player.y):
            player.hp = 0
            player.alive = False
            player.killer = 'a teleport mishap'
            messages.append("You materialize inside solid stone. Your run ends.")
        else:
            messages.append("Space folds. You appear elsewhere on this floor!")
    return True


def show_cast_menu(player, game_map, monsters, messages, animate=None):
    if not player.spells:
        messages.append("Your spellbook is empty. Use a spell scroll to learn.")
        return False
    while True:
        screen.clear_screen()
        print(f"SPELLBOOK - Mana {player.mana}/{player.max_mana}")
        for number, name in enumerate(player.spells, start=1):
            spell = spell_details(player, name)
            reach = 'self' if spell.get('self') else f"range {spell['range']}"
            print(f"{number}. {name}: {spell['mana']} mana, {reach}")
            print(f"   {spell['description']}")
        print("Choose a spell. A sole target is automatic; otherwise choose a target. Escape cancels.")
        key = screen.get_key()
        if key == '\x1b':
            return False
        if len(key) != 1 or key not in '123456789':
            continue
        index = int(key) - 1
        if index >= len(player.spells):
            continue
        spell_name = player.spells[index]
        if player.mana < SPELLS[spell_name]['mana']:
            messages.append(f"Not enough mana for {spell_name}.")
            return False
        if SPELLS[spell_name].get('self'):
            return attempt_cast(player, spell_name, None, game_map, monsters, messages)
        return show_spell_targets(
            player, spell_name, game_map, monsters, messages, animate
        )


def show_spell_targets(player, spell_name, game_map, monsters, messages,
                       animate=None):
    targets = sorted(
        (monster for monster in monsters
         if monster.alive and monster.hp > 0
         and not monster.friendly
         and distance_between(player, monster) <= SPELLS[spell_name]['range']),
        key=lambda monster: (abs(monster.x - player.x) + abs(monster.y - player.y),
                             monster.y, monster.x),
    )
    if not targets:
        messages.append(f"No hostile targets are within {spell_name} range.")
        return False
    if len(targets) == 1:
        return attempt_cast(player, spell_name, targets[0], game_map, monsters,
                          messages, animate)
    page = 0
    detail = "Choose a target to cast. Escape cancels. n/p: next/previous page."
    while True:
        screen.clear_screen()
        screen.render_map(game_map, player, monsters)
        print(f"{spell_name} - Mana {player.mana}/{player.max_mana}")
        print(f"Target page {page + 1}/{(len(targets) + 8) // 9}")
        visible = targets[page * 9:page * 9 + 9]
        for number, target in enumerate(visible, start=1):
            error = spell_target_error(player, spell_name, target, game_map, monsters)
            status = error if error is not None else 'ready'
            print(f"{number}. {target.name} ({target.x}, {target.y}) "
                  f"HP {target.hp}/{target.max_hp}: {status}  {status_text(target, MONSTER_EFFECTS)}")
        print(detail)
        key = screen.get_key()
        if key == '\x1b':
            return False
        if key == 'n' and (page + 1) * 9 < len(targets):
            page += 1
        elif key == 'p' and page > 0:
            page -= 1
        elif len(key) == 1 and key in '123456789':
            index = int(key) - 1
            if index < len(visible):
                error = spell_target_error(player, spell_name, visible[index], game_map, monsters)
                if error is not None:
                    detail = error
                    continue
                return attempt_cast(player, spell_name, visible[index], game_map, monsters,
                                    messages, animate)
