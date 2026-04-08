import pygame
import math
from constants import *
from effects import Explosion

class Projectile:
    def __init__(self, x, y, direction, is_player=False, speed=5, damage=1):
        self.x = x
        self.y = y
        self.direction = direction  # 直接设置方向，不使用set_direction方法
        self.is_player = is_player  # 标记炮弹是玩家还是敌方发射的
        self.speed = speed
        self.damage = damage
        self.size = 4  # 炮弹大小
        self.active = True  # 是否有效
        
    @property
    def rect(self):
        return pygame.Rect(
            int(self.x - self.size / 2),
            int(self.y - self.size / 2),
            self.size,
            self.size
        )
    
    def move(self):
        # 根据方向移动炮弹
        if self.direction == 0:   # 上
            self.y -= self.speed
        elif self.direction == 1: # 右
            self.x += self.speed
        elif self.direction == 2: # 下
            self.y += self.speed
        else:                     # 左
            self.x -= self.speed
        
        # 边界检查
        if (self.x < 0 or self.x > SCREEN_WIDTH or
            self.y < 0 or self.y > SCREEN_HEIGHT):
            self.active = False
    
    def check_collision(self, level_map):
        # 计算炮弹所在的格子
        grid_x = int(self.x // TILE_SIZE)
        grid_y = int(self.y // TILE_SIZE)
        
        # 检查是否在地图范围内
        if grid_x < 0 or grid_x >= MAP_COLS or grid_y < 0 or grid_y >= MAP_ROWS:
            return False
        
        # 检查与障碍物的碰撞
        tile = level_map[grid_y][grid_x]
        
        # 不同障碍物的处理
        if tile == BRICK:
            # 仅我方弹药可以摧毁砖块；敌方弹药命中砖块但不破坏
            if self.is_player:
                level_map[grid_y][grid_x] = EMPTY
            return True
        elif tile == STEEL or tile == BASE:
            # 无法摧毁钢铁和基地
            return True
        elif tile == WATER or tile == GRASS:
            # 炮弹可以穿过水和草地
            return False
        
        return False
    
    def check_collision_with_tank(self, tank):
        # 检查炮弹与坦克的碰撞
        # 如果是敌方坦克发射的炮弹，不会伤害其他敌方坦克
        if not self.is_player and not tank.is_player:
            return False
        # 玩家的炮弹不会伤害自己（可选）
        if self.is_player and tank.is_player:
            return False
        return self.rect.colliderect(tank.rect)
    
    def draw(self, surface):
        pygame.draw.circle(surface, COLOR_BULLET, (int(self.x), int(self.y)), self.size)
        # 炮弹光晕效果
        pygame.draw.circle(surface, (255, 200, 0), (int(self.x), int(self.y)), self.size + 2, 1)

class Missile(Projectile):
    def __init__(self, x, y, target=None, target_pos=None, speed=3, is_player=True):
        super().__init__(x, y, 0, is_player, speed)
        self.target = target  # 目标坦克
        self.target_pos = target_pos  # 目标坐标点
        self.turn_rate = 0.1  # 转向速率（降低以减少圆圈飞行）
        self.smoke_trail = []  # 导弹尾迹效果
        self.max_smoke = 10  # 最大尾迹长度
        self.smoke_timer = 0  # 尾迹生成计时器
        self.angle = 0  # 导弹当前角度
        self.dx = 0  # 导弹x方向速度
        self.dy = 0  # 导弹y方向速度
        self.spawn_time = pygame.time.get_ticks()  # 记录导弹生成时间
        self.max_lifetime = 3000  # 最大生命周期（毫秒）
        
    def move(self, level_map, explosions, projectiles):
        # 检查是否超过最大生命周期
        current_time = pygame.time.get_ticks()
        if current_time - self.spawn_time > self.max_lifetime:
            # 3秒后自动爆炸
            explosion = Explosion(self.x, self.y)
            explosions.append(explosion)
            self.active = False
            return
            
        # 更新尾迹效果
        self.smoke_timer += 1
        if self.smoke_timer % 2 == 0:  # 每2帧添加一个尾迹点
            self.smoke_trail.append((self.x, self.y))
            if len(self.smoke_trail) > self.max_smoke:
                self.smoke_trail.pop(0)
        
        # 智能跟踪目标
        has_target = False
        target_x = 0
        target_y = 0
        distance = 0
        
        # 优先跟踪坦克目标
        if self.target and hasattr(self.target, 'is_player') and self.target.is_player == (not self.is_player):
            target_x = self.target.x
            target_y = self.target.y
            has_target = True
            # 计算到目标的距离
            dx = target_x - self.x
            dy = target_y - self.y
            distance = math.sqrt(dx * dx + dy * dy)
            
            # 检查是否到达目标坦克附近
            if distance < 10:  # 到达目标区域
                # 创建爆炸效果
                explosion = Explosion(self.x, self.y)
                explosions.append(explosion)
                self.active = False
                return
        # 否则跟踪坐标点
        elif self.target_pos:
            target_x = self.target_pos[0]
            target_y = self.target_pos[1]
            has_target = True
            # 计算到目标的距离
            dx = target_x - self.x
            dy = target_y - self.y
            distance = math.sqrt(dx * dx + dy * dy)
            # 检查是否到达坐标点附近
            if distance < 10:  # 到达目标区域
                # 创建爆炸效果
                explosion = Explosion(self.x, self.y)
                explosions.append(explosion)
                self.active = False
                return
        
        if has_target:
            # 集束炸弹效果：当距离目标1/3时分散
            if distance > 30:  # 确保距离足够远
                # 计算初始距离（首次跟踪时记录）
                if not hasattr(self, 'initial_distance'):
                    self.initial_distance = distance
                
                # 当距离小于初始距离的1/3时，分散成3个子导弹
                if distance < self.initial_distance / 3:
                    self._disperse_into_submissiles(projectiles)
                    self.active = False
                    return
            
            # 归一化目标方向
            target_dir_x = dx / distance
            target_dir_y = dy / distance
            
            # 计算当前方向
            current_dir_x = math.cos(self.angle)
            current_dir_y = math.sin(self.angle)
            
            # 平滑转向
            self.angle += self.turn_rate * math.atan2(
                target_dir_y * current_dir_x - target_dir_x * current_dir_y,
                target_dir_x * current_dir_x + target_dir_y * current_dir_y
            )
            
            # 更新速度向量
            self.dx = math.cos(self.angle) * self.speed
            self.dy = math.sin(self.angle) * self.speed
        
        # 障碍物检测和绕开
        # 检查前方是否有障碍物
        look_ahead_distance = 15  # 检测距离
        future_x = self.x + self.dx * look_ahead_distance
        future_y = self.y + self.dy * look_ahead_distance
        
        if self._check_obstacle_at(future_x, future_y, level_map):
            # 尝试转向避障
            self._avoid_obstacle(level_map)
        
        # 根据速度向量移动导弹
        self.x += self.dx
        self.y += self.dy
        
        # 边界检查
        if (self.x < 0 or self.x > SCREEN_WIDTH or
            self.y < 0 or self.y > SCREEN_HEIGHT):
            # 创建爆炸效果
            explosion = Explosion(self.x, self.y)
            explosions.append(explosion)
            self.active = False
    
    def _disperse_into_submissiles(self, projectiles):
        """分散成3个子导弹"""
        # 创建3个子导弹，方向分别为当前方向、左右偏移一定角度
        dispersion_angles = [-math.pi/6, 0, math.pi/6]  # 左右各30度
        
        for angle_offset in dispersion_angles:
            # 计算子导弹的初始角度
            sub_angle = self.angle + angle_offset
            
            # 创建子导弹
            sub_missile = Missile(
                x=self.x,
                y=self.y,
                target=self.target,
                target_pos=self.target_pos,
                speed=self.speed * 1.2,  # 子导弹速度更快
                is_player=self.is_player
            )
            
            # 设置子导弹的角度和速度向量
            sub_missile.angle = sub_angle
            sub_missile.dx = math.cos(sub_angle) * sub_missile.speed
            sub_missile.dy = math.sin(sub_angle) * sub_missile.speed
            
            # 添加到炮弹列表
            projectiles.append(sub_missile)
    
    def _check_obstacle_at(self, x, y, level_map):
        """检查指定位置是否有障碍物"""
        grid_x = int(x // TILE_SIZE)
        grid_y = int(y // TILE_SIZE)
        
        # 检查是否在地图范围内
        if grid_x < 0 or grid_x >= MAP_COLS or grid_y < 0 or grid_y >= MAP_ROWS:
            return False
        
        # 检查是否有障碍物
        tile = level_map[grid_y][grid_x]
        return tile in [BRICK, STEEL, BASE]
    
    def _avoid_obstacle(self, level_map):
        """尝试避开障碍物"""
        # 尝试左右转向
        turn_angles = [math.pi/4, -math.pi/4, math.pi/2, -math.pi/2]
        
        best_angle = self.angle
        best_score = -float('inf')
        
        for turn_angle in turn_angles:
            test_angle = self.angle + turn_angle
            test_dx = math.cos(test_angle) * self.speed
            test_dy = math.sin(test_angle) * self.speed
            
            # 计算测试方向上的障碍物距离
            obstacle_distance = 0
            max_distance = 30
            
            for i in range(1, max_distance):
                test_x = self.x + test_dx * i
                test_y = self.y + test_dy * i
                
                if self._check_obstacle_at(test_x, test_y, level_map):
                    obstacle_distance = i
                    break
            
            # 评估方向好坏
            score = obstacle_distance
            
            if score > best_score:
                best_score = score
                best_angle = test_angle
        
        # 应用最佳转向角度
        self.angle = best_angle
        self.dx = math.cos(self.angle) * self.speed
        self.dy = math.sin(self.angle) * self.speed
        
    def draw(self, surface):
        # 绘制尾迹效果
        for i, (sx, sy) in enumerate(self.smoke_trail):
            opacity = int(255 * (i + 1) / len(self.smoke_trail))
            size = int(self.size * (i + 1) / len(self.smoke_trail))
            pygame.draw.circle(
                surface,
                (100, 100, 100, opacity),
                (int(sx), int(sy)),
                size
            )
        
        # 绘制导弹主体
        pygame.draw.circle(surface, (255, 50, 50), (int(self.x), int(self.y)), self.size)
        # 绘制导弹引导头
        pygame.draw.circle(surface, (255, 255, 0), (int(self.x), int(self.y)), self.size // 2)
