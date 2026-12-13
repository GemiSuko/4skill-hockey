import asyncio
import os
import sys
import random
import math
import pygame

from characters import CHARACTERS, CHARACTER_ORDER, CREST_COLORS, DEFAULT_TEAM_1P, DEFAULT_TEAM_2P

# ==========================================
# ゲームバランス・パラメータ設定
# ==========================================
WIDTH, HEIGHT = 1200, 720
FPS = 60
PHYSICS_SUBSTEPS = 4

# フィールド設定（3分割：左1/3=1P、中央1/3=中立、右1/3=2P）
FIELD_TOP = 110
FIELD_BOTTOM = HEIGHT - 146
FIELD_LEFT = 60
FIELD_RIGHT = WIDTH - 60
FIELD_WIDTH = FIELD_RIGHT - FIELD_LEFT
ZONE_WIDTH = FIELD_WIDTH // 3
P1_ZONE_RIGHT = FIELD_LEFT + ZONE_WIDTH
P2_ZONE_LEFT = FIELD_RIGHT - ZONE_WIDTH
CENTER_X = WIDTH // 2
FIELD_RECT = pygame.Rect(FIELD_LEFT, FIELD_TOP, FIELD_WIDTH, FIELD_BOTTOM - FIELD_TOP)
NEUTRAL_RECT = pygame.Rect(P1_ZONE_RIGHT, FIELD_TOP, P2_ZONE_LEFT - P1_ZONE_RIGHT, FIELD_BOTTOM - FIELD_TOP)

# ステータス初期値
MAX_HP = 150
BASE_ATK = 30
MAX_STAMINA = 50.0
STAMINA_REGEN_PER_SEC = 1.0
STAMINA_COST_ON_HIT = 8.0
BREAK_REGEN_MULTIPLIER = 10.0  # Break中のスタミナ回復倍率（要調整）
BREAK_SPEED_MULTIPLIER = 0.1

# 移動・ボール物理
PLAYER_RADIUS = 26
PLAYER_BASE_SPEED = 500.0
BALL_RADIUS = 16
BALL_BASE_SPEED = 420.0
HIT_COOLDOWN = 0.18
COUNTDOWN_SECONDS = 3.0        # 開幕カウントダウン秒数（3, 2, 1）
GO_BANNER_DURATION = 0.7       # 「GO!」表示時間

# 編成・共通Smash設定
TEAM_SIZE = 3                  # キャラ枠数（1,2,3 / 7,8,9）
SMASH_ST_COST = 50.0           # STを50消費するごとに1層獲得
SMASH_MAX_STACKS = 2           # 最大ストック数
SMASH_SPEED_MULT = 2.0         # Smash時の球速倍率
SMASH_DMG_MULT = 2.0           # Smash時の攻撃力倍率
SMASH_EXTRA_ST_DMG = 10.0      # Smash命中時の追加ST削り

# カードUIレイアウト定数（アイコン枠 1:1 正方形）
CARD_ART_SIZE = 92             # イラスト専用エリア（92x92 正方形）
CARD_W = CARD_ART_SIZE + 4     # 96px（左右枠線2pxずつ）
CARD_HEADER_H = 18
CARD_FOOTER_H = 24
CARD_H = CARD_HEADER_H + CARD_ART_SIZE + CARD_FOOTER_H  # 134px

# 色定義
WHITE = (255, 255, 255)
BLACK = (20, 22, 30)
GRAY = (80, 85, 100)
DARK_GRAY = (40, 44, 55)
NEUTRAL_BG = (30, 34, 44)
PANEL_BG = (28, 32, 44)
BLUE = (70, 150, 255)
RED = (255, 85, 85)
GREEN = (80, 220, 120)
YELLOW = (250, 210, 60)
CYAN = (70, 230, 230)
PURPLE = (190, 110, 255)
ORANGE = (255, 165, 50)


def load_image_or_none(rel_path, size):
    path = os.path.join("assets", rel_path)
    if os.path.exists(path):
        try:
            img = pygame.image.load(path).convert_alpha()
            return pygame.transform.smoothscale(img, size)
        except Exception as e:
            print(f"画像読み込み失敗 ({rel_path}): {e}")
    return None


def setup_fonts():
    custom_font = os.path.join("assets", "font.ttf")
    if os.path.exists(custom_font):
        return (
            pygame.font.Font(custom_font, 11),
            pygame.font.Font(custom_font, 14),
            pygame.font.Font(custom_font, 21),
            pygame.font.Font(custom_font, 40),
            pygame.font.Font(custom_font, 96),
            True,
        )

    if sys.platform != "emscripten":
        candidates = ["meiryo", "yugothic", "msgothic", "hiraginosans", "notosanscjkjp"]
        for name in candidates:
            path = pygame.font.match_font(name)
            if path:
                return (
                    pygame.font.Font(path, 11),
                    pygame.font.Font(path, 14),
                    pygame.font.Font(path, 21),
                    pygame.font.Font(path, 40),
                    pygame.font.Font(path, 96),
                    True,
                )

    return (
        pygame.font.SysFont(None, 15),
        pygame.font.SysFont(None, 19),
        pygame.font.SysFont(None, 26),
        pygame.font.SysFont(None, 50),
        pygame.font.SysFont(None, 112),
        False,
    )


def sanitize_team(team_ids):
    """1プレイヤー内で同じクレストが重複しないよう初期編成を補正する"""
    result = []
    used_crests = set()

    for cid in list(team_ids)[:TEAM_SIZE]:
        if cid in CHARACTERS:
            crest = CHARACTERS[cid]["crest"]
            if crest not in used_crests:
                result.append(cid)
                used_crests.add(crest)

    for cid in CHARACTER_ORDER:
        if len(result) >= TEAM_SIZE:
            break
        crest = CHARACTERS[cid]["crest"]
        if crest not in used_crests:
            result.append(cid)
            used_crests.add(crest)

    return result


def cycle_team_slot(team_ids, slot_idx):
    """他スロットとクレストが重複しない次のキャラクターへ切り替える"""
    if slot_idx < 0 or slot_idx >= len(team_ids):
        return

    other_crests = {
        CHARACTERS[cid]["crest"]
        for i, cid in enumerate(team_ids)
        if i != slot_idx and cid in CHARACTERS
    }
    cur_cid = team_ids[slot_idx]
    cur_idx = CHARACTER_ORDER.index(cur_cid) if cur_cid in CHARACTER_ORDER else 0
    total = len(CHARACTER_ORDER)

    for step in range(1, total + 1):
        cand_cid = CHARACTER_ORDER[(cur_idx + step) % total]
        if CHARACTERS[cand_cid]["crest"] not in other_crests:
            team_ids[slot_idx] = cand_cid
            return


def get_team_slot_rects():
    """タイトル画面における1P・2P各キャラ枠のRect一覧を返す（描画・クリック判定共通）"""
    bw = 530
    p1_bx = 50
    p2_bx = WIDTH - 580
    p1_rects = [pygame.Rect(p1_bx + 12, 212 + i * 52, bw - 24, 44) for i in range(TEAM_SIZE)]
    p2_rects = [pygame.Rect(p2_bx + 12, 212 + i * 52, bw - 24, 44) for i in range(TEAM_SIZE)]
    return p1_rects, p2_rects


class SkillCard:
    def __init__(self, char_id, skill_key):
        self.char_id = char_id
        self.skill_key = skill_key  # "basic" / "sp1" / "sp2"

    @property
    def char_data(self):
        return CHARACTERS[self.char_id]

    @property
    def skill_data(self):
        return self.char_data["skills"][self.skill_key]

    @property
    def name(self):
        return self.skill_data["name"]

    @property
    def crest(self):
        return self.char_data["crest"]

    @property
    def card_id(self):
        """ルール上の識別ID（treat_as指定時はそのスキルキーとして扱い、キャラID付きで一意化）"""
        effective_key = self.skill_data.get("treat_as", self.skill_key)
        return f"{self.char_id}:{effective_key}"


