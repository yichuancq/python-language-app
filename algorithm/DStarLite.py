import pygame
import math
import heapq
from collections import defaultdict

# 初始化Pygame
pygame.init()

# 颜色定义
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)    # 起点
GREEN = (0, 255, 0)  # 终点
BLUE = (0, 0, 255)   # 路径
GRAY = (128, 128, 128) # 障碍物
YELLOW = (255, 255, 0) # 开放列表
CYAN = (0, 255, 255)   # 临时路径

# 网格参数
CELL_SIZE = 30
GRID_WIDTH = 20
GRID_HEIGHT = 15
WINDOW_WIDTH = CELL_SIZE * GRID_WIDTH
WINDOW_HEIGHT = CELL_SIZE * GRID_HEIGHT

# 创建窗口
screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("D* Lite 路径规划演示")

# 定义优先级队列元素
class PriorityQueueElement:
    def __init__(self, priority, node):
        self.priority = priority
        self.node = node

    def __lt__(self, other):
        return self.priority < other.priority

# D* Lite 算法核心类
class DStarLite:
    def __init__(self, width, height, start, goal):
        self.width = width
        self.height = height
        self.start = start  # (x, y)
        self.goal = goal    # (x, y)
        self.current = start
        
        # 地图数据：存储每个节点的代价
        self.cost = defaultdict(lambda: 1.0)  # 默认移动代价为1
        self.obstacles = set()                # 障碍物集合
        
        # D* Lite 核心数据结构
        self.rhs = defaultdict(lambda: float('inf'))  # 次优代价
        self.g = defaultdict(lambda: float('inf'))    # 实际代价
        self.queue = []                                # 优先级队列
        self.km = 0.0                                  # 启发式偏移量

        # 初始化目标点
        self.rhs[self.goal] = 0.0
        heapq.heappush(self.queue, PriorityQueueElement(
            self.calculate_key(self.goal), self.goal))

    # 计算节点的优先级键值
    def calculate_key(self, node):
        x, y = node
        key1 = min(self.g[node], self.rhs[node]) + self.heuristic(node, self.current) + self.km
        key2 = min(self.g[node], self.rhs[node])
        return (key1, key2)

    # 启发式函数（曼哈顿距离）
    def heuristic(self, node1, node2):
        x1, y1 = node1
        x2, y2 = node2
        return abs(x1 - x2) + abs(y1 - y2)

    # 获取节点的邻居（上下左右，不越界、非障碍物）
    def get_neighbors(self, node):
        x, y = node
        neighbors = []
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]  # 上下左右
        
        for dx, dy in directions:
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.width and 0 <= ny < self.height:
                if (nx, ny) not in self.obstacles:
                    neighbors.append((nx, ny))
        return neighbors

    # 更新节点状态
    def update_vertex(self, node):
        if node != self.goal:
            min_rhs = float('inf')
            for neighbor in self.get_neighbors(node):
                min_rhs = min(min_rhs, self.g[neighbor] + self.cost[(node, neighbor)])
            self.rhs[node] = min_rhs
        
        # 移除旧的队列元素
        for i in range(len(self.queue)):
            if self.queue[i].node == node:
                del self.queue[i]
                heapq.heapify(self.queue)
                break
        
        # 如果节点需要更新，加入队列
        if self.g[node] != self.rhs[node]:
            heapq.heappush(self.queue, PriorityQueueElement(
                self.calculate_key(node), node))

    # 主计算过程
    def compute_shortest_path(self):
        while self.queue and (self.queue[0].priority < self.calculate_key(self.current) or 
                              self.rhs[self.current] != self.g[self.current]):
            top = heapq.heappop(self.queue)
            u = top.node
            k_old = top.priority
            k_new = self.calculate_key(u)

            if k_old < k_new:
                # 键值已过期，重新加入队列
                heapq.heappush(self.queue, PriorityQueueElement(k_new, u))
            elif self.g[u] > self.rhs[u]:
                # 状态需要更新（局部一致）
                self.g[u] = self.rhs[u]
                for neighbor in self.get_neighbors(u):
                    self.update_vertex(neighbor)
            else:
                # 状态过旧，需要重置
                self.g[u] = float('inf')
                self.update_vertex(u)
                for neighbor in self.get_neighbors(u):
                    self.update_vertex(neighbor)

    # 路径规划主流程
    def plan_path(self):
        path = []
        current = self.start
        
        # 如果起点就是终点
        if current == self.goal:
            return [current]
        
        self.compute_shortest_path()
        
        # 回溯生成路径
        while current != self.goal and self.g[current] != float('inf'):
            path.append(current)
            min_cost = float('inf')
            next_node = None
            
            # 选择代价最小的邻居
            for neighbor in self.get_neighbors(current):
                cost = self.g[neighbor] + self.cost[(current, neighbor)]
                if cost < min_cost:
                    min_cost = cost
                    next_node = neighbor
            
            if next_node is None:
                break  # 无可行路径
            current = next_node
        
        if current == self.goal:
            path.append(self.goal)
        
        return path

    # 更新障碍物并重新规划
    def update_obstacles(self, new_obstacles):
        self.obstacles = new_obstacles
        self.km += self.heuristic(self.current, self.start)
        self.current = self.start
        self.compute_shortest_path()

