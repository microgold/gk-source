"""The Run class: everything about the adventure in progress."""


class Run:
    def __init__(self, player, dungeon, messages=None, shop_pending=False, rng_state=None):
        self.player = player
        self.dungeon = dungeon
        self.messages = [] if messages is None else messages
        self.shop_pending = shop_pending
        self.rng_state = rng_state
