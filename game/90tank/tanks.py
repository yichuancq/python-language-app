import pygame
import random
import math
from collections import deque
from constants import *
from projectiles import Projectile, Missile


# --------- 碰撞检测辅助函数 ----------
def check_collision_with_obstacles(rect, level_map):
    """
    使用坦克包围盒与地图格子的重叠来检测碰撞。
    解决边缘已经接触障碍物但采样点未命中的穿模问题。
    """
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

# --------- 坦克类 ----------
class Tank:
    def __init__(self, x, y, speed=2, is_player=True, number=None):
        # 像素坐标
        self.x = x
        self.y = y
        self.speed = speed
        # 初始朝向：上(0), 右(1), 下(2), 左(3)
        self.direction = 0  # 直接初始化direction属性
        # 坦克尺寸（略小于一个格子）
        self.size = TILE_SIZE - 4
        self.is_player = is_player  # 区分玩家和敌方坦克
        self.color = COLOR_TANK_PLAYER if is_player else COLOR_TANK_ENEMY
        self.last_shot = pygame.time.get_ticks()  # 上次射击时间
        self.shot_cooldown = 500  # 射击冷却时间（毫秒）
        self.number = number  # 敌方坦克编号
        
        # 方向切换冷却时间（帧数） - 必须在set_direction之前初始化
        self.direction_change_cooldown = 60  # 2-3秒（60-90帧），这里设置为2秒
        self.direction_change_timer = 0  # 方向切换计时器
        
        # 装甲效果属性
        if self.is_player:
            self.armor_thickness = 3  # 装甲厚度
            self.armor_base_color = (0, 255, 255)  # 装甲基础颜色
            self.armor_pulse_speed = 0.02  # 装甲脉冲速度
            self.armor_alpha = 128  # 装甲透明度（0-255）
            self.armor_pulse_direction = 1  # 装甲脉冲方向（1=变亮，-1=变暗）
            
            self.is_moving = False  # 坦克是否正在移动的标志
            
        # 自动移动属性
        self.auto_mode = True  # 玩家坦克默认开启自动模式
        self.auto_move_timer = 0  # 自动移动计时器
        self.auto_move_interval = random.randint(20, 50)  # 随机改变方向的间隔（帧数）
        
        # 路径记忆功能
        self.position_memory = {}  # 记录访问过的位置和次数，键为(x//TILE_SIZE, y//TILE_SIZE)
        self.dead_ends = set()  # 记录死胡同位置
        self.current_position = (self.x // TILE_SIZE, self.y // TILE_SIZE)  # 当前格子位置
        self.stay_timer = 0  # 同一位置停留计时器
        self.max_stay_time = random.randint(50, 100)  # 最大停留时间（帧数）
        self.last_moved_direction = None  # 上一次成功移动的方向
        self.stuck_frames = 0  # 连续未移动帧计数（用于反卡住）
        # 记忆走不通的方向：键为 (grid_pos, direction)，值为失效帧编号
        self.failed_paths = {}
        self.failed_path_ttl = 180
        self.ai_frame = 0
        
        # 地面印记（履带痕迹）相关：只保留尾部近距离短痕迹
        self.track_marks = []  # [(x, y, created_at_ms), ...]
        self.last_track_time = 0
        self.track_interval_ms = 50
        self.track_lifetime_ms = 280
        self.max_track_distance = 10  # 约 1 cm 的屏幕显示距离
        
    def set_direction(self, new_direction):
        # 只有在冷却时间结束且方向不同时才允许切换方向
        if self.direction_change_timer <= 0 and new_direction != self.direction:
            self.direction = new_direction
            self.direction_change_timer = self.direction_change_cooldown
            return True
        return False
        
    def shoot(self):
        # 检查冷却时间
        current_time = pygame.time.get_ticks()
        if current_time - self.last_shot < self.shot_cooldown:
            return None
        
        # 更新射击时间
        self.last_shot = current_time
        
        # 计算炮弹起始位置（炮管末端）
        cx, cy = int(self.x), int(self.y)
        gun_length = self.size // 2
        
        if self.direction == 0:   # 上
            bullet_x, bullet_y = cx, cy - gun_length
        elif self.direction == 1: # 右
            bullet_x, bullet_y = cx + gun_length, cy
        elif self.direction == 2: # 下
            bullet_x, bullet_y = cx, cy + gun_length
        else:                     # 左
            bullet_x, bullet_y = cx - gun_length, cy
        
        # 创建炮弹
        return Projectile(bullet_x, bullet_y, self.direction, self.is_player)
    
    def shoot_missile(self, target=None, target_pos=None):
        """
        发射智能跟踪导弹
        """
        # 导弹没有冷却时间限制，允许连续发射
        current_time = pygame.time.get_ticks()
        
        # 导弹从炮管末端发射
        cx, cy = int(self.x), int(self.y)
        gun_length = self.size // 2
        
        if self.direction == 0:   # 上
            missile_x, missile_y = cx, cy - gun_length
            initial_angle = -math.pi / 2  # 向上（角度为-90度）
        elif self.direction == 1: # 右
            missile_x, missile_y = cx + gun_length, cy
            initial_angle = 0  # 向右（角度为0度）
        elif self.direction == 2: # 下
            missile_x, missile_y = cx, cy + gun_length
            initial_angle = math.pi / 2  # 向下（角度为90度）
        else:                     # 左
            missile_x, missile_y = cx - gun_length, cy
            initial_angle = math.pi  # 向左（角度为180度）
        
        # 如果有目标坐标，计算初始角度朝向该坐标
        if target_pos:
            dx = target_pos[0] - missile_x
            dy = target_pos[1] - missile_y
            if dx != 0 or dy != 0:
                initial_angle = math.atan2(dy, dx)
        
        # 创建智能跟踪导弹
        missile = Missile(missile_x, missile_y, target=target, target_pos=target_pos, speed=3, is_player=self.is_player)
        missile.angle = initial_angle
        missile.dx = math.cos(initial_angle) * missile.speed
        missile.dy = math.sin(initial_angle) * missile.speed
        return missile
    
    @property
    def rect(self):
        return pygame.Rect(
            int(self.x - self.size / 2),
            int(self.y - self.size / 2),
            self.size,
            self.size
        )

    def move(self, dx, dy, other_tanks=None, level_map=None):
        # 保存当前位置
        old_x, old_y = self.x, self.y
        current_position = (self.x // TILE_SIZE, self.y // TILE_SIZE)
        
        # 尝试移动
        self.x += dx * self.speed
        self.y += dy * self.speed
        
        # 边界限制
        self.x = max(self.size / 2, min(SCREEN_WIDTH - self.size / 2, self.x))
        self.y = max(self.size / 2, min(SCREEN_HEIGHT - self.size / 2, self.y))
        
        # 检查与障碍物的碰撞
        collision = check_collision_with_obstacles(self.rect, level_map)
        
        # 检查与其他坦克的碰撞
        if other_tanks and not collision:
            for tank in other_tanks:
                if tank != self and self.rect.colliderect(tank.rect):
                    collision = True
                    break
        
        if collision:
            # 碰撞到障碍物或其他坦克，恢复原来的位置
            self.x, self.y = old_x, old_y
            self.stuck_frames += 1
            self._mark_failed_direction(current_position, self.direction)
            
            # 死胡同检测：记录当前方向为不可行
            if hasattr(self, 'blocked_directions'):
                self.blocked_directions.add(self.direction)
            else:
                self.blocked_directions = set()
                self.blocked_directions.add(self.direction)
            
            # 检查当前位置是否有多个方向被阻挡
            # 检查四个方向的可行性
            blocked_count = 0
            for direction in [0, 1, 2, 3]:
                # 保存当前方向
                original_dir = self.direction
                self.direction = direction
                
                # 计算目标位置
                test_dx, test_dy = 0, 0
                if direction == 0:
                    test_dy = -1
                elif direction == 1:
                    test_dx = 1
                elif direction == 2:
                    test_dy = 1
                elif direction == 3:
                    test_dx = -1
                
                # 尝试移动
                self.x += test_dx * self.speed
                self.y += test_dy * self.speed
                
                # 检查碰撞
                test_collision = check_collision_with_obstacles(self.rect, level_map)
                
                # 恢复位置
                self.x, self.y = old_x, old_y
                
                if test_collision:
                    blocked_count += 1
                
                # 恢复方向
                self.set_direction(original_dir)
            
            # 如果3个或4个方向被阻挡，标记为死胡同
            if blocked_count >= 3:
                self.dead_ends.add(current_position)
                # 清空被阻挡方向记录，因为位置已经标记为死胡同
                if hasattr(self, 'blocked_directions'):
                    self.blocked_directions.clear()
        else:
            self.stuck_frames = 0
            # 移动成功，清空当前位置的被阻挡方向记录
            if hasattr(self, 'blocked_directions'):
                self.blocked_directions.clear()
            # 如果当前位置在死胡同列表中，移除它
            if current_position in self.dead_ends:
                self.dead_ends.remove(current_position)
            # 在尾部记录地面印记
            self._add_track_mark()

    def _mark_failed_direction(self, grid_pos, direction):
        """记录某个格子朝某方向尝试失败，用于短期避让重复失败路径。"""
        self.failed_paths[(grid_pos, direction)] = self.ai_frame + self.failed_path_ttl

    def _is_failed_direction(self, grid_pos, direction):
        expire = self.failed_paths.get((grid_pos, direction))
        if expire is None:
            return False
        if expire < self.ai_frame:
            del self.failed_paths[(grid_pos, direction)]
            return False
        return True

    def _cleanup_failed_paths(self):
        expired_keys = [k for k, v in self.failed_paths.items() if v < self.ai_frame]
        for key in expired_keys:
            del self.failed_paths[key]

    def _probe_escape_direction(self, level_map, other_tanks=None, target_x=None, target_y=None):
        """
        卡住后试探周围方向，选择可行且未标记失败的方向。
        若提供目标点，优先向目标方向试探。
        """
        current_cell = (int(self.x // TILE_SIZE), int(self.y // TILE_SIZE))
        candidates = []
        directions_info = [
            (0, 0, -1),  # 上
            (1, 1, 0),   # 右
            (2, 0, 1),   # 下
            (3, -1, 0)   # 左
        ]

        for dir_idx, dx, dy in directions_info:
            if self._is_failed_direction(current_cell, dir_idx):
                continue

            test_x = self.x + dx * self.speed
            test_y = self.y + dy * self.speed
            test_rect = pygame.Rect(
                int(test_x - self.size / 2),
                int(test_y - self.size / 2),
                self.size,
                self.size
            )

            if check_collision_with_obstacles(test_rect, level_map):
                self._mark_failed_direction(current_cell, dir_idx)
                continue

            blocked_by_tank = False
            if other_tanks:
                for tank in other_tanks:
                    if tank != self and test_rect.colliderect(tank.rect):
                        blocked_by_tank = True
                        break
            if blocked_by_tank:
                continue

            score = 0
            next_cell = (current_cell[0] + dx, current_cell[1] + dy)
            score -= self.position_memory.get(next_cell, 0) * 3
            if next_cell in self.dead_ends:
                score -= 50

            if target_x is not None and target_y is not None:
                to_target_x = target_x - self.x
                to_target_y = target_y - self.y
                if (dir_idx == 0 and to_target_y < 0) or (dir_idx == 1 and to_target_x > 0) or \
                   (dir_idx == 2 and to_target_y > 0) or (dir_idx == 3 and to_target_x < 0):
                    score += 30

            candidates.append((score, dir_idx))

        if not candidates:
            return None
        candidates.sort(reverse=True, key=lambda item: item[0])
        return candidates[0][1]

    def handle_keys(self, keys, other_tanks=None, level_map=None):
        dx, dy = 0, 0
        shot_fired = False
        
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            dy = -1
            self.set_direction(0)
        elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
            dy = 1
            self.set_direction(2)
        elif keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx = -1
            self.set_direction(3)
        elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx = 1
            self.set_direction(1)
        
        # 射击键（空格键）
        if keys[pygame.K_SPACE]:
            shot_fired = True
        


        # 更新移动状态
        if dx != 0 or dy != 0:
            self.is_moving = True
            self.move(dx, dy, other_tanks, level_map)
        else:
            self.is_moving = False
            
        return shot_fired

    def is_trapped(self, level_map):
        """检查坦克是否被困（四个方向都被障碍物阻挡）"""
        # 保存当前方向
        original_dir = self.direction
        current_x, current_y = self.x, self.y
        blocked_count = 0
        
        # 检查四个方向的可行性
        for direction in [0, 1, 2, 3]:
            # 设置当前测试方向
            self.direction = direction
            
            # 计算目标位置
            test_dx, test_dy = 0, 0
            if direction == 0:
                test_dy = -1
            elif direction == 1:
                test_dx = 1
            elif direction == 2:
                test_dy = 1
            elif direction == 3:
                test_dx = -1
            
            # 尝试移动
            self.x += test_dx * self.speed
            self.y += test_dy * self.speed
            
            # 检查碰撞
            collision = check_collision_with_obstacles(self.rect, level_map)
            
            # 恢复位置
            self.x, self.y = current_x, current_y
            
            if collision:
                blocked_count += 1
        
        # 恢复方向
        self.direction = original_dir
        
        # 如果四个方向都被阻挡，返回True表示被困
        return blocked_count == 4
    
    def update(self, enemies=None, level_map=None):
        """坦克的自主移动和射击逻辑"""
        self.ai_frame += 1
        self._cleanup_failed_paths()
        # 更新方向切换计时器
        if self.direction_change_timer > 0:
            self.direction_change_timer -= 1
        
        shoot_type = None
        
        if self.is_player:
            # 更新玩家坦克的装甲效果（微闪烁）
            if hasattr(self, 'armor_alpha'):
                # 装甲透明度脉冲效果
                self.armor_alpha += self.armor_pulse_direction * self.armor_pulse_speed * 255
                
                # 当透明度达到边界值时改变脉冲方向
                if self.armor_alpha >= 200:
                    self.armor_alpha = 200
                    self.armor_pulse_direction = -1
                elif self.armor_alpha <= 80:
                    self.armor_alpha = 80
                    self.armor_pulse_direction = 1
            

            
            # 更新当前位置
            new_position = (self.x // TILE_SIZE, self.y // TILE_SIZE)
            if new_position != self.current_position:
                # 更新位置记忆
                self.position_memory[new_position] = self.position_memory.get(new_position, 0) + 1
                self.current_position = new_position
                self.stay_timer = 0  # 位置变化，重置停留计时器
            else:
                # 同一位置停留，增加计时器
                self.stay_timer += 1
                
                # 长时间停留，尝试新方向
                if self.stay_timer >= self.max_stay_time:
                    self.set_direction(random.choice([0, 1, 2, 3]))
                    self.stay_timer = 0
                    self.max_stay_time = random.randint(50, 100)
            
            # 玩家坦克自动移动逻辑
            shot_fired = False
            
            if self.auto_mode and enemies:
                # 优先选择「可直射」的敌人，否则选最近敌人
                nearest_enemy, in_sight = self._find_best_target(enemies, level_map, prefer_los=True)
                if nearest_enemy:
                    dx_enemy = nearest_enemy.x - self.x
                    dy_enemy = nearest_enemy.y - self.y
                    distance = math.sqrt(dx_enemy**2 + dy_enemy**2)
                    enemy_count = len(enemies)
                    nearby_enemies = sum(
                        1 for e in enemies
                        if not e.is_player and (abs(e.x - self.x) + abs(e.y - self.y)) < 300
                    )

                    # 有直射目标时：先转向瞄准，再高概率发射炮弹
                    if in_sight:
                        aim_dir = self._direction_toward(nearest_enemy.x, nearest_enemy.y)
                        # 自动追敌阶段不受转向冷却限制，避免原地转圈
                        self.direction = aim_dir
                        self.direction_change_timer = 0
                        # 直射时大幅提高炮弹概率，确保准确命中
                        shot_chance = 55
                        if distance < 150:
                            shot_chance = 75
                        if distance < 80:
                            shot_chance = 90
                        shoot_type = 'missile' if (random.randint(1, 100) <= 25) else ('bullet' if random.randint(1, 100) <= shot_chance else None)
                    else:
                        # 无直射：使用最短路径逼近目标，降低无效绕路耗时
                        path_enemy, shortest_path = self._find_shortest_enemy_path(enemies, level_map)
                        if path_enemy and shortest_path and len(shortest_path) >= 2:
                            next_cell = shortest_path[1]
                            next_center_x = next_cell[0] * TILE_SIZE + TILE_SIZE // 2
                            next_center_y = next_cell[1] * TILE_SIZE + TILE_SIZE // 2
                            # 路径跟随时强制设置朝向（不使用冷却）
                            self.direction = self._direction_toward(next_center_x, next_center_y)
                            self.direction_change_timer = 0
                            nearest_enemy = path_enemy
                            dx_enemy = nearest_enemy.x - self.x
                            dy_enemy = nearest_enemy.y - self.y
                            distance = math.sqrt(dx_enemy**2 + dy_enemy**2)
                        elif nearest_enemy:
                            # BFS 不可达时回退为直接逼近，避免停滞
                            self.direction = self._direction_toward(nearest_enemy.x, nearest_enemy.y)
                            self.direction_change_timer = 0

                        # 无直射时的导弹/炮弹概率
                        missile_launch_chance = 0
                        if nearby_enemies >= 5:
                            missile_launch_chance = 70
                        elif nearby_enemies >= 4:
                            missile_launch_chance = 55
                        elif nearby_enemies >= 3:
                            missile_launch_chance = 40
                        elif nearby_enemies >= 2:
                            missile_launch_chance = 25
                        elif nearby_enemies == 1:
                            missile_launch_chance = 5
                        if distance < 100:
                            missile_launch_chance = 80
                        elif distance < 150:
                            missile_launch_chance = max(missile_launch_chance, 60)
                        elif distance < 200:
                            missile_launch_chance = max(missile_launch_chance, 40)
                        elif distance < 300:
                            missile_launch_chance = max(missile_launch_chance, 15)
                        if enemy_count >= 3 and distance < 250:
                            missile_launch_chance = max(missile_launch_chance, 35)
                        if nearby_enemies >= 3 and distance < 200:
                            missile_launch_chance = max(missile_launch_chance, 75)
                        if nearby_enemies <= 2 and 150 <= distance < 300 and enemy_count >= 2:
                            missile_launch_chance = max(missile_launch_chance, 20)
                        missile_launch = missile_launch_chance > 0 and random.randint(1, 100) <= missile_launch_chance
                        shot_chance = 15 if distance < 100 else (10 if distance < 200 else 5)
                        shoot_type = None
                        if missile_launch:
                            shoot_type = 'missile'
                        elif random.randint(1, 100) <= shot_chance:
                            shoot_type = 'bullet'

                    # 若本帧要发射炮弹，确保炮口已对准目标（无直射时也可能刚转完向）
                    if shoot_type == 'bullet' and nearest_enemy and self.direction != self._direction_toward(nearest_enemy.x, nearest_enemy.y):
                        self.direction = self._direction_toward(nearest_enemy.x, nearest_enemy.y)
                        self.direction_change_timer = 0

                    dx, dy = 0, 0
                    if self.direction == 0:
                        dy = -1
                    elif self.direction == 1:
                        dx = 1
                    elif self.direction == 2:
                        dy = 1
                    elif self.direction == 3:
                        dx = -1
                    self.move(dx, dy, enemies, level_map)
                    # 如果连续卡住，尝试沿与当前方向垂直的方向脱困
                    if self.stuck_frames >= 8:
                        escape_dir = self._probe_escape_direction(
                            level_map,
                            other_tanks=enemies,
                            target_x=nearest_enemy.x if nearest_enemy else None,
                            target_y=nearest_enemy.y if nearest_enemy else None
                        )
                        if escape_dir is not None:
                            self.direction = escape_dir
                            self.direction_change_timer = 0
                            try_dx, try_dy = 0, 0
                            if self.direction == 0:
                                try_dy = -1
                            elif self.direction == 1:
                                try_dx = 1
                            elif self.direction == 2:
                                try_dy = 1
                            else:
                                try_dx = -1
                            self.move(try_dx, try_dy, enemies, level_map)
                        self.stuck_frames = 0
                    return shoot_type
                else:
                    # 没有敌方坦克时随机移动，但避开死胡同和访问过多的路径
                    self.auto_move_timer += 1
                    if self.auto_move_timer >= self.auto_move_interval:
                        # 筛选可行方向，优先选择前方没有障碍物的方向
                        possible_directions = []
                        blocked_directions = []  # 记录前方有障碍物的方向
                        
                        # 计算四个方向的移动向量
                        directions_info = [
                            (0, 0, -1),  # 上
                            (1, 1, 0),   # 右
                            (2, 0, 1),   # 下
                            (3, -1, 0)   # 左
                        ]
                        
                        for dir_idx, dx, dy in directions_info:
                            # 计算目标位置
                            target_pos = (new_position[0] + dx, new_position[1] + dy)
                            
                            if target_pos not in self.dead_ends:
                                # 检查前方是否有障碍物（检查更近和更远的距离）
                                can_move = True
                                has_long_obstacle = False
                                
                                # 检查当前方向的多个距离点，避免朝墙壁方向前进
                                for distance_factor in [1, 2]:  # 检查1个和2个tile的距离
                                    temp_x = self.x + dx * TILE_SIZE * distance_factor
                                    temp_y = self.y + dy * TILE_SIZE * distance_factor
                                    
                                    # 创建临时坦克实例检查碰撞
                                    temp_rect = pygame.Rect(
                                        int(temp_x - self.size / 2),
                                        int(temp_y - self.size / 2),
                                        self.size,
                                        self.size
                                    )
                                    
                                    if check_collision_with_obstacles(temp_rect, level_map):
                                        if distance_factor == 1:
                                            can_move = False  # 最近的格子有障碍物，不能移动
                                            blocked_directions.append(dir_idx)
                                        else:
                                            has_long_obstacle = True  # 更远的地方有障碍物
                                        break
                                
                                if can_move:
                                    possible_directions.append(dir_idx)
                        
                        # 如果当前方向前方有障碍物，并且可以立即切换方向，优先切换方向
                        if self.direction in blocked_directions and possible_directions:
                            # 优先选择与当前方向垂直的方向
                            perpendicular_directions = {
                                0: [1, 3],  # 上 -> 右、左
                                1: [0, 2],  # 右 -> 上、下
                                2: [1, 3],  # 下 -> 右、左
                                3: [0, 2]   # 左 -> 上、下
                            }
                            
                            # 从可能的方向中筛选出垂直方向
                            perpendicular_options = []
                            for dir_idx in possible_directions:
                                if dir_idx in perpendicular_directions[self.direction]:
                                    perpendicular_options.append(dir_idx)
                            
                            # 如果有垂直方向的选项，优先选择这些方向
                            if perpendicular_options:
                                self.set_direction(random.choice(perpendicular_options))
                            else:
                                self.set_direction(random.choice(possible_directions))
                        elif possible_directions:
                            self.set_direction(random.choice(possible_directions))
                        else:
                            # 所有方向都是死胡同，重置死胡同记录并随机选择
                            self.dead_ends.clear()
                            self.set_direction(random.randint(0, 3))
                        
                        self.auto_move_timer = 0
                        self.auto_move_interval = random.randint(20, 50)
            
            # 根据方向移动
            dx, dy = 0, 0
            if self.direction == 0:   # 上
                dy = -1
            elif self.direction == 1: # 右
                dx = 1
            elif self.direction == 2: # 下
                dy = 1
            elif self.direction == 3: # 左
                dx = -1
            
            # 移动（检查与其他坦克的碰撞）
            self.move(dx, dy, enemies, level_map)
            
            # 返回射击类型和自动超声波状态
            return None
        
        shot_fired = False
        
        # 更新当前位置
        new_position = (self.x // TILE_SIZE, self.y // TILE_SIZE)
        if new_position != self.current_position:
            # 更新位置记忆
            self.position_memory[new_position] = self.position_memory.get(new_position, 0) + 1
            self.current_position = new_position
            self.stay_timer = 0  # 位置变化，重置停留计时器
        else:
            # 同一位置停留，增加计时器
            self.stay_timer += 1
            
            # 长时间停留，尝试新方向
            if self.stay_timer >= self.max_stay_time:
                # 尝试选择前方没有障碍物的方向
                valid_directions = []
                
                # 计算四个方向的移动向量
                directions_info = [
                    (0, 0, -1),  # 上
                    (1, 1, 0),   # 右
                    (2, 0, 1),   # 下
                    (3, -1, 0)   # 左
                ]
                
                for dir_idx, dx, dy in directions_info:
                    # 创建临时位置检查碰撞
                    temp_x = self.x + dx * TILE_SIZE
                    temp_y = self.y + dy * TILE_SIZE
                    
                    # 创建临时坦克实例检查碰撞
                    temp_rect = pygame.Rect(
                        int(temp_x - self.size / 2),
                        int(temp_y - self.size / 2),
                        self.size,
                        self.size
                    )
                    
                    if not check_collision_with_obstacles(temp_rect, level_map):
                        valid_directions.append(dir_idx)
                
                # 如果有可行方向，优先选择
                if valid_directions:
                    self.set_direction(random.choice(valid_directions))
                else:
                    # 否则随机选择任何方向
                    self.set_direction(random.choice([0, 1, 2, 3]))
                
                self.stay_timer = 0
                self.max_stay_time = random.randint(50, 100)
        
        # 智能选择方向，避开死胡同、访问过多的路径和前方障碍物
        possible_directions = []
        
        # 计算四个方向的移动向量
        directions_info = [
            (0, 0, -1),  # 上
            (1, 1, 0),   # 右
            (2, 0, 1),   # 下
            (3, -1, 0)   # 左
        ]
        
        # 筛选可行方向（非死胡同、前方没有障碍物且未被访问过多）
        for dir_idx, dx, dy in directions_info:
            # 计算目标位置
            target_pos = (new_position[0] + dx, new_position[1] + dy)
            
            if target_pos not in self.dead_ends:
                # 检查前方是否有障碍物
                can_move = True
                
                # 创建临时位置检查碰撞
                temp_x = self.x + dx * TILE_SIZE
                temp_y = self.y + dy * TILE_SIZE
                
                # 创建临时坦克实例检查碰撞
                temp_rect = pygame.Rect(
                    int(temp_x - self.size / 2),
                    int(temp_y - self.size / 2),
                    self.size,
                    self.size
                )
                
                if check_collision_with_obstacles(temp_rect, level_map):
                    can_move = False
                
                if can_move:
                    # 计算该方向的访问次数，优先选择访问少的方向
                    visit_count = self.position_memory.get(target_pos, 0)
                    direction_score = -visit_count * 5  # 访问次数多的方向减分
                    possible_directions.append((direction_score, dir_idx))
        
        # 如果没有完全可行的方向，考虑所有方向（包括有障碍物的）
        if not possible_directions:
            for dir_idx, dx, dy in directions_info:
                target_pos = (new_position[0] + dx, new_position[1] + dy)
                if target_pos not in self.dead_ends:
                    visit_count = self.position_memory.get(target_pos, 0)
                    direction_score = -visit_count * 5  # 访问次数多的方向减分
                    possible_directions.append((direction_score, dir_idx))
        
        # 随机改变方向（但优先选择访问次数少的方向）
        if random.randint(1, 50) == 1 or self.stay_timer > self.max_stay_time // 2:
            if possible_directions:
                possible_directions.sort(reverse=True, key=lambda x: x[0])
                # 有多个方向时，以一定概率选择次优方向，增加探索性
                if len(possible_directions) > 1 and random.randint(1, 10) > 6:
                    self.set_direction(possible_directions[random.randint(1, len(possible_directions)-1)][1])
                else:
                    self.set_direction(possible_directions[0][1])
            else:
                # 所有方向都是死胡同，重置死胡同记录并随机选择
                self.dead_ends.clear()
                self.set_direction(random.randint(0, 3))
        
        # 根据方向移动
        dx, dy = 0, 0
        if self.direction == 0:   # 上
            dy = -1
        elif self.direction == 1: # 右
            dx = 1
        elif self.direction == 2: # 下
            dy = 1
        elif self.direction == 3: # 左
            dx = -1
        
        # 移动（检查与其他坦克的碰撞）
        self.move(dx, dy, enemies, level_map)
        
        # 随机射击（每30-100帧）
        if random.randint(1, 100) <= 3:
            shot_fired = True
        
        # 敌方坦克不需要自动超声波
        return shot_fired, False

    def _has_line_of_sight(self, target_x, target_y, level_map, step_pixels=8):
        """检查从己方到目标点之间是否有障碍物阻挡（直线视野）"""
        dx = target_x - self.x
        dy = target_y - self.y
        distance = math.sqrt(dx**2 + dy**2)
        if distance < 1:
            return True
        steps = max(2, int(distance / step_pixels))
        for i in range(1, steps + 1):
            check_x = self.x + (dx * i / steps)
            check_y = self.y + (dy * i / steps)
            temp_rect = pygame.Rect(int(check_x - 2), int(check_y - 2), 5, 5)
            if check_collision_with_obstacles(temp_rect, level_map):
                return False
        return True

    def _direction_toward(self, target_x, target_y):
        """返回朝向目标点应使用的方向：0上 1右 2下 3左"""
        dx = target_x - self.x
        dy = target_y - self.y
        if abs(dx) >= abs(dy):
            return 1 if dx > 0 else 3
        return 0 if dy < 0 else 2

    def _find_nearest_enemy(self, enemies, level_map):
        """寻找最近的敌方坦克，考虑直线是否有障碍物（仅用于移动/导弹目标）"""
        return self._find_best_target(enemies, level_map, prefer_los=False)[0]

    def _find_best_target(self, enemies, level_map, prefer_los=True):
        """
        寻找最佳目标：优先「可直射」的敌人，否则返回最近敌人。
        返回 (enemy 或 None, in_sight: bool)。
        """
        in_sight_list = []   # (distance, enemy)
        out_sight_list = []  # (distance, enemy)
        for enemy in enemies:
            if enemy.is_player:
                continue
            dx = enemy.x - self.x
            dy = enemy.y - self.y
            distance = math.sqrt(dx**2 + dy**2)
            if self._has_line_of_sight(enemy.x, enemy.y, level_map):
                in_sight_list.append((distance, enemy))
            else:
                out_sight_list.append((distance, enemy))
        if prefer_los and in_sight_list:
            in_sight_list.sort(key=lambda t: t[0])
            return (in_sight_list[0][1], True)
        if in_sight_list:
            in_sight_list.sort(key=lambda t: t[0])
        if out_sight_list:
            out_sight_list.sort(key=lambda t: t[0])
        # 有直射目标则优先返回最近直射目标
        if in_sight_list:
            return (in_sight_list[0][1], True)
        if out_sight_list:
            return (out_sight_list[0][1], False)
        return (None, False)
    
    def _bfs_shortest_path(self, start, goal, level_map, blocked_cells=None):
        """网格最短路（4方向），用于最快逼近目标。"""
        if blocked_cells is None:
            blocked_cells = set()
        if start == goal:
            return [start]
        if not self._is_walkable(goal[0], goal[1], level_map):
            return None

        queue = deque([start])
        came_from = {start: None}
        for_cell = [(0, -1), (1, 0), (0, 1), (-1, 0)]

        while queue:
            cx, cy = queue.popleft()
            for dx, dy in for_cell:
                nx, ny = cx + dx, cy + dy
                nxt = (nx, ny)
                if nxt in came_from:
                    continue
                if nxt in blocked_cells and nxt != goal:
                    continue
                if not self._is_walkable(nx, ny, level_map):
                    continue

                came_from[nxt] = (cx, cy)
                if nxt == goal:
                    path = [goal]
                    cur = goal
                    while came_from[cur] is not None:
                        cur = came_from[cur]
                        path.append(cur)
                    path.reverse()
                    return path
                queue.append(nxt)
        return None
    
    def _find_shortest_enemy_path(self, enemies, level_map):
        """返回可达敌人中路径最短的 (enemy, path)。"""
        start = (int(self.x // TILE_SIZE), int(self.y // TILE_SIZE))
        best_enemy = None
        best_path = None
        best_len = float("inf")

        # 所有其他坦克都视作动态障碍，减少抢道和贴脸卡位
        occupied_cells = {
            (int(e.x // TILE_SIZE), int(e.y // TILE_SIZE))
            for e in enemies if e is not self
        }

        for enemy in enemies:
            if enemy.is_player:
                continue
            goal = (int(enemy.x // TILE_SIZE), int(enemy.y // TILE_SIZE))
            path = self._bfs_shortest_path(start, goal, level_map, blocked_cells=occupied_cells - {goal})
            if path and len(path) < best_len:
                best_len = len(path)
                best_enemy = enemy
                best_path = path

        return best_enemy, best_path
    
    def _is_walkable(self, x, y, level_map):
        """检查指定格子是否可通行
        
        参数:
            x: 格子的X坐标
            y: 格子的Y坐标
            level_map: 游戏地图
            
        返回:
            bool: 如果格子可通行返回True，否则返回False
        """
        # 检查是否在地图范围内
        if x < 0 or x >= MAP_COLS or y < 0 or y >= MAP_ROWS:
            return False
            
        # 检查障碍物
        tile = level_map[y][x]
        
        # 可通行的格子类型：空地、草地
        # 不可通行：砖块、钢铁、水、基地
        return tile in [EMPTY, GRASS]
    
    def draw(self, surface):
        # 先绘制地面印记，再绘制坦克本体
        self._draw_track_marks(surface)

        # 画坦克主体（更立体的设计）
        tank_rect = self.rect
        
        # 为我方坦克添加移动阴影效果
        if self.is_player:
            # 创建阴影矩形，比坦克主体稍大且位置偏移
            shadow_rect = pygame.Rect(
                tank_rect.x + 2,  # 向右偏移2像素
                tank_rect.y + 2,  # 向下偏移2像素
                tank_rect.width + 4,  # 宽度增加4像素
                tank_rect.height + 4  # 高度增加4像素
            )
            
            # 创建半透明阴影（浅灰色，在黑色地面上更明显）
            shadow_surface = pygame.Surface(shadow_rect.size, pygame.SRCALPHA)
            pygame.draw.rect(shadow_surface, (150, 150, 150, 80), shadow_surface.get_rect())
            
            # 绘制阴影到主表面
            surface.blit(shadow_surface, (shadow_rect.x, shadow_rect.y))
        
        # 绘制玩家坦克的装甲环绕效果
        if self.is_player and hasattr(self, 'armor_thickness'):
            # 创建装甲矩形（比坦克主体稍大）
            armor_rect = pygame.Rect(
                tank_rect.x - self.armor_thickness,
                tank_rect.y - self.armor_thickness,
                tank_rect.width + self.armor_thickness * 2,
                tank_rect.height + self.armor_thickness * 2
            )
            
            # 创建临时Surface用于绘制半透明装甲
            temp_surface = pygame.Surface(armor_rect.size, pygame.SRCALPHA)
            
            # 绘制装甲边框
            pygame.draw.rect(temp_surface, (self.armor_base_color[0], self.armor_base_color[1], self.armor_base_color[2], int(self.armor_alpha)), 
                           pygame.Rect(0, 0, armor_rect.width, armor_rect.height), self.armor_thickness)
            
            # 绘制装甲四角的加强效果
            corner_size = 4
            pygame.draw.rect(temp_surface, (self.armor_base_color[0], self.armor_base_color[1], self.armor_base_color[2], int(self.armor_alpha) + 50), 
                           pygame.Rect(0, 0, corner_size, corner_size))
            pygame.draw.rect(temp_surface, (self.armor_base_color[0], self.armor_base_color[1], self.armor_base_color[2], int(self.armor_alpha) + 50), 
                           pygame.Rect(armor_rect.width - corner_size, 0, corner_size, corner_size))
            pygame.draw.rect(temp_surface, (self.armor_base_color[0], self.armor_base_color[1], self.armor_base_color[2], int(self.armor_alpha) + 50), 
                           pygame.Rect(0, armor_rect.height - corner_size, corner_size, corner_size))
            pygame.draw.rect(temp_surface, (self.armor_base_color[0], self.armor_base_color[1], self.armor_base_color[2], int(self.armor_alpha) + 50), 
                           pygame.Rect(armor_rect.width - corner_size, armor_rect.height - corner_size, corner_size, corner_size))
            
            # 将装甲绘制到主表面
            surface.blit(temp_surface, (armor_rect.x, armor_rect.y))
        
        # 坦克主体（两层矩形）
        pygame.draw.rect(surface, self.color, tank_rect)
        # 坦克顶部（稍小的矩形）
        top_rect = pygame.Rect(
            tank_rect.x + tank_rect.width // 4,
            tank_rect.y + tank_rect.height // 4,
            tank_rect.width // 2,
            tank_rect.height // 2
        )
        pygame.draw.rect(surface, (min(255, self.color[0]+30), min(255, self.color[1]+30), min(255, self.color[2]+30)), top_rect)
        
        # 坦克边框
        pygame.draw.rect(surface, (0, 0, 0), tank_rect, 2)
        pygame.draw.rect(surface, (0, 0, 0), top_rect, 1)
        
        # 绘制轮子（根据朝向决定轮子在坦克两侧的位置）
        wheel_color = (40, 40, 40)
        wheel_highlight = (110, 110, 110)
        if self.direction in (0, 2):  # 上下朝向：轮子在左右侧
            left_wheel = pygame.Rect(tank_rect.left - 3, tank_rect.top + 2, 3, tank_rect.height - 4)
            right_wheel = pygame.Rect(tank_rect.right, tank_rect.top + 2, 3, tank_rect.height - 4)
            pygame.draw.rect(surface, wheel_color, left_wheel, border_radius=1)
            pygame.draw.rect(surface, wheel_color, right_wheel, border_radius=1)
            pygame.draw.line(surface, wheel_highlight, (left_wheel.centerx, left_wheel.top + 1), (left_wheel.centerx, left_wheel.bottom - 1), 1)
            pygame.draw.line(surface, wheel_highlight, (right_wheel.centerx, right_wheel.top + 1), (right_wheel.centerx, right_wheel.bottom - 1), 1)
        else:  # 左右朝向：轮子在上下侧
            top_wheel = pygame.Rect(tank_rect.left + 2, tank_rect.top - 3, tank_rect.width - 4, 3)
            bottom_wheel = pygame.Rect(tank_rect.left + 2, tank_rect.bottom, tank_rect.width - 4, 3)
            pygame.draw.rect(surface, wheel_color, top_wheel, border_radius=1)
            pygame.draw.rect(surface, wheel_color, bottom_wheel, border_radius=1)
            pygame.draw.line(surface, wheel_highlight, (top_wheel.left + 1, top_wheel.centery), (top_wheel.right - 1, top_wheel.centery), 1)
            pygame.draw.line(surface, wheel_highlight, (bottom_wheel.left + 1, bottom_wheel.centery), (bottom_wheel.right - 1, bottom_wheel.centery), 1)

        # 根据方向画炮管（更精致）
        cx, cy = tank_rect.center
        gun_length = tank_rect.width // 2
        gun_width = 3
        
        if self.direction == 0:   # 上
            gun_rect = pygame.Rect(cx - gun_width//2, cy - tank_rect.height//2 - gun_length, gun_width, gun_length + gun_width)
        elif self.direction == 1: # 右
            gun_rect = pygame.Rect(cx + tank_rect.width//2, cy - gun_width//2, gun_length + gun_width, gun_width)
        elif self.direction == 2: # 下
            gun_rect = pygame.Rect(cx - gun_width//2, cy + tank_rect.height//2, gun_width, gun_length + gun_width)
        else:                     # 左
            gun_rect = pygame.Rect(cx - tank_rect.width//2 - gun_length, cy - gun_width//2, gun_length + gun_width, gun_width)
        
        # 画炮管
        pygame.draw.rect(surface, COLOR_GUN, gun_rect)
        pygame.draw.rect(surface, (0, 0, 0), gun_rect, 1)

        # 为敌方坦克显示编号（绘制在坦克背上）
        if not self.is_player and self.number is not None:
            # 字号按坦克尺寸自适应，确保 2 位数也清晰
            font_size = max(16, self.size // 2 + 2)
            font = pygame.font.Font(None, font_size)
            # 创建编号文本
            # 使用亮黄色，避免与敌方红色坦克混淆
            number_text = font.render(str(self.number), True, (255, 255, 0))
            # 编号放在坦克主体中间（背上）
            text_rect = number_text.get_rect(
                center=(tank_rect.centerx, tank_rect.centery)
            )
            # 绘制深色背景，增强可读性
            background_rect = pygame.Rect(
                text_rect.x - 3,
                text_rect.y - 2,
                text_rect.width + 6,
                text_rect.height + 4
            )
            background_surface = pygame.Surface((background_rect.width, background_rect.height), pygame.SRCALPHA)
            pygame.draw.rect(background_surface, (0, 0, 0, 160), background_surface.get_rect(), border_radius=4)
            surface.blit(background_surface, (background_rect.x, background_rect.y))
            # 绘制编号文本
            surface.blit(number_text, text_rect)

    def _tail_position(self):
        """返回当前朝向下坦克尾部中心点坐标"""
        half = self.size / 2
        if self.direction == 0:      # 朝上，尾部在下
            return self.x, self.y + half
        elif self.direction == 1:    # 朝右，尾部在左
            return self.x - half, self.y
        elif self.direction == 2:    # 朝下，尾部在上
            return self.x, self.y - half
        return self.x + half, self.y  # 朝左，尾部在右

    def _add_track_mark(self):
        """在尾部追加印记点，并控制时间间隔"""
        now = pygame.time.get_ticks()
        if now - self.last_track_time < self.track_interval_ms:
            return
        tail_x, tail_y = self._tail_position()
        self.track_marks.append((tail_x, tail_y, now))
        self.last_track_time = now

    def _draw_track_marks(self, surface):
        """绘制并清理尾部短距离印记"""
        if not self.track_marks:
            return

        now = pygame.time.get_ticks()
        tail_x, tail_y = self._tail_position()
        valid_marks = []

        for mark_x, mark_y, created_at in self.track_marks:
            age = now - created_at
            distance_to_tail = math.hypot(mark_x - tail_x, mark_y - tail_y)

            # 仅保留尾部近距离（约1厘米）且存活时间短的印记
            if age > self.track_lifetime_ms or distance_to_tail > self.max_track_distance:
                continue

            alpha = max(35, 120 - int(age * 0.35))
            mark_surface = pygame.Surface((6, 6), pygame.SRCALPHA)
            pygame.draw.circle(mark_surface, (45, 45, 45, alpha), (3, 3), 2)
            surface.blit(mark_surface, (int(mark_x) - 3, int(mark_y) - 3))
            valid_marks.append((mark_x, mark_y, created_at))

        self.track_marks = valid_marks