"""Play until the adventurer wins, dies or saves and quits."""

import random

from . import config, screen
from .ai import monster_phase
from .boss import boss_label, living_king, smash_warning
from .combat import attack, reward_kill
from .config import AUTOSAVE_TURNS, INVENTORY_CAPACITY
from .creatures.player import CLASS_STATS, Player
from .items.backpack import pick_up_item, show_inventory
from .ranged import ranged_turn
from .magic import show_cast_menu
from .progression import xp_for_next_level
from .saving.save_error import SaveError
from .saving.save_file import delete_save, load_run, new_run, save_run
from .ending import Results, exit_open, reached_exit
from .scores import Score, get_death_message, high_scores, save_score
from .status import finish_buffs, poison_tick
from .wands import choose_wand, zap_wand
from .world.terrain import is_walkable


def choose_character():
    choices = {str(i): name for i, name in enumerate(CLASS_STATS, 1)}
    selected = None
    while True:
        screen.clear_screen()
        print("CHOOSE YOUR ADVENTURER")
        for number, name in choices.items():
            print(f"{number}. {name}")
        print(f"Choose 1-{len(choices)} to preview. Enter confirms. Escape quits.")
        if selected is not None:
            print()
            screen.show_character_stats(selected)
            print("Any class can use bows and learn spells. Rangers get +2 to hit and +1 damage with bows.")
            print("Wizards learn another spell each level from 2 through 8. Scrolls teach any class.")
        key = screen.get_key()
        if key == '\x1b':
            return None
        if key in choices:
            selected = Player(0, 0, choices[key])
        elif key in ('\r', '\n') and selected is not None:
            return selected


def try_move(player, game_map, monsters, items, dx, dy, messages):
    if dx == 0 and dy == 0:
        return False
    new_x = player.x + dx
    new_y = player.y + dy

    target = next((m for m in monsters if m.alive and m.x ==
                  new_x and m.y == new_y), None)
    if target and target.friendly:
        messages.append(f"{target.name} is your ally; that tile is occupied.")
        return False
    if target:
        message, killed = attack(player, target, items)
        messages.append(message)
        reward_kill(player, killed, messages)
        return True

    if is_walkable(game_map, new_x, new_y):
        player.x = new_x
        player.y = new_y
        pick_up_item(player, items, messages)
        return True

    if (0 <= new_y < len(game_map) and 0 <= new_x < len(game_map[new_y])
            and game_map[new_y][new_x].symbol == '+'):
        messages.append("The treasury is locked. Defeat Grubnak to open it.")
        return False
    messages.append("You bump into a wall.")

    return False


def get_player_input():
    directions = {
        'w': (0, -1),
        's': (0, 1),
        'a': (-1, 0),
        'd': (1, 0),
    }

    move = screen.get_key()

    if move == 'q':
        return 'quit'
    if move == 'i':
        return 'inventory'
    if move == '.':
        return 'wait'
    if move == 'g':
        return 'pickup'
    if move == 'f':
        return 'fire'
    if move == 'z':
        return 'wand'
    if move == 'c':
        return 'cast'
    if move == 'b':
        return 'shop'
    if move in ('\r', '\n'):
        return 'stairs'

    return directions.get(move, (0, 0))


def finish_run(player, won):
    outcome = 'Victory' if won else 'Fallen'
    score = Score(outcome, player.class_name, player.max_depth_reached,
                  player.gold, player.xp)
    if won:
        message = "Grubnak has fallen. The throne is yours!"
    else:
        message = f"Floor {player.depth}, level {player.level}  |  {get_death_message(player.killer)}"
    warning = ''
    try:
        delete_save()
    except OSError:
        warning = "Could not remove the save. Score not recorded."
    else:
        try:
            save_score(score)
        except OSError:
            warning = "Could not record this score."
    try:
        leaders = high_scores()
    except OSError:
        leaders = []
        warning += " High scores unavailable."
    screen.show_results(Results(score, message, leaders, warning))


def player_death_check(player):
    if player.alive and player.hp > 0:
        return False
    player.alive = False
    finish_run(player, False)
    return True


active_run = None


