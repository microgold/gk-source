"""Picking up, equipping, using, and dropping items."""

from .. import screen
from ..config import INVENTORY_CAPACITY
from ..progression import stat_modifier
from .catalog import ITEM_DESCRIPTIONS


def receive_item(player, item, messages, *, buying=False):
    if item.base_name == '12 Arrows':
        player.arrows += 12
        messages.append(f"You now have {player.arrows} arrows.")
        return True
    if len(player.inventory) >= INVENTORY_CAPACITY:
        action = "buy" if buying else "pick up"
        messages.append(f"Your backpack is full. You can't {action} {item.name}.")
        return False
    item.x = item.y = None
    player.inventory.append(item)
    return True


def pick_up_item(player, items, messages, report_empty=False):
    item = next(
        (item for item in items
         if (item.x, item.y) == (player.x, player.y)),
        None,
    )
    if item is None:
        if report_empty:
            messages.append("There is nothing here to pick up.")
        return False
    if not receive_item(player, item, messages):
        return False
    items.remove(item)
    messages.append(f"You pick up {item.name}.")
    return True


def equip_item(player, index, messages):
    if not 0 <= index < len(player.inventory):
        messages.append("That slot is empty.")
        return False
    item = player.inventory[index]
    if item.slot not in player.equipment:
        messages.append("That item cannot be equipped.")
        return False
    previous = player.equipment[item.slot]
    if previous is item:
        messages.append(f"{item.name} is already equipped.")
        return False
    player.equipment[item.slot] = item
    message = f"You equip {item.name}."
    if previous is not None:
        message += f" {previous.name} stays in your backpack."
    messages.append(message)
    return True


def unequip_item(player, index, messages):
    if not 0 <= index < len(player.inventory):
        messages.append("That slot is empty.")
        return False
    item = player.inventory[index]
    if item.slot not in player.equipment or player.equipment[item.slot] is not item:
        messages.append("That item is not equipped.")
        return False
    player.equipment[item.slot] = None
    messages.append(f"You remove {item.name}. It stays in your backpack.")
    return True


def describe_item(player, item):
    if item.charges is not None:
        effect = (ITEM_DESCRIPTIONS[item.base_name] if item.identified
                  else "First use reveals its power.")
        return f"{item.name}: {effect} Range {item.reach}. No mana cost."
    if item.slot == 'bow':
        accuracy, damage = player.bow_bonuses(item)
        return (f"{item.name}: range 2-{item.reach}, "
                f"damage {1 + damage}-{item.weapon_damage + damage}, "
                f"to hit {accuracy:+d}.")
    if item.base_name == '12 Arrows':
        return "Adds 12 arrows to your quiver."
    if item.slot == 'weapon':
        maximum = item.weapon_damage + item.enhancement
        damage_bonus = (stat_modifier(player.strength) + item.magic_bonus
                        + (player.strength_bonus if player.strength_turns > 0 else 0))
        low = max(1, 1 + damage_bonus)
        high = max(1, maximum + damage_bonus)
        accuracy = stat_modifier(player.dexterity) + item.magic_bonus
        old_low = max(1, 1 + player.damage_bonus)
        old_high = max(1, player.weapon_damage + player.damage_bonus)
        return (
            f"{item.name}: weapon roll 1-{maximum}; magic "
            f"+{item.magic_bonus} to hit and damage. "
            f"Equipping: damage {old_low}-{old_high} -> {low}-{high}; "
            f"to hit {player.attack_bonus:+d} -> {accuracy:+d}."
        )
    if item.slot in ('armor', 'shield'):
        current = player.equipment[item.slot]
        old_bonus = (current.armor_bonus + current.magic_bonus
                     if current is not None else 0)
        bonus = item.armor_bonus + item.magic_bonus
        new_ac = player.armor_class - old_bonus + bonus
        return (
            f"{item.name}: {item.slot} +{bonus} AC "
            f"(base {item.armor_bonus}, magic {item.magic_bonus}); "
            f"equipping changes AC {player.armor_class} -> {new_ac}."
        )
    return f"{item.name}: " + ITEM_DESCRIPTIONS.get(item.name, 'An item you can carry.')


def use_item(player, index, messages):
    if not 0 <= index < len(player.inventory):
        messages.append("That slot is empty.")
        return False
    item = player.inventory[index]
    if item.slot is not None:
        return equip_item(player, index, messages)
    if item.effect is None:
        messages.append("That item cannot be used.")
        return False
    apply_effect = item.effect()
    used, message = apply_effect(player)
    messages.append(message)
    if not used:
        return False
    player.inventory.pop(index)
    messages.append(f"You use {item.name}.")
    return True


def drop_item(player, index, items, messages):
    if not 0 <= index < len(player.inventory):
        messages.append("That slot is empty.")
        return False
    item = player.inventory.pop(index)
    if item.slot in player.equipment and player.equipment[item.slot] is item:
        player.equipment[item.slot] = None
        messages.append(f"You unequip {item.name}.")
    item.x, item.y = player.x, player.y
    items.append(item)
    messages.append(f"You drop {item.name}.")
    return True


def show_inventory(player, items, messages, zap=None):
    selected = None
    detail = "Choose 1-9 to inspect. Escape returns to the dungeon."
    while True:
        screen.clear_screen()
        print(f"BACKPACK ({len(player.inventory)}/{INVENTORY_CAPACITY})")
        print()
        for index in range(INVENTORY_CAPACITY):
            name = (player.inventory[index].name
                    if index < len(player.inventory) else '[empty]')
            if index < len(player.inventory):
                item = player.inventory[index]
                if item.slot in player.equipment and player.equipment[item.slot] is item:
                    name += f" [equipped: {item.slot}]"
            marker = '>' if index == selected else ' ' 
            print(f"{marker} {index + 1}. {name}")
        print()
        print(detail)
        if selected is not None:
            print("u: use/equip  r: remove equipment  d: drop")
        print("Using, equipping, removing, or dropping takes a turn on success.")
        key = screen.get_key()
        if key == '\x1b':
            return False
        if key in '123456789' and len(key) == 1:
            index = int(key) - 1
            if index < len(player.inventory):
                selected = index
                item = player.inventory[index]
                detail = describe_item(player, item)
            else:
                selected = None
                detail = f"Slot {key} is empty."
        elif key in ('u', 'r', 'd'):
            if selected is None:
                detail = "Choose an occupied slot first."
                continue
            if key == 'u':
                item = player.inventory[selected]
                if item.charges is not None and zap is not None:
                    return zap(item)
                spent_turn = use_item(player, selected, messages)
            elif key == 'r':
                spent_turn = unequip_item(player, selected, messages)
            else:
                spent_turn = drop_item(player, selected, items, messages)
            if spent_turn:
                return True
            detail = messages[-1]
