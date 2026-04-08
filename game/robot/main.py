import pygame
import sys
import random
from robot import Robot
from map import Map
from pathfinding import AStar

# 初始化Pygame
pygame.init()

# 定义常量
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 800
TILE_SIZE = 40
ROBOT_SIZE = 30
FPS = 30

# 定义颜色（优化后的配色方案）
COLOR_BG = (230, 230, 230)  # 浅灰色背景
COLOR_WALL = (120, 120, 120)  # 深灰色障碍物
COLOR_WALL_SHADOW = (80, 80, 80)  # 障碍物阴影
COLOR_FLOOR = (245, 245, 245)  # 白色地板
COLOR_CLEANED = (180, 220, 180)  # 柔和的绿色（已清洁）
COLOR_CLEANED_BORDER = (160, 200, 160)  # 已清洁区域边框
COLOR_ROBOT = (60, 120, 240)  # 蓝色机器人
COLOR_ROBOT_TOP = (40, 100, 200)  # 机器人顶部颜色
COLOR_ROBOT_WHEEL = (60, 60, 60)  # 机器人轮子颜色
COLOR_PATH = (255, 100, 100)  # 粉红色路径
COLOR_PATH_LIGHT = (255, 150, 150)  # 浅粉红色路径（动画）
COLOR_TARGET = (80, 180, 80)  # 绿色目标点
COLOR_GRID = (200, 200, 200)  # 网格线颜色
COLOR_UI_BG = (220, 220, 220)  # UI背景
COLOR_UI_TEXT = (60, 60, 60)  # UI文本颜色
COLOR_PROGRESS_BAR = (80, 180, 80)  # 进度条颜色
COLOR_PROGRESS_BG = (200, 200, 200)  # 进度条背景

# 设置屏幕
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Robot Vacuum Simulator")
clock = pygame.time.Clock()

# 创建地图
map_width = 25  # 设置网格宽度为25，总表格数25*40=1000
map_height = 40  # 设置网格高度为40，总表格数25*40=1000

# 生成随机地图，包含障碍物
def generate_random_map(width, height, obstacle_ratio=0.15):
    grid = [[0 for _ in range(width)] for _ in range(height)]
    
    # 随机放置障碍物
    for y in range(height):
        for x in range(width):
            if random.random() < obstacle_ratio:
                grid[y][x] = 1  # 1表示障碍物
    
    # 确保起点和终点没有障碍物
    grid[1][1] = 0
    grid[height-2][width-2] = 0
    
    return grid

# 创建地图
map_grid = generate_random_map(map_width, map_height)
game_map = Map(map_grid, TILE_SIZE)

# 创建A*路径规划器
astar = AStar(map_grid)

# 滚动相关变量
scroll_x = 0  # 水平滚动偏移量
scroll_y = 0  # 垂直滚动偏移量
scroll_speed = 5  # 滚动速度
is_dragging = False  # 是否正在拖拽
last_mouse_pos = (0, 0)  # 上次鼠标位置

# 创建机器人
robot = Robot(1 * TILE_SIZE + TILE_SIZE // 2, 1 * TILE_SIZE + TILE_SIZE // 2, ROBOT_SIZE, game_map, astar)

# 主游戏循环
def main():
    global scroll_x, scroll_y, is_dragging, last_mouse_pos
    running = True
    while running:
        # 处理事件
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    # 空格键开始清洁任务
                    robot.start_cleaning()
                elif event.key == pygame.K_EQUALS or event.key == pygame.K_PLUS:
                    # 增加UI面板透明度
                    robot.ui_transparency = min(robot.ui_transparency + 5, 100)
                elif event.key == pygame.K_MINUS:
                    # 减少UI面板透明度
                    robot.ui_transparency = max(robot.ui_transparency - 5, 0)
            # UI面板拖动事件处理
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # 左键点击
                    # 检查是否点击了UI面板
                    mouse_x, mouse_y = event.pos
                    ui_rect = pygame.Rect(robot.ui_x + scroll_x, robot.ui_y + scroll_y, 
                                          robot.ui_width, robot.ui_height)
                    if ui_rect.collidepoint(mouse_x, mouse_y):
                        robot.is_dragging_ui = True
                        robot.drag_offset = (mouse_x - (robot.ui_x + scroll_x), 
                                            mouse_y - (robot.ui_y + scroll_y))
                    else:
                        is_dragging = True
                        last_mouse_pos = pygame.mouse.get_pos()
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:  # 左键释放
                    robot.is_dragging_ui = False
                    is_dragging = False
            elif event.type == pygame.MOUSEMOTION:
                if robot.is_dragging_ui:
                    # 拖动UI面板
                    mouse_x, mouse_y = event.pos
                    robot.ui_x = mouse_x - robot.drag_offset[0] - scroll_x
                    robot.ui_y = mouse_y - robot.drag_offset[1] - scroll_y
                elif is_dragging:
                    current_mouse_pos = pygame.mouse.get_pos()
                    # 计算鼠标移动距离
                    dx = current_mouse_pos[0] - last_mouse_pos[0]
                    dy = current_mouse_pos[1] - last_mouse_pos[1]
                    # 更新滚动偏移量
                    scroll_x += dx
                    scroll_y += dy
                    # 更新上次鼠标位置
                    last_mouse_pos = current_mouse_pos

        # 键盘滚动控制
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT]:
            scroll_x += scroll_speed
        if keys[pygame.K_RIGHT]:
            scroll_x -= scroll_speed
        if keys[pygame.K_UP]:
            scroll_y += scroll_speed
        if keys[pygame.K_DOWN]:
            scroll_y -= scroll_speed

        # 限制滚动范围，防止滚动出地图边界
        max_scroll_x = (map_width * TILE_SIZE) - SCREEN_WIDTH
        max_scroll_y = (map_height * TILE_SIZE) - SCREEN_HEIGHT
        scroll_x = max(min(scroll_x, 0), -max_scroll_x)
        scroll_y = max(min(scroll_y, 0), -max_scroll_y)

        # 更新机器人状态
        robot.update()

        # 绘制
        screen.fill(COLOR_BG)
        game_map.draw(screen, scroll_x, scroll_y)
        robot.draw(screen, scroll_x, scroll_y)

        # 更新显示
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()