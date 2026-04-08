def _get_desktop_size():
    # 优先读取系统桌面分辨率，用于默认全屏
    try:
        import ctypes

        user32 = ctypes.windll.user32
        return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
    except Exception:
        return 800, 600


WINDOW_TITLE = "Star Wars - Space Shooter"
DEFAULT_WINDOW_SIZE = (1280, 720)
DESKTOP_SIZE = _get_desktop_size()
WIDTH, HEIGHT = DEFAULT_WINDOW_SIZE

# 玩家生命规则
PLAYER_MAX_HEALTH = 5000
PLAYER_BULLET_DAMAGE = 1

# 武器库规则
WEAPON_PICKUP_TYPES = ("shotgun", "laser", "homing_missile", "bomb", "freeze", "particle_wave")
WEAPON_PICKUP_NAMES = {
    "shotgun": "散弹",
    "laser": "激光",
    "homing_missile": "跟踪导弹",
    "bomb": "炸弹",
    "freeze": "冻结弹",
    "particle_wave": "粒子波",
}
WEAPON_PICKUP_SPAWN_INTERVAL_MS = (9000, 14000)
WEAPON_PICKUP_LIFETIME_MS = 12000

# 勋章掉落规则
MEDAL_PICKUP_SPAWN_INTERVAL_MS = (12000, 18000)
MEDAL_PICKUP_LIFETIME_MS = 14000

# 能力棒（生命补给）规则
HEALTH_PICKUP_VALUES = (10, 20, 30)
HEALTH_PICKUP_SPAWN_INTERVAL_MS = (8000, 13000)
HEALTH_PICKUP_LIFETIME_MS = 11000

# 是否对“漏怪（敌机飞出底部）”进行惩罚
PENALIZE_MISSED_ENEMY = False

# 颜色定义
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
GRAY = (100, 100, 100)
DARK_GRAY = (50, 50, 50)
LIGHT_GRAY = (150, 150, 150)
CYAN = (0, 255, 255)
PURPLE = (128, 0, 128)
DARK_BLUE = (0, 0, 128)
LIGHT_BLUE = (173, 216, 230)
GOLD = (255, 215, 0)
SILVER = (192, 192, 192)
BRONZE = (205, 127, 50)
DARK_RED = (139, 0, 0)
LIGHT_RED = (255, 182, 193)