class Player:
    def __init__(self, pid, x, y, color, key_map, skill_keys, smash_key, img, team_ids, is_cpu=False, skin_map=None):
        self.pid = pid
        self.x = float(x)
        self.y = float(y)
        self.vx = 0.0
        self.vy = 0.0
        self.base_radius = PLAYER_RADIUS
        self.color = color
        self.key_map = key_map
        self.skill_keys = skill_keys
        self.smash_key = smash_key
        self.img = img
        self.team_ids = sanitize_team(team_ids)
        self.skin_map = dict(skin_map) if skin_map else {}  # 例: {"Giant": "default"}
        self.is_cpu = is_cpu

        # ステータス
        self.hp = float(MAX_HP)
        self.stamina = MAX_STAMINA
        self.is_broken = False
        self.stun_timer = 0.0
        self.hit_cooldown_timer = 0.0

        # クールダウン
        self.skill_cooldown = 0.0

        # 共通Smashゲージ＆ストック
        self.smash_st_meter = 0.0
        self.smash_stacks = 0

        # 時限バフ・相手からのデバフ・遅延フェーズキュー・瞬間エフェクトキュー
        self.buffs = []
        self.debuffs = []
        self.pending_phases = []
        self.active_vfx = []  # ワンショット演出用: {"vfx", "source", "skin", "x", "y", "rem", "dur", "follow"}

        # Impact（高速突進パンチ＆自動帰還）用ステート
        self.impact_state = None  # None / "dash" / "return"
        self.impact_timer = 0.0
        self.impact_params = {}
        self.impact_return_dur = 0.2
        self.impact_return_start_x = 0.0
        self.impact_return_target_x = 0.0
        self.rush_slot_idx = None
        self.rush_total_dur = 4.0
        self.rush_hp_pct_used = False

        # デッキ・スロット初期化（編成3キャラの基本スキルを初手3枠に配置）
        self.slots = [SkillCard(cid, "basic") for cid in self.team_ids]
        self.deck = []

        self.cpu_skill_think_timer = 0.8

    def get_skin(self, char_id):
        return self.skin_map.get(char_id, "default")

    @property
    def is_stunned(self):
        return self.stun_timer > 0

    @property
    def is_incapacitated(self):
        return self.is_broken or self.is_stunned

    @property
    def is_impact_locked(self):
        return self.impact_state is not None

    def start_impact_dash(self, params, source_id="unknown"):
        self.impact_state = "dash"
        self.impact_timer = float(params.get("dur", 0.35))
        self.impact_params = dict(params, source_id=source_id)
        self.hit_cooldown_timer = 0.0  # 突進パンチがクールダウンで不発しないようリセット
        self.spawn_vfx(source_id, source_id=source_id, dur=0.35, follow=True)

    def start_impact_return(self):
        ret_dur = float(self.impact_params.get("return_dur", 0.5))
        self.impact_state = "return"
        self.impact_timer = ret_dur
        self.impact_return_dur = max(0.01, ret_dur)
        self.impact_return_start_x = self.x
        r = self.base_radius
        if self.pid == 1:
            self.impact_return_target_x = min(self.x, P1_ZONE_RIGHT - r)
        else:
            self.impact_return_target_x = max(self.x, P2_ZONE_LEFT + r)
        self.vx = 0.0
        self.vy = 0.0

    @property
    def break_remaining_sec(self):
        if not self.is_broken:
            return 0.0
        rate = STAMINA_REGEN_PER_SEC * BREAK_REGEN_MULTIPLIER
        return max(0.0, (MAX_STAMINA - self.stamina) / rate) if rate > 0 else 0.0

    @property
    def rush_remaining_sec(self):
        rems = [b["rem"] for b in self.buffs if b["type"] == "impact_mode"]
        return max(rems) if rems else 0.0

    def _get_max_buff(self, btype, default=1.0):
        vals = [b["val"] for b in self.buffs if b["type"] == btype]
        return max(vals) if vals else default

    def _get_min_buff(self, btype, default=1.0):
        vals = [b["val"] for b in self.buffs if b["type"] == btype]
        return min(vals) if vals else default

    def _get_sum_buff(self, btype, default=0.0):
        return sum(b["val"] for b in self.buffs if b["type"] == btype) + default

    def _has_buff(self, btype):
        return any(b["type"] == btype and b["val"] for b in self.buffs)

    def has_buff_id(self, buff_id):
        return any(b.get("id") == buff_id for b in self.buffs)

    def get_active_buff_vfx(self):
        """現在継続中のバフに紐づく演出キー一覧を重複なしで返す"""
        seen = set()
        result = []
        for b in self.buffs:
            key = b.get("vfx")
            if key and key not in seen:
                seen.add(key)
                result.append(key)
        return result

    def spawn_vfx(self, vfx_key, source_id="unknown", dur=0.45, follow=True):
        """発動時の瞬間エフェクト（ワンショットVFX）を登録する"""
        char_id = source_id.split(":")[0] if ":" in source_id else ""
        self.active_vfx.append({
            "vfx": vfx_key,
            "source": source_id,
            "skin": self.get_skin(char_id) if char_id else "default",
            "x": self.x,
            "y": self.y,
            "rem": float(dur),
            "dur": float(dur),
            "follow": follow,
        })

    @property
    def radius(self):
        return self.base_radius * self._get_max_buff("size_mult", 1.0)

    @property
    def barrier_radius(self):
        mult = self._get_max_buff("barrier_mult", 0.0)
        return self.base_radius * mult if mult > 0 else 0.0

    @property
    def hit_radius(self):
        """巨大化・バリアを含めた実際の当たり判定半径"""
        return max(self.radius, self.barrier_radius)

    @property
    def current_atk(self):
        atk = BASE_ATK + self._get_sum_buff("atk_add", 0.0)
        atk *= self._get_max_buff("atk_mult", 1.0)
        return int(round(atk))

    @property
    def current_speed(self):
        if self.is_stunned:
            return 0.0
        spd = PLAYER_BASE_SPEED
        if self.is_broken:
            spd *= BREAK_SPEED_MULTIPLIER
        else:
            spd *= self._get_max_buff("speed_mult", 1.0)
            for d in self.debuffs:
                if d["type"] == "speed_mult":
                    spd *= d["val"]
        return spd

    def consume_stamina(self, amount):
        if amount <= 0:
            return
        actual = min(self.stamina, float(amount))
        self.stamina -= float(amount)

        # ST消費量をSmashゲージへ加算（最大ストック未満のとき）
        if self.smash_stacks < SMASH_MAX_STACKS and actual > 0:
            self.smash_st_meter += actual
            while self.smash_st_meter >= SMASH_ST_COST and self.smash_stacks < SMASH_MAX_STACKS:
                self.smash_st_meter -= SMASH_ST_COST
                self.smash_stacks += 1
            if self.smash_stacks >= SMASH_MAX_STACKS:
                self.smash_st_meter = 0.0

        if self.stamina <= 0:
            self.stamina = 0.0
            if not self._has_buff("no_break"):
                self.is_broken = True

    def use_smash(self, ball):
        if self.is_incapacitated or self.is_impact_locked:
            return
        if self.smash_stacks <= 0:
            return
        self.smash_stacks -= 1
        ball.activate_smash(self.pid)
        self.spawn_vfx("common:smash", source_id="common:smash", dur=0.35, follow=True)

    def update_state_and_velocity(self, dt, keys, ball, opponent):
        if self.hit_cooldown_timer > 0:
            self.hit_cooldown_timer = max(0.0, self.hit_cooldown_timer - dt)
        if self.stun_timer > 0:
            self.stun_timer = max(0.0, self.stun_timer - dt)
        if self.skill_cooldown > 0:
            self.skill_cooldown = max(0.0, self.skill_cooldown - dt)

        remaining_phases = []
        for item in self.pending_phases:
            item["rem"] -= dt
            if item["rem"] <= 0:
                self._execute_phase(item["phase"], ball, opponent, item.get("source_id", "unknown"), slot_idx=item.get("slot_idx"))
            else:
                remaining_phases.append(item)
        self.pending_phases = remaining_phases

        hp_regen = self._get_sum_buff("hp_regen_per_sec", 0.0)
        if hp_regen > 0 and self.hp > 0:
            self.hp = min(float(MAX_HP), self.hp + hp_regen * dt)

        self.buffs = [dict(b, rem=b["rem"] - dt) for b in self.buffs if b["rem"] - dt > 0]
        if not self._has_buff("impact_mode"):
            self.rush_slot_idx = None
            self.rush_hp_pct_used = False
        self.debuffs = [dict(d, rem=d["rem"] - dt) for d in self.debuffs if d["rem"] - dt > 0]

        next_vfx = []
        for fx in self.active_vfx:
            rem = fx["rem"] - dt
            if rem > 0:
                fx_copy = dict(fx, rem=rem)
                if fx_copy.get("follow", True):
                    fx_copy["x"] = self.x
                    fx_copy["y"] = self.y
                next_vfx.append(fx_copy)
        self.active_vfx = next_vfx

        if self.is_cpu:
            self._cpu_update_skills(dt, ball, opponent)

        # Break中は指定倍率で高速回復し、MAX到達で自動解除（解除時の強制全回復はなし）
        if self.is_broken:
            self.stamina = min(MAX_STAMINA, self.stamina + STAMINA_REGEN_PER_SEC * BREAK_REGEN_MULTIPLIER * dt)
            if self.stamina >= MAX_STAMINA:
                self.stamina = MAX_STAMINA
                self.is_broken = False
        else:
            if self.stamina < MAX_STAMINA:
                regen_mult = self._get_max_buff("st_regen_mult", 1.0)
                self.stamina = min(MAX_STAMINA, self.stamina + STAMINA_REGEN_PER_SEC * regen_mult * dt)

        if self.impact_state == "dash":
            if self.is_incapacitated:
                self.start_impact_return()
            else:
                self.impact_timer -= dt
                if self.impact_timer <= 0.0:
                    self.start_impact_return()
                else:
                    dx = ball.x - self.x
                    dy = ball.y - self.y
                    dist = math.hypot(dx, dy)
                    dash_spd = PLAYER_BASE_SPEED * float(self.impact_params.get("speed_mult", 3.0))
                    if dist > 1.0:
                        self.vx = (dx / dist) * dash_spd
                        self.vy = (dy / dist) * dash_spd
                    else:
                        self.vx = 0.0
                        self.vy = 0.0
        elif self.impact_state == "return":
            self.impact_timer -= dt
            progress = 1.0 - max(0.0, self.impact_timer) / self.impact_return_dur
            self.x = self.impact_return_start_x + (self.impact_return_target_x - self.impact_return_start_x) * progress
            self.vx = 0.0
            self.vy = 0.0
            if self.impact_timer <= 0.0:
                self.impact_state = None
                self.x = self.impact_return_target_x
                self.clamp_position()
        else:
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

            spd = self.current_speed
            if spd > 0 and (dx != 0 or dy != 0):
                length = math.hypot(dx, dy)
                self.vx = (dx / length) * spd
                self.vy = (dy / length) * spd
            else:
                self.vx = 0.0
                self.vy = 0.0

    def update_move_only(self, dt, keys):
        """カウントダウン中の位置調整専用（スキル・ST・バフは進行させない）"""
        if self.is_cpu:
            self.vx = 0.0
            self.vy = 0.0
            return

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
            self.vx = (dx / length) * PLAYER_BASE_SPEED
            self.vy = (dy / length) * PLAYER_BASE_SPEED
            self.move_step(dt)
        else:
            self.vx = 0.0
            self.vy = 0.0

    def move_step(self, sub_dt):
        self.x += self.vx * sub_dt
        self.y += self.vy * sub_dt
        self.clamp_position()

    def clamp_position(self):
        # 巨大化・バリア時でも可動域が変わらないよう、基本半径基準で各プレイヤー自陣1/3エリアに制限
        # ※Impact突進・帰還中のみ、中央の中立エリア（相手陣地の手前まで）へ踏み込み可能
        r = self.base_radius
        self.y = max(FIELD_TOP + r, min(FIELD_BOTTOM - r, self.y))
        if self.impact_state in ("dash", "return"):
            if self.pid == 1:
                self.x = max(FIELD_LEFT + r + 30, min(P2_ZONE_LEFT - r, self.x))
            else:
                self.x = max(P1_ZONE_RIGHT + r, min(FIELD_RIGHT - r - 30, self.x))
        else:
            if self.pid == 1:
                self.x = max(FIELD_LEFT + r + 30, min(P1_ZONE_RIGHT - r, self.x))
            else:
                self.x = max(P2_ZONE_LEFT + r, min(FIELD_RIGHT - r - 30, self.x))

    def _cpu_get_move(self, ball):
        right_limit = FIELD_RIGHT - self.base_radius - 30
        left_limit = P2_ZONE_LEFT + self.base_radius
        home_x = FIELD_RIGHT - 90
        center_y = (FIELD_TOP + FIELD_BOTTOM) / 2

        if ball.x >= self.x - 10:
            target_x = right_limit
            safe_dist = self.base_radius + ball.radius + 28
            if abs(ball.y - self.y) < safe_dist:
                target_y = ball.y + safe_dist if ball.y < center_y else ball.y - safe_dist
            else:
                target_y = self.y
        elif ball.vx > 0 or ball.x > P2_ZONE_LEFT:
            target_y = ball.y
            if ball.x > P2_ZONE_LEFT and ball.x < self.x - 15:
                target_x = max(left_limit, ball.x + 15)
            else:
                target_x = home_x
        else:
            target_x = home_x
            target_y = center_y + (ball.y - center_y) * 0.4

        dx = target_x - self.x
        dy = target_y - self.y
        return (0.0 if abs(dx) < 8 else dx), (0.0 if abs(dy) < 8 else dy)

    def _cpu_update_skills(self, dt, ball, opponent):
        if self.is_stunned or self.is_impact_locked:
            return

        # 共通Smashが溜まっており、ボールが1P側へ飛んでいるときに割り込み発動
        if not self.is_broken and self.smash_stacks > 0 and not ball.is_smashed and ball.vx < 0:
            self.use_smash(ball)
            return

        # Rush継続中は、ボールが射程内に入ったら手動RUSH!ボタンを押して突進パンチ
        if not self.is_broken and self.rush_slot_idx is not None and self._has_buff("impact_mode") and self.hit_cooldown_timer <= 0.0:
            in_reach = ball.x >= P1_ZONE_RIGHT + ball.radius and (ball.vx >= 0 or ball.x >= P2_ZONE_LEFT)
            already_punched_by_me = ball.is_impact and ball.impact_owner == self.pid
            if in_reach and not already_punched_by_me:
                self.use_skill(self.rush_slot_idx, ball, opponent)
                return

        if self.skill_cooldown > 0:
            return

        self.cpu_skill_think_timer -= dt
        if self.cpu_skill_think_timer > 0:
            return
        self.cpu_skill_think_timer = random.uniform(0.4, 0.85)

        if self.is_broken:
            for i, card in enumerate(self.slots):
                if card and card.skill_data.get("usable_while_broken", False):
                    self.use_skill(i, ball, opponent)
                    return
            return

        for i, card in enumerate(self.slots):
            if card and card.crest == "heal" and self.hp <= MAX_HP - 25:
                has_stun = any(p.get("stun", 0) > 0 for p in card.skill_data.get("phases", []))
                if not has_stun or ball.x < P2_ZONE_LEFT:
                    self.use_skill(i, ball, opponent)
                    return

        candidates = []
        for i, card in enumerate(self.slots):
            if card is None:
                continue
            phases = card.skill_data.get("phases", [])
            has_stun = any(p.get("stun", 0) > 0 for p in phases)
            if has_stun and ball.x > P2_ZONE_LEFT:
                continue
            has_impact = any("impact_dash" in p.get("instant", {}) for p in phases)
            if has_impact and ball.x < P1_ZONE_RIGHT:
                continue
            candidates.append(i)

        if candidates:
            self.use_skill(random.choice(candidates), ball, opponent)

    def on_ball_hit(self, extra_stamina_cost=0.0):
        # 当たり判定が消えるのは Break 中のみ（スタン中は壁として弾き、STも消費する）
        if self.hit_cooldown_timer > 0 or self.is_broken:
            return False
        self.hit_cooldown_timer = HIT_COOLDOWN

        st_gain = self._get_sum_buff("on_hit_st_gain", 0.0)
        if st_gain > 0:
            self.stamina = min(MAX_STAMINA, self.stamina + st_gain)

        if not self._has_buff("no_st_cost"):
            cost_mult = self._get_min_buff("st_cost_mult", 1.0)
            self.consume_stamina((STAMINA_COST_ON_HIT + extra_stamina_cost) * cost_mult)
        return True

    def _resolve_card_on_draw(self, card):
        """引いた直後のカード変化（例：《Build Up》保持中に Build Up を引くと Quick Punch へ変化）"""
        transform = card.skill_data.get("on_draw_transform")
        if transform and self.has_buff_id(transform["if_has_buff"]):
            to_cid, to_skey = transform["to"]
            return SkillCard(to_cid, to_skey)
        return card

    def draw_card(self, used_card_id=None, exclude_slot_idx=None):
        hand_ids = {
            c.card_id
            for i, c in enumerate(self.slots)
            if c is not None and i != exclude_slot_idx
        }

        if self.deck:
            # カードID（treat_as 考慮）で重複判定を行う
            indexed_cards = list(enumerate(self.deck))

            # 1. 手札になく、かつ直前に使用していない card_id
            candidates = [
                (i, c) for i, c in indexed_cards
                if c.card_id not in hand_ids and c.card_id != used_card_id
            ]
            # 2. フォールバック：手札にない card_id
            if not candidates:
                candidates = [
                    (i, c) for i, c in indexed_cards
                    if c.card_id not in hand_ids
                ]
            # 3. フォールバック：直前に使用していない card_id
            if not candidates:
                candidates = [
                    (i, c) for i, c in indexed_cards
                    if c.card_id != used_card_id
                ]
            # 4. 最終手段：山札すべてから選択
            if not candidates:
                candidates = indexed_cards

            deck_idx, drawn_card = random.choice(candidates)
            self.deck.pop(deck_idx)
        else:
            # 山札が空の場合の補充（基本スキルから同様に重複を避けて選択）
            basic_pool = [SkillCard(cid, "basic") for cid in self.team_ids]
            candidates = [
                c for c in basic_pool
                if c.card_id not in hand_ids and c.card_id != used_card_id
            ]
            if not candidates:
                candidates = [c for c in basic_pool if c.card_id not in hand_ids]
            if not candidates:
                candidates = [c for c in basic_pool if c.card_id != used_card_id]
            drawn_card = random.choice(candidates if candidates else basic_pool)

        # 引いた直後にドロー時変化を適用する
        return self._resolve_card_on_draw(drawn_card)

    def use_skill(self, slot_idx, ball, opponent):
        if slot_idx < 0 or slot_idx >= len(self.slots):
            return
        if self.is_stunned or self.is_impact_locked:
            return

        # Rush継続中に対象スロットを押した場合は、CD中でも引いたカードではなくRUSH!（突進パンチ）を発動
        if self.rush_slot_idx == slot_idx and self._has_buff("impact_mode"):
            if not self.is_broken and self.hit_cooldown_timer <= 0.0:
                impact_buff = next((b for b in self.buffs if b["type"] == "impact_mode"), None)
                if impact_buff:
                    self.start_impact_dash(impact_buff["val"], source_id=impact_buff.get("source", "impact:mode"))
            return

        card = self.slots[slot_idx]
        if card is None:
            return

        sdata = card.skill_data
        if self.skill_cooldown > 0:
            return

        if self.is_broken and not sdata.get("usable_while_broken", False):
            return

        used_card_id = card.card_id

        source_id = f"{card.char_id}:{card.skill_key}"
        for phase in sdata.get("phases", []):
            delay = phase.get("delay", 0.0)
            if delay <= 0:
                self._execute_phase(phase, ball, opponent, source_id, slot_idx=slot_idx)
            else:
                self.pending_phases.append({"rem": delay, "phase": phase, "source_id": source_id, "slot_idx": slot_idx})

        for cid, skey in sdata.get("add_cards", []):
            self.deck.append(SkillCard(cid, skey))
        rand_pool = sdata.get("add_random_one_of", [])
        if rand_pool:
            cid, skey = random.choice(rand_pool)
            self.deck.append(SkillCard(cid, skey))

        self.slots[slot_idx] = self.draw_card(
            used_card_id=used_card_id,
            exclude_slot_idx=slot_idx,
        )
        cd = sdata.get("cd", 5.0)
        if cd > 0:
            self.skill_cooldown = max(self.skill_cooldown, cd)

    def _execute_phase(self, phase, ball, opponent, source_id="unknown", slot_idx=None):
        if "stun" in phase:
            self.stun_timer = max(self.stun_timer, phase["stun"])

        # 瞬間エフェクト（フェーズ明示指定 or 即時効果発動時の自動トリガー）
        vfx_spec = phase.get("vfx")
        if isinstance(vfx_spec, str):
            self.spawn_vfx(vfx_spec, source_id=source_id)
        elif isinstance(vfx_spec, dict):
            self.spawn_vfx(
                vfx_spec.get("key", source_id),
                source_id=source_id,
                dur=vfx_spec.get("dur", 0.45),
                follow=vfx_spec.get("follow", True),
            )
        elif phase.get("instant"):
            self.spawn_vfx(source_id, source_id=source_id, dur=0.40, follow=True)

        inst = phase.get("instant", {})
        if inst:
            if "heal_hp" in inst:
                amt = inst["heal_hp"]
                if "heal_hp_low" in inst and self.hp <= inst.get("low_hp_threshold", 60):
                    amt = inst["heal_hp_low"]
                self.hp = min(float(MAX_HP), self.hp + amt)

            if "recover_st" in inst:
                val = inst["recover_st"]
                if val == "full":
                    self.stamina = MAX_STAMINA
                else:
                    self.stamina = min(MAX_STAMINA, self.stamina + float(val))

            if "consume_st" in inst:
                self.consume_stamina(inst["consume_st"])

            if inst.get("cure_break"):
                self.is_broken = False

            if inst.get("cleanse_debuffs"):
                self.debuffs.clear()

            if "ball_redirect" in inst:
                ball.redirect(self, inst["ball_redirect"])

            if "impact_dash" in inst:
                self.start_impact_dash(inst["impact_dash"], source_id=source_id)

        char_id = source_id.split(":")[0] if ":" in source_id else ""
        skin_id = self.get_skin(char_id) if char_id else "default"

        for b in phase.get("buffs", []):
            bid = b.get("id", source_id)
            btype = b["type"]
            dur = b["dur"]
            val = b["val"]
            if not b.get("stackable", False):
                # 同ソース・同効果のみ継続時間を新しい方へ更新（別スキルのバフは維持）
                self.buffs = [x for x in self.buffs if not (x.get("id") == bid and x["type"] == btype)]
            self.buffs.append({
                "id": bid,
                "source": source_id,
                "vfx": b.get("vfx", source_id),
                "skin": skin_id,
                "type": btype,
                "val": val,
                "rem": dur,
                "dur": dur,
            })
            if btype == "impact_mode" and slot_idx is not None:
                self.rush_slot_idx = slot_idx
                self.rush_total_dur = max(0.01, float(dur))
                self.rush_hp_pct_used = False

        for d in phase.get("enemy_debuffs", []):
            did = d.get("id", source_id)
            dtype = d["type"]
            dur = d["dur"]
            val = d["val"]
            if not d.get("stackable", False):
                opponent.debuffs = [x for x in opponent.debuffs if not (x.get("id") == did and x["type"] == dtype)]
            opponent.debuffs.append({
                "id": did,
                "source": source_id,
                "vfx": d.get("vfx", source_id),
                "skin": skin_id,
                "type": dtype,
                "val": val,
                "rem": dur,
            })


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
        self.impact_owner = None
        self.impact_bonus_atk = 0.0
        self.impact_hp_pct = 0.0

    @property
    def is_smashed(self):
        return self.smash_owner is not None

    @property
    def is_impact(self):
        return self.impact_owner is not None

    def clear_impact(self):
        self.impact_owner = None
        self.impact_bonus_atk = 0.0
        self.impact_hp_pct = 0.0

    def redirect(self, player, mode):
        dx = self.x - player.x
        dy = self.y - player.y
        dist = math.hypot(dx, dy)
        if dist == 0:
            nx, ny = (1.0 if player.pid == 1 else -1.0), 0.0
        else:
            nx, ny = dx / dist, dy / dist

        if mode == "toward":
            nx, ny = -nx, -ny

        cur_spd = math.hypot(self.vx, self.vy)
        if cur_spd < BALL_BASE_SPEED:
            cur_spd = BALL_BASE_SPEED
        self.vx = nx * cur_spd
        self.vy = ny * cur_spd

    def activate_smash(self, owner_pid):
        cur_spd = math.hypot(self.vx, self.vy)
        if cur_spd == 0:
            self.vx = BALL_BASE_SPEED if owner_pid == 1 else -BALL_BASE_SPEED
            self.vy = 0.0
            cur_spd = BALL_BASE_SPEED

        self.vx = (self.vx / cur_spd) * (BALL_BASE_SPEED * SMASH_SPEED_MULT)
        self.vy = (self.vy / cur_spd) * (BALL_BASE_SPEED * SMASH_SPEED_MULT)
        self.smash_owner = owner_pid

    def clear_smash(self):
        if self.is_smashed:
            spd = math.hypot(self.vx, self.vy)
            if spd > 0:
                self.vx = (self.vx / spd) * BALL_BASE_SPEED
                self.vy = (self.vy / spd) * BALL_BASE_SPEED
            self.smash_owner = None

    def move_and_collide_step(self, sub_dt, p1, p2):
        self.x += self.vx * sub_dt
        self.y += self.vy * sub_dt

        r = self.radius
        if self.y - r <= FIELD_TOP:
            self.y = FIELD_TOP + r
            self.vy = abs(self.vy)
        elif self.y + r >= FIELD_BOTTOM:
            self.y = FIELD_BOTTOM - r
            self.vy = -abs(self.vy)

        # プレイヤーとの衝突判定（Break中のみすり抜け、スタン中は当たり判定あり）
        for p, opponent in ((p1, p2), (p2, p1)):
            if p.is_broken:
                continue

            hit_p_rad = p.hit_radius
            dx = self.x - p.x
            dy = self.y - p.y
            dist = math.hypot(dx, dy)
            min_dist = r + hit_p_rad

            if dist < min_dist:
                extra_cost = opponent._get_sum_buff("extra_st_dmg", 0.0)
                if self.is_smashed and self.smash_owner == opponent.pid:
                    extra_cost += SMASH_EXTRA_ST_DMG

                if p.impact_state == "dash":
                    # Impactパンチ：位置取り依存（上から突っ込めば斜め下、下からなら斜め上、真横なら正面）で相手陣地へ高速返球
                    dir_x = 1.0 if p.pid == 1 else -1.0
                    y_ratio = (dy / dist) if dist > 0 else 0.0
                    y_ratio = max(-1.0, min(1.0, y_ratio))
                    aim_rad = math.radians(28.0) * y_ratio
                    nx = dir_x * math.cos(aim_rad)
                    ny = math.sin(aim_rad)

                    self.x = p.x + nx * (min_dist + 1.0)
                    self.y = p.y + ny * (min_dist + 1.0)

                    if p.impact_params.get("no_st_cost", False):
                        p.hit_cooldown_timer = HIT_COOLDOWN
                    else:
                        p.on_ball_hit(extra_cost)
                    self.clear_smash()

                    ball_spd_mult = float(p.impact_params.get("ball_speed_mult", 1.5))
                    self.impact_owner = p.pid
                    hp_pct = float(p.impact_params.get("hp_pct_dmg", 0.0))
                    hp_pct_once = bool(p.impact_params.get("hp_pct_once", False))
                    if hp_pct > 0.0 and (not hp_pct_once or not p.rush_hp_pct_used):
                        self.impact_hp_pct = hp_pct
                        self.impact_bonus_atk = float(p.impact_params.get("hp_pct_bonus_atk", 0.0))
                        if hp_pct_once:
                            p.rush_hp_pct_used = True
                    else:
                        self.impact_hp_pct = 0.0
                        self.impact_bonus_atk = float(p.impact_params.get("bonus_atk", 20.0))
                    self.vx = nx * BALL_BASE_SPEED * ball_spd_mult
                    self.vy = ny * BALL_BASE_SPEED * ball_spd_mult

                    p.spawn_vfx("impact:hit", source_id=p.impact_params.get("source_id", "impact:hit"), dur=0.35, follow=False)
                    p.start_impact_return()
                else:
                    if dist == 0:
                        nx, ny = (1.0 if p.pid == 1 else -1.0), 0.0
                    else:
                        nx, ny = dx / dist, dy / dist

                    self.x = p.x + nx * (min_dist + 0.5)
                    self.y = p.y + ny * (min_dist + 0.5)

                    cur_spd = math.hypot(self.vx, self.vy)
                    if cur_spd == 0:
                        cur_spd = BALL_BASE_SPEED
                    self.vx = nx * cur_spd
                    self.vy = ny * cur_spd

                    if p.on_ball_hit(extra_cost):
                        self.clear_smash()
                        self.clear_impact()
                        self.vx = nx * BALL_BASE_SPEED
                        self.vy = ny * BALL_BASE_SPEED

        if self.x - r <= FIELD_LEFT:
            self.x = FIELD_LEFT + r
            self.vx = abs(self.vx)
            self._damage_castle(target_player=p1, attacker=p2)
            self.clear_smash()
            if self.is_impact:
                self.clear_impact()
                spd = math.hypot(self.vx, self.vy)
                if spd > 0:
                    self.vx = (self.vx / spd) * BALL_BASE_SPEED
                    self.vy = (self.vy / spd) * BALL_BASE_SPEED

        elif self.x + r >= FIELD_RIGHT:
            self.x = FIELD_RIGHT - r
            self.vx = -abs(self.vx)
            self._damage_castle(target_player=p2, attacker=p1)
            self.clear_smash()
            if self.is_impact:
                self.clear_impact()
                spd = math.hypot(self.vx, self.vy)
                if spd > 0:
                    self.vx = (self.vx / spd) * BALL_BASE_SPEED
                    self.vy = (self.vy / spd) * BALL_BASE_SPEED

        if self.y - r < FIELD_TOP:
            self.y = FIELD_TOP + r
        elif self.y + r > FIELD_BOTTOM:
            self.y = FIELD_BOTTOM - r

        # 壁・城際でのサンドイッチ押し戻し（Break中のみスキップ）
        for p in (p1, p2):
            if p.is_broken:
                continue
            hit_p_rad = p.hit_radius
            dx = p.x - self.x
            dy = p.y - self.y
            dist = math.hypot(dx, dy)
            min_dist = r + hit_p_rad
            if dist < min_dist:
                if dist == 0:
                    nx, ny = (-1.0 if p.pid == 1 else 1.0), 0.0
                else:
                    nx, ny = dx / dist, dy / dist
                p.x = self.x + nx * (min_dist + 0.5)
                p.y = self.y + ny * (min_dist + 0.5)
                p.clamp_position()

    def _damage_castle(self, target_player, attacker):
        dmg = float(attacker.current_atk)
        if self.is_impact and self.impact_owner == attacker.pid:
            dmg += self.impact_bonus_atk
        if self.is_smashed and self.smash_owner == attacker.pid:
            dmg *= SMASH_DMG_MULT
        # 残HP割合ダメージはSmash倍率の計算外として加算
        if self.is_impact and self.impact_owner == attacker.pid and self.impact_hp_pct > 0.0:
            dmg += target_player.hp * self.impact_hp_pct
        target_player.hp = max(0.0, target_player.hp - dmg)


