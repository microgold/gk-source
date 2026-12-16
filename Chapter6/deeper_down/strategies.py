"""Each strategy chooses one action against a visible target."""


from .boss import king_action


def chase(monster, distance, can_retreat):
    return 'melee' if distance == 1 else 'advance'


def timid(monster, distance, can_retreat):
    if monster.hp * 3 <= monster.max_hp and can_retreat:
        return 'retreat'
    return chase(monster, distance, can_retreat)


def archer(monster, distance, can_retreat):
    if monster.arrows:
        if distance == 2 and can_retreat:
            return 'retreat'
        if 2 <= distance <= monster.reach:
            return 'shoot'
    return chase(monster, distance, can_retreat)


STRATEGIES = {'king': king_action, 'chase': chase, 'timid': timid, 'archer': archer}
