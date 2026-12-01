import asyncio
import os
import sys
import random
import math
import pygame

# ==========================================
# ゲームバランス・パラメータ設定
# ==========================================
WIDTH, HEIGHT = 1200, 720
FPS = 60

# フィールド設定
FIELD_TOP = 110
FIELD_BOTTOM = HEIGHT - 130
FIELD_LEFT = 60
FIELD_RIGHT = WIDTH - 60
CENTER_X = WIDTH // 2

# ステータス初期値
MAX_HP = 120
BASE_ATK = 30
MAX_STAMINA = 50.0
STAMINA_REGEN_PER_SEC = 1.0
STAMINA_COST_ON_HIT = 8.0      # ボール接触時の基本スタミナ減少量
BREAK_DURATION = 3.0           # Breakの継続時間（秒）
BREAK_SPEED_MULTIPLIER = 0.1   # Break中の移動速度倍率

# 移動・ボール物理
PLAYER_RADIUS = 26
PLAYER_BASE_SPEED = 360.0
BALL_RADIUS = 16
BALL_BASE_SPEED = 420.0
HIT_COOLDOWN = 0.18

# スキル設定
SKILL_COOLDOWN = 5.0
SMASH_COOLDOWN = 1.0
HEAL_AMOUNT = 40
POWER_ATK_BONUS = 20
POWER_DURATION = 4.0
POWER_EXTRA_STAMINA_DMG = 5.0  # power状態中の相手がボールに触れたときの追加スタミナ減少
SPEED_MULTIPLIER = 3.0         # speedスキル発動時の移動速度倍率
SPEED_DURATION = 4.0

# 色定義
WHITE = (255, 255, 255)
BLACK = (20, 22, 30)
GRAY = (80, 85, 100)
DARK_GRAY = (40, 44, 55)
PANEL_BG = (28, 32, 44)
BLUE = (70, 150, 255)
RED = (255, 85, 85)
GREEN = (80, 220, 120)
YELLOW = (250, 210, 60)
CYAN = (70, 230, 230)

SKILL_COLORS = {
    "heal": GREEN,
    "power": RED,
    "speed": CYAN,
    "Smash Ball": YELLOW,
}


def load_image_or_none(filename, size):
    path = os.path.join("assets", filename)
    if os.path.exists(path):
        try:
            img = pygame.image.load(path).convert_alpha()
            return pygame.transform.smoothscale(img, size)
        except Exception as e:
            print(f"画像読み込み失敗 ({filename}): {e}")
    return None


def setup_fonts():
    """
    assets/font.ttf があれば最優先で使用（Web版での日本語表示用）。
    なければデスクトップOSの日本語フォントを探し、Web版で未配置なら英語フォールバックに切り替える。
    """
    custom_font = os.path.join("assets", "font.ttf")
    if os.path.exists(custom_font):
        return (
            pygame.font.Font(custom_font, 15),
            pygame.font.Font(custom_font, 21),
            pygame.font.Font(custom_font, 42),
            True,
        )

    if sys.platform != "emscripten":
        candidates = ["meiryo", "yugothic", "msgothic", "hiraginosans", "notosanscjkjp"]
        for name in candidates:
            path = pygame.font.match_font(name)
            if path:
                return (
                    pygame.font.Font(path, 15),
                    pygame.font.Font(path, 21),
                    pygame.font.Font(path, 42),
                    True,
                )

    return (
        pygame.font.SysFont(None, 20),
        pygame.font.SysFont(None, 26),
        pygame.font.SysFont(None, 52),
        False,
    )


