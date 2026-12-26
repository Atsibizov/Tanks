"""Red Star Defender - a tank game. Run: python red_star_defender.py"""
import array
import math
import random
import sys

import pygame

TILE, W, H, HUD, FPS = 40, 800, 600, 40, 60
DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}

# Wall and plant types: (hit points, blocks tanks, blocks bullets, color)
TILES = {
    "B": (3, True, True, (170, 80, 40)),      # brick
    "S": (8, True, True, (140, 145, 155)),    # steel
    "T": (2, True, True, (30, 110, 40)),      # tree
    "W": (0, True, False, (40, 100, 200)),    # water
    "G": (0, False, False, (60, 160, 60)),    # bush (hides tanks)
}

# Each row is the LEFT half of the map; the right half is a mirror.
LEVELS = [
    {"enemies": 6, "on_screen": 3, "enemy_hp": [1], "map": [
        "..........", "..........", ".BB..BB...", ".BB..BB..B", "..........",
        "GG....T...", "GG..BB...S", "....BB....", ".WW.......", ".....GG..B",
        ".BB..GG...", ".BB.......", "....T...BB", "........B.", "........B."]},
    {"enemies": 10, "on_screen": 4, "enemy_hp": [1, 1, 2], "map": [
        "..........", "..T....T..", ".BB.SS.BB.", ".BB....BB.", "....GG....",
        "WWW.GG...B", "......BB.B", "SS..T.....", "....T..WW.", ".BBB....GG",
        "......S.GG", ".GG.BB....", ".GG.....BB", "..B.....B.", "........B."]},
    {"enemies": 15, "on_screen": 5, "enemy_hp": [1, 2, 3], "map": [
        "..........", ".BBB..S...", ".B....S.BB", "...TT.....", "SS.TT..BBB",
        "....WWW...", ".BB.WWW..S", ".BB.......", "GGGG..BB..", "GGGG..BB.T",
        "..SS......", ".......WW.", ".BBB.T..BB", "........B.", "........B."]},
    {"enemies": 20, "on_screen": 6, "enemy_hp": [1, 2, 2, 3], "map": [
        "..........", "..SS..SS..", ".BB....BB.", "TT..S..T..", "..GG..GG..",
        "SS.BB..S..", "....WW....", ".B..TT..B.", "..B.SS.B..", "G..BB..BB.",
        "..S....S..", ".GG....GG.", "BBB.TT.BBB", "....B..B..", "....G....."]},
    {"enemies": 25, "on_screen": 7, "enemy_hp": [1, 2, 3, 3], "map": [
        "SS......SS", "..BB..BB..", ".S.BB.BS..", "TT....TT..", "..GGWWGG..",
        "BBB.SS.BB.", ".G......G.", "SS..BB..SS", "...TTTT...", "..B....B..",
        ".WW.GG.WW.", "BB......BB", ".SS.TT.SS.", "....BB....", "...G.G...."]},
    {"enemies": 30, "on_screen": 8, "enemy_hp": [2, 2, 3, 3], "map": [
        "SSS....SSS", ".B.S..S.B.", "BB.BTTB.BB", "..T.SS.T..", "GG..BB..GG",
        "SSS.WW.SSS", "..B....B..", ".TT.SS.TT.", "BB..GG..BB", "S........S",
        ".WWW..WWW.", "B.B.TT.B.B", "SS......SS", "...BBB....", "....GG...."]},
]

BASE = pygame.Rect(9 * TILE, 13 * TILE, 2 * TILE, 2 * TILE)


def make_sound(freq, ms, noise=False):
    """Create a simple retro sound, so no sound files are needed."""
    rate, _, channels = pygame.mixer.get_init()
    count = rate * ms // 1000
    data = array.array("h")
    for i in range(count):
        if noise:
            value = random.uniform(-1, 1)
        else:
            value = 1 if math.sin(2 * math.pi * freq * i / rate) > 0 else -1
        data.extend([int(value * (1 - i / count) * 9000)] * channels)
    return pygame.mixer.Sound(buffer=data.tobytes())