def draw_player_vfx(screen, p):
    """
    キャラ固有エフェクトの描画フック（コート内クリップ中に呼ばれる）。
    - 継続エフェクトは p.get_active_buff_vfx()（例: "Giant:basic", "Socho:basic", "MPSweeper:basic"）で分岐可能
    - 瞬間エフェクトは p.active_vfx（例: "Priest:basic", "Socho:sp1", "common:smash"）で分岐可能
    """
    pos = (int(p.x), int(p.y))
    r_int = int(p.radius)

    # 1. 継続エフェクト（バフ由来）
    # ※今後キャラ固有の演出を追加する場合は active_vfx_keys のキーで分岐させる
    active_vfx_keys = p.get_active_buff_vfx()
    _ = active_vfx_keys  # 将来のキャラ固有分岐用フック

    if p.barrier_radius > p.radius:
        pygame.draw.circle(screen, PURPLE, pos, int(p.barrier_radius), 3)

    if p.impact_state == "dash":
        pygame.draw.circle(screen, ORANGE, pos, r_int + 7, 4)
    elif p.impact_state == "return":
        pygame.draw.circle(screen, GRAY, pos, r_int + 5, 2)
    elif p._has_buff("impact_mode") and not p.is_incapacitated:
        pygame.draw.circle(screen, ORANGE, pos, r_int + 6, 3)

    if not p.is_incapacitated:
        if p.current_atk > BASE_ATK:
            pygame.draw.circle(screen, RED, pos, r_int + 5, 2)
        if p._get_max_buff("speed_mult", 1.0) > 1.0:
            pygame.draw.circle(screen, CYAN, pos, r_int + 9, 2)
        if p.debuffs:
            pygame.draw.circle(screen, YELLOW, pos, r_int + 12, 2)

    # 2. 瞬間エフェクト（ワンショットVFX由来）
    for fx in p.active_vfx:
        progress = 1.0 - (fx["rem"] / max(0.001, fx["dur"]))
        fx_pos = (int(fx["x"]), int(fx["y"]))
        vfx_key = fx["vfx"]

        # デフォルトの波紋リング（vfx_key ごとに専用演出へ差し替え可能）
        if vfx_key == "common:smash":
            ring_col = YELLOW
        elif vfx_key == "impact:hit":
            ring_col = ORANGE
        else:
            cid = vfx_key.split(":")[0] if ":" in vfx_key else ""
            crest = CHARACTERS.get(cid, {}).get("crest")
            ring_col = CREST_COLORS.get(crest, WHITE)

        ring_r = int(p.base_radius + progress * 42)
        pygame.draw.circle(screen, ring_col, fx_pos, ring_r, 2)


