# --------- 基本配置 ----------
TILE_SIZE = 32            # 每个地图格子的像素大小
MAP_COLS = 26             # Battle City 类似 26 列
MAP_ROWS = 26             # 26 行
SCREEN_WIDTH = TILE_SIZE * MAP_COLS
SCREEN_HEIGHT = TILE_SIZE * MAP_ROWS
FPS = 60

# 颜色定义 - 更丰富的配色
COLOR_BG = (10, 10, 30)          # 深蓝色背景
COLOR_BRICK = (180, 80, 40)      # 砖块色
COLOR_STEEL = (120, 120, 140)    # 钢铁色（更亮）
COLOR_GRASS = (0, 140, 0)        # 草地色
COLOR_WATER = (0, 100, 220)      # 水色
COLOR_TANK_PLAYER = (0, 200, 255)# 玩家坦克（蓝色）
COLOR_TANK_ENEMY = (255, 80, 80) # 敌方坦克（红色）
COLOR_TANK = COLOR_TANK_PLAYER    # 兼容旧代码
COLOR_BASE = (200, 200, 200)     # 基地颜色
COLOR_GUN = (255, 255, 255)      # 炮管颜色
COLOR_BRICK_BORDER = (140, 60, 30)# 砖块边框
COLOR_STEEL_BORDER = (100, 100, 120)# 钢铁边框

# 地图块类型
EMPTY = 0
BRICK = 1
STEEL = 2
GRASS = 3
WATER = 4
BASE = 5                    # 新增基地类型

# 炮弹颜色
COLOR_BULLET = (255, 255, 255)
# 爆炸颜色
COLOR_EXPLOSION = [
    (255, 0, 0),     # 中心红色
    (255, 100, 0),   # 中圈橙色
    (255, 200, 0),   # 外圈黄色
    (255, 255, 100)  # 最外圈浅黄色
]