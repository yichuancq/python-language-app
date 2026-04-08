import pygame
import sys
import math
import random

# 初始化pygame
pygame.init()

# 确保中文能正常显示
pygame.font.init()
font = pygame.font.SysFont(["SimHei", "WenQuanYi Micro Hei", "Heiti TC"], 24)

# 常量定义
WIDTH, HEIGHT = 800, 400
TABLE_COLOR = (0, 100, 0)  # 深绿色台球桌
CUSHION_COLOR = (139, 69, 19)  # 棕色边缘
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
BALL_RADIUS = 12  # 增大球的半径以增强3D效果
CUE_BALL_COLOR = WHITE
OBJECT_BALL_COLORS = [
    (255, 215, 0),    # 黄色
    (0, 0, 255),      # 蓝色
    (255, 0, 0),      # 红色
    (128, 0, 128),    # 紫色
    (255, 165, 0),    # 橙色
    (0, 128, 0),      # 绿色
    (139, 69, 19),    # 棕色
    (0, 0, 0)         # 黑色(8号球)
]

# 3D效果常量
BALL_SHADOW_FACTOR = 0.7  # 阴影强度
BALL_HIGHLIGHT_FACTOR = 1.3  # 高光强度
BALL_SHINE_RADIUS = BALL_RADIUS // 3  # 高光半径