def game_loop(run):
    player = run.player
    dungeon = run.dungeon
    current = dungeon.get_floor(player.depth)
    game_map, monsters, items, store = (current.game_map, current.monsters, current.items, current.store)

    def animate_arrow(source, target):
        screen.animate_projectile(player, target, game_map, monsters, items,
                                  source=source)

    def animate_wand(target):
        screen.animate_projectile(player, target, game_map, monsters, items,
                                  wand=True)

    def zap(item):
        return zap_wand(player, item, game_map, monsters, messages, animate_wand)

    messages = run.messages
    shop_pending = run.shop_pending
    turns_since_save = 0
    # A new character needs a starting save. A resumed run already has one.
    save_due = run.rng_state is None
    while player.alive:
        run.messages = messages
        run.shop_pending = shop_pending
        if save_due:
            try:
                save_run(run)
            except SaveError as exc:
                messages.append(str(exc))
            else:
                turns_since_save = 0
                save_due = False
        screen.clear_screen()
        screen.render_map(game_map, player, monsters, items)
        screen.show_character_stats(player)
        if exit_open(current):
            print("Victory: Walk onto X at the north end of the treasury to win.")
        king = living_king(monsters)
        if king:
            bars = (20 * king.hp + king.max_hp - 1) // king.max_hp
            print(f"Boss: {boss_label(king)} [{'#' * bars}{'.' * (20 - bars)}]")
        warning = smash_warning(king, player)
        if warning:
            print(f"Danger: {warning}. Step off this tile or interrupt with Frost.")
        print(f'Level: {player.level}  XP: {player.xp}/{xp_for_next_level(player.level)}')
        print(f'Floor: {player.depth}  Deepest: {player.max_depth_reached}  Gold: {player.gold}')
        print(f'Backpack: {len(player.inventory)}/{INVENTORY_CAPACITY}')
        allies = [m for m in monsters if m.alive and m.friendly]
        if allies:
            print('Allies: ' + ', '.join((f'{m.name} HP {m.hp}/{m.max_hp} ({(m.summon_turns if m.summoned else m.charm_turns)} actions left)' for m in allies)))
        print('w/a/s/d: move  i: inventory  f: fire  z: wand  c: cast  g: pick up  b: shop  Enter: stairs  .: wait  q: quit')
        if store is not None and (player.x, player.y) == (store.x, store.y):
            print('You are at the store. Press b to browse again.')
        if (player.x, player.y) == current.downstairs:
            print('> Press Enter to descend. Walking onto stairs does not travel.')
        elif current.upstairs is not None and (player.x, player.y) == current.upstairs:
            print('< Press Enter to return upstairs. Visited floors are remembered.')
        floor_count = sum(((item.x, item.y) == (player.x, player.y) for item in items))
        if floor_count:
            print(f'Items here: {floor_count}. Press g to pick up one.')
        for msg in messages:
            print(msg)
        messages = []
        if shop_pending:
            move = 'shop'
            shop_pending = False
        else:
            move = get_player_input()
        previous_position = (player.x, player.y)
        if move == 'quit':
            screen.clear_screen()
            print('Save and quit? Press Y to quit or any other key to keep playing.')
            if screen.get_key() != 'y':
                continue
            try:
                save_run(run)
            except SaveError as exc:
                messages.append(f'{exc} The run is still open. Try quitting again.')
                continue
            print('Your run is saved. Choose Continue next time to resume here.')
            break
        if move == 'stairs':
            destination = dungeon.travel(player, current, messages)
            if destination is None:
                continue
            current = destination
            game_map, monsters, items, store = (current.game_map, current.monsters, current.items, current.store)
            shop_pending = False
            previous_position = (player.x, player.y)
            spent_turn = True
        elif move == 'shop':
            if store is None or (player.x, player.y) != (store.x, store.y):
                messages.append('There is no store here. Look for $ on floors 1 and 5.')
                continue
            spent_turn = store.browse(player, messages)
        elif move == 'inventory':
            spent_turn = show_inventory(player, items, messages, zap)
        elif move == 'wand':
            spent_turn = choose_wand(player, messages, zap)
        elif move == 'fire':
            spent_turn = ranged_turn(player, game_map, monsters, messages, animate_arrow)
        elif move == 'cast':
            spent_turn = show_cast_menu(player, game_map, monsters, messages, animate=lambda target: screen.animate_projectile(player, target, game_map, monsters, items))
        elif move == 'pickup':
            spent_turn = pick_up_item(player, items, messages, report_empty=True)
        elif move == 'wait':
            spent_turn = True
        else:
            dx, dy = move
            spent_turn = try_move(player, game_map, monsters, items, dx, dy, messages)
        if not spent_turn:
            continue
        if reached_exit(player, current):
            finish_run(player, True)
            return
        poison_tick(player, messages)
        if player_death_check(player):
            break
        dodged = warning and previous_position != (player.x, player.y)
        monster_phase(player, game_map, monsters, messages, animate_arrow)
        if dodged:
            messages.append("Dodged! You stepped clear of Grubnak's smash.")
        current.resolve_boss(messages)
        if player_death_check(player):
            break
        finish_buffs(player, messages)
        if store is not None and previous_position != (player.x, player.y) and ((player.x, player.y) == (store.x, store.y)):
            shop_pending = True
        # Only completed turns count. Save after monsters and effects resolve.
        turns_since_save += 1
        if move in ('stairs', 'shop') or turns_since_save >= AUTOSAVE_TURNS:
            save_due = True


def choose_run():
    """Do not replace an existing run unless a new character is confirmed."""
    if not config.SAVE_FILE.exists():
        player = choose_character()
        return new_run(player) if player is not None else None
    detail = ''
    while True:
        screen.clear_screen()
        print('CONTINUE YOUR DESCENT')
        loaded = None
        try:
            loaded = load_run()
            player = loaded.player
            print(f'{player.class_name}, level {player.level}, floor {player.depth}')
            print(f'HP {player.hp}/{player.max_hp}  Mana {player.mana}/{player.max_mana}')
            print(f'Gold {player.gold}  Visited floors: {len(loaded.dungeon.floors)}')
            print('c: Continue the saved run')
        except SaveError as exc:
            print(str(exc))
            print('The existing file has been left untouched. It cannot be continued.')
        print('n: New run (replaces the saved run only after confirmation)')
        print('Escape: leave')
        if detail:
            print(detail)
        key = screen.get_key()
        if key == '\x1b':
            return None
        if key == 'c' and loaded is not None:
            random.setstate(loaded.rng_state)
            return loaded
        if key == 'n':
            print('Start a new character and replace this save? y confirms; any other key cancels.')
            if screen.get_key() == 'y':
                player = choose_character()
                if player is not None:
                    return new_run(player)
                detail = 'Character selection canceled; the previous save is unchanged.'


def run_game():
    global active_run
    active_run = None
    screen.clear_screen()
    screen.show_title_screen()
    active_run = choose_run()
    if active_run is not None:
        try:
            game_loop(active_run)
        finally:
            active_run = None
