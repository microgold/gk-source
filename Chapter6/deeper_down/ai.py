"""One turn for an enemy or ally, including perception and status effects."""

import random

from .boss import royal_action, smash
from .combat import attack, reward_kill
from .creatures.monster import Monster
from .creatures.slime import split_slime
from .ranged import shoot
from .status import MONSTER_EFFECTS, tick
from .strategies import STRATEGIES
from .world.routes import next_step, open_steps, retreat_step
from .world.terrain import distance_between, has_line_of_sight


def visible_enemy(monster, player, game_map, monsters):
    enemies = [m for m in monsters if m.alive and m.friendly != monster.friendly]
    if not monster.friendly and not player.is_invisible:
        enemies.append(player)
    visible = (m for m in enemies if distance_between(monster, m) <= 8
               and has_line_of_sight(game_map, (monster.x, monster.y), (m.x, m.y)))
    return min(visible, key=lambda m: distance_between(monster, m), default=None)


def pursue(monster, goal, game_map, occupied):
    step = next_step((monster.x, monster.y), goal, game_map, occupied)
    if step is not None:
        monster.x, monster.y = step


def search(monster, player, game_map, occupied):
    if monster.last_seen is not None:
        pursue(monster, monster.last_seen, game_map, occupied)
        monster.search_left -= 1
        if monster.search_left <= 0 or (monster.x, monster.y) == monster.last_seen:
            monster.last_seen = None
            monster.search_left = 0
    elif monster.friendly:
        pursue(monster, (player.x, player.y), game_map, occupied)


def affected_turn(monster, player, game_map, occupied, messages):
    field = next((key for key in MONSTER_EFFECTS if getattr(monster, key)), None)
    if field is None:
        return False

    start = monster.x, monster.y
    if field == 'fear_turns':
        step = retreat_step(start, (player.x, player.y), game_map, occupied)
        if step is not None:
            monster.x, monster.y = step
    elif field == 'confused_turns':
        choices = list(open_steps(start, game_map, occupied))
        if choices:
            monster.x, monster.y = random.choice(choices)

    # Sleep and frost use up the action in place.
    if tick(monster, field):
        messages.append(f"{monster.name}: {MONSTER_EFFECTS[field]} ends.")
    return True


def monster_take_turn(monster, player, game_map, monsters, messages, animate=None):
    if not monster.alive or not player.alive:
        return
    try:
        occupied = {(m.x, m.y) for m in monsters if m.alive}
        occupied.add((player.x, player.y))
        start = monster.x, monster.y
        if affected_turn(monster, player, game_map, occupied, messages):
            monster.smash_at = None
            return
        if monster.smash_at is not None:
            smash(monster, player, monsters, messages)
            return

        target = visible_enemy(monster, player, game_map, monsters)
        if target is None:
            search(monster, player, game_map, occupied)
            return

        goal = target.x, target.y
        monster.last_seen = goal if monster.memory else None
        monster.search_left = monster.memory
        step = None
        if monster.retreat_cooldown == 0:
            step = retreat_step(start, goal, game_map, occupied)
        decide = STRATEGIES[monster.strategy]
        action = decide(monster, distance_between(monster, target), step is not None)
        if monster.smash_wait:
            monster.smash_wait -= 1
        if action in ('guards', 'rage', 'archer', 'windup'):
            royal_action(action, monster, target, game_map, occupied, monsters, messages)
            return
        if action == 'retreat':
            monster.retreat_cooldown = 3
            monster.x, monster.y = step
            return
        if action == 'advance':
            pursue(monster, goal, game_map, occupied)
            return
        if action == 'shoot':
            killed = shoot(monster, target, monster.attack_bonus,
                           monster.weapon_damage, 0, messages, animate)
        elif action == 'melee':
            message, killed = attack(monster, target)
            messages.append(message)
        else:
            raise ValueError(f"Unknown monster action: {action}")
        if monster.friendly and isinstance(killed, Monster):
            reward_kill(player, killed, messages)
    finally:
        # Count the retreat itself, then block the next two actions.
        if monster.retreat_cooldown > 0:
            monster.retreat_cooldown -= 1
        if monster.alive and monster.charm_turns > 0:
            monster.charm_turns -= 1
            if monster.charm_turns == 0:
                monster.last_seen = None
                monster.search_left = 0
                messages.append(f"{monster.name}'s charm ends. It is hostile again!")
        if monster.alive and monster.summoned:
            monster.summon_turns -= 1
            if monster.summon_turns <= 0:
                monster.alive = False
                messages.append("Your guardian\'s summoning expires.")


def monster_phase(player, game_map, monsters, messages, animate=None):
    # Resolve reactions after the player and after each monster action.
    turn_order = list(monsters)
    resting = set()

    def resolve_splits():
        for actor in turn_order:
            if actor.split_pending and split_slime(actor, player, game_map, monsters, messages):
                resting.add(actor)

    resolve_splits()
    for actor in turn_order:
        if not player.alive:
            break
        if actor.alive and actor not in resting:
            monster_take_turn(actor, player, game_map, monsters, messages, animate)
            resolve_splits()
