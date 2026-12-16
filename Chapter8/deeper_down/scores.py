"""Completed runs and the dungeon's parting words."""

import random
from typing import NamedTuple

from . import config


class Score(NamedTuple):
    outcome: str
    hero: str
    depth: int
    gold: int
    xp: int

    @property
    def points(self):
        bonus = 5000 if self.outcome == 'Victory' else 0
        return bonus + 100 * self.depth + self.gold + self.xp


def save_score(score):
    with config.SCORE_FILE.open('a', encoding='utf8') as file:
        print(*score, sep=',', file=file)


def read_score(line):
    fields = line.strip().split(',')
    if len(fields) in (1, 2):
        depth = int(fields[0])
        gold = int(fields[1]) if len(fields) == 2 else 0
        score = Score('Legacy', 'Unknown', depth, gold, 0)
    else:
        outcome, hero, depth, gold, xp = fields
        if outcome not in ('Victory', 'Fallen') or not hero.isalpha():
            raise ValueError("Invalid score entry.")
        score = Score(outcome, hero, int(depth), int(gold), int(xp))
    if score.depth < 1 or score.gold < 0 or score.xp < 0:
        raise ValueError("Invalid score values.")
    return score


def high_scores():
    scores = []
    if config.SCORE_FILE.exists():
        with config.SCORE_FILE.open(encoding='utf8', errors='replace') as file:
            for line in file:
                try:
                    scores.append(read_score(line))
                except ValueError:
                    continue
    scores.sort(key=lambda entry: entry.points, reverse=True)
    return scores[:5]


DEATH_MESSAGES = {
    'Giant Spider': ["Eight legs and you still didn't hear it coming."],
    'poison': ["You beat the spider. The poison would like a rematch."],
    'your own magic': ['Your own spell catches you in its blast. Next time, stand farther back.'],
    'a teleport mishap': ['Your teleport ends inside solid stone. The dungeon keeps you.'],
    'Giant Rat': [
        "Killed by a giant rat. This is not how you imagined it ending.",
        "A giant rat. You were done in by a giant rat.",
        "The rat wins. The rat always wins.",
    ],
    'Green Slime': ["The dungeon will need a mop."],
    'Small Slime': ["Half a slime was plenty."],
    'Goblin Archer': [
        "You were just getting to know each other from a distance.",
    ],
    'Goblin': [
        "A goblin cackles over your body. It sounds genuinely delighted.",
        "The goblin didn't even break a sweat.",
        "Slain by a goblin. You had such potential.",
    ],
    'Cave Beetle': [
        "You spent three turns denting a beetle. It spent one turn denting you.",
    ],
    'Wight': [
        "The wight offers you a position. The hours are terrible, but it's permanent.",
    ],
    'Skeleton': [
        "The skeleton regards your corpse with empty eyes. You were not its first.",
        "The bones win. The bones always win, in the end.",
        "Killed by something that is already dead. A new low.",
    ],
}

DEFAULT_DEATH_MESSAGES = [
    "You have died.",
    "The dungeon claims another adventurer.",
    "Darkness takes you.",
]


def get_death_message(killer_name):
    options = DEATH_MESSAGES.get(killer_name, DEFAULT_DEATH_MESSAGES)
    return random.choice(options)
