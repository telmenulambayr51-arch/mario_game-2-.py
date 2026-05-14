"""
================================================================
  SUPER PYRIO - A Complete Mario-Inspired Pygame Platformer
  10 Levels | Boss Battle | Parallax Scrolling | Full OOP
  
  Requirements: pip install pygame
  Run: python mario_game.py
================================================================
"""

import pygame
import sys
import math
import random
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

pygame.init()
# Mono, 16-bit, 44100 Hz — make_sound buffer-тай таарна
pygame.mixer.pre_init(44100, -16, 1, 512)
pygame.mixer.init()

# ─────────────────────────────────────────────
#  CONSTANTS
# ─────────────────────────────────────────────
SCREEN_W, SCREEN_H = 960, 600
FPS = 60
TILE = 48
GRAVITY = 0.65
MAX_FALL = 18
PLAYER_SPEED = 6.7
JUMP_FORCE = -25

WHITE  = (255, 255, 255)
BLACK  = (0,   0,   0)
RED    = (220, 50,  50)
GREEN  = (50,  200, 80)
BLUE   = (70,  130, 220)
YELLOW = (255, 220, 0)
ORANGE = (255, 140, 0)
PURPLE = (150, 60,  220)
BROWN  = (139, 90,  43)
GRAY   = (120, 120, 120)
DARK   = (30,  30,  40)
CYAN   = (0,   220, 220)
PINK   = (255, 105, 180)

screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
pygame.display.set_caption("Super Pyrio")
clock = pygame.time.Clock()

# ─────────────────────────────────────────────
#  ASSET / SOUND HELPERS  (all procedural)
# ─────────────────────────────────────────────
def make_sound(freq: int, duration_ms: int, volume: float = 0.3) -> pygame.mixer.Sound:
    """
    Mono 16-bit signed PCM буфер үүсгэнэ.
    pygame.mixer нь pre_init(44100, -16, 1) горимд ажиллана.
    """
    sample_rate = 44100
    n   = int(sample_rate * duration_ms / 1000)
    buf = bytearray(n * 2)          # 1 channel × 2 byte (16-bit)
    for i in range(n):
        t     = i / sample_rate
        decay = max(0.0, 1.0 - i / n)
        val   = int(math.sin(2 * math.pi * freq * t) * volume * decay * 32767)
        val   = max(-32768, min(32767, val))
        # little-endian signed 16-bit
        buf[i * 2]     =  val & 0xFF
        buf[i * 2 + 1] = (val >> 8) & 0xFF
    return pygame.mixer.Sound(buffer=bytes(buf))

try:
    pygame.mixer.set_num_channels(16)
    SND_JUMP  = make_sound(520, 120)
    SND_COIN  = make_sound(880, 100, 0.4)
    SND_HIT   = make_sound(200, 150, 0.5)
    SND_POWER = make_sound(660, 200, 0.4)
    SND_DIE   = make_sound(150, 400, 0.5)
    SND_BOSS  = make_sound(100, 300, 0.6)
    SND_WIN   = make_sound(740, 500, 0.4)
    SOUNDS_OK = True
except Exception as _e:
    SOUNDS_OK = False
    print(f"[Дуу ачаалах алдаа — дуугүй горимд ажиллана]: {_e}")

def play(snd):
    if SOUNDS_OK:
        try:
            snd.play()
        except Exception:
            pass

# ─────────────────────────────────────────────
#  FONTS
# ─────────────────────────────────────────────
try:
    FONT_BIG   = pygame.font.SysFont("Arial Black", 64, bold=True)
    FONT_MED   = pygame.font.SysFont("Arial Black", 32, bold=True)
    FONT_SM    = pygame.font.SysFont("Arial",        22, bold=True)
    FONT_TINY  = pygame.font.SysFont("Arial",        16)
except:
    FONT_BIG   = pygame.font.Font(None, 80)
    FONT_MED   = pygame.font.Font(None, 40)
    FONT_SM    = pygame.font.Font(None, 28)
    FONT_TINY  = pygame.font.Font(None, 20)

def draw_text(surf, text, font, color, x, y, center=False, shadow=True):
    if shadow:
        s = font.render(text, True, BLACK)
        sr = s.get_rect()
        if center: sr.center = (x+2, y+2)
        else:      sr.topleft = (x+2, y+2)
        surf.blit(s, sr)
    img = font.render(text, True, color)
    r = img.get_rect()
    if center: r.center = (x, y)
    else:      r.topleft = (x, y)
    surf.blit(img, r)

