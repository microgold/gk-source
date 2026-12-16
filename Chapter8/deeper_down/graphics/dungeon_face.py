"""The DungeonFace class: draws the game in a PyGame window.

It runs the same game the terminal runs. While it is open, it puts its own
key reading and drawing functions onto the screen module.
"""

from collections import deque
from contextlib import redirect_stdout
import io
import os
import re
import sys

os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')
import pygame  # the line above has to run before this import

from .. import game, screen
from ..boss import boss_label, living_king, smash_warning
from ..config import ANIMATE_SPELLS, MISSILE_FRAME_SECONDS, MISSILE_IMPACT_SECONDS
from ..creatures.bestiary import MONSTER_TYPES
from ..ending import CROWN, VICTORY, banner_lines
from ..progression import xp_for_next_level
from ..saving.save_error import SaveError
from ..saving.save_file import save_run
from ..status import PLAYER_EFFECTS, status_text
from ..world.terrain import missile_path
from .window_closed import WindowClosed

CANVAS_WIDTH, CANVAS_HEIGHT = 1440, 950
MAP_RECT = pygame.Rect(34, 70, 1022, 565)
SIDE_RECT = pygame.Rect(1076, 70, 330, 565)
BOTTOM_RECT = pygame.Rect(34, 655, 1372, 250)
OVERLAY_RECT = pygame.Rect(150, 95, 1140, 750)
COLORS = {
    'background': (7, 12, 15), 'panel': (9, 15, 19),
    'border': (199, 208, 200), 'text': (236, 239, 226),
    'muted': (145, 159, 157), 'gold': (234, 183, 71),
    'floor': (236, 196, 65), 'wall': (218, 221, 214),
    'player': (85, 247, 111), 'enemy': (245, 111, 87),
    'magic': (89, 213, 250), 'scroll': (232, 124, 245),
    'ally': (121, 233, 161), 'danger': (250, 105, 104),
}
TILE_COLORS = {
    '#': COLORS['wall'],
    '.': COLORS['floor'],
    '>': COLORS['magic'],
    '<': COLORS['magic'],
    '$': COLORS['gold'], '+': COLORS['gold'], 'X': COLORS['gold'],
}
ANSI = re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]')
STATUS_PREFIXES = (
    'Victory:', 'Status:', 'Ranger  CON', 'Arrows:', 'Warrior  CON', 'Rogue  CON', 'Wizard  CON', 'HP:', 'Melee:',
    'HP at next level:', 'Mana at next level:', 'Weapon:', 'Spells:',
    'Floor:', 'Level:', 'Boss:', 'Danger:', 'Backpack:', 'Allies:', 'w/a/s/d:', 'Items here:',
    'You are at the store.', '> Press', '< Press',
)


