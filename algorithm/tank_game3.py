import pygame
import sys
import random
import math
import time
import os
from datetime import datetime

# 初始化pygame
pygame.init()

# 设置中文字体
pygame.font.init()
font = pygame.font.SysFont(["SimHei", "WenQuanYi Micro Hei", "Heiti TC"], 24)

# 游戏常量
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
TANK_SIZE = 40
BLOCK_SIZE = 40

# 颜色定义
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
GRAY = (128, 128, 128)
BROWN = (139, 69, 19)
LIGHT_BLUE = (173, 216, 230)
GREEN_DARK = (0, 100, 0)
PURPLE = (128, 0, 128)

class Tank:
    def __init__(self, x, y, color, controls, health=3):
        self.x = x
        self.y = y
        self.color = color
        self.direction = "up"
        self.speed = 3
        self.controls = controls
        self.bullets = []
        self.last_shot = 0
        self.shoot_cooldown = 500  # 射击冷却时间(毫秒)
        self.health = health
        self.invincible = False
        self.invincible_time = 0
        self.invincible_duration = 2000  # 无敌时间(毫秒)
        
    def move(self, keys, walls, water_blocks, steel_blocks):
        old_x, old_y = self.x, self.y
        
        if keys[self.controls["up"]]:
            self.y -= self.speed
            self.direction = "up"
        elif keys[self.controls["down"]]:
            self.y += self.speed
            self.direction = "down"
        elif keys[self.controls["left"]]:
            self.x -= self.speed
            self.direction = "left"
        elif keys[self.controls["right"]]:
            self.x += self.speed
            self.direction = "right"
        
        # 边界检测
        if self.x < 0:
            self.x = 0
        elif self.x > SCREEN_WIDTH - TANK_SIZE:
            self.x = SCREEN_WIDTH - TANK_SIZE
        if self.y < 0:
            self.y = 0
        elif self.y > SCREEN_HEIGHT - TANK_SIZE:
            self.y = SCREEN_HEIGHT - TANK_SIZE
            
        # 碰撞检测 - 墙壁
        for wall in walls:
            if (self.x < wall.x + BLOCK_SIZE and
                self.x + TANK_SIZE > wall.x and
                self.y < wall.y + BLOCK_SIZE and
                self.y + TANK_SIZE > wall.y):
                self.x, self.y = old_x, old_y
                break
                
        # 碰撞检测 - 钢铁
        for steel in steel_blocks:
            if (self.x < steel.x + BLOCK_SIZE and
                self.x + TANK_SIZE > steel.x and
                self.y < steel.y + BLOCK_SIZE and
                self.y + TANK_SIZE > steel.y):
                self.x, self.y = old_x, old_y
                break
                
        # 碰撞检测 - 水域（减速）
        in_water = False
        for water in water_blocks:
            if (self.x < water.x + BLOCK_SIZE and
                self.x + TANK_SIZE > water.x and
                self.y < water.y + BLOCK_SIZE and
                self.y + TANK_SIZE > water.y):
                in_water = True
                break
                
        if in_water:
            self.speed = 1.5
        else:
            self.speed = 3
    
    def shoot(self, current_time):
        if current_time - self.last_shot > self.shoot_cooldown:
            bullet_x = self.x + TANK_SIZE // 2 - 5
            bullet_y = self.y + TANK_SIZE // 2 - 5
            
            self.bullets.append(Bullet(bullet_x, bullet_y, self.direction))
            self.last_shot = current_time
    
    def draw(self, screen):
        # 无敌状态闪烁效果
        if self.invincible and (pygame.time.get_ticks() - self.invincible_time) % 300 < 150:
            return
            
        # 绘制坦克主体
        pygame.draw.rect(screen, self.color, 
                        (self.x, self.y, TANK_SIZE, TANK_SIZE))
        
        # 绘制坦克炮管
        if self.direction == "up":
            pygame.draw.rect(screen, BLACK, 
                            (self.x + TANK_SIZE // 2 - 2, self.y - 10, 4, 20))
        elif self.direction == "down":
            pygame.draw.rect(screen, BLACK, 
                            (self.x + TANK_SIZE // 2 - 2, self.y + TANK_SIZE - 10, 4, 20))
        elif self.direction == "left":
            pygame.draw.rect(screen, BLACK, 
                            (self.x - 10, self.y + TANK_SIZE // 2 - 2, 20, 4))
        elif self.direction == "right":
            pygame.draw.rect(screen, BLACK, 
                            (self.x + TANK_SIZE - 10, self.y + TANK_SIZE // 2 - 2, 20, 4))
        
        # 绘制坦克轮子
        wheel_color = GRAY
        wheel_width = 6
        wheel_height = 15
        
        pygame.draw.rect(screen, wheel_color, 
                        (self.x - wheel_width, self.y, wheel_width, wheel_height))
        pygame.draw.rect(screen, wheel_color, 
                        (self.x - wheel_width, self.y + TANK_SIZE - wheel_height, wheel_width, wheel_height))
        pygame.draw.rect(screen, wheel_color, 
                        (self.x + TANK_SIZE, self.y, wheel_width, wheel_height))
        pygame.draw.rect(screen, wheel_color, 
                        (self.x + TANK_SIZE, self.y + TANK_SIZE - wheel_height, wheel_width, wheel_height))
        
        # 绘制生命值
        for i in range(self.health):
            pygame.draw.rect(screen, GREEN, 
                            (self.x + 5 + i*8, self.y - 8, 6, 6))

class Bullet:
    def __init__(self, x, y, direction):
        self.x = x
        self.y = y
        self.direction = direction
        self.speed = 8
        self.radius = 5
        
    def move(self):
        if self.direction == "up":
            self.y -= self.speed
        elif self.direction == "down":
            self.y += self.speed
        elif self.direction == "left":
            self.x -= self.speed
        elif self.direction == "right":
            self.x += self.speed
            
    def draw(self, screen):
        pygame.draw.circle(screen, YELLOW, (self.x, self.y), self.radius)

class Wall:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.type = "brick"
        self.color = RED
        self.health = 1
        
    def draw(self, screen):
        pygame.draw.rect(screen, self.color, 
                        (self.x, self.y, BLOCK_SIZE, BLOCK_SIZE))
        
        # 添加纹理
        for i in range(2):
            for j in range(2):
                pygame.draw.rect(screen, BLACK, 
                                (self.x + i*18 + 2, self.y + j*18 + 2, 14, 14), 1)

class SteelBlock:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.color = GRAY
        
    def draw(self, screen):
        pygame.draw.rect(screen, self.color, 
                        (self.x, self.y, BLOCK_SIZE, BLOCK_SIZE))
        
        # 添加纹理
        pygame.draw.rect(screen, BLACK, 
                        (self.x + 5, self.y + 5, BLOCK_SIZE - 10, BLOCK_SIZE - 10), 2)
        pygame.draw.rect(screen, BLACK, 
                        (self.x + 15, self.y + 15, BLOCK_SIZE - 30, BLOCK_SIZE - 30), 1)

class WaterBlock:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.color = LIGHT_BLUE
        self.wave_time = 0
        
    def update(self, current_time):
        self.wave_time = current_time
        
    def draw(self, screen):
        # 绘制水域基本颜色
        pygame.draw.rect(screen, self.color, 
                        (self.x, self.y, BLOCK_SIZE, BLOCK_SIZE))
        
        # 添加水波动画效果
        wave_offset = (self.wave_time // 100) % 4
        wave_color = (self.color[0] - 20, self.color[1] - 20, self.color[2] - 10)
        
        for i in range(4):
            if (i + wave_offset) % 4 == 0:
                pygame.draw.line(screen, wave_color, 
                                (self.x, self.y + i*10), 
                                (self.x + BLOCK_SIZE, self.y + i*10), 2)

class Forest:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.color = GREEN_DARK
        
    def draw(self, screen):
        # 绘制森林区域
        pygame.draw.rect(screen, self.color, 
                        (self.x, self.y, BLOCK_SIZE, BLOCK_SIZE))
        
        # 添加树木纹理
        tree_size = 8
        for i in range(3):
            for j in range(3):
                pygame.draw.ellipse(screen, (0, 150, 0), 
                                  (self.x + 5 + i*12, self.y + 5 + j*12, tree_size, tree_size))

class Base:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.color = GREEN
        self.rect = pygame.Rect(x, y, BLOCK_SIZE*2, BLOCK_SIZE*2)
        self.destroyed = False
        
    def draw(self, screen):
        if self.destroyed:
            pygame.draw.rect(screen, RED, self.rect)
            pygame.draw.line(screen, BLACK, (self.x, self.y), 
                           (self.x + BLOCK_SIZE*2, self.y + BLOCK_SIZE*2), 3)
            pygame.draw.line(screen, BLACK, (self.x + BLOCK_SIZE*2, self.y), 
                           (self.x, self.y + BLOCK_SIZE*2), 3)
        else:
            pygame.draw.rect(screen, self.color, self.rect)
            # 绘制基地标志
            pygame.draw.rect(screen, YELLOW, 
                            (self.x + BLOCK_SIZE//2, self.y + BLOCK_SIZE//2, 
                             BLOCK_SIZE, BLOCK_SIZE))

class PowerUp:
    def __init__(self, x, y, type):
        self.x = x
        self.y = y
        self.type = type  # "speed", "shield", "health", "bullet"
        self.color = {
            "speed": (255, 165, 0),
            "shield": (0, 191, 255),
            "health": (255, 0, 0),
            "bullet": (255, 215, 0)
        }[type]
        self.lifetime = 10000  # 10秒
        self.spawn_time = pygame.time.get_ticks()
        self.active = True
        
    def update(self, current_time):
        if current_time - self.spawn_time > self.lifetime:
            self.active = False
            
    def draw(self, screen):
        if not self.active:
            return
            
        # 闪烁效果
        if (pygame.time.get_ticks() - self.spawn_time) % 1000 < 500:
            pygame.draw.rect(screen, self.color, 
                            (self.x, self.y, BLOCK_SIZE, BLOCK_SIZE))
            
            # 显示类型图标
            icon_size = BLOCK_SIZE // 2
            if self.type == "speed":
                pygame.draw.polygon(screen, WHITE, [
                    (self.x + BLOCK_SIZE//2, self.y + BLOCK_SIZE//4),
                    (self.x + BLOCK_SIZE*3//4, self.y + BLOCK_SIZE//2),
                    (self.x + BLOCK_SIZE//2, self.y + BLOCK_SIZE*3//4),
                    (self.x + BLOCK_SIZE//4, self.y + BLOCK_SIZE//2)
                ])
            elif self.type == "shield":
                pygame.draw.circle(screen, WHITE, 
                                (self.x + BLOCK_SIZE//2, self.y + BLOCK_SIZE//2), 
                                icon_size//2)
            elif self.type == "health":
                pygame.draw.line(screen, WHITE, 
                               (self.x + BLOCK_SIZE//4, self.y + BLOCK_SIZE//2),
                               (self.x + BLOCK_SIZE*3//4, self.y + BLOCK_SIZE//2), 3)
                pygame.draw.line(screen, WHITE, 
                               (self.x + BLOCK_SIZE//2, self.y + BLOCK_SIZE//4),
                               (self.x + BLOCK_SIZE//2, self.y + BLOCK_SIZE*3//4), 3)
            elif self.type == "bullet":
                pygame.draw.polygon(screen, WHITE, [
                    (self.x + BLOCK_SIZE//2, self.y + BLOCK_SIZE//4),
                    (self.x + BLOCK_SIZE*3//4, self.y + BLOCK_SIZE//2),
                    (self.x + BLOCK_SIZE//2, self.y + BLOCK_SIZE*3//4),
                    (self.x + BLOCK_SIZE//4, self.y + BLOCK_SIZE//2)
                ])
                pygame.draw.polygon(screen, WHITE, [
                    (self.x + BLOCK_SIZE//4, self.y + BLOCK_SIZE//4),
                    (self.x + BLOCK_SIZE*3//4, self.y + BLOCK_SIZE//4),
                    (self.x + BLOCK_SIZE*3//4, self.y + BLOCK_SIZE*3//4),
                    (self.x + BLOCK_SIZE//4, self.y + BLOCK_SIZE*3//4)
                ], 1)

class Button:
    def __init__(self, x, y, width, height, text, color, hover_color, action=None):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.current_color = color
        self.action = action
        
    def is_hovered(self, pos):
        return self.rect.collidepoint(pos)
    
    def update(self, pos):
        self.current_color = self.hover_color if self.is_hovered(pos) else self.color
    
    def draw(self, screen):
        pygame.draw.rect(screen, self.current_color, self.rect, border_radius=5)
        pygame.draw.rect(screen, WHITE, self.rect, 2, border_radius=5)
        
        text_surface = font.render(self.text, True, WHITE)
        text_rect = text_surface.get_rect(center=self.rect.center)
        screen.blit(text_surface, text_rect)

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("90坦克游戏")
        
        self.clock = pygame.time.Clock()
        self.running = True
        self.game_over = False
        self.level = 1
        self.score = 0
        self.auto_mode = False
        self.high_score = self.load_high_score()
        self.game_start_time = 0
        self.game_duration = 0
        
        # 创建玩家坦克
        self.player1 = Tank(100, 100, BLUE, {
            "up": pygame.K_w,
            "down": pygame.K_s,
            "left": pygame.K_a,
            "right": pygame.K_d,
            "shoot": pygame.K_SPACE
        })
        
        # 创建自动模式按钮
        self.auto_button = Button(
            SCREEN_WIDTH - 150, 10, 140, 40, 
            "自动模式: 关", PURPLE, (150, 0, 150), 
            self.toggle_auto_mode
        )
        
        # 创建地图
        self.reset_level()
        
        # 游戏计时器
        self.last_powerup_time = pygame.time.get_ticks()
        self.powerup_interval = 15000  # 15秒
        
        # 加载游戏音效
        try:
            pygame.mixer.init()
            self.shoot_sound = pygame.mixer.Sound("shoot.wav")
            self.explosion_sound = pygame.mixer.Sound("explosion.wav")
            self.powerup_sound = pygame.mixer.Sound("powerup.wav")
            self.game_over_sound = pygame.mixer.Sound("gameover.wav")
        except:
            # 如果音效加载失败，使用默认值
            self.shoot_sound = None
            self.explosion_sound = None
            self.powerup_sound = None
            self.game_over_sound = None
    
    def load_high_score(self):
        """从文件加载最高分"""
        try:
            if os.path.exists("high_score.txt"):
                with open("high_score.txt", "r", encoding="utf-8") as file:
                    return int(file.read().strip())
            return 0
        except:
            return 0
    
    def save_high_score(self):
        """保存最高分"""
        if self.score > self.high_score:
            self.high_score = self.score
            try:
                with open("high_score.txt", "w", encoding="utf-8") as file:
                    file.write(str(self.high_score))
            except Exception as e:
                print(f"保存最高分失败: {e}")
    
    def log_game_result(self):
        """记录游戏结果到日志文件"""
        try:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            duration_str = time.strftime("%H:%M:%S", time.gmtime(self.game_duration))
            
            with open("xxxgame.log", "a", encoding="utf-8") as file:
                file.write(f"{timestamp} - 关卡: {self.level}, 分数: {self.score}, "
                          f"最高分: {self.high_score}, 游戏时长: {duration_str}, "
                          f"结果: {'胜利' if self.winner == '玩家' else '失败'}\n")
        except Exception as e:
            print(f"记录日志失败: {e}")
    
    def reset_level(self):
        # 清空游戏元素
        self.walls = []
        self.steel_blocks = []
        self.water_blocks = []
        self.forests = []
        self.powerups = []
        self.explosions = []
        self.enemies = []
        
        # 创建地图
        self.create_map()
        
        # 创建基地
        base_x = SCREEN_WIDTH // 2 - BLOCK_SIZE
        base_y = SCREEN_HEIGHT - BLOCK_SIZE*3
        self.base = Base(base_x, base_y)
        
        # 创建敌人坦克
        self.create_enemies()
        
        # 重置玩家位置和状态
        self.player1.x = 100
        self.player1.y = 100
        self.player1.health = 3
        self.player1.invincible = False
        
        # 重置游戏状态
        self.game_over = False
        
        # 记录游戏开始时间
        self.game_start_time = pygame.time.get_ticks()
    
    def create_map(self):
        # 地图边界
        for x in range(0, SCREEN_WIDTH, BLOCK_SIZE):
            self.steel_blocks.append(SteelBlock(x, 0))
            self.steel_blocks.append(SteelBlock(x, SCREEN_HEIGHT - BLOCK_SIZE))
        for y in range(0, SCREEN_HEIGHT, BLOCK_SIZE):
            self.steel_blocks.append(SteelBlock(0, y))
            self.steel_blocks.append(SteelBlock(SCREEN_WIDTH - BLOCK_SIZE, y))
        
        # 基地周围的保护墙
        base_x = SCREEN_WIDTH // 2 - BLOCK_SIZE
        base_y = SCREEN_HEIGHT - BLOCK_SIZE*3
        
        # 底部保护
        for i in range(5):
            x = base_x - BLOCK_SIZE + i*BLOCK_SIZE
            self.walls.append(Wall(x, base_y + BLOCK_SIZE*2))
        
        # 两侧保护
        for i in range(2):
            self.walls.append(Wall(base_x - BLOCK_SIZE, base_y + i*BLOCK_SIZE))
            self.walls.append(Wall(base_x + BLOCK_SIZE*3, base_y + i*BLOCK_SIZE))
        
        # 根据关卡创建不同的地图布局
        if self.level == 1:
            # 简单的网格布局
            for x in range(BLOCK_SIZE*2, SCREEN_WIDTH - BLOCK_SIZE*2, BLOCK_SIZE*2):
                for y in range(BLOCK_SIZE*2, SCREEN_HEIGHT - BLOCK_SIZE*4, BLOCK_SIZE*2):
                    if random.random() < 0.7:
                        block_type = random.choice(["brick", "steel", "water", "forest"])
                        if block_type == "brick":
                            self.walls.append(Wall(x, y))
                        elif block_type == "steel":
                            self.steel_blocks.append(SteelBlock(x, y))
                        elif block_type == "water":
                            self.water_blocks.append(WaterBlock(x, y))
                        elif block_type == "forest":
                            self.forests.append(Forest(x, y))
        elif self.level == 2:
            # 对角线布局
            for i in range(10):
                for j in range(5):
                    x = BLOCK_SIZE * (3 + i)
                    y = BLOCK_SIZE * (2 + j + abs(4 - i))
                    
                    if random.random() < 0.6:
                        block_type = random.choice(["brick", "steel", "water"])
                        if block_type == "brick":
                            self.walls.append(Wall(x, y))
                        elif block_type == "steel":
                            self.steel_blocks.append(SteelBlock(x, y))
                        elif block_type == "water":
                            self.water_blocks.append(WaterBlock(x, y))
                    
                    # 每隔一段距离添加森林
                    if (i + j) % 3 == 0:
                        forest_x = BLOCK_SIZE * (3 + i + random.randint(-1, 1))
                        forest_y = BLOCK_SIZE * (2 + j + random.randint(-1, 1))
                        if 0 <= forest_x < SCREEN_WIDTH - BLOCK_SIZE and 0 <= forest_y < SCREEN_HEIGHT - BLOCK_SIZE:
                            self.forests.append(Forest(forest_x, forest_y))
        else:
            # 随机布局
            for _ in range(50):
                x = random.randint(1, (SCREEN_WIDTH // BLOCK_SIZE) - 2) * BLOCK_SIZE
                y = random.randint(1, (SCREEN_HEIGHT // BLOCK_SIZE) - 4) * BLOCK_SIZE
                
                block_type = random.choice(["brick", "steel", "water", "forest"])
                if block_type == "brick":
                    self.walls.append(Wall(x, y))
                elif block_type == "steel":
                    self.steel_blocks.append(SteelBlock(x, y))
                elif block_type == "water":
                    self.water_blocks.append(WaterBlock(x, y))
                elif block_type == "forest":
                    self.forests.append(Forest(x, y))
    
    def create_enemies(self):
        # 创建敌人坦克
        enemy_count = min(5 + self.level, 10)
        enemy_spawns = [
            (SCREEN_WIDTH // 4, BLOCK_SIZE),
            (SCREEN_WIDTH // 2, BLOCK_SIZE),
            (SCREEN_WIDTH * 3 // 4, BLOCK_SIZE),
            (SCREEN_WIDTH // 4, BLOCK_SIZE * 3),
            (SCREEN_WIDTH * 3 // 4, BLOCK_SIZE * 3)
        ]
        
        for i in range(enemy_count):
            spawn_index = i % len(enemy_spawns)
            x, y = enemy_spawns[spawn_index]
            
            # 随机敌人类型（普通、快速、重型）
            enemy_type = random.choices(["normal", "fast", "heavy"], weights=[5, 3, 2])[0]
            
            if enemy_type == "normal":
                enemy = Tank(x, y, RED, {}, health=1)
                enemy.speed = 2
                enemy.shoot_cooldown = 1500
            elif enemy_type == "fast":
                enemy = Tank(x, y, (255, 100, 100), {}, health=1)
                enemy.speed = 4
                enemy.shoot_cooldown = 2000
            else:  # heavy
                enemy = Tank(x, y, (150, 0, 0), {}, health=2)
                enemy.speed = 1.5
                enemy.shoot_cooldown = 1000
            
            self.enemies.append(enemy)
    
    def toggle_auto_mode(self):
        """切换自动模式开关"""
        self.auto_mode = not self.auto_mode
        self.auto_button.text = "自动模式: 开" if self.auto_mode else "自动模式: 关"
        
        if self.auto_mode:
            # 重置游戏开始时间
            self.game_start_time = pygame.time.get_ticks()
    
    def handle_auto_movement(self):
        """自动模式下的坦克控制"""
        if not self.auto_mode:
            return
            
        current_time = pygame.time.get_ticks()
        
        # 自动寻找敌人并射击
        nearest_enemy = None
        min_distance = float('inf')
        
        for enemy in self.enemies:
            dx = enemy.x - self.player1.x
            dy = enemy.y - self.player1.y
            distance = math.sqrt(dx*dx + dy*dy)
            
            if distance < min_distance:
                min_distance = distance
                nearest_enemy = enemy
        
        if nearest_enemy:
            dx = nearest_enemy.x + TANK_SIZE//2 - (self.player1.x + TANK_SIZE//2)
            dy = nearest_enemy.y + TANK_SIZE//2 - (self.player1.y + TANK_SIZE//2)
            
            # 计算瞄准方向
            if abs(dx) > abs(dy):
                self.player1.direction = "right" if dx > 0 else "left"
            else:
                self.player1.direction = "down" if dy > 0 else "up"
            
            # 射击
            if current_time - self.player1.last_shot > self.player1.shoot_cooldown:
                self.player1.shoot(current_time)
                if self.shoot_sound:
                    self.shoot_sound.play()
        
        # 自动移动逻辑
        if random.random() < 0.02:  # 2%的概率改变方向
            directions = ["up", "down", "left", "right"]
            self.player1.direction = random.choice(directions)
        
        # 根据方向移动
        old_x, old_y = self.player1.x, self.player1.y
        
        if self.player1.direction == "up":
            self.player1.y -= self.player1.speed
        elif self.player1.direction == "down":
            self.player1.y += self.player1.speed
        elif self.player1.direction == "left":
            self.player1.x -= self.player1.speed
        elif self.player1.direction == "right":
            self.player1.x += self.player1.speed
        
        # 边界检测
        if self.player1.x < 0:
            self.player1.x = 0
        elif self.player1.x > SCREEN_WIDTH - TANK_SIZE:
            self.player1.x = SCREEN_WIDTH - TANK_SIZE
        if self.player1.y < 0:
            self.player1.y = 0
        elif self.player1.y > SCREEN_HEIGHT - TANK_SIZE:
            self.player1.y = SCREEN_HEIGHT - TANK_SIZE
            
        # 碰撞检测 - 墙壁
        for wall in self.walls:
            if (self.player1.x < wall.x + BLOCK_SIZE and
                self.player1.x + TANK_SIZE > wall.x and
                self.player1.y < wall.y + BLOCK_SIZE and
                self.player1.y + TANK_SIZE > wall.y):
                self.player1.x, self.player1.y = old_x, old_y
                # 碰到墙壁后随机改变方向
                directions = ["up", "down", "left", "right"]
                current_dir = self.player1.direction
                directions.remove(current_dir)
                self.player1.direction = random.choice(directions)
                break
                
        # 碰撞检测 - 钢铁
        for steel in self.steel_blocks:
            if (self.player1.x < steel.x + BLOCK_SIZE and
                self.player1.x + TANK_SIZE > steel.x and
                self.player1.y < steel.y + BLOCK_SIZE and
                self.player1.y + TANK_SIZE > steel.y):
                self.player1.x, self.player1.y = old_x, old_y
                # 碰到钢铁后随机改变方向
                directions = ["up", "down", "left", "right"]
                current_dir = self.player1.direction
                directions.remove(current_dir)
                self.player1.direction = random.choice(directions)
                break
                
        # 碰撞检测 - 水域（减速）
        in_water = False
        for water in self.water_blocks:
            if (self.player1.x < water.x + BLOCK_SIZE and
                self.player1.x + TANK_SIZE > water.x and
                self.player1.y < water.y + BLOCK_SIZE and
                self.player1.y + TANK_SIZE > water.y):
                in_water = True
                break
                
        if in_water:
            self.player1.speed = 1.5
        else:
            self.player1.speed = 3
    
    def handle_events(self):
        mouse_pos = pygame.mouse.get_pos()
        self.auto_button.update(mouse_pos)
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_r and self.game_over:
                    self.level = 1
                    self.score = 0
                    self.reset_level()
                elif event.key == pygame.K_n and self.game_over:
                    self.level += 1
                    self.reset_level()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # 左键点击
                    if self.auto_button.is_hovered(mouse_pos):
                        self.auto_button.action()
    
    def update(self):
        if self.game_over:
            return
            
        current_time = pygame.time.get_ticks()
        keys = pygame.key.get_pressed()
        
        # 计算游戏时长
        self.game_duration = (current_time - self.game_start_time) // 1000
        
        # 更新水域动画
        for water in self.water_blocks:
            water.update(current_time)
        
        # 自动模式控制
        if self.auto_mode:
            self.handle_auto_movement()
        else:
            # 玩家控制
            self.player1.move(keys, self.walls, self.water_blocks, self.steel_blocks)
            
            # 玩家射击
            if keys[self.player1.controls["shoot"]]:
                self.player1.shoot(current_time)
                if self.shoot_sound:
                    self.shoot_sound.play()
        
        # 无敌时间检查
        if self.player1.invincible and current_time - self.player1.invincible_time > self.player1.invincible_duration:
            self.player1.invincible = False
        
        # 更新敌人坦克
        for enemy in self.enemies[:]:
            # AI行为
            if random.random() < 0.01:
                directions = ["up", "down", "left", "right"]
                enemy.direction = random.choice(directions)
            
            # 敌人追踪玩家
            if random.random() < 0.005:
                dx = self.player1.x - enemy.x
                dy = self.player1.y - enemy.y
                distance = math.sqrt(dx*dx + dy*dy)
                
                if distance < 300:  # 如果玩家在300像素范围内
                    if abs(dx) > abs(dy):
                        enemy.direction = "right" if dx > 0 else "left"
                    else:
                        enemy.direction = "down" if dy > 0 else "up"
            
            old_x, old_y = enemy.x, enemy.y
            if enemy.direction == "up":
                enemy.y -= enemy.speed
            elif enemy.direction == "down":
                enemy.y += enemy.speed
            elif enemy.direction == "left":
                enemy.x -= enemy.speed
            elif enemy.direction == "right":
                enemy.x += enemy.speed
            
            # 边界和碰撞检测
            hit_wall = False
            for wall in self.walls:
                if (enemy.x < wall.x + BLOCK_SIZE and
                    enemy.x + TANK_SIZE > wall.x and
                    enemy.y < wall.y + BLOCK_SIZE and
                    enemy.y + TANK_SIZE > wall.y):
                    enemy.x, enemy.y = old_x, old_y
                    hit_wall = True
                    break
            
            for steel in self.steel_blocks:
                if (enemy.x < steel.x + BLOCK_SIZE and
                    enemy.x + TANK_SIZE > steel.x and
                    enemy.y < steel.y + BLOCK_SIZE and
                    enemy.y + TANK_SIZE > steel.y):
                    enemy.x, enemy.y = old_x, old_y
                    hit_wall = True
                    break
            
            for water in self.water_blocks:
                if (enemy.x < water.x + BLOCK_SIZE and
                    enemy.x + TANK_SIZE > water.x and
                    enemy.y < water.y + BLOCK_SIZE and
                    enemy.y + TANK_SIZE > water.y):
                    enemy.x, enemy.y = old_x, old_y
                    hit_wall = True
                    break
            
            if hit_wall or enemy.x < 0 or enemy.x > SCREEN_WIDTH - TANK_SIZE or \
               enemy.y < 0 or enemy.y > SCREEN_HEIGHT - TANK_SIZE:
                directions = ["up", "down", "left", "right"]
                directions.remove(enemy.direction)
                enemy.direction = random.choice(directions)
            
            # 敌人射击
            if random.random() < 0.005:
                current_time = pygame.time.get_ticks()
                enemy.shoot(current_time)
                if self.shoot_sound:
                    self.shoot_sound.play()
        
        # 生成道具
        if current_time - self.last_powerup_time > self.powerup_interval and len(self.powerups) < 2:
            self.last_powerup_time = current_time
            
            # 寻找合适的生成位置
            for _ in range(20):  # 尝试20次寻找合适位置
                x = random.randint(1, (SCREEN_WIDTH // BLOCK_SIZE) - 2) * BLOCK_SIZE
                y = random.randint(1, (SCREEN_HEIGHT // BLOCK_SIZE) - 4) * BLOCK_SIZE
                
                # 检查是否与其他物体重叠
                overlap = False
                for wall in self.walls:
                    if abs(x - wall.x) < BLOCK_SIZE and abs(y - wall.y) < BLOCK_SIZE:
                        overlap = True
                        break
                if overlap:
                    continue
                
                for steel in self.steel_blocks:
                    if abs(x - steel.x) < BLOCK_SIZE and abs(y - steel.y) < BLOCK_SIZE:
                        overlap = True
                        break
                if overlap:
                    continue
                
                for water in self.water_blocks:
                    if abs(x - water.x) < BLOCK_SIZE and abs(y - water.y) < BLOCK_SIZE:
                        overlap = True
                        break
                if overlap:
                    continue
                
                for forest in self.forests:
                    if abs(x - forest.x) < BLOCK_SIZE and abs(y - forest.y) < BLOCK_SIZE:
                        overlap = True
                        break
                if overlap:
                    continue
                
                for enemy in self.enemies:
                    if abs(x - enemy.x) < BLOCK_SIZE*2 and abs(y - enemy.y) < BLOCK_SIZE*2:
                        overlap = True
                        break
                if overlap:
                    continue
                
                # 生成道具
                powerup_type = random.choice(["speed", "shield", "health", "bullet"])
                self.powerups.append(PowerUp(x, y, powerup_type))
                break
        
        # 更新道具
        for powerup in self.powerups[:]:
            powerup.update(current_time)
            if not powerup.active:
                self.powerups.remove(powerup)
        
        # 检测玩家与道具的碰撞
        for powerup in self.powerups[:]:
            if (self.player1.x < powerup.x + BLOCK_SIZE and
                self.player1.x + TANK_SIZE > powerup.x and
                self.player1.y < powerup.y + BLOCK_SIZE and
                self.player1.y + TANK_SIZE > powerup.y):
                
                # 应用道具效果
                if powerup.type == "speed":
                    self.player1.speed = min(5, self.player1.speed + 1)
                elif powerup.type == "shield":
                    self.player1.invincible = True
                    self.player1.invincible_time = current_time
                elif powerup.type == "health":
                    self.player1.health = min(5, self.player1.health + 1)
                elif powerup.type == "bullet":
                    self.player1.shoot_cooldown = max(300, self.player1.shoot_cooldown - 200)
                
                if self.powerup_sound:
                    self.powerup_sound.play()
                
                self.powerups.remove(powerup)
                self.score += 50
        
        # 更新子弹
        all_bullets = self.player1.bullets.copy()
        for enemy in self.enemies:
            all_bullets.extend(enemy.bullets)
        
        for bullet in all_bullets[:]:
            bullet.move()
            
            # 子弹与墙壁碰撞检测
            hit_wall = False
            for wall in self.walls[:]:
                if (bullet.x > wall.x and bullet.x < wall.x + BLOCK_SIZE and
                    bullet.y > wall.y and bullet.y < wall.y + BLOCK_SIZE):
                    hit_wall = True
                    wall.health -= 1
                    if wall.health <= 0:
                        self.walls.remove(wall)
                        # 添加爆炸效果
                        self.explosions.append((wall.x + BLOCK_SIZE//2, wall.y + BLOCK_SIZE//2, 20))
                        if self.explosion_sound:
                            self.explosion_sound.play()
                    # 移除子弹
                    if bullet in self.player1.bullets:
                        self.player1.bullets.remove(bullet)
                    else:
                        for enemy in self.enemies:
                            if bullet in enemy.bullets:
                                enemy.bullets.remove(bullet)
                                break
                    break
            
            if hit_wall:
                continue
            
            # 子弹与钢铁碰撞检测
            for steel in self.steel_blocks[:]:
                if (bullet.x > steel.x and bullet.x < steel.x + BLOCK_SIZE and
                    bullet.y > steel.y and bullet.y < steel.y + BLOCK_SIZE):
                    hit_wall = True
                    # 移除子弹
                    if bullet in self.player1.bullets:
                        self.player1.bullets.remove(bullet)
                    else:
                        for enemy in self.enemies:
                            if bullet in enemy.bullets:
                                enemy.bullets.remove(bullet)
                                break
                    break
            
            if hit_wall:
                continue
            
            # 子弹与基地碰撞检测
            if (bullet.x > self.base.rect.x and bullet.x < self.base.rect.x + self.base.rect.width and
                bullet.y > self.base.rect.y and bullet.y < self.base.rect.y + self.base.rect.height):
                if bullet in self.player1.bullets:
                    self.player1.bullets.remove(bullet)
                else:
                    for enemy in self.enemies:
                        if bullet in enemy.bullets:
                            enemy.bullets.remove(bullet)
                            break
                self.base.destroyed = True
                self.game_over = True
                self.winner = "敌人"
                self.save_high_score()
                self.log_game_result()
                if self.game_over_sound:
                    self.game_over_sound.play()
                continue
            
            # 子弹与坦克碰撞检测
            if (bullet.x > self.player1.x and bullet.x < self.player1.x + TANK_SIZE and
                bullet.y > self.player1.y and bullet.y < self.player1.y + TANK_SIZE and
                bullet not in self.player1.bullets and not self.player1.invincible):
                # 玩家被击中
                self.player1.health -= 1
                if bullet in self.player1.bullets:
                    self.player1.bullets.remove(bullet)
                else:
                    for enemy in self.enemies:
                        if bullet in enemy.bullets:
                            enemy.bullets.remove(bullet)
                            break
                
                if self.player1.health <= 0:
                    self.game_over = True
                    self.winner = "敌人"
                    self.save_high_score()
                    self.log_game_result()
                    if self.game_over_sound:
                        self.game_over_sound.play()
                else:
                    self.player1.invincible = True
                    self.player1.invincible_time = current_time
                    if self.explosion_sound:
                        self.explosion_sound.play()
                continue
            
            for enemy in self.enemies[:]:
                if (bullet.x > enemy.x and bullet.x < enemy.x + TANK_SIZE and
                    bullet.y > enemy.y and bullet.y < enemy.y + TANK_SIZE and
                    bullet in self.player1.bullets):
                    # 敌人被击中
                    enemy.health -= 1
                    self.player1.bullets.remove(bullet)
                    
                    if enemy.health <= 0:
                        self.enemies.remove(enemy)
                        self.explosions.append((enemy.x + TANK_SIZE//2, enemy.y + TANK_SIZE//2, 30))
                        self.score += 100
                        if self.explosion_sound:
                            self.explosion_sound.play()
                    break
            
            # 移除超出屏幕的子弹
            if (bullet.x < 0 or bullet.x > SCREEN_WIDTH or
                bullet.y < 0 or bullet.y > SCREEN_HEIGHT):
                if bullet in self.player1.bullets:
                    self.player1.bullets.remove(bullet)
                else:
                    for enemy in self.enemies:
                        if bullet in enemy.bullets:
                            enemy.bullets.remove(bullet)
                            break
        
        # 检查游戏胜利条件
        if not self.enemies and not self.game_over:
            self.game_over = True
            self.winner = "玩家"
            self.save_high_score()
            self.log_game_result()
            if self.game_over_sound:
                self.game_over_sound.play()
        
        # 更新爆炸效果
        for i, (x, y, size) in enumerate(self.explosions[:]):
            self.explosions[i] = (x, y, size - 1)
            if size <= 0:
                self.explosions.pop(i)
    
    def draw(self):
        self.screen.fill(BLACK)
        
        # 绘制水域（先绘制以便其他元素可以覆盖）
        for water in self.water_blocks:
            water.draw(self.screen)
        
        # 绘制森林（在水域之上，但在其他元素之下）
        for forest in self.forests:
            forest.draw(self.screen)
        
        # 绘制墙壁
        for wall in self.walls:
            wall.draw(self.screen)
        
        # 绘制钢铁块
        for steel in self.steel_blocks:
            steel.draw(self.screen)
        
        # 绘制基地
        self.base.draw(self.screen)
        
        # 绘制道具
        for powerup in self.powerups:
            powerup.draw(self.screen)
        
        # 绘制玩家坦克
        self.player1.draw(self.screen)
        
        # 绘制敌人坦克
        for enemy in self.enemies:
            enemy.draw(self.screen)
        
        # 绘制子弹
        for bullet in self.player1.bullets:
            bullet.draw(self.screen)
        for enemy in self.enemies:
            for bullet in enemy.bullets:
                bullet.draw(self.screen)
        
        # 绘制爆炸效果
        for x, y, size in self.explosions:
            pygame.draw.circle(self.screen, YELLOW, (x, y), size, 2)
            pygame.draw.circle(self.screen, (255, 165, 0), (x, y), size//2)
        
        # 绘制游戏信息
        info_text = font.render(f"关卡: {self.level}  分数: {self.score}  剩余敌人: {len(self.enemies)}", True, WHITE)
        self.screen.blit(info_text, (10, 10))
        
        # 显示玩家状态
        status_text = font.render(f"生命值: {self.player1.health}", True, WHITE)
        self.screen.blit(status_text, (10, 40))
        
        # 显示最高分
        high_score_text = font.render(f"最高分: {self.high_score}", True, WHITE)
        self.screen.blit(high_score_text, (10, 70))
        
        # 显示游戏时长
        minutes, seconds = divmod(self.game_duration, 60)
        time_text = font.render(f"游戏时长: {minutes:02d}:{seconds:02d}", True, WHITE)
        self.screen.blit(time_text, (10, 100))
        
        if self.player1.invincible:
            invinc_time = max(0, (self.player1.invincible_duration - (pygame.time.get_ticks() - self.player1.invincible_time)) // 1000)
            shield_text = font.render(f"护盾: {invinc_time}秒", True, (0, 191, 255))
            self.screen.blit(shield_text, (10, 130))
        
        # 绘制自动模式按钮
        self.auto_button.draw(self.screen)
        
        # 游戏结束画面
        if self.game_over:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.set_alpha(180)
            overlay.fill(BLACK)
            self.screen.blit(overlay, (0, 0))
            
            result_text = font.render(f"{self.winner}胜利!", True, WHITE)
            score_text = font.render(f"最终得分: {self.score}", True, WHITE)
            high_score_display = font.render(f"最高分: {self.high_score}", True, WHITE)
            
            if self.winner == "玩家":
                restart_text = font.render("按R键重新开始  按N键进入下一关", True, WHITE)
            else:
                restart_text = font.render("按R键重新开始", True, WHITE)
            
            text_rect = result_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 70))
            score_rect = score_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 20))
            high_rect = high_score_display.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 30))
            restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 80))
            
            self.screen.blit(result_text, text_rect)
            self.screen.blit(score_text, score_rect)
            self.screen.blit(high_score_display, high_rect)
            self.screen.blit(restart_text, restart_rect)
        
        pygame.display.flip()
    
    def run(self):
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(60)

if __name__ == "__main__":
    game = Game()
    game.run()
    pygame.quit()
    sys.exit()