import pygame
import sys
import random
import time
from typing import List, Tuple


# --- 基本设置 ---
CELL_SIZE = 24
MAZE_ROWS = 15
MAZE_COLS = 40

SCREEN_WIDTH = CELL_SIZE * MAZE_COLS
SCREEN_HEIGHT = CELL_SIZE * MAZE_ROWS + 60  # 下面留出得分区域

BASE_FPS = 60
POWER_DURATION = 8.0  # 吃下能量豆后持续的无敌时间（秒）
START_LIVES = 3       # 初始生命数
PACMAN_SPEED_FACTOR = 0.7  # 吃豆人移动速度（相对值，数值越小走得越慢）

# 颜色
BLACK = (0, 0, 0)
BLUE = (15, 40, 160)
YELLOW = (250, 250, 80)
WHITE = (240, 240, 240)
GHOST_ORANGE = (255, 140, 0)
GHOST_BLUE = (80, 180, 255)
LOG_FILE = "pacman_log.txt"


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
        self.alive = True
        self._move_accumulator = 0.0

    def update(self, dt: float):
        """
        根据时间增量 dt 控制移动频率，使吃豆人整体移动速度比幽灵略慢。
        """
        self._move_accumulator += dt * PACMAN_SPEED_FACTOR
        # 累积到一定阈值再真正跨格移动
        if self._move_accumulator < 1 / 8:
            return
        self._move_accumulator = 0.0

        new_col = self.col + self.dx
        new_row = self.row + self.dy
        if can_move(new_col, new_row):
            self.col = new_col
            self.row = new_row

    def draw(self, surface: pygame.Surface):
        x = self.col * CELL_SIZE + CELL_SIZE // 2
        y = self.row * CELL_SIZE + CELL_SIZE // 2
        radius = CELL_SIZE // 2 - 2
        # 画主体圆
        pygame.draw.circle(surface, YELLOW, (x, y), radius)

        # 根据当前移动方向确定嘴巴朝向，默认向右
        dx, dy = self.dx, self.dy
        if dx == 0 and dy == 0:
            dx, dy = 1, 0  # 静止时默认面向右侧

        scale = radius * 1.2
        spread = radius * 0.5

        if dx > 0:  # 向右
            p1 = (x + scale, y - spread)
            p2 = (x + scale, y + spread)
        elif dx < 0:  # 向左
            p1 = (x - scale, y - spread)
            p2 = (x - scale, y + spread)
        elif dy < 0:  # 向上
            p1 = (x - spread, y - scale)
            p2 = (x + spread, y - scale)
        else:  # dy > 0 向下
            p1 = (x - spread, y + scale)
            p2 = (x + spread, y + scale)

        # 用黑色三角形挖掉嘴巴
        mouth_points = [(x, y), p1, p2]
        pygame.draw.polygon(surface, BLACK, mouth_points)


class Ghost:
    def __init__(self, col: int, row: int, color: Tuple[int, int, int], speed_factor: float = 1.0):
        self.col = col
        self.row = row
        self.spawn_col = col
        self.spawn_row = row
        self.base_color = color
        self.direction_index = 0
        self.speed_factor = speed_factor
        self._move_accumulator = 0.0
        self.eaten = False  # 被吃之后暂时传送回出生点
        # 简单的预设巡逻路径（循环）
        self.path = [
            (1, 0),
            (0, 1),
            (-1, 0),
            (0, -1),
        ]  # 右、下、左、上

    def reset_position(self):
        self.col = self.spawn_col
        self.row = self.spawn_row
        self.direction_index = 0
        self._move_accumulator = 0.0
        self.eaten = False

    def update(self, dt: float, frightened: bool):
        # 根据速度累积时间，到一定阈值再移动一格，实现不同速度
        # 受惊状态下移动稍慢
        speed = self.speed_factor * (0.6 if frightened and not self.eaten else 1.0)
        self._move_accumulator += dt * speed
        if self._move_accumulator < 1 / 8:  # 每帧很少累积，足够平滑
            return
        self._move_accumulator = 0.0

        # 尝试当前方向走，不行则随机换方向
        directions = self.path[:]  # 复用既有的四个方向
        # 当前方向优先
        preferred_idx = self.direction_index
        random.shuffle(directions)

        # 尝试保持原方向
        dx0, dy0 = self.path[preferred_idx]
        if can_move(self.col + dx0, self.row + dy0):
            dx, dy = dx0, dy0
        else:
            # 随机找一个能走的方向
            dx, dy = 0, 0
            for dx_try, dy_try in directions:
                if can_move(self.col + dx_try, self.row + dy_try):
                    dx, dy = dx_try, dy_try
                    self.direction_index = self.path.index((dx_try, dy_try))
                    break

        new_col = self.col + dx
        new_row = self.row + dy
        if can_move(new_col, new_row):
            self.col = new_col
            self.row = new_row

    def draw(self, surface: pygame.Surface, frightened: bool):
        x = self.col * CELL_SIZE + CELL_SIZE // 2
        y = self.row * CELL_SIZE + CELL_SIZE // 2
        radius = CELL_SIZE // 2 - 2
        body_rect = pygame.Rect(0, 0, radius * 2, radius * 2)
        body_rect.center = (x, y)

        # 选择颜色：受惊时变成蓝色
        if frightened and not self.eaten:
            body_color = GHOST_BLUE
        else:
            body_color = self.base_color

        # 画上半圆+下方流苏
        pygame.draw.circle(surface, body_color, (x, y), radius)
        pygame.draw.rect(
            surface,
            body_color,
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


def choose_ai_direction(pacman: Pacman, dots: List[Tuple[int, int, bool]]):
    """
    改进版 AI:
    - 使用 BFS 在迷宫网格上搜索最近可达的豆子
    - 根据路径的下一步决定移动方向
    - 当找不到豆子或被困时，随机游走，避免原地打转
    """
    if not dots:
        return

    start = (pacman.col, pacman.row)

    # 预构建一个便于快速判断的豆子集合
    dot_positions = {(c, r) for c, r, _ in dots}

    from collections import deque

    q = deque()
    q.append(start)
    visited = {start: None}  # cell -> 前驱 cell

    target_cell = None
    # BFS 搜索最近的豆子（按步数，而不是曼哈顿距离）
    while q:
        c, r = q.popleft()
        if (c, r) in dot_positions:
            target_cell = (c, r)
            break
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nc, nr = c + dx, r + dy
            if (nc, nr) not in visited and can_move(nc, nr):
                visited[(nc, nr)] = (c, r)
                q.append((nc, nr))

    # 如果找到了某个可达豆子，就从目标回溯到起点，拿到第一步
    if target_cell is not None:
        path = []
        cur = target_cell
        while cur is not None:
            path.append(cur)
            cur = visited[cur]
        path.reverse()  # 起点 -> 终点

        # path[0] == start，path[1] 为下一步
        if len(path) >= 2:
            next_c, next_r = path[1]
            dx = next_c - pacman.col
            dy = next_r - pacman.row
            pacman.dx, pacman.dy = dx, dy
            return

    # 没有找到路径（例如被幽灵包围或地图异常） => 随机可行方向
    candidates = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    random.shuffle(candidates)
    # 尽量保持当前方向，不行再换
    candidates.insert(0, (pacman.dx, pacman.dy))

    for dx, dy in candidates:
        if dx == dy == 0:
            continue
        nc, nr = pacman.col + dx, pacman.row + dy
        if can_move(nc, nr):
            pacman.dx, pacman.dy = dx, dy
            return


def log_score(score: int, difficulty: int):
    """把分数写入日志文件。"""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    line = f"{timestamp} | difficulty={difficulty} | score={score}\n"
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line)
    except OSError:
        # 如果写日志失败，不影响游戏运行
        pass


def main(difficulty: int = 5):
    """
    AI 版吃豆人入口。
    :param difficulty: 难度等级 1-10，数值越大游戏越快、幽灵越危险。
    """
    # 保护难度范围
    difficulty = max(1, min(10, difficulty))

    pygame.init()
    pygame.display.set_caption("Pac-Man Demo")
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    clock = pygame.time.Clock()

    font = pygame.font.SysFont("arial", 28, bold=True)
    small_font = pygame.font.SysFont("arial", 22, bold=True)

    pacman = Pacman(col=3, row=8)
    ghosts = [
        Ghost(col=20, row=5, color=GHOST_ORANGE, speed_factor=0.6 + difficulty * 0.1),
        Ghost(col=20, row=6, color=GHOST_ORANGE, speed_factor=0.6 + difficulty * 0.1),
        Ghost(col=19, row=6, color=GHOST_BLUE, speed_factor=0.6 + difficulty * 0.1),
        Ghost(col=21, row=6, color=GHOST_BLUE, speed_factor=0.6 + difficulty * 0.1),
    ]

    dots = load_dots(MAZE_LAYOUT)
    score = 0
    running = True
    lives = START_LIVES

    power_timer = 0.0  # 剩余无敌时间
    ghost_eaten_streak = 0  # 连续吃幽灵数量，用于递增加分

    # 难度越大，整体帧率越高
    fps = BASE_FPS + (difficulty - 5) * 4
    fps = max(30, min(90, fps))

    last_time = time.time()

    while running:
        clock.tick(fps)
        now = time.time()
        dt = now - last_time
        last_time = now

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # AI 控制吃豆人方向
        choose_ai_direction(pacman, dots)

        # 更新无敌计时
        if power_timer > 0:
            power_timer -= dt
            if power_timer <= 0:
                power_timer = 0
                ghost_eaten_streak = 0

        # 更新状态
        pacman.update(dt)
        for g in ghosts:
            g.update(dt, frightened=(power_timer > 0))

        # 吃豆子
        new_dots = []
        for c, r, is_power in dots:
            if c == pacman.col and r == pacman.row:
                if is_power:
                    score += 50
                    power_timer = POWER_DURATION
                    ghost_eaten_streak = 0
                else:
                    score += 10
            else:
                new_dots.append((c, r, is_power))
        dots = new_dots

        # 碰到幽灵：根据是否无敌决定掉命或吃掉幽灵
        for g in ghosts:
            if g.col == pacman.col and g.row == pacman.row:
                if power_timer > 0 and not g.eaten:
                    # 吃掉幽灵，加分并重置其位置
                    ghost_eaten_streak += 1
                    score += 200 * ghost_eaten_streak
                    g.eaten = True
                    g.reset_position()
                else:
                    # 掉一条命
                    lives -= 1
                    if lives <= 0:
                        running = False
                    else:
                        # 重置角色位置，继续游戏
                        pacman = Pacman(col=3, row=8)
                        for gg in ghosts:
                            gg.reset_position()
                        power_timer = 0.0
                        ghost_eaten_streak = 0
                    break

        # 绘制
        draw_maze(screen)
        draw_dots(screen, dots)
        pacman.draw(screen)
        for g in ghosts:
            g.draw(screen, frightened=(power_timer > 0 and not g.eaten))

        # 显示得分
        score_text = font.render(f"SCORE: {score}", True, YELLOW)
        screen.blit(score_text, (10, SCREEN_HEIGHT - 50))

        # 显示难度
        difficulty_text = small_font.render(f"LEVEL: {difficulty}", True, YELLOW)
        screen.blit(difficulty_text, (250, SCREEN_HEIGHT - 48))

        # 显示生命数
        lives_text = small_font.render(f"LIVES: {lives}", True, YELLOW)
        screen.blit(lives_text, (450, SCREEN_HEIGHT - 48))

        pygame.display.flip()

        # 如果豆子吃完则结束游戏
        if not dots:
            running = False

    # 记录日志
    log_score(score, difficulty)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    # 可根据需要修改难度 1-10
    main(difficulty=2)