class DungeonFace(io.TextIOBase):
    """Render engine state and adapt its existing print/get_key menus."""

    def __init__(self):
        super().__init__()
        pygame.init()
        pygame.display.set_caption('The Deeper Down - Giving Your Dungeon a Face')
        info = pygame.display.Info()
        window_size = (min(CANVAS_WIDTH, max(900, info.current_w - 80)),
                       min(CANVAS_HEIGHT, max(650, info.current_h - 80)))
        flags = pygame.RESIZABLE
        self.window = pygame.display.set_mode(window_size, flags)
        self.canvas = pygame.Surface((CANVAS_WIDTH, CANVAS_HEIGHT))
        self.clock = pygame.time.Clock()
        self.smash_flash = False
        self.fonts = {size: pygame.font.SysFont('consolas,couriernew,dejavusansmono,monospace', size)
                      for size in (16, 18, 20, 22, 24, 26, 30)}
        self.glyphs = {}
        self.reported_colors = set()
        self.text_buffer = ''
        self.harvested_lines = 0
        self.menu_scroll = 0
        self.history = deque(maxlen=60)
        self.player = None
        self.game_map = None
        self.terrain = {}
        self.gate = None
        self.exit_visible = False
        self.monsters = []
        self.items = []
        self.projectile = None
        self.blast = None
        self.wand_flash = False
        self.ended = False
        self.results = None
        self.close_requested = False
        self.dirty = True

    def write(self, text):
        self.text_buffer += ANSI.sub('', str(text))
        self.dirty = True
        return len(text)

    def flush(self):
        self.dirty = True

    def isatty(self):
        return False

    def clear_text(self):
        self.text_buffer = ''
        self.harvested_lines = 0
        self.menu_scroll = 0
        self.projectile = None
        self.blast = None
        self.dirty = True

    def capture_map(self, game_map, player, monsters, items=None, projectile=None, blast=None):
        # Opening the gate changes a tile on the same map.
        if game_map is not self.game_map:
            self.terrain = self.prepare_terrain(game_map, player.depth)
        elif self.gate:
            x, y = self.gate
            if game_map[y][x].symbol != '+':
                self.terrain = self.prepare_terrain(game_map, player.depth)
        self.game_map, self.player, self.monsters = game_map, player, monsters
        if items is not None:
            self.items = items
        self.projectile, self.blast = projectile, blast
        self.dirty = True

    def is_game_screen(self):
        return 'w/a/s/d: move' in self.text_buffer

    def harvest_messages(self):
        if not self.is_game_screen():
            return
        lines = self.text_buffer.splitlines()
        for line in lines[self.harvested_lines:]:
            if line.strip() and not line.startswith(STATUS_PREFIXES):
                self.history.append(line.strip())
        self.harvested_lines = len(lines)

    def install(self):
        # Replace the functions on the screen module itself. Every module
        # calls screen.get_key() and friends, so they all see the change.
        screen.get_key = self.read_key
        screen.clear_screen = self.clear_text
        screen.render_map = self.capture_map
        screen.animate_projectile = self.animate_missile
        screen.show_title_screen = self.title_screen
        screen.show_results = self.show_results
        original_stats = screen.show_character_stats

        def capture_stats(player):
            self.player = player
            original_stats(player)
        screen.show_character_stats = capture_stats

    def title_screen(self):
        self.clear_text()
        self.write('THE DEEPER DOWN\n\nA dungeon with a memory.\n\n'
                   'Choose your adventurer. Explore, learn magic, and return upstairs to shop.\n\n'
                   'Move: WASD or arrows\nInventory: i     Fire: f     Cast: c     Wand: z     Shop: b\n'
                   'Pick up: g      Wait: .     Stairs: Enter\n'
                   'Defeat Grubnak on floor 5, then walk onto X in the treasury to win.\n\n'
                   'Menus: number keys, Enter to confirm when prompted, Escape to cancel.\n'
                   'Scroll long panels with the mouse wheel.\n\n'
                   'Press Enter to choose your character.\n')
        while self.read_key() not in ('\r', '\n'):
            pass

    @staticmethod
    def translate_key(event):
        special = {pygame.K_ESCAPE: '\x1b', pygame.K_RETURN: '\r',
                   pygame.K_KP_ENTER: '\r', pygame.K_UP: 'w',
                   pygame.K_DOWN: 's', pygame.K_LEFT: 'a', pygame.K_RIGHT: 'd'}
        if event.key in special:
            return special[event.key]
        text = getattr(event, 'unicode', '').lower()
        return text if len(text) == 1 else ''

    def process_window_event(self, event):
        if event.type == pygame.QUIT:
            # A missile may still be in flight. Finish the turn before saving.
            self.close_requested = True
        if event.type == pygame.VIDEORESIZE:
            self.window = pygame.display.set_mode((max(640, event.w), max(440, event.h)), pygame.RESIZABLE)
            self.dirty = True
        if event.type == pygame.MOUSEWHEEL:
            self.menu_scroll = max(0, self.menu_scroll - event.y * 3)
            self.dirty = True

    def read_key(self):
        self.harvest_messages()
        self.dirty = True
        king = living_king(self.monsters)
        flashing = king and king.smash_at and self.is_game_screen()
        while True:
            if self.close_requested:
                self.close_requested = False
                try:
                    run = game.active_run
                    if run is not None and run.player.alive and run.player.hp > 0:
                        # A kill can open the stat menu before the turn ends.
                        floor = run.dungeon.get_floor(run.player.depth)
                        floor.resolve_boss(run.messages)
                        save_run(run)
                except SaveError as exc:
                    self.write(f'\n{exc} The run is still open. Try closing again.\n')
                    self.harvest_messages()
                else:
                    raise WindowClosed()
            for event in pygame.event.get():
                self.process_window_event(event)
                if self.close_requested:
                    break
                if event.type == pygame.KEYDOWN:
                    key = self.translate_key(event)
                    if key:
                        return key
            if flashing:
                bright = (pygame.time.get_ticks() // 400) % 2 == 0
                if bright != self.smash_flash:
                    self.smash_flash = bright
                    self.dirty = True
            if self.dirty:
                self.present()
            self.clock.tick(60)

    def animate_missile(self, player, target, game_map, monsters, items, source=None, wand=False):
        if not ANIMATE_SPELLS:
            return
        old_projectile = self.projectile
        self.wand_flash = wand
        origin = source if source is not None else player
        path = missile_path((origin.x, origin.y), (target.x, target.y))
        for point in path[1:]:
            self.capture_map(game_map, player, monsters, items, projectile=point)
            self.draw_scene(show_overlay=False)
            self.show_canvas()
            duration = (MISSILE_IMPACT_SECONDS if point == path[-1]
                        else MISSILE_FRAME_SECONDS)
            until = pygame.time.get_ticks() + int(duration * 1000)
            while pygame.time.get_ticks() < until:
                for event in pygame.event.get():
                    self.process_window_event(event)
                self.clock.tick(60)
        self.projectile = old_projectile
        self.wand_flash = False
        self.dirty = True

    def text(self, value, position, size=20, color=None):
        image = self.fonts[size].render(str(value), True, color or COLORS['text'])
        self.canvas.blit(image, position)
        return image.get_width()

    def wrap(self, value, max_width, size=20):
        font = self.fonts[size]
        if not value:
            return ['']
        words = value.split(' ')
        result, line = [], ''
        for word in words:
            candidate = word if not line else line + ' ' + word
            if font.size(candidate)[0] <= max_width:
                line = candidate
            else:
                if line:
                    result.append(line)
                # Also split unusually long tokens such as generated names.
                line = ''
                for char in word:
                    if font.size(line + char)[0] > max_width and line:
                        result.append(line)
                        line = ''
                    line += char
        result.append(line)
        return result

    def panel(self, rect, title=None):
        pygame.draw.rect(self.canvas, COLORS['panel'], rect, border_radius=7)
        pygame.draw.rect(self.canvas, COLORS['border'], rect, width=2, border_radius=7)
        if title:
            self.text(title, (rect.x + 18, rect.y + 12), 24, COLORS['gold'])
            pygame.draw.line(self.canvas, (62, 74, 76),
                             (rect.x + 15, rect.y + 48), (rect.right - 15, rect.y + 48))

    def frame(self):
        self.canvas.fill(COLORS['background'])
        shades = [(85, 53, 19), (227, 168, 56), (255, 221, 131), (141, 95, 30)]
        for index, color in enumerate(shades):
            inset = 10 + index * 3
            pygame.draw.rect(self.canvas, color, (inset, inset, CANVAS_WIDTH - inset * 2, CANVAS_HEIGHT - inset * 2),
                             width=3, border_radius=15 - index * 2)
        king = living_king(self.monsters)
        warning = smash_warning(king, self.player)
        if warning:
            pygame.draw.rect(self.canvas, (146, 28, 33), (34, 25, 340, 39), border_radius=6)
            self.text(warning, (46, 31), 24, (255, 255, 255))
        else:
            self.text('THE DEEPER DOWN', (42, 35), 22, COLORS['gold'])
        if self.player:
            effects = status_text(self.player, PLAYER_EFFECTS)
            color = COLORS['danger'] if self.player.poison_turns else COLORS['magic']
            self.text(effects, (390, 35), 20, color)
        if king:
            color = COLORS['danger'] if king.smash_at else COLORS['gold']
            self.text(boss_label(king), (1020, 26), 20, color)
            pygame.draw.rect(self.canvas, (62, 74, 76), (1020, 53, 365, 8))
            width = max(1, 365 * king.hp // king.max_hp)
            pygame.draw.rect(self.canvas, color, (1020, 53, width, 8))
        elif self.exit_visible:
            self.text('Walk north onto X to win', (1040, 35), 22, COLORS['gold'])
        else:
            self.text('A PYTHON ROGUELIKE', (1120, 39), 16, COLORS['muted'])

    def map_glyph(self, symbol, color, point):
        key = (symbol, color)
        if key in self.glyphs:
            return self.glyphs[key]

        font = self.fonts[26]
        try:
            ink = pygame.Color(*color)
        except (TypeError, ValueError, OverflowError) as exc:
            error = exc
        else:
            try:
                glyph = font.render(symbol, True, ink)
            except ValueError as exc:
                if 'color' not in str(exc).lower():
                    raise
                error = exc
            else:
                self.glyphs[key] = glyph
                return glyph

        # Keep the tile visible and retry its intended color on the next frame.
        if key not in self.reported_colors:
            self.reported_colors.add(key)
            print(f"Map color rejected at {point}: symbol={symbol!r}, "
                  f"color={color!r} ({type(color).__name__}), {error}. "
                  f"Python {sys.version.split()[0]}, Pygame {pygame.version.ver}",
                  file=sys.stderr)
        return font.render(symbol, True, 'white')

    def cell_blit(self, point, symbol, color):
        x, y = point
        glyph = self.map_glyph(symbol, color, point)
        left = self.map_left + x * 24 + (24 - glyph.get_width()) // 2
        return glyph, (left, MAP_RECT.y + 18 + y * 26)

    def prepare_terrain(self, game_map, depth):
        self.map_left = MAP_RECT.x + (MAP_RECT.width - len(game_map[0]) * 24) // 2
        self.terrain_symbols = {}
        self.gate = None
        self.exit_visible = False
        terrain = {}
        for y, row in enumerate(game_map):
            for x, tile in enumerate(row):
                point = x, y
                symbol = getattr(tile, 'symbol', None)
                if not isinstance(symbol, str) or len(symbol) != 1:
                    print(f"Invalid map cell on floor {depth} at {point}: "
                          f"read {type(tile).__name__}, "
                          f"stored {type(game_map[y][x]).__name__}", file=sys.stderr)
                    symbol = '?'
                if symbol == 'X':
                    self.exit_visible = True
                if symbol == '+':
                    self.gate = point
                color = TILE_COLORS.get(symbol, COLORS['floor'])
                self.terrain_symbols[point] = symbol
                terrain[point] = self.cell_blit(point, symbol, color)
        return terrain

    def draw_map(self):
        self.panel(MAP_RECT)
        if self.game_map is None:
            self.text('Your next descent awaits.', (MAP_RECT.x + 270, MAP_RECT.y + 250), 24, COLORS['muted'])
            return

        # Replace covered cells so the floor never shows through a creature.
        cells = self.terrain.copy()
        def put(point, symbol, color):
            if point in cells:
                if self.blast and point in self.blast:
                    color = COLORS['danger']
                cells[point] = self.cell_blit(point, symbol, color)

        for point in self.blast or ():
            if point in cells:
                put(point, self.terrain_symbols[point], COLORS['danger'])
        for item in self.items:
            color = (COLORS['gold'] if item.symbol == '=' else
                     COLORS['scroll'] if item.symbol == '?' else COLORS['magic'])
            put((item.x, item.y), item.symbol, color)
        for actor in self.monsters:
            if actor.alive:
                color = (COLORS['ally'] if actor.friendly else
                         COLORS['magic'] if actor.frozen_turns else
                         COLORS['gold'] if actor.confused_turns or actor.strategy == 'king' else
                         COLORS['scroll'] if actor.undead else COLORS['enemy'])
                put((actor.x, actor.y), actor.symbol, color)
        if self.player:
            color = (52, 126, 86) if self.player.is_invisible else COLORS['player']
            put((self.player.x, self.player.y), '@', color)
        if self.projectile is not None:
            put(self.projectile, '*', COLORS['gold' if self.wand_flash else 'magic'])
        king = living_king(self.monsters)
        if king and king.smash_at:
            x, y = king.smash_at
            tile = pygame.Rect(self.map_left + x * 24, MAP_RECT.y + 18 + y * 26, 24, 26)
            red = (190, 30, 36) if self.smash_flash else (95, 16, 20)
            pygame.draw.rect(self.canvas, red, tile)
            pygame.draw.rect(self.canvas, COLORS['danger'], tile, 2)
        self.canvas.blits(list(cells.values()), doreturn=False)

    def draw_sidebar(self):
        self.panel(SIDE_RECT, 'Legend')
        living = ''.join(m['symbol'] for m in MONSTER_TYPES if not m.get('undead'))
        undead = ''.join(m['symbol'] for m in MONSTER_TYPES if m.get('undead'))
        entries = [('@', 'You', 'player'), (living, 'Living enemies', 'enemy'),
                   (undead, 'Undead', 'scroll'), ('h', 'Friendly ally', 'ally'),
                   ('~', 'Wand (z)', 'magic'),
                   ('!', 'Potion / item', 'magic'), ('?', 'Spell scroll', 'scroll'),
                   ('=', '12 arrows', 'gold'), ('/', 'Whetstone', 'magic'),
                   (')', 'Weapon', 'magic'), ('[', 'Armor / shield', 'magic'),
                   ('<>', 'Stairs (Enter)', 'magic'), ('$', 'Store (b)', 'gold')]
        y = SIDE_RECT.y + 66
        for symbol, label, color in entries:
            self.text(symbol, (SIDE_RECT.x + 18, y), 20, COLORS[color])
            self.text(label, (SIDE_RECT.x + 114, y + 3), 18)
            y += 22
        y += 15
        pygame.draw.line(self.canvas, (62, 74, 76), (SIDE_RECT.x + 16, y), (SIDE_RECT.right - 16, y))
        y += 12
        self.text('Equipped', (SIDE_RECT.x + 20, y), 20, COLORS['gold'])
        y += 29
        if self.player:
            for slot, item in self.player.equipment.items():
                name = item.name if item else 'none'
                for line in self.wrap(f'{slot.title()}: {name}', SIDE_RECT.width - 40, 16):
                    self.text(line, (SIDE_RECT.x + 20, y), 16)
                    y += 22

    def draw_status(self):
        self.panel(BOTTOM_RECT)
        p = self.player
        if p:
            self.text(f'{p.class_name}  CON {p.constitution}  STR {p.strength}  DEX {p.dexterity}  INT {p.intelligence}',
                      (55, 671), 24)
            self.text(f'HP: {p.hp}/{p.max_hp}   Mana: {p.mana}/{p.max_mana}   AC: {p.armor_class}   '
                      f'Melee: {max(1, 1 + p.damage_bonus)}-{max(1, p.weapon_damage + p.damage_bonus)}',
                      (55, 708), 22)
            self.text(f'Arrows: {p.arrows}', (845, 708), 22, COLORS['gold'])
            spell_text = 'Spells: ' + (', '.join(p.spells) if p.spells else 'find a scroll to learn')
            for index, line in enumerate(self.wrap(spell_text, 1000, 16)[:2]):
                self.text(line, (55, 743 + index * 19), 16, COLORS['magic'])
            for index, (label, value) in enumerate([
                ('Floor', p.depth), ('Deepest', p.max_depth_reached), ('Level', p.level),
                ('XP', f'{p.xp}/{xp_for_next_level(p.level)}'), ('Gold', p.gold),
                ('Pack', f'{len(p.inventory)}/9')]):
                self.text(f'{label}: {value}', (1110, 675 + index * 34), 22,
                          COLORS['gold'] if label == 'Gold' else COLORS['text'])
        log_rect = pygame.Rect(51, 784, 1025, 108)
        pygame.draw.rect(self.canvas, (5, 10, 14), log_rect, border_radius=5)
        pygame.draw.rect(self.canvas, (95, 115, 117), log_rect, 1, border_radius=5)
        log_lines = []
        for message in self.history:
            log_lines.extend(self.wrap(message, log_rect.width - 26, 18))
        if not log_lines:
            log_lines = ['The dungeon waits for your next decision.']
        for index, line in enumerate(log_lines[-4:]):
            color = COLORS['text']
            if any(word in line.lower() for word in ('missile', 'mana', 'learn', 'spell', 'wand')):
                color = COLORS['magic']
            elif any(word in line.lower() for word in ('damage', 'slain', 'dies', 'critical')):
                color = COLORS['danger']
            self.text(line, (log_rect.x + 13, log_rect.y + 8 + index * 24), 18, color)
        self.text('WASD / arrows: move   i: pack   f: fire   z: wand   c: cast   b: shop   g: pick up   Enter: stairs   .: wait   q: quit',
                  (43, 909), 16, COLORS['muted'])

    def draw_overlay(self):
        blast_preview = self.blast is not None and not self.ended
        if not blast_preview:
            veil = pygame.Surface((CANVAS_WIDTH, CANVAS_HEIGHT), pygame.SRCALPHA)
            veil.fill((0, 0, 0, 170))
            self.canvas.blit(veil, (0, 0))
        # Leave the map visible when the player must inspect a blast area.
        rect = SIDE_RECT if blast_preview else OVERLAY_RECT
        title = ('Fireball preview' if blast_preview else
                 'The expedition is over' if self.ended else 'The Deeper Down')
        self.panel(rect, title)
        wrapped = []
        for line in self.text_buffer.splitlines():
            wrapped.extend(self.wrap(line, rect.width - 56, 18))
        visible_lines = (rect.height - 98) // 25
        self.menu_scroll = min(self.menu_scroll, max(0, len(wrapped) - visible_lines))
        for index, line in enumerate(wrapped[self.menu_scroll:self.menu_scroll + visible_lines]):
            # Each shop offer has its own selection marker.
            if line.startswith(('- ', '> ')) and ' | ' in line:
                for column, offer in enumerate(line.split(' | ', 1)):
                    color = COLORS['gold'] if offer.startswith('>') else COLORS['text']
                    x = rect.x + 26 + column * (rect.width // 2)
                    self.text(offer.rstrip(), (x, rect.y + 65 + index * 25), 18, color)
                continue
            color = COLORS['text']
            if line.startswith(('>', 'After your', 'Current character', 'In blast:')):
                color = COLORS['gold']
            if 'FATAL' in line or 'HURTS YOU' in line or 'YOU at' in line:
                color = COLORS['danger']
            self.text(line, (rect.x + 26, rect.y + 65 + index * 25), 18, color)
        if len(wrapped) > visible_lines:
            self.text('Mouse wheel: scroll panel', (rect.x + 26, rect.bottom - 29), 16, COLORS['muted'])
        if self.ended:
            self.text('Enter or Escape: close window', (rect.x + 26, rect.bottom - 29), 16, COLORS['gold'])

    def show_results(self, results):
        self.harvest_messages()
        self.results = results
        self.clear_text()

    def draw_results(self):
        result = self.results
        accent = COLORS['gold'] if result.won else COLORS['danger']
        self.canvas.fill((7, 14, 20))
        center = CANVAS_WIDTH // 2

        def centered(line, y, size, color):
            width = self.fonts[size].size(line)[0]
            self.text(line, (center - width // 2, y), size, color)

        for inset, color in [(26, (118, 84, 43)), (32, accent)]:
            rect = self.canvas.get_rect().inflate(-2 * inset, -2 * inset)
            pygame.draw.rect(self.canvas, color, rect, width=2, border_radius=14)
        for x in (65, CANVAS_WIDTH - 65):
            for y in (65, CANVAS_HEIGHT - 65):
                pygame.draw.polygon(self.canvas, accent,
                                    [(x, y - 12), (x + 8, y), (x, y + 12), (x - 8, y)])
        centered('T H E   D E E P E R   D O W N', 56, 20, COLORS['muted'])
        if result.won:
            for i, line in enumerate(banner_lines(CROWN)):
                centered(line, 92 + 22 * i, 22, (255, 231 - 12 * i, 128 - 12 * i))
            for i, line in enumerate(banner_lines(VICTORY)):
                centered(line, 270 + 24 * i, 24, (255, 236 - 15 * i, 155 - 24 * i))
        else:
            centered('THE EXPEDITION IS OVER', 158, 30, accent)
            centered('Last moments', 205, 20, COLORS['muted'])
            for i, line in enumerate(list(self.history)[-3:]):
                centered(line[:98], 240 + i * 32, 18, COLORS['text'])
        centered(result.message, 414 if result.won else 365, 20, COLORS['text'])
        centered(result.breakdown(), 461, 20, COLORS['muted'])
        centered(f"{result.score.hero}   |   Final score  {result.score.points:,}",
                 496, 30, accent)
        pygame.draw.line(self.canvas, (95, 84, 62), (300, 557), (1140, 557))
        centered('H A L L   O F   H E R O E S', 580, 22, COLORS['gold'])
        for i, line in enumerate(result.table()):
            centered(line, 623 + i * 31, 22, COLORS['muted'] if not i else COLORS['text'])
        if result.warning:
            centered(result.warning, 824, 18, COLORS['danger'])
        centered('Enter or Escape to close', 867, 18, COLORS['muted'])

    def draw_scene(self, show_overlay=True):
        if self.results:
            self.draw_results()
            return
        self.frame()
        self.draw_map()
        self.draw_sidebar()
        self.draw_status()
        if show_overlay and (self.ended or (self.text_buffer.strip() and not self.is_game_screen())):
            self.draw_overlay()

    def show_canvas(self):
        width, height = self.window.get_size()
        scale = min(width / CANVAS_WIDTH, height / CANVAS_HEIGHT)
        size = max(1, int(CANVAS_WIDTH * scale)), max(1, int(CANVAS_HEIGHT * scale))
        surface = pygame.transform.smoothscale(self.canvas, size)
        self.window.fill((0, 0, 0))
        self.window.blit(surface, ((width - size[0]) // 2, (height - size[1]) // 2))
        pygame.display.flip()
        self.dirty = False

    def present(self):
        self.draw_scene()
        self.show_canvas()

    def run(self):
        self.install()
        try:
            with redirect_stdout(self):
                game.run_game()
                self.harvest_messages()
                if self.game_map is None:
                    return
                if not self.results:
                    self.text_buffer = '\n'.join(list(self.history)[-10:])
                self.ended = True
                while self.read_key() not in ('\r', '\n', '\x1b', 'q'):
                    pass
        except WindowClosed:
            pass
        finally:
            pygame.quit()
