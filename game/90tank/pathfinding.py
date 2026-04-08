import math
import heapq
import pygame
from constants import EMPTY, BRICK, STEEL, GRASS, WATER, BASE

# D* Lite算法相关常量和数据结构
INFINITY = float('inf')

class DStarLite:
    """D* Lite算法实现"""
    def __init__(self, grid, start, goal, allow_water=False):
        self.grid = grid
        self.rows, self.cols = len(grid), len(grid[0])
        self.start = start
        self.goal = goal
        self.allow_water = allow_water
        
        # 开放列表（优先队列）
        self.open_list = []
        
        # 节点的g值和rhs值
        self.g = {}
        self.rhs = {}
        
        # 初始化所有节点的g和rhs值为无穷大
        for y in range(self.rows):
            for x in range(self.cols):
                pos = (x, y)
                self.g[pos] = INFINITY
                self.rhs[pos] = INFINITY
        
        # 设置目标节点的rhs值为0
        self.rhs[self.goal] = 0
        
        # 将目标节点加入开放列表
        heapq.heappush(self.open_list, (self.calculate_key(self.goal), self.goal))
        
        # 地图障碍物信息
        self.closed_list = set()
        
    def calculate_key(self, pos):
        """计算节点的键值"""
        g = self.g[pos]
        rhs = self.rhs[pos]
        h = self.heuristic(pos, self.goal)
        return (min(g, rhs) + h, min(g, rhs))
    
    def heuristic(self, a, b):
        """曼哈顿距离启发式函数"""
        return abs(a[0] - b[0]) + abs(a[1] - b[1])
    
    def get_neighbors(self, pos):
        """获取节点的邻居节点"""
        x, y = pos
        neighbors = []
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]  # 上下左右
        
        for dx, dy in directions:
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.cols and 0 <= ny < self.rows:
                # 检查是否可通行
                tile = self.grid[ny][nx]
                if tile not in (STEEL, BRICK) and (self.allow_water or tile != WATER):
                    neighbors.append((nx, ny))
        
        return neighbors
    
    def cost(self, a, b):
        """计算从a到b的移动成本"""
        # 如果a或b不可通行，返回无穷大
        if a not in self.get_neighbors(b) or b not in self.get_neighbors(a):
            return INFINITY
        # 否则返回1（网格移动）
        return 1
    
    def update_vertex(self, u):
        """更新节点的g和rhs值"""
        if u != self.goal:
            rhs_values = []
            for neighbor in self.get_neighbors(u):
                rhs_values.append(self.g[neighbor] + self.cost(u, neighbor))
            if rhs_values:
                self.rhs[u] = min(rhs_values)
            else:
                self.rhs[u] = INFINITY
        
        # 如果u在开放列表中，移除它
        for i, (k, pos) in enumerate(self.open_list):
            if pos == u:
                self.open_list.pop(i)
                heapq.heapify(self.open_list)
                break
        
        # 如果g和rhs值不同，将u加入开放列表
        if self.g[u] != self.rhs[u]:
            heapq.heappush(self.open_list, (self.calculate_key(u), u))
    
    def compute_shortest_path(self):
        """计算最短路径"""
        while self.open_list and self.calculate_key(self.open_list[0][1]) < self.calculate_key(self.start) or self.rhs[self.start] > self.g[self.start]:
            # 获取键值最小的节点
            k_old, u = heapq.heappop(self.open_list)
            k_new = self.calculate_key(u)
            
            if k_old < k_new:
                # 节点的键值已经更新，重新加入开放列表
                heapq.heappush(self.open_list, (k_new, u))
            elif self.g[u] > self.rhs[u]:
                # 需要更新g值
                self.g[u] = self.rhs[u]
                # 更新所有邻居节点
                for neighbor in self.get_neighbors(u):
                    if neighbor != self.goal:
                        if self.g[neighbor] > self.g[u] + self.cost(neighbor, u):
                            self.rhs[neighbor] = min(self.rhs[neighbor], self.g[u] + self.cost(neighbor, u))
                            self.update_vertex(neighbor)
            else:
                # 需要重新计算
                g_old = self.g[u]
                self.g[u] = INFINITY
                
                # 更新u及其所有邻居
                neighbors = [u] + self.get_neighbors(u)
                for v in neighbors:
                    if self.rhs[v] == g_old + self.cost(v, u) and v != self.goal:
                        rhs_values = []
                        for neighbor in self.get_neighbors(v):
                            rhs_values.append(self.g[neighbor] + self.cost(v, neighbor))
                        if rhs_values:
                            self.rhs[v] = min(rhs_values)
                    self.update_vertex(v)
    
    def update_obstacle(self, pos, is_obstacle):
        """更新障碍物信息
        注意：该方法不再直接修改地图地形类型，只更新路径规划信息
        地形类型的修改应该由调用者负责
        """
        x, y = pos
        
        # 更新受影响的节点
        for neighbor in self.get_neighbors(pos) + [pos]:
            self.update_vertex(neighbor)
        
        # 重新计算最短路径
        self.compute_shortest_path()
    
    def get_path(self):
        """获取从起点到终点的路径"""
        path = []
        current = self.start
        
        while current != self.goal:
            path.append(current)
            
            # 找到下一个节点
            min_cost = INFINITY
            next_node = None
            
            for neighbor in self.get_neighbors(current):
                cost = self.g[neighbor] + self.cost(current, neighbor)
                if cost < min_cost:
                    min_cost = cost
                    next_node = neighbor
            
            if next_node is None or min_cost == INFINITY:
                # 没有找到路径
                return None
            
            current = next_node
        
        path.append(self.goal)
        return path

