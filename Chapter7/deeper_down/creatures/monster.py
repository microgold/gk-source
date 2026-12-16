"""The Monster class, used for enemies and for allies you summon or charm."""


class Monster:
    def __init__(self, x, y, name, symbol, hp, attack, xp, gold_range,
                 attack_bonus=0, armor_class=10, sleep_immune=False, undead=False,
                 reach=0, arrows=0, strategy='chase', memory=5, splits=False,
                 venom=0):
        self.x = x
        self.y = y
        self.name = name
        self.symbol = symbol
        self.hp = hp
        self.max_hp = hp
        self.weapon_damage = attack
        self.damage_bonus = 0
        self.attack_bonus = attack_bonus
        self.armor_class = armor_class
        self.reach = reach
        self.arrows = arrows
        self.strategy = strategy
        self.phase = 'hunt' if strategy == 'king' else None
        self.smash_at = None
        self.smash_wait = 0
        self.retreat_cooldown = 0
        self.memory = memory
        self.last_seen = None
        self.search_left = 0
        self.splits = splits
        self.split_pending = False
        self.alive = True
        self.xp = xp
        self.gold_range = gold_range
        self.venom = venom
        self.frozen_turns = 0
        self.confused_turns = 0
        self.sleep_turns = 0
        self.sleep_immune = sleep_immune
        self.undead = undead
        self.rewards_claimed = False
        self.charm_turns = 0
        self.fear_turns = 0
        self.summon_turns = 0
        self.summoned = False

    @property
    def friendly(self):
        return self.summoned or self.charm_turns > 0
