import math
import random
import sys
import json
from pathlib import Path

import pygame

from config import (
    BLACK,
    DEFAULT_WINDOW_SIZE,
    GREEN,
    HEALTH_PICKUP_SPAWN_INTERVAL_MS,
    HEALTH_PICKUP_VALUES,
    HEIGHT,
    MEDAL_PICKUP_SPAWN_INTERVAL_MS,
    PENALIZE_MISSED_ENEMY,
    PLAYER_BULLET_DAMAGE,
    PLAYER_MAX_HEALTH,
    RED,
    WEAPON_PICKUP_SPAWN_INTERVAL_MS,
    WEAPON_PICKUP_TYPES,
    WHITE,
    WIDTH,
    WINDOW_TITLE,
)
from entities import (
    Enemy,
    EnemyBullet,
    Explosion,
    HealthPickup,
    HomingMissile,
    LaserBullet,
    MedalPickup,
    ParticleWaveEffect,
    Player,
    SplitHomingUnit,
    Star,
    WeaponPickup,
    Wingman,
)


pygame.init()
pygame.mixer.init()

SCREEN = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN | pygame.SCALED)
pygame.display.set_caption(WINDOW_TITLE)


def load_ui_font(size):
    """加载UI字体，优先支持中文字体。"""
    # 优先使用支持中文的系统字体，避免中文显示乱码
    font_candidates = [
        "microsoftyahei",
        "simhei",
        "simsun",
        "nsimsun",
        "dengxian",
        "arialunicodems",
    ]
    for name in font_candidates:
        path = pygame.font.match_font(name)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.Font(None, size)


# HUD字体分层：标题 > 信息 > 按钮
title_font = load_ui_font(42)
font = load_ui_font(30)
small_font = load_ui_font(22)
button_font = load_ui_font(16)
SAVE_FILE_PATH = Path(__file__).with_name("savegame.json")
GAME_RECORD_PATH = Path(__file__).with_name("game_record.json")

# 全屏状态与按钮
is_fullscreen = True
fullscreen_exit_button_rect = pygame.Rect(WIDTH - 132, HEIGHT - 52, 122, 34)


def _update_fullscreen_button_rect():
    """根据当前窗口尺寸刷新“退出全屏”按钮位置。"""
    global fullscreen_exit_button_rect
    current_w, current_h = SCREEN.get_size()
    fullscreen_exit_button_rect = pygame.Rect(current_w - 132, current_h - 52, 122, 34)


def _set_display_mode(fullscreen):
    """切换显示模式（全屏/窗口）并同步按钮布局。"""
    global SCREEN, is_fullscreen
    if fullscreen:
        SCREEN = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN | pygame.SCALED)
        is_fullscreen = True
    else:
        SCREEN = pygame.display.set_mode(DEFAULT_WINDOW_SIZE)
        is_fullscreen = False
    _update_fullscreen_button_rect()


def init_game(load_saved=True, load_record=True):
    """初始化一局游戏状态，可选加载存档和关卡记录。"""
    saved_progress = load_saved_progress() if load_saved else None
    game_record = load_game_record() if load_record else None
    player = Player()
    if saved_progress:
        player.import_progress(saved_progress)
    if load_record and game_record and isinstance(game_record.get("last_game_over_level"), int):
        player.level = max(player.level, max(1, game_record["last_game_over_level"]))
        player.hud_loaded_level = player.level

    state = {
        "player": player,
        "wingman": Wingman(),
        # 星际地图状态（模拟太空位置，不影响战斗坐标）
        "space_pos": [0.0, 0.0],
        "star_map_points": [
            (random.uniform(-6000, 6000), random.uniform(-6000, 6000), random.randint(1, 3))
            for _ in range(180)
        ],
        "star_map_panel_pos": [10, HEIGHT - 150 - 10],
        "star_map_pan": [0.0, 0.0],
        "star_map_drag_mode": None,  # None | "panel" | "map"
        "star_map_drag_offset": (0, 0),
        "star_map_last_mouse": (0, 0),
        "enemies": [],
        "bullets": [],
        "enemy_bullets": [],
        "explosions": [],
        "stars": [Star() for _ in range(100)],
        "medal_pickups": [],
        "last_medal_spawn": pygame.time.get_ticks(),
        "medal_spawn_interval": random.randint(*MEDAL_PICKUP_SPAWN_INTERVAL_MS),
        "health_pickups": [],
        "last_health_spawn": pygame.time.get_ticks(),
        "health_spawn_interval": random.randint(*HEALTH_PICKUP_SPAWN_INTERVAL_MS),
        "freeze_until": 0,
        "enemy_spawn_timer": 1000,
        "last_enemy_spawn": pygame.time.get_ticks(),
        "weapon_pickups": [],
        "particle_waves": [],
        "last_weapon_spawn": pygame.time.get_ticks(),
        "weapon_spawn_interval": random.randint(*WEAPON_PICKUP_SPAWN_INTERVAL_MS),
        "hud_notice": "",
        "hud_notice_until": 0,
        "progress_saved": False,
        "last_player_damage_time": 0,
        "game_over": False,
        "game_paused": False,
    }
    if saved_progress:
        state["hud_notice"] = "已加载上次进度"
        state["hud_notice_until"] = pygame.time.get_ticks() + 2200
    elif load_record and game_record and isinstance(game_record.get("last_game_over_level"), int):
        state["hud_notice"] = f"已加载关卡: {player.level}"
        state["hud_notice_until"] = pygame.time.get_ticks() + 2200
    return state


def load_saved_progress():
    """读取玩家进度存档（生命、分数、武器等）。"""
    try:
        if SAVE_FILE_PATH.exists():
            return json.loads(SAVE_FILE_PATH.read_text(encoding="utf-8"))
    except Exception:
        return None
    return None


def save_progress(state):
    """保存当前玩家进度到存档文件。"""
    try:
        payload = state["player"].export_progress()
        SAVE_FILE_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def load_game_record():
    """读取战绩记录（结束关卡、最高分、勋章）。"""
    try:
        if GAME_RECORD_PATH.exists():
            return json.loads(GAME_RECORD_PATH.read_text(encoding="utf-8"))
    except Exception:
        return None
    return None


def save_game_record(state):
    """保存战绩记录，用于下次启动展示/恢复关卡。"""
    try:
        previous = load_game_record() or {}
        payload = {
            "last_game_over_level": int(state["player"].level),
            "best_score": max(int(previous.get("best_score", 0)), int(state["player"].score)),
            "total_medals": max(int(previous.get("total_medals", 0)), int(state["player"].medals)),
        }
        GAME_RECORD_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def _award_enemy_destroy_score(player, enemy):
    """按敌机类型结算得分并同步分数升级。"""
    if enemy.type == "tie_fighter":
        player.score += 100
    elif enemy.type == "x_wing":
        player.score += 200
    elif enemy.type == "interceptor":
        player.score += 150
    elif enemy.type == "bomber":
        player.score += 350
    elif enemy.type == "star_destroyer":
        player.score += 500

    while player.score // 1000 + 1 > player.level:
        player.level += 1


def _sync_level_with_score(player):
    """按总分同步关卡，支持一次跨多档连升。"""
    while player.score // 1000 + 1 > player.level:
        player.level += 1


def _player_hitbox(player):
    """返回缩小后的玩家受击判定框。"""
    # 缩小受击判定，减少“看起来没碰到却掉血”
    pad_x = 10
    pad_y = 8
    return (
        player.x + pad_x,
        player.y + pad_y,
        player.width - pad_x * 2,
        player.height - pad_y * 2,
    )


def _rects_overlap(ax, ay, aw, ah, bx, by, bw, bh):
    """AABB矩形重叠检测。"""
    return ax < bx + bw and ax + aw > bx and ay < by + bh and ay + ah > by


def _enemy_body_hitbox(enemy):
    """返回缩小后的敌机实体碰撞框，减少外轮廓误判。"""
    pad_x = max(4, int(enemy.width * 0.18))
    pad_y = max(4, int(enemy.height * 0.2))
    return (
        enemy.x + pad_x,
        enemy.y + pad_y,
        max(6, enemy.width - pad_x * 2),
        max(6, enemy.height - pad_y * 2),
    )


def _get_star_map_rects(state):
    panel_w, panel_h = 200, 150
    panel_x = int(state["star_map_panel_pos"][0])
    panel_y = int(state["star_map_panel_pos"][1])
    panel_x = max(0, min(WIDTH - panel_w, panel_x))
    panel_y = max(0, min(HEIGHT - panel_h, panel_y))
    state["star_map_panel_pos"][0] = panel_x
    state["star_map_panel_pos"][1] = panel_y
    panel_rect = pygame.Rect(panel_x, panel_y, panel_w, panel_h)
    map_rect = pygame.Rect(panel_x + 8, panel_y + 32, panel_w - 16, panel_h - 40)
    return panel_rect, map_rect