# 方向常量
DIRECTION_UP = 0
DIRECTION_RIGHT = 1
DIRECTION_DOWN = 2
DIRECTION_LEFT = 3

def heuristic(a, b):
    """曼哈顿距离作为启发式函数"""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

def a_star_search(grid, start, goal, allow_water=False):
    """
    A*路径规划算法
    
    参数:
    grid: 二维网格地图
    start: 起始位置 (x, y)
    goal: 目标位置 (x, y)
    allow_water: 是否允许穿过水域
    
    返回:
    从起点到终点的路径列表，如果没有找到路径则返回None
    """
    rows, cols = len(grid), len(grid[0])
    
    # 检查起始点和目标点是否有效
    if (start[0] < 0 or start[0] >= cols or start[1] < 0 or start[1] >= rows or
        goal[0] < 0 or goal[0] >= cols or goal[1] < 0 or goal[1] >= rows):
        return None
    
    # 检查起始点和目标点是否可通行
    if (grid[start[1]][start[0]] in (STEEL, BRICK) or
        (not allow_water and grid[start[1]][start[0]] == WATER) or
        grid[goal[1]][goal[0]] in (STEEL, BRICK) or
        (not allow_water and grid[goal[1]][goal[0]] == WATER)):
        return None
    
    # 定义四个移动方向：上、右、下、左
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    
    # 初始化开放列表和关闭列表
    open_list = []
    heapq.heappush(open_list, (0, start))
    
    came_from = {}
    g_score = {start: 0}
    f_score = {start: heuristic(start, goal)}
    
    while open_list:
        current = heapq.heappop(open_list)[1]
        
        if current == goal:
            # 重建路径
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
            path.append(start)
            path.reverse()
            return path
        
        for dx, dy in directions:
            neighbor = (current[0] + dx, current[1] + dy)
            
            # 检查是否在地图范围内
            if neighbor[0] < 0 or neighbor[0] >= cols or neighbor[1] < 0 or neighbor[1] >= rows:
                continue
            
            # 检查是否可通行
            tile = grid[neighbor[1]][neighbor[0]]
            if tile in (STEEL, BRICK) or (not allow_water and tile == WATER):
                continue
            
            tentative_g_score = g_score[current] + 1
            
            if neighbor not in g_score or tentative_g_score < g_score[neighbor]:
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g_score
                f_score[neighbor] = tentative_g_score + heuristic(neighbor, goal)
                heapq.heappush(open_list, (f_score[neighbor], neighbor))
    
    return None  # 没有找到路径

def d_star_lite_search(grid, start, goal, allow_water=False):
    """
    D* Lite路径规划算法（静态地图版本）
    
    参数:
    grid: 二维网格地图
    start: 起始位置 (x, y)
    goal: 目标位置 (x, y)
    allow_water: 是否允许穿过水域
    
    返回:
    从起点到终点的路径列表，如果没有找到路径则返回None
    """
    # 创建DStarLite实例
    dstar = DStarLite(grid, start, goal, allow_water)
    
    # 计算最短路径
    dstar.compute_shortest_path()
    
    # 获取路径
    return dstar.get_path()

def create_d_star_lite(grid, start, goal, allow_water=False):
    """
    创建D* Lite算法实例（用于动态地图更新）
    
    参数:
    grid: 二维网格地图
    start: 起始位置 (x, y)
    goal: 目标位置 (x, y)
    allow_water: 是否允许穿过水域
    
    返回:
    DStarLite实例，可用于动态路径规划
    """
    return DStarLite(grid, start, goal, allow_water)