def draw_ball_launch_arrow(screen, ball, countdown_timer):
    """カウントダウン中、ボールの最初の射出方向をうっすら矢印で予告表示する"""
    spd = math.hypot(ball.vx, ball.vy)
    if spd <= 0:
        return

    nx = ball.vx / spd
    ny = ball.vy / spd
    px = -ny
    py = nx

    # 少し脈動させて視認性を高める（うっすら半透明）
    pulse = 0.5 + 0.5 * math.sin(countdown_timer * math.pi * 2.0)
    alpha = int(75 + 55 * pulse)

    start_dist = ball.radius + 10
    shaft_len = 86
    head_len = 26
    shaft_half_w = 5
    head_half_w = 15

    sx = ball.x + nx * start_dist
    sy = ball.y + ny * start_dist
    ex = sx + nx * shaft_len
    ey = sy + ny * shaft_len
    tip_x = ex + nx * head_len
    tip_y = ey + ny * head_len

    # 矢印ポリゴン（軸＋先端の三角形を一体化）
    points = [
        (sx + px * shaft_half_w, sy + py * shaft_half_w),
        (ex + px * shaft_half_w, ey + py * shaft_half_w),
        (ex + px * head_half_w, ey + py * head_half_w),
        (tip_x, tip_y),
        (ex - px * head_half_w, ey - py * head_half_w),
        (ex - px * shaft_half_w, ey - py * shaft_half_w),
        (sx - px * shaft_half_w, sy - py * shaft_half_w),
    ]

    arrow_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    pygame.draw.polygon(arrow_surf, (255, 235, 130, alpha), points)
    pygame.draw.polygon(arrow_surf, (255, 255, 255, min(255, alpha + 35)), points, 2)
    screen.blit(arrow_surf, (0, 0))


