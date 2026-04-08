import pygame
import sys
import random
import math
from pathfinding import ExplorationMap, a_star_search, d_star_lite_search, create_d_star_lite

import sys
import os

# 将当前目录添加到sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from constants import (
    TILE_SIZE, MAP_COLS, MAP_ROWS,
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS,
    COLOR_BG, COLOR_BRICK, COLOR_STEEL, COLOR_GRASS, COLOR_WATER, COLOR_BASE,
    COLOR_BRICK_BORDER, COLOR_STEEL_BORDER, COLOR_GUN,
    EMPTY, BRICK, STEEL, GRASS, WATER, BASE
)
from projectiles import Projectile, Missile
from effects import Explosion
from tanks import Tank
from map_utils import generate_random_map, check_collision_with_obstacles
from sound_utils import SoundManager

# --------- 地图绘制 ----------
def draw_map(surface, level_map):
    for y in range(MAP_ROWS):
        for x in range(MAP_COLS):
            tile = level_map[y][x]
            rect = pygame.Rect(
                x * TILE_SIZE,
                y * TILE_SIZE,
                TILE_SIZE,
                TILE_SIZE
            )

            if tile == BRICK:
                # 砖块 - 带边框和细节
                pygame.draw.rect(surface, COLOR_BRICK, rect)
                pygame.draw.rect(surface, COLOR_BRICK_BORDER, rect, 1)
                # 添加砖块纹理
                inner_rect = pygame.Rect(
                    rect.x + 4,
                    rect.y + 4,
                    rect.width - 8,
                    rect.height - 8
                )
                pygame.draw.rect(surface, (min(255, COLOR_BRICK[0]+20), min(255, COLOR_BRICK[1]+20), min(255, COLOR_BRICK[2]+20)), inner_rect)
            elif tile == STEEL:
                # 钢铁 - 带边框和金属质感
                pygame.draw.rect(surface, COLOR_STEEL, rect)
                pygame.draw.rect(surface, COLOR_STEEL_BORDER, rect, 2)
                # 添加钢铁纹理（对角线）
                pygame.draw.line(surface, (min(255, COLOR_STEEL[0]+30), min(255, COLOR_STEEL[1]+30), min(255, COLOR_STEEL[2]+30)), 
                                (rect.x + 4, rect.y + 4), (rect.x + rect.width - 4, rect.y + rect.height - 4), 2)
                pygame.draw.line(surface, (min(255, COLOR_STEEL[0]-20), min(255, COLOR_STEEL[1]-20), min(255, COLOR_STEEL[2]-20)), 
                                (rect.x + rect.width - 4, rect.y + 4), (rect.x + 4, rect.y + rect.height - 4), 2)
            elif tile == GRASS:
                # 草地 - 带纹理效果
                pygame.draw.rect(surface, COLOR_GRASS, rect)
                # 添加草叶效果（随机点）
                for _ in range(8):
                    grass_x = rect.x + random.randint(2, rect.width - 3)
                    grass_y = rect.y + random.randint(2, rect.height - 3)
                    pygame.draw.circle(surface, (0, 180, 0), (grass_x, grass_y), 1)
            elif tile == WATER:
                # 水 - 带波浪效果
                pygame.draw.rect(surface, COLOR_WATER, rect)
                # 添加波浪线
                for i in range(0, rect.width, 8):
                    wave_y = rect.y + rect.height // 2 + random.randint(-2, 2)
                    pygame.draw.line(surface, (min(255, COLOR_WATER[0]+30), min(255, COLOR_WATER[1]+30), min(255, COLOR_WATER[2]+30)), 
                                    (rect.x + i, wave_y), (rect.x + i + 6, wave_y), 1)
            elif tile == BASE:
                # 基地 - 特殊设计
                pygame.draw.rect(surface, COLOR_BASE, rect)
                pygame.draw.rect(surface, (100, 100, 100), rect, 2)
                # 基地标志（五角星简化）
                star_points = [
                    (rect.centerx, rect.centery - rect.height//3),
                    (rect.centerx + rect.width//6, rect.centery),
                    (rect.centerx, rect.centery + rect.height//3),
                    (rect.centerx - rect.width//6, rect.centery)
                ]
                pygame.draw.polygon(surface, (255, 255, 0), star_points)
                pygame.draw.polygon(surface, (0, 0, 0), star_points, 1)
            # EMPTY 不画，保持背景色


def build_info_panel_texts(font, total_enemies, player_hits, player_attacked, elapsed_seconds):
    """创建信息面板文本对象。"""
    return [
        font.render(f"剩余敌方坦克: {max(total_enemies - player_hits, 0)}", True, (255, 255, 255)),
        font.render(f"我方被攻击次数: {player_attacked}", True, (255, 255, 255)),
        font.render(f"已击毁坦克数: {player_hits}", True, (255, 255, 255)),
        font.render(f"游戏时间(秒): {elapsed_seconds}", True, (255, 255, 255)),
    ]


def draw_info_panel(screen, panel_pos, panel_size, panel_padding, info_texts):
    """按文本自适应尺寸并绘制信息面板，返回更新后的面板位置与尺寸。"""
    max_text_width = max(text.get_width() for text in info_texts)
    line_height = info_texts[0].get_height()
    line_spacing = 6
    text_block_height = line_height * len(info_texts) + line_spacing * (len(info_texts) - 1)

    panel_size[0] = max_text_width + panel_padding * 2
    panel_size[1] = text_block_height + panel_padding * 2
    panel_pos[0] = max(0, min(panel_pos[0], SCREEN_WIDTH - panel_size[0]))
    panel_pos[1] = max(0, min(panel_pos[1], SCREEN_HEIGHT - panel_size[1]))

    panel_rect = pygame.Rect(panel_pos[0], panel_pos[1], panel_size[0], panel_size[1])
    panel_surface = pygame.Surface((panel_size[0], panel_size[1]), pygame.SRCALPHA)
    panel_surface.fill((0, 0, 0, 51))  # 20% 透明度
    screen.blit(panel_surface, (panel_pos[0], panel_pos[1]))
    pygame.draw.rect(screen, (255, 255, 255), panel_rect, 1, border_radius=5)

    text_start_y = panel_pos[1] + (panel_size[1] - text_block_height) // 2
    for idx, text in enumerate(info_texts):
        text_x = panel_pos[0] + (panel_size[0] - text.get_width()) // 2
        text_y = text_start_y + idx * (line_height + line_spacing)
        screen.blit(text, (text_x, text_y))

    return panel_pos, panel_size


def main():
    pygame.init()
    sound_manager = SoundManager()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("坦克大战")
    clock = pygame.time.Clock()
    
    # 生成新的随机地图
    level_map = generate_random_map()
    
    # 敌方攻击开关：True表示敌方可以攻击我方，False表示敌方不能攻击我方
    enemy_can_attack = False
    
    # 敌方坦克数量控制
    ENEMY_TANK_MODE = 5     # 模式值：默认加载的敌方坦克数量
    ENEMY_TANK_MAX = 30     # 最大值：敌方坦克最大数量

    # 创建玩家坦克，初始在底部中间
    player_x = SCREEN_WIDTH // 2
    player_y = SCREEN_HEIGHT - TILE_SIZE * 2
    
    # 确保玩家坦克不会出现在障碍物内部
    player = Tank(x=player_x, y=player_y)
    
    # 额外检查：如果玩家坦克位置有碰撞，调整位置
    attempts = 0
    max_attempts = 10
    while check_collision_with_obstacles(player.rect, level_map) and attempts < max_attempts:
        # 随机调整位置在出生区域内
        offset_x = random.randint(-2, 2) * TILE_SIZE
        offset_y = random.randint(0, 1) * TILE_SIZE
        player_x = SCREEN_WIDTH // 2 + offset_x
        player_y = SCREEN_HEIGHT - TILE_SIZE * 2 + offset_y
        
        # 确保在屏幕范围内
        player_x = max(player.size / 2, min(SCREEN_WIDTH - player.size / 2, player_x))
        player_y = max(player.size / 2, min(SCREEN_HEIGHT - player.size / 2, player_y))
        
        # 创建新的坦克实例
        player = Tank(x=player_x, y=player_y)
        attempts += 1
    
    # 如果仍然有碰撞，强制清除周围的障碍物
    if check_collision_with_obstacles(player.rect, level_map):
        # 获取玩家坦克所在的格子
        grid_x = int(player_x // TILE_SIZE)
        grid_y = int(player_y // TILE_SIZE)
        
        # 清除周围3x3区域的障碍物
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                ny, nx = grid_y + dy, grid_x + dx
                if 0 <= nx < MAP_COLS and 0 <= ny < MAP_ROWS:
                    # 只清除非基地和非河流的障碍物
                    if level_map[ny][nx] not in [BASE, WATER]:
                        level_map[ny][nx] = EMPTY
    
    # 创建我方僚机坦克，初始位置在玩家坦克附近
    wingman_x = player_x + TILE_SIZE * 2  # 玩家右侧2个格子
    wingman_y = player_y
    
    # 确保僚机坦克不会出现在障碍物内部或与玩家坦克重叠
    wingman = Tank(x=wingman_x, y=wingman_y, is_player=True)
    wingman.color = (0, 220, 120)  # 绿色僚机，便于与蓝色玩家区分
    wingman.armor_base_color = (80, 255, 160)
    
    # 额外检查：如果僚机坦克位置有碰撞，调整位置
    attempts = 0
    max_attempts = 10
    while (check_collision_with_obstacles(wingman.rect, level_map) or wingman.rect.colliderect(player.rect)) and attempts < max_attempts:
        # 随机调整位置在玩家附近
        offset_x = random.randint(-2, 2) * TILE_SIZE
        offset_y = random.randint(-1, 1) * TILE_SIZE
        wingman_x = player_x + offset_x
        wingman_y = player_y + offset_y
        
        # 确保在屏幕范围内
        wingman_x = max(wingman.size / 2, min(SCREEN_WIDTH - wingman.size / 2, wingman_x))
        wingman_y = max(wingman.size / 2, min(SCREEN_HEIGHT - wingman.size / 2, wingman_y))
        
        # 创建新的坦克实例
        wingman = Tank(x=wingman_x, y=wingman_y, is_player=True)
        wingman.color = (0, 220, 120)  # 保持僚机为绿色
        wingman.armor_base_color = (80, 255, 160)
        attempts += 1
    
    # 如果仍然有碰撞，强制清除周围的障碍物
    if check_collision_with_obstacles(wingman.rect, level_map) or wingman.rect.colliderect(player.rect):
        # 获取僚机坦克所在的格子
        grid_x = int(wingman_x // TILE_SIZE)
        grid_y = int(wingman_y // TILE_SIZE)
        
        # 清除周围3x3区域的障碍物
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                ny, nx = grid_y + dy, grid_x + dx
                if 0 <= nx < MAP_COLS and 0 <= ny < MAP_ROWS:
                    # 只清除非基地和非河流的障碍物
                    if level_map[ny][nx] not in [BASE, WATER]:
                        level_map[ny][nx] = EMPTY
    
    # 记录我方两台坦克的起点（用于清场后自动返航）
    player_start_pos = (player.x, player.y)
    wingman_start_pos = (wingman.x, wingman.y)
    
    # 炮弹列表
    projectiles = []
    # 爆炸列表
    explosions = []
    # 敌方坦克列表
    enemies = []

    
    # 被困状态变量
    player_trapped = False
    trapped_timer = 0
    max_trapped_time = 30  # 最大被困时间（帧数），超过后自动发射炮弹
    
    # 探索地图和路径规划相关变量
    exploration_map = ExplorationMap(MAP_ROWS, MAP_COLS, TILE_SIZE)
    player_path = None
    wingman_path = None
    show_path = True  # 是否显示路径
    
    # 清场后的返航状态
    return_to_start_mode = False
    player_returned = False
    wingman_returned = False
    # 返航让行机制：两车过近/互卡时，短时只放行一台
    yield_leader = "player"
    yield_lock_frames = 0
    # 返航路线分配：固定一个主路径拥有者，避免每帧来回切换
    return_route_owner = "player"
    return_route_initialized = False
    
    # 信息面板计数器
    player_hits = 0          # 我方击中的坦克数量
    player_attacked = 0      # 我方接收到的攻击次数
    total_enemies_generated = 0  # 累计生成的敌方坦克数量
    
    # 信息面板相关变量
    panel_pos = [10, 10]     # 面板初始位置
    panel_size = [300, 100]  # 面板大小（会根据文字自动调整）
    is_dragging = False      # 是否正在拖动面板
    drag_offset = [0, 0]     # 拖动偏移量
    panel_padding = 30       # 文字到面板边距（四周）
    
    # 计时统计（秒）：敌方歼灭后冻结
    game_start_ticks = pygame.time.get_ticks()
    battle_end_ticks = None
    
    # 生成安全的敌方坦克位置的函数
    def generate_safe_enemy_position():
        attempts = 0
        max_attempts = 10
        
        while attempts < max_attempts:
            # 随机位置（顶部区域）
            x = random.randint(50, SCREEN_WIDTH - 50)
            y = random.randint(50, 200)
            
            # 创建临时坦克实例检查碰撞
            temp_enemy = Tank(x, y, speed=1.5, is_player=False, number=0)
            if not check_collision_with_obstacles(temp_enemy.rect, level_map):
                return x, y
            
            attempts += 1
        
        # 如果仍然有碰撞，使用最后生成的位置并清除周围障碍物
        x = random.randint(50, SCREEN_WIDTH - 50)
        y = random.randint(50, 200)
        
        # 获取坦克所在的格子
        grid_x = int(x // TILE_SIZE)
        grid_y = int(y // TILE_SIZE)
        
        # 清除周围3x3区域的障碍物（除了水和基地）
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                nx = grid_x + dx
                ny = grid_y + dy
                
                # 检查是否在地图范围内
                if 0 <= nx < MAP_COLS and 0 <= ny < MAP_ROWS:
                    # 仅清除砖块和钢铁，保留水和基地
                    if level_map[ny][nx] in [BRICK, STEEL]:
                        level_map[ny][nx] = EMPTY
        
        return x, y
    
    # 初始化敌方坦克，使用默认数量作为初始数量，但不超过最大数量
    initial_enemies = min(ENEMY_TANK_MODE, ENEMY_TANK_MAX)
    for i in range(initial_enemies):
        x, y = generate_safe_enemy_position()
        enemy = Tank(x, y, speed=1.5, is_player=False, number=total_enemies_generated + 1)
        enemies.append(enemy)
        total_enemies_generated += 1

    running = True
    while running:
        dt = clock.tick(FPS)  # 控制帧率

        def append_projectile_with_sound(new_projectile):
            if new_projectile:
                projectiles.append(new_projectile)
                sound_manager.play_shoot()
        
        def to_grid(pos):
            return (int(pos[0] // TILE_SIZE), int(pos[1] // TILE_SIZE))
        
        def constrained_shortest_path(grid, start, goal, forbidden_cells):
            """
            在常规可通行规则基础上，额外避开 forbidden_cells 的最短路。
            用于双坦克返航时的去重规划。
            """
            if start == goal:
                return [start]

            cols = len(grid[0])
            rows = len(grid)

            def is_walkable(cell):
                x, y = cell
                if x < 0 or x >= cols or y < 0 or y >= rows:
                    return False
                tile = grid[y][x]
                if tile in (STEEL, BRICK, WATER, BASE):
                    return False
                if cell in forbidden_cells and cell != goal and cell != start:
                    return False
                return True

            if not is_walkable(start) or not is_walkable(goal):
                return None

            from collections import deque
            queue = deque([start])
            prev = {start: None}
            dirs = [(-1, 0), (1, 0), (0, -1), (0, 1)]

            while queue:
                cx, cy = queue.popleft()
                for dx, dy in dirs:
                    nxt = (cx + dx, cy + dy)
                    if nxt in prev:
                        continue
                    if not is_walkable(nxt):
                        continue
                    prev[nxt] = (cx, cy)
                    if nxt == goal:
                        path = [goal]
                        cur = goal
                        while prev[cur] is not None:
                            cur = prev[cur]
                            path.append(cur)
                        path.reverse()
                        return path
                    queue.append(nxt)
            return None
        
        def has_reached_target(tank, target_pos, threshold=6):
            # 先按网格判断，避免“同一格但像素未贴合”导致一直不完成
            if to_grid((tank.x, tank.y)) == to_grid(target_pos):
                return True
            # 兜底像素阈值
            return abs(tank.x - target_pos[0]) <= threshold and abs(tank.y - target_pos[1]) <= threshold
        
        def follow_path_to_target(tank, path, other_tanks, level_map):
            if not path or len(path) < 2:
                return False

            current_grid = to_grid((tank.x, tank.y))
            current_center_x = current_grid[0] * TILE_SIZE + TILE_SIZE // 2
            current_center_y = current_grid[1] * TILE_SIZE + TILE_SIZE // 2
            center_dx = current_center_x - tank.x
            center_dy = current_center_y - tank.y
            near_center = abs(center_dx) <= 2 and abs(center_dy) <= 2

            next_grid = path[1]
            step_x = next_grid[0] - current_grid[0]
            step_y = next_grid[1] - current_grid[1]
            if abs(step_x) >= abs(step_y):
                desired_direction = 1 if step_x > 0 else 3
            else:
                desired_direction = 2 if step_y > 0 else 0

            # 转弯半径控制：只有在当前格中心附近才允许换向。
            # 否则先沿当前方向继续走一点，避免拐角频繁抖动卡死。
            if near_center:
                tank.direction = desired_direction
            else:
                # 如果当前方向不合理，优先回正到格子中心再转弯
                if tank.direction in (0, 2) and abs(center_dx) > 2:
                    tank.direction = 1 if center_dx > 0 else 3
                elif tank.direction in (1, 3) and abs(center_dy) > 2:
                    tank.direction = 2 if center_dy > 0 else 0

            move_dx, move_dy = 0, 0
            if tank.direction == 0:
                move_dy = -1
            elif tank.direction == 1:
                move_dx = 1
            elif tank.direction == 2:
                move_dy = 1
            else:
                move_dx = -1
            old_x, old_y = tank.x, tank.y
            tank.move(move_dx, move_dy, other_tanks, level_map)
            moved = abs(tank.x - old_x) > 0.01 or abs(tank.y - old_y) > 0.01

            # 如果本帧没动且不在中心，尝试先向格中心微调一步（前进一点再切换路径）
            if not moved and not near_center:
                adjust_dx, adjust_dy = 0, 0
                if abs(center_dx) >= abs(center_dy):
                    adjust_dx = 1 if center_dx > 0 else -1
                else:
                    adjust_dy = 1 if center_dy > 0 else -1
                old_x, old_y = tank.x, tank.y
                tank.move(adjust_dx, adjust_dy, other_tanks, level_map)
                moved = abs(tank.x - old_x) > 0.01 or abs(tank.y - old_y) > 0.01

            return moved

        # 检查玩家坦克是否被困
        if player.is_trapped(level_map):
            if not player_trapped:
                player_trapped = True
                trapped_timer = 0
            else:
                trapped_timer += 1
                # 如果被困时间超过阈值，尝试发射炮弹
                if trapped_timer >= max_trapped_time:
                    bullet = player.shoot()
                    append_projectile_with_sound(bullet)
                    # 重置计时器，避免连续发射过多炮弹
                    trapped_timer = max_trapped_time - 10
        else:
            player_trapped = False
            trapped_timer = 0

        # 事件处理
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # 左键
                    mouse_pos = pygame.mouse.get_pos()
                    panel_rect = pygame.Rect(panel_pos[0], panel_pos[1], panel_size[0], panel_size[1])
                    if panel_rect.collidepoint(mouse_pos):
                        is_dragging = True
                        drag_offset[0] = mouse_pos[0] - panel_pos[0]
                        drag_offset[1] = mouse_pos[1] - panel_pos[1]
                    else:
                        if return_to_start_mode:
                            continue
                        # 计算鼠标位置相对于坦克的方向
                        dx = mouse_pos[0] - player.x
                        dy = mouse_pos[1] - player.y
                        
                        # 根据方向向量调整坦克朝向
                        if abs(dx) > abs(dy):
                            # 水平方向为主
                            if dx > 0:
                                player.set_direction(1)  # 右
                            else:
                                player.set_direction(3)  # 左
                        else:
                            # 垂直方向为主
                            if dy > 0:
                                player.set_direction(2)  # 下
                            else:
                                player.set_direction(0)  # 上
                        
                        # 检查是否点击了敌方坦克
                        target_enemy = None
                        for enemy in enemies:
                            if enemy.rect.collidepoint(mouse_pos):
                                target_enemy = enemy
                                break
                        
                        if target_enemy:
                            # 点击到敌方坦克，发射追踪导弹
                            missile = player.shoot_missile(target=target_enemy)
                        else:
                            # 点击到空白区域，发射到指定坐标
                            missile = player.shoot_missile(target_pos=mouse_pos)
                        
                        append_projectile_with_sound(missile)
            elif event.type == pygame.MOUSEMOTION:
                if is_dragging:
                    mouse_pos = pygame.mouse.get_pos()
                    panel_pos[0] = mouse_pos[0] - drag_offset[0]
                    panel_pos[1] = mouse_pos[1] - drag_offset[1]
                    # 确保面板不会移出屏幕
                    panel_pos[0] = max(0, min(panel_pos[0], SCREEN_WIDTH - panel_size[0]))
                    panel_pos[1] = max(0, min(panel_pos[1], SCREEN_HEIGHT - panel_size[1]))
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:  # 左键释放
                    is_dragging = False

        # 键盘状态
        keys = pygame.key.get_pressed()
        
        if not return_to_start_mode:
            # 处理移动和射击
            all_tanks = [player, wingman] + enemies
            shot_fired = player.handle_keys(keys, all_tanks, level_map)
            if shot_fired:
                bullet = player.shoot()
                append_projectile_with_sound(bullet)
            
            # 更新玩家坦克（自动移动和攻击），将僚机加入碰撞/避让列表
            player_targets = [wingman] + enemies
            shoot_type = player.update(player_targets, level_map)
            if shoot_type == 'bullet':
                bullet = player.shoot()
                append_projectile_with_sound(bullet)
            elif shoot_type == 'missile':
                # 寻找最近的敌方坦克发射导弹
                nearest_enemy = player._find_nearest_enemy(enemies, level_map)
                if nearest_enemy:
                    missile = player.shoot_missile(target=nearest_enemy)
                else:
                    # 如果没有最近的敌人，随机选择一个敌人
                    if enemies:
                        target_enemy = random.choice(enemies)
                        missile = player.shoot_missile(target=target_enemy)
                    else:
                        missile = None
                
                append_projectile_with_sound(missile)
            
            # 更新僚机坦克（自动移动和攻击），将玩家加入碰撞/避让列表
            wingman_targets = [player] + enemies
            shoot_type = wingman.update(wingman_targets, level_map)
            if shoot_type == 'bullet':
                bullet = wingman.shoot()
                append_projectile_with_sound(bullet)
            elif shoot_type == 'missile':
                # 寻找最近的敌方坦克发射导弹
                nearest_enemy = wingman._find_nearest_enemy(enemies, level_map)
                if nearest_enemy:
                    missile = wingman.shoot_missile(target=nearest_enemy)
                else:
                    # 如果没有最近的敌人，随机选择一个敌人
                    if enemies:
                        target_enemy = random.choice(enemies)
                        missile = wingman.shoot_missile(target=target_enemy)
                    else:
                        missile = None
                
                append_projectile_with_sound(missile)
            
            # 更新敌方坦克
            for enemy in enemies[:]:
                shot_fired, _ = enemy.update(enemies, level_map)
                if shot_fired:
                    bullet = enemy.shoot()
                    append_projectile_with_sound(bullet)

        # 更新炮弹
        for projectile in projectiles[:]:
            explosion_count_before = len(explosions)
            if isinstance(projectile, Missile):
                projectile.move(level_map, explosions, projectiles)
            else:
                projectile.move()
            # 导弹在自身移动逻辑中触发的爆炸音效
            if len(explosions) > explosion_count_before:
                sound_manager.play_explosion()
            
            # 检查与障碍物的碰撞
            if projectile.check_collision(level_map):
                # 创建爆炸效果
                explosion = Explosion(projectile.x, projectile.y)
                explosions.append(explosion)
                sound_manager.play_explosion()
                projectile.active = False
            
            # 检查与敌方坦克的碰撞
            for enemy in enemies[:]:
                if projectile.check_collision_with_tank(enemy):
                    # 创建爆炸效果
                    explosion = Explosion(projectile.x, projectile.y)
                    explosions.append(explosion)
                    sound_manager.play_explosion()
                    projectile.active = False
                    enemies.remove(enemy)
                    
                    # 如果是玩家炮弹击中敌方坦克，增加击中计数
                    if projectile.is_player and player_hits < ENEMY_TANK_MAX:
                        player_hits += 1
                    
                    # 当敌人被消灭且数量未达最大值，同时累计生成的坦克数量未达最大值时，添加一个新敌人
                    if len(enemies) < ENEMY_TANK_MAX and total_enemies_generated < ENEMY_TANK_MAX:
                        x, y = generate_safe_enemy_position()
                        new_enemy = Tank(x, y, speed=1.5, is_player=False, number=total_enemies_generated + 1)
                        enemies.append(new_enemy)
                        total_enemies_generated += 1
                    break
            
            # 检查与我方坦克的碰撞（玩家和僚机）
            if not projectile.is_player:
                # 检查与玩家坦克的碰撞
                if projectile.active and projectile.check_collision_with_tank(player):
                    # 增加我方接收到的攻击次数计数
                    player_attacked += 1
                    # 炮弹接触我方坦克即触发爆炸效果
                    explosion = Explosion(projectile.x, projectile.y)
                    explosions.append(explosion)
                    sound_manager.play_explosion()
                    projectile.active = False
                    # 若开启敌方攻击，可在此处追加生命值等受伤逻辑
                    if enemy_can_attack:
                        pass
            
                # 检查与僚机坦克的碰撞
                if projectile.check_collision_with_tank(wingman) and projectile.active:
                    # 增加我方接收到的攻击次数计数
                    player_attacked += 1
                    # 炮弹接触我方坦克即触发爆炸效果
                    explosion = Explosion(projectile.x, projectile.y)
                    explosions.append(explosion)
                    sound_manager.play_explosion()
                    projectile.active = False
                    # 若开启敌方攻击，可在此处追加生命值等受伤逻辑
                    if enemy_can_attack:
                        pass
            
            # 移除无效炮弹
            if not projectile.active:
                projectiles.remove(projectile)
        
        # 敌方全部清空且达到总生成上限，进入返航模式
        if not return_to_start_mode and len(enemies) == 0 and total_enemies_generated >= ENEMY_TANK_MAX:
            return_to_start_mode = True
            return_route_initialized = False
            if battle_end_ticks is None:
                battle_end_ticks = pygame.time.get_ticks()
        

        
        # 更新爆炸效果
        for explosion in explosions[:]:
            explosion.update()
            if not explosion.active:
                explosions.remove(explosion)
        
        # 更新路径规划（使用D* Lite算法）
        # 每一帧都更新路径，确保实时性
        # 更新exploration_map的地图信息，使其与level_map同步
        for y in range(MAP_ROWS):
            for x in range(MAP_COLS):
                tile_type = level_map[y][x]
                # 更新地图信息（使用像素坐标）
                pixel_x = x * TILE_SIZE + TILE_SIZE // 2
                pixel_y = y * TILE_SIZE + TILE_SIZE // 2
                exploration_map.update_map((pixel_x, pixel_y), tile_type)
        
        if return_to_start_mode:
            p_start = to_grid((player.x, player.y))
            w_start = to_grid((wingman.x, wingman.y))
            p_goal = to_grid(player_start_pos)
            w_goal = to_grid(wingman_start_pos)

            # 只在进入返航时初始化一次“主路径拥有者”，避免每帧来回切换
            if not return_route_initialized:
                p_dist = abs(p_start[0] - p_goal[0]) + abs(p_start[1] - p_goal[1])
                w_dist = abs(w_start[0] - w_goal[0]) + abs(w_start[1] - w_goal[1])
                return_route_owner = "player" if p_dist >= w_dist else "wingman"
                return_route_initialized = True

            if return_route_owner == "player":
                # 玩家使用主 D* 路径，僚机绕行玩家路径
                player_path = d_star_lite_search(exploration_map.grid, p_start, p_goal, allow_water=False)
                if not player_path:
                    player_path = a_star_search(exploration_map.grid, p_start, p_goal)

                if player_returned:
                    wingman_path = d_star_lite_search(exploration_map.grid, w_start, w_goal, allow_water=False)
                else:
                    forbidden = set(player_path or []) - {w_start, w_goal}
                    wingman_path = constrained_shortest_path(exploration_map.grid, w_start, w_goal, forbidden)
                    if not wingman_path:
                        wingman_path = d_star_lite_search(exploration_map.grid, w_start, w_goal, allow_water=False)
                if not wingman_path:
                    wingman_path = a_star_search(exploration_map.grid, w_start, w_goal)
            else:
                # 僚机使用主 D* 路径，玩家绕行僚机路径
                wingman_path = d_star_lite_search(exploration_map.grid, w_start, w_goal, allow_water=False)
                if not wingman_path:
                    wingman_path = a_star_search(exploration_map.grid, w_start, w_goal)

                if wingman_returned:
                    player_path = d_star_lite_search(exploration_map.grid, p_start, p_goal, allow_water=False)
                else:
                    forbidden = set(wingman_path or []) - {p_start, p_goal}
                    player_path = constrained_shortest_path(exploration_map.grid, p_start, p_goal, forbidden)
                    if not player_path:
                        player_path = d_star_lite_search(exploration_map.grid, p_start, p_goal, allow_water=False)
                if not player_path:
                    player_path = a_star_search(exploration_map.grid, p_start, p_goal)
            
            # 是否需要临时让行（距离近或已发生碰撞重叠）
            close_distance = abs(player.x - wingman.x) + abs(player.y - wingman.y)
            need_yield = player.rect.colliderect(wingman.rect) or close_distance < TILE_SIZE * 1.2
            if need_yield and yield_lock_frames <= 0:
                # 每次触发让行时切换领行者，避免长期偏置
                yield_leader = "wingman" if yield_leader == "player" else "player"
                yield_lock_frames = 14
            elif not need_yield and yield_lock_frames > 0:
                yield_lock_frames -= 1
            
            player_moved = False
            wingman_moved = False

            # 让行窗口内只放行 leader，另一台短暂停止，防止互相顶住
            if yield_lock_frames > 0:
                if yield_leader == "player":
                    if not player_returned:
                        player_moved = follow_path_to_target(player, player_path, [wingman], level_map)
                        if (not player_moved) and (not wingman_returned):
                            player_moved = follow_path_to_target(player, player_path, [], level_map)
                        player_returned = has_reached_target(player, player_start_pos)
                else:
                    if not wingman_returned:
                        wingman_moved = follow_path_to_target(wingman, wingman_path, [player], level_map)
                        if (not wingman_moved) and (not player_returned):
                            wingman_moved = follow_path_to_target(wingman, wingman_path, [], level_map)
                        wingman_returned = has_reached_target(wingman, wingman_start_pos)
                yield_lock_frames = max(0, yield_lock_frames - 1)
            else:
                # 正常并行返航
                if not player_returned:
                    player_moved = follow_path_to_target(player, player_path, [wingman], level_map)
                    if (not player_moved) and (not wingman_returned):
                        player_moved = follow_path_to_target(player, player_path, [], level_map)
                    player_returned = has_reached_target(player, player_start_pos)
                if not wingman_returned:
                    wingman_moved = follow_path_to_target(wingman, wingman_path, [player], level_map)
                    if (not wingman_moved) and (not player_returned):
                        wingman_moved = follow_path_to_target(wingman, wingman_path, [], level_map)
                    wingman_returned = has_reached_target(wingman, wingman_start_pos)

            # 双方都没动时，强制切换下一帧领行者，快速打破僵局
            if (not player_returned and not wingman_returned and not player_moved and not wingman_moved):
                yield_leader = "wingman" if yield_leader == "player" else "player"
                yield_lock_frames = max(yield_lock_frames, 10)
        else:
            # 设置出口位置（可以根据游戏逻辑动态设置）
            # 这里暂时设置为地图右下角
            exploration_map.exit_position = (MAP_COLS - 2, MAP_ROWS - 2)
            # 使用D* Lite算法为我方两个坦克分别获取路径（实时更新）
            player_path = exploration_map.get_path_to_exit((player.x, player.y), use_dstar=True)
            wingman_path = exploration_map.get_path_to_exit((wingman.x, wingman.y), use_dstar=True)

        # 绘制
        screen.fill(COLOR_BG)
        draw_map(screen, level_map)
        player.draw(screen)
        wingman.draw(screen)
        
        # 绘制所有敌方坦克
        for enemy in enemies:
            enemy.draw(screen)
        
        # 绘制所有炮弹
        for projectile in projectiles:
            projectile.draw(screen)
            
        # 绘制所有爆炸
        for explosion in explosions:
            explosion.draw(screen)
        

        
        # 绘制路径（始终显示，虚线）
        if player_path:
            exploration_map.draw_path(screen, player_path, player, (0, 255, 0))
        if wingman_path:
            exploration_map.draw_path(screen, wingman_path, wingman, (0, 180, 255))
            
        # 绘制信息面板
        # 初始化字体（使用支持中文的字体）
        try:
            # 尝试使用微软雅黑字体
            font = pygame.font.SysFont(['Microsoft YaHei', 'SimHei', 'SimSun'], 12)
        except:
            # 如果系统没有上述字体，使用默认字体
            font = pygame.font.Font(None, 12)
        
        # 创建信息文本
        total_enemies = ENEMY_TANK_MAX  # 总敌人数量为初始生成的敌人总数（即最大值）
        elapsed_ms = (battle_end_ticks if battle_end_ticks is not None else pygame.time.get_ticks()) - game_start_ticks
        elapsed_seconds = max(0, elapsed_ms // 1000)
        info_texts = build_info_panel_texts(
            font=font,
            total_enemies=total_enemies,
            player_hits=player_hits,
            player_attacked=player_attacked,
            elapsed_seconds=elapsed_seconds,
        )
        panel_pos, panel_size = draw_info_panel(
            screen=screen,
            panel_pos=panel_pos,
            panel_size=panel_size,
            panel_padding=panel_padding,
            info_texts=info_texts,
        )
        
        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
