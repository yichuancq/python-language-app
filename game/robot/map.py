import pygame

# 从main.py导入颜色定义（为了保持一致）
# 这里保留一些基本颜色作为后备
COLOR_WALL = (120, 120, 120)
COLOR_WALL_SHADOW = (80, 80, 80)
COLOR_FLOOR = (245, 245, 245)
COLOR_CLEANED = (180, 220, 180)
COLOR_CLEANED_BORDER = (160, 200, 160)
COLOR_GRID = (200, 200, 200)

class Map:
    def __init__(self, grid, tile_size):
        self.grid = grid  # 0表示可通行，1表示障碍物
        self.tile_size = tile_size
        self.height = len(grid)
        self.width = len(grid[0])
        
        # 创建一个清洁状态网格，0表示未清洁，1表示已清洁
        self.cleaned = [[0 for _ in range(self.width)] for _ in range(self.height)]
    
    def is_walkable(self, x, y):
        """检查指定位置是否可通行"""
        # 转换为网格坐标
        grid_x = int(x // self.tile_size)
        grid_y = int(y // self.tile_size)
        
        # 检查边界
        if grid_x < 0 or grid_x >= self.width or grid_y < 0 or grid_y >= self.height:
            return False
        
        # 检查是否是障碍物
        return self.grid[grid_y][grid_x] == 0
    
    def clean_tile(self, x, y):
        """标记指定位置的瓷砖为已清洁"""
        grid_x = int(x // self.tile_size)
        grid_y = int(y // self.tile_size)
        
        if 0 <= grid_x < self.width and 0 <= grid_y < self.height:
            self.cleaned[grid_y][grid_x] = 1
    
    def is_cleaned(self, x, y):
        """检查指定位置的瓷砖是否已清洁"""
        grid_x = int(x // self.tile_size)
        grid_y = int(y // self.tile_size)
        
        if 0 <= grid_x < self.width and 0 <= grid_y < self.height:
            return self.cleaned[grid_y][grid_x] == 1
        return False
    
    def get_clean_percentage(self):
        """计算已清洁区域的百分比"""
        total_tiles = self.width * self.height
        obstacle_tiles = sum(row.count(1) for row in self.grid)
        cleanable_tiles = total_tiles - obstacle_tiles
        
        if cleanable_tiles == 0:
            return 100.0
        
        cleaned_tiles = sum(row.count(1) for row in self.cleaned)
        return (cleaned_tiles / cleanable_tiles) * 100
    
    def draw(self, screen, scroll_x=0, scroll_y=0):
        """绘制地图（美化版）"""
        for y in range(self.height):
            for x in range(self.width):
                # 计算像素坐标（考虑滚动偏移）
                pixel_x = x * self.tile_size + scroll_x
                pixel_y = y * self.tile_size + scroll_y
                
                # 绘制瓷砖
                if self.grid[y][x] == 1:
                    # 障碍物（带阴影效果）
                    # 绘制阴影
                    pygame.draw.rect(screen, COLOR_WALL_SHADOW, 
                                    (pixel_x + 2, pixel_y + 2, self.tile_size - 2, self.tile_size - 2))
                    # 绘制障碍物主体
                    pygame.draw.rect(screen, COLOR_WALL, 
                                    (pixel_x, pixel_y, self.tile_size - 2, self.tile_size - 2))
                else:
                    # 地板
                    if self.cleaned[y][x] == 1:
                        # 已清洁区域（带边框）
                        pygame.draw.rect(screen, COLOR_CLEANED, 
                                        (pixel_x, pixel_y, self.tile_size, self.tile_size))
                        # 绘制已清洁区域边框
                        pygame.draw.rect(screen, COLOR_CLEANED_BORDER, 
                                        (pixel_x, pixel_y, self.tile_size, self.tile_size), 1)
                    else:
                        # 未清洁区域
                        pygame.draw.rect(screen, COLOR_FLOOR, 
                                        (pixel_x, pixel_y, self.tile_size, self.tile_size))
                
                # 绘制网格线
                pygame.draw.rect(screen, COLOR_GRID, 
                                (pixel_x, pixel_y, self.tile_size, self.tile_size), 1)