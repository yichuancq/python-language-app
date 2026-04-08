import pygame
import sys
import math
from datetime import datetime

# 初始化Pygame
pygame.init()

# Apple Watch 风格配置
WIDTH, HEIGHT = 400, 400
RADIUS = 180
CENTER = (WIDTH // 2, HEIGHT // 2)
FPS = 60

# 颜色配置 (Apple Watch 经典配色)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY_LIGHT = (240, 240, 240)
GRAY_MEDIUM = (150, 150, 150)
GRAY_DARK = (80, 80, 80)
RED = (255, 59, 48)  # Apple 红色
BLUE = (0, 122, 255) # Apple 蓝色

# 创建窗口
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Apple Watch Clock Simulator")
clock = pygame.time.Clock()

# 字体配置
pygame.font.init()
font_large = pygame.font.SysFont("SF Pro Display", 48)  # Apple 系统字体
font_medium = pygame.font.SysFont("SF Pro Display", 24)
font_small = pygame.font.SysFont("SF Pro Display", 16)

def draw_apple_watch_frame():
    """绘制Apple Watch边框"""
    # 外边框
    pygame.draw.circle(screen, GRAY_LIGHT, CENTER, RADIUS + 10, 0)
    # 内边框
    pygame.draw.circle(screen, BLACK, CENTER, RADIUS, 0)
    # 表盘背景
    pygame.draw.circle(screen, WHITE, CENTER, RADIUS - 5, 0)

def draw_clock_numbers():
    """绘制时钟数字刻度"""
    for i in range(12):
        angle = math.radians(i * 30 - 90)
        x = CENTER[0] + (RADIUS - 40) * math.cos(angle)
        y = CENTER[1] + (RADIUS - 40) * math.sin(angle)
        
        # 12/3/6/9 使用粗体大数字
        if i in [0, 3, 6, 9]:
            text = font_medium.render(str(12 if i == 0 else i * 3), True, BLACK)
        else:
            text = font_small.render(str(12 if i == 0 else i * 3), True, GRAY_DARK)
        
        text_rect = text.get_rect(center=(x, y))
        screen.blit(text, text_rect)

def draw_minute_marks():
    """绘制分钟刻度"""
    for i in range(60):
        angle = math.radians(i * 6 - 90)
        # 小时刻度更长
        length = 15 if i % 5 == 0 else 5
        width = 3 if i % 5 == 0 else 1
        
        x1 = CENTER[0] + (RADIUS - 20) * math.cos(angle)
        y1 = CENTER[1] + (RADIUS - 20) * math.sin(angle)
        x2 = CENTER[0] + (RADIUS - 20 - length) * math.cos(angle)
        y2 = CENTER[1] + (RADIUS - 20 - length) * math.sin(angle)
        
        color = BLACK if i % 5 == 0 else GRAY_MEDIUM
        pygame.draw.line(screen, color, (x1, y1), (x2, y2), width)

def draw_clock_hands():
    """绘制时钟指针"""
    now = datetime.now()
    hours = now.hour % 12
    minutes = now.minute
    seconds = now.second
    
    # 时针
    hour_angle = math.radians((hours * 30) + (minutes * 0.5) - 90)
    hour_x = CENTER[0] + (RADIUS - 80) * math.cos(hour_angle)
    hour_y = CENTER[1] + (RADIUS - 80) * math.sin(hour_angle)
    pygame.draw.line(screen, BLACK, CENTER, (hour_x, hour_y), 8)
    
    # 分针
    minute_angle = math.radians((minutes * 6) + (seconds * 0.1) - 90)
    minute_x = CENTER[0] + (RADIUS - 40) * math.cos(minute_angle)
    minute_y = CENTER[1] + (RADIUS - 40) * math.sin(minute_angle)
    pygame.draw.line(screen, BLACK, CENTER, (minute_x, minute_y), 4)
    
    # 秒针
    second_angle = math.radians(seconds * 6 - 90)
    second_x = CENTER[0] + (RADIUS - 30) * math.cos(second_angle)
    second_y = CENTER[1] + (RADIUS - 30) * math.sin(second_angle)
    pygame.draw.line(screen, RED, CENTER, (second_x, second_y), 2)
    
    # 中心圆点
    pygame.draw.circle(screen, BLACK, CENTER, 8)

def draw_digital_time():
    """绘制数字时间显示"""
    now = datetime.now()
    # 数字时间 (HH:MM)
    time_str = now.strftime("%H:%M")
    time_text = font_large.render(time_str, True, BLACK)
    time_rect = time_text.get_rect(center=(CENTER[0], CENTER[1] + 80))
    screen.blit(time_text, time_rect)
    
    # 日期
    date_str = now.strftime("%a, %b %d")
    date_text = font_small.render(date_str, True, GRAY_DARK)
    date_rect = date_text.get_rect(center=(CENTER[0], CENTER[1] + 120))
    screen.blit(date_text, date_rect)
    
    # 秒数 (小字体)
    sec_str = now.strftime("%S")
    sec_text = font_small.render(sec_str, True, RED)
    sec_rect = sec_text.get_rect(center=(CENTER[0] + 80, CENTER[1] + 85))
    screen.blit(sec_text, sec_rect)

def draw_battery_indicator():
    """绘制电池指示器 (Apple Watch 风格)"""
    # 电池图标
    battery_x = WIDTH - 60
    battery_y = 40
    # 电池外框
    pygame.draw.rect(screen, GRAY_DARK, (battery_x, battery_y, 30, 15), 2)
    # 电池正极
    pygame.draw.rect(screen, GRAY_DARK, (battery_x + 30, battery_y + 4, 2, 7))
    # 电池电量 (80%)
    pygame.draw.rect(screen, BLUE, (battery_x + 2, battery_y + 2, 24, 11))

def main():
    """主函数"""
    running = True
    
    while running:
        # 控制帧率
        clock.tick(FPS)
        
        # 事件处理
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
        
        # 填充背景
        screen.fill(GRAY_LIGHT)
        
        # 绘制Apple Watch界面
        draw_apple_watch_frame()
        draw_minute_marks()
        draw_clock_numbers()
        draw_clock_hands()
        draw_digital_time()
        draw_battery_indicator()
        
        # 更新显示
        pygame.display.flip()
    
    # 退出程序
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()