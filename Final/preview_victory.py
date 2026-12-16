"""Preview the ending with sample scores. No save or score files are used."""

import argparse

from deeper_down.ending import Results, print_results
from deeper_down.scores import Score


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--graphics', action='store_true')
    args = parser.parse_args()
    hero = Score('Victory', 'Warrior', 5, 173, 306)
    leaders = [hero, Score('Fallen', 'Ranger', 5, 64, 127),
               Score('Fallen', 'Wizard', 4, 89, 95)]
    results = Results(hero, "Grubnak has fallen. The throne is yours!", leaders)
    if not args.graphics:
        print_results(results)
        return

    from deeper_down.graphics.dungeon_face import DungeonFace, WindowClosed, pygame
    face = DungeonFace()
    try:
        face.show_results(results)
        face.ended = True
        while face.read_key() not in ('\r', '\n', '\x1b', 'q'):
            pass
    except WindowClosed:
        pass
    finally:
        pygame.quit()


if __name__ == '__main__':
    main()
