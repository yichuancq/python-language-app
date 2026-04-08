import pygame
import sys
import math

# 超声波相关常量
ULTRASOUND_MAX_RADIUS = 200  # 超声波最大探测半径
ULTRASOUND_SPEED = 3.0        # 超声波扩散速度
ULTRASOUND_COLOR = (0, 150, 255, 200)  # 超声波颜色（半透明蓝色）
ULTRASOUND_RIPPLE_COLOR = (0, 200, 255, 150)  # 波纹颜色（半透明蓝色）

# 初始化
pygame.init()

# 基本配置
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

# 创建屏幕
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("超声波测试")

# 创建时钟
clock = pygame.time.Clock()

class Ultrasound:
    def __init__(self, x, y):
        self.x = x  # 超声波发射位置X坐标
        self.y = y  # 超声波发射位置Y坐标
        self.radius = 0  # 当前扩散半径
        self.max_radius = ULTRASOUND_MAX_RADIUS  # 最大探测半径
        self.speed = ULTRASOUND_SPEED  # 扩散速度
        self.active = True  # 是否有效
        self.ripples = []  # 存储波纹动画数据
    
    def update(self):
        if not self.active:
            return
        
        # 更新超声波扩散
        self.radius += self.speed
        
        # 当超过最大半径时停止
        if self.radius >= self.max_radius:
            self.active = False
            return
        
        # 更新波纹效果
        self.ripples.append({
            'radius': self.radius, 
            'opacity': 255, 
            'speed': self.speed * 0.5
        })
        
        # 更新波纹动画
        for ripple in self.ripples[:]:
            ripple['radius'] += ripple['speed']
            ripple['opacity'] -= 2
            if ripple['opacity'] <= 0:
                self.ripples.remove(ripple)
    
    def draw(self, surface):
        if not self.active:
            return
        
        # 绘制当前超声波圆圈
        ultrasound_surface = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(ultrasound_surface, ULTRASOUND_COLOR, 
                          (self.radius, self.radius), int(self.radius))
        surface.blit(ultrasound_surface, 
                    (int(self.x - self.radius), int(self.y - self.radius)))
        
        # 绘制波纹效果
        for ripple in self.ripples:
            ripple_radius = ripple['radius']
            ripple_opacity = ripple['opacity']
            if ripple_radius > self.max_radius:
                continue
                
            ripple_surface = pygame.Surface((ripple_radius * 2, ripple_radius * 2), pygame.SRCALPHA)
            ripple_color = ULTRASOUND_RIPPLE_COLOR[:3] + (int(ripple_opacity * ULTRASOUND_RIPPLE_COLOR[3] / 255),)
            pygame.draw.circle(ripple_surface, ripple_color, 
                              (ripple_radius, ripple_radius), int(ripple_radius), 1)
            surface.blit(ripple_surface, 
                        (int(self.x - ripple_radius), int(self.y - ripple_radius)))

# 测试主循环
ultrasounds = []
running = True
while running:
    dt = clock.tick(FPS)
    
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                # 空格键触发超声波
                ultrasound = Ultrasound(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
                ultrasounds.append(ultrasound)
    
    # 清空屏幕
    screen.fill((10, 10, 30))
    
    # 更新和绘制超声波
    for ultrasound in ultrasounds[:]:
        ultrasound.update()
        ultrasound.draw(screen)
        if not ultrasound.active:
            ultrasounds.remove(ultrasound)
    
    # 显示提示
    font = pygame.font.Font(None, 36)
    text = font.render("Press SPACE to trigger ultrasound", True, (255, 255, 255))
    screen.blit(text, (10, 10))
    
    pygame.display.flip()

pygame.quit()
sys.exit()