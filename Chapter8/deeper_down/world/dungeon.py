"""The Dungeon class: every floor of the current run."""

from ..config import FINAL_DEPTH
from .floor import Floor


class Dungeon:
    """Generate each depth once and keep its state for the current run."""

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.floors = {}

    def get_floor(self, depth):
        if not 1 <= depth <= FINAL_DEPTH:
            raise ValueError(f"Dungeon depth must be between 1 and {FINAL_DEPTH}.")
        if depth not in self.floors:
            self.floors[depth] = Floor(self.width, self.height, depth)
        return self.floors[depth]

    def travel(self, player, current, messages):
        position = player.x, player.y
        if position == current.downstairs:
            destination = self.get_floor(current.depth + 1)
            landing = destination.entrance
            direction = 'descend'
        elif current.upstairs is not None and position == current.upstairs:
            destination = self.get_floor(current.depth - 1)
            landing = destination.downstairs
            direction = 'ascend'
        else:
            if current.downstairs is None:
                messages.append("This is the bottom. Use < to return upstairs.")
            else:
                messages.append("Stand on < or > and press Enter to use the stairs.")
            return None
        for ally in current.monsters:
            if ally.alive and ally.friendly:
                messages.append(f"{ally.name} waits on floor {current.depth}.")
        player.depth = destination.depth
        player.max_depth_reached = max(player.max_depth_reached, player.depth)
        player.x, player.y = landing
        messages.append(
            f"You {direction} to {destination.name} (floor {destination.depth})."
        )
        return destination