class Player:
    def __init__(self, pid, x, y, color, key_map, skill_keys, img, is_cpu=False):
        self.pid = pid
        self.x = float(x)
        self.y = float(y)
        self.radius = PLAYER_RADIUS
        self.color = color
        self.key_map = key_map
        self.skill_keys = skill_keys
        self.img = img
        self.is_cpu = is_cpu

        # ステータス
        self.hp = MAX_HP
        self.stamina = MAX_STAMINA
        self.break_timer = 0.0
        self.hit_cooldown_timer = 0.0

        # バフタイマー
        self.power_timer = 0.0
        self.speed_timer = 0.0

        # デッキ・スロット管理（初手: heal, power, speed, heal / 全スロット共通クールダウン）
        self.slots = ["heal", "power", "speed", "heal"]
        self.skill_cooldown = 0.0
        self.deck = []
        self.top_deck = []

        # Smash Ball 条件計測
        self.used_flags = {"heal": False, "power": False, "speed": False}
        self.smash_ready_stacked = False

        # CPU用思考タイマー
        self.cpu_skill_think_timer = 0.8

    @property
    def is_broken(self):
        return self.break_timer > 0

    @property
    def current_atk(self):
        atk = BASE_ATK
        if self.power_timer > 0:
            atk += POWER_ATK_BONUS
        return atk

    @property
    def current_speed(self):
        spd = PLAYER_BASE_SPEED
        if self.is_broken:
            spd *= BREAK_SPEED_MULTIPLIER
        elif self.speed_timer > 0:
            spd *= SPEED_MULTIPLIER
        return spd

    def update(self, dt, keys, ball):
        if self.hit_cooldown_timer > 0:
            self.hit_cooldown_timer = max(0.0, self.hit_cooldown_timer - dt)
        if self.power_timer > 0:
            self.power_timer = max(0.0, self.power_timer - dt)
        if self.speed_timer > 0:
            self.speed_timer = max(0.0, self.speed_timer - dt)
        if self.skill_cooldown > 0:
            self.skill_cooldown = max(0.0, self.skill_cooldown - dt)

        if self.is_cpu:
            self._cpu_update_skills(dt, ball)

        if self.is_broken:
            self.break_timer -= dt
            if self.break_timer <= 0:
                self.break_timer = 0.0
                self.stamina = MAX_STAMINA
        else:
            if self.stamina < MAX_STAMINA:
                self.stamina = min(MAX_STAMINA, self.stamina + STAMINA_REGEN_PER_SEC * dt)

        if self.is_cpu:
            dx, dy = self._cpu_get_move(ball)
        else:
            dx, dy = 0.0, 0.0
            if keys[self.key_map["up"]]:
                dy -= 1.0
            if keys[self.key_map["down"]]:
                dy += 1.0
            if keys[self.key_map["left"]]:
                dx -= 1.0
            if keys[self.key_map["right"]]:
                dx += 1.0

        if dx != 0 or dy != 0:
            length = math.hypot(dx, dy)
            dx /= length
            dy /= length
            self.x += dx * self.current_speed * dt
            self.y += dy * self.current_speed * dt

        self.y = max(FIELD_TOP + self.radius, min(FIELD_BOTTOM - self.radius, self.y))
        if self.pid == 1:
            self.x = max(FIELD_LEFT + self.radius + 30, min(CENTER_X - self.radius, self.x))
        else:
            self.x = max(CENTER_X + self.radius, min(FIELD_RIGHT - self.radius - 30, self.x))

    def _cpu_get_move(self, ball):
        right_limit = FIELD_RIGHT - self.radius - 30
        home_x = FIELD_RIGHT - 90
        center_y = (FIELD_TOP + FIELD_BOTTOM) / 2

        if ball.x >= self.x - 10:
            target_x = right_limit
            safe_dist = self.radius + ball.radius + 28
            if abs(ball.y - self.y) < safe_dist:
                if ball.y < center_y:
                    target_y = ball.y + safe_dist
                else:
                    target_y = ball.y - safe_dist
            else:
                target_y = self.y
        elif ball.vx > 0 or ball.x > CENTER_X:
            target_y = ball.y
            if ball.x > CENTER_X + 60 and ball.x < self.x - 15:
                target_x = max(CENTER_X + 80, ball.x + 15)
            else:
                target_x = home_x
        else:
            target_x = home_x
            target_y = center_y + (ball.y - center_y) * 0.4

        dx = target_x - self.x
        dy = target_y - self.y
        if abs(dx) < 8:
            dx = 0.0
        if abs(dy) < 8:
            dy = 0.0
        return dx, dy

    def _cpu_update_skills(self, dt, ball):
        if not self.is_broken:
            for i, sk in enumerate(self.slots):
                if sk == "Smash Ball":
                    self.use_skill(i, ball)
                    return

        if self.skill_cooldown > 0:
            return

        self.cpu_skill_think_timer -= dt
        if self.cpu_skill_think_timer > 0:
            return
        self.cpu_skill_think_timer = random.uniform(0.35, 0.75)

        if self.is_broken:
            for i, sk in enumerate(self.slots):
                if sk == "speed":
                    self.use_skill(i, ball)
                    return
            return

        for i, sk in enumerate(self.slots):
            if sk in self.used_flags and not self.used_flags[sk]:
                self.use_skill(i, ball)
                return

        if self.hp <= MAX_HP - HEAL_AMOUNT:
            for i, sk in enumerate(self.slots):
                if sk == "heal":
                    self.use_skill(i, ball)
                    return

        valid_indices = [i for i, sk in enumerate(self.slots) if sk is not None]
        if valid_indices:
            self.use_skill(random.choice(valid_indices), ball)

    def on_ball_hit(self, extra_stamina_cost=0.0):
        if self.hit_cooldown_timer > 0 or self.is_broken:
            return False
        self.hit_cooldown_timer = HIT_COOLDOWN
        self.stamina -= (STAMINA_COST_ON_HIT + extra_stamina_cost)
        if self.stamina <= 0:
            self.stamina = 0.0
            self.break_timer = BREAK_DURATION
        return True

    def draw_card(self):
        if self.top_deck:
            return self.top_deck.pop(0)
        if self.deck:
            idx = random.randrange(len(self.deck))
            return self.deck.pop(idx)
        return "heal"

    def use_skill(self, slot_idx, ball):
        if slot_idx < 0 or slot_idx >= 4:
            return

        skill = self.slots[slot_idx]
        if skill is None:
            return

        if skill != "Smash Ball" and self.skill_cooldown > 0:
            return

        if self.is_broken and skill != "speed":
            return

        if skill == "heal":
            self.hp = min(MAX_HP, self.hp + HEAL_AMOUNT)
            self.deck.extend(["heal", "power"])
            self._record_skill_for_smash("heal")
            cd = SKILL_COOLDOWN

        elif skill == "power":
            self.power_timer = POWER_DURATION
            self.deck.extend(["power", "speed"])
            self._record_skill_for_smash("power")
            cd = SKILL_COOLDOWN

        elif skill == "speed":
            self.break_timer = 0.0
            self.stamina = MAX_STAMINA
            self.speed_timer = SPEED_DURATION
            self.deck.extend(["heal", "speed"])
            self._record_skill_for_smash("speed")
            cd = SKILL_COOLDOWN

        elif skill == "Smash Ball":
            ball.activate_smash(self.pid)
            self.used_flags = {"heal": False, "power": False, "speed": False}
            self.smash_ready_stacked = False
            cd = SMASH_COOLDOWN

        else:
            return

        self.slots[slot_idx] = self.draw_card()
        self.skill_cooldown = max(self.skill_cooldown, cd)

    def _record_skill_for_smash(self, skill_name):
        if self.smash_ready_stacked:
            return
        if skill_name in self.used_flags:
            self.used_flags[skill_name] = True
            if all(self.used_flags.values()):
                self.top_deck.append("Smash Ball")
                self.smash_ready_stacked = True


