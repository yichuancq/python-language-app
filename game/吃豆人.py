import pygame
import sys
from typing import List, Tuple


# --- 基本设置 ---
CELL_SIZE = 24
MAZE_ROWS = 15
MAZE_COLS = 40

SCREEN_WIDTH = CELL_SIZE * MAZE_COLS
SCREEN_HEIGHT = CELL_SIZE * MAZE_ROWS + 60  # 下面留出得分区域

FPS = 60

# 颜色
BLACK = (0, 0, 0)
BLUE = (15, 40, 160)
YELLOW = (250, 250, 80)
WHITE = (240, 240, 240)
GHOST_ORANGE = (255, 140, 0)
GHOST_BLUE = (80, 180, 255)


# --- 迷宫布局 ---
# 使用简单字符地图：
# '#' 墙壁
# '.' 小豆
# 'o' 能量豆
# ' ' 空地
MAZE_LAYOUT = [
    "########################################",
    "#................##....................#",
    "#.####.#########..##..#########.####..#",
    "#o####.#########..##..#########.####o.#",
    "#.####.#########..##..#########.####..#",
    "#......................................#",
    "#.####.##.##############.##.####.##.###",
    "#.####.##......##......##.##.####.##..#",
    "#......######..##..######.............#",
    "######.######..##..######.#############",
    "#......................................#",
    "#.####.#########..##..#########.####..#",
    "#o..................................o.#",
    "#.####################################.#",
    "########################################",
]


def load_dots(layout: List[str]) -> List[Tuple[int, int, bool]]:
    """根据地图生成豆子列表: (col, row, is_power)"""
    dots = []
    for r, line in enumerate(layout):
        for c, ch in enumerate(line):
            if ch == ".":
                dots.append((c, r, False))
            elif ch == "o":
                dots.append((c, r, True))
    return dots


def is_wall(col: int, row: int) -> bool:
    if 0 <= row < MAZE_ROWS and 0 <= col < MAZE_COLS:
        return MAZE_LAYOUT[row][col] == "#"
    return True


def can_move(col: int, row: int) -> bool:
    return not is_wall(col, row)


class Pacman:
    def __init__(self, col: int, row: int):
        self.col = col
        self.row = row
        self.dx = 0
        self.dy = 0

    def update(self):
        new_col = self.col + self.dx
        new_row = self.row + self.dy
        if can_move(new_col, new_row):
            self.col = new_col
            self.row = new_row

    def draw(self, surface: pygame.Surface):
        x = self.col * CELL_SIZE + CELL_SIZE // 2
        y = self.row * CELL_SIZE + CELL_SIZE // 2
        radius = CELL_SIZE // 2 - 2
        # 画一个向右张嘴的吃豆人
        mouth_angle = 40
        start_angle = mouth_angle / 180 * 3.14159
        end_angle = (360 - mouth_angle) / 180 * 3.14159
        pygame.draw.circle(surface, YELLOW, (x, y), radius)
        # 用黑色三角形挖掉嘴巴
        mouth_points = [
            (x, y),
            (
                x + radius * 1.2,
                y - radius * 0.4,
            ),
            (
                x + radius * 1.2,
                y + radius * 0.4,
            ),
        ]
        pygame.draw.polygon(surface, BLACK, mouth_points)


class Ghost:
    def __init__(self, col: int, row: int, color: Tuple[int, int, int]):
        self.col = col
        self.row = row
        self.color = color
        self.direction_index = 0
        # 简单的预设巡逻路径（循环）
        self.path = [
            (1, 0),
            (0, 1),
            (-1, 0),
            (0, -1),
        ]  # 右、下、左、上

    def update(self):
        dx, dy = self.path[self.direction_index]
        new_col = self.col + dx
        new_row = self.row + dy
        if can_move(new_col, new_row):
            self.col = new_col
            self.row = new_row
        else:
            # 撞墙就换下一个方向
            self.direction_index = (self.direction_index + 1) % len(self.path)

    def draw(self, surface: pygame.Surface):
        x = self.col * CELL_SIZE + CELL_SIZE // 2
        y = self.row * CELL_SIZE + CELL_SIZE // 2
        radius = CELL_SIZE // 2 - 2
        body_rect = pygame.Rect(0, 0, radius * 2, radius * 2)
        body_rect.center = (x, y)
        # 画上半圆+下方流苏
        pygame.draw.circle(surface, self.color, (x, y), radius)
        pygame.draw.rect(
            surface,
            self.color,
            (x - radius, y, radius * 2, radius),
        )
        # 眼睛
        eye_radius = radius // 3
        pygame.draw.circle(surface, WHITE, (x - eye_radius, y - eye_radius), eye_radius)
        pygame.draw.circle(surface, WHITE, (x + eye_radius, y - eye_radius), eye_radius)
        pygame.draw.circle(surface, BLACK, (x - eye_radius, y - eye_radius), eye_radius // 2)
        pygame.draw.circle(surface, BLACK, (x + eye_radius, y - eye_radius), eye_radius // 2)


def draw_maze(surface: pygame.Surface):
    # 画黑色背景
    surface.fill(BLACK)
    # 画蓝色迷宫线条
    for r, line in enumerate(MAZE_LAYOUT):
        for c, ch in enumerate(line):
            if ch == "#":
                x = c * CELL_SIZE
                y = r * CELL_SIZE
                rect = pygame.Rect(x, y, CELL_SIZE, CELL_SIZE)
                pygame.draw.rect(surface, BLUE, rect, 2)


def draw_dots(surface: pygame.Surface, dots: List[Tuple[int, int, bool]]):
    for c, r, is_power in dots:
        x = c * CELL_SIZE + CELL_SIZE // 2
        y = r * CELL_SIZE + CELL_SIZE // 2
        if is_power:
            pygame.draw.circle(surface, WHITE, (x, y), 6)
        else:
            pygame.draw.circle(surface, WHITE, (x, y), 3)


def main():
    pygame.init()
    pygame.display.set_caption("Pac-Man Demo")
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    clock = pygame.time.Clock()

    font = pygame.font.SysFont("arial", 28, bold=True)

    pacman = Pacman(col=3, row=8)
    ghosts = [
        Ghost(col=20, row=5, color=GHOST_ORANGE),
        Ghost(col=20, row=6, color=GHOST_BLUE),
    ]

    dots = load_dots(MAZE_LAYOUT)
    score = 0
    running = True

    while running:
        clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key in (pygame.K_LEFT, pygame.K_a):
                    pacman.dx, pacman.dy = -1, 0
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    pacman.dx, pacman.dy = 1, 0
                elif event.key in (pygame.K_UP, pygame.K_w):
                    pacman.dx, pacman.dy = 0, -1
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    pacman.dx, pacman.dy = 0, 1

        # 更新状态
        pacman.update()
        for g in ghosts:
            g.update()

        # 吃豆子
        new_dots = []
        for c, r, is_power in dots:
            if c == pacman.col and r == pacman.row:
                score += 10 if is_power else 1
            else:
                new_dots.append((c, r, is_power))
        dots = new_dots

        # 碰到幽灵：简单处理为结束游戏
        for g in ghosts:
            if g.col == pacman.col and g.row == pacman.row:
                running = False

        # 绘制
        draw_maze(screen)
        draw_dots(screen, dots)
        pacman.draw(screen)
        for g in ghosts:
            g.draw(screen)

        # 显示得分
        score_text = font.render(f"SCORE: {score}", True, YELLOW)
        screen.blit(score_text, (10, SCREEN_HEIGHT - 50))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()


