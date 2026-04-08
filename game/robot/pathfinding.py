import heapq

class AStar:
    def __init__(self, grid):
        self.grid = grid
        self.height = len(grid)
        self.width = len(grid[0])
    
    def heuristic(self, a, b):
        """计算曼哈顿距离作为启发式函数"""
        return abs(a[0] - b[0]) + abs(a[1] - b[1])
    
    def get_neighbors(self, pos):
        """获取指定位置的邻居"""
        neighbors = []
        x, y = pos
        
        # 检查四个方向
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        
        for dx, dy in directions:
            nx, ny = x + dx, y + dy
            # 检查边界和障碍物
            if 0 <= nx < self.width and 0 <= ny < self.height and self.grid[ny][nx] == 0:
                neighbors.append((nx, ny))
        
        return neighbors
    
    def find_path(self, start, goal, tile_size):
        """使用A*算法查找从起点到终点的路径"""
        # 转换为网格坐标
        start_grid = (int(start[0] // tile_size), int(start[1] // tile_size))
        goal_grid = (int(goal[0] // tile_size), int(goal[1] // tile_size))
        
        # 确保起点和终点是有效的
        if not (0 <= start_grid[0] < self.width and 0 <= start_grid[1] < self.height):
            return []
        if not (0 <= goal_grid[0] < self.width and 0 <= goal_grid[1] < self.height):
            return []
        
        # 优先队列，存储(f, g, pos, path)
        open_set = []
        heapq.heappush(open_set, (0 + self.heuristic(start_grid, goal_grid), 0, start_grid, [start_grid]))
        
        # 已访问的节点
        closed_set = set()
        
        while open_set:
            # 获取f值最小的节点
            f, g, current, path = heapq.heappop(open_set)
            
            # 如果到达目标，返回路径
            if current == goal_grid:
                return path
            
            # 如果已经访问过，跳过
            if current in closed_set:
                continue
            
            closed_set.add(current)
            
            # 检查所有邻居
            for neighbor in self.get_neighbors(current):
                if neighbor in closed_set:
                    continue
                
                new_g = g + 1
                new_f = new_g + self.heuristic(neighbor, goal_grid)
                new_path = path + [neighbor]
                
                heapq.heappush(open_set, (new_f, new_g, neighbor, new_path))
        
        # 如果没有找到路径，返回空列表
        return []