def draw_countdown_overlay(screen, font_xl, text, color, scale=1.0, alpha=255):
    """試合開始前の 3, 2, 1, GO! をコート中央に大きく表示する"""
    center_y = (FIELD_TOP + FIELD_BOTTOM) // 2
    shadow_surf = font_xl.render(text, True, BLACK)
    main_surf = font_xl.render(text, True, color)

    if abs(scale - 1.0) > 0.01:
        w = max(1, int(main_surf.get_width() * scale))
        h = max(1, int(main_surf.get_height() * scale))
        shadow_surf = pygame.transform.smoothscale(shadow_surf, (w, h))
        main_surf = pygame.transform.smoothscale(main_surf, (w, h))

    if alpha < 255:
        shadow_surf.set_alpha(alpha)
        main_surf.set_alpha(alpha)

    cx = CENTER_X - main_surf.get_width() // 2
    cy = center_y - main_surf.get_height() // 2
    screen.blit(shadow_surf, (cx + 4, cy + 4))
    screen.blit(main_surf, (cx, cy))


def draw_title_and_team_select(screen, font_xs, font_s, font_m, font_l, use_jp, p2_is_cpu, team1, team2):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 200))
    screen.blit(overlay, (0, 0))

    title_txt = font_l.render("AIR HOCKEY SKILL BATTLE", True, WHITE)
    screen.blit(title_txt, (CENTER_X - title_txt.get_width() // 2, 24))

    if use_jp:
        mode_str = "2Pモード: [ CPU対戦 ] （Cキーで対人切替）" if p2_is_cpu else "2Pモード: [ 対人戦 (IJKL / 7890) ] （CキーでCPU切替）"
        start_str = "▶ [SPACE] または [ENTER] キーで対戦スタート！"
        sub_str = "※ 1~3 / 7~9キー または 枠クリックでキャラ切替（同クレストは1プレイヤー1体まで）"
    else:
        mode_str = "2P Mode: [ CPU ] (Press C to toggle)" if p2_is_cpu else "2P Mode: [ HUMAN ] (Press C to toggle)"
        start_str = "Press [SPACE] or [ENTER] to START!"
        sub_str = "Press [1-3] / [7-9] or click slot to switch (Max 1 per crest)"

    mode_txt = font_m.render(mode_str, True, CYAN if p2_is_cpu else RED)
    start_txt = font_m.render(start_str, True, YELLOW)
    sub_txt = font_xs.render(sub_str, True, CYAN)

    screen.blit(mode_txt, (CENTER_X - mode_txt.get_width() // 2, 78))
    screen.blit(start_txt, (CENTER_X - start_txt.get_width() // 2, 110))
    screen.blit(sub_txt, (CENTER_X - sub_txt.get_width() // 2, 142))

    p1_rects, p2_rects = get_team_slot_rects()

    def draw_team_box(title, team_ids, keys_lbl, bx, rects, border_col):
        bw, bh = 530, 205
        pygame.draw.rect(screen, PANEL_BG, (bx, 172, bw, bh), border_radius=10)
        pygame.draw.rect(screen, border_col, (bx, 172, bw, bh), 2, border_radius=10)
        t_surf = font_s.render(title, True, border_col)
        screen.blit(t_surf, (bx + 14, 180))

        for i, cid in enumerate(team_ids):
            cdata = CHARACTERS[cid]
            ccol = CREST_COLORS.get(cdata["crest"], GRAY)
            rect = rects[i]
            pygame.draw.rect(screen, DARK_GRAY, rect, border_radius=6)
            pygame.draw.rect(screen, ccol, (rect.x, rect.y, 8, rect.height), border_radius=3)

            cname = cdata["name"] if use_jp else cdata["en_name"]
            head = font_s.render(f"[{keys_lbl[i]}] {cname} ({cdata['crest']})", True, WHITE)
            screen.blit(head, (rect.x + 14, rect.y + 4))

            switch_hint = font_xs.render("◀ 切替 ▶" if use_jp else "< Switch >", True, GRAY)
            screen.blit(switch_hint, (rect.right - switch_hint.get_width() - 10, rect.y + 6))

            b_name = cdata["skills"]["basic"]["name"]
            s1_name = cdata["skills"]["sp1"]["name"]
            s2_name = cdata["skills"]["sp2"]["name"]
            cycle_txt = font_xs.render(f"{b_name} -> {s1_name} / {s2_name}", True, YELLOW)
            screen.blit(cycle_txt, (rect.x + 14, rect.y + 24))

    draw_team_box("1P TEAM (WASD / 123 + [4]Smash)", team1, ["1", "2", "3"], 50, p1_rects, BLUE)
    draw_team_box("2P TEAM (IJKL / 789 + [0]Smash)", team2, ["7", "8", "9"], WIDTH - 580, p2_rects, RED)

    pw, ph = 1100, 140
    px, py = CENTER_X - pw // 2, 400
    pygame.draw.rect(screen, PANEL_BG, (px, py, pw, ph), border_radius=10)
    pygame.draw.rect(screen, GRAY, (px, py, pw, ph), 1, border_radius=10)

    if use_jp:
        lines = [
            "【基本ルール】 相手の城（左右の壁）にボールを当ててHP150を0にしたら勝利！移動範囲は自陣1/3エリア（中央1/3は中立エリア）。",
            "【スタミナ＆Break】 接触でST-8（回復1/秒）。ST0でBreak（速度0.1倍＆弾き不可、ST回復10倍で満タン到達時に解除）。※スタン中は判定あり",
            "【編成＆デッキ】 同じクレスト（defense/muscle/impact/speed/heal）は1プレイヤーにつき1体まで。発動すると特殊スキルが山札に追加されます。",
            "【共通Smash（4 / 0キー）】 STを50消費するごとに1層獲得（最大2層ストック）。CD中でも発動可：球速2倍・攻撃力2倍・削るST+10！",
        ]
    else:
        lines = [
            "[RULES] Hit the ball into enemy wall to reduce 150 HP to 0! Each player moves within their 1/3 zone (middle 1/3 is neutral).",
            "[STAMINA & BREAK] Hit costs 8 ST (+1/s). At 0 ST: BREAK (0.1x speed, no hitbox, 10x ST regen until full). STUN keeps hitbox.",
            "[TEAM & DECK] Max 1 character per crest (defense/muscle/impact/speed/heal). Using skills adds special cards to your deck.",
            "[COMMON SMASH (Key 4 / 0)] Gain 1 stack per 50 ST spent (max 2). Usable during CD: 2x Speed, 2x ATK, +10 ST drain!",
        ]

    for idx, line in enumerate(lines):
        col = YELLOW if idx == 3 else (CYAN if idx == 2 else WHITE)
        surf = font_xs.render(line, True, col)
        screen.blit(surf, (px + 18, py + 15 + idx * 29))


def draw_in_game_help(screen, font_xs, font_s, font_m, font_l, p1, p2, use_jp):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 210))
    screen.blit(overlay, (0, 0))

    header = "PAUSE - [SPACE] キーで試合に戻る" if use_jp else "PAUSED - Press [SPACE] to Resume"
    h_surf = font_l.render(header, True, YELLOW)
    screen.blit(h_surf, (CENTER_X - h_surf.get_width() // 2, 24))

    def draw_team_detail(label, team_ids, bx, col):
        bw, bh = 540, 500
        pygame.draw.rect(screen, PANEL_BG, (bx, 90, bw, bh), border_radius=10)
        pygame.draw.rect(screen, col, (bx, 90, bw, bh), 2, border_radius=10)
        t_surf = font_m.render(label, True, col)
        screen.blit(t_surf, (bx + 14, 98))

        for i, cid in enumerate(team_ids):
            cdata = CHARACTERS[cid]
            y = 138 + i * 145
            pygame.draw.rect(screen, DARK_GRAY, (bx + 10, y, bw - 20, 132), border_radius=6)
            cname = cdata["name"] if use_jp else cdata["en_name"]
            c_title = font_s.render(f"■ {cname} ({cdata['crest']})", True, YELLOW)
            screen.blit(c_title, (bx + 18, y + 8))

            sks = cdata["skills"]
            rows = [
                f"[基本] {sks['basic']['name']}: {sks['basic']['desc']}",
                f"[特1] {sks['sp1']['name']}: {sks['sp1']['desc']}",
                f"[特2] {sks['sp2']['name']}: {sks['sp2']['desc']}",
            ]
            for r_idx, r_txt in enumerate(rows):
                surf = font_xs.render(r_txt, True, WHITE)
                screen.blit(surf, (bx + 20, y + 36 + r_idx * 26))

    draw_team_detail("1P TEAM DETAILS", p1.team_ids, 45, BLUE)
    draw_team_detail("2P TEAM DETAILS", p2.team_ids, WIDTH - 585, RED)


async def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Air Hockey Skill Battle")
    clock = pygame.time.Clock()

    font_xs, font_s, font_m, font_l, font_xl, use_jp = setup_fonts()

    p1_img = load_image_or_none("p1.png", (PLAYER_RADIUS * 2, PLAYER_RADIUS * 2))
    p2_img = load_image_or_none("p2.png", (PLAYER_RADIUS * 2, PLAYER_RADIUS * 2))
    ball_img = load_image_or_none("ball.png", (BALL_RADIUS * 2, BALL_RADIUS * 2))
    smash_ball_img = load_image_or_none("smash.png", (BALL_RADIUS * 2, BALL_RADIUS * 2))
    smash_card_img = load_image_or_none("card_smash.png", (CARD_ART_SIZE, CARD_ART_SIZE))
    rush_card_img = load_image_or_none("card_rush.png", (CARD_ART_SIZE, CARD_ART_SIZE))

    # キャラID・スキンID・スキルキー別の正方形画像キャッシュ
    # 配置先: assets/cards/<char_id>/<skin_id>/<skill_key>.png
    card_img_cache = {}

    def get_card_img(char_id, skill_key, skin_id="default"):
        cache_key = (char_id, skin_id, skill_key)
        if cache_key not in card_img_cache:
            rel_path = os.path.join("cards", char_id, skin_id, f"{skill_key}.png")
            img = load_image_or_none(rel_path, (CARD_ART_SIZE, CARD_ART_SIZE))
            if img is None and skin_id != "default":
                fallback_path = os.path.join("cards", char_id, "default", f"{skill_key}.png")
                img = load_image_or_none(fallback_path, (CARD_ART_SIZE, CARD_ART_SIZE))
            card_img_cache[cache_key] = img
        return card_img_cache[cache_key]

    p2_is_cpu = True
    show_help_in_game = False
    team1 = sanitize_team(DEFAULT_TEAM_1P)
    team2 = sanitize_team(DEFAULT_TEAM_2P)
    skin_map1 = {}  # 将来のスキン選択用（例: {"Giant": "summer"}）
    skin_map2 = {}

    def create_game():
        p1 = Player(
            1, FIELD_LEFT + 140, (FIELD_TOP + FIELD_BOTTOM) // 2, BLUE,
            {"up": pygame.K_w, "down": pygame.K_s, "left": pygame.K_a, "right": pygame.K_d},
            [pygame.K_1, pygame.K_2, pygame.K_3],
            pygame.K_4,
            p1_img,
            team1,
            is_cpu=False,
            skin_map=skin_map1,
        )
        p2 = Player(
            2, FIELD_RIGHT - 140, (FIELD_TOP + FIELD_BOTTOM) // 2, RED,
            {"up": pygame.K_i, "down": pygame.K_k, "left": pygame.K_j, "right": pygame.K_l},
            [pygame.K_7, pygame.K_8, pygame.K_9],
            pygame.K_0,
            p2_img,
            team2,
            is_cpu=p2_is_cpu,
            skin_map=skin_map2,
        )
        ball = Ball(ball_img, smash_ball_img)
        return p1, p2, ball

    p1, p2, ball = create_game()
    state = "title"
    winner = None
    countdown_timer = 0.0
    go_banner_timer = 0.0

    p1_select_keys = [pygame.K_1, pygame.K_2, pygame.K_3]
    p2_select_keys = [pygame.K_7, pygame.K_8, pygame.K_9]
    p1_slot_rects, p2_slot_rects = get_team_slot_rects()

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        dt = min(dt, 0.05)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if state == "title":
                    mx, my = event.pos
                    for idx, rect in enumerate(p1_slot_rects):
                        if rect.collidepoint(mx, my):
                            cycle_team_slot(team1, idx)
                    for idx, rect in enumerate(p2_slot_rects):
                        if rect.collidepoint(mx, my):
                            cycle_team_slot(team2, idx)
            elif event.type == pygame.KEYDOWN:
                if state == "title":
                    if event.key == pygame.K_c:
                        p2_is_cpu = not p2_is_cpu
                        p2.is_cpu = p2_is_cpu
                    elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        p1, p2, ball = create_game()
                        winner = None
                        show_help_in_game = False
                        countdown_timer = COUNTDOWN_SECONDS
                        go_banner_timer = 0.0
                        state = "countdown"
                    else:
                        for idx, k in enumerate(p1_select_keys):
                            if event.key == k:
                                cycle_team_slot(team1, idx)
                        for idx, k in enumerate(p2_select_keys):
                            if event.key == k:
                                cycle_team_slot(team2, idx)

                elif state == "countdown":
                    if event.key == pygame.K_ESCAPE:
                        p1, p2, ball = create_game()
                        countdown_timer = 0.0
                        go_banner_timer = 0.0
                        state = "title"

                elif state == "playing":
                    if event.key == pygame.K_SPACE:
                        show_help_in_game = not show_help_in_game
                    elif event.key == pygame.K_ESCAPE:
                        p1, p2, ball = create_game()
                        show_help_in_game = False
                        go_banner_timer = 0.0
                        state = "title"
                    elif not show_help_in_game:
                        if event.key == p1.smash_key:
                            p1.use_smash(ball)
                        else:
                            for idx, k in enumerate(p1.skill_keys):
                                if event.key == k:
                                    p1.use_skill(idx, ball, p2)

                        if not p2.is_cpu:
                            if event.key == p2.smash_key:
                                p2.use_smash(ball)
                            else:
                                for idx, k in enumerate(p2.skill_keys):
                                    if event.key == k:
                                        p2.use_skill(idx, ball, p1)

                elif state == "gameover":
                    if event.key == pygame.K_r:
                        p1, p2, ball = create_game()
                        winner = None
                        show_help_in_game = False
                        countdown_timer = COUNTDOWN_SECONDS
                        go_banner_timer = 0.0
                        state = "countdown"
                    elif event.key in (pygame.K_SPACE, pygame.K_ESCAPE):
                        p1, p2, ball = create_game()
                        winner = None
                        go_banner_timer = 0.0
                        state = "title"

        if state == "countdown":
            keys = pygame.key.get_pressed()
            p1.update_move_only(dt, keys)
            p2.update_move_only(dt, keys)
            countdown_timer -= dt
            if countdown_timer <= 0.0:
                countdown_timer = 0.0
                go_banner_timer = GO_BANNER_DURATION
                state = "playing"
        elif state == "playing" and not show_help_in_game:
            if go_banner_timer > 0.0:
                go_banner_timer = max(0.0, go_banner_timer - dt)
            keys = pygame.key.get_pressed()
            p1.update_state_and_velocity(dt, keys, ball, p2)
            p2.update_state_and_velocity(dt, keys, ball, p1)

            sub_dt = dt / PHYSICS_SUBSTEPS
            for _ in range(PHYSICS_SUBSTEPS):
                p1.move_step(sub_dt)
                p2.move_step(sub_dt)
                ball.move_and_collide_step(sub_dt, p1, p2)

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

        # コート背景（左右1/3=各プレイヤーエリア、中央1/3=中立エリア）
        pygame.draw.rect(screen, DARK_GRAY, FIELD_RECT)
        pygame.draw.rect(screen, NEUTRAL_BG, NEUTRAL_RECT)
        pygame.draw.line(screen, BLUE, (P1_ZONE_RIGHT, FIELD_TOP), (P1_ZONE_RIGHT, FIELD_BOTTOM), 2)
        pygame.draw.line(screen, RED, (P2_ZONE_LEFT, FIELD_TOP), (P2_ZONE_LEFT, FIELD_BOTTOM), 2)
        pygame.draw.line(screen, (55, 60, 74), (CENTER_X, FIELD_TOP), (CENTER_X, FIELD_BOTTOM), 1)

        # プレイヤー本体・エフェクトはコート内のみにクリップ描画（UI領域へのはみ出し防止）
        screen.set_clip(FIELD_RECT)
        for p in (p1, p2):
            pos = (int(p.x), int(p.y))
            r_int = int(p.radius)

            if p.img and r_int == p.base_radius:
                rect = p.img.get_rect(center=pos)
                screen.blit(p.img, rect)
            elif p.img:
                scaled = pygame.transform.smoothscale(p.img, (r_int * 2, r_int * 2))
                rect = scaled.get_rect(center=pos)
                screen.blit(scaled, rect)
            else:
                draw_col = GRAY if p.is_broken else p.color
                pygame.draw.circle(screen, draw_col, pos, r_int)
                pygame.draw.circle(screen, WHITE, pos, r_int, 2)

            draw_player_vfx(screen, p)
        screen.set_clip(None)

        # コート外枠・左右の城を描画
        pygame.draw.rect(screen, WHITE, FIELD_RECT, 2)
        pygame.draw.rect(screen, BLUE, (FIELD_LEFT - 18, FIELD_TOP, 18, FIELD_BOTTOM - FIELD_TOP))
        pygame.draw.rect(screen, RED, (FIELD_RIGHT, FIELD_TOP, 18, FIELD_BOTTOM - FIELD_TOP))

        # 状態テキスト（STUN / BREAK / RUSH）はクリップ外で読みやすく描画
        for p in (p1, p2):
            pos = (int(p.x), int(p.y))
            label_y = max(FIELD_TOP + 4, pos[1] - int(p.base_radius) - 20)
            if p.is_stunned:
                txt = font_s.render(f"STUN {p.stun_timer:.1f}s", True, PURPLE)
                screen.blit(txt, (pos[0] - txt.get_width() // 2, label_y))
            elif p.is_broken:
                txt = font_s.render(f"BREAK {p.break_remaining_sec:.1f}s", True, YELLOW)
                screen.blit(txt, (pos[0] - txt.get_width() // 2, label_y))
            elif p.rush_remaining_sec > 0.0:
                txt = font_s.render(f"RUSH {p.rush_remaining_sec:.1f}s", True, ORANGE)
                screen.blit(txt, (pos[0] - txt.get_width() // 2, label_y))

        if state == "countdown":
            draw_ball_launch_arrow(screen, ball, countdown_timer)

        b_pos = (int(ball.x), int(ball.y))
        br_int = int(ball.radius)
        if ball.is_smashed:
            if ball.smash_img:
                screen.blit(ball.smash_img, ball.smash_img.get_rect(center=b_pos))
            else:
                pygame.draw.circle(screen, YELLOW, b_pos, br_int)
                pygame.draw.circle(screen, RED, b_pos, br_int + 4, 3)
        else:
            if ball.img:
                screen.blit(ball.img, ball.img.get_rect(center=b_pos))
            else:
                pygame.draw.circle(screen, ORANGE if ball.is_impact else WHITE, b_pos, br_int)
            if ball.is_impact:
                pygame.draw.circle(screen, ORANGE, b_pos, br_int + 4, 3)

        def draw_player_hud(p, base_x, align_right=False):
            hp_ratio = p.hp / MAX_HP
            bar_w = 270
            bx = base_x - bar_w if align_right else base_x
            pygame.draw.rect(screen, DARK_GRAY, (bx, 16, bar_w, 22))
            pygame.draw.rect(screen, GREEN if hp_ratio > 0.3 else RED, (bx, 16, int(bar_w * hp_ratio), 22))
            label = f"{p.pid}P(CPU)" if p.is_cpu else f"{p.pid}P"
            hp_txt = font_s.render(f"{label} HP: {int(math.ceil(p.hp))}/{MAX_HP}  ATK: {p.current_atk}", True, WHITE)
            screen.blit(hp_txt, (bx, 17))

            st_ratio = p.stamina / MAX_STAMINA
            pygame.draw.rect(screen, DARK_GRAY, (bx, 44, bar_w, 16))
            pygame.draw.rect(screen, YELLOW if p.is_broken else CYAN, (bx, 44, int(bar_w * st_ratio), 16))
            st_txt = font_s.render(f"ST: {int(p.stamina)}/{int(MAX_STAMINA)}", True, WHITE)
            screen.blit(st_txt, (bx, 43))

            if use_jp:
                deck_str = f"山札: {len(p.deck)}枚   Smash: {p.smash_stacks}/{SMASH_MAX_STACKS}"
            else:
                deck_str = f"Deck: {len(p.deck)}   Smash: {p.smash_stacks}/{SMASH_MAX_STACKS}"
            info_txt = font_s.render(deck_str, True, YELLOW if p.smash_stacks > 0 else WHITE)
            screen.blit(info_txt, (bx, 68))

        draw_player_hud(p1, FIELD_LEFT, align_right=False)
        draw_player_hud(p2, FIELD_RIGHT, align_right=True)

        if state == "playing":
            hint_str = "[SPACE] ポーズ・スキル詳細 / [ESC] タイトル" if use_jp else "[SPACE] Pause & Details / [ESC] Title"
            hint = font_xs.render(hint_str, True, GRAY)
            screen.blit(hint, (CENTER_X - hint.get_width() // 2, 16))

        # 下部UI（通常スキル3枠 ＋ 4枠目固定Smash / 正方形アイコン枠）
        key_labels_1p = ["1", "2", "3", "4"]
        key_labels_2p = ["7", "8", "9", "0"]

        def draw_slots(p, start_x, labels):
            gap = 10
            y = FIELD_BOTTOM + 6
            cd = p.skill_cooldown

            # 1〜3枠目：キャラ固有スキル（Rush継続中の対象枠は RUSH! 専用カードを表示）
            for i in range(len(p.slots)):
                x = start_x + i * (CARD_W + gap)
                card = p.slots[i]

                if p.rush_slot_idx == i and p.rush_remaining_sec > 0.0:
                    rush_rem = p.rush_remaining_sec
                    rush_ready = (not p.is_incapacitated) and (not p.is_impact_locked)

                    pygame.draw.rect(screen, PANEL_BG, (x, y, CARD_W, CARD_H), border_radius=8)

                    # 上段ヘッダー（押すキー＋RUSH!＋残り秒数）
                    hdr_col = ORANGE if rush_ready else DARK_GRAY
                    hdr_txt_col = BLACK if rush_ready else WHITE
                    pygame.draw.rect(
                        screen,
                        hdr_col,
                        (x + 2, y + 2, CARD_W - 4, CARD_HEADER_H - 2),
                        border_top_left_radius=6,
                        border_top_right_radius=6,
                    )
                    rk_txt = font_xs.render(f"[{labels[i]}]RUSH!", True, hdr_txt_col)
                    screen.blit(rk_txt, (x + 4, y + 3))
                    rt_txt = font_xs.render(f"{rush_rem:.1f}s", True, hdr_txt_col)
                    screen.blit(rt_txt, (x + CARD_W - rt_txt.get_width() - 4, y + 3))

                    # 中段：RUSH! 正方形イラスト専用エリア（92x92 / assets/card_rush.png で差し替え可能）
                    art_x = x + 2
                    art_y = y + CARD_HEADER_H
                    if rush_card_img:
                        screen.blit(rush_card_img, (art_x, art_y))
                        if not rush_ready:
                            dim = pygame.Surface((CARD_ART_SIZE, CARD_ART_SIZE), pygame.SRCALPHA)
                            dim.fill((0, 0, 0, 145))
                            screen.blit(dim, (art_x, art_y))
                    else:
                        bg_col = (95, 52, 12) if rush_ready else (36, 32, 30)
                        pygame.draw.rect(screen, bg_col, (art_x, art_y, CARD_ART_SIZE, CARD_ART_SIZE))
                        r_lbl = font_m.render("RUSH!", True, ORANGE if rush_ready else GRAY)
                        screen.blit(
                            r_lbl,
                            (art_x + CARD_ART_SIZE // 2 - r_lbl.get_width() // 2, art_y + CARD_ART_SIZE // 2 - r_lbl.get_height() // 2),
                        )

                    # 下段フッター：残りRush時間バー＋状態表示
                    foot_y = art_y + CARD_ART_SIZE
                    pygame.draw.rect(
                        screen,
                        PANEL_BG,
                        (x + 2, foot_y, CARD_W - 4, CARD_FOOTER_H - 2),
                        border_bottom_left_radius=6,
                        border_bottom_right_radius=6,
                    )
                    pygame.draw.line(screen, ORANGE if rush_ready else GRAY, (x + 2, foot_y), (x + CARD_W - 3, foot_y), 1)

                    bar_x, bar_y, bar_w, bar_h = x + 6, foot_y + 3, CARD_W - 12, 6
                    pygame.draw.rect(screen, BLACK, (bar_x, bar_y, bar_w, bar_h), border_radius=3)
                    fill_ratio = min(1.0, max(0.0, rush_rem / max(0.01, p.rush_total_dur)))
                    pygame.draw.rect(
                        screen,
                        ORANGE if rush_ready else GRAY,
                        (bar_x, bar_y, int(bar_w * fill_ratio), bar_h),
                        border_radius=3,
                    )

                    if p.is_broken:
                        foot_label = "BREAK"
                    elif p.is_stunned:
                        foot_label = "STUN"
                    elif p.impact_state == "return":
                        foot_label = f"WAIT {p.impact_timer:.1f}s"
                    else:
                        foot_label = "RUSH!"
                    rf_txt = font_xs.render(foot_label, True, ORANGE if rush_ready else GRAY)
                    screen.blit(rf_txt, (x + CARD_W // 2 - rf_txt.get_width() // 2, foot_y + 10))

                    pygame.draw.rect(screen, ORANGE if rush_ready else GRAY, (x, y, CARD_W, CARD_H), 3 if rush_ready else 2, border_radius=8)
                elif card:
                    crest_col = CREST_COLORS.get(card.crest, GRAY)
                    skin_id = p.get_skin(card.char_id)
                    img = get_card_img(card.char_id, card.skill_key, skin_id)

                    pygame.draw.rect(screen, PANEL_BG, (x, y, CARD_W, CARD_H), border_radius=8)

                    # 上段ヘッダー（キー・キャラ名・種別タグ）
                    pygame.draw.rect(
                        screen,
                        crest_col,
                        (x + 2, y + 2, CARD_W - 4, CARD_HEADER_H - 2),
                        border_top_left_radius=6,
                        border_top_right_radius=6,
                    )
                    cname = card.char_data["name"] if use_jp else card.char_data["en_name"]
                    tag_map = {"basic": "基", "sp1": "特1", "sp2": "特2"} if use_jp else {"basic": "B", "sp1": "S1", "sp2": "S2"}
                    tag_surf = font_xs.render(tag_map[card.skill_key], True, BLACK)
                    screen.blit(tag_surf, (x + CARD_W - tag_surf.get_width() - 4, y + 3))

                    max_head_w = CARD_W - tag_surf.get_width() - 10
                    head_str = f"[{labels[i]}]{cname}"
                    head_surf = font_xs.render(head_str, True, BLACK)
                    while head_surf.get_width() > max_head_w and len(head_str) > 3:
                        head_str = head_str[:-1]
                        head_surf = font_xs.render(head_str, True, BLACK)
                    screen.blit(head_surf, (x + 4, y + 3))

                    # 中段：正方形イラスト専用エリア（92x92）
                    art_x = x + 2
                    art_y = y + CARD_HEADER_H
                    if img:
                        screen.blit(img, (art_x, art_y))
                    else:
                        bg_col = (
                            max(0, crest_col[0] // 3),
                            max(0, crest_col[1] // 3),
                            max(0, crest_col[2] // 3),
                        )
                        pygame.draw.rect(screen, bg_col, (art_x, art_y, CARD_ART_SIZE, CARD_ART_SIZE))
                        c_txt = font_xs.render(card.crest.upper(), True, crest_col)
                        screen.blit(
                            c_txt,
                            (art_x + CARD_ART_SIZE // 2 - c_txt.get_width() // 2, art_y + CARD_ART_SIZE // 2 - c_txt.get_height() // 2),
                        )

                    # 下段フッター：スキル名
                    foot_y = art_y + CARD_ART_SIZE
                    pygame.draw.rect(
                        screen,
                        PANEL_BG,
                        (x + 2, foot_y, CARD_W - 4, CARD_FOOTER_H - 2),
                        border_bottom_left_radius=6,
                        border_bottom_right_radius=6,
                    )
                    pygame.draw.line(screen, GRAY, (x + 2, foot_y), (x + CARD_W - 3, foot_y), 1)

                    n_txt = font_s.render(card.name, True, WHITE)
                    if n_txt.get_width() > CARD_W - 8:
                        n_txt = font_xs.render(card.name, True, WHITE)
                    screen.blit(
                        n_txt,
                        (x + CARD_W // 2 - n_txt.get_width() // 2, foot_y + (CARD_FOOTER_H - n_txt.get_height()) // 2 - 1),
                    )

                    usable_in_break = card.skill_data.get("usable_while_broken", False)
                    locked_by_break = p.is_broken and not usable_in_break

                    if cd > 0:
                        overlay = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
                        overlay.fill((0, 0, 0, 175))
                        screen.blit(overlay, (x, y))
                        cd_txt = font_m.render(f"{cd:.1f}s", True, WHITE)
                        screen.blit(cd_txt, (x + CARD_W // 2 - cd_txt.get_width() // 2, y + CARD_H // 2 - cd_txt.get_height() // 2))
                        border_col = GRAY
                        border_w = 2
                    elif locked_by_break:
                        overlay = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
                        overlay.fill((0, 0, 0, 175))
                        screen.blit(overlay, (x, y))
                        border_col = GRAY
                        border_w = 2
                    elif p.is_broken and usable_in_break:
                        # Break中でも発動可能なスキルは通常表示＋枠を強調
                        border_col = CYAN
                        border_w = 3
                    else:
                        border_col = WHITE
                        border_w = 2

                    pygame.draw.rect(screen, border_col, (x, y, CARD_W, CARD_H), border_w, border_radius=8)
                else:
                    pygame.draw.rect(screen, GRAY, (x, y, CARD_W, CARD_H), border_radius=8)

            # 4枠目：共通Smash固定スロット（CD中でも発動可能、Break中は不可）
            sx = start_x + TEAM_SIZE * (CARD_W + gap)
            ready = p.smash_stacks > 0 and not p.is_broken

            pygame.draw.rect(screen, PANEL_BG, (sx, y, CARD_W, CARD_H), border_radius=8)

            hdr_col = YELLOW if ready else DARK_GRAY
            hdr_txt_col = BLACK if ready else WHITE
            pygame.draw.rect(
                screen,
                hdr_col,
                (sx + 2, y + 2, CARD_W - 4, CARD_HEADER_H - 2),
                border_top_left_radius=6,
                border_top_right_radius=6,
            )
            k_txt = font_xs.render(f"[{labels[TEAM_SIZE]}]SMASH", True, hdr_txt_col)
            screen.blit(k_txt, (sx + 4, y + 3))

            stk_txt = font_xs.render(f"{p.smash_stacks}/{SMASH_MAX_STACKS}", True, hdr_txt_col)
            screen.blit(stk_txt, (sx + CARD_W - stk_txt.get_width() - 4, y + 3))

            # 中段：Smash正方形イラスト専用エリア（92x92）
            s_art_x = sx + 2
            s_art_y = y + CARD_HEADER_H
            if smash_card_img:
                screen.blit(smash_card_img, (s_art_x, s_art_y))
                if not ready:
                    dim = pygame.Surface((CARD_ART_SIZE, CARD_ART_SIZE), pygame.SRCALPHA)
                    dim.fill((0, 0, 0, 145))
                    screen.blit(dim, (s_art_x, s_art_y))
            else:
                bg_col = (70, 58, 18) if ready else (30, 34, 46)
                pygame.draw.rect(screen, bg_col, (s_art_x, s_art_y, CARD_ART_SIZE, CARD_ART_SIZE))
                center_lbl = font_m.render(f"{p.smash_stacks} / {SMASH_MAX_STACKS}", True, YELLOW if ready else GRAY)
                screen.blit(
                    center_lbl,
                    (s_art_x + CARD_ART_SIZE // 2 - center_lbl.get_width() // 2, s_art_y + CARD_ART_SIZE // 2 - center_lbl.get_height() // 2),
                )

            # 下段フッター：次の層までのST消費ゲージバー
            s_foot_y = s_art_y + CARD_ART_SIZE
            pygame.draw.rect(
                screen,
                PANEL_BG,
                (sx + 2, s_foot_y, CARD_W - 4, CARD_FOOTER_H - 2),
                border_bottom_left_radius=6,
                border_bottom_right_radius=6,
            )
            pygame.draw.line(screen, YELLOW if ready else GRAY, (sx + 2, s_foot_y), (sx + CARD_W - 3, s_foot_y), 1)

            bar_x, bar_y, bar_w, bar_h = sx + 6, s_foot_y + 3, CARD_W - 12, 6
            pygame.draw.rect(screen, BLACK, (bar_x, bar_y, bar_w, bar_h), border_radius=3)
            if p.smash_stacks >= SMASH_MAX_STACKS:
                fill_ratio = 1.0
                gauge_label = "MAX"
            else:
                fill_ratio = min(1.0, p.smash_st_meter / SMASH_ST_COST)
                gauge_label = f"ST {int(p.smash_st_meter)}/{int(SMASH_ST_COST)}"
            pygame.draw.rect(
                screen,
                GREEN if p.smash_stacks >= SMASH_MAX_STACKS else CYAN,
                (bar_x, bar_y, int(bar_w * fill_ratio), bar_h),
                border_radius=3,
            )

            g_txt = font_xs.render(gauge_label, True, YELLOW if ready else WHITE)
            screen.blit(g_txt, (sx + CARD_W // 2 - g_txt.get_width() // 2, s_foot_y + 10))

            pygame.draw.rect(screen, YELLOW if ready else GRAY, (sx, y, CARD_W, CARD_H), 3 if ready else 2, border_radius=8)

        draw_slots(p1, FIELD_LEFT, key_labels_1p)
        draw_slots(p2, FIELD_RIGHT - (CARD_W * (TEAM_SIZE + 1) + 10 * TEAM_SIZE), key_labels_2p)

        if state == "title":
            draw_title_and_team_select(screen, font_xs, font_s, font_m, font_l, use_jp, p2_is_cpu, team1, team2)
        elif state == "countdown":
            count_num = max(1, math.ceil(countdown_timer))
            # 各秒の切り替わり直後に軽く大きく表示して縮むポップ演出
            sec_frac = countdown_timer - math.floor(countdown_timer)
            pop_scale = 1.0 + 0.28 * (sec_frac ** 2)
            count_col = YELLOW if count_num > 1 else RED
            draw_countdown_overlay(screen, font_xl, str(count_num), count_col, scale=pop_scale)
        elif state == "playing" and show_help_in_game:
            draw_in_game_help(screen, font_xs, font_s, font_m, font_l, p1, p2, use_jp)
        elif state == "playing" and go_banner_timer > 0.0:
            ratio = go_banner_timer / GO_BANNER_DURATION
            go_scale = 1.0 + 0.18 * (1.0 - ratio)
            go_alpha = int(255 * min(1.0, ratio * 1.6))
            draw_countdown_overlay(screen, font_xl, "GO!", GREEN, scale=go_scale, alpha=go_alpha)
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