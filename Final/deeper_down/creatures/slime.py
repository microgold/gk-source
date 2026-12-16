"""Resolve a surviving slime's reaction after a complete action."""

from copy import copy

from ..world.routes import open_steps


def split_slime(slime, player, game_map, monsters, messages):
    slime.split_pending = False
    if not slime.alive or not slime.splits or slime.hp < 2:
        return False
    occupied = {(m.x, m.y) for m in monsters if m.alive}
    occupied.add((player.x, player.y))
    space = next(open_steps((slime.x, slime.y), game_map, occupied), None)
    if space is None:
        return False

    slime.name = 'Small Slime'
    slime.splits = False
    slime.weapon_damage = max(1, slime.weapon_damage // 2)
    child = copy(slime)
    child.x, child.y = space
    child.hp = slime.hp // 2
    slime.hp -= child.hp
    child.max_hp = child.hp
    slime.max_hp = slime.hp
    child.xp = slime.xp // 2
    slime.xp -= child.xp
    child.gold_range = (0, 0)
    monsters.append(child)
    messages.append("The slime splits in two!")
    return True
