import pygame
import random
import math

# 从main.py导入颜色定义（为了保持一致）
# 这里保留一些基本颜色作为后备
COLOR_ROBOT = (60, 120, 240)
COLOR_ROBOT_TOP = (40, 100, 200)
COLOR_ROBOT_WHEEL = (60, 60, 60)
COLOR_PATH = (255, 100, 100)
COLOR_PATH_LIGHT = (255, 150, 150)
COLOR_TARGET = (80, 180, 80)
COLOR_UI_BG = (220, 220, 220)
COLOR_UI_TEXT = (60, 60, 60)
COLOR_PROGRESS_BAR = (80, 180, 80)
COLOR_PROGRESS_BG = (200, 200, 200)

class Robot:
    def __init__(self, x, y, size, game_map, pathfinder):
        self.x = x
        self.y = y
        self.size = size
        self.game_map = game_map
        self.pathfinder = pathfinder
        self.speed = 2  # 移动速度
        
        # 状态
        self.path = []  # 当前路径
        self.target = None  # 当前目标
        self.cleaning = False  # 是否正在执行清洁任务
        self.direction = (0, 0)  # 当前移动方向
        
        # 清洁相关
        self.cleaned_tiles = set()  # 已清洁的瓷砖
        self.current_tile = None  # 当前所在的瓷砖
        
        # 动画相关
        self.animation_timer = 0  # 动画计时器
        self.rotation_angle = 0  # 旋转角度（用于扫把头动画）
        self.rotation_direction = 1  # 旋转方向
        
        # UI面板相关
        self.ui_x = 10  # UI面板x坐标
        self.ui_y = 10  # UI面板y坐标
        self.ui_width = 220  # UI面板宽度
        self.ui_height = 120  # UI面板高度
        self.ui_transparency = 20  # UI面板透明度（0-100%）
        self.is_dragging_ui = False  # 是否正在拖动UI面板
        self.drag_offset = (0, 0)  # 拖动时的鼠标偏移量
    
    def start_cleaning(self):
        """开始清洁任务"""
        self.cleaning = True
        self.find_next_target()
    
    def find_next_target(self):
        """寻找下一个需要清洁的目标"""
        # 简单策略：随机选择一个未清洁的瓷砖
        map_height = len(self.game_map.grid)
        map_width = len(self.game_map.grid[0])
        
        # 收集所有未清洁的瓷砖
        uncleaned_tiles = []
        for y in range(map_height):
            for x in range(map_width):
                if self.game_map.grid[y][x] == 0:  # 不是障碍物
                    tile_pos = (x * self.game_map.tile_size + self.game_map.tile_size // 2,
                               y * self.game_map.tile_size + self.game_map.tile_size // 2)
                    tile_key = (x, y)
                    if tile_key not in self.cleaned_tiles:
                        uncleaned_tiles.append((x, y, tile_pos))
        
        if uncleaned_tiles:
            # 随机选择一个未清洁的瓷砖作为目标
            x, y, target_pos = random.choice(uncleaned_tiles)
            self.target = target_pos
            
            # 使用A*算法找到路径
            self.path = self.pathfinder.find_path(
                (int(self.x), int(self.y)),
                (int(self.target[0]), int(self.target[1])),
                self.game_map.tile_size
            )
            
            # 将路径转换为像素坐标
            self.path = [(x * self.game_map.tile_size + self.game_map.tile_size // 2,
                        y * self.game_map.tile_size + self.game_map.tile_size // 2)
                       for x, y in self.path]
        else:
            # 所有瓷砖都已清洁完成
            self.cleaning = False
            self.target = None
            self.path = []
    
    def update(self):
        """更新机器人状态"""
        # 更新当前所在的瓷砖
        current_tile_x = int(self.x // self.game_map.tile_size)
        current_tile_y = int(self.y // self.game_map.tile_size)
        self.current_tile = (current_tile_x, current_tile_y)
        
        # 标记当前瓷砖为已清洁
        if self.current_tile not in self.cleaned_tiles:
            self.cleaned_tiles.add(self.current_tile)
            self.game_map.clean_tile(self.x, self.y)
        
        # 如果正在执行清洁任务
        if self.cleaning:
            # 更新动画效果
            self.animation_timer += 1
            # 扫把头旋转动画
            self.rotation_angle += 2 * self.rotation_direction
            if self.rotation_angle > 30 or self.rotation_angle < -30:
                self.rotation_direction *= -1
            
            # 如果有目标但没有路径，重新寻找路径
            if self.target and not self.path:
                self.find_next_target()
            
            # 如果有路径，沿着路径移动
            if self.path:
                # 获取下一个路径点
                next_point = self.path[0]
                
                # 计算方向向量
                dx = next_point[0] - self.x
                dy = next_point[1] - self.y
                
                # 计算距离
                distance = (dx ** 2 + dy ** 2) ** 0.5
                
                if distance < self.speed:
                    # 到达路径点，移除该点
                    self.path.pop(0)
                    self.x, self.y = next_point
                else:
                    # 向路径点移动
                    self.x += (dx / distance) * self.speed
                    self.y += (dy / distance) * self.speed
            
            # 如果到达目标，寻找下一个目标
            elif self.target:
                dx = self.target[0] - self.x
                dy = self.target[1] - self.y
                distance = (dx ** 2 + dy ** 2) ** 0.5
                
                if distance < self.speed:
                    self.find_next_target()
    
    def draw(self, screen, scroll_x=0, scroll_y=0):
        """绘制机器人（美化版）"""
        # 绘制路径（虚线效果）
        if self.path and len(self.path) > 1:
            # 绘制主路径
            for i in range(len(self.path) - 1):
                start = (self.path[i][0] + scroll_x, self.path[i][1] + scroll_y)
                end = (self.path[i+1][0] + scroll_x, self.path[i+1][1] + scroll_y)
                # 使用虚线效果
                pygame.draw.aaline(screen, COLOR_PATH, start, end, 2)
                
                # 添加路径高亮效果（每隔一段添加一个亮点）
                if i % 3 == 0:
                    mid_x = (start[0] + end[0]) // 2
                    mid_y = (start[1] + end[1]) // 2
                    pygame.draw.circle(screen, COLOR_PATH_LIGHT, (int(mid_x), int(mid_y)), 3)
        
        # 绘制目标（带光环效果）
        if self.target:
            target_x, target_y = int(self.target[0] + scroll_x), int(self.target[1] + scroll_y)
            # 绘制目标光环
            pygame.draw.circle(screen, COLOR_TARGET, (target_x, target_y), 8, 2)
            pygame.draw.circle(screen, COLOR_TARGET, (target_x, target_y), 4)
        
        # 绘制机器人（复杂形状）
        robot_x, robot_y = int(self.x + scroll_x), int(self.y + scroll_y)
        robot_radius = self.size // 2
        
        # 1. 绘制机器人主体
        pygame.draw.circle(screen, COLOR_ROBOT, (robot_x, robot_y), robot_radius)
        
        # 2. 绘制机器人顶部
        top_rect_width = robot_radius * 1.5
        top_rect_height = robot_radius // 2
        pygame.draw.rect(screen, COLOR_ROBOT_TOP, 
                        (robot_x - top_rect_width // 2, robot_y - robot_radius - top_rect_height + 5, 
                        top_rect_width, top_rect_height), 
                        border_radius=5)
        
        # 3. 绘制机器人轮子
        wheel_radius = robot_radius // 3
        # 左轮
        pygame.draw.circle(screen, COLOR_ROBOT_WHEEL, 
                        (robot_x - robot_radius // 2, robot_y + robot_radius - 5), wheel_radius)
        # 右轮
        pygame.draw.circle(screen, COLOR_ROBOT_WHEEL, 
                        (robot_x + robot_radius // 2, robot_y + robot_radius - 5), wheel_radius)
        
        # 4. 绘制扫把头（带旋转动画）
        brush_length = robot_radius // 2
        brush_x = robot_x + brush_length * math.cos(math.radians(self.rotation_angle))
        brush_y = robot_y + brush_length * math.sin(math.radians(self.rotation_angle))
        pygame.draw.line(screen, COLOR_ROBOT_TOP, (robot_x, robot_y), (int(brush_x), int(brush_y)), 3)
        pygame.draw.circle(screen, COLOR_ROBOT_TOP, (int(brush_x), int(brush_y)), 4)
        
        # 绘制清洁区域指示器（美化版）
        font = pygame.font.Font(None, 24)
        clean_percentage = self.game_map.get_clean_percentage()
        
        # 绘制UI面板（带透明度）
        ui_surface = pygame.Surface((self.ui_width, self.ui_height), pygame.SRCALPHA)
        # 计算透明度值（0-255）
        alpha_value = int(255 * (self.ui_transparency / 100))
        
        # 绘制UI面板背景
        ui_bg_color = (*COLOR_UI_BG, alpha_value)
        pygame.draw.rect(ui_surface, ui_bg_color, (0, 0, self.ui_width, self.ui_height), border_radius=5)
        
        # 绘制UI面板边框
        ui_border_color = (*COLOR_UI_BG, alpha_value)
        pygame.draw.rect(ui_surface, ui_border_color, (0, 0, self.ui_width, self.ui_height), 2)
        
        # 绘制标题
        title_text = font.render("Robot Vacuum", True, COLOR_UI_TEXT)
        ui_surface.blit(title_text, (10, 5))
        
        # 绘制进度条
        progress_bar_width = 160
        progress_bar_height = 15
        progress_x = 10
        progress_y = 30
        
        # 绘制进度条背景
        pygame.draw.rect(ui_surface, COLOR_PROGRESS_BG, 
                        (progress_x, progress_y, progress_bar_width, progress_bar_height), 
                        border_radius=3)
        
        # 绘制进度条填充
        progress_width = int(progress_bar_width * (clean_percentage / 100))
        pygame.draw.rect(ui_surface, COLOR_PROGRESS_BAR, 
                        (progress_x, progress_y, progress_width, progress_bar_height), 
                        border_radius=3)
        
        # 绘制进度文本
        progress_text = font.render(f"{clean_percentage:.1f}%", True, COLOR_UI_TEXT)
        ui_surface.blit(progress_text, (progress_x + progress_bar_width + 10, progress_y))
        
        # 绘制操作提示
        font_small = pygame.font.Font(None, 20)
        if not self.cleaning:
            hint_text = font_small.render("Press SPACE to start", True, COLOR_UI_TEXT)
            ui_surface.blit(hint_text, (10, 55))
        else:
            status_text = font_small.render("Cleaning...", True, COLOR_UI_TEXT)
            ui_surface.blit(status_text, (10, 55))
        
        # 绘制透明度调整提示
        transparency_text = font_small.render(f"Transparency: {self.ui_transparency}% (Use +/-)", True, COLOR_UI_TEXT)
        ui_surface.blit(transparency_text, (10, 80))
        
        # 绘制拖动提示
        drag_text = font_small.render("Drag to move", True, COLOR_UI_TEXT)
        ui_surface.blit(drag_text, (10, 100))
        
        # 将UI表面绘制到屏幕上
        screen.blit(ui_surface, (self.ui_x + scroll_x, self.ui_y + scroll_y))