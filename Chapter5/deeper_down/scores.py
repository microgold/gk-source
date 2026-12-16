"""High scores and the last words the dungeon gives you."""

import os
import random

from .config import SCORE_FILE


def save_score(depth, gold):
    with open(SCORE_FILE, "a") as f:
        f.write(f"{depth},{gold}\n")


def load_high_score():
    if not os.path.exists(SCORE_FILE):
        return 0, 0

    best_depth = 0
    best_gold = 0

    with open(SCORE_FILE) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split(',')
            if len(parts) == 2:
                depth, gold = int(parts[0]), int(parts[1])
            else:
                depth, gold = int(parts[0]), 0
            if depth > best_depth:
                best_depth = depth
                best_gold = gold

    return best_depth, best_gold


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