# ─────────────────────────────────────────────
#  SPRITE DRAWING HELPERS
# ─────────────────────────────────────────────
def draw_player(surf, x, y, w, h, facing, frame, big, fire_mode, dead=False):
    """Draw procedural player character."""
    if dead:
        # Spin animation
        pygame.draw.ellipse(surf, RED, (x+4, y+h//3, w-8, h//2))
        pygame.draw.circle(surf, (255,200,150), (x+w//2, y+8), 10)
        return

    body_col = (255, 80, 80) if fire_mode else RED
    hat_col  = RED if not fire_mode else ORANGE
    skin     = (255, 200, 150)
    pants    = BLUE if not fire_mode else PURPLE
    shoe     = BROWN

    bh = h if big else h
    # Shoes
    pygame.draw.rect(surf, shoe,  (x+2,   y+bh-10, w//2-2, 10))
    pygame.draw.rect(surf, shoe,  (x+w//2, y+bh-10, w//2-2, 10))
    # Legs
    leg_offset = int(math.sin(frame * 0.35) * 4) if frame > 0 else 0
    pygame.draw.rect(surf, pants, (x+4,   y+bh-22+leg_offset,  w//2-4, 14))
    pygame.draw.rect(surf, pants, (x+w//2, y+bh-22-leg_offset, w//2-4, 14))
    # Body
    pygame.draw.rect(surf, body_col, (x+2, y+bh//2, w-4, bh//2-14))
    # Arms
    arm_swing = int(math.sin(frame * 0.35) * 5)
    pygame.draw.rect(surf, skin, (x-4,  y+bh//2+arm_swing,  8, h//4))
    pygame.draw.rect(surf, skin, (x+w-4, y+bh//2-arm_swing, 8, h//4))
    # Head
    pygame.draw.ellipse(surf, skin, (x+4, y+2, w-8, bh//2-4))
    # Hat
    pygame.draw.rect(surf, hat_col, (x+2, y,   w-4, bh//4))
    pygame.draw.rect(surf, hat_col, (x-2, y+bh//4-2, w+4, 6))
    # Eyes
    ex = x+w//2 - (4 if facing>0 else -2)
    pygame.draw.circle(surf, BLACK, (ex, y+bh//4+4), 3)
    # Mustache
    pygame.draw.rect(surf, BROWN, (x+w//2-8, y+bh//3+2, 16, 4))

def draw_goomba(surf, x, y, w, h, frame, dead=False):
    if dead:
        pygame.draw.ellipse(surf, BROWN, (x+2, y+h-14, w-4, 12))
        return
    col = BROWN
    pygame.draw.ellipse(surf, col, (x+2, y+4, w-4, h-8))
    # feet
    fo = int(math.sin(frame * 0.4) * 4)
    pygame.draw.ellipse(surf, DARK, (x+2,   y+h-12+fo, 14, 10))
    pygame.draw.ellipse(surf, DARK, (x+w-16, y+h-12-fo, 14, 10))
    # eyes
    pygame.draw.circle(surf, WHITE, (x+w//2-6, y+h//2-2), 5)
    pygame.draw.circle(surf, WHITE, (x+w//2+6, y+h//2-2), 5)
    pygame.draw.circle(surf, BLACK, (x+w//2-5, y+h//2-1), 3)
    pygame.draw.circle(surf, BLACK, (x+w//2+7, y+h//2-1), 3)
    # eyebrows (angry)
    pygame.draw.line(surf, BLACK, (x+w//2-10, y+h//2-8), (x+w//2-2, y+h//2-6), 2)
    pygame.draw.line(surf, BLACK, (x+w//2+2,  y+h//2-6), (x+w//2+10, y+h//2-8), 2)

def draw_koopa(surf, x, y, w, h, frame, shell=False):
    if shell:
        pygame.draw.ellipse(surf, GREEN, (x+2, y+h//2, w-4, h//2+4))
        pygame.draw.ellipse(surf, (200,255,200), (x+8, y+h//2+4, w-16, h//3))
        return
    # shell
    pygame.draw.ellipse(surf, GREEN, (x+2, y+6, w-4, h-12))
    pygame.draw.ellipse(surf, (180,240,180), (x+8, y+14, w-16, h//2-8))
    # head
    pygame.draw.circle(surf, (200,255,180), (x+w//2, y+8), 12)
    pygame.draw.circle(surf, BLACK, (x+w//2+4, y+6), 3)
    # feet
    fo = int(math.sin(frame * 0.4) * 3)
    pygame.draw.ellipse(surf, (180,140,60), (x+4,   y+h-12+fo, 12, 10))
    pygame.draw.ellipse(surf, (180,140,60), (x+w-16, y+h-12-fo, 12, 10))

def draw_boss(surf, x, y, w, h, frame, hp, max_hp):
    # Big dragon-like boss
    t = frame * 0.05
    bob = int(math.sin(t) * 6)
    # Body
    pygame.draw.ellipse(surf, (180, 20, 20), (x+10, y+30+bob, w-20, h-40))
    # Head
    pygame.draw.ellipse(surf, (200, 30, 30), (x+w//2-30, y+bob, 60, 50))
    # Eyes
    pygame.draw.circle(surf, YELLOW, (x+w//2-10, y+15+bob), 8)
    pygame.draw.circle(surf, YELLOW, (x+w//2+10, y+15+bob), 8)
    pygame.draw.circle(surf, BLACK,  (x+w//2-9,  y+16+bob), 4)
    pygame.draw.circle(surf, BLACK,  (x+w//2+11, y+16+bob), 4)
    # Horns
    pygame.draw.polygon(surf, DARK, [(x+w//2-22,y+bob),(x+w//2-30,y-20+bob),(x+w//2-10,y+5+bob)])
    pygame.draw.polygon(surf, DARK, [(x+w//2+22,y+bob),(x+w//2+30,y-20+bob),(x+w//2+10,y+5+bob)])
    # Wings
    wf = int(math.sin(t*2)*20)
    pygame.draw.polygon(surf, (140,10,10), [
        (x+10,y+50+bob),(x-40,y+20+bob+wf),(x-10,y+80+bob)])
    pygame.draw.polygon(surf, (140,10,10), [
        (x+w-10,y+50+bob),(x+w+40,y+20+bob+wf),(x+w+10,y+80+bob)])
    # Tail
    pygame.draw.arc(surf, (160,20,20), (x+w-30,y+60+bob,80,60), 0, math.pi, 8)
    # Claws
    pygame.draw.rect(surf, DARK, (x+20, y+h-30+bob, 20, 14))
    pygame.draw.rect(surf, DARK, (x+w-40, y+h-30+bob, 20, 14))
    # HP Bar
    bar_w = w
    pygame.draw.rect(surf, DARK,  (x, y-28, bar_w, 14), border_radius=4)
    fill = int(bar_w * hp / max_hp)
    hp_col = GREEN if hp > max_hp*0.5 else (YELLOW if hp > max_hp*0.25 else RED)
    pygame.draw.rect(surf, hp_col, (x, y-28, fill, 14), border_radius=4)
    draw_text(surf, f"BOSS HP: {hp}/{max_hp}", FONT_TINY, WHITE, x+bar_w//2, y-26, center=True, shadow=False)

def draw_coin(surf, x, y, r, frame):
    wobble = abs(math.sin(frame * 0.08))
    w = int(r * wobble * 2) + 2
    if w > 2:
        pygame.draw.ellipse(surf, YELLOW,  (x - w//2, y - r, w, r*2))
        pygame.draw.ellipse(surf, (200,180,0), (x-w//2+2, y-r+2, max(1,w-4), r*2-4))

def draw_mushroom(surf, x, y, w, h):
    pygame.draw.rect(surf,  (200,200,200), (x+w//4, y+h//2, w//2, h//2))
    pygame.draw.ellipse(surf, RED, (x, y, w, h*2//3))
    pygame.draw.circle(surf, WHITE, (x+w//3, y+h//4), 5)
    pygame.draw.circle(surf, WHITE, (x+2*w//3, y+h//5), 4)

def draw_fire_flower(surf, x, y, w, h, frame):
    # Stem
    pygame.draw.rect(surf, GREEN, (x+w//2-3, y+h//2, 6, h//2))
    # Petals
    for i in range(5):
        angle = i * (2*math.pi/5) + frame*0.05
        px = x + w//2 + int(math.cos(angle)*10)
        py = y + h//3 + int(math.sin(angle)*10)
        pygame.draw.circle(surf, ORANGE, (px, py), 6)
    pygame.draw.circle(surf, RED, (x+w//2, y+h//3), 7)

def draw_fireball(surf, x, y, r, frame):
    pygame.draw.circle(surf, ORANGE, (x,y), r)
    pygame.draw.circle(surf, YELLOW, (x,y), r-2)
    for i in range(4):
        a = i*(math.pi/2)+frame*0.2
        pygame.draw.circle(surf, RED, (x+int(math.cos(a)*r), y+int(math.sin(a)*r)), 3)

# ─────────────────────────────────────────────
#  CAMERA
# ─────────────────────────────────────────────
class Camera:
    def __init__(self, level_w: int, level_h: int):
        self.x = 0.0
        self.y = 0.0
        self.lw = level_w
        self.lh = level_h

    def update(self, target_rect: pygame.Rect):
        tx = target_rect.centerx - SCREEN_W // 2
        ty = target_rect.centery - SCREEN_H // 2
        self.x += (tx - self.x) * 0.1
        self.y += (ty - self.y) * 0.1
        self.x = max(0, min(self.x, self.lw - SCREEN_W))
        self.y = max(0, min(self.y, self.lh - SCREEN_H))

    def apply(self, rect: pygame.Rect) -> pygame.Rect:
        return pygame.Rect(rect.x - int(self.x), rect.y - int(self.y), rect.w, rect.h)

    def world_x(self, sx): return sx + int(self.x)
    def world_y(self, sy): return sy + int(self.y)

# ─────────────────────────────────────────────
#  GAME OBJECTS
# ─────────────────────────────────────────────
class Tile:
    def __init__(self, x, y, w=TILE, h=TILE, color=BROWN, typ="solid"):
        self.rect  = pygame.Rect(x, y, w, h)
        self.color = color
        self.typ   = typ  # solid | platform | spike | lava

    def draw(self, surf, cam: Camera):
        r = cam.apply(self.rect)
        if r.right < 0 or r.left > SCREEN_W: return
        if self.typ == "spike":
            pts = [(r.left,r.bottom),(r.centerx,r.top),(r.right,r.bottom)]
            pygame.draw.polygon(surf, GRAY, pts)
        elif self.typ == "lava":
            pygame.draw.rect(surf, (255,80,0), r)
            pygame.draw.rect(surf, (255,160,0), (r.x, r.y, r.w, 6))
        else:
            pygame.draw.rect(surf, self.color, r)
            pygame.draw.rect(surf, (max(0,self.color[0]-40),
                                    max(0,self.color[1]-40),
                                    max(0,self.color[2]-40)), r, 2)
            # Highlight
            pygame.draw.line(surf, (min(255,self.color[0]+60),
                                    min(255,self.color[1]+60),
                                    min(255,self.color[2]+60)),
                             r.topleft, r.topright, 2)


class MovingPlatform(Tile):
    def __init__(self, x, y, w, h, color, axis, speed, rng):
        super().__init__(x, y, w, h, color, "solid")
        self.origin = pygame.Vector2(x, y)
        self.axis   = axis   # 'x' or 'y'
        self.speed  = speed
        self.rng    = rng
        self.t      = 0.0

    def update(self):
        self.t += self.speed * 0.016
        offset = math.sin(self.t) * self.rng
        if self.axis == 'x':
            self.rect.x = int(self.origin.x + offset)
        else:
            self.rect.y = int(self.origin.y + offset)


class Collectible:
    KIND_COIN   = "coin"
    KIND_MUSH   = "mushroom"
    KIND_FIRE   = "fire_flower"

    def __init__(self, x, y, kind=KIND_COIN):
        self.rect    = pygame.Rect(x, y, 32, 32)
        self.kind    = kind
        self.alive   = True
        self.frame   = random.randint(0, 60)
        self.bob_t   = random.uniform(0, math.pi*2)

    def update(self):
        self.frame  += 1
        self.bob_t  += 0.05

    def draw(self, surf, cam: Camera):
        if not self.alive: return
        r = cam.apply(self.rect)
        bob = int(math.sin(self.bob_t) * 4)
        if self.kind == self.KIND_COIN:
            draw_coin(surf, r.centerx, r.centery + bob, 14, self.frame)
        elif self.kind == self.KIND_MUSH:
            draw_mushroom(surf, r.x, r.y+bob, r.w, r.h)
        else:
            draw_fire_flower(surf, r.x, r.y+bob, r.w, r.h, self.frame)


class Projectile:
    def __init__(self, x, y, vx, vy, color=ORANGE, owner="player"):
        self.rect  = pygame.Rect(x, y, 14, 14)
        self.vx    = vx
        self.vy    = vy
        self.color = color
        self.owner = owner
        self.alive = True
        self.frame = 0

    def update(self, tiles):
        self.frame += 1
        self.vy    += GRAVITY * 0.3
        self.rect.x += int(self.vx)
        self.rect.y += int(self.vy)
        for t in tiles:
            if t.typ == "solid" and self.rect.colliderect(t.rect):
                self.alive = False
        if self.rect.y > 3000 or self.rect.x < -200 or self.rect.x > 20000:
            self.alive = False

    def draw(self, surf, cam: Camera):
        if not self.alive: return
        r = cam.apply(self.rect)
        draw_fireball(surf, r.centerx, r.centery, 7, self.frame)


class Enemy:
    def __init__(self, x, y, kind="goomba"):
        sz = TILE if kind != "koopa" else TILE
        self.rect    = pygame.Rect(x, y, sz-4, sz)
        self.kind    = kind
        self.vx      = -1.5
        self.vy      = 0.0
        self.alive   = True
        self.dead    = False
        self.shell   = False     # koopa-specific
        self.frame   = 0
        self.dead_t  = 0
        self.on_ground = False
        self.jump_t  = 0

    def update(self, tiles, player_rect):
        if not self.alive: return
        if self.dead:
            self.dead_t += 1
            if self.dead_t > 45: self.alive = False
            return

        self.frame += 1

        # Jumping enemy logic
        if self.kind == "jumper":
            self.jump_t += 1
            if self.on_ground and self.jump_t > 80:
                self.vy = -12
                self.jump_t = 0

        # Shell sliding
        if self.shell:
            self.vx = -8 if self.vx < 0 else 8

        self.vy += GRAVITY
        self.vy  = min(self.vy, MAX_FALL)

        # Move X
        self.rect.x += int(self.vx)
        self.on_ground = False
        for t in tiles:
            if t.typ not in ("solid","platform"): continue
            if self.rect.colliderect(t.rect):
                if self.vx > 0: self.rect.right = t.rect.left; self.vx *= -1
                elif self.vx < 0: self.rect.left = t.rect.right; self.vx *= -1

        # Move Y
        self.rect.y += int(self.vy)
        for t in tiles:
            if t.typ not in ("solid","platform"): continue
            if self.rect.colliderect(t.rect):
                if self.vy > 0:
                    self.rect.bottom = t.rect.top
                    self.vy = 0
                    self.on_ground = True
                elif self.vy < 0:
                    self.rect.top = t.rect.bottom
                    self.vy = 0

        # Fall off world
        if self.rect.y > 3000: self.alive = False

    def stomp(self):
        if self.kind == "koopa" and not self.shell:
            self.shell = True
            self.vx = 0
            self.dead = False
        else:
            self.dead = True
            play(SND_HIT)

    def draw(self, surf, cam: Camera):
        if not self.alive: return
        r = cam.apply(self.rect)
        if r.right < 0 or r.left > SCREEN_W: return
        if self.kind == "goomba" or self.kind == "jumper":
            draw_goomba(surf, r.x, r.y, r.w, r.h, self.frame, self.dead)
        elif self.kind == "koopa":
            draw_koopa(surf, r.x, r.y, r.w, r.h, self.frame, self.shell)


class Boss:
    MAX_HP = 12

    def __init__(self, x, y):
        self.rect    = pygame.Rect(x, y, 120, 140)
        self.hp      = self.MAX_HP
        self.alive   = True
        self.vx      = 2.0
        self.vy      = 0.0
        self.frame   = 0
        self.phase   = 1
        self.shoot_t = 0
        self.jump_t  = 200
        self.on_ground = False
        self.hit_t   = 0

    def update(self, tiles, projectiles):
        if not self.alive: return
        self.frame  += 1
        self.shoot_t += 1
        self.jump_t  += 1
        self.hit_t   = max(0, self.hit_t-1)

        # Phase changes
        if self.hp <= self.MAX_HP // 2: self.phase = 2
        if self.hp <= self.MAX_HP // 4: self.phase = 3

        speed_mult = 1 + (self.phase-1)*0.5

        # Move X
        self.rect.x += int(self.vx * speed_mult)
        self.on_ground = False
        for t in tiles:
            if self.rect.colliderect(t.rect) and t.typ == "solid":
                if self.vx > 0: self.rect.right = t.rect.left; self.vx *= -1
                elif self.vx < 0: self.rect.left = t.rect.right; self.vx *= -1

        # Gravity
        self.vy += GRAVITY
        self.vy  = min(self.vy, MAX_FALL)
        self.rect.y += int(self.vy)
        for t in tiles:
            if self.rect.colliderect(t.rect) and t.typ == "solid":
                if self.vy > 0:
                    self.rect.bottom = t.rect.top
                    self.vy = 0
                    self.on_ground = True

        # Jump
        jump_interval = 180 // self.phase
        if self.on_ground and self.jump_t > jump_interval:
            self.vy = -14
            self.jump_t = 0

        # Shoot
        shoot_interval = 120 // self.phase
        if self.shoot_t > shoot_interval:
            self.shoot_t = 0
            play(SND_BOSS)
            cx = self.rect.centerx
            cy = self.rect.centery
            for angle_deg in [-20, 0, 20] if self.phase >= 2 else [0]:
                a = math.radians(angle_deg)
                vx = -6 * math.cos(a)
                vy = -2 + math.sin(a)*3
                projectiles.append(Projectile(cx, cy, vx, vy, color=ORANGE, owner="boss"))

    def take_hit(self):
        self.hp     -= 1
        self.hit_t   = 15
        play(SND_BOSS)
        if self.hp <= 0:
            self.alive = False

    def draw(self, surf, cam: Camera):
        if not self.alive: return
        r = cam.apply(self.rect)
        # Flash red when hit
        if self.hit_t > 0 and self.hit_t % 4 < 2:
            pygame.draw.rect(surf, WHITE, (r.x-4, r.y-4, r.w+8, r.h+8))
        draw_boss(surf, r.x, r.y, r.w, r.h, self.frame, self.hp, self.MAX_HP)


class Player:
    def __init__(self, x, y):
        self.reset(x, y)

    def reset(self, x, y):
        self.rect       = pygame.Rect(x, y, 36, 48)
        self.vx         = 0.0
        self.vy         = 0.0
        self.on_ground  = False
        self.facing     = 1
        self.frame      = 0
        self.alive      = True
        self.dead_t     = 0
        self.big        = False
        self.fire_mode  = False
        self.coins      = 0
        self.lives      = 3
        self.invincible = 0
        self.jump_buf   = 0   # coyote / buffer jump
        self.coyote     = 0

    def update(self, keys, tiles, enemies, collectibles, projectiles, boss=None):
        if not self.alive:
            self.dead_t += 1
            self.vy += 0.5
            self.rect.y += int(self.vy)
            return

        self.frame     += 1
        self.invincible = max(0, self.invincible-1)
        self.jump_buf   = max(0, self.jump_buf-1)
        self.coyote     = max(0, self.coyote-1)

        # Input
        left  = keys[pygame.K_LEFT]  or keys[pygame.K_a]
        right = keys[pygame.K_RIGHT] or keys[pygame.K_d]
        jump  = keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w]
        fire  = keys[pygame.K_z]     or keys[pygame.K_LSHIFT]

        # Horizontal
        accel = 0.8 if self.on_ground else 0.4
        if left:
            self.vx = max(self.vx - accel, -PLAYER_SPEED)
            self.facing = -1
        elif right:
            self.vx = min(self.vx + accel, PLAYER_SPEED)
            self.facing = 1
        else:
            self.vx *= 0.78 if self.on_ground else 0.94

        # Jump (with coyote time & buffer)
        if jump:
            self.jump_buf = 8
        if self.jump_buf > 0 and (self.on_ground or self.coyote > 0):
            self.vy      = JUMP_FORCE
            self.on_ground = False
            self.coyote  = 0
            self.jump_buf = 0
            play(SND_JUMP)

        # Variable jump height
        if not jump and self.vy < -5:
            self.vy += 0.8

        # Gravity
        self.vy += GRAVITY
        self.vy  = min(self.vy, MAX_FALL)

        # Move X
        self.rect.x += int(self.vx)
        for t in tiles:
            if t.typ in ("solid","platform") and self.rect.colliderect(t.rect):
                if self.vx > 0: self.rect.right = t.rect.left
                elif self.vx < 0: self.rect.left = t.rect.right
                self.vx = 0

        # Move Y — step one pixel at a time so we never tunnel through thin tiles
        prev_on        = self.on_ground
        self.on_ground = False

        # Record player bottom BEFORE this frame's movement (used for platform check)
        bottom_before  = self.rect.bottom

        steps      = max(1, int(abs(self.vy)))
        step_sign  = 1 if self.vy >= 0 else -1
        remaining  = abs(self.vy)

        while remaining > 0 and not self.on_ground:
            step       = min(1.0, remaining)
            remaining -= step
            self.rect.y += int(step) * step_sign

            for t in tiles:
                if t.typ == "solid":
                    if self.rect.colliderect(t.rect):
                        if step_sign > 0:              # falling → land on top
                            self.rect.bottom = t.rect.top
                            self.vy          = 0
                            self.on_ground   = True
                        else:                          # rising → hit ceiling
                            self.rect.top    = t.rect.bottom
                            self.vy          = 0
                        break

                elif t.typ == "platform":
                    # Land only when approaching from above:
                    # player's bottom was at or above the platform top before moving
                    if (step_sign > 0
                            and self.rect.colliderect(t.rect)
                            and bottom_before <= t.rect.top + 2):
                        self.rect.bottom = t.rect.top
                        self.vy          = 0
                        self.on_ground   = True
                        break

                elif t.typ in ("spike", "lava"):
                    if self.rect.colliderect(t.rect):
                        self.die()
                        break

        # Coyote time: let the player jump briefly after walking off an edge
        if prev_on and not self.on_ground:
            self.coyote = 8

        # Enemy collisions
        if self.invincible == 0:
            for e in enemies:
                if not e.alive or e.dead: continue
                if not self.rect.colliderect(e.rect): continue
                # Stomp
                stomp_speed = 2
                if self.vy > stomp_speed and self.rect.bottom <= e.rect.centery + 16:
                    e.stomp()
                    self.vy = -8
                else:
                    self.take_damage()

        # Boss collision
        if boss and boss.alive and self.invincible == 0:
            if self.rect.colliderect(boss.rect):
                if self.vy > 2 and self.rect.bottom <= boss.rect.centery + 24:
                    boss.take_hit()
                    self.vy = -10
                else:
                    self.take_damage()

        # Collectibles
        for c in collectibles:
            if c.alive and self.rect.colliderect(c.rect):
                c.alive = False
                if c.kind == Collectible.KIND_COIN:
                    self.coins += 1
                    play(SND_COIN)
                elif c.kind == Collectible.KIND_MUSH:
                    self.big = True
                    play(SND_POWER)
                elif c.kind == Collectible.KIND_FIRE:
                    self.fire_mode = True
                    self.big = True
                    play(SND_POWER)

        # Player projectiles (boss hit)
        if boss and boss.alive:
            for p in projectiles:
                if p.owner == "player" and p.alive and p.rect.colliderect(boss.rect):
                    boss.take_hit()
                    p.alive = False

        # Boss projectile hits player
        if self.invincible == 0:
            for p in projectiles:
                if p.owner == "boss" and p.alive and self.rect.colliderect(p.rect):
                    p.alive = False
                    self.take_damage()

        # Fall off world
        if self.rect.y > 3000:
            self.die()

    def take_damage(self):
        if self.invincible > 0: return
        if self.fire_mode:
            self.fire_mode = False
            self.invincible = 80
        elif self.big:
            self.big = False
            self.invincible = 80
        else:
            self.die()

    def die(self):
        if self.invincible > 0: return
        self.alive  = False
        self.vy     = -14
        self.lives -= 1
        play(SND_DIE)

    def shoot_fireball(self, projectiles):
        if not self.fire_mode: return
        vx = 10 * self.facing
        cx = self.rect.right if self.facing > 0 else self.rect.left
        projectiles.append(Projectile(cx, self.rect.centery, vx, -2, owner="player"))

    def draw(self, surf, cam: Camera):
        r = cam.apply(self.rect)
        if self.invincible > 0 and self.invincible % 4 < 2: return  # blink
        h = r.h
        if not self.big: h = int(r.h * 0.75)
        draw_player(surf, r.x, r.y+(r.h-h), r.w, h,
                    self.facing, self.frame if abs(self.vx)>0.5 else 0,
                    self.big, self.fire_mode,
                    dead=not self.alive)

# ─────────────────────────────────────────────
#  LEVEL DATA
# ─────────────────────────────────────────────
def _build_level(data: dict) -> dict:
    """Expand a compact level description into game objects."""
    TW = TILE
    tiles        = []
    enemies      = []
    collectibles = []
    moving_plats = []

    # Ground
    for seg in data.get("ground", []):
        x0, x1, y, col = seg
        for xi in range(x0, x1, TW):
            t = Tile(xi, y, TW, TW, col)
            tiles.append(t)

    # Platforms (static)
    # Entry formats accepted:
    #   (x, y, w, h)                    → col=BROWN,  typ="solid"
    #   (x, y, w, h, col)               → typ="solid"
    #   (x, y, w, h, col, typ)          → uses given typ  ← this was broken before
    for p in data.get("platforms", []):
        if   len(p) == 6: x, y, w, h, col, typ = p
        elif len(p) == 5: x, y, w, h, col = p;       typ = "solid"
        else:             x, y, w, h      = p[:4];   col = BROWN; typ = "solid"
        t = Tile(x, y, w, h, col, typ)
        tiles.append(t)

    # Moving platforms
    for mp in data.get("moving", []):
        x, y, w, h, col, axis, spd, rng = mp
        m = MovingPlatform(x, y, w, h, col, axis, spd, rng)
        moving_plats.append(m)

    # Enemies
    for e in data.get("enemies", []):
        x, y, kind = e
        enemies.append(Enemy(x, y, kind))

    # Collectibles
    for c in data.get("coins", []):
        x, y = c
        collectibles.append(Collectible(x, y, Collectible.KIND_COIN))
    for m in data.get("mushrooms", []):
        x, y = m
        collectibles.append(Collectible(x, y, Collectible.KIND_MUSH))
    for f in data.get("fire_flowers", []):
        x, y = f
        collectibles.append(Collectible(x, y, Collectible.KIND_FIRE))

    return {
        "tiles":        tiles,
        "enemies":      enemies,
        "collectibles": collectibles,
        "moving":       moving_plats,
        "player_start": data["player_start"],
        "goal":         pygame.Rect(*data["goal"]),
        "level_w":      data["level_w"],
        "level_h":      data["level_h"],
        "bg_theme":     data.get("bg_theme","sky"),
        "title":        data.get("title","Level"),
    }


def make_levels() -> list:
    GH  = SCREEN_H - TILE         # Ground height (y coord)
    GH2 = SCREEN_H - TILE*2
    TW  = TILE
    LW  = SCREEN_W * 6

    levels = []

    # ── LEVEL 1 – Green Hills ──────────────────────────────
    L1 = {
        "title": "Level 1 – Green Hills",
        "bg_theme": "sky",
        "player_start": (80, GH - 96),
        "goal": (LW-120, GH-TW*3, TW, TW*3),
        "level_w": LW, "level_h": SCREEN_H*2,
        "ground": [
            (0, LW, GH, BROWN),
        ],
        "platforms": [
            (300,GH-TW*2,  TW*2,TW, (100,180,60)),
            (500,GH-TW*3,  TW*2,TW, (100,180,60)),
            (750,GH-TW*2,  TW*2,TW, (100,180,60)),
            (1000,GH-TW*3, TW*2,TW, (100,180,60)),
        ],
        "enemies": [
            (600, GH-TW, "goomba"),
            (900, GH-TW, "goomba"),
            (1200,GH-TW, "goomba"),
        ],
        "coins":  [(x, GH-TW*3) for x in range(200, 1500, 120)],
        "mushrooms": [(400, GH-TW*3)],
    }
    levels.append(_build_level(L1))

    # ── LEVEL 2 – Rolling Meadows ──────────────────────────
    L2 = {
        "title": "Level 2 – Rolling Meadows",
        "bg_theme": "sky",
        "player_start": (80, GH - 96),
        "goal": (LW-120, GH-TW*3, TW, TW*3),
        "level_w": LW, "level_h": SCREEN_H*2,
        "ground": [(0, LW, GH, BROWN)],
        "platforms": [
            (400, GH-TW*2, TW*3, TW, (80,160,50)),
            (700, GH-TW*4, TW*2, TW, (80,160,50)),
            (950, GH-TW*2, TW*3, TW, (80,160,50)),
            (1250,GH-TW*4, TW*2, TW, (80,160,50)),
            (1500,GH-TW*3, TW*4, TW, (80,160,50)),
            (1900,GH-TW*5, TW*2, TW, (80,160,50)),
        ],
        "enemies": [
            (600, GH-TW,   "goomba"),
            (1000,GH-TW,   "koopa"),
            (1400,GH-TW,   "goomba"),
            (1800,GH-TW,   "goomba"),
            (2100,GH-TW,   "koopa"),
        ],
        "coins":  [(x, GH-TW*3) for x in range(300, 2400, 110)],
        "mushrooms": [(800, GH-TW*5)],
        "fire_flowers": [(1600, GH-TW*4)],
    }
    levels.append(_build_level(L2))

    # ── LEVEL 3 – Cloudy Peaks ────────────────────────────
    L3 = {
        "title": "Level 3 – Cloudy Peaks",
        "bg_theme": "sky",
        "player_start": (80, GH - 96),
        "goal": (LW-120, GH-TW*6, TW, TW*6),
        "level_w": LW, "level_h": SCREEN_H*2,
        "ground": [(0, 400, GH, BROWN),(2800, LW, GH, BROWN)],
        "platforms": [
            (400, GH-TW*3, TW*3, TW, (160,200,255)),
            (650, GH-TW*5, TW*2, TW, (160,200,255)),
            (850, GH-TW*3, TW*3, TW, (160,200,255)),
            (1100,GH-TW*6, TW*2, TW, (160,200,255)),
            (1350,GH-TW*4, TW*3, TW, (160,200,255)),
            (1650,GH-TW*7, TW*2, TW, (160,200,255)),
            (1900,GH-TW*5, TW*4, TW, (160,200,255)),
            (2300,GH-TW*3, TW*3, TW, (160,200,255)),
            (2600,GH-TW*5, TW*3, TW, (160,200,255)),
        ],
        "enemies": [
            (700, GH-TW*6, "goomba"),
            (1000,GH-TW*7, "jumper"),
            (1400,GH-TW*5, "koopa"),
            (1700,GH-TW*8, "goomba"),
            (2000,GH-TW*6, "jumper"),
            (2400,GH-TW*4, "goomba"),
        ],
        "coins":  [(x, GH-TW*8) for x in range(400, 2800, 150)],
        "mushrooms": [(1200,GH-TW*7)],
        "fire_flowers": [(2000, GH-TW*6)],
    }
    levels.append(_build_level(L3))

    # ── LEVEL 4 – Underground Cave ────────────────────────
    L4 = {
        "title": "Level 4 – Underground Cave",
        "bg_theme": "cave",
        "player_start": (80, GH - 96),
        "goal": (LW-120, GH-TW*3, TW, TW*3),
        "level_w": LW, "level_h": SCREEN_H*2,
        "ground": [(0, LW, GH, GRAY),(0,LW,0,GRAY)],
        "platforms": [
            (300, GH-TW*3, TW*2, TW, GRAY),
            (500, GH-TW*5, TW*3, TW, GRAY),
            (800, GH-TW*3, TW*2, TW, GRAY),
            (1100,GH-TW*6, TW*2, TW, GRAY),
            (1400,GH-TW*4, TW*3, TW, GRAY),
            (1700,GH-TW*6, TW*2, TW, GRAY),
            (2000,GH-TW*3, TW*4, TW, GRAY),
            (2400,GH-TW*5, TW*2, TW, GRAY),
            (2700,GH-TW*4, TW*3, TW, GRAY),
        ],
        "moving": [
            (600, GH-TW*4, TW*2, TW//2, (80,200,80), 'x', 1.5, 80),
            (1250,GH-TW*5, TW*2, TW//2, (80,200,80), 'y', 1.2, 60),
            (1900,GH-TW*4, TW*2, TW//2, (80,200,80), 'x', 2.0, 100),
        ],
        "enemies": [
            (500, GH-TW,   "goomba"),
            (900, GH-TW,   "koopa"),
            (1200,GH-TW,   "jumper"),
            (1500,GH-TW,   "goomba"),
            (1800,GH-TW,   "koopa"),
            (2200,GH-TW,   "jumper"),
            (2600,GH-TW,   "goomba"),
        ],
        "coins":  [(x, GH-TW*4) for x in range(200, 2900, 100)],
        "mushrooms": [(700, GH-TW*6)],
        "fire_flowers": [(1600,GH-TW*5)],
    }
    levels.append(_build_level(L4))

    # ── LEVEL 5 – Forest ──────────────────────────────────
    L5 = {
        "title": "Level 5 – Haunted Forest",
        "bg_theme": "forest",
        "player_start": (80, GH - 96),
        "goal": (LW-120, GH-TW*4, TW, TW*4),
        "level_w": LW, "level_h": SCREEN_H*2,
        "ground": [(0, LW, GH, (60,100,40))],
        "platforms": [
            (300, GH-TW*3, TW*3, TW, (60,100,40)),
            (600, GH-TW*5, TW*2, TW, (60,100,40)),
            (900, GH-TW*4, TW*2, TW, (60,100,40)),
            (1150,GH-TW*6, TW*3, TW, (60,100,40)),
            (1500,GH-TW*4, TW*2, TW, (60,100,40)),
            (1800,GH-TW*7, TW*2, TW, (60,100,40)),
            (2100,GH-TW*5, TW*3, TW, (60,100,40)),
            (2500,GH-TW*4, TW*2, TW, (60,100,40)),
            (2800,GH-TW*6, TW*3, TW, (60,100,40)),
        ],
        "moving": [
            (450, GH-TW*4, TW*2, TW//2, (80,180,80), 'x', 1.8, 90),
            (1000,GH-TW*5, TW*2, TW//2, (80,180,80), 'y', 1.5, 70),
            (1650,GH-TW*6, TW*2, TW//2, (80,180,80), 'x', 2.2, 120),
            (2300,GH-TW*5, TW*2, TW//2, (80,180,80), 'y', 1.8, 80),
        ],
        "enemies": [
            (500, GH-TW,    "goomba"),
            (750, GH-TW,    "koopa"),
            (1000,GH-TW,    "jumper"),
            (1300,GH-TW,    "goomba"),
            (1600,GH-TW,    "koopa"),
            (1900,GH-TW,    "jumper"),
            (2200,GH-TW,    "goomba"),
            (2500,GH-TW,    "koopa"),
        ],
        "coins":  [(x, GH-TW*5) for x in range(200, 3000, 90)],
        "mushrooms": [(800, GH-TW*6)],
        "fire_flowers": [(1800, GH-TW*8)],
    }
    levels.append(_build_level(L5))

    # ── LEVEL 6 – Ice World ───────────────────────────────
    L6 = {
        "title": "Level 6 – Frozen Tundra",
        "bg_theme": "ice",
        "player_start": (80, GH - 96),
        "goal": (LW-120, GH-TW*3, TW, TW*3),
        "level_w": LW, "level_h": SCREEN_H*2,
        "ground": [(0, LW, GH, (180,220,255))],
        "platforms": [
            (300, GH-TW*3, TW*3, TW, (200,235,255)),
            (650, GH-TW*5, TW*2, TW, (200,235,255)),
            (950, GH-TW*3, TW*3, TW, (200,235,255)),
            (1300,GH-TW*6, TW*2, TW, (200,235,255)),
            (1600,GH-TW*4, TW*3, TW, (200,235,255)),
            (2000,GH-TW*7, TW*2, TW, (200,235,255)),
            (2350,GH-TW*5, TW*3, TW, (200,235,255)),
            (2750,GH-TW*4, TW*2, TW, (200,235,255)),
        ],
        "moving": [
            (500, GH-TW*4, TW*3, TW//2, CYAN, 'x', 2.0, 100),
            (1150,GH-TW*5, TW*2, TW//2, CYAN, 'y', 1.8, 80),
            (1800,GH-TW*6, TW*3, TW//2, CYAN, 'x', 2.5, 120),
            (2500,GH-TW*5, TW*2, TW//2, CYAN, 'y', 2.0, 100),
        ],
        "enemies": [
            (500, GH-TW,  "koopa"),
            (800, GH-TW,  "jumper"),
            (1100,GH-TW,  "goomba"),
            (1400,GH-TW,  "koopa"),
            (1700,GH-TW,  "jumper"),
            (2000,GH-TW,  "goomba"),
            (2300,GH-TW,  "koopa"),
            (2600,GH-TW,  "jumper"),
            (2900,GH-TW,  "goomba"),
        ],
        "coins":  [(x, GH-TW*5) for x in range(200, 3100, 85)],
        "mushrooms": [(700, GH-TW*6)],
        "fire_flowers": [(2000,GH-TW*8)],
    }
    levels.append(_build_level(L6))

    # ── LEVEL 7 – Desert ──────────────────────────────────
    L7 = {
        "title": "Level 7 – Scorched Desert",
        "bg_theme": "desert",
        "player_start": (80, GH - 96),
        "goal": (LW-120, GH-TW*4, TW, TW*4),
        "level_w": LW, "level_h": SCREEN_H*2,
        "ground": [(0, LW, GH, (210,180,100))],
        "platforms": [
            (350, GH-TW*3, TW*2, TW, (200,170,90)),
            (600, GH-TW*5, TW*3, TW, (200,170,90)),
            (950, GH-TW*4, TW*2, TW, (200,170,90)),
            (1200,GH-TW*6, TW*3, TW, (200,170,90)),
            (1600,GH-TW*5, TW*2, TW, (200,170,90)),
            (1900,GH-TW*3, TW*3, TW, (200,170,90)),
            (2300,GH-TW*6, TW*2, TW, (200,170,90)),
            (2700,GH-TW*4, TW*3, TW, (200,170,90)),
            # Lava pits
            (450, GH, TW*2, TW, RED, "lava"),
            (1050,GH, TW*2, TW, RED, "lava"),
            (1750,GH, TW*3, TW, RED, "lava"),
            (2500,GH, TW*2, TW, RED, "lava"),
        ],
        "moving": [
            (500, GH-TW*4, TW*2, TW//2, ORANGE, 'x', 2.5, 110),
            (1100,GH-TW*5, TW*2, TW//2, ORANGE, 'y', 2.0, 90),
            (1700,GH-TW*6, TW*2, TW//2, ORANGE, 'x', 3.0, 130),
            (2400,GH-TW*5, TW*2, TW//2, ORANGE, 'y', 2.5, 100),
        ],
        "enemies": [
            (500, GH-TW,   "jumper"),
            (800, GH-TW,   "koopa"),
            (1100,GH-TW,   "jumper"),
            (1400,GH-TW,   "goomba"),
            (1700,GH-TW,   "koopa"),
            (2000,GH-TW,   "jumper"),
            (2300,GH-TW,   "koopa"),
            (2600,GH-TW,   "goomba"),
            (2900,GH-TW,   "jumper"),
        ],
        "coins":  [(x, GH-TW*5) for x in range(200, 3100, 80)],
        "mushrooms": [(900, GH-TW*6)],
        "fire_flowers": [(2100,GH-TW*7)],
    }
    levels.append(_build_level(L7))

    # ── LEVEL 8 – High-speed Sky Rush ─────────────────────
    L8 = {
        "title": "Level 8 – Sky Rush",
        "bg_theme": "dusk",
        "player_start": (80, GH - 96),
        "goal": (LW-100, GH-TW*5, TW, TW*5),
        "level_w": LW, "level_h": SCREEN_H*2,
        "ground": [(0, 200, GH, BROWN),(3200,LW,GH,BROWN)],
        "platforms": [
            (200, GH-TW*3, TW*2, TW, (200,100,50)),
            (380, GH-TW*5, TW*2, TW, (200,100,50)),
            (560, GH-TW*3, TW*2, TW, (200,100,50)),
            (740, GH-TW*6, TW*2, TW, (200,100,50)),
            (920, GH-TW*4, TW*2, TW, (200,100,50)),
            (1100,GH-TW*7, TW*2, TW, (200,100,50)),
            (1300,GH-TW*5, TW*2, TW, (200,100,50)),
            (1500,GH-TW*3, TW*2, TW, (200,100,50)),
            (1700,GH-TW*7, TW*2, TW, (200,100,50)),
            (1950,GH-TW*5, TW*2, TW, (200,100,50)),
            (2200,GH-TW*8, TW*2, TW, (200,100,50)),
            (2450,GH-TW*6, TW*2, TW, (200,100,50)),
            (2700,GH-TW*4, TW*2, TW, (200,100,50)),
            (2950,GH-TW*7, TW*2, TW, (200,100,50)),
        ],
        "moving": [
            (300, GH-TW*4, TW*2, TW//2, YELLOW, 'x', 3.0, 80),
            (650, GH-TW*5, TW*2, TW//2, YELLOW, 'y', 2.5, 70),
            (1050,GH-TW*6, TW*2, TW//2, YELLOW, 'x', 3.5, 100),
            (1400,GH-TW*4, TW*2, TW//2, YELLOW, 'y', 3.0, 90),
            (1800,GH-TW*6, TW*2, TW//2, YELLOW, 'x', 4.0, 110),
            (2100,GH-TW*7, TW*2, TW//2, YELLOW, 'y', 3.5, 80),
            (2600,GH-TW*5, TW*2, TW//2, YELLOW, 'x', 4.5, 120),
        ],
        "enemies": [
            (400, GH-TW*4, "jumper"), (700, GH-TW*6, "koopa"),
            (1000,GH-TW*5, "jumper"), (1300,GH-TW*4, "goomba"),
            (1600,GH-TW*8, "koopa"),  (1900,GH-TW*6, "jumper"),
            (2200,GH-TW*9, "goomba"), (2500,GH-TW*7, "koopa"),
            (2800,GH-TW*5, "jumper"),
        ],
        "coins":  [(x, GH-TW*6) for x in range(200, 3200, 75)],
        "mushrooms": [(1100, GH-TW*8)],
        "fire_flowers": [(2300, GH-TW*9)],
    }
    levels.append(_build_level(L8))

    # ── LEVEL 9 – Dark Castle ─────────────────────────────
    L9 = {
        "title": "Level 9 – Dark Castle",
        "bg_theme": "castle",
        "player_start": (80, GH - 96),
        "goal": (LW-100, GH-TW*5, TW, TW*5),
        "level_w": LW, "level_h": SCREEN_H*2,
        "ground": [(0, LW, GH, (60,60,80))],
        "platforms": [
            (300, GH-TW*3, TW*4, TW, (80,80,100)),
            (650, GH-TW*6, TW*2, TW, (80,80,100)),
            (950, GH-TW*4, TW*3, TW, (80,80,100)),
            (1250,GH-TW*7, TW*2, TW, (80,80,100)),
            (1550,GH-TW*5, TW*3, TW, (80,80,100)),
            (1900,GH-TW*8, TW*2, TW, (80,80,100)),
            (2200,GH-TW*6, TW*3, TW, (80,80,100)),
            (2550,GH-TW*4, TW*3, TW, (80,80,100)),
            (2900,GH-TW*7, TW*2, TW, (80,80,100)),
            # Spikes
            (500, GH-TW, TW, TW, GRAY, "spike"),
            (800, GH-TW, TW, TW, GRAY, "spike"),
            (1100,GH-TW, TW, TW, GRAY, "spike"),
            (1400,GH-TW, TW, TW, GRAY, "spike"),
            (1700,GH-TW, TW, TW, GRAY, "spike"),
            (2000,GH-TW, TW, TW, GRAY, "spike"),
            (2300,GH-TW, TW, TW, GRAY, "spike"),
            (2600,GH-TW, TW, TW, GRAY, "spike"),
        ],
        "moving": [
            (500, GH-TW*5, TW*2, TW//2, PURPLE, 'x', 3.0, 100),
            (900, GH-TW*6, TW*2, TW//2, PURPLE, 'y', 2.5, 80),
            (1350,GH-TW*6, TW*2, TW//2, PURPLE, 'x', 4.0, 120),
            (1750,GH-TW*7, TW*2, TW//2, PURPLE, 'y', 3.5, 90),
            (2250,GH-TW*5, TW*2, TW//2, PURPLE, 'x', 4.5, 130),
            (2750,GH-TW*8, TW*2, TW//2, PURPLE, 'y', 4.0, 100),
        ],
        "enemies": [
            (400, GH-TW, "koopa"),   (700, GH-TW, "jumper"),
            (1000,GH-TW, "koopa"),   (1300,GH-TW, "jumper"),
            (1600,GH-TW, "goomba"),  (1900,GH-TW, "koopa"),
            (2200,GH-TW, "jumper"),  (2500,GH-TW, "koopa"),
            (2800,GH-TW, "jumper"),  (3000,GH-TW, "goomba"),
        ],
        "coins":  [(x, GH-TW*6) for x in range(200, 3100, 70)],
        "mushrooms": [(750, GH-TW*7)],
        "fire_flowers": [(1950, GH-TW*9)],
    }
    levels.append(_build_level(L9))

    # ── LEVEL 10 – Boss Arena ─────────────────────────────
    ARENA_W = SCREEN_W * 3
    AH = SCREEN_H - TILE
    L10 = {
        "title": "Level 10 – FINAL BOSS",
        "bg_theme": "boss",
        "player_start": (100, AH - 96),
        "goal": (ARENA_W-100, AH-TW*3, TW, TW*3),
        "level_w": ARENA_W, "level_h": SCREEN_H*2,
        "ground": [(0, ARENA_W, AH, (60,20,20))],
        "platforms": [
            (400, AH-TW*4, TW*3, TW, (100,30,30)),
            (800, AH-TW*7, TW*2, TW, (100,30,30)),
            (1200,AH-TW*4, TW*3, TW, (100,30,30)),
            (1700,AH-TW*6, TW*2, TW, (100,30,30)),
            (2100,AH-TW*4, TW*3, TW, (100,30,30)),
            # Lava pits
            (600, AH, TW*2, TW, RED, "lava"),
            (1450,AH, TW*3, TW, RED, "lava"),
        ],
        "moving": [
            (550, AH-TW*5, TW*2, TW//2, RED, 'x', 3.0, 100),
            (1100,AH-TW*5, TW*2, TW//2, RED, 'y', 2.5, 80),
        ],
        "enemies": [],
        "coins":  [(x, AH-TW*5) for x in range(200, ARENA_W-200, 200)],
        "mushrooms": [(500, AH-TW*5),(1200,AH-TW*5),(1800,AH-TW*5)],
        "fire_flowers": [(900, AH-TW*8),(1500,AH-TW*8)],
    }
    d = _build_level(L10)
    # Place boss
    d["boss"] = Boss(ARENA_W//2 - 60, AH - TW*2 - 140)
    levels.append(d)

    return levels


# ─────────────────────────────────────────────
#  PARALLAX BACKGROUND
# ─────────────────────────────────────────────
def draw_bg(surf, cam: Camera, theme: str, frame: int):
    cx = int(cam.x)
    cy = int(cam.y)

    palettes = {
        "sky":    [(135,206,235),(180,225,255),(210,240,255)],
        "cave":   [(20,15,30),(40,30,50),(60,45,70)],
        "forest": [(20,40,20),(30,60,30),(50,90,40)],
        "ice":    [(200,230,255),(220,240,255),(240,250,255)],
        "desert": [(255,200,100),(255,220,140),(255,240,180)],
        "dusk":   [(60,20,60),(100,50,100),(180,100,150)],
        "castle": [(15,15,25),(30,25,45),(50,40,70)],
        "boss":   [(30,0,0),(60,10,10),(100,20,20)],
    }
    cols = palettes.get(theme, palettes["sky"])

    # Sky gradient
    for i, col in enumerate(cols):
        y0 = i * SCREEN_H // len(cols)
        y1 = (i+1) * SCREEN_H // len(cols)
        pygame.draw.rect(surf, col, (0, y0, SCREEN_W, y1-y0))

    # Stars for dark themes
    if theme in ("cave","castle","boss","dusk"):
        rng = random.Random(42)
        for _ in range(80):
            sx = (rng.randint(0, 3000) - cx//8) % SCREEN_W
            sy = (rng.randint(0, 400)  - cy//8) % SCREEN_H
            br = rng.randint(100,255)
            pygame.draw.circle(surf, (br,br,br), (sx,sy), rng.randint(1,2))

    # Clouds / mountains / trees
    if theme == "sky":
        rng = random.Random(7)
        for i in range(10):
            bx = (rng.randint(0,4000) - cx//3) % (SCREEN_W+200) - 50
            by = rng.randint(30,180)
            r  = rng.randint(30,70)
            pygame.draw.ellipse(surf, (240,240,255), (bx, by, r*2, r))
            pygame.draw.ellipse(surf, WHITE, (bx+r//2, by-r//3, r, r//2))

    elif theme == "forest":
        rng = random.Random(12)
        for i in range(12):
            tx = (rng.randint(0,5000) - cx//2) % (SCREEN_W+100) - 50
            ty = SCREEN_H - rng.randint(120,220)
            th = rng.randint(100,200)
            pygame.draw.rect(surf, BROWN, (tx+20, ty+th//2, 16, th//2))
            pygame.draw.polygon(surf, (20,100,30), [
                (tx+28, ty),(tx, ty+th//2),(tx+56,ty+th//2)])
            pygame.draw.polygon(surf, (30,130,40), [
                (tx+28,ty-30),(tx-10,ty+th//3),(tx+66,ty+th//3)])

    elif theme == "desert":
        rng = random.Random(99)
        for i in range(8):
            dx = (rng.randint(0,4000) - cx//3) % (SCREEN_W+200) - 100
            dh = rng.randint(80,180)
            dy = SCREEN_H - dh
            pygame.draw.rect(surf, (210,180,100), (dx, dy, 50, dh))
            pygame.draw.ellipse(surf, (150,200,120),(dx-10,dy-40,70,50))
            pygame.draw.ellipse(surf, (150,200,120),(dx-30,dy-20,50,40))
            pygame.draw.ellipse(surf, (150,200,120),(dx+10,dy-20,50,40))

    elif theme == "castle":
        rng = random.Random(55)
        for i in range(8):
            bx = (rng.randint(0,5000) - cx//4) % (SCREEN_W+200) - 50
            bh = rng.randint(150,280)
            by = SCREEN_H - bh
            pygame.draw.rect(surf, (40,35,55), (bx, by, 60, bh))
            # Battlements
            for j in range(3):
                pygame.draw.rect(surf, (50,45,65),(bx+j*22,by-20,16,20))
            # Window
            pygame.draw.rect(surf, YELLOW, (bx+20, by+bh//3, 20, 28))

    elif theme == "boss":
        # Dramatic lava-glow background columns
        rng = random.Random(33)
        for i in range(6):
            bx = (i*200 - cx//6) % (SCREEN_W+200)
            bh = rng.randint(200,350)
            col_r = (100+rng.randint(0,50), 10, 10)
            pygame.draw.rect(surf, col_r, (bx, SCREEN_H-bh, 40, bh))
        # Lava glow at bottom
        for gy in range(SCREEN_H-60, SCREEN_H):
            alpha = (gy-(SCREEN_H-60))/(60)
            gc = (int(255*alpha),int(60*alpha),0)
            pygame.draw.line(surf, gc, (0,gy),(SCREEN_W,gy))

    elif theme == "dusk":
        # Sun setting
        sx = (SCREEN_W//2 - cx//10) % (SCREEN_W+100)
        pygame.draw.circle(surf, (255,160,60), (sx, SCREEN_H//3), 60)
        # Rays
        for i in range(8):
            a = i*(math.pi/4)+frame*0.005
            rx = sx + int(math.cos(a)*80)
            ry = SCREEN_H//3 + int(math.sin(a)*80)
            pygame.draw.line(surf, (255,180,80),(sx,SCREEN_H//3),(rx,ry),2)

    elif theme == "ice":
        # Aurora
        for i in range(5):
            ax = (i*250-cx//5) % SCREEN_W
            pygame.draw.arc(surf, (0,200,180,100),(ax-80,50,200,120),0,math.pi,3)


# ─────────────────────────────────────────────
#  GOAL FLAG
# ─────────────────────────────────────────────
def draw_goal(surf, cam, rect, frame):
    r = cam.apply(rect)
    # Pole
    pygame.draw.rect(surf, GRAY, (r.centerx-3, r.top, 6, r.h))
    # Flag waving
    fw = int(20 + math.sin(frame*0.1)*5)
    pygame.draw.polygon(surf, GREEN, [
        (r.centerx+3, r.top),
        (r.centerx+3+fw, r.top+15),
        (r.centerx+3, r.top+30)])
    pygame.draw.circle(surf, YELLOW, (r.centerx, r.top), 8)


# ─────────────────────────────────────────────
#  HUD
# ─────────────────────────────────────────────
def draw_hud(surf, player, level_num, total_levels, fps):
    # Background bar
    pygame.draw.rect(surf, (0,0,0,160), (0,0,SCREEN_W,44))
    draw_text(surf, f"♥ {player.lives}", FONT_SM, RED,    10, 8)
    draw_text(surf, f"⬤ {player.coins}", FONT_SM, YELLOW, 120, 8)
    draw_text(surf, f"Level {level_num}/{total_levels}", FONT_SM, WHITE, SCREEN_W//2, 8, center=True)
    # Power-up indicators
    if player.fire_mode:
        draw_text(surf, "🔥 FIRE", FONT_SM, ORANGE, SCREEN_W-160, 8)
    elif player.big:
        draw_text(surf, "⬆ BIG", FONT_SM, GREEN, SCREEN_W-160, 8)
    draw_text(surf, f"FPS:{fps}", FONT_TINY, GRAY, SCREEN_W-52, 30)


# ─────────────────────────────────────────────
#  PARTICLE SYSTEM (simple coins / score pops)
# ─────────────────────────────────────────────
class Particle:
    def __init__(self, x, y, text="", color=YELLOW):
        self.x = x; self.y = y
        self.vy = -2.5
        self.life = 55
        self.text = text
        self.color = color

    def update(self):
        self.y  += self.vy
        self.vy *= 0.95
        self.life -= 1

    def draw(self, surf, cam):
        alpha = max(0, self.life / 55)
        col = tuple(int(c*alpha) for c in self.color)
        draw_text(surf, self.text, FONT_SM, col,
                  int(self.x - cam.x), int(self.y - cam.y),
                  center=True, shadow=False)


# ─────────────────────────────────────────────
#  SCREENS
# ─────────────────────────────────────────────
def start_screen():
    frame = 0
    while True:
        clock.tick(FPS)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_RETURN, pygame.K_SPACE): return
                if ev.key == pygame.K_ESCAPE: pygame.quit(); sys.exit()

        # Animated background
        screen.fill((20,30,80))
        frame += 1
        # Stars
        rng = random.Random(7)
        for _ in range(60):
            sx = rng.randint(0, SCREEN_W)
            sy = rng.randint(0, SCREEN_H)
            br = 150 + int(50*math.sin(frame*0.05+sx))
            pygame.draw.circle(screen,(br,br,br),(sx,sy),1)

        # Logo shadow/glow
        for off in range(6,0,-1):
            c = 255-off*30
            draw_text(screen,"SUPER PYRIO",FONT_BIG,(c,c,0),
                      SCREEN_W//2,SCREEN_H//3,center=True,shadow=False)
        draw_text(screen,"SUPER PYRIO",FONT_BIG,YELLOW,SCREEN_W//2,SCREEN_H//3,center=True)

        draw_text(screen,"A Mario-Inspired Adventure",FONT_SM,WHITE,
                  SCREEN_W//2,SCREEN_H//3+80,center=True)
        draw_text(screen,"10 Levels  |  Boss Battle  |  3 Power-Ups",
                  FONT_TINY, GRAY, SCREEN_W//2,SCREEN_H//3+110,center=True)

        blink = int(frame//30)%2
        if blink:
            draw_text(screen,"PRESS ENTER / SPACE TO START",FONT_SM,GREEN,
                      SCREEN_W//2,SCREEN_H*2//3,center=True)

        # Controls box
        pygame.draw.rect(screen,(40,40,80),(SCREEN_W//2-200,SCREEN_H-140,400,100),
                         border_radius=8)
        pygame.draw.rect(screen,GRAY,(SCREEN_W//2-200,SCREEN_H-140,400,100),2,
                         border_radius=8)
        draw_text(screen,"CONTROLS",FONT_TINY,YELLOW,SCREEN_W//2,SCREEN_H-132,center=True)
        draw_text(screen,"← → / A D : Move    SPACE/W/↑: Jump",
                  FONT_TINY,WHITE,SCREEN_W//2,SCREEN_H-108,center=True,shadow=False)
        draw_text(screen,"Z / SHIFT : Shoot (Fire mode)    ESC : Quit",
                  FONT_TINY,WHITE,SCREEN_W//2,SCREEN_H-85,center=True,shadow=False)

        # Player preview
        draw_player(screen, SCREEN_W//2-18, SCREEN_H//2+40, 36, 48,
                    1, frame, True, False)
        pygame.display.flip()


def game_over_screen(coins):
    frame = 0
    while True:
        clock.tick(FPS)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_RETURN,pygame.K_SPACE,pygame.K_r): return "retry"
                if ev.key == pygame.K_q: return "quit"
                if ev.key == pygame.K_ESCAPE: return "quit"
        frame += 1
        screen.fill((30,0,0))
        draw_text(screen,"GAME OVER",FONT_BIG,RED,SCREEN_W//2,SCREEN_H//3,center=True)
        draw_text(screen,f"Coins collected: {coins}",FONT_MED,YELLOW,
                  SCREEN_W//2,SCREEN_H//2,center=True)
        if int(frame//30)%2:
            draw_text(screen,"ENTER/R : Retry    Q/ESC : Quit",
                      FONT_SM,WHITE,SCREEN_W//2,SCREEN_H*2//3,center=True)
        pygame.display.flip()


def victory_screen(coins):
    frame = 0
    particles = []
    while True:
        clock.tick(FPS)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_RETURN,pygame.K_SPACE): return
                if ev.key == pygame.K_ESCAPE: pygame.quit(); sys.exit()
        frame += 1
        # Random fireworks
        if frame%6==0:
            for _ in range(8):
                px = random.randint(50,SCREEN_W-50)
                py = random.randint(80,SCREEN_H//2)
                col = (random.randint(150,255),random.randint(150,255),random.randint(0,255))
                particles.append(Particle(px+int(frame*0),py,text="★",color=col))

        screen.fill((10,20,60))
        for p in particles[:]:
            p.update()
            if p.life <= 0: particles.remove(p)
            else:
                sz = max(1,int(p.life/10))
                pygame.draw.circle(screen,p.color,(int(p.x),int(p.y)),sz)

        draw_text(screen,"YOU WIN!",FONT_BIG,YELLOW,SCREEN_W//2,SCREEN_H//4,center=True)
        draw_text(screen,"The Dragon is defeated!",FONT_MED,WHITE,
                  SCREEN_W//2,SCREEN_H//2-20,center=True)
        draw_text(screen,f"Total Coins: {coins}",FONT_MED,YELLOW,
                  SCREEN_W//2,SCREEN_H//2+30,center=True)
        if int(frame//30)%2:
            draw_text(screen,"PRESS ENTER TO PLAY AGAIN",FONT_SM,GREEN,
                      SCREEN_W//2,SCREEN_H*3//4,center=True)
        pygame.display.flip()

def level_intro(surf, level_data, level_num):
    for alpha in range(0, 256, 8):
        surf.fill(BLACK)
        s = pygame.Surface((SCREEN_W,SCREEN_H))
        s.fill(BLACK)
        s.set_alpha(alpha)
        surf.blit(s,(0,0))
        draw_text(surf, level_data["title"], FONT_BIG, YELLOW,
                  SCREEN_W//2, SCREEN_H//2-40, center=True)
        pygame.display.flip()
        clock.tick(FPS)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: pygame.quit(); sys.exit()
    pygame.time.wait(800)
    for alpha in range(255,-1,-8):
        surf.fill(BLACK)
        s = pygame.Surface((SCREEN_W,SCREEN_H))
        s.fill(BLACK)
        s.set_alpha(alpha)
        surf.blit(s,(0,0))
        draw_text(surf, level_data["title"], FONT_BIG, YELLOW,
                  SCREEN_W//2, SCREEN_H//2-40, center=True)
        pygame.display.flip()
        clock.tick(FPS)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: pygame.quit(); sys.exit()


# ─────────────────────────────────────────────
#  MAIN GAME LOOP
# ─────────────────────────────────────────────
def run_level(level_data, player, level_num, total):
    tiles      = level_data["tiles"][:]
    enemies    = [Enemy(e.rect.x, e.rect.y, e.kind) for e in level_data["enemies"]]
    collectibles = [Collectible(c.rect.x, c.rect.y, c.kind) for c in level_data["collectibles"]]
    moving     = level_data["moving"][:]
    goal_rect  = level_data["goal"]
    # NOTE: all_tiles is rebuilt every frame inside the loop (see below)
    # so moving platforms always use their current rect for collision.
    cam        = Camera(level_data["level_w"], level_data["level_h"])
    projectiles: List[Projectile] = []
    particles:   List[Particle]   = []
    boss: Optional[Boss]          = level_data.get("boss", None)
    if boss: boss = Boss(boss.rect.x, boss.rect.y)  # fresh copy
    theme      = level_data["bg_theme"]
    frame      = 0
    shoot_cooldown = 0

    px, py = level_data["player_start"]
    player.rect.topleft = (px, py)
    player.vx = player.vy = 0
    player.alive = True
    player.dead_t = 0
    player.invincible = 0

    level_intro(screen, level_data, level_num)

    while True:
        dt = clock.tick(FPS)
        frame += 1
        fps = int(clock.get_fps())
        shoot_cooldown = max(0, shoot_cooldown-1)

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE: return "quit"
                if ev.key in (pygame.K_z, pygame.K_LSHIFT):
                    if shoot_cooldown == 0:
                        player.shoot_fireball(projectiles)
                        shoot_cooldown = 18

        keys = pygame.key.get_pressed()

        # Update moving platforms first — then rebuild all_tiles so collision
        # always sees the current frame's positions (not last frame's).
        for mp in moving:
            mp.update()
        all_tiles = tiles + moving   # fresh reference every frame

        # Update player
        player.update(keys, all_tiles, enemies, collectibles, projectiles, boss)

        # Update enemies
        for e in enemies:
            e.update(all_tiles, player.rect)

        # Update boss
        if boss: boss.update(all_tiles, projectiles)

        # Update projectiles
        for p in projectiles[:]:
            p.update(all_tiles)
            if not p.alive: projectiles.remove(p)

        # Update collectibles
        for c in collectibles:
            c.update()

        # Update particles
        for pt in particles[:]:
            pt.update()
            if pt.life <= 0: particles.remove(pt)

        # Camera
        cam.update(player.rect)

        # ── Draw ────────────────────────────────────────
        draw_bg(screen, cam, theme, frame)

        # Tiles
        for t in tiles:
            t.draw(screen, cam)
        for mp in moving:
            mp.draw(screen, cam)

        # Goal
        draw_goal(screen, cam, goal_rect, frame)

        # Collectibles
        for c in collectibles:
            c.draw(screen, cam)

        # Enemies
        for e in enemies:
            e.draw(screen, cam)

        # Boss
        if boss: boss.draw(screen, cam)

        # Projectiles
        for p in projectiles:
            p.draw(screen, cam)

        # Particles
        for pt in particles:
            pt.draw(screen, cam)

        # Player
        player.draw(screen, cam)

        # HUD
        draw_hud(screen, player, level_num, total, fps)

        # Win condition
        cam_goal = cam.apply(goal_rect)
        if player.alive and player.rect.colliderect(goal_rect):
            # boss level: must kill boss first
            if boss and boss.alive:
                draw_text(screen, "Defeat the Boss!", FONT_MED, RED,
                          SCREEN_W//2, 80, center=True)
            else:
                play(SND_WIN)
                return "next"

        # Boss dead -> show message
        if boss and not boss.alive:
            draw_text(screen, "Boss Defeated! Reach the Flag!", FONT_SM, YELLOW,
                      SCREEN_W//2, 60, center=True)

        # Player dead
        if not player.alive:
            player.draw(screen, cam)  # show dead sprite
            if player.dead_t > 90:
                if player.lives <= 0:
                    return "game_over"
                else:
                    return "respawn"

        pygame.display.flip()


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────
def main():
    levels      = make_levels()
    total       = len(levels)

    while True:
        start_screen()

        player      = Player(0, 0)
        level_idx   = 0
        total_coins = 0

        while level_idx < total:
            level_data  = levels[level_idx]
            result      = run_level(level_data, player, level_idx+1, total)
            total_coins = player.coins

            if result == "quit":
                break
            elif result == "next":
                level_idx += 1
                if level_idx >= total:
                    victory_screen(total_coins)
                    break
            elif result == "respawn":
                # Stay on same level, lose a life
                pass
            elif result == "game_over":
                r = game_over_screen(total_coins)
                if r == "retry":
                    level_idx = 0
                    player    = Player(0, 0)
                else:
                    break

if __name__ == "__main__":
    main()
