"""How monsters and allies decide what to do on their turn."""

import random

from .ranged import in_range, shoot
from .combat import attack, reward_kill
from .creatures.monster import Monster
from .world.terrain import distance_between, has_line_of_sight, is_monster_walkable


def move_actor(actor, target, game_map, monsters, player, fleeing=False):
    occupied = {(other.x, other.y) for other in monsters
                if other.alive and other is not actor}
    occupied.add((player.x, player.y))
    candidates = [(actor.x + dx, actor.y + dy)
                  for dx, dy in [(0, -1), (0, 1), (-1, 0), (1, 0)]
                  if is_monster_walkable(game_map, actor.x + dx, actor.y + dy)
                  and (actor.x + dx, actor.y + dy) not in occupied]
    if not candidates:
        return
    score = lambda point: abs(point[0] - target.x) + abs(point[1] - target.y)
    best_distance = (max(score(point) for point in candidates) if fleeing
                     else min(score(point) for point in candidates))
    best_steps = [point for point in candidates if score(point) == best_distance]
    chosen = random.choice(best_steps) if len(best_steps) > 1 else best_steps[0]
    previous = distance_between(actor, target)
    if (fleeing and score(chosen) > previous) or (not fleeing and score(chosen) < previous):
        actor.x, actor.y = chosen


def monster_take_turn(monster, player, game_map, monsters, messages, animate=None):
    if not monster.alive or not player.alive:
        return
    try:
        if monster.sleep_turns > 0:
            monster.sleep_turns -= 1
            if monster.sleep_turns == 0:
                messages.append(f"{monster.name} wakes up. It can act next turn.")
            return
        if monster.fear_turns > 0:
            monster.fear_turns -= 1
            move_actor(monster, player, game_map, monsters, player, fleeing=True)
            if monster.fear_turns == 0:
                messages.append(f"{monster.name} overcomes its fear.")
            return
        if monster.friendly:
            enemies = [other for other in monsters
                       if other.alive and not other.friendly]
        else:
            enemies = [other for other in monsters
                       if other.alive and other.friendly]
            if not player.is_invisible:
                enemies.append(player)
        enemies = [enemy for enemy in enemies
                   if distance_between(monster, enemy) <= 8
                   and has_line_of_sight(game_map, (monster.x, monster.y),
                                         (enemy.x, enemy.y))]
        if not enemies:
            if monster.friendly and distance_between(monster, player) > 1:
                move_actor(monster, player, game_map, monsters, player)
            return
        target = min(enemies, key=lambda enemy: distance_between(monster, enemy))
        if distance_between(monster, target) == 1:
            message, killed = attack(monster, target)
            messages.append(message)
        elif monster.arrows and in_range(monster, target, monster.reach, game_map):
            killed = shoot(monster, target, monster.attack_bonus,
                           monster.weapon_damage, 0, messages, animate)
        else:
            move_actor(monster, target, game_map, monsters, player)
            return
        if monster.friendly and isinstance(killed, Monster):
            reward_kill(player, killed, messages)
    finally:
        if monster.alive and monster.charm_turns > 0:
            monster.charm_turns -= 1
            if monster.charm_turns == 0:
                messages.append(f"{monster.name}'s charm ends. It is hostile again!")
        if monster.alive and monster.summoned:
            monster.summon_turns -= 1
            if monster.summon_turns <= 0:
                monster.alive = False
                messages.append("Your guardian\'s summoning expires.")
