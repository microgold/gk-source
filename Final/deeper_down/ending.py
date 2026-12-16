"""One set of results for the terminal and Pygame."""

from typing import NamedTuple

from .config import FINAL_DEPTH
from .scores import Score
from .world.tile import EXIT


CROWN = r"""
.              *              .
|\      /\    /|\    /\      /|
| \    /  \  / | \  /  \    / |
|  \__/    \/  |  \/    \__/  |
|      <>     <@>     <>      |
|=============================|
|__*____*_____*_____*____*____|
""".strip('\n')

VICTORY = r"""
#     #  #####   #####  #######   #####   ######   #     #
#     #    #    #    #     #     #     #  #     #   #   #
 #   #     #    #          #     #     #  ######     # #
  # #      #    #    #     #     #     #  #   #       #
   #     #####   #####     #      #####   #    #      #
""".strip('\n')


def banner_lines(banner):
    lines = banner.splitlines()
    width = max(len(line) for line in lines)
    for line in lines:
        yield line.ljust(width)


def exit_open(floor):
    return floor.depth == FINAL_DEPTH and any(
        m.strategy == 'king' and not m.alive and m.phase == 'fallen'
        for m in floor.monsters)


def reached_exit(player, floor):
    tile = floor.game_map[player.y][player.x]
    return (player.alive and player.hp > 0 and tile.symbol == EXIT.symbol
            and exit_open(floor))


class Results(NamedTuple):
    score: Score
    message: str
    leaders: list
    warning: str = ''

    @property
    def won(self):
        return self.score.outcome == 'Victory'

    def breakdown(self):
        s = self.score
        line = f"Depth {s.depth} x 100  +  {s.xp} XP  +  {s.gold} gold"
        return line + "  +  5000 victory" if self.won else line

    def table(self):
        yield (f"{'#':>2}   {'Class':<11} {'Result':<8} {'Depth':>5}"
               f" {'XP':>6} {'Gold':>7} {'Score':>8}")
        for rank, entry in enumerate(self.leaders, 1):
            yield (f"{rank:2}   {entry.hero:<11.11} {entry.outcome:<8} {entry.depth:5}"
                   f" {entry.xp:6} {entry.gold:7} {entry.points:8}")


def print_results(results):
    if results.won:
        for banner in (CROWN, VICTORY):
            for line in banner_lines(banner):
                print(line.center(70))
            print()
    else:
        print("THE EXPEDITION IS OVER".center(70))
    print(results.message.center(70))
    print(results.breakdown().center(70))
    print(f"{results.score.hero}  |  Final score  {results.score.points:,}".center(70))
    print()
    print("HALL OF HEROES".center(70))
    for line in results.table():
        print(line.center(70))
    if results.warning:
        print(results.warning)
