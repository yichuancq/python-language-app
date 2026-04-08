import pygame
import sys
import random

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

class Tank:
    def __init__(self, x, y, color, controls):
        self.x = x
        self.y = y
        self.color = color
        self.direction = "up"
        self.speed = 3
        self.controls = controls
        self.bullets = []
        self.last_shot = 0
        self.shoot_cooldown = 500  # 射击冷却时间(毫秒)
        
    def move(self, keys, walls):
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
            
        # 碰撞检测
        for wall in walls:
            if (self.x < wall.x + BLOCK_SIZE and
                self.x + TANK_SIZE > wall.x and
                self.y < wall.y + BLOCK_SIZE and
                self.y + TANK_SIZE > wall.y):
                self.x, self.y = old_x, old_y
                break
                
    def shoot(self, current_time):
        if current_time - self.last_shot > self.shoot_cooldown:
            bullet_x = self.x + TANK_SIZE // 2 - 5
            bullet_y = self.y + TANK_SIZE // 2 - 5
            
            self.bullets.append(Bullet(bullet_x, bullet_y, self.direction))
            self.last_shot = current_time
    
    def draw(self, screen):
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
    def __init__(self, x, y, type="brick"):
        self.x = x
        self.y = y
        self.type = type  # "brick" 或 "steel"
        self.color = RED if type == "brick" else GRAY
        
    def draw(self, screen):
        pygame.draw.rect(screen, self.color, 
                        (self.x, self.y, BLOCK_SIZE, BLOCK_SIZE))
        
        # 添加纹理
        if self.type == "brick":
            for i in range(2):
                for j in range(2):
                    pygame.draw.rect(screen, BLACK, 
                                    (self.x + i*18 + 2, self.y + j*18 + 2, 14, 14), 1)
        else:  # steel
            pygame.draw.rect(screen, BLACK, 
                            (self.x + 5, self.y + 5, BLOCK_SIZE - 10, BLOCK_SIZE - 10), 2)
            pygame.draw.rect(screen, BLACK, 
                            (self.x + 15, self.y + 15, BLOCK_SIZE - 30, BLOCK_SIZE - 30), 1)

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("90坦克游戏")
        
        self.clock = pygame.time.Clock()
        self.running = True
        self.game_over = False
        self.walls = []
        self.explosions = []
        
        # 创建玩家坦克
        self.player1 = Tank(100, 100, BLUE, {
            "up": pygame.K_w,
            "down": pygame.K_s,
            "left": pygame.K_a,
            "right": pygame.K_d,
            "shoot": pygame.K_SPACE
        })
        
        # 创建敌人坦克
        self.enemies = []
        for i in range(3):
            enemy_x = random.randint(500, 700)
            enemy_y = random.randint(100, 500)
            self.enemies.append(Tank(enemy_x, enemy_y, RED, {
                "up": pygame.K_UP,
                "down": pygame.K_DOWN,
                "left": pygame.K_LEFT,
                "right": pygame.K_RIGHT,
                "shoot": pygame.K_RCTRL
            }))
        
        # 创建地图
        self.create_map()
        
    def create_map(self):
        # 清空墙壁
        self.walls = []
        
        # 地图边界
        for x in range(0, SCREEN_WIDTH, BLOCK_SIZE):
            self.walls.append(Wall(x, 0, "steel"))
            self.walls.append(Wall(x, SCREEN_HEIGHT - BLOCK_SIZE, "steel"))
        for y in range(0, SCREEN_HEIGHT, BLOCK_SIZE):
            self.walls.append(Wall(0, y, "steel"))
            self.walls.append(Wall(SCREEN_WIDTH - BLOCK_SIZE, y, "steel"))
        
        # 添加随机墙壁
        for _ in range(30):
            x = random.randint(1, (SCREEN_WIDTH // BLOCK_SIZE) - 2) * BLOCK_SIZE
            y = random.randint(1, (SCREEN_HEIGHT // BLOCK_SIZE) - 2) * BLOCK_SIZE
            
            # 确保不与玩家或敌人重叠
            too_close = False
            if (abs(x - self.player1.x) < BLOCK_SIZE*2 and 
                abs(y - self.player1.y) < BLOCK_SIZE*2):
                too_close = True
            for enemy in self.enemies:
                if (abs(x - enemy.x) < BLOCK_SIZE*2 and 
                    abs(y - enemy.y) < BLOCK_SIZE*2):
                    too_close = True
            
            if not too_close:
                wall_type = "brick" if random.random() > 0.3 else "steel"
                self.walls.append(Wall(x, y, wall_type))
        
        # 添加基地
        base_x = SCREEN_WIDTH // 2 - BLOCK_SIZE
        base_y = SCREEN_HEIGHT - BLOCK_SIZE*3
        self.walls.append(Wall(base_x, base_y, "steel"))
        self.walls.append(Wall(base_x + BLOCK_SIZE, base_y, "steel"))
        self.walls.append(Wall(base_x, base_y + BLOCK_SIZE, "steel"))
        self.walls.append(Wall(base_x + BLOCK_SIZE, base_y + BLOCK_SIZE, "steel"))
        
        # 添加基地标志
        self.base_rect = pygame.Rect(base_x + BLOCK_SIZE//4, base_y + BLOCK_SIZE//4, 
                                    BLOCK_SIZE//2, BLOCK_SIZE//2)
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_r and self.game_over:
                    self.__init__()  # 重新开始游戏
    
    def update(self):
        if self.game_over:
            return
            
        keys = pygame.key.get_pressed()
        
        # 更新玩家坦克
        self.player1.move(keys, self.walls)
        
        # 玩家射击
        if keys[self.player1.controls["shoot"]]:
            current_time = pygame.time.get_ticks()
            self.player1.shoot(current_time)
        
        # 更新敌人坦克
        for enemy in self.enemies:
            # 简单AI：随机移动和射击
            if random.random() < 0.02:
                directions = ["up", "down", "left", "right"]
                enemy.direction = random.choice(directions)
            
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
            
            if hit_wall or enemy.x < 0 or enemy.x > SCREEN_WIDTH - TANK_SIZE or \
               enemy.y < 0 or enemy.y > SCREEN_HEIGHT - TANK_SIZE:
                directions = ["up", "down", "left", "right"]
                directions.remove(enemy.direction)
                enemy.direction = random.choice(directions)
            
            # 敌人射击
            if random.random() < 0.01:
                current_time = pygame.time.get_ticks()
                enemy.shoot(current_time)
        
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
                    if wall.type == "brick":
                        self.walls.remove(wall)
                        # 添加爆炸效果
                        self.explosions.append((wall.x + BLOCK_SIZE//2, wall.y + BLOCK_SIZE//2, 20))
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
            if (bullet.x > self.base_rect.x and bullet.x < self.base_rect.x + self.base_rect.width and
                bullet.y > self.base_rect.y and bullet.y < self.base_rect.y + self.base_rect.height):
                if bullet in self.player1.bullets:
                    self.player1.bullets.remove(bullet)
                else:
                    for enemy in self.enemies:
                        if bullet in enemy.bullets:
                            enemy.bullets.remove(bullet)
                            break
                self.game_over = True
                self.winner = "敌人"
                continue
            
            # 子弹与坦克碰撞检测
            if (bullet.x > self.player1.x and bullet.x < self.player1.x + TANK_SIZE and
                bullet.y > self.player1.y and bullet.y < self.player1.y + TANK_SIZE and
                bullet not in self.player1.bullets):
                # 玩家被击中
                if bullet in self.player1.bullets:
                    self.player1.bullets.remove(bullet)
                else:
                    for enemy in self.enemies:
                        if bullet in enemy.bullets:
                            enemy.bullets.remove(bullet)
                            break
                self.game_over = True
                self.winner = "敌人"
                continue
            
            for enemy in self.enemies[:]:
                if (bullet.x > enemy.x and bullet.x < enemy.x + TANK_SIZE and
                    bullet.y > enemy.y and bullet.y < enemy.y + TANK_SIZE and
                    bullet in self.player1.bullets):
                    # 敌人被击中
                    self.player1.bullets.remove(bullet)
                    self.enemies.remove(enemy)
                    self.explosions.append((enemy.x + TANK_SIZE//2, enemy.y + TANK_SIZE//2, 30))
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
        if not self.enemies:
            self.game_over = True
            self.winner = "玩家"
        
        # 更新爆炸效果
        for i, (x, y, size) in enumerate(self.explosions[:]):
            self.explosions[i] = (x, y, size - 1)
            if size <= 0:
                self.explosions.pop(i)
    
    def draw(self):
        self.screen.fill(BLACK)
        
        # 绘制墙壁
        for wall in self.walls:
            wall.draw(self.screen)
        
        # 绘制基地
        pygame.draw.rect(self.screen, GREEN, self.base_rect)
        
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
        
        # 绘制游戏信息
        info_text = font.render(f"敌人剩余: {len(self.enemies)}", True, WHITE)
        self.screen.blit(info_text, (10, 10))
        
        # 游戏结束画面
        if self.game_over:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.set_alpha(180)
            overlay.fill(BLACK)
            self.screen.blit(overlay, (0, 0))
            
            result_text = font.render(f"{self.winner}胜利!", True, WHITE)
            restart_text = font.render("按R键重新开始", True, WHITE)
            
            text_rect = result_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 30))
            restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 30))
            
            self.screen.blit(result_text, text_rect)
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
    sys.exit()    