"""Preview a fresh floor without opening a saved run."""

from deeper_down import screen
from deeper_down.config import FINAL_DEPTH, HEIGHT, WIDTH
from deeper_down.creatures.player import Player
from deeper_down.world.floor import Floor


def main():
    floor = Floor(WIDTH, HEIGHT, FINAL_DEPTH)
    player = Player(*floor.entrance)
    player.depth = FINAL_DEPTH
    print(floor.name)
    screen.render_map(floor.game_map, player, floor.monsters, floor.items)
    for item in floor.items:
        print(f"({item.x}, {item.y})  {item.name}")


if __name__ == '__main__':
    main()