# 游戏类
class PoolGame:
    def __init__(self):
        self.reset()
    
    def reset(self):
        # 创建球
        self.balls = []
        
        # 创建母球(白球)
        cue_ball = Ball(WIDTH // 4, HEIGHT // 2, CUE_BALL_COLOR)
        self.balls.append(cue_ball)
        
        # 创建目标球
        spacing = BALL_RADIUS * 2 + 2
        start_x = WIDTH * 3 // 4
        start_y = HEIGHT // 2
        ball_colors = OBJECT_BALL_COLORS.copy()
        random.shuffle(ball_colors)
        
        # 三角形排列
        for row in range(4):
            for col in range(row + 1):
                x = start_x + row * spacing * 0.866  # 0.866 = cos(30度)
                y = start_y + (col - row / 2) * spacing
                if len(ball_colors) > 0:
                    color = ball_colors.pop()
                    self.balls.append(Ball(x, y, color))
        
        # 创建球杆
        self.cue = Cue(cue_ball)
        
        # 游戏状态
        self.game_over = False
        self.won = False
    
    def update(self, dt):
        if self.game_over:
            return
        
        # 更新所有球
        for ball in self.balls:
            if ball.active:
                ball.update(dt)
        
        # 检测球是否落袋
        self.check_pockets()
        
        # 检测球之间的碰撞
        for i in range(len(self.balls)):
            for j in range(i + 1, len(self.balls)):
                ball1 = self.balls[i]
                ball2 = self.balls[j]
                
                if ball1.active and ball2.active:
                    dx = ball2.x - ball1.x
                    dy = ball2.y - ball1.y
                    distance = math.sqrt(dx*dx + dy*dy)
                    
                    if distance < ball1.radius + ball2.radius:
                        # 计算碰撞后的速度
                        nx = dx / distance
                        ny = dy / distance
                        
                        # 计算相对速度
                        dvx = ball2.vx - ball1.vx
                        dvy = ball2.vy - ball1.vy
                        
                        # 计算相对速度在法线方向的投影
                        vn = dvx * nx + dvy * ny
                        
                        # 如果球正在分开，不处理碰撞
                        if vn > 0:
                            continue
                        
                        # 计算冲量
                        impulse = -(1 + 0.9) * vn / (1/ball1.mass + 1/ball2.mass)
                        
                        # 应用冲量
                        ball1.vx -= impulse * nx / ball1.mass
                        ball1.vy -= impulse * ny / ball1.mass
                        ball2.vx += impulse * nx / ball2.mass
                        ball2.vy += impulse * ny / ball2.mass
                        
                        # 分离球，防止卡住
                        overlap = 0.5 * (ball1.radius + ball2.radius - distance + 1)
                        ball1.x -= overlap * nx
                        ball1.y -= overlap * ny
                        ball2.x += overlap * nx
                        ball2.y += overlap * ny
        
        # 检查游戏是否结束
        self.check_game_status()
    
    def check_pockets(self):
        pocket_radius = 15
        pockets = [
            (50, 50), (WIDTH//2, 50), (WIDTH-50, 50),
            (50, HEIGHT-50), (WIDTH//2, HEIGHT-50), (WIDTH-50, HEIGHT-50)
        ]
        
        for ball in self.balls:
            if not ball.active:
                continue
                
            for pocket in pockets:
                dx = ball.x - pocket[0]
                dy = ball.y - pocket[1]
                distance = math.sqrt(dx*dx + dy*dy)
                
                if distance < pocket_radius:
                    ball.active = False
                    ball.vx = 0
                    ball.vy = 0
                    break
    
    def check_game_status(self):
        # 检查是否所有球都停止移动
        all_stopped = True
        for ball in self.balls:
            if ball.active and ball.is_moving():
                all_stopped = False
                break
        
        # 如果所有球都停止移动，更新球杆状态
        if all_stopped:
            self.cue.active = True
    
    def draw(self, surface):
        # 绘制背景
        surface.fill(CUSHION_COLOR)
        
        # 绘制台球桌
        pygame.draw.rect(surface, TABLE_COLOR, (50, 50, WIDTH - 100, HEIGHT - 100))
        
        # 绘制6个袋口
        pocket_radius = 15
        pygame.draw.circle(surface, BLACK, (50, 50), pocket_radius)
        pygame.draw.circle(surface, BLACK, (WIDTH//2, 50), pocket_radius)
        pygame.draw.circle(surface, BLACK, (WIDTH-50, 50), pocket_radius)
        pygame.draw.circle(surface, BLACK, (50, HEIGHT-50), pocket_radius)
        pygame.draw.circle(surface, BLACK, (WIDTH//2, HEIGHT-50), pocket_radius)
        pygame.draw.circle(surface, BLACK, (WIDTH-50, HEIGHT-50), pocket_radius)
        
        # 绘制所有球
        for ball in self.balls:
            if ball.active:
                ball.draw_3d(surface)  # 使用3D绘制方法
        
        # 绘制球杆
        self.cue.draw(surface)
        
        # 绘制游戏状态
        if self.game_over:
            if self.won:
                text = font.render("恭喜，你赢了!", True, WHITE)
            else:
                text = font.render("游戏结束!", True, WHITE)
            text_rect = text.get_rect(center=(WIDTH//2, HEIGHT//2 - 30))
            surface.blit(text, text_rect)
            
            restart_text = font.render("点击任意位置重新开始", True, WHITE)
            restart_rect = restart_text.get_rect(center=(WIDTH//2, HEIGHT//2 + 30))
            surface.blit(restart_text, restart_rect)
    
    def handle_click(self, pos):
        if self.game_over:
            self.reset()
            return
        
        if not any(ball.is_moving() for ball in self.balls) and self.cue.active:
            # 计算点击位置与母球的距离
            dx = pos[0] - self.cue.cue_ball.x
            dy = pos[1] - self.cue.cue_ball.y
            distance = math.sqrt(dx*dx + dy*dy)
            
            # 如果点击距离母球较远，更新球杆方向并击球
            if distance > self.cue.cue_ball.radius * 2:
                self.cue.update(pos)
                self.cue.power = min(distance / 5, self.cue.max_power)
                self.cue.strike()

# 球的类
class Ball:
    def __init__(self, x, y, color, radius=BALL_RADIUS):
        self.x = x
        self.y = y
        self.color = color
        self.radius = radius
        self.vx = 0
        self.vy = 0
        self.mass = 1.0  # 所有球质量相同
        self.active = True  # 球是否在台面上
        
        # 创建球的3D效果表面
        self.surface = pygame.Surface((radius*2+2, radius*2+2), pygame.SRCALPHA)
        self._create_3d_effect()
    
    def _create_3d_effect(self):
        """创建球的3D效果"""
        diameter = self.radius * 2
        center = (self.radius, self.radius)
        
        # 清除表面
        self.surface.fill((0, 0, 0, 0))
        
        # 绘制球体
        pygame.draw.circle(self.surface, self.color, center, self.radius)
        
        # 添加阴影效果
        shadow_color = tuple(int(c * BALL_SHADOW_FACTOR) for c in self.color[:3])
        shadow_rect = pygame.Rect(center[0]//2, center[1]//2, diameter*3//4, diameter*3//4)
        pygame.draw.ellipse(self.surface, (*shadow_color, 180), shadow_rect)
        
        # 添加高光效果
        highlight_color = tuple(min(int(c * BALL_HIGHLIGHT_FACTOR), 255) for c in self.color[:3])
        highlight_pos = (center[0] + self.radius//2, center[1] - self.radius//2)
        pygame.draw.circle(self.surface, (*highlight_color, 220), highlight_pos, BALL_SHINE_RADIUS)
    
    def update(self, dt):
        # 应用阻尼效果（增强版）
        speed = math.sqrt(self.vx**2 + self.vy**2)
        if speed > 0:
            # 计算阻尼力（速度越大阻尼越大）
            damping = 0.99 - min(speed / 1000, 0.05)
            self.vx *= damping
            self.vy *= damping
            
            # 如果速度很小，停止移动
            if abs(self.vx) < 0.1:
                self.vx = 0
            if abs(self.vy) < 0.1:
                self.vy = 0
        
        # 更新位置
        self.x += self.vx * dt
        self.y += self.vy * dt
        
        # 边界检测和反弹
        if self.x - self.radius < 50:  # 左边界
            self.x = 50 + self.radius
            self.vx = -self.vx * 0.8  # 能量损失
        elif self.x + self.radius > WIDTH - 50:  # 右边界
            self.x = WIDTH - 50 - self.radius
            self.vx = -self.vx * 0.8
        
        if self.y - self.radius < 50:  # 上边界
            self.y = 50 + self.radius
            self.vy = -self.vy * 0.8
        elif self.y + self.radius > HEIGHT - 50:  # 下边界
            self.y = HEIGHT - 50 - self.radius
            self.vy = -self.vy * 0.8
    
    def draw(self, surface):
        if self.active:
            pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)
            pygame.draw.circle(surface, BLACK, (int(self.x), int(self.y)), self.radius, 1)  # 边缘
    
    def draw_3d(self, surface):
        """绘制带有3D效果的球"""
        if self.active:
            pos = (int(self.x - self.radius), int(self.y - self.radius))
            surface.blit(self.surface, pos)
    
    def is_moving(self):
        return abs(self.vx) > 0.1 or abs(self.vy) > 0.1

# 球杆类
class Cue:
    def __init__(self, cue_ball):
        self.cue_ball = cue_ball
        self.length = 220
        self.angle = 0
        self.power = 0
        self.max_power = 60
        self.active = True
    
    def update(self, mouse_pos):
        if not self.cue_ball.is_moving():
            # 修复球杆方向问题：计算从鼠标位置到球的向量
            dx = self.cue_ball.x - mouse_pos[0]
            dy = self.cue_ball.y - mouse_pos[1]
            self.angle = math.atan2(dy, dx)
    
    def draw(self, surface):
        if not self.cue_ball.is_moving() and self.active:
            # 计算球杆位置（从球的中心沿相反方向延伸）
            end_x = self.cue_ball.x + math.cos(self.angle) * (self.cue_ball.radius + 2)
            end_y = self.cue_ball.y + math.sin(self.angle) * (self.cue_ball.radius + 2)
            
            # 计算球杆起点（在球的另一侧）
            start_x = end_x + math.cos(self.angle) * self.length * (1 + self.power / self.max_power * 0.3)
            start_y = end_y + math.sin(self.angle) * self.length * (1 + self.power / self.max_power * 0.3)
            
            # 绘制球杆主体
            pygame.draw.line(surface, (139, 69, 19), (start_x, start_y), (end_x, end_y), 6)
            
            # 绘制球杆尖端
            tip_x = end_x + math.cos(self.angle) * 8
            tip_y = end_y + math.sin(self.angle) * 8
            pygame.draw.line(surface, (160, 82, 45), (end_x, end_y), (tip_x, tip_y), 4)
    
    def strike(self):
        if self.power > 0:
            speed = self.power * 0.4
            self.cue_ball.vx = math.cos(self.angle) * speed
            self.cue_ball.vy = math.sin(self.angle) * speed
            self.power = 0

# 主游戏循环
def main():
    clock = pygame.time.Clock()
    game = PoolGame()
    
    # 创建游戏窗口（修复了此处的错误）
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("桌面台球模拟器")
    
    running = True
    while running:
        dt = clock.tick(60)  # 限制帧率为60FPS
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                game.handle_click(pygame.mouse.get_pos())
            elif event.type == pygame.MOUSEMOTION:
                if not any(ball.is_moving() for ball in game.balls) and game.cue.active:
                    game.cue.update(pygame.mouse.get_pos())
        
        # 更新游戏状态
        game.update(dt)
        
        # 绘制游戏
        game.draw(screen)
        
        # 更新显示
        pygame.display.flip()
    
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()    