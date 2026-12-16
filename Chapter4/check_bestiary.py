"""Preview the first three floors without starting or saving a game."""

from deeper_down.creatures.bestiary import create_monster, monsters_for_depth


def main():
    for depth in range(1, 4):
        print(f"Floor {depth}")
        for template in monsters_for_depth(depth):
            monster = create_monster(template, 0, 0, depth)
            print(f"  {monster.symbol}  {monster.name:<12} "
                  f"HP {monster.hp:2}  AC {monster.armor_class:2}")


if __name__ == '__main__':
    main()
