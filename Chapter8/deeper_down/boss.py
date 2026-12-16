"""Grubnak's decisions, reinforcements and delayed attack."""

from .combat import apply_damage, defender_name
from .creatures.bestiary import MONSTER_TYPES, create_monster
from .creatures.monster import Monster
from .items.catalog import create_item
from .world.routes import open_steps


PHASES = ('hunt', 'guarded', 'enraged', 'flee', 'fallen')


def goblin_king(x, y):
    return Monster(x, y, 'Grubnak', 'K', hp=100, attack=6, xp=100,
                   gold_range=(100, 100), attack_bonus=3, armor_class=13,
                   sleep_immune=True, strategy='king', memory=12)


def king_action(king, distance, can_retreat):
    if king.phase == 'hunt' and king.hp <= 70:
        return 'guards'
    if king.phase == 'guarded' and king.hp <= 40:
        return 'rage'
    if king.phase == 'enraged' and king.hp < 20:
        return 'archer'
    if king.phase == 'flee' and can_retreat:
        return 'retreat'
    if distance > 1:
        return 'advance'
    return 'windup' if king.smash_wait == 0 else 'melee'


def call_guards(king, name, count, game_map, occupied, monsters, messages):
    template = next(t for t in MONSTER_TYPES if t['name'] == name)
    spots = list(open_steps((king.x, king.y), game_map, occupied))
    for x, y in spots[:count]:
        monsters.append(create_monster(template, x, y, 5))
        messages.append(f"A {name} answers the call!")
    if not spots:
        messages.append("Nobody can squeeze through.")


def royal_action(action, king, target, game_map, occupied, monsters, messages):
    if action == 'guards':
        king.phase = 'guarded'
        messages.append("Grubnak bellows for his bodyguards!")
        call_guards(king, 'Goblin', 2, game_map, occupied, monsters, messages)
    elif action == 'rage':
        king.phase = 'enraged'
        king.damage_bonus = 2
        messages.append("Grubnak flies into a rage! His blows hit harder.")
    elif action == 'archer':
        king.phase = 'flee'
        messages.append("Grubnak calls for an archer and looks for an exit!")
        call_guards(king, 'Goblin Archer', 1, game_map, occupied, monsters, messages)
    elif action == 'windup':
        king.smash_at = target.x, target.y
        messages.append(f"Grubnak raises his mace over {defender_name(target)}!")


def smash_damage(king):
    return 9 + king.damage_bonus


def smash(king, player, monsters, messages):
    point = king.smash_at
    king.smash_at = None
    king.smash_wait = 2
    for victim in [player, *monsters]:
        if victim.alive and (victim.x, victim.y) == point:
            damage = smash_damage(king)
            text = f"Grubnak smashes {defender_name(victim)} for {damage} damage!"
            message, _ = apply_damage(king, victim, damage, text)
            messages.append(message)
            return
    messages.append("Grubnak smashes an empty tile. The floor takes it badly.")


def living_king(monsters):
    return next((m for m in monsters if m.strategy == 'king' and m.alive), None)


def smash_warning(king, player):
    if king and player and king.smash_at == (player.x, player.y):
        return f"MOVE! Smash for {smash_damage(king)} HP"
    return ''


def boss_label(king):
    state = 'SMASH!' if king.smash_at else king.phase.title()
    return f"K Grubnak  {king.hp}/{king.max_hp}  {state}"


def drop_treasure(monsters, items, messages):
    for king in monsters:
        if king.strategy == 'king' and not king.alive and king.phase != 'fallen':
            king.phase = 'fallen'
            king.smash_at = None
            items.append(create_item('Royal Mace', king.x, king.y, magic_bonus=2))
            messages.append("Grubnak drops the Royal Mace +2. Press g on his tile to take it.")
            return True
    return False
