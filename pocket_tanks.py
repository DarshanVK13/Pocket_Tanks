"""Pocket Tanks - two-player pygame edition.

Install:  pip install pygame
Run:      python pocket_tanks.py

Keys:  LEFT/RIGHT angle   UP/DOWN power   SPACE fire
       N  new game                        ESC quit
"""
import math
import random
import sys

import pygame

W, H = 800, 500
G, K = 0.15, 0.1                      # gravity, power -> velocity scale
BLAST_R = 28                          # blast radius

SKY_TOP, SKY_BOT = (110, 175, 220), (214, 235, 246)
DIRT, GRASS = (107, 79, 47), (79, 138, 58)


class Tank:
    def __init__(self, x, color, name, ang):
        self.x, self.y = x, 0
        self.color, self.name, self.ang = color, name, ang
        self.pow, self.hp = 60, 100


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((W, H))
        pygame.display.set_caption("Pocket Tanks")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("couriernew,monospace", 18, bold=True)
        self.small = pygame.font.SysFont("couriernew,monospace", 14)
        self.sky = self.make_sky()
        self.new_game()

    # ------------------------------------------------------------ setup
    def make_sky(self):
        s = pygame.Surface((W, H))
        for y in range(H):
            t = y / H
            c = [int(SKY_TOP[i] + (SKY_BOT[i] - SKY_TOP[i]) * t) for i in range(3)]
            pygame.draw.line(s, c, (0, y), (W, y))
        return s

    def new_game(self):
        a, b, c = (random.uniform(0, 6) for _ in range(3))
        self.top = [max(190.0, min(450.0, 350 + math.sin(x / 90 + a) * 40 +
                                   math.sin(x / 37 + b) * 18 +
                                   math.sin(x / 210 + c) * 35)) for x in range(W)]
        self.tanks = [
            Tank(random.randint(80, 170), (47, 111, 181), "Blue", 50),
            Tank(random.randint(W - 170, W - 80), (194, 69, 45), "Red", 130),
        ]
        self.settle_tanks()
        self.turn = 0
        self.proj, self.fx, self.trail = [], [], []
        self.state = "aim"            # aim | fly
        self.timer = 0
        self.new_wind()

    def new_wind(self):
        self.wind = round(random.uniform(-10, 10), 1)

    def settle_tanks(self):
        for t in self.tanks:
            t.y = self.top[int(t.x)]

    @property
    def cur(self):
        return self.tanks[self.turn]

    # ------------------------------------------------------------ physics
    def fire(self):
        t = self.cur
        a = math.radians(t.ang)
        self.proj.append({
            "x": t.x + math.cos(a) * 18, "y": t.y - 10 - math.sin(a) * 18,
            "vx": math.cos(a) * t.pow * K, "vy": -math.sin(a) * t.pow * K,
            "own": self.turn, "age": 0})
        self.state, self.timer = "fly", 0

    def step(self, p):
        p["vx"] += self.wind * 0.002
        p["vy"] += G
        p["x"] += p["vx"]
        p["y"] += p["vy"]
        p["age"] += 1

    def explode(self, x, y):
        r = BLAST_R
        self.fx.append({"x": x, "y": y, "r": r, "t": 0.0, "dirt": False})
        for cx in range(max(0, int(x - r)), min(W - 1, int(x + r)) + 1):
            dy = math.sqrt(max(0, r * r - (cx - x) ** 2))
            if y - dy <= self.top[cx] <= y + dy:
                self.top[cx] = min(float(H), y + dy)
        self.settle_tanks()

    def update_fly(self):
        for _ in range(2):
            for p in self.proj:
                if p.get("dead"):
                    continue
                self.step(p)
                self.trail.append([p["x"], p["y"], 40])
                if p["x"] < -30 or p["x"] > W + 30 or p["y"] > H + 30:
                    p["dead"] = True
                    continue
                hit = 0 <= p["x"] < W and p["y"] >= self.top[int(p["x"])]
                if not hit:
                    for i, t in enumerate(self.tanks):
                        if (i != p["own"] or p["age"] > 12) and \
                                math.hypot(p["x"] - t.x, p["y"] - (t.y - 8)) < 13:
                            hit = True
                if hit:
                    p["dead"] = True
                    self.explode(p["x"], p["y"])
        self.proj = [p for p in self.proj if not p.get("dead")]
        if not self.proj and not self.fx:
            self.timer += 1
            if self.timer > 20:
                self.end_turn()

    def end_turn(self):
        self.turn ^= 1
        self.new_wind()
        self.state = "aim"

    # ------------------------------------------------------------ input
    def handle_key(self, k):
        if k == pygame.K_ESCAPE:
            pygame.quit(); sys.exit()
        if k == pygame.K_n:
            self.new_game(); return
        if self.state == "aim":
            if k == pygame.K_SPACE:
                self.fire()

    def held_keys(self):
        if self.state != "aim":
            return
        k, t = pygame.key.get_pressed(), self.cur
        if k[pygame.K_LEFT]:  t.ang = min(180, t.ang + 0.6)
        if k[pygame.K_RIGHT]: t.ang = max(0, t.ang - 0.6)
        if k[pygame.K_UP]:    t.pow = min(100, t.pow + 0.4)
        if k[pygame.K_DOWN]:  t.pow = max(10, t.pow - 0.4)

    # ------------------------------------------------------------ update
    def update(self):
        for f in self.fx:    f["t"] += 0.05
        for p in self.trail: p[2] -= 1
        self.fx = [f for f in self.fx if f["t"] < 1]
        self.trail = [p for p in self.trail if p[2] > 0]
        self.held_keys()
        if self.state == "fly":
            self.update_fly()

    # ------------------------------------------------------------ drawing
    def draw_tank(self, t, active):
        x, y = int(t.x), int(t.y)
        pygame.draw.rect(self.screen, (34, 34, 34), (x - 15, y - 5, 30, 5))
        pygame.draw.rect(self.screen, t.color, (x - 12, y - 11, 24, 7))
        pygame.draw.circle(self.screen, t.color, (x, y - 11), 7)
        a = math.radians(t.ang)
        pygame.draw.line(self.screen, (34, 34, 34), (x, y - 13),
                         (x + math.cos(a) * 18, y - 13 - math.sin(a) * 18), 4)
        if active:
            pygame.draw.polygon(self.screen, (34, 34, 34),
                                [(x, y - 36), (x - 5, y - 44), (x + 5, y - 44)])
        pygame.draw.rect(self.screen, (70, 70, 70), (x - 18, y - 32, 36, 5))
        col = (76, 175, 80) if t.hp > 50 else (224, 168, 0) if t.hp > 25 else (211, 47, 47)
        pygame.draw.rect(self.screen, col, (x - 18, y - 32, 36 * t.hp // 100, 5))

    def draw(self):
        s = self.screen
        s.blit(self.sky, (0, 0))
        pts = [(0, H)] + [(x, self.top[x]) for x in range(W)] + [(W, H)]
        pygame.draw.polygon(s, DIRT, pts)
        pygame.draw.lines(s, GRASS, False, pts[1:-1], 4)
        for x, y, life in self.trail:
            s.fill((60, 60, 60), (x - 1, y - 1, 2, 2))
        for i, t in enumerate(self.tanks):
            if t.hp > 0:
                self.draw_tank(t, i == self.turn and self.state == "aim")
        for p in self.proj:
            pygame.draw.circle(s, (30, 30, 30), (int(p["x"]), int(p["y"])), 3)
        for f in self.fx:
            glow = pygame.Surface((f["r"] * 2 + 4,) * 2, pygame.SRCALPHA)
            c = f["r"] + 2
            a = int(255 * (1 - f["t"]))
            outer = (138, 106, 61, a) if f["dirt"] else (255, 157, 46, a)
            inner = (176, 139, 87, a) if f["dirt"] else (255, 243, 176, a)
            pygame.draw.circle(glow, outer, (c, c), int(f["r"] * (0.4 + 0.8 * f["t"])))
            pygame.draw.circle(glow, inner, (c, c), max(1, int(f["r"] * 0.5 * (1 - f["t"]))))
            s.blit(glow, (f["x"] - c, f["y"] - c))
        self.draw_hud()
        pygame.display.flip()

    def draw_hud(self):
        s, t = self.screen, self.cur
        arrow = "<<" if self.wind < 0 else ">>" if self.wind > 0 else "--"
        s.blit(self.font.render(f"Wind {arrow} {abs(self.wind):.1f}", True, (30, 30, 30)), (12, 10))
        for i, tk in enumerate(self.tanks):
            img = self.font.render(f"{tk.name}: {tk.hp}", True, tk.color)
            s.blit(img, (W - 12 - img.get_width(), 10 + i * 22))
        panel = pygame.Rect(0, H - 34, W, 34)
        pygame.draw.rect(s, (36, 38, 33), panel)
        who = t.name
        info = f"{who}   Angle {t.ang:5.1f}   Power {t.pow:5.1f}"
        s.blit(self.font.render(info, True, (235, 230, 210)), (10, H - 28))
        mode = "[N] new game"
        img = self.small.render(mode, True, (180, 175, 155))
        s.blit(img, (W - img.get_width() - 10, H - 25))

    # ------------------------------------------------------------ main
    def run(self):
        while True:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if e.type == pygame.KEYDOWN:
                    self.handle_key(e.key)
            self.update()
            self.draw()
            self.clock.tick(60)


if __name__ == "__main__":
    Game().run()