class ExplorationMap:
    """探索地图类，用于记录超声波探测到的信息"""
    def __init__(self, rows, cols, tile_size):
        self.rows = rows
        self.cols = cols
        self.tile_size = tile_size  # 每个地图格子的像素大小
        # 初始化为未知区域 (-1)
        self.grid = [[-1 for _ in range(cols)] for _ in range(rows)]
        self.exit_position = None  # 出口位置
        self.known_area = 0  # 已探索区域大小
        self.total_area = rows * cols  # 总区域大小
        
        # D* Lite算法支持
        self.dstar_instance = None  # D* Lite算法实例
        self.last_path_start = None  # 上次路径规划的起点
    
    def update_map(self, position, tile_type):
        """更新地图上指定位置的地形信息"""
        x, y = position
        grid_x = int(x // self.tile_size)
        grid_y = int(y // self.tile_size)
        
        if 0 <= grid_x < self.cols and 0 <= grid_y < self.rows:
            old_tile = self.grid[grid_y][grid_x]
            
            if old_tile == -1:  # 如果是未知区域
                self.grid[grid_y][grid_x] = tile_type
                self.known_area += 1
            elif old_tile != tile_type:  # 如果地形发生变化
                self.grid[grid_y][grid_x] = tile_type
                
                # 如果有D* Lite实例，更新障碍物信息
                if self.dstar_instance:
                    # 判断新地形是否为障碍物
                    is_obstacle = tile_type in (STEEL, BRICK) or (tile_type == WATER and not self.dstar_instance.allow_water)
                    self.dstar_instance.update_obstacle((grid_x, grid_y), is_obstacle)
    
    def get_path_to_exit(self, start_position, use_dstar=True):
        """获取从当前位置到出口的路径"""
        if not self.exit_position:
            return None
        
        # 转换为网格坐标
        grid_start = (int(start_position[0] // self.tile_size), int(start_position[1] // self.tile_size))
        
        if use_dstar:
            # 使用D* Lite算法
            if not self.dstar_instance or self.last_path_start != grid_start:
                # 创建或更新D* Lite实例
                self.dstar_instance = DStarLite(self.grid, grid_start, self.exit_position)
                self.dstar_instance.compute_shortest_path()
                self.last_path_start = grid_start
            
            return self.dstar_instance.get_path()
        else:
            # 使用A*算法寻找路径
            return a_star_search(self.grid, grid_start, self.exit_position)
    
    def update_obstacle(self, position, is_obstacle):
        """更新指定位置的障碍物状态"""
        x, y = position
        grid_x = int(x // self.tile_size)
        grid_y = int(y // self.tile_size)
        
        if 0 <= grid_x < self.cols and 0 <= grid_y < self.rows:
            # 更新地图
            if is_obstacle:
                self.grid[grid_y][grid_x] = BRICK  # 设置为障碍物
            else:
                self.grid[grid_y][grid_x] = EMPTY  # 清除障碍物
            
            # 如果有D* Lite实例，更新障碍物信息
            if self.dstar_instance:
                self.dstar_instance.update_obstacle((grid_x, grid_y), is_obstacle)
    
    def is_area_fully_explored(self):
        """检查是否已完全探索地图"""
        return self.known_area >= self.total_area
    
    def get_known_surroundings(self, position, radius):
        """获取指定位置周围已知的地形信息"""
        x, y = position
        grid_x = int(x // self.tile_size)
        grid_y = int(y // self.tile_size)
        
        surroundings = []
        
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                ny = grid_y + dy
                nx = grid_x + dx
                
                if 0 <= nx < self.cols and 0 <= ny < self.rows:
                    distance = math.sqrt(dx**2 + dy**2)
                    if distance <= radius:
                        surroundings.append({
                            'position': (nx, ny),
                            'tile_type': self.grid[ny][nx],
                            'distance': distance
                        })
        
        return surroundings
    
    def draw_path(self, screen, path, player, color):
        """绘制从玩家到出口的路径"""
        if not path or len(path) < 2:
            return
        
        # 绘制路径上的点
        for i in range(1, len(path) - 1):  # 跳过起点和终点
            x, y = path[i]
            center_x = x * self.tile_size + self.tile_size // 2
            center_y = y * self.tile_size + self.tile_size // 2
            
            # 绘制路径点
            pygame.draw.circle(screen, color, (center_x, center_y), 5)
            
            # 绘制路径连线
            if i < len(path) - 2:
                next_x, next_y = path[i + 1]
                next_center_x = next_x * self.tile_size + self.tile_size // 2
                next_center_y = next_y * self.tile_size + self.tile_size // 2
                self._draw_dashed_line(
                    screen,
                    color,
                    (center_x, center_y),
                    (next_center_x, next_center_y),
                    width=2,
                    dash_length=8,
                    gap_length=5
                )
        
        # 绘制终点标记（出口）
        if path:
            goal_x, goal_y = path[-1]
            goal_center_x = goal_x * self.tile_size + self.tile_size // 2
            goal_center_y = goal_y * self.tile_size + self.tile_size // 2
            pygame.draw.circle(screen, (255, 255, 0), (goal_center_x, goal_center_y), 15, 2)  # 黄色圆圈标记出口

    def _draw_dashed_line(self, screen, color, start_pos, end_pos, width=2, dash_length=8, gap_length=5):
        """绘制虚线段"""
        x1, y1 = start_pos
        x2, y2 = end_pos
        dx = x2 - x1
        dy = y2 - y1
        distance = math.hypot(dx, dy)

        if distance == 0:
            return

        step = dash_length + gap_length
        dash_count = int(distance // step) + 1
        unit_x = dx / distance
        unit_y = dy / distance

        for i in range(dash_count):
            dash_start_dist = i * step
            dash_end_dist = min(dash_start_dist + dash_length, distance)
            if dash_start_dist >= distance:
                break

            sx = x1 + unit_x * dash_start_dist
            sy = y1 + unit_y * dash_start_dist
            ex = x1 + unit_x * dash_end_dist
            ey = y1 + unit_y * dash_end_dist
            pygame.draw.line(screen, color, (sx, sy), (ex, ey), width)