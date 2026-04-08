import pygame
import math
from constants import *

class Explosion:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.lifetime = 30  # 爆炸持续时间（帧）
        self.current_frame = 0  # 当前帧
        self.active = True  # 是否有效
        
    def update(self):
        # 更新爆炸动画
        self.current_frame += 1
        if self.current_frame >= self.lifetime:
            self.active = False
    
    def draw(self, surface):
        if not self.active:
            return
        
        # 计算爆炸半径和透明度
        progress = self.current_frame / self.lifetime
        max_radius = TILE_SIZE // 1.5
        radius = int(max_radius * progress)
        alpha = int(255 * (1 - progress))
        
        # 绘制多层爆炸效果
        for i, color in enumerate(COLOR_EXPLOSION):
            # 每层爆炸圈的大小递减
            layer_radius = radius * (1 - i * 0.2)
            if layer_radius <= 0:
                continue
                
            # 创建带透明度的表面
            explosion_surface = pygame.Surface((layer_radius * 2, layer_radius * 2), pygame.SRCALPHA)
            
            # 绘制爆炸圈
            pygame.draw.circle(
                explosion_surface, 
                (*color, alpha),  # 添加透明度
                (layer_radius, layer_radius), 
                layer_radius
            )
            
            # 绘制爆炸到主表面
            surface.blit(
                explosion_surface, 
                (int(self.x - layer_radius), int(self.y - layer_radius))
            )


