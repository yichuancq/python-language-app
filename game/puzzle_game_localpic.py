import pygame
import random

# 初始化 Pygame
pygame.init()

# 游戏窗口设置
WIDTH, HEIGHT = 400, 400
TILE_SIZE = WIDTH // 4
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("4x4 拼图游戏")

# 从本地获取图片资源
def get_local_image(file_path):
    try:
        return pygame.image.load(file_path)
    except Exception as e:
        print(f"Error loading image from {file_path}: {e}")
        return None

# 本地图片路径，可替换为你自己的图片路径
image_path = r"girl.png"
# image_path = r"d:\test\pic.png"
image = get_local_image(image_path)
if image:
    image = pygame.transform.scale(image, (WIDTH, HEIGHT))

# 分割图片为 4x4 小块
tiles = []
for i in range(4):
    for j in range(4):
        tile = image.subsurface(pygame.Rect(j * TILE_SIZE, i * TILE_SIZE, TILE_SIZE, TILE_SIZE))
        tiles.append(tile)

# 设置最后一块为空白块
tiles[-1] = None

# 打乱拼图顺序
random.shuffle(tiles)

# 初始化拼图位置
positions = [(j * TILE_SIZE, i * TILE_SIZE) for i in range(4) for j in range(4)]

# 主游戏循环
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.MOUSEBUTTONDOWN:
            x, y = event.pos
            clicked_tile_index = (y // TILE_SIZE) * 4 + (x // TILE_SIZE)
            # 查找空白块
            empty_index = tiles.index(None)
            # 检查是否相邻
            if (
                (clicked_tile_index % 4 != 3 and clicked_tile_index + 1 == empty_index)
                or (clicked_tile_index % 4 != 0 and clicked_tile_index - 1 == empty_index)
                or (clicked_tile_index + 4 == empty_index)
                or (clicked_tile_index - 4 == empty_index)
            ):
                # 交换位置
                tiles[clicked_tile_index], tiles[empty_index] = tiles[empty_index], tiles[clicked_tile_index]

    # 绘制拼图
    screen.fill((255, 255, 255))
    for i, tile in enumerate(tiles):
        if tile:
            screen.blit(tile, positions[i])
    pygame.display.flip()

pygame.quit()
    