# ---------------------------------------------------------------------------
# 系统要点与游戏规则说明（AI 自动版吃豆人）
# ---------------------------------------------------------------------------
# 1. 基本环境
#    - 使用 Python 3 + pygame 实现，窗口大小由 CELL_SIZE、MAZE_ROWS、MAZE_COLS 决定。
#    - 迷宫结构由 MAZE_LAYOUT 决定：'#' 为墙、'.' 为普通豆子、'o' 为能量豆、' ' 为空地。
#    - 难度等级 difficulty 取值 1–10，通过 main(difficulty=N) 传入。
#    - 日志文件 pacman_log.txt 位于程序同目录，用于记录每局的分数和难度。
#
# 2. 难度与速度
#    - BASE_FPS 为基础帧率，difficulty 越高，整体 fps 越大，游戏运行越快。
#    - 幽灵有 speed_factor，随 difficulty 增加而增大；受惊状态下会降低到原来的 60%。
#    - main() 末尾可以手动修改 difficulty 来快速体验不同难度。
#
# 3. 吃豆人与 AI 行为
#    - Pacman 以“格子”为单位移动，每一步只能向上下左右走到非墙格子。
#    - choose_ai_direction 使用 BFS（广度优先搜索）在地图上寻找最近可达的豆子，避免卡在死胡同。
#    - 若一时找不到可达的豆子，会在可行方向中随机游走，保持角色持续移动。
#
# 4. 幽灵行为
#    - Ghost 记录自身出生点（spawn_col/spawn_row），被吃后会重置回出生点。
#    - update(dt, frightened) 中根据时间增量 dt 和 frightened 状态计算是否前进一格。
#    - 幽灵在四个方向中优先尝试当前方向，撞墙后随机切换到能走的新方向。
#    - 受惊状态下（Pacman 吃到能量豆后）幽灵变为蓝色并减速，被 Pacman 撞到会被吃掉。
#
# 5. 计分与生命
#    - 普通豆子 '.'：每颗 +10 分；能量豆 'o'：每颗 +50 分并触发无敌。
#    - POWER_DURATION 控制无敌持续时间（秒），期间 Pacman 可以吃掉幽灵。
#    - 吃幽灵得分：200 * 连续吃到的幽灵数量（第一次 200，第二次 400，依此类推）。
#    - START_LIVES 为初始生命数；非无敌状态下被幽灵碰到会失去一条生命并重置位置。
#    - 生命耗尽或玩家窗口关闭时，游戏结束，并将本局分数和难度写入 pacman_log.txt。
#
# 6. 显示信息
#    - 屏幕下方固定显示：
#        SCORE: 当前总得分
#        LEVEL: 当前难度等级（1–10）
#        LIVES: 剩余生命数
#
# 7. 扩展建议
#    - 如需更复杂的行为，可在 choose_ai_direction 中加入对幽灵位置的考虑（例如避开危险区域）。
#    - 可以调整 MAZE_LAYOUT 设计新的迷宫，但需确保出生点和通路可达。
#    - 可在 log_score 中增加更多字段，例如游戏时长、吃到的豆子数量等。