class Tank:
    def __init__(self, x, y, color, hp, speed, is_player=False):
        self.rect = pygame.Rect(x + 2, y + 2, 36, 36)
        self.color, self.hp, self.max_hp = color, hp, hp
        self.speed, self.is_player = speed, is_player
        self.dir = "up" if is_player else "down"
        self.cooldown = 30
        self.timer = 0

    def turn(self, direction):
        if direction == self.dir:
            return
        self.dir = direction
        # Snap to the half-tile grid, so it is easy to enter narrow passages
        if direction in ("up", "down"):
            self.rect.centerx = round(self.rect.centerx / 20) * 20
        else:
            self.rect.centery = round(self.rect.centery / 20) * 20

    def move(self, game):
        dx, dy = DIRS[self.dir]
        new = self.rect.move(dx * self.speed, dy * self.speed)
        if game.blocked(new, self):
            return False
        self.rect = new
        return True

    def shoot(self, game):
        if self.cooldown > 0:
            return
        dx, dy = DIRS[self.dir]
        bullet = pygame.Rect(0, 0, 8, 8)
        bullet.center = (self.rect.centerx + dx * 20, self.rect.centery + dy * 20)
        game.bullets.append([bullet, dx * 8, dy * 8, self.is_player])
        if self.is_player:
            game.play("shot")
        self.cooldown = 22 if self.is_player else random.randint(50, 100)

    def draw(self, surf):
        r = self.rect
        dx, dy = DIRS[self.dir]
        dark = tuple(c // 2 for c in self.color)
        if dx == 0:  # tracks
            pygame.draw.rect(surf, dark, (r.x, r.y, 9, r.h))
            pygame.draw.rect(surf, dark, (r.right - 9, r.y, 9, r.h))
        else:
            pygame.draw.rect(surf, dark, (r.x, r.y, r.w, 9))
            pygame.draw.rect(surf, dark, (r.x, r.bottom - 9, r.w, 9))
        pygame.draw.rect(surf, self.color, r.inflate(-12, -12))
        end = (r.centerx + dx * 22, r.centery + dy * 22)
        pygame.draw.line(surf, (230, 230, 230), r.center, end, 6)
        pygame.draw.circle(surf, dark, r.center, 7)


class Game:
    def __init__(self):
        pygame.mixer.pre_init(44100, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption("Red Star Defender")
        # The game is drawn on a canvas and then scaled to the window size
        self.screen = pygame.Surface((W, H + HUD))
        desk_w, desk_h = pygame.display.get_desktop_sizes()[0]
        scale = min(1.5, desk_w * 0.9 / W, desk_h * 0.85 / (H + HUD))
        self.window_size = (int(W * scale), int((H + HUD) * scale))
        pygame.display.set_mode(self.window_size, pygame.RESIZABLE)
        self.fullscreen = False
        self.volume, self.selected, self.sounds = 7, 0, {}
        if pygame.mixer.get_init():  # the game also works without audio
            self.sounds = {"shot": make_sound(300, 80), "hit": make_sound(150, 60),
                           "boom": make_sound(0, 350, True), "heal": make_sound(880, 200),
                           "menu": make_sound(520, 60)}
        self.set_volume(self.volume)
        self.field = pygame.Surface((W, H))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 30)
        self.big = pygame.font.Font(None, 68)
        self.level = 0
        self.score = 0
        self.load_level()
        self.state = "menu"

    def load_level(self):
        data = LEVELS[self.level]
        self.walls = {}  # (col, row) -> [type, hp]
        for row, half in enumerate(data["map"]):
            for col, ch in enumerate(half + half[::-1]):
                if ch in TILES:
                    self.walls[(col, row)] = [ch, TILES[ch][0]]
        self.player = Tank(6 * TILE, 14 * TILE, (230, 190, 40), 5, 3, True)
        self.enemies, self.bullets, self.medkits, self.booms = [], [], [], []
        self.left_to_spawn = data["enemies"]
        self.spawn_timer = 0
        self.base_hp = 10
        self.start_score = self.score

    def blocked(self, rect, me):
        if not pygame.Rect(0, 0, W, H).contains(rect) or rect.colliderect(BASE):
            return True
        for cell in self.cells(rect):
            if cell in self.walls and TILES[self.walls[cell][0]][1]:
                return True
        return any(t is not me and rect.colliderect(t.rect)
                   for t in [self.player] + self.enemies)

    @staticmethod
    def cells(rect):
        for col in range(rect.left // TILE, (rect.right - 1) // TILE + 1):
            for row in range(rect.top // TILE, (rect.bottom - 1) // TILE + 1):
                yield col, row

    def spawn_enemy(self):
        data = LEVELS[self.level]
        self.spawn_timer -= 1
        if (self.spawn_timer > 0 or self.left_to_spawn == 0
                or len(self.enemies) >= data["on_screen"]):
            return
        x = random.choice([0, 9, 19]) * TILE
        hp = random.choice(data["enemy_hp"])
        color = {1: (180, 180, 180), 2: (200, 110, 200), 3: (220, 70, 70)}[hp]
        enemy = Tank(x, 0, color, hp, 2)
        if not self.blocked(enemy.rect, enemy):
            self.enemies.append(enemy)
            self.left_to_spawn -= 1
            self.spawn_timer = 90

    def think(self, enemy):
        enemy.timer -= 1
        moved = enemy.move(self)
        if not moved or enemy.timer <= 0:
            choice = random.random()
            if choice < 0.7:  # go to the base (or sometimes to the player)
                tx, ty = BASE.center if choice < 0.5 else self.player.rect.center
                options = []
                if abs(tx - enemy.rect.centerx) > 30:
                    options.append("right" if tx > enemy.rect.centerx else "left")
                if abs(ty - enemy.rect.centery) > 30:
                    options.append("down" if ty > enemy.rect.centery else "up")
                enemy.turn(random.choice(options or list(DIRS)))
            else:
                enemy.turn(random.choice(list(DIRS)))
            enemy.timer = random.randint(30, 100)
        enemy.shoot(self)

    def update_bullets(self):
        for b in self.bullets[:]:
            rect, dx, dy, from_player = b
            rect.move_ip(dx, dy)
            hit = not pygame.Rect(0, 0, W, H).colliderect(rect)
            for cell in list(self.cells(rect)):
                wall = self.walls.get(cell)
                if wall and TILES[wall[0]][2]:
                    hit = True
                    wall[1] -= 1
                    self.play("hit")
                    if wall[1] <= 0:
                        del self.walls[cell]
            if not hit and rect.colliderect(BASE):
                hit = True
                if not from_player:
                    self.base_hp -= 1
                    self.play("boom")
            if not hit and from_player:
                for e in self.enemies:
                    if rect.colliderect(e.rect):
                        hit = True
                        e.hp -= 1
                        if e.hp <= 0:
                            self.kill(e)
                        break
            elif not hit and rect.colliderect(self.player.rect):
                hit = True
                self.player.hp -= 1
                self.play("boom")
            if hit:
                self.booms.append([rect.center, 10])
                self.bullets.remove(b)

    def kill(self, enemy):
        self.enemies.remove(enemy)
        self.play("boom")
        self.score += 100 * enemy.max_hp
        self.booms.append([enemy.rect.center, 24])
        if random.random() < 0.25:  # medkit drops only sometimes
            self.medkits.append([enemy.rect.inflate(-10, -10), 8 * FPS])

    def update(self):
        keys = pygame.key.get_pressed()
        p = self.player
        for direction, pair in (("up", (pygame.K_UP, pygame.K_w)),
                                ("down", (pygame.K_DOWN, pygame.K_s)),
                                ("left", (pygame.K_LEFT, pygame.K_a)),
                                ("right", (pygame.K_RIGHT, pygame.K_d))):
            if keys[pair[0]] or keys[pair[1]]:
                p.turn(direction)
                p.move(self)
                break
        if keys[pygame.K_SPACE]:
            p.shoot(self)
        self.spawn_enemy()
        for e in self.enemies:
            self.think(e)
        for t in [p] + self.enemies:
            t.cooldown -= 1
        self.update_bullets()
        for m in self.medkits[:]:
            m[1] -= 1
            if m[0].colliderect(p.rect) and p.hp < p.max_hp:
                p.hp = min(p.max_hp, p.hp + 2)
                self.play("heal")
                self.medkits.remove(m)
            elif m[1] <= 0:
                self.medkits.remove(m)
        if p.hp <= 0 or self.base_hp <= 0:
            self.state = "over"
        elif self.left_to_spawn == 0 and not self.enemies:
            self.state = "win" if self.level == len(LEVELS) - 1 else "clear"

    def draw_base(self):
        s = self.field
        pygame.draw.rect(s, (70, 60, 50), BASE)
        cx, cy = BASE.centerx - 10, BASE.centery + 8
        points = []
        for i in range(10):
            radius = 26 if i % 2 == 0 else 11
            a = math.radians(-90 + i * 36)
            points.append((cx + radius * math.cos(a), cy + radius * math.sin(a)))
        pygame.draw.polygon(s, (220, 30, 30), points)
        pygame.draw.rect(s, (90, 0, 0), (BASE.x, BASE.y, BASE.w, 5))
        pygame.draw.rect(s, (60, 220, 60), (BASE.x, BASE.y, BASE.w * max(self.base_hp, 0) // 10, 5))

    def draw_tile(self, col, row, kind, hp):
        s = self.field
        r = pygame.Rect(col * TILE, row * TILE, TILE, TILE)
        max_hp, color = TILES[kind][0], TILES[kind][3]
        if kind in "TG":
            for ox, oy in ((12, 14), (28, 14), (20, 28)):
                pygame.draw.circle(s, color, (r.x + ox, r.y + oy), 13)
            if kind == "T":
                pygame.draw.rect(s, (110, 70, 30), (r.x + 17, r.y + 27, 6, 13))
        else:
            pygame.draw.rect(s, color, r)
            pygame.draw.rect(s, (30, 30, 30), r, 1)
            if kind == "B":
                for y in (13, 26):
                    pygame.draw.line(s, (90, 40, 20), (r.x, r.y + y), (r.right, r.y + y), 2)
            elif kind == "S":
                pygame.draw.rect(s, (200, 205, 215), r.inflate(-16, -16))
            else:
                pygame.draw.line(s, (120, 180, 255), (r.x + 6, r.y + 14), (r.x + 22, r.y + 14), 3)
                pygame.draw.line(s, (120, 180, 255), (r.x + 18, r.y + 28), (r.x + 34, r.y + 28), 3)
        if max_hp and hp < max_hp:  # hit points bar of a damaged wall
            pygame.draw.rect(s, (90, 0, 0), (r.x + 4, r.y + 2, 32, 4))
            pygame.draw.rect(s, (250, 220, 40), (r.x + 4, r.y + 2, 32 * hp // max_hp, 4))

    def text(self, msg, y, font=None, color=(255, 255, 255)):
        img = (font or self.font).render(msg, True, color)
        self.screen.blit(img, img.get_rect(center=(W // 2, y)))

    def draw(self):
        s = self.field
        s.fill((35, 35, 30))
        for (col, row), (kind, hp) in self.walls.items():
            if kind != "G":
                self.draw_tile(col, row, kind, hp)
        self.draw_base()
        for rect, _ in self.medkits:
            pygame.draw.rect(s, (240, 240, 240), rect, border_radius=4)
            pygame.draw.rect(s, (220, 20, 20), (rect.centerx - 3, rect.y + 4, 6, rect.h - 8))
            pygame.draw.rect(s, (220, 20, 20), (rect.x + 4, rect.centery - 3, rect.w - 8, 6))
        for t in [self.player] + self.enemies:
            t.draw(s)
        for rect, *_ in self.bullets:
            pygame.draw.circle(s, (255, 240, 150), rect.center, 4)
        for (col, row), (kind, hp) in self.walls.items():
            if kind == "G":  # bushes are drawn over tanks
                self.draw_tile(col, row, kind, hp)
        for boom in self.booms[:]:
            pygame.draw.circle(s, (255, 150, 30), boom[0], boom[1])
            boom[1] -= 2
            if boom[1] <= 0:
                self.booms.remove(boom)

        self.screen.fill((0, 0, 0))
        self.screen.blit(s, (0, HUD))
        left = self.left_to_spawn + len(self.enemies)
        self.text(f"Level {self.level + 1}    HP {max(self.player.hp, 0)}/5    "
                  f"Base {max(self.base_hp, 0)}/10    Enemies {left}    Score {self.score}", 20)
        messages = {
            "pause": ("PAUSE", "P - continue, ESC - main menu"),
            "clear": ("LEVEL COMPLETE", "Press ENTER for the next level"),
            "over": ("GAME OVER", "Press ENTER to try this level again"),
            "win": ("VICTORY!", "The base is saved. Press ENTER to play again"),
        }
        if self.state in messages:
            shade = pygame.Surface((W, 160), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 210))
            self.screen.blit(shade, (0, 240))
            title, hint = messages[self.state]
            self.text(title, 295, self.big, (240, 60, 60))
            self.text(hint, 355)
        if self.state in ("menu", "settings"):
            self.draw_menu()
        self.present()

    def draw_menu(self):
        self.screen.fill((20, 20, 25))
        settings = self.state == "settings"
        self.text("SETTINGS" if settings else "RED STAR DEFENDER", 140, self.big, (240, 60, 60))
        for i, item in enumerate(self.menu_items()):
            chosen = i == self.selected
            self.text(f"> {item} <" if chosen else item, 280 + i * 60,
                      color=(250, 220, 40) if chosen else (200, 200, 200))
        hint = "LEFT/RIGHT change, ESC back" if settings else "UP/DOWN choose, ENTER confirm"
        self.text(hint, 540, color=(130, 130, 130))
        self.text("In game: arrows/WASD move, SPACE fire, P pause, F11 full screen",
                  575, color=(130, 130, 130))

    def menu_items(self):
        if self.state == "menu":
            return ["Start", "Settings", "Exit"]
        bar = "|" * self.volume + "." * (10 - self.volume)
        return [f"Volume  [{bar}]  {self.volume * 10}%",
                "Full screen: " + ("ON" if self.fullscreen else "OFF"), "Back"]

    def present(self):
        window = pygame.display.get_surface()
        win_w, win_h = window.get_size()
        scale = min(win_w / W, win_h / (H + HUD))
        size = (int(W * scale), int((H + HUD) * scale))
        window.fill((0, 0, 0))
        window.blit(pygame.transform.scale(self.screen, size),
                    ((win_w - size[0]) // 2, (win_h - size[1]) // 2))
        pygame.display.flip()

    def set_volume(self, value):
        self.volume = max(0, min(10, value))
        for sound in self.sounds.values():
            sound.set_volume(self.volume / 10)

    def play(self, name):
        if name in self.sounds:
            self.sounds[name].play()

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            pygame.display.set_mode(self.window_size, pygame.RESIZABLE)

    def quit(self):
        pygame.quit()
        sys.exit()

    def menu_key(self, key):
        count = len(self.menu_items())
        if key in (pygame.K_UP, pygame.K_w):
            self.selected = (self.selected - 1) % count
            self.play("menu")
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.selected = (self.selected + 1) % count
            self.play("menu")
        elif self.state == "menu" and key == pygame.K_RETURN:
            if self.selected == 0:  # Start a new game
                self.level, self.score = 0, 0
                self.load_level()
                self.state = "play"
            elif self.selected == 1:
                self.state, self.selected = "settings", 0
            else:
                self.quit()
        elif self.state == "settings":
            step = {pygame.K_LEFT: -1, pygame.K_a: -1, pygame.K_RIGHT: 1, pygame.K_d: 1}.get(key)
            if self.selected == 0 and step:
                self.set_volume(self.volume + step)
                self.play("shot")
            elif self.selected == 1 and key == pygame.K_RETURN:
                self.toggle_fullscreen()
            elif key == pygame.K_ESCAPE or (self.selected == 2 and key == pygame.K_RETURN):
                self.state, self.selected = "menu", 1

    def enter(self):
        if self.state == "clear":
            self.level += 1
        elif self.state == "win":
            self.level, self.score = 0, 0
        elif self.state == "over":
            self.score = self.start_score
        else:
            return
        self.load_level()
        self.state = "play"

    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.quit()
                if event.type != pygame.KEYDOWN:
                    continue
                if event.key == pygame.K_F11:
                    self.toggle_fullscreen()
                elif self.state in ("menu", "settings"):
                    self.menu_key(event.key)
                elif event.key == pygame.K_RETURN:
                    self.enter()
                elif event.key == pygame.K_p and self.state in ("play", "pause"):
                    self.state = "pause" if self.state == "play" else "play"
                elif event.key == pygame.K_ESCAPE:
                    if self.state == "play":
                        self.state = "pause"
                    else:
                        self.state, self.selected = "menu", 0
            if self.state == "play":
                self.update()
            self.draw()
            self.clock.tick(FPS)


if __name__ == "__main__":
    Game().run()