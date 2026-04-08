import pygame
import random

# 初始化 Pygame
pygame.init()

# 游戏窗口设置
WIDTH, HEIGHT = 400, 400
TILE_SIZE = WIDTH // 4
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("2048 游戏")

# 初始化字体
font = pygame.font.Font(None, 36)

# 初始化游戏板
board = [[0] * 4 for _ in range(4)]

# 在随机位置生成一个新的 2 或 4
def new_tile():
    empty_cells = [(i, j) for i in range(4) for j in range(4) if board[i][j] == 0]
    if empty_cells:
        i, j = random.choice(empty_cells)
        board[i][j] = 2 if random.random() < 0.9 else 4

# 绘制游戏板
def draw_board():
    screen.fill((204, 192, 179))
    for i in range(4):
        for j in range(4):
            if board[i][j] != 0:
                text = font.render(str(board[i][j]), True, (0, 0, 0))
                text_rect = text.get_rect(center=(j * TILE_SIZE + TILE_SIZE // 2, i * TILE_SIZE + TILE_SIZE // 2))
                screen.blit(text, text_rect)
    # 绘制表格线
    for i in range(5):
        pygame.draw.line(screen, (0, 0, 0), (i * TILE_SIZE, 0), (i * TILE_SIZE, HEIGHT), 2)
        pygame.draw.line(screen, (0, 0, 0), (0, i * TILE_SIZE), (WIDTH, i * TILE_SIZE), 2)
    pygame.display.flip()

# 合并行
def merge_row(row):
    new_row = [num for num in row if num != 0]
    for i in range(len(new_row) - 1):
        if new_row[i] == new_row[i + 1]:
            new_row[i] *= 2
            new_row[i + 1] = 0
    new_row = [num for num in new_row if num != 0]
    new_row.extend([0] * (4 - len(new_row)))
    return new_row

# 向左移动
def move_left():
    global board
    new_board = []
    for row in board:
        new_row = merge_row(row)
        new_board.append(new_row)
    if new_board != board:
        board = new_board
        new_tile()

# 向右移动
def move_right():
    global board
    new_board = []
    for row in board:
        new_row = merge_row(row[::-1])[::-1]
        new_board.append(new_row)
    if new_board != board:
        board = new_board
        new_tile()

# 向上移动
def move_up():
    global board
    transposed_board = list(map(list, zip(*board)))
    new_transposed_board = []
    for row in transposed_board:
        new_row = merge_row(row)
        new_transposed_board.append(new_row)
    new_board = list(map(list, zip(*new_transposed_board)))
    if new_board != board:
        board = new_board
        new_tile()

# 向下移动
def move_down():
    global board
    transposed_board = list(map(list, zip(*board)))
    new_transposed_board = []
    for row in transposed_board:
        new_row = merge_row(row[::-1])[::-1]
        new_transposed_board.append(new_row)
    new_board = list(map(list, zip(*new_transposed_board)))
    if new_board != board:
        board = new_board
        new_tile()

# 主游戏循环
running = True
new_tile()
new_tile()

while running:
    draw_board()
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_LEFT:
                move_left()
            elif event.key == pygame.K_RIGHT:
                move_right()
            elif event.key == pygame.K_UP:
                move_up()
            elif event.key == pygame.K_DOWN:
                move_down()
            draw_board()

pygame.quit()
    