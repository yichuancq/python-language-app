import math
import random

import pygame

from config import (
    CYAN,
    GREEN,
    HEALTH_PICKUP_LIFETIME_MS,
    HEIGHT,
    LIGHT_BLUE,
    MEDAL_PICKUP_LIFETIME_MS,
    ORANGE,
    PLAYER_MAX_HEALTH,
    RED,
    WEAPON_PICKUP_LIFETIME_MS,
    WEAPON_PICKUP_NAMES,
    WHITE,
    WIDTH,
    YELLOW,
)


class Player:
    def __init__(self):
        self.width = 60
        self.height = 50
        self.x = WIDTH // 2 - self.width // 2
        self.y = HEIGHT - self.height - 10
        self.speed = 5
        self.health = PLAYER_MAX_HEALTH
        self.score = 0
        self.level = 1
        self.medals = 0
        self.last_shot = 0
        self.shot_delay = 65
        self.unlocked_weapons = set()
        self.active_weapon = "default"

        self.flame_time = 0
        self.left_flame_offset = [0, 0, 0]
        self.right_flame_offset = [0, 0, 0]
        self.flame_turbulence = 0
        self.flame_length = 38

    def draw(self, screen):
        hull_dark = (28, 42, 36)
        hull_mid = (44, 66, 55)
        hull_light = (72, 98, 84)
        hull_shadow = (16, 24, 20)
        seam_color = (95, 126, 106)
        window_orange = (255, 150, 25)
        window_glow = (255, 205, 95)
        panel_dark = (22, 64, 36)
        detail_color = (36, 52, 44)
        core_color = (255, 120, 30)
        trim_teal = (92, 220, 138)
        rear_blue = (52, 150, 86)

        cx = self.x + self.width // 2
        top = self.y
        bottom = self.y + self.height

        hull_outer = [
            (cx, top - 2),
            (self.x + 8, top + 8),
            (self.x - 2, top + 22),
            (self.x + 6, bottom - 8),
            (self.x + self.width - 6, bottom - 8),
            (self.x + self.width + 2, top + 22),
            (self.x + self.width - 8, top + 8),
        ]
        hull_mid_poly = [
            (cx, top + 4),
            (self.x + 14, top + 14),
            (self.x + 10, top + 30),
            (self.x + 14, bottom - 12),
            (self.x + self.width - 14, bottom - 12),
            (self.x + self.width - 10, top + 30),
            (self.x + self.width - 14, top + 14),
        ]
        belly_panel = [
            (cx, top + 22),
            (self.x + 18, top + 30),
            (self.x + 20, bottom - 10),
            (self.x + self.width - 20, bottom - 10),
            (self.x + self.width - 18, top + 30),
        ]
        pygame.draw.polygon(screen, hull_dark, hull_outer)
        pygame.draw.polygon(screen, hull_mid, hull_mid_poly)
        pygame.draw.polygon(screen, hull_shadow, belly_panel)

        left_fin = [
            (self.x + 9, top + 12),
            (self.x - 24, top + 26),
            (self.x - 16, top + 42),
            (self.x + 7, bottom - 10),
        ]
        right_fin = [
            (self.x + self.width - 9, top + 12),
            (self.x + self.width + 24, top + 26),
            (self.x + self.width + 16, top + 42),
            (self.x + self.width - 7, bottom - 10),
        ]
        pygame.draw.polygon(screen, hull_mid, left_fin)
        pygame.draw.polygon(screen, hull_mid, right_fin)
        pygame.draw.polygon(screen, seam_color, left_fin, 1)
        pygame.draw.polygon(screen, seam_color, right_fin, 1)

        canopy_rect = pygame.Rect(cx - 18, top + 8, 36, 20)
        pygame.draw.ellipse(screen, hull_light, canopy_rect.inflate(8, 4))
        pygame.draw.ellipse(screen, window_orange, canopy_rect)
        pygame.draw.ellipse(screen, window_glow, (cx - 10, top + 10, 18, 8))
        pygame.draw.line(screen, (255, 225, 140), (cx - 13, top + 20), (cx + 13, top + 20), 1)

        pygame.draw.polygon(screen, seam_color, hull_outer, 2)
        pygame.draw.polygon(screen, detail_color, hull_mid_poly, 1)
        pygame.draw.line(screen, seam_color, (self.x + 12, top + 28), (self.x + self.width - 12, top + 28), 1)
        pygame.draw.line(screen, seam_color, (self.x + 15, top + 36), (self.x + self.width - 15, top + 36), 1)
        pygame.draw.line(screen, detail_color, (cx, top + 2), (cx, bottom - 10), 1)

        core_radius = 7
        core_x = cx
        core_y = bottom - 19
        for i in range(3):
            r = core_radius * (3 - i)
            glow = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 120, 30, 45 - i * 12), (r, r), r)
            screen.blit(glow, (core_x - r, core_y - r))
        pygame.draw.circle(screen, core_color, (core_x, core_y), core_radius)
        pygame.draw.circle(screen, window_glow, (core_x, core_y), 3)

        left_engine_x = self.x + self.width // 4
        right_engine_x = self.x + 3 * self.width // 4
        for ex in (left_engine_x, right_engine_x):
            pygame.draw.rect(screen, panel_dark, (ex - 11, bottom - 15, 22, 10), border_radius=2)
            pygame.draw.rect(screen, trim_teal, (ex - 8, bottom - 13, 16, 6), border_radius=2)
            pygame.draw.line(screen, (200, 245, 230), (ex - 5, bottom - 10), (ex + 5, bottom - 10), 1)

        pygame.draw.rect(screen, panel_dark, (self.x + 14, top + 20, 8, 12), border_radius=2)
        pygame.draw.rect(screen, panel_dark, (self.x + self.width - 22, top + 20, 8, 12), border_radius=2)
        pygame.draw.circle(screen, trim_teal, (cx, top + 7), 2)
        pygame.draw.circle(screen, seam_color, (self.x + 19, top + 23), 2)
        pygame.draw.circle(screen, seam_color, (self.x + self.width - 19, top + 23), 2)

        self.flame_time += 0.15

        def generate_flame_points(base_x, base_y, flame_length, time_offset):
            points = []
            flame_width = 20
            points.append((base_x - flame_width // 2, base_y))
            points.append((base_x + flame_width // 2, base_y))

            flame_segments = 4
            for i in range(flame_segments):
                segment_ratio = (i + 1) / flame_segments
                segment_height = segment_ratio * flame_length
                segment_width = flame_width * (1 - segment_ratio * 0.7)
                main_wave = math.sin(self.flame_time * 3 + time_offset + i * 0.8) * 3
                secondary_wave = math.sin(self.flame_time * 5 + time_offset + i * 1.2) * 2
                turbulence = random.uniform(-2.5, 2.5) * (1 - segment_ratio * 0.3)
                left_offset = main_wave + secondary_wave * 0.5 + turbulence
                right_offset = main_wave - secondary_wave * 0.5 + turbulence
                left_sway = random.uniform(-1, 1) * (1 + segment_ratio)
                right_sway = random.uniform(-1, 1) * (1 + segment_ratio)
                points.append((base_x - segment_width // 2 + left_offset + left_sway, base_y + segment_height))
                points.append((base_x + segment_width // 2 + right_offset + right_sway, base_y + segment_height))

            tip_wave = math.sin(self.flame_time * 4 + time_offset) * 4
            tip_turbulence = random.uniform(-3, 3)
            tip_height_variation = random.uniform(0, flame_length * 0.3)
            points.append((base_x + tip_wave + tip_turbulence, base_y + flame_length + tip_height_variation))
            return points

        current_flame_length = self.flame_length + random.uniform(-3, 5)
        left_flame_base_x = self.x + self.width // 4
        left_flame_base_y = self.y + self.height
        right_flame_base_x = self.x + 3 * self.width // 4
        right_flame_base_y = self.y + self.height

        left_flame_points = generate_flame_points(left_flame_base_x, left_flame_base_y, current_flame_length, 0)
        right_flame_points = generate_flame_points(right_flame_base_x, right_flame_base_y, current_flame_length, math.pi)
        left_core_points = generate_flame_points(left_flame_base_x, left_flame_base_y, current_flame_length * 0.4, 0)
        right_core_points = generate_flame_points(right_flame_base_x, right_flame_base_y, current_flame_length * 0.4, math.pi)
        left_inner_points = generate_flame_points(left_flame_base_x, left_flame_base_y, current_flame_length * 0.7, 0)
        right_inner_points = generate_flame_points(right_flame_base_x, right_flame_base_y, current_flame_length * 0.7, math.pi)
        left_middle_points = generate_flame_points(left_flame_base_x, left_flame_base_y, current_flame_length * 0.9, 0)
        right_middle_points = generate_flame_points(right_flame_base_x, right_flame_base_y, current_flame_length * 0.9, math.pi)

        pygame.draw.polygon(screen, (0, 50, 150), left_flame_points)
        pygame.draw.polygon(screen, (0, 50, 150), right_flame_points)
        pygame.draw.polygon(screen, (0, 100, 255), left_middle_points)
        pygame.draw.polygon(screen, (0, 100, 255), right_middle_points)
        pygame.draw.polygon(screen, (0, 200, 255), left_inner_points)
        pygame.draw.polygon(screen, (0, 200, 255), right_inner_points)
        pygame.draw.polygon(screen, WHITE, left_core_points)
        pygame.draw.polygon(screen, WHITE, right_core_points)

        if random.random() < 0.3:
            particle_size = random.uniform(1, 3)
            particle_color = random.choice([WHITE, CYAN, (0, 200, 255), (0, 100, 255)])
            pygame.draw.circle(
                screen,
                particle_color,
                (int(left_flame_base_x + random.uniform(-8, 8)), int(left_flame_base_y + random.uniform(5, current_flame_length - 5))),
                int(particle_size),
            )
            particle_color = random.choice([WHITE, CYAN, (0, 200, 255), (0, 100, 255)])
            pygame.draw.circle(
                screen,
                particle_color,
                (int(right_flame_base_x + random.uniform(-8, 8)), int(right_flame_base_y + random.uniform(5, current_flame_length - 5))),
                int(particle_size),
            )

        pygame.draw.line(screen, detail_color, (self.x + self.width // 2, self.y), (self.x + self.width // 2, self.y + self.height), 1)
        pygame.draw.line(screen, detail_color, (self.x, self.y + self.height // 2), (self.x + self.width // 4, self.y + self.height), 1)
        pygame.draw.line(screen, detail_color, (self.x + self.width, self.y + self.height // 2), (self.x + 3 * self.width // 4, self.y + self.height), 1)

        # 去掉玩家机体头顶生命柱，生命信息由HUD统一显示

    def move(self, direction):
        if direction == "left" and self.x > 0:
            self.x -= self.speed
        elif direction == "right" and self.x < WIDTH - self.width:
            self.x += self.speed
        elif direction == "up" and self.y > 0:
            self.y -= self.speed
        elif direction == "down" and self.y < HEIGHT - self.height:
            self.y += self.speed

    def shoot(self, bullets, current_time, particle_waves=None):
        """按当前主武器发射弹药，控制射速与弹型。"""
        current_delay = self.shot_delay
        if self.active_weapon == "particle_wave":
            # 粒子波是强力武器，单独控制更长冷却
            current_delay = max(current_delay, 420)

        if current_time - self.last_shot > current_delay:
            # 默认武器
            if self.active_weapon == "default":
                bullets.append(Bullet(self.x + self.width // 2, self.y, "up"))
                bullets.append(Bullet(self.x + self.width // 4, self.y + 20, "up"))
                bullets.append(Bullet(self.x + 3 * self.width // 4, self.y + 20, "up"))
                bullets.append(Bullet(self.x + self.width // 6, self.y + 15, "up-left"))
                bullets.append(Bullet(self.x + 5 * self.width // 6, self.y + 15, "up-right"))
                bullets.append(Bullet(self.x + self.width // 2 - 7, self.y + 8, "up"))
                bullets.append(Bullet(self.x + self.width // 2 + 7, self.y + 8, "up"))

            # 散弹主武器
            elif self.active_weapon == "shotgun":
                muzzle_x = self.x + self.width // 2
                muzzle_y = self.y + 8
                for angle in (-34, -24, -14, -7, 0, 7, 14, 24, 34):
                    bullets.append(AngleBullet(muzzle_x, muzzle_y, angle, speed=10, color=(255, 210, 120), damage=8))

            # 激光主武器
            elif self.active_weapon == "laser":
                bullets.append(LaserBullet(self.x + self.width // 2, self.y))
                bullets.append(LaserBullet(self.x + self.width // 2 - 10, self.y + 8))
                bullets.append(LaserBullet(self.x + self.width // 2 + 10, self.y + 8))

            # 跟踪导弹主武器
            elif self.active_weapon == "homing_missile":
                bullets.append(HomingMissile(self.x + self.width // 2, self.y + 5))
                bullets.append(Bullet(self.x + self.width // 4, self.y + 20, "up", speed=8, damage=8))
                bullets.append(Bullet(self.x + 3 * self.width // 4, self.y + 20, "up", speed=8, damage=8))

            # 粒子波主武器
            elif self.active_weapon == "particle_wave":
                if particle_waves is not None:
                    particle_waves.append(ParticleWaveEffect(self.x + self.width // 2, self.y + self.height // 2))

            self.last_shot = current_time

    def unlock_weapon(self, weapon_type):
        """解锁武器；首次解锁时自动切换为该武器。"""
        self.unlocked_weapons.add(weapon_type)
        if self.active_weapon == "default":
            self.active_weapon = weapon_type

    def set_active_weapon(self, weapon_type):
        """切换主武器，未解锁武器切换失败。"""
        if weapon_type == "default":
            self.active_weapon = "default"
            return True
        if weapon_type in self.unlocked_weapons:
            self.active_weapon = weapon_type
            return True
        return False

    def get_weapon_labels(self):
        """返回已解锁武器的中文名列表。"""
        return [WEAPON_PICKUP_NAMES[w] for w in sorted(self.unlocked_weapons) if w in WEAPON_PICKUP_NAMES]

    def get_active_weapon_label(self):
        if self.active_weapon == "default":
            return "默认"
        return WEAPON_PICKUP_NAMES.get(self.active_weapon, self.active_weapon)

    def export_progress(self):
        """导出玩家进度，用于持久化存档。"""
        return {
            "health": self.health,
            "score": self.score,
            "level": self.level,
            "medals": self.medals,
            "unlocked_weapons": sorted(self.unlocked_weapons),
            "active_weapon": self.active_weapon,
        }

    def import_progress(self, data):
        """导入玩家进度，并进行边界修正。"""
        if not isinstance(data, dict):
            return
        self.health = int(data.get("health", self.health))
        self.score = int(data.get("score", self.score))
        self.level = max(1, int(data.get("level", self.level)))
        self.medals = max(0, int(data.get("medals", self.medals)))
        self.unlocked_weapons = set(data.get("unlocked_weapons", []))
        active_weapon = data.get("active_weapon", "default")
        if active_weapon == "default" or active_weapon in self.unlocked_weapons:
            self.active_weapon = active_weapon
        else:
            self.active_weapon = "default"

        # 修复：重新打开游戏时，生命值/命数不允许以0或1开局
        # 若存档是残局状态（<=1），则恢复默认值。
        if self.health <= 1:
            self.health = PLAYER_MAX_HEALTH
        else:
            self.health = min(self.health, PLAYER_MAX_HEALTH)


class Wingman:
    """僚机：自主飞行 + 航点规划 + 自动攻击。"""

    def __init__(self):
        self.x = None
        self.y = None
        self.width = 30
        self.height = 25
        self.vx = 0.0
        self.vy = 0.0
        self.max_speed = 5.2
        self.steer = 0.22
        self.heading = -math.pi / 2

        self.follow_radius = 96
        self.waypoints = []
        self.current_waypoint_idx = 0
        self.last_replan = 0
        self.replan_interval = 720
        self.attack_range = 260

        self.target_enemy_id = None
        self.last_shot = 0
        self.shot_delay = 130
        self.flame_length = 19
        self.flame_width = 10

    @staticmethod
    def _distance_sq(ax, ay, bx, by):
        return (ax - bx) ** 2 + (ay - by) ** 2

    def _choose_target(self, enemies):
        if not enemies:
            return None
        living = [e for e in enemies if e.health > 0]
        if not living:
            return None

        if self.target_enemy_id is not None:
            for e in living:
                if id(e) == self.target_enemy_id:
                    return e

        # 优先大型敌机，其次最近敌机
        weighted = sorted(
            living,
            key=lambda e: (
                0 if e.type == "star_destroyer" else 1 if e.type == "bomber" else 2,
                self._distance_sq(self.x, self.y, e.x + e.width / 2, e.y + e.height / 2),
            ),
        )
        target = weighted[0]
        self.target_enemy_id = id(target)
        return target

    def _plan_waypoints(self, player, target=None):
        px = player.x + player.width / 2
        py = player.y + player.height / 2

        if target is not None:
            tx = target.x + target.width / 2
            ty = target.y + target.height / 2
            # 攻击态：优先去目标侧后方，形成包夹
            side = -1 if tx > px else 1
            wp1 = (px + side * self.follow_radius * 0.8, py - 30)
            wp2 = (tx + side * 40, ty + 18)
            wp3 = (px - side * self.follow_radius * 0.55, py + 10)
            self.waypoints = [wp1, wp2, wp3]
        else:
            # 巡航态：围绕玩家做小圆弧路径
            self.waypoints = [
                (px - self.follow_radius, py - 20),
                (px - self.follow_radius * 0.45, py - 55),
                (px + self.follow_radius * 0.1, py - 18),
                (px - self.follow_radius * 0.25, py + 20),
            ]
        self.current_waypoint_idx = 0

    def _move_towards_waypoint(self):
        if not self.waypoints:
            return
        tx, ty = self.waypoints[self.current_waypoint_idx]
        dx = tx - self.x
        dy = ty - self.y
        dist = math.hypot(dx, dy)
        if dist < 10:
            self.current_waypoint_idx = (self.current_waypoint_idx + 1) % len(self.waypoints)
            tx, ty = self.waypoints[self.current_waypoint_idx]
            dx = tx - self.x
            dy = ty - self.y
            dist = max(1.0, math.hypot(dx, dy))

        desired_vx = self.max_speed * dx / max(1.0, dist)
        desired_vy = self.max_speed * dy / max(1.0, dist)
        self.vx += (desired_vx - self.vx) * self.steer
        self.vy += (desired_vy - self.vy) * self.steer

        speed = math.hypot(self.vx, self.vy)
        if speed > self.max_speed:
            k = self.max_speed / speed
            self.vx *= k
            self.vy *= k

        self.x += self.vx
        self.y += self.vy

        if abs(self.vx) + abs(self.vy) > 0.1:
            self.heading = math.atan2(self.vy, self.vx)

        # 保证僚机仍在屏幕内
        self.x = max(6, min(WIDTH - self.width - 6, self.x))
        self.y = max(6, min(HEIGHT - self.height - 6, self.y))

    def update(self, player, enemies, current_time):
        # 僚机尺寸：主机的一半
        self.width = max(24, player.width // 2)
        self.height = max(20, player.height // 2)

        # 初始刷位到玩家侧后方
        if self.x is None or self.y is None:
            self.x = player.x + player.width / 2 - self.follow_radius
            self.y = player.y + 8

        target = self._choose_target(enemies)
        should_attack = (
            target is not None
            and self._distance_sq(self.x, self.y, target.x + target.width / 2, target.y + target.height / 2)
            < self.attack_range**2
        )

        # 周期性重规划路径
        if current_time - self.last_replan > self.replan_interval or not self.waypoints:
            self._plan_waypoints(player, target if should_attack else None)
            self.last_replan = current_time

        self._move_towards_waypoint()

    def draw(self, screen):
        if self.x is None or self.y is None:
            return
        x = int(self.x)
        y = int(self.y)
        cx = x + self.width // 2
        top = y
        bottom = y + self.height

        # 直接复用主机同款外观参数
        hull_dark = (28, 42, 36)
        hull_mid = (44, 66, 55)
        hull_light = (72, 98, 84)
        hull_shadow = (16, 24, 20)
        seam_color = (95, 126, 106)
        window_orange = (255, 150, 25)
        window_glow = (255, 205, 95)
        panel_dark = (20, 34, 72)
        detail_color = (36, 52, 44)
        core_color = (255, 120, 30)
        trim_teal = (88, 170, 255)
        rear_blue = (46, 106, 210)

        hull_outer = [
            (cx, top - 2),
            (x + 8, top + 8),
            (x - 2, top + 22),
            (x + 6, bottom - 8),
            (x + self.width - 6, bottom - 8),
            (x + self.width + 2, top + 22),
            (x + self.width - 8, top + 8),
        ]
        hull_mid_poly = [
            (cx, top + 4),
            (x + 14, top + 14),
            (x + 10, top + 30),
            (x + 14, bottom - 12),
            (x + self.width - 14, bottom - 12),
            (x + self.width - 10, top + 30),
            (x + self.width - 14, top + 14),
        ]
        belly_panel = [
            (cx, top + 22),
            (x + 18, top + 30),
            (x + 20, bottom - 10),
            (x + self.width - 20, bottom - 10),
            (x + self.width - 18, top + 30),
        ]
        pygame.draw.polygon(screen, hull_dark, hull_outer)
        pygame.draw.polygon(screen, hull_mid, hull_mid_poly)
        pygame.draw.polygon(screen, hull_shadow, belly_panel)

        left_fin = [
            (x + 9, top + 12),
            (x - 24, top + 26),
            (x - 16, top + 42),
            (x + 7, bottom - 10),
        ]
        right_fin = [
            (x + self.width - 9, top + 12),
            (x + self.width + 24, top + 26),
            (x + self.width + 16, top + 42),
            (x + self.width - 7, bottom - 10),
        ]
        pygame.draw.polygon(screen, hull_mid, left_fin)
        pygame.draw.polygon(screen, hull_mid, right_fin)
        pygame.draw.polygon(screen, seam_color, left_fin, 1)
        pygame.draw.polygon(screen, seam_color, right_fin, 1)

        canopy_rect = pygame.Rect(cx - 18, top + 8, 36, 20)
        pygame.draw.ellipse(screen, hull_light, canopy_rect.inflate(8, 4))
        pygame.draw.ellipse(screen, window_orange, canopy_rect)
        pygame.draw.ellipse(screen, window_glow, (cx - 10, top + 10, 18, 8))
        pygame.draw.line(screen, (255, 225, 140), (cx - 13, top + 20), (cx + 13, top + 20), 1)

        pygame.draw.polygon(screen, seam_color, hull_outer, 2)
        pygame.draw.polygon(screen, detail_color, hull_mid_poly, 1)
        pygame.draw.line(screen, seam_color, (x + 12, top + 28), (x + self.width - 12, top + 28), 1)
        pygame.draw.line(screen, seam_color, (x + 15, top + 36), (x + self.width - 15, top + 36), 1)
        pygame.draw.line(screen, detail_color, (cx, top + 2), (cx, bottom - 10), 1)

        core_radius = 7
        core_x = cx
        core_y = bottom - 19
        for i in range(3):
            r = core_radius * (3 - i)
            glow = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 120, 30, 45 - i * 12), (r, r), r)
            screen.blit(glow, (core_x - r, core_y - r))
        pygame.draw.circle(screen, core_color, (core_x, core_y), core_radius)
        pygame.draw.circle(screen, window_glow, (core_x, core_y), 3)

        left_engine_x = x + self.width // 4
        right_engine_x = x + 3 * self.width // 4
        for ex in (left_engine_x, right_engine_x):
            pygame.draw.rect(screen, panel_dark, (ex - 11, bottom - 15, 22, 10), border_radius=2)
            pygame.draw.rect(screen, rear_blue, (ex - 9, bottom - 14, 18, 8), border_radius=2)
            pygame.draw.rect(screen, trim_teal, (ex - 8, bottom - 13, 16, 6), border_radius=2)
            pygame.draw.line(screen, (200, 245, 230), (ex - 5, bottom - 10), (ex + 5, bottom - 10), 1)

            # 红色尾焰（僚机推进火焰）
            flame_len = int(self.flame_length + random.uniform(-3, 5))
            half_outer = self.flame_width // 2
            half_inner = max(2, int(self.flame_width * 0.3))
            flame_outer = [
                (ex - half_outer, bottom - 2),
                (ex + half_outer, bottom - 2),
                (ex + random.randint(-2, 2), bottom + flame_len),
            ]
            flame_inner = [
                (ex - half_inner, bottom - 1),
                (ex + half_inner, bottom - 1),
                (ex + random.randint(-1, 1), bottom + flame_len - 4),
            ]
            pygame.draw.polygon(screen, (210, 45, 45), flame_outer)
            pygame.draw.polygon(screen, (255, 95, 95), flame_inner)

        pygame.draw.rect(screen, panel_dark, (x + 14, top + 20, 8, 12), border_radius=2)
        pygame.draw.rect(screen, panel_dark, (x + self.width - 22, top + 20, 8, 12), border_radius=2)
        pygame.draw.circle(screen, trim_teal, (cx, top + 7), 2)
        pygame.draw.circle(screen, seam_color, (x + 19, top + 23), 2)
        pygame.draw.circle(screen, seam_color, (x + self.width - 19, top + 23), 2)

    def auto_attack(self, enemies, bullets, current_time):
        if current_time - self.last_shot < self.shot_delay:
            return
        living = [enemy for enemy in enemies if enemy.health > 0]
        if not living:
            return

        cx = self.x + self.width / 2
        cy = self.y + self.height / 2
        target = min(living, key=lambda e: (e.x + e.width / 2 - cx) ** 2 + (e.y + e.height / 2 - cy) ** 2)

        tx = target.x + target.width / 2
        ty = target.y + target.height / 2
        dx = tx - cx
        dy = ty - cy
        # 简单预判：考虑目标垂向速度
        lead_t = max(2.0, min(10.0, math.hypot(dx, dy) / 45.0))
        ty += target.speed * lead_t
        dx = tx - cx
        dy = ty - cy
        # 角度换算：0度向上，正角向右
        angle_deg = math.degrees(math.atan2(dx, -dy))
        angle_deg = max(-65, min(65, angle_deg))

        # 火力提升：三连发扇形 + 提高弹速与伤害
        muzzle_x = cx + 10
        muzzle_y = cy
        for spread in (-11, 0, 11):
            bullets.append(
                AngleBullet(
                    muzzle_x,
                    muzzle_y,
                    angle_deg + spread,
                    speed=12.5,
                    color=(255, 180, 120),
                    damage=13,
                )
            )
        self.last_shot = current_time


class Enemy:
    def __init__(self, player_level):
        self.width = 40
        self.height = 30
        self.x = random.randint(0, WIDTH - self.width)
        self.y = random.randint(-100, -50)
        self.level = max(1, int(player_level))
        self.speed = random.uniform(1, 3) + player_level * 0.2
        self.max_health = 30 + player_level * 5
        self.health = self.max_health
        self.type = random.choice(["tie_fighter", "x_wing", "star_destroyer", "interceptor", "bomber"])
        self.style_phase = (self.level - 1) % 6

        if self.type == "x_wing":
            self.width = 45
            self.height = 35
            self.max_health = 50 + player_level * 8
            self.health = self.max_health
            self.speed = random.uniform(0.8, 2.5) + player_level * 0.15
        elif self.type == "interceptor":
            self.width = 34
            self.height = 26
            self.max_health = 24 + player_level * 4
            self.health = self.max_health
            self.speed = random.uniform(2.2, 3.6) + player_level * 0.22
        elif self.type == "bomber":
            self.width = 62
            self.height = 44
            self.max_health = 75 + player_level * 10
            self.health = self.max_health
            self.speed = random.uniform(0.6, 1.6) + player_level * 0.12
        elif self.type == "star_destroyer":
            self.width = 80
            self.height = 60
            self.max_health = 100 + player_level * 15
            self.health = self.max_health
            self.speed = (random.uniform(0.5, 1.5) + player_level * 0.1) * 0.6

    @staticmethod
    def _clamp_color(color):
        return tuple(max(0, min(255, int(c))) for c in color)

    def _style_color(self, base_color, strength=1.0):
        """按关卡阶段对基础颜色做偏移，让同类敌机外观分关卡变化。"""
        phase = self.style_phase
        # 6套风格偏移：冷蓝、紫红、青绿、金橙、灰银、深红
        offsets = [
            (-18, -8, 28),
            (20, -18, 20),
            (-20, 24, -6),
            (26, 16, -24),
            (12, 12, 12),
            (24, -6, -6),
        ]
        dr, dg, db = offsets[phase]
        return self._clamp_color(
            (
                base_color[0] + dr * strength,
                base_color[1] + dg * strength,
                base_color[2] + db * strength,
            )
        )

    def draw(self, screen):
        if self.type == "tie_fighter":
            self._draw_tie_fighter(screen)
        elif self.type == "x_wing":
            self._draw_x_wing(screen)
        elif self.type == "interceptor":
            self._draw_interceptor(screen)
        elif self.type == "bomber":
            self._draw_bomber(screen)
        else:
            self._draw_star_destroyer(screen)

        health_ratio = self.health / max(1, self.max_health)
        pygame.draw.rect(screen, RED, (self.x, self.y - 5, self.width, 3))
        pygame.draw.rect(screen, GREEN, (self.x, self.y - 5, self.width * health_ratio, 3))

    def _draw_tie_fighter(self, screen):
        hull_dark = self._style_color((24, 38, 32), 1.0)
        hull_mid = self._style_color((38, 58, 48), 1.0)
        seam = self._style_color((88, 120, 100), 0.8)
        canopy = self._style_color((255, 145, 30), 0.35)
        canopy_glow = self._style_color((255, 210, 100), 0.25)
        engine = self._style_color((55, 160, 140), 0.9)
        cx = self.x + self.width // 2
        top = self.y
        bottom = self.y + self.height
        hull = [(cx, top + 1), (self.x + 8, top + 9), (self.x + 6, bottom - 7), (self.x + self.width - 6, bottom - 7), (self.x + self.width - 8, top + 9)]
        inner = [(cx, top + 4), (self.x + 12, top + 12), (self.x + 13, bottom - 10), (self.x + self.width - 13, bottom - 10), (self.x + self.width - 12, top + 12)]
        left_fin = [(self.x + 9, top + 12), (self.x - 11, top + 17), (self.x + 7, bottom - 8)]
        right_fin = [(self.x + self.width - 9, top + 12), (self.x + self.width + 11, top + 17), (self.x + self.width - 7, bottom - 8)]
        pygame.draw.polygon(screen, hull_dark, hull)
        pygame.draw.polygon(screen, hull_mid, inner)
        pygame.draw.polygon(screen, hull_mid, left_fin)
        pygame.draw.polygon(screen, hull_mid, right_fin)
        pygame.draw.polygon(screen, seam, hull, 1)
        pygame.draw.ellipse(screen, canopy, (cx - 9, top + 8, 18, 11))
        pygame.draw.ellipse(screen, canopy_glow, (cx - 5, top + 9, 8, 4))
        for ex in (self.x + self.width // 3, self.x + 2 * self.width // 3):
            pygame.draw.rect(screen, (16, 24, 20), (ex - 4, bottom - 9, 8, 5), border_radius=2)
            pygame.draw.rect(screen, engine, (ex - 3, bottom - 8, 6, 3), border_radius=2)

    def _draw_x_wing(self, screen):
        hull_dark = self._style_color((22, 35, 30), 1.0)
        hull_mid = self._style_color((40, 62, 52), 1.0)
        hull_shadow = self._style_color((14, 22, 19), 0.8)
        seam = self._style_color((95, 126, 106), 0.8)
        canopy = self._style_color((255, 152, 28), 0.35)
        canopy_glow = self._style_color((255, 208, 102), 0.25)
        engine = self._style_color((58, 180, 150), 0.9)
        cx = self.x + self.width // 2
        cy = self.y + self.height // 2
        top = self.y
        bottom = self.y + self.height
        body = [(cx, top + 1), (self.x + 8, top + 12), (self.x + 10, bottom - 8), (self.x + self.width - 10, bottom - 8), (self.x + self.width - 8, top + 12)]
        belly = [(cx, top + 16), (self.x + 14, top + 24), (self.x + 15, bottom - 9), (self.x + self.width - 15, bottom - 9), (self.x + self.width - 14, top + 24)]
        pygame.draw.polygon(screen, hull_dark, body)
        pygame.draw.polygon(screen, hull_mid, [(cx, top + 5), (self.x + 12, top + 14), (self.x + 12, bottom - 10), (self.x + self.width - 12, bottom - 10), (self.x + self.width - 12, top + 14)])
        pygame.draw.polygon(screen, hull_shadow, belly)
        wings = [
            [(self.x + self.width // 4, cy), (self.x - 16, top + 10), (self.x - 7, top + 18), (self.x + self.width // 4 + 5, cy + 2)],
            [(self.x + 3 * self.width // 4, cy), (self.x + self.width + 16, top + 10), (self.x + self.width + 7, top + 18), (self.x + 3 * self.width // 4 - 5, cy + 2)],
            [(self.x + self.width // 4, cy), (self.x - 16, bottom - 10), (self.x - 7, bottom - 18), (self.x + self.width // 4 + 5, cy - 2)],
            [(self.x + 3 * self.width // 4, cy), (self.x + self.width + 16, bottom - 10), (self.x + self.width + 7, bottom - 18), (self.x + 3 * self.width // 4 - 5, cy - 2)],
        ]
        for wing in wings:
            pygame.draw.polygon(screen, hull_mid, wing)
            pygame.draw.polygon(screen, seam, wing, 1)
        pygame.draw.polygon(screen, seam, body, 1)
        pygame.draw.ellipse(screen, canopy, (cx - 10, top + 9, 20, 12))
        pygame.draw.ellipse(screen, canopy_glow, (cx - 5, top + 10, 8, 4))
        for ex in (self.x + 15, self.x + self.width - 15):
            pygame.draw.rect(screen, (16, 24, 20), (ex - 5, bottom - 11, 10, 7), border_radius=2)
            pygame.draw.rect(screen, engine, (ex - 3, bottom - 9, 6, 4), border_radius=2)

    def _draw_star_destroyer(self, screen):
        hull_dark = self._style_color((20, 32, 28), 1.0)
        hull_mid = self._style_color((34, 52, 44), 1.0)
        hull_light = self._style_color((58, 84, 72), 0.9)
        seam = self._style_color((88, 118, 100), 0.8)
        canopy = self._style_color((245, 145, 26), 0.35)
        canopy_glow = self._style_color((255, 205, 100), 0.25)
        engine = self._style_color((62, 182, 152), 0.9)
        cx = self.x + self.width // 2
        top = self.y
        bottom = self.y + self.height
        hull = [(cx, top + 1), (self.x + 8, top + 12), (self.x + 5, top + 25), (self.x + 12, bottom - 8), (self.x + self.width - 12, bottom - 8), (self.x + self.width - 5, top + 25), (self.x + self.width - 8, top + 12)]
        mid = [(cx, top + 6), (self.x + 16, top + 16), (self.x + 14, bottom - 12), (self.x + self.width - 14, bottom - 12), (self.x + self.width - 16, top + 16)]
        belly = [(cx, top + 22), (self.x + 20, top + 31), (self.x + 22, bottom - 10), (self.x + self.width - 22, bottom - 10), (self.x + self.width - 20, top + 31)]
        pygame.draw.polygon(screen, hull_dark, hull)
        pygame.draw.polygon(screen, hull_mid, mid)
        pygame.draw.polygon(screen, (14, 22, 18), belly)
        pygame.draw.polygon(screen, seam, hull, 2)
        left_fin = [(self.x + 10, top + 18), (self.x - 16, top + 28), (self.x + 9, bottom - 11)]
        right_fin = [(self.x + self.width - 10, top + 18), (self.x + self.width + 16, top + 28), (self.x + self.width - 9, bottom - 11)]
        pygame.draw.polygon(screen, hull_light, left_fin)
        pygame.draw.polygon(screen, hull_light, right_fin)
        pygame.draw.polygon(screen, seam, left_fin, 1)
        pygame.draw.polygon(screen, seam, right_fin, 1)
        canopy_rect = pygame.Rect(cx - 13, top + 10, 26, 14)
        pygame.draw.ellipse(screen, hull_light, canopy_rect.inflate(6, 4))
        pygame.draw.ellipse(screen, canopy, canopy_rect)
        pygame.draw.ellipse(screen, canopy_glow, (cx - 7, top + 11, 11, 5))
        for i in range(4):
            y = top + 22 + i * 8
            pygame.draw.line(screen, seam, (self.x + 16, y), (self.x + self.width - 16, y), 1)
        for ex in (self.x + self.width // 3, self.x + self.width // 2, self.x + 2 * self.width // 3):
            pygame.draw.rect(screen, (16, 24, 20), (ex - 6, bottom - 13, 12, 8), border_radius=2)
            pygame.draw.rect(screen, engine, (ex - 4, bottom - 11, 8, 5), border_radius=2)

    def _draw_interceptor(self, screen):
        """高速拦截机：窄机身 + 前掠翼。"""
        hull_dark = self._style_color((18, 30, 26), 1.0)
        hull_mid = self._style_color((42, 66, 55), 0.9)
        seam = self._style_color((96, 128, 108), 0.8)
        engine = self._style_color((80, 210, 180), 0.8)
        canopy = self._style_color((255, 160, 40), 0.3)

        cx = self.x + self.width // 2
        top = self.y
        bottom = self.y + self.height

        body = [
            (cx, top + 1),
            (self.x + 9, top + 10),
            (self.x + 11, bottom - 8),
            (self.x + self.width - 11, bottom - 8),
            (self.x + self.width - 9, top + 10),
        ]
        left_wing = [(self.x + 10, top + 13), (self.x - 10, top + 8), (self.x + 9, top + 22)]
        right_wing = [(self.x + self.width - 10, top + 13), (self.x + self.width + 10, top + 8), (self.x + self.width - 9, top + 22)]

        pygame.draw.polygon(screen, hull_dark, body)
        pygame.draw.polygon(screen, hull_mid, left_wing)
        pygame.draw.polygon(screen, hull_mid, right_wing)
        pygame.draw.polygon(screen, seam, body, 1)
        pygame.draw.ellipse(screen, canopy, (cx - 7, top + 7, 14, 8))
        pygame.draw.line(screen, seam, (cx, top + 3), (cx, bottom - 8), 1)
        pygame.draw.rect(screen, engine, (cx - 4, bottom - 8, 8, 4), border_radius=2)

    def _draw_bomber(self, screen):
        """B-2 风格飞翼轰炸机：飞翼轮廓 + 锯齿尾缘 + 低可视度座舱。"""
        hull_dark = self._style_color((18, 24, 22), 1.0)
        hull_mid = self._style_color((34, 44, 40), 0.9)
        hull_light = self._style_color((64, 76, 70), 0.7)
        seam = self._style_color((90, 105, 98), 0.7)
        cockpit = self._style_color((235, 165, 56), 0.22)
        engine = self._style_color((68, 170, 150), 0.8)

        cx = self.x + self.width // 2
        top = self.y
        bottom = self.y + self.height
        mid_y = top + self.height * 0.55

        # 外轮廓：前缘平滑，后缘带锯齿，整体更像B-2飞翼
        wing_outline = [
            (cx, top + 2),
            (self.x + 10, top + 12),
            (self.x + 4, top + 20),
            (self.x + 2, top + 28),
            (self.x + 12, bottom - 7),
            (self.x + 22, bottom - 12),
            (cx - 4, bottom - 6),
            (cx + 4, bottom - 6),
            (self.x + self.width - 22, bottom - 12),
            (self.x + self.width - 12, bottom - 7),
            (self.x + self.width - 2, top + 28),
            (self.x + self.width - 4, top + 20),
            (self.x + self.width - 10, top + 12),
        ]

        # 中央上表面板
        center_panel = [
            (cx, top + 6),
            (self.x + 18, top + 16),
            (self.x + 18, top + 26),
            (cx, bottom - 10),
            (self.x + self.width - 18, top + 26),
            (self.x + self.width - 18, top + 16),
        ]

        pygame.draw.polygon(screen, hull_dark, wing_outline)
        pygame.draw.polygon(screen, hull_mid, center_panel)
        pygame.draw.polygon(screen, seam, wing_outline, 2)

        # 座舱（低矮扁平）
        pygame.draw.ellipse(screen, cockpit, (cx - 10, top + 10, 20, 8))
        pygame.draw.line(screen, hull_light, (cx - 6, top + 13), (cx + 6, top + 13), 1)

        # 飞翼分段线
        pygame.draw.line(screen, seam, (self.x + 12, top + 24), (cx - 8, bottom - 9), 1)
        pygame.draw.line(screen, seam, (self.x + self.width - 12, top + 24), (cx + 8, bottom - 9), 1)
        pygame.draw.line(screen, seam, (self.x + 24, top + 18), (self.x + self.width - 24, top + 18), 1)

        # 进气口/喷口细节
        pygame.draw.rect(screen, hull_light, (cx - 12, mid_y - 3, 8, 4), border_radius=2)
        pygame.draw.rect(screen, hull_light, (cx + 4, mid_y - 3, 8, 4), border_radius=2)
        pygame.draw.rect(screen, engine, (cx - 15, bottom - 10, 10, 4), border_radius=2)
        pygame.draw.rect(screen, engine, (cx + 5, bottom - 10, 10, 4), border_radius=2)

    def move(self):
        self.y += self.speed
        if random.random() < 0.01:
            self.x += random.randint(-5, 5)
            self.x = max(0, min(self.x, WIDTH - self.width))


class Bullet:
    def __init__(self, x, y, direction, speed=8, color=YELLOW, damage=10):
        self.width = 4
        self.height = 10
        self.x = x - self.width // 2
        self.y = y
        self.speed = speed
        self.direction = direction
        self.color = color
        self.damage = damage

    def draw(self, screen):
        pygame.draw.rect(screen, self.color, (self.x, self.y, self.width, self.height))

    def move(self, enemies=None):
        if self.direction == "up":
            self.y -= self.speed
        elif self.direction == "down":
            self.y += self.speed
        elif self.direction == "up-left":
            self.x -= self.speed // 2
            self.y -= self.speed
        elif self.direction == "up-right":
            self.x += self.speed // 2
            self.y -= self.speed


class AngleBullet(Bullet):
    def __init__(self, x, y, angle_deg, speed=10, color=YELLOW, damage=9):
        super().__init__(x, y, "up", speed=speed, color=color, damage=damage)
        self.vx = math.sin(math.radians(angle_deg)) * speed
        self.vy = -math.cos(math.radians(angle_deg)) * speed

    def move(self, enemies=None):
        self.x += self.vx
        self.y += self.vy


class EnemyBullet(Bullet):
    def __init__(self, x, y):
        super().__init__(x, y, "down", speed=4, color=RED, damage=0)
        self.color = RED


class LaserBullet(Bullet):
    def __init__(self, x, y):
        super().__init__(x, y, "up", speed=14, color=LIGHT_BLUE, damage=30)
        self.width = 5
        self.height = 20

    def draw(self, screen):
        x = int(self.x + self.width // 2)
        y_top = int(self.y)
        y_bottom = int(self.y + self.height)

        # 电流束外层辉光
        pygame.draw.line(screen, (80, 190, 255), (x, y_top), (x, y_bottom), 7)

        # 主电流通道（轻微抖动）
        jitter_points = []
        segments = 4
        for i in range(segments + 1):
            t = i / segments
            py = int(y_top + (y_bottom - y_top) * t)
            px = x + random.randint(-3, 3)
            jitter_points.append((px, py))
        pygame.draw.lines(screen, self.color, False, jitter_points, 3)

        # 电弧分支，增强“电流”质感
        for _ in range(2):
            branch_start = random.randint(1, segments - 1)
            sx, sy = jitter_points[branch_start]
            ex = sx + random.choice([-1, 1]) * random.randint(4, 8)
            ey = sy + random.randint(-4, 4)
            mx = (sx + ex) // 2 + random.randint(-2, 2)
            my = (sy + ey) // 2 + random.randint(-2, 2)
            pygame.draw.lines(screen, (170, 230, 255), False, [(sx, sy), (mx, my), (ex, ey)], 1)

        # 白色内核
        pygame.draw.line(screen, WHITE, (x, y_top), (x, y_bottom), 1)


class HomingMissile(Bullet):
    def __init__(self, x, y, speed=7, damage=35, can_split=True):
        super().__init__(x, y, "up", speed=speed, color=ORANGE, damage=damage)
        self.width = 7
        self.height = 14
        self.vx = 0.0
        self.vy = -self.speed
        self.heading = -math.pi / 2
        self.max_turn = 0.11  # 每帧最大转向角（弧度）
        self.target_enemy_id = None
        self.can_split = can_split

    @staticmethod
    def _normalize_angle(angle):
        while angle > math.pi:
            angle -= math.tau
        while angle < -math.pi:
            angle += math.tau
        return angle

    def move(self, enemies=None, claimed_targets=None):
        """前导预判 + 限角转向的跟踪导弹运动模型。"""
        target = None
        if enemies:
            living_enemies = [enemy for enemy in enemies if enemy.health > 0]
            if living_enemies:
                if self.target_enemy_id is not None:
                    for enemy in living_enemies:
                        if id(enemy) == self.target_enemy_id:
                            target = enemy
                            break

                if target is None:
                    preferred = living_enemies
                    if claimed_targets is not None:
                        unclaimed = [enemy for enemy in living_enemies if id(enemy) not in claimed_targets]
                        if unclaimed:
                            preferred = unclaimed
                    target = min(
                        preferred,
                        key=lambda enemy: (enemy.x + enemy.width // 2 - self.x) ** 2 + (enemy.y + enemy.height // 2 - self.y) ** 2,
                    )
                    self.target_enemy_id = id(target)

                if claimed_targets is not None and target is not None:
                    claimed_targets.add(id(target))

        if target:
            tx = target.x + target.width * 0.5
            ty = target.y + target.height * 0.5
            # 前导预判：导弹更自然地“拦截”而不是追尾抖动
            dx = tx - self.x
            dy = ty - self.y
            dist = math.hypot(dx, dy)
            lead_frames = max(3.0, min(16.0, dist / max(1.0, self.speed)))
            predicted_x = tx
            predicted_y = ty + target.speed * lead_frames

            desired_heading = math.atan2(predicted_y - self.y, predicted_x - self.x)
            delta = self._normalize_angle(desired_heading - self.heading)
            delta = max(-self.max_turn, min(self.max_turn, delta))
            self.heading = self._normalize_angle(self.heading + delta)
        else:
            # 无目标时缓慢回正，避免突然乱摆
            drift_delta = self._normalize_angle(-math.pi / 2 - self.heading)
            drift_delta = max(-self.max_turn * 0.35, min(self.max_turn * 0.35, drift_delta))
            self.heading = self._normalize_angle(self.heading + drift_delta)

        self.vx = math.cos(self.heading) * self.speed
        self.vy = math.sin(self.heading) * self.speed
        self.x += self.vx
        self.y += self.vy

    def draw(self, screen):
        px = int(self.x)
        py = int(self.y)
        # 按当前航向绘制导弹模型，轨迹观感更自然
        fx = math.cos(self.heading)
        fy = math.sin(self.heading)
        sx = -fy
        sy = fx
        tip = (px + fx * 8, py + fy * 8)
        left = (px - fx * 5 + sx * 4, py - fy * 5 + sy * 4)
        right = (px - fx * 5 - sx * 4, py - fy * 5 - sy * 4)
        body = [tip, left, right]
        pygame.draw.polygon(screen, self.color, body)
        pygame.draw.circle(screen, YELLOW, (int(px - fx * 4), int(py - fy * 4)), 2)


class SplitHomingUnit(HomingMissile):
    def __init__(self, x, y, angle_offset_deg):
        super().__init__(x, y, speed=8.5, damage=16, can_split=False)
        self.width = 5
        self.height = 10
        self.max_turn = 0.17
        self.vx = math.sin(math.radians(angle_offset_deg)) * 3.5
        self.vy = -self.speed + math.cos(math.radians(angle_offset_deg)) * 1.2
        self.heading = math.atan2(self.vy, self.vx)
        self.color = (255, 200, 90)

    def draw(self, screen):
        px = int(self.x)
        py = int(self.y)
        fx = math.cos(self.heading)
        fy = math.sin(self.heading)
        sx = -fy
        sy = fx
        tip = (px + fx * 6, py + fy * 6)
        left = (px - fx * 4 + sx * 3, py - fy * 4 + sy * 3)
        right = (px - fx * 4 - sx * 3, py - fy * 4 - sy * 3)
        body = [tip, left, right]
        pygame.draw.polygon(screen, self.color, body)
        pygame.draw.circle(screen, WHITE, (int(px - fx * 3), int(py - fy * 3)), 2)


class ParticleWaveEffect:
    """以玩家为中心扩散的同心粒子波，触波即摧毁敌机。"""

    def __init__(self, x, y):
        self.cx = float(x)
        self.cy = float(y)
        self.rings = [0.0, -42.0, -84.0]
        self.speed = 12.0
        self.max_radius = math.hypot(WIDTH, HEIGHT) + 80
        self.band = 9.0
        self.alive = True
        self.hit_enemy_ids = set()

    def update(self):
        self.rings = [r + self.speed for r in self.rings]
        if self.rings[0] > self.max_radius:
            self.alive = False

    def hits_enemy(self, enemy):
        eid = id(enemy)
        if eid in self.hit_enemy_ids:
            return False
        ex = enemy.x + enemy.width * 0.5
        ey = enemy.y + enemy.height * 0.5
        dist = math.hypot(ex - self.cx, ey - self.cy)
        enemy_radius = max(10.0, math.hypot(enemy.width, enemy.height) * 0.35)
        tolerance = self.band + enemy_radius
        for r in self.rings:
            if r <= 0:
                continue
            if abs(dist - r) <= tolerance:
                self.hit_enemy_ids.add(eid)
                return True
        return False

    def draw(self, screen):
        layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for i, r in enumerate(self.rings):
            if r <= 0:
                continue
            alpha = max(35, 170 - i * 45 - int(r * 0.08))
            color = (125, 220, 255, alpha)
            pygame.draw.circle(layer, color, (int(self.cx), int(self.cy)), int(r), width=3)
        screen.blit(layer, (0, 0))


class WeaponPickup:
    def __init__(self, x, y, weapon_type):
        self.x = x
        self.base_y = y
        self.y = float(y)
        self.weapon_type = weapon_type
        self.radius = 12
        self.created_at = pygame.time.get_ticks()
        self.float_phase = random.uniform(0, math.pi * 2)
        self.float_speed = random.uniform(0.05, 0.09)
        self.label_blink_speed = random.uniform(0.09, 0.13)
        self.alive = True

    def update(self):
        """更新武器库漂浮状态与生命周期。"""
        self.float_phase += self.float_speed
        self.y = self.base_y + math.sin(self.float_phase) * 6
        if pygame.time.get_ticks() - self.created_at > WEAPON_PICKUP_LIFETIME_MS:
            self.alive = False

    def collides_with_player(self, player):
        """检测武器库是否与玩家接触。"""
        left = self.x - self.radius
        top = self.y - self.radius
        size = self.radius * 2
        return (
            left < player.x + player.width
            and left + size > player.x
            and top < player.y + player.height
            and top + size > player.y
        )

    def draw(self, screen, font):
        """绘制武器库图标与闪烁文字提示。"""
        weapon_name = WEAPON_PICKUP_NAMES.get(self.weapon_type, self.weapon_type)
        t = pygame.time.get_ticks()
        blink_on = math.sin(t * self.label_blink_speed * 0.02) > -0.15

        if self.weapon_type == "particle_wave":
            glow_color = (135, 225, 255) if blink_on else (70, 95, 110)
            core_color = (85, 145, 255) if blink_on else (45, 75, 125)
        else:
            glow_color = (255, 180, 70) if blink_on else (90, 90, 90)
            core_color = (0, 220, 200) if blink_on else (40, 120, 120)

        pygame.draw.circle(screen, glow_color, (int(self.x), int(self.y)), self.radius + 3, 2)
        pygame.draw.circle(screen, core_color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(screen, WHITE, (int(self.x), int(self.y)), 4)

        if blink_on:
            text = font.render(f"武器库：{weapon_name}", True, WHITE)
            screen.blit(text, (self.x - text.get_width() // 2, self.y - self.radius - 22))


class MedalPickup:
    def __init__(self, x, y):
        self.x = x
        self.base_y = y
        self.y = float(y)
        self.radius = 11
        self.created_at = pygame.time.get_ticks()
        self.float_phase = random.uniform(0, math.pi * 2)
        self.float_speed = random.uniform(0.05, 0.085)
        self.alive = True

    def update(self):
        """更新勋章漂浮状态与生命周期。"""
        self.float_phase += self.float_speed
        self.y = self.base_y + math.sin(self.float_phase) * 5
        if pygame.time.get_ticks() - self.created_at > MEDAL_PICKUP_LIFETIME_MS:
            self.alive = False

    def collides_with_player(self, player):
        """检测勋章是否与玩家接触。"""
        left = self.x - self.radius
        top = self.y - self.radius
        size = self.radius * 2
        return (
            left < player.x + player.width
            and left + size > player.x
            and top < player.y + player.height
            and top + size > player.y
        )

    def draw(self, screen, font):
        """绘制勋章图标与文字提示。"""
        t = pygame.time.get_ticks()
        blink_on = math.sin(t * 0.02) > -0.2
        outer = (255, 212, 80) if blink_on else (150, 120, 45)
        inner = (255, 236, 160) if blink_on else (120, 105, 70)
        px = int(self.x)
        py = int(self.y)
        pygame.draw.circle(screen, outer, (px, py), self.radius + 2, 2)
        pygame.draw.circle(screen, outer, (px, py), self.radius)
        pygame.draw.circle(screen, inner, (px, py), self.radius - 4)
        pygame.draw.line(screen, (220, 70, 60), (px - 4, py + self.radius - 2), (px - 1, py + self.radius + 4), 3)
        pygame.draw.line(screen, (220, 70, 60), (px + 4, py + self.radius - 2), (px + 1, py + self.radius + 4), 3)
        if blink_on:
            text = font.render("勋章", True, WHITE)
            screen.blit(text, (self.x - text.get_width() // 2, self.y - self.radius - 20))


class HealthPickup:
    def __init__(self, x, y, value):
        self.x = x
        self.base_y = y
        self.y = float(y)
        self.radius = 10
        self.value = int(value)
        self.created_at = pygame.time.get_ticks()
        self.float_phase = random.uniform(0, math.pi * 2)
        self.float_speed = random.uniform(0.05, 0.085)
        self.alive = True

    def update(self):
        """更新能力棒漂浮状态与生命周期。"""
        self.float_phase += self.float_speed
        self.y = self.base_y + math.sin(self.float_phase) * 5
        if pygame.time.get_ticks() - self.created_at > HEALTH_PICKUP_LIFETIME_MS:
            self.alive = False

    def collides_with_player(self, player):
        """检测能力棒是否与玩家接触。"""
        left = self.x - self.radius
        top = self.y - self.radius
        size = self.radius * 2
        return (
            left < player.x + player.width
            and left + size > player.x
            and top < player.y + player.height
            and top + size > player.y
        )

    def draw(self, screen, font):
        """绘制能力棒图标与回复数值提示。"""
        px = int(self.x)
        py = int(self.y)
        pygame.draw.circle(screen, (80, 220, 120), (px, py), self.radius + 2, 2)
        pygame.draw.circle(screen, (40, 170, 90), (px, py), self.radius)
        pygame.draw.line(screen, WHITE, (px - 4, py), (px + 4, py), 2)
        pygame.draw.line(screen, WHITE, (px, py - 4), (px, py + 4), 2)
        text = font.render(f"+{self.value}", True, WHITE)
        screen.blit(text, (self.x - text.get_width() // 2, self.y - self.radius - 20))


class Explosion:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.radius = 0
        self.max_radius = 30
        self.speed = 2
        self.active = True

    def draw(self, screen):
        if self.active:
            pygame.draw.circle(screen, ORANGE, (self.x, self.y), self.radius)
            pygame.draw.circle(screen, YELLOW, (self.x, self.y), self.radius // 2)

    def update(self):
        if self.radius < self.max_radius:
            self.radius += self.speed
        else:
            self.active = False


class Star:
    def __init__(self):
        self.x = random.randint(0, WIDTH)
        self.y = random.randint(0, HEIGHT)
        self.speed = random.uniform(0.5, 2)
        self.size = random.randint(1, 3)
        self.color = (random.randint(150, 255), random.randint(150, 255), random.randint(150, 255))

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (self.x, self.y), self.size)

    def move(self):
        self.y += self.speed
        if self.y > HEIGHT:
            self.y = 0
            self.x = random.randint(0, WIDTH)
