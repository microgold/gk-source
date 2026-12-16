"""Turn counters shared by the game loop, monster decisions and displays."""

PLAYER_EFFECTS = {
    'poison_turns': 'Poisoned',
    'invisible_turns': 'Invisible',
    'strength_turns': 'Strength',
}

MONSTER_EFFECTS = {
    'sleep_turns': 'Asleep',
    'frozen_turns': 'Frozen',
    'fear_turns': 'Afraid',
    'confused_turns': 'Confused',
}


def refresh(actor, field, turns):
    current = getattr(actor, field)
    setattr(actor, field, max(current, turns))


def tick(actor, field):
    """Return True only on the turn the counter expires."""
    remaining = getattr(actor, field)
    if remaining <= 0:
        return False
    setattr(actor, field, remaining - 1)
    return remaining == 1


def status_text(actor, effects):
    labels = []
    for field, label in effects.items():
        turns = getattr(actor, field)
        if turns:
            labels.append(f"{label} ({turns})")
    return "  ".join(labels)


def poison_tick(player, messages):
    if not player.alive or not player.poison_turns:
        return
    player.hp = max(0, player.hp - 1)
    expired = tick(player, 'poison_turns')
    messages.append("Poison costs you 1 HP.")
    if player.hp == 0:
        player.alive = False
        player.killer = 'poison'
    elif expired:
        messages.append("The poison wears off.")


def finish_buffs(player, messages):
    if tick(player, 'strength_turns'):
        messages.append("Your magical strength fades.")
    if tick(player, 'invisible_turns'):
        messages.append("You reappear. The monsters notice.")
