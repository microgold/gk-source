#!/usr/bin/env python3
"""The Deeper Down

Terminal: python rogue.py
Graphical: python rogue.py --graphics
"""

import argparse
from pathlib import Path

from deeper_down import config
from deeper_down.game import run_game


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--graphics', action='store_true', help='Use the Pygame interface.')
    parser.add_argument('--save', type=Path, default=config.SAVE_FILE,
                        help='Save location (default: saved_run.json beside this script).')
    args = parser.parse_args(argv)
    # Set it on the module, so every module that reads config.SAVE_FILE sees it.
    config.SAVE_FILE = args.save.resolve()
    if args.graphics:
        # Imported here so terminal players never need PyGame installed.
        from deeper_down.graphics.launch import run_graphics
        run_graphics()
    else:
        run_game()


if __name__ == '__main__':
    main()
