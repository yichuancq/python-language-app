import random
from collections import deque

from constants import (
    TILE_SIZE, MAP_COLS, MAP_ROWS,
    EMPTY, BRICK, STEEL, GRASS, WATER, BASE
)

def _is_walkable(tile):
    return tile in (EMPTY, GRASS)


def _reachable_cells(level_map, start):
    sx, sy = start
    if not (0 <= sx < MAP_COLS and 0 <= sy < MAP_ROWS):
        return set()
    if not _is_walkable(level_map[sy][sx]):
        return set()

    visited = set([start])
    queue = deque([start])
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]

    while queue:
        x, y = queue.popleft()
        for dx, dy in directions:
            nx, ny = x + dx, y + dy
            nxt = (nx, ny)
            if nxt in visited:
                continue
            if nx < 0 or nx >= MAP_COLS or ny < 0 or ny >= MAP_ROWS:
                continue
            if not _is_walkable(level_map[ny][nx]):
                continue
            visited.add(nxt)
            queue.append(nxt)

    return visited


def _map_has_escape_routes(level_map):
    """
    校验地图是否“可开出去”：
    1) 我方两个常见出生点至少有一个可走；
    2) 可达区域足够大；
    3) 可达区域能连到敌方出生带/上半区，避免底部被封死。
    """
    player_start = (MAP_COLS // 2, MAP_ROWS - 2)
    wingman_start = (MAP_COLS // 2 + 2, MAP_ROWS - 2)

    reachable_player = _reachable_cells(level_map, player_start)
    reachable_wingman = _reachable_cells(level_map, wingman_start)
    reachable = reachable_player.union(reachable_wingman)
    if not reachable:
        return False

    # 可达面积过小说明存在封闭口袋
    min_reachable_cells = 90
    if len(reachable) < min_reachable_cells:
        return False

    # 敌方出生区在 y=1..3（main.py），至少要能到达该区域附近
    can_reach_enemy_band = any(y <= 3 for _, y in reachable)
    if not can_reach_enemy_band:
        return False

    # 至少应能到达上半区，避免底部闭环
    can_reach_upper_half = any(y <= MAP_ROWS // 2 for _, y in reachable)
    return can_reach_upper_half


def generate_random_map(_attempt=0):
    """生成随机地图"""
    # 创建基础地图（边界为钢铁）
    level_map = [
        [STEEL if x in (0, MAP_COLS-1) or y in (0, MAP_ROWS-1) else EMPTY for x in range(MAP_COLS)]
        for y in range(MAP_ROWS)
    ]
    
    # 1. 中心区域 - 砖块防御工事（随机位置）
    center_min = random.randint(6, 10)
    center_max = random.randint(16, 20)
    cross_x = random.randint(center_min + 1, center_max - 1)
    cross_y = random.randint(center_min + 1, center_max - 1)
    
    for y in range(center_min, center_max):
        for x in range(center_min, center_max):
            # 创建随机十字形通道
            if (x == cross_x or y == cross_y) and not (x == cross_x and y == cross_y):
                continue
            # 创建随机砖块区域
            if random.random() < 0.6:
                level_map[y][x] = BRICK
    
    # 2. 河流系统（随机位置）
    # 随机垂直河流位置
    vertical_river1 = random.randint(4, 8)
    vertical_river2 = random.randint(MAP_COLS - 9, MAP_COLS - 5)
    vertical_river_start = random.randint(5, 10)
    vertical_river_end = random.randint(16, 21)
    
    # 垂直河流
    for y in range(vertical_river_start, vertical_river_end):
        level_map[y][vertical_river1] = WATER
        level_map[y][vertical_river2] = WATER
    
    # 随机水平河流位置
    horizontal_river1 = random.randint(4, 8)
    horizontal_river2 = random.randint(MAP_ROWS - 9, MAP_ROWS - 5)
    horizontal_river_start = random.randint(5, 10)
    horizontal_river_end = random.randint(16, 21)
    
    # 水平河流
    for x in range(horizontal_river_start, horizontal_river_end):
        level_map[horizontal_river1][x] = WATER
        level_map[horizontal_river2][x] = WATER
    
    # 3. 钢铁障碍物（随机位置）
    # 随机生成钢铁障碍物的位置
    steel_obstacles_count = random.randint(6, 12)
    for _ in range(steel_obstacles_count):
        # 确保钢铁障碍物不会出现在关键区域
        valid_position = False
        while not valid_position:
            x = random.randint(2, MAP_COLS - 3)
            y = random.randint(5, MAP_ROWS - 10)
            
            # 检查是否在河流上或基地区域
            if level_map[y][x] != WATER and y < MAP_ROWS - 6:
                valid_position = True
        
        # 放置钢铁障碍物
        level_map[y][x] = STEEL
        # 有一定概率放置多个钢铁块
        if random.random() < 0.3:
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if 0 < y+dy < MAP_ROWS-1 and 0 < x+dx < MAP_COLS-1:
                        if level_map[y+dy][x+dx] != WATER and level_map[y+dy][x+dx] != BASE:
                            level_map[y+dy][x+dx] = STEEL
    
    # 4. 草地覆盖（随机分布）
    for y in range(1, MAP_ROWS-1):
        for x in range(1, MAP_COLS-1):
            if level_map[y][x] == EMPTY:
                # 随机添加草地
                if random.random() < 0.15:
                    level_map[y][x] = GRASS
            elif level_map[y][x] == WATER:
                # 在水周围随机添加草地
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        ny, nx = y + dy, x + dx
                        if 0 < ny < MAP_ROWS-1 and 0 < nx < MAP_COLS-1:
                            if level_map[ny][nx] == EMPTY and random.random() < 0.6:
                                level_map[ny][nx] = GRASS
    
    # 5. 玩家出生区域（底部中央，清除障碍物）
    player_spawn_start_y = MAP_ROWS - 4
    player_spawn_end_y = MAP_ROWS - 1
    player_spawn_center = MAP_COLS // 2
    player_spawn_width = random.randint(5, 7)
    
    for y in range(player_spawn_start_y, player_spawn_end_y):
        for x in range(player_spawn_center - player_spawn_width//2, player_spawn_center + player_spawn_width//2 + 1):
            if 0 <= x < MAP_COLS:
                level_map[y][x] = EMPTY
    
    # 6. 敌人出生区域（顶部，清除障碍物）
    enemy_spawn_start_y = 1
    enemy_spawn_end_y = 4
    for y in range(enemy_spawn_start_y, enemy_spawn_end_y):
        for x in range(1, MAP_COLS-1):
            level_map[y][x] = EMPTY
    
    # 7. 基地设计（固定在底部中央）
    base_x, base_y = MAP_COLS // 2 - 1, MAP_ROWS - 4
    # 基地周围的钢铁保护
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy == 0 and dx == 0:
                level_map[base_y + dy][base_x + dx] = BASE
            else:
                level_map[base_y + dy][base_x + dx] = STEEL
    # 基地前面的砖块保护
    level_map[base_y + 1][base_x] = BRICK
    level_map[base_y + 1][base_x + 1] = BRICK
    
    # 8. 最后清理玩家出生区域（确保出生区域没有任何障碍物）
    player_spawn_start_y = MAP_ROWS - 3
    player_spawn_end_y = MAP_ROWS - 1
    player_spawn_center = MAP_COLS // 2
    player_spawn_width = 5  # 确保至少5个格子宽
    
    for y in range(player_spawn_start_y, player_spawn_end_y):
        for x in range(player_spawn_center - player_spawn_width//2, player_spawn_center + player_spawn_width//2 + 1):
            if 0 <= x < MAP_COLS and y < MAP_ROWS - 1:
                level_map[y][x] = EMPTY
    
    if _map_has_escape_routes(level_map):
        return level_map

    # 失败则重生成（加上上限避免极端递归）
    if _attempt >= 40:
        # 兜底：返回当前地图，避免极端情况下无限重试
        return level_map
    return generate_random_map(_attempt + 1)

def check_collision_with_obstacles(rect, level_map):
    """
    使用坦克包围盒与地图格子的重叠来检测碰撞。
    这样能避免“中心点未碰撞，但边缘已经压进障碍物”的问题。
    """
    # 为了避免右/下边界恰好落在格线时误判，使用 -1 像素
    left = max(0, int(rect.left // TILE_SIZE))
    right = min(MAP_COLS - 1, int((rect.right - 1) // TILE_SIZE))
    top = max(0, int(rect.top // TILE_SIZE))
    bottom = min(MAP_ROWS - 1, int((rect.bottom - 1) // TILE_SIZE))

    for grid_y in range(top, bottom + 1):
        for grid_x in range(left, right + 1):
            tile = level_map[grid_y][grid_x]
            if tile in [BRICK, STEEL, WATER, BASE]:
                return True

    return False