# 绘制网格
def draw_grid(screen, cell_size, width, height):
    for x in range(width):
        pygame.draw.line(screen, BLACK, (x * cell_size, 0), (x * cell_size, height * cell_size), 1)
    for y in range(height):
        pygame.draw.line(screen, BLACK, (0, y * cell_size), (width * cell_size, y * cell_size), 1)

# 绘制元素
def draw_elements(screen, cell_size, start, goal, obstacles, path):
    # 绘制起点
    if start:
        x, y = start
        pygame.draw.rect(screen, RED, (x*cell_size+1, y*cell_size+1, cell_size-2, cell_size-2))
    
    # 绘制终点
    if goal:
        x, y = goal
        pygame.draw.rect(screen, GREEN, (x*cell_size+1, y*cell_size+1, cell_size-2, cell_size-2))
    
    # 绘制障碍物
    for (x, y) in obstacles:
        pygame.draw.rect(screen, GRAY, (x*cell_size+1, y*cell_size+1, cell_size-2, cell_size-2))
    
    # 绘制路径
    for (x, y) in path:
        pygame.draw.rect(screen, BLUE, (x*cell_size+5, y*cell_size+5, cell_size-10, cell_size-10))

# 主函数
def main():
    clock = pygame.time.Clock()
    running = True
    
    # 初始化变量
    start = None
    goal = None
    obstacles = set()
    path = []
    dstar = None
    state = "SET_START"  # SET_START -> SET_GOAL -> SET_OBSTACLES -> RUN
    
    # 鼠标操作
    mouse_down = False
    
    while running:
        screen.fill(WHITE)
        draw_grid(screen, CELL_SIZE, GRID_WIDTH, GRID_HEIGHT)
        
        # 事件处理
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            
            # 鼠标点击
            if event.type == pygame.MOUSEBUTTONDOWN:
                mouse_down = True
                x, y = pygame.mouse.get_pos()
                grid_x = x // CELL_SIZE
                grid_y = y // CELL_SIZE
                
                # 确保点击在网格内
                if 0 <= grid_x < GRID_WIDTH and 0 <= grid_y < GRID_HEIGHT:
                    if state == "SET_START":
                        start = (grid_x, grid_y)
                        state = "SET_GOAL"
                    elif state == "SET_GOAL":
                        if (grid_x, grid_y) != start:
                            goal = (grid_x, grid_y)
                            state = "SET_OBSTACLES"
                    elif state == "SET_OBSTACLES":
                        if (grid_x, grid_y) not in (start, goal):
                            if (grid_x, grid_y) in obstacles:
                                obstacles.remove((grid_x, grid_y))
                            else:
                                obstacles.add((grid_x, grid_y))
            
            if event.type == pygame.MOUSEBUTTONUP:
                mouse_down = False
            
            # 鼠标拖动绘制障碍物
            if mouse_down and state == "SET_OBSTACLES":
                x, y = pygame.mouse.get_pos()
                grid_x = x // CELL_SIZE
                grid_y = y // CELL_SIZE
                if 0 <= grid_x < GRID_WIDTH and 0 <= grid_y < GRID_HEIGHT:
                    if (grid_x, grid_y) not in (start, goal):
                        obstacles.add((grid_x, grid_y))
            
            # 键盘操作
            if event.type == pygame.KEYDOWN:
                # 按Enter开始规划
                if event.key == pygame.K_RETURN and state == "SET_OBSTACLES":
                    dstar = DStarLite(GRID_WIDTH, GRID_HEIGHT, start, goal)
                    dstar.update_obstacles(obstacles)
                    path = dstar.plan_path()
                    state = "RUN"
                
                # 按R重置
                if event.key == pygame.K_r:
                    start = None
                    goal = None
                    obstacles = set()
                    path = []
                    dstar = None
                    state = "SET_START"
                
                # 在运行状态下按空格可修改障碍物并重规划
                if event.key == pygame.K_SPACE and state == "RUN":
                    state = "SET_OBSTACLES"
        
        # 绘制所有元素
        draw_elements(screen, CELL_SIZE, start, goal, obstacles, path)
        
        # 显示状态提示
        font = pygame.font.Font(None, 24)
        if state == "SET_START":
            text = font.render("第一步：点击网格设置起点(红色)", True, BLACK)
        elif state == "SET_GOAL":
            text = font.render("第二步：点击网格设置终点(绿色)", True, BLACK)
        elif state == "SET_OBSTACLES":
            text = font.render("第三步：点击/拖动绘制障碍物(灰色)，按Enter开始规划", True, BLACK)
        elif state == "RUN":
            text = font.render("规划完成！按空格可修改障碍物，按R重置", True, BLACK)
        
        screen.blit(text, (10, WINDOW_HEIGHT - 30))
        
        pygame.display.flip()
        clock.tick(30)
    
    pygame.quit()

if __name__ == "__main__":
    main()