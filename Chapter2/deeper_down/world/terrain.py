"""Questions about the map that every other module asks.

Can something stand here? Can it see that? How far apart are two things?
"""

from .tile import WALL


def create_empty_map(width, height):
    return [[WALL for _ in range(width)] for _ in range(height)]


def is_walkable(game_map, x, y):
    return (
        0 <= y < len(game_map)
        and 0 <= x < len(game_map[y])
        and game_map[y][x].walkable
    )


def is_monster_walkable(game_map, x, y):
    return (is_walkable(game_map, x, y)
            and game_map[y][x].monster_walkable)


def distance_between(first, second):
    return abs(first.x - second.x) + abs(first.y - second.y)


def missile_path(start, end):
    """Return crossed tile centers, including the source and destination."""
    x, y = start
    target_x, target_y = end
    distance_x = abs(target_x - x)
    distance_y = abs(target_y - y)
    step_x = (target_x > x) - (target_x < x)
    step_y = (target_y > y) - (target_y < y)
    crossed_x = crossed_y = 0
    path = [(x, y)]
    while crossed_x < distance_x or crossed_y < distance_y:
        horizontal = (1 + 2 * crossed_x) * distance_y
        vertical = (1 + 2 * crossed_y) * distance_x
        if horizontal == vertical:
            x += step_x
            y += step_y
            crossed_x += 1
            crossed_y += 1
        elif horizontal < vertical:
            x += step_x
            crossed_x += 1
        else:
            y += step_y
            crossed_y += 1
        path.append((x, y))
    return path


def has_line_of_sight(game_map, start, end):
    """Use the projectile route, rejecting walls and blocked corners."""
    if not is_walkable(game_map, *start) or not is_walkable(game_map, *end):
        return False
    path = missile_path(start, end)
    for previous, current in zip(path, path[1:]):
        x, y = previous
        new_x, new_y = current
        if new_x != x and new_y != y:
            if (not is_walkable(game_map, new_x, y)
                    or not is_walkable(game_map, x, new_y)):
                return False
        if not is_walkable(game_map, new_x, new_y):
            return False
    return True
