"""Four-directional movement on a floor with occupied cells."""

from collections import deque

from .terrain import has_line_of_sight, is_monster_walkable


def open_steps(point, game_map, occupied):
    x, y = point
    for step in ((x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)):
        if step not in occupied and is_monster_walkable(game_map, *step):
            yield step


def next_step(start, goal, game_map, occupied):
    """Find the first step of a shortest route, stopping beside an actor."""
    adjacent = goal in occupied or not is_monster_walkable(game_map, *goal)
    queue = deque([(start, None)])
    seen = {start}
    while queue:
        point, first = queue.popleft()
        x, y = point
        distance = abs(x - goal[0]) + abs(y - goal[1])
        if distance == 0 or (adjacent and distance == 1):
            return first
        for step in open_steps(point, game_map, occupied):
            if step not in seen:
                seen.add(step)
                queue.append((step, first or step))
    return None


def retreat_step(start, threat, game_map, occupied):
    """Prefer a step that keeps the threat visible and leaves an exit."""
    def distance(point):
        return abs(point[0] - threat[0]) + abs(point[1] - threat[1])

    def score(point):
        exits = sum(1 for _ in open_steps(point, game_map, occupied))
        return has_line_of_sight(game_map, point, threat), exits

    choices = (p for p in open_steps(start, game_map, occupied)
               if distance(p) > distance(start))
    return max(choices, key=score, default=None)
