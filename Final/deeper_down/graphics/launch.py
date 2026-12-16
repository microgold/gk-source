"""Start the game in a PyGame window."""

from .. import screen
from .dungeon_face import DungeonFace

# The screen functions DungeonFace replaces while it runs.
SWAPPED = ('get_key', 'clear_screen', 'render_map', 'animate_projectile',
           'show_title_screen', 'show_character_stats', 'show_results')


def run_graphics():
    # Restore terminal functions even if the window closes inside a menu.
    original = {name: getattr(screen, name) for name in SWAPPED}
    try:
        DungeonFace().run()
    finally:
        for name, function in original.items():
            setattr(screen, name, function)