def draw_star_map(state):
    """绘制星际地图：星点分布 + 玩家红点位置。"""
    panel_rect, map_rect = _get_star_map_rects(state)
    panel_x, panel_y = panel_rect.x, panel_rect.y

    # 外层辉光边框 + 内层描边（更精致）
    glow_rect = panel_rect.inflate(8, 8)
    pygame.draw.rect(SCREEN, (18, 46, 78), glow_rect, border_radius=13)
    pygame.draw.rect(SCREEN, (12, 20, 32), panel_rect, border_radius=10)
    pygame.draw.rect(SCREEN, (98, 158, 214), panel_rect, 1, border_radius=10)
    inner_frame = panel_rect.inflate(-6, -6)
    pygame.draw.rect(SCREEN, (40, 78, 112), inner_frame, 1, border_radius=8)

    title = small_font.render("星际地图", True, (190, 235, 255))
    SCREEN.blit(title, (panel_x + 12, panel_y + 7))

    pygame.draw.rect(SCREEN, (5, 9, 15), map_rect, border_radius=6)
    pygame.draw.rect(SCREEN, (86, 116, 146), map_rect, 1, border_radius=6)
    map_inner = map_rect.inflate(-4, -4)
    pygame.draw.rect(SCREEN, (22, 40, 60), map_inner, 1, border_radius=5)

    center_x = map_rect.centerx + int(state["star_map_pan"][0])
    center_y = map_rect.centery + int(state["star_map_pan"][1])
    space_x, space_y = state["space_pos"]
    map_zoom = 95.0

    # 扫描线（科幻 HUD 感）
    for y in range(map_rect.top + 2, map_rect.bottom, 4):
        pygame.draw.line(SCREEN, (10, 24, 40), (map_rect.left + 2, y), (map_rect.right - 2, y), 1)

    # 环形雷达网格（相对面板中心）
    radar_cx = map_rect.centerx
    radar_cy = map_rect.centery
    for r in (18, 36, 54):
        pygame.draw.circle(SCREEN, (22, 52, 78), (radar_cx, radar_cy), r, 1)
    pygame.draw.line(SCREEN, (26, 64, 96), (map_rect.left + 4, radar_cy), (map_rect.right - 4, radar_cy), 1)
    pygame.draw.line(SCREEN, (26, 64, 96), (radar_cx, map_rect.top + 4), (radar_cx, map_rect.bottom - 4), 1)

    # 星云薄雾层
    nebula = pygame.Surface((map_rect.width, map_rect.height), pygame.SRCALPHA)
    pygame.draw.ellipse(nebula, (35, 80, 120, 45), (10, 20, 80, 36))
    pygame.draw.ellipse(nebula, (70, 45, 110, 35), (80, 55, 90, 40))
    SCREEN.blit(nebula, map_rect.topleft)

    # 绘制附近星点（以玩家当前位置为地图中心）
    # 近/中/远三层：保留纵深，但去掉呼吸闪烁，稳定显示
    for idx, (sx, sy, size) in enumerate(state["star_map_points"]):
        # 深度层（0~2）：越近偏移越快、越亮
        depth = idx % 3
        parallax = 0.82 + depth * 0.18
        mx = int(center_x + (sx - space_x * parallax) / map_zoom)
        my = int(center_y + (sy - space_y * parallax) / map_zoom)
        if map_rect.left + 2 <= mx <= map_rect.right - 2 and map_rect.top + 2 <= my <= map_rect.bottom - 2:
            base = 166 + depth * 12
            c = min(255, int(base))
            star_col = (max(0, c - 10), min(255, c + 8), min(255, c + 20))
            # 点整体缩小一档（最小仍为1像素）
            draw_size = max(1, size - 1)
            pygame.draw.circle(SCREEN, star_col, (mx, my), draw_size)
            if depth == 2 and size >= 3:
                # 亮星外发光
                glow = pygame.Surface((10, 10), pygame.SRCALPHA)
                pygame.draw.circle(glow, (150, 210, 255, 55), (5, 5), 4)
                SCREEN.blit(glow, (mx - 5, my - 5))

    # 玩家位置（小红点）
    if map_rect.left + 2 <= center_x <= map_rect.right - 2 and map_rect.top + 2 <= center_y <= map_rect.bottom - 2:
        pulse = (pygame.time.get_ticks() // 120) % 3
        radius = 3 + pulse
        pygame.draw.circle(SCREEN, (255, 80, 80), (center_x, center_y), radius, 1)
        pygame.draw.circle(SCREEN, (255, 60, 60), (center_x, center_y), 3)
        pygame.draw.circle(SCREEN, WHITE, (center_x, center_y), 1)

    # 底部状态文字
    coord_text = button_font.render(f"X:{int(space_x):+d}  Y:{int(space_y):+d}", True, (125, 190, 235))
    SCREEN.blit(coord_text, (panel_x + 12, panel_rect.bottom - 20))


def draw_game(state):
    """渲染当前帧：背景、实体、HUD、结束信息与按钮。"""
    SCREEN.fill(BLACK)
    for star in state["stars"]:
        star.draw(SCREEN)
        star.move()

    state["player"].draw(SCREEN)
    state["wingman"].draw(SCREEN)

    for enemy in state["enemies"]:
        enemy.draw(SCREEN)
    for pickup in state["weapon_pickups"]:
        pickup.draw(SCREEN, small_font)
    for medal in state["medal_pickups"]:
        medal.draw(SCREEN, small_font)
    for hp in state["health_pickups"]:
        hp.draw(SCREEN, small_font)
    for bullet in state["bullets"]:
        bullet.draw(SCREEN)
    for wave in state.get("particle_waves", []):
        wave.draw(SCREEN)
    for bullet in state["enemy_bullets"]:
        bullet.draw(SCREEN)
    for explosion in state["explosions"]:
        explosion.draw(SCREEN)

    draw_star_map(state)

    score_text = title_font.render(f"Score: {state['player'].score}", True, WHITE)
    level_text = title_font.render(f"Level: {state['player'].level}", True, WHITE)
    health_text = font.render(f"HP: {state['player'].health}/{PLAYER_MAX_HEALTH}", True, (120, 255, 120))
    medal_text = small_font.render(f"勋章: {state['player'].medals}", True, (255, 220, 120))
    hp_ratio = max(0.0, min(1.0, state["player"].health / max(1, PLAYER_MAX_HEALTH)))

    SCREEN.blit(score_text, (10, 10))
    SCREEN.blit(level_text, (WIDTH // 2 - level_text.get_width() // 2, 10))
    SCREEN.blit(health_text, (WIDTH - health_text.get_width() - 10, 10))
    SCREEN.blit(medal_text, (WIDTH // 2 - medal_text.get_width() // 2, 56))

    # HP进度条（与 HP xx/xx 同步）
    bar_w, bar_h = 220, 14
    bar_x = WIDTH - bar_w - 10
    bar_y = 48
    pygame.draw.rect(SCREEN, (55, 55, 55), (bar_x, bar_y, bar_w, bar_h), border_radius=7)
    pygame.draw.rect(SCREEN, (80, 230, 120), (bar_x, bar_y, int(bar_w * hp_ratio), bar_h), border_radius=7)
    pygame.draw.rect(SCREEN, WHITE, (bar_x, bar_y, bar_w, bar_h), 1, border_radius=7)
    weapon_labels = state["player"].get_weapon_labels()
    active_weapon_text = small_font.render(f"当前武器: {state['player'].get_active_weapon_label()}", True, WHITE)
    SCREEN.blit(active_weapon_text, (10, 45))
    if weapon_labels:
        weapon_text = small_font.render("已解锁: " + " / ".join(weapon_labels) + " (按1/2/3/4切换)", True, WHITE)
        SCREEN.blit(weapon_text, (10, 68))
    if pygame.time.get_ticks() < state["hud_notice_until"] and state["hud_notice"]:
        notice_text = small_font.render(state["hud_notice"], True, (255, 230, 120))
        SCREEN.blit(notice_text, (10, 91))
    if pygame.time.get_ticks() < state.get("freeze_until", 0):
        remain_sec = (state["freeze_until"] - pygame.time.get_ticks()) / 1000.0
        freeze_text = small_font.render(f"冻结中: {remain_sec:.1f}s", True, (150, 220, 255))
        SCREEN.blit(freeze_text, (10, 114))

    if state["game_paused"]:
        pause_text = font.render("PAUSED - Press P to Resume", True, WHITE)
        SCREEN.blit(pause_text, (WIDTH // 2 - 150, HEIGHT // 2))

    if state["game_over"]:
        game_over_text = font.render("GAME OVER", True, RED)
        restart_text = small_font.render("Press R to Restart", True, WHITE)
        final_score_text = small_font.render(f"Final Score: {state['player'].score}", True, WHITE)
        SCREEN.blit(game_over_text, (WIDTH // 2 - 80, HEIGHT // 2 - 50))
        SCREEN.blit(final_score_text, (WIDTH // 2 - 70, HEIGHT // 2))
        SCREEN.blit(restart_text, (WIDTH // 2 - 70, HEIGHT // 2 + 30))

    # 全屏模式下显示“退出全屏”按钮
    if is_fullscreen:
        mouse_pos = pygame.mouse.get_pos()
        hovered = fullscreen_exit_button_rect.collidepoint(mouse_pos)
        btn_bg = (200, 85, 85) if hovered else (135, 50, 50)
        pygame.draw.rect(SCREEN, btn_bg, fullscreen_exit_button_rect, border_radius=8)
        pygame.draw.rect(SCREEN, WHITE, fullscreen_exit_button_rect, 1, border_radius=8)
        exit_text = button_font.render("退出全屏", True, WHITE)
        SCREEN.blit(
            exit_text,
            (
                fullscreen_exit_button_rect.centerx - exit_text.get_width() // 2,
                fullscreen_exit_button_rect.centery - exit_text.get_height() // 2,
            ),
        )

    pygame.display.flip()


def update_gameplay(state, keys):
    """更新一帧游戏逻辑：移动、生成、碰撞、结算。"""
    player = state["player"]
    player_hit_x, player_hit_y, player_hit_w, player_hit_h = _player_hitbox(player)
    now_ms = pygame.time.get_ticks()
    can_take_damage = now_ms - state.get("last_player_damage_time", 0) >= 180

    prev_x, prev_y = player.x, player.y

    if keys["left"]:
        player.move("left")
    if keys["right"]:
        player.move("right")
    if keys["up"]:
        player.move("up")
    if keys["down"]:
        player.move("down")

    # 更新“太空位置”用于星际地图（战斗坐标的低频放大映射）
    dx = player.x - prev_x
    dy = player.y - prev_y
    state["space_pos"][0] += dx * 5.0
    state["space_pos"][1] += dy * 5.0

    current_time = pygame.time.get_ticks()

    state["wingman"].update(player, state["enemies"], current_time)
    state["wingman"].auto_attack(state["enemies"], state["bullets"], current_time)

    if keys["shoot"]:
        player.shoot(state["bullets"], current_time, state.get("particle_waves"))

    if current_time - state["last_enemy_spawn"] > state["enemy_spawn_timer"]:
        state["enemies"].append(Enemy(player.level))
        state["last_enemy_spawn"] = current_time
        state["enemy_spawn_timer"] = max(300, state["enemy_spawn_timer"] - 10)

    if current_time - state["last_weapon_spawn"] > state["weapon_spawn_interval"]:
        if len(state["weapon_pickups"]) < 2:
            # 加权掉落：提高炸弹出现频率
            weapon_type = random.choices(
                WEAPON_PICKUP_TYPES,
                weights=(1.0, 1.0, 1.0, 2.8, 1.0, 1.2),  # shotgun, laser, homing_missile, bomb, freeze, particle_wave
                k=1,
            )[0]
            pickup_x = random.randint(40, WIDTH - 40)
            pickup_y = random.randint(100, HEIGHT // 2)
            state["weapon_pickups"].append(WeaponPickup(pickup_x, pickup_y, weapon_type))
        state["last_weapon_spawn"] = current_time
        state["weapon_spawn_interval"] = random.randint(*WEAPON_PICKUP_SPAWN_INTERVAL_MS)

    if current_time - state["last_medal_spawn"] > state["medal_spawn_interval"]:
        if len(state["medal_pickups"]) < 2:
            medal_x = random.randint(40, WIDTH - 40)
            medal_y = random.randint(90, HEIGHT // 2)
            state["medal_pickups"].append(MedalPickup(medal_x, medal_y))
        state["last_medal_spawn"] = current_time
        state["medal_spawn_interval"] = random.randint(*MEDAL_PICKUP_SPAWN_INTERVAL_MS)

    if current_time - state["last_health_spawn"] > state["health_spawn_interval"]:
        if len(state["health_pickups"]) < 2:
            hp_x = random.randint(40, WIDTH - 40)
            hp_y = random.randint(90, HEIGHT // 2)
            hp_value = random.choice(HEALTH_PICKUP_VALUES)
            state["health_pickups"].append(HealthPickup(hp_x, hp_y, hp_value))
        state["last_health_spawn"] = current_time
        state["health_spawn_interval"] = random.randint(*HEALTH_PICKUP_SPAWN_INTERVAL_MS)

    for pickup in state["weapon_pickups"][:]:
        pickup.update()
        if not pickup.alive:
            state["weapon_pickups"].remove(pickup)
            continue
        if pickup.collides_with_player(player):
            if pickup.weapon_type == "bomb":
                # 炸弹：当前屏幕所有敌机立即爆炸
                destroyed = 0
                for enemy in state["enemies"][:]:
                    state["explosions"].append(Explosion(enemy.x + enemy.width // 2, enemy.y + enemy.height // 2))
                    state["enemies"].remove(enemy)
                    _award_enemy_destroy_score(player, enemy)
                    destroyed += 1
                if destroyed > 0:
                    # 清屏奖励：直接升1级
                    player.level += 1
                    # 同步分值阈值升级，避免漏升
                    _sync_level_with_score(player)
                state["hud_notice"] = f"炸弹生效！清除敌机 {destroyed} 架"
                state["hud_notice_until"] = pygame.time.get_ticks() + 1800
            elif pickup.weapon_type == "freeze":
                # 冻结弹：敌机悬停一段时间
                state["freeze_until"] = pygame.time.get_ticks() + 4500
                state["hud_notice"] = "冻结弹生效！敌机已悬停"
                state["hud_notice_until"] = pygame.time.get_ticks() + 1800
            elif pickup.weapon_type == "particle_wave":
                # 粒子波：与其他主武器逻辑一致，解锁后可切换使用
                player.unlock_weapon(pickup.weapon_type)
                state["hud_notice"] = "已解锁：粒子波（按4切换）"
                state["hud_notice_until"] = pygame.time.get_ticks() + 1800
            else:
                player.unlock_weapon(pickup.weapon_type)
            state["weapon_pickups"].remove(pickup)

    for medal in state["medal_pickups"][:]:
        medal.update()
        if not medal.alive:
            state["medal_pickups"].remove(medal)
            continue
        if medal.collides_with_player(player):
            player.medals += 1
            state["hud_notice"] = f"获得勋章 +1 (总计 {player.medals})"
            state["hud_notice_until"] = pygame.time.get_ticks() + 1800
            state["medal_pickups"].remove(medal)

    for hp in state["health_pickups"][:]:
        hp.update()
        if not hp.alive:
            state["health_pickups"].remove(hp)
            continue
        if hp.collides_with_player(player):
            old_health = player.health
            player.health = min(PLAYER_MAX_HEALTH, player.health + hp.value)
            actual_gain = player.health - old_health
            state["hud_notice"] = f"能力棒生效！生命 +{actual_gain}"
            state["hud_notice_until"] = pygame.time.get_ticks() + 1800
            state["health_pickups"].remove(hp)

    frozen = pygame.time.get_ticks() < state.get("freeze_until", 0)
    for enemy in state["enemies"][:]:
        if not frozen:
            enemy.move()
        if enemy.y > HEIGHT:
            state["enemies"].remove(enemy)
            # 所有关卡统一规则：漏怪默认不扣命
            if PENALIZE_MISSED_ENEMY:
                player.health = max(0, player.health - 10)
                if player.health <= 0:
                    state["game_over"] = True
            continue

        if (not frozen) and random.random() < 0.005:
            state["enemy_bullets"].append(EnemyBullet(enemy.x + enemy.width // 2, enemy.y + enemy.height))

    claimed_targets = set()
    for bullet in state["bullets"][:]:
        if isinstance(bullet, (HomingMissile, SplitHomingUnit)):
            bullet.move(state["enemies"], claimed_targets)
        else:
            bullet.move(state["enemies"])
        if bullet.y < -30 or bullet.y > HEIGHT + 30 or bullet.x < -40 or bullet.x > WIDTH + 40:
            state["bullets"].remove(bullet)

    for bullet in state["enemy_bullets"][:]:
        bullet.move()
        if bullet.y > HEIGHT:
            state["enemy_bullets"].remove(bullet)

    for explosion in state["explosions"][:]:
        explosion.update()
        if not explosion.active:
            state["explosions"].remove(explosion)

    # 粒子波更新与命中判定：波前触碰敌机即爆炸
    for wave in state.get("particle_waves", [])[:]:
        wave.update()
        if not wave.alive:
            state["particle_waves"].remove(wave)
            continue
        for enemy in state["enemies"][:]:
            if enemy.health > 0 and wave.hits_enemy(enemy):
                state["explosions"].append(Explosion(enemy.x + enemy.width // 2, enemy.y + enemy.height // 2))
                state["enemies"].remove(enemy)
                _award_enemy_destroy_score(player, enemy)

    bullets_to_remove = set()
    bullets_to_add = []
    for bullet in state["bullets"][:]:
        for enemy in state["enemies"][:]:
            if (
                bullet.x < enemy.x + enemy.width
                and bullet.x + bullet.width > enemy.x
                and bullet.y < enemy.y + enemy.height
                and bullet.y + bullet.height > enemy.y
            ):
                bullets_to_remove.add(bullet)
                # 激光命中大型敌机后直接引爆
                if isinstance(bullet, LaserBullet) and enemy.type == "star_destroyer":
                    enemy.health = 0
                else:
                    enemy.health -= bullet.damage

                # 主跟踪导弹命中后释放3个分道单元，继续追踪攻击
                if isinstance(bullet, HomingMissile) and bullet.can_split:
                    for angle in (-25, 0, 25):
                        bullets_to_add.append(SplitHomingUnit(enemy.x + enemy.width // 2, enemy.y + enemy.height // 2, angle))

                if enemy.health <= 0:
                    state["explosions"].append(Explosion(enemy.x + enemy.width // 2, enemy.y + enemy.height // 2))
                    state["enemies"].remove(enemy)
                    _award_enemy_destroy_score(player, enemy)
                break

    for bullet in bullets_to_remove:
        if bullet in state["bullets"]:
            state["bullets"].remove(bullet)
    if bullets_to_add:
        state["bullets"].extend(bullets_to_add)

    for bullet in state["enemy_bullets"][:]:
        # 敌方子弹采用“中心点命中”判定，避免细长矩形边角误伤
        bullet_cx = bullet.x + bullet.width * 0.5
        bullet_cy = bullet.y + bullet.height * 0.5
        if (
            player_hit_x <= bullet_cx <= player_hit_x + player_hit_w
            and player_hit_y <= bullet_cy <= player_hit_y + player_hit_h
        ):
            state["enemy_bullets"].remove(bullet)
            if can_take_damage:
                player.health -= PLAYER_BULLET_DAMAGE
                state["last_player_damage_time"] = now_ms
                can_take_damage = False
            if player.health <= 0:
                state["game_over"] = True
                if not state["progress_saved"]:
                    save_progress(state)
                    save_game_record(state)
                    state["progress_saved"] = True

    for enemy in state["enemies"][:]:
        ex, ey, ew, eh = _enemy_body_hitbox(enemy)
        if _rects_overlap(
            player_hit_x,
            player_hit_y,
            player_hit_w,
            player_hit_h,
            ex,
            ey,
            ew,
            eh,
        ):
            state["explosions"].append(Explosion(enemy.x + enemy.width // 2, enemy.y + enemy.height // 2))
            state["explosions"].append(Explosion(player.x + player.width // 2, player.y + player.height // 2))
            state["enemies"].remove(enemy)
            if can_take_damage:
                player.health -= 50
                state["last_player_damage_time"] = now_ms
                can_take_damage = False
            if player.health <= 0:
                state["game_over"] = True
                if not state["progress_saved"]:
                    save_progress(state)
                    save_game_record(state)
                    state["progress_saved"] = True


def main():
    """主循环：事件处理、逻辑更新、逐帧渲染。"""
    state = init_game()
    clock = pygame.time.Clock()
    keys = {"left": False, "right": False, "up": False, "down": False, "shoot": False}

    while True:
        clock.tick(60)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                save_progress(state)
                save_game_record(state)
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                panel_rect, map_rect = _get_star_map_rects(state)
                if panel_rect.collidepoint(event.pos):
                    # 若点在标题区域，优先拖动整个面板；否则在地图区拖动视图
                    title_drag_zone = pygame.Rect(panel_rect.x, panel_rect.y, panel_rect.width, 30)
                    if title_drag_zone.collidepoint(event.pos):
                        state["star_map_drag_mode"] = "panel"
                        state["star_map_drag_offset"] = (
                            event.pos[0] - state["star_map_panel_pos"][0],
                            event.pos[1] - state["star_map_panel_pos"][1],
                        )
                    elif map_rect.collidepoint(event.pos):
                        state["star_map_drag_mode"] = "map"
                        state["star_map_last_mouse"] = event.pos
                    else:
                        state["star_map_drag_mode"] = "panel"
                        state["star_map_drag_offset"] = (
                            event.pos[0] - state["star_map_panel_pos"][0],
                            event.pos[1] - state["star_map_panel_pos"][1],
                        )
                if is_fullscreen and fullscreen_exit_button_rect.collidepoint(event.pos):
                    _set_display_mode(False)
            if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                state["star_map_drag_mode"] = None
            if event.type == pygame.MOUSEMOTION and state.get("star_map_drag_mode"):
                if state["star_map_drag_mode"] == "panel":
                    ox, oy = state.get("star_map_drag_offset", (0, 0))
                    nx = event.pos[0] - ox
                    ny = event.pos[1] - oy
                    # 面板允许拖动到屏幕任意位置（限制在屏幕内）
                    state["star_map_panel_pos"][0] = max(0, min(WIDTH - 200, nx))
                    state["star_map_panel_pos"][1] = max(0, min(HEIGHT - 150, ny))
                elif state["star_map_drag_mode"] == "map":
                    last_x, last_y = state.get("star_map_last_mouse", event.pos)
                    dx = event.pos[0] - last_x
                    dy = event.pos[1] - last_y
                    state["star_map_pan"][0] += dx
                    state["star_map_pan"][1] += dy
                    # 限制地图内部平移范围，避免拖飞
                    state["star_map_pan"][0] = max(-70, min(70, state["star_map_pan"][0]))
                    state["star_map_pan"][1] = max(-45, min(45, state["star_map_pan"][1]))
                    state["star_map_last_mouse"] = event.pos
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_LEFT:
                    keys["left"] = True
                elif event.key == pygame.K_RIGHT:
                    keys["right"] = True
                elif event.key == pygame.K_UP:
                    keys["up"] = True
                elif event.key == pygame.K_DOWN:
                    keys["down"] = True
                elif event.key == pygame.K_SPACE:
                    keys["shoot"] = True
                elif event.key == pygame.K_0:
                    state["player"].set_active_weapon("default")
                    state["hud_notice"] = "已切换：默认武器"
                    state["hud_notice_until"] = pygame.time.get_ticks() + 1600
                elif event.key == pygame.K_1:
                    if state["player"].set_active_weapon("shotgun"):
                        state["hud_notice"] = "已切换：散弹"
                    else:
                        state["hud_notice"] = "未解锁：散弹（拾取武器库）"
                    state["hud_notice_until"] = pygame.time.get_ticks() + 1800
                elif event.key == pygame.K_2:
                    if state["player"].set_active_weapon("laser"):
                        state["hud_notice"] = "已切换：激光"
                    else:
                        state["hud_notice"] = "未解锁：激光（拾取武器库）"
                    state["hud_notice_until"] = pygame.time.get_ticks() + 1800
                elif event.key == pygame.K_3:
                    if state["player"].set_active_weapon("homing_missile"):
                        state["hud_notice"] = "已切换：跟踪导弹"
                    else:
                        state["hud_notice"] = "未解锁：跟踪导弹（拾取武器库）"
                    state["hud_notice_until"] = pygame.time.get_ticks() + 1800
                elif event.key == pygame.K_4:
                    if state["player"].set_active_weapon("particle_wave"):
                        state["hud_notice"] = "已切换：粒子波"
                    else:
                        state["hud_notice"] = "未解锁：粒子波（拾取武器库）"
                    state["hud_notice_until"] = pygame.time.get_ticks() + 1800
                elif event.key == pygame.K_p:
                    state["game_paused"] = not state["game_paused"]
                elif event.key == pygame.K_r and state["game_over"]:
                    save_progress(state)
                    save_game_record(state)
                    # 重新开始应回到默认初始生命与状态，不加载上次结束进度
                    state = init_game(load_saved=False, load_record=False)
                elif event.key == pygame.K_ESCAPE:
                    save_progress(state)
                    save_game_record(state)
                    pygame.quit()
                    sys.exit()
            if event.type == pygame.KEYUP:
                if event.key == pygame.K_LEFT:
                    keys["left"] = False
                elif event.key == pygame.K_RIGHT:
                    keys["right"] = False
                elif event.key == pygame.K_UP:
                    keys["up"] = False
                elif event.key == pygame.K_DOWN:
                    keys["down"] = False
                elif event.key == pygame.K_SPACE:
                    keys["shoot"] = False

        if not (state["game_paused"] or state["game_over"]):
            update_gameplay(state, keys)

        draw_game(state)


if __name__ == "__main__":
    main()