class Ball:
    def __init__(self, img, smash_img=None):
        self.img = img
        self.smash_img = smash_img
        self.radius = BALL_RADIUS
        self.reset()

    def reset(self):
        self.x = float(CENTER_X)
        self.y = float((FIELD_TOP + FIELD_BOTTOM) // 2)
        angle = random.choice([random.uniform(-0.5, 0.5), random.uniform(math.pi - 0.5, math.pi + 0.5)])
        self.vx = math.cos(angle) * BALL_BASE_SPEED
        self.vy = math.sin(angle) * BALL_BASE_SPEED
        self.smash_owner = None
        self.last_touch_pid = None

    @property
    def is_smashed(self):
        return self.smash_owner is not None

    def activate_smash(self, owner_pid):
        if not self.is_smashed:
            self.vx *= 2.0
            self.vy *= 2.0
        self.smash_owner = owner_pid
        self.last_touch_pid = owner_pid

    def clear_smash(self):
        if self.is_smashed:
            speed = math.hypot(self.vx, self.vy)
            if speed > 0:
                self.vx = (self.vx / speed) * BALL_BASE_SPEED
                self.vy = (self.vy / speed) * BALL_BASE_SPEED
            self.smash_owner = None

    def update(self, dt, p1, p2):
        self.x += self.vx * dt
        self.y += self.vy * dt

        if self.y - self.radius <= FIELD_TOP:
            self.y = FIELD_TOP + self.radius
            self.vy = abs(self.vy)
        elif self.y + self.radius >= FIELD_BOTTOM:
            self.y = FIELD_BOTTOM - self.radius
            self.vy = -abs(self.vy)

        for p, opponent in ((p1, p2), (p2, p1)):
            if p.is_broken:
                continue
            dist = math.hypot(self.x - p.x, self.y - p.y)
            min_dist = self.radius + p.radius
            if dist < min_dist and dist > 0:
                extra_cost = POWER_EXTRA_STAMINA_DMG if opponent.power_timer > 0 else 0.0
                if p.on_ball_hit(extra_cost):
                    self.clear_smash()
                    self.last_touch_pid = p.pid

                    nx = (self.x - p.x) / dist
                    ny = (self.y - p.y) / dist
                    self.x = p.x + nx * (min_dist + 1)
                    self.y = p.y + ny * (min_dist + 1)
                    self.vx = nx * BALL_BASE_SPEED
                    self.vy = ny * BALL_BASE_SPEED

        if self.x - self.radius <= FIELD_LEFT:
            self.x = FIELD_LEFT + self.radius
            self.vx = abs(self.vx)
            self._damage_castle(target_player=p1, attacker=p2)
            self.clear_smash()

        elif self.x + self.radius >= FIELD_RIGHT:
            self.x = FIELD_RIGHT - self.radius
            self.vx = -abs(self.vx)
            self._damage_castle(target_player=p2, attacker=p1)
            self.clear_smash()

    def _damage_castle(self, target_player, attacker):
        dmg = attacker.current_atk
        if self.smash_owner == attacker.pid:
            dmg *= 2
        target_player.hp = max(0, target_player.hp - dmg)


def draw_howto_panel(screen, font_s, font_m, use_jp):
    panel_w, panel_h = 980, 390
    px = CENTER_X - panel_w // 2
    py = 255
    pygame.draw.rect(screen, PANEL_BG, (px, py, panel_w, panel_h), border_radius=12)
    pygame.draw.rect(screen, CYAN, (px, py, panel_w, panel_h), 2, border_radius=12)

    if use_jp:
        header = font_m.render("【 遊び方・ルールガイド 】", True, YELLOW)
        left_lines = [
            ("■ 勝利条件", YELLOW),
            ("  ボールを弾いて相手の城（左右の壁）に当て、", WHITE),
            ("  先に相手のHP（120）を0にしたら勝利！", WHITE),
            ("", WHITE),
            ("■ 操作方法", YELLOW),
            ("  1P：WASD で移動 ／ 1, 2, 3, 4 でスキル発動", WHITE),
            ("  2P：IJKL で移動 ／ 7, 8, 9, 0 でスキル発動", WHITE),
            ("", WHITE),
            ("■ スタミナ と Break（スタン）", YELLOW),
            ("  ボールに当たるとSTが8減少（自然回復 1/秒）。", WHITE),
            ("  STが0になると3秒間 Break状態 になり、", WHITE),
            ("  移動速度が0.1倍に低下＆ボールを弾けなくなる！", RED),
        ]
        right_lines = [
            ("■ スキルカード（使用後に山札へ新カード追加）", YELLOW),
            ("  [heal]  HPを40回復（山札に heal, power 追加）", GREEN),
            ("  [power] 4秒間 ATK+20＆相手のST削り+5", RED),
            ("          （山札に power, speed 追加）", WHITE),
            ("  [speed] Break即解除＋ST全快＋4秒間 速度3倍", CYAN),
            ("          （山札に heal, speed 追加）", WHITE),
            ("", WHITE),
            ("■ 必殺技 [Smash Ball]", YELLOW),
            ("  heal / power / speed を1回ずつ使うと", WHITE),
            ("  次のドローで必ず手札に来る！", YELLOW),
            ("  ・通常スキルのクールダウン中でも割り込み発動OK", WHITE),
            ("  ・次のヒットまで ボール速度2倍＆ダメージ2倍！", YELLOW),
        ]
    else:
        header = font_m.render("[ HOW TO PLAY & RULES ]", True, YELLOW)
        left_lines = [
            ("WIN CONDITION", YELLOW),
            ("  Hit the ball into the opponent's wall (castle).", WHITE),
            ("  Reduce enemy HP (120) to 0 to win!", WHITE),
            ("", WHITE),
            ("CONTROLS", YELLOW),
            ("  1P: Move [W A S D]  /  Skills [1 2 3 4]", WHITE),
            ("  2P: Move [I J K L]  /  Skills [7 8 9 0]", WHITE),
            ("", WHITE),
            ("STAMINA & BREAK", YELLOW),
            ("  Touching ball costs 8 ST (regen +1/s).", WHITE),
            ("  At 0 ST, you enter BREAK for 3s:", WHITE),
            ("  0.1x move speed & cannot hit the ball!", RED),
        ]
        right_lines = [
            ("SKILLS (Adds new cards to deck on use)", YELLOW),
            ("  [heal]  Restore 40 HP (+heal, +power)", GREEN),
            ("  [power] +20 ATK & +5 enemy ST drain for 4s", RED),
            ("          (+power, +speed)", WHITE),
            ("  [speed] Cure BREAK, full ST, 3x speed for 4s", CYAN),
            ("          (+heal, +speed)", WHITE),
            ("", WHITE),
            ("ULTIMATE: [Smash Ball]", YELLOW),
            ("  Use heal, power, and speed once each to", WHITE),
            ("  place Smash Ball on top of your deck!", YELLOW),
            ("  - Can be used even during skill cooldown!", WHITE),
            ("  - 2x Ball Speed & 2x Damage until next hit!", YELLOW),
        ]

    screen.blit(header, (CENTER_X - header.get_width() // 2, py + 14))
    pygame.draw.line(screen, GRAY, (CENTER_X, py + 52), (CENTER_X, py + panel_h - 18), 1)

    for idx, (text, col) in enumerate(left_lines):
        surf = font_s.render(text, True, col)
        screen.blit(surf, (px + 28, py + 56 + idx * 26))

    for idx, (text, col) in enumerate(right_lines):
        surf = font_s.render(text, True, col)
        screen.blit(surf, (CENTER_X + 24, py + 56 + idx * 26))


async def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Air Hockey Skill Battle")
    clock = pygame.time.Clock()

    font_s, font_m, font_l, use_jp = setup_fonts()

    p1_img = load_image_or_none("p1.png", (PLAYER_RADIUS * 2, PLAYER_RADIUS * 2))
    p2_img = load_image_or_none("p2.png", (PLAYER_RADIUS * 2, PLAYER_RADIUS * 2))
    ball_img = load_image_or_none("ball.png", (BALL_RADIUS * 2, BALL_RADIUS * 2))
    smash_ball_img = load_image_or_none("smash.png", (BALL_RADIUS * 2, BALL_RADIUS * 2))
    card_imgs = {
        "heal": load_image_or_none("card_heal.png", (110, 85)),
        "power": load_image_or_none("card_power.png", (110, 85)),
        "speed": load_image_or_none("card_speed.png", (110, 85)),
        "Smash Ball": load_image_or_none("card_smash.png", (110, 85)),
    }

    p2_is_cpu = True
    show_help_in_game = False

    def create_game():
        p1 = Player(
            1, FIELD_LEFT + 140, (FIELD_TOP + FIELD_BOTTOM) // 2, BLUE,
            {"up": pygame.K_w, "down": pygame.K_s, "left": pygame.K_a, "right": pygame.K_d},
            [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4],
            p1_img,
            is_cpu=False,
        )
        p2 = Player(
            2, FIELD_RIGHT - 140, (FIELD_TOP + FIELD_BOTTOM) // 2, RED,
            {"up": pygame.K_i, "down": pygame.K_k, "left": pygame.K_j, "right": pygame.K_l},
            [pygame.K_7, pygame.K_8, pygame.K_9, pygame.K_0],
            p2_img,
            is_cpu=p2_is_cpu,
        )
        ball = Ball(ball_img, smash_ball_img)
        return p1, p2, ball

    p1, p2, ball = create_game()
    state = "title"
    winner = None

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        dt = min(dt, 0.05)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if state == "title":
                    if event.key == pygame.K_c:
                        p2_is_cpu = not p2_is_cpu
                        p2.is_cpu = p2_is_cpu
                    elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        p1, p2, ball = create_game()
                        winner = None
                        show_help_in_game = False
                        state = "playing"

                elif state == "playing":
                    if event.key == pygame.K_SPACE:
                        show_help_in_game = not show_help_in_game
                    elif event.key == pygame.K_ESCAPE:
                        p1, p2, ball = create_game()
                        show_help_in_game = False
                        state = "title"
                    elif not show_help_in_game:
                        for idx, k in enumerate(p1.skill_keys):
                            if event.key == k:
                                p1.use_skill(idx, ball)
                        if not p2.is_cpu:
                            for idx, k in enumerate(p2.skill_keys):
                                if event.key == k:
                                    p2.use_skill(idx, ball)

                elif state == "gameover":
                    if event.key == pygame.K_r:
                        p1, p2, ball = create_game()
                        winner = None
                        state = "playing"
                    elif event.key in (pygame.K_SPACE, pygame.K_ESCAPE):
                        p1, p2, ball = create_game()
                        winner = None
                        state = "title"

        if state == "playing" and not show_help_in_game:
            keys = pygame.key.get_pressed()
            p1.update(dt, keys, ball)
            p2.update(dt, keys, ball)
            ball.update(dt, p1, p2)

            if p1.hp <= 0:
                winner = "2P (CPU) WIN!" if p2.is_cpu else "2P WIN!"
                state = "gameover"
            elif p2.hp <= 0:
                winner = "1P WIN!"
                state = "gameover"

        # ==========================================
        # 描画処理
        # ==========================================
        screen.fill(BLACK)

        pygame.draw.rect(screen, DARK_GRAY, (FIELD_LEFT, FIELD_TOP, FIELD_RIGHT - FIELD_LEFT, FIELD_BOTTOM - FIELD_TOP))
        pygame.draw.rect(screen, WHITE, (FIELD_LEFT, FIELD_TOP, FIELD_RIGHT - FIELD_LEFT, FIELD_BOTTOM - FIELD_TOP), 2)
        pygame.draw.line(screen, GRAY, (CENTER_X, FIELD_TOP), (CENTER_X, FIELD_BOTTOM), 2)

        pygame.draw.rect(screen, BLUE, (FIELD_LEFT - 18, FIELD_TOP, 18, FIELD_BOTTOM - FIELD_TOP))
        pygame.draw.rect(screen, RED, (FIELD_RIGHT, FIELD_TOP, 18, FIELD_BOTTOM - FIELD_TOP))

        for p in (p1, p2):
            pos = (int(p.x), int(p.y))
            if p.img:
                rect = p.img.get_rect(center=pos)
                screen.blit(p.img, rect)
            else:
                draw_col = GRAY if p.is_broken else p.color
                pygame.draw.circle(screen, draw_col, pos, p.radius)
                pygame.draw.circle(screen, WHITE, pos, p.radius, 2)

            if p.is_broken:
                txt = font_s.render(f"BREAK {p.break_timer:.1f}s", True, YELLOW)
                screen.blit(txt, (pos[0] - txt.get_width() // 2, pos[1] - 45))
            else:
                if p.power_timer > 0:
                    pygame.draw.circle(screen, RED, pos, p.radius + 5, 2)
                if p.speed_timer > 0:
                    pygame.draw.circle(screen, CYAN, pos, p.radius + 9, 2)

        b_pos = (int(ball.x), int(ball.y))
        if ball.is_smashed:
            if ball.smash_img:
                rect = ball.smash_img.get_rect(center=b_pos)
                screen.blit(ball.smash_img, rect)
            elif ball.img:
                rect = ball.img.get_rect(center=b_pos)
                screen.blit(ball.img, rect)
                pygame.draw.circle(screen, RED, b_pos, ball.radius + 4, 3)
            else:
                pygame.draw.circle(screen, YELLOW, b_pos, ball.radius)
                pygame.draw.circle(screen, RED, b_pos, ball.radius + 4, 3)
        else:
            if ball.img:
                rect = ball.img.get_rect(center=b_pos)
                screen.blit(ball.img, rect)
            else:
                pygame.draw.circle(screen, WHITE, b_pos, ball.radius)

        # 上部UI
        def draw_player_hud(p, base_x, align_right=False):
            hp_ratio = p.hp / MAX_HP
            bar_w = 260
            bx = base_x - bar_w if align_right else base_x
            pygame.draw.rect(screen, DARK_GRAY, (bx, 18, bar_w, 22))
            pygame.draw.rect(screen, GREEN if hp_ratio > 0.3 else RED, (bx, 18, int(bar_w * hp_ratio), 22))
            label = f"{p.pid}P(CPU)" if p.is_cpu else f"{p.pid}P"
            hp_txt = font_s.render(f"{label} HP: {p.hp}/{MAX_HP}  ATK: {p.current_atk}", True, WHITE)
            screen.blit(hp_txt, (bx, 19))

            st_ratio = p.stamina / MAX_STAMINA
            pygame.draw.rect(screen, DARK_GRAY, (bx, 46, bar_w, 16))
            pygame.draw.rect(screen, YELLOW if p.is_broken else CYAN, (bx, 46, int(bar_w * st_ratio), 16))
            st_txt = font_s.render(f"ST: {int(p.stamina)}/{int(MAX_STAMINA)}", True, WHITE)
            screen.blit(st_txt, (bx, 45))

            flags_str = (
                f"[{'H' if p.used_flags['heal'] else '-'}]"
                f"[{'P' if p.used_flags['power'] else '-'}]"
                f"[{'S' if p.used_flags['speed'] else '-'}]"
            )
            if use_jp:
                status_str = f"Smash条件: {flags_str}  山札:{len(p.deck)} (Top:{len(p.top_deck)})"
            else:
                status_str = f"Smash Cond: {flags_str}  Deck:{len(p.deck)} (Top:{len(p.top_deck)})"
            info_txt = font_s.render(status_str, True, YELLOW if p.smash_ready_stacked else WHITE)
            screen.blit(info_txt, (bx, 70))

        draw_player_hud(p1, FIELD_LEFT, align_right=False)
        draw_player_hud(p2, FIELD_RIGHT, align_right=True)

        if state == "playing":
            hint_str = "[SPACE] ポーズ・遊び方 / [ESC] タイトル" if use_jp else "[SPACE] Pause / [ESC] Title"
            hint = font_s.render(hint_str, True, GRAY)
            screen.blit(hint, (CENTER_X - hint.get_width() // 2, 18))

        # 下部UI（スキルスロット4枠）
        key_labels_1p = ["1", "2", "3", "4"]
        key_labels_2p = ["7", "8", "9", "0"]

        def draw_slots(p, start_x, labels):
            card_w, card_h = 110, 85
            gap = 12
            y = FIELD_BOTTOM + 22
            cd = p.skill_cooldown
            for i in range(4):
                x = start_x + i * (card_w + gap)
                sk = p.slots[i]

                if sk and card_imgs.get(sk):
                    screen.blit(card_imgs[sk], (x, y))
                else:
                    col = SKILL_COLORS.get(sk, GRAY)
                    pygame.draw.rect(screen, col, (x, y, card_w, card_h), border_radius=8)

                pygame.draw.rect(screen, WHITE, (x, y, card_w, card_h), 2, border_radius=8)

                k_txt = font_s.render(f"[{labels[i]}]", True, BLACK)
                screen.blit(k_txt, (x + 6, y + 4))
                n_txt = font_s.render(sk if sk else "-", True, BLACK)
                screen.blit(n_txt, (x + 8, y + 32))

                if cd > 0 and sk != "Smash Ball":
                    overlay = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
                    overlay.fill((0, 0, 0, 170))
                    screen.blit(overlay, (x, y))
                    cd_txt = font_m.render(f"{cd:.1f}s", True, WHITE)
                    screen.blit(cd_txt, (x + card_w // 2 - cd_txt.get_width() // 2, y + 28))

        draw_slots(p1, FIELD_LEFT, key_labels_1p)
        draw_slots(p2, FIELD_RIGHT - (110 * 4 + 12 * 3), key_labels_2p)

        # ==========================================
        # オーバーレイ（タイトル / 試合中ポーズ / 決着）
        # ==========================================
        if state == "title":
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 195))
            screen.blit(overlay, (0, 0))

            title_txt = font_l.render("AIR HOCKEY SKILL BATTLE", True, WHITE)
            if use_jp:
                mode_str = "2Pモード: [ CPU対戦 ] （Cキーで対人切替）" if p2_is_cpu else "2Pモード: [ 対人戦 (IJKL / 7890) ] （CキーでCPU切替）"
                start_str = "▶ [SPACE] または [ENTER] キーでゲーム開始！"
            else:
                mode_str = "2P Mode: [ CPU ]  (Press C to toggle)" if p2_is_cpu else "2P Mode: [ HUMAN (IJKL / 7890) ]  (Press C to toggle)"
                start_str = "Press [SPACE] or [ENTER] to START!"

            mode_txt = font_m.render(mode_str, True, CYAN if p2_is_cpu else RED)
            start_txt = font_m.render(start_str, True, YELLOW)

            screen.blit(title_txt, (CENTER_X - title_txt.get_width() // 2, 55))
            screen.blit(mode_txt, (CENTER_X - mode_txt.get_width() // 2, 125))
            screen.blit(start_txt, (CENTER_X - start_txt.get_width() // 2, 175))

            draw_howto_panel(screen, font_s, font_m, use_jp)

        elif state == "playing" and show_help_in_game:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 195))
            screen.blit(overlay, (0, 0))
            pause_str = "PAUSE - [SPACE] キーで試合に戻る" if use_jp else "PAUSED - Press [SPACE] to Resume"
            p_txt = font_l.render(pause_str, True, YELLOW)
            screen.blit(p_txt, (CENTER_X - p_txt.get_width() // 2, 130))
            draw_howto_panel(screen, font_s, font_m, use_jp)

        elif state == "gameover":
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            screen.blit(overlay, (0, 0))

            w_txt = font_l.render(winner, True, YELLOW)
            r_str = "[R] もう一度対戦   /   [SPACE] タイトルへ戻る" if use_jp else "[R] Rematch   /   [SPACE] Title"
            r_txt = font_m.render(r_str, True, WHITE)
            screen.blit(w_txt, (CENTER_X - w_txt.get_width() // 2, HEIGHT // 2 - 40))
            screen.blit(r_txt, (CENTER_X - r_txt.get_width() // 2, HEIGHT // 2 + 25))

        pygame.display.flip()
        await asyncio.sleep(0)

    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())