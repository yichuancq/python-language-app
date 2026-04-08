import sys
import random
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QGraphicsScene, QGraphicsView, 
                            QGraphicsEllipseItem, QGraphicsLineItem, QGraphicsTextItem,
                            QGraphicsPathItem, QGraphicsDropShadowEffect, QGraphicsItemGroup,
                            QWidget, QVBoxLayout, QHBoxLayout, QSlider, QPushButton, QLabel)
from PyQt5.QtCore import Qt, QTimer, QPointF, QRectF, QPropertyAnimation, pyqtProperty, QObject
from PyQt5.QtGui import (QPen, QBrush, QColor, QFont, QPainterPath, QPainter, 
                        QLinearGradient, QRadialGradient, QConicalGradient, QTransform)

# 为QGraphicsItem添加动画支持的包装类
class AnimatedItem(QObject):
    def __init__(self, item):
        super().__init__()
        self._item = item
        
    def get_opacity(self):
        return self._item.opacity()
        
    def set_opacity(self, value):
        self._item.setOpacity(value)
        
    opacity = pyqtProperty(float, get_opacity, set_opacity)

class HalleyCometSimulation(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # 设置窗口标题和大小
        self.setWindowTitle("哈雷彗星飞行模拟")
        self.setGeometry(100, 100, 1000, 800)
        
        # 创建主部件和布局
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # 创建图形场景和视图
        self.scene = QGraphicsScene()
        self.scene.setSceneRect(-500, -500, 1000, 1000)
        self.view = QGraphicsView(self.scene)
        self.view.setRenderHint(QPainter.Antialiasing)
        self.view.setStyleSheet("background-color: black;")
        main_layout.addWidget(self.view)
        
        # 创建控制面板
        control_layout = QHBoxLayout()
        
        # 暂停/继续按钮
        self.pause_button = QPushButton("暂停")
        self.pause_button.clicked.connect(self.toggle_pause)
        control_layout.addWidget(self.pause_button)
        
        # 重置按钮
        self.reset_button = QPushButton("重置")
        self.reset_button.clicked.connect(self.reset_simulation)
        control_layout.addWidget(self.reset_button)
        
        # 速度滑块
        self.speed_label = QLabel("速度:")
        control_layout.addWidget(self.speed_label)
        
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setMinimum(1)
        self.speed_slider.setMaximum(100)
        self.speed_slider.setValue(50)
        self.speed_slider.valueChanged.connect(self.update_speed)
        control_layout.addWidget(self.speed_slider)
        
        # 彗尾长度滑块
        self.tail_label = QLabel("彗尾长度:")
        control_layout.addWidget(self.tail_label)
        
        self.tail_slider = QSlider(Qt.Horizontal)
        self.tail_slider.setMinimum(10)
        self.tail_slider.setMaximum(200)
        self.tail_slider.setValue(100)
        self.tail_slider.valueChanged.connect(self.update_tail_length)
        control_layout.addWidget(self.tail_slider)
        
        main_layout.addLayout(control_layout)
        
        # 初始化数据
        self.initialize_data()
        
        # 创建星空背景
        self.create_starfield()
        
        # 创建彗星
        self.create_comet()
        
        # 初始化动画
        self.current_time = 0
        self.paused = False
        self.speed_factor = 1.0
        self.tail_length = 100
        
        # 创建定时器
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_animation)
        self.timer.start(20)  # 50 FPS
        
    def initialize_data(self):
        # 哈雷彗星数据 (轨道参数: 半长轴, 离心率, 轨道倾角, 周期)
        self.comet_data = {
            'semi_major_axis': 17.834,  # 天文单位
            'eccentricity': 0.96714,    # 离心率
            'inclination': 162.26,      # 轨道倾角 (度)
            'period': 76.0,             # 周期 (年)
            'nucleus_size': 15,         # 彗核大小 (像素)
            'name': "哈雷彗星"
        }
        
        # 缩放因子，将天文单位转换为像素
        self.scale_factor = 10
        
        # 彗尾最大长度
        self.max_trail_length = 200
        
    def create_starfield(self):
        # 创建随机分布的星星
        num_stars = 500
        self.animated_items = []  # 存储动画对象，防止被垃圾回收
        
        for _ in range(num_stars):
            x = random.randint(-500, 500)
            y = random.randint(-500, 500)
            z = random.uniform(0, 1)  # 星星的Z轴深度
            size = random.uniform(0.5, 2) * (0.5 + z/2)  # 深度影响大小
            brightness = random.randint(150, 255)
            
            # 创建星星
            star = QGraphicsEllipseItem(x, y, size, size)
            
            # 深度影响亮度
            alpha = int(brightness * (0.5 + z/2))
            star.setBrush(QBrush(QColor(255, 255, 255, alpha)))
            
            # 随机闪烁效果
            if random.random() > 0.7:
                # 使用包装类支持属性动画
                animated_star = AnimatedItem(star)
                self.animated_items.append(animated_star)
                
                # 添加闪烁动画
                opacity_animation = QPropertyAnimation(animated_star, b"opacity")
                opacity_animation.setDuration(random.randint(1000, 3000))
                opacity_animation.setStartValue(0.3 + z/2)  # 深度影响闪烁范围
                opacity_animation.setEndValue(0.8 + z/2)
                opacity_animation.setLoopCount(-1)  # 无限循环
                opacity_animation.start()
            
            self.scene.addItem(star)
    
    def create_comet(self):
        # 创建彗核
        nucleus_size = self.comet_data['nucleus_size']
        self.comet_nucleus = QGraphicsEllipseItem(-nucleus_size/2, -nucleus_size/2, nucleus_size, nucleus_size)
        
        # 为彗核创建径向渐变
        gradient = QRadialGradient(QPointF(nucleus_size/4, nucleus_size/4), nucleus_size)
        gradient.setColorAt(0, QColor(200, 200, 200))  # 中心灰白色
        gradient.setColorAt(0.7, QColor(150, 150, 150))
        gradient.setColorAt(1, QColor(100, 100, 100))  # 边缘深色
        
        self.comet_nucleus.setBrush(QBrush(gradient))
        
        # 添加发光效果
        glow_effect = QGraphicsDropShadowEffect()
        glow_effect.setBlurRadius(nucleus_size)
        glow_effect.setColor(QColor(180, 200, 255, 100))
        glow_effect.setOffset(0, 0)
        self.comet_nucleus.setGraphicsEffect(glow_effect)
        
        self.scene.addItem(self.comet_nucleus)
        
        # 创建彗核名称标签
        self.comet_name = QGraphicsTextItem(self.comet_data['name'])
        self.comet_name.setFont(QFont("SimHei", 10))
        self.comet_name.setDefaultTextColor(QColor(255, 255, 255))
        self.scene.addItem(self.comet_name)
        
        # 初始化彗尾点列表
        self.comet_trail = []
        
        # 彗尾路径
        self.comet_tail = QGraphicsPathItem()
        self.scene.addItem(self.comet_tail)
        
    def update_animation(self):
        if not self.paused:
            self.current_time += 0.01 * self.speed_factor
            
            # 计算彗星在轨道上的位置（使用开普勒定律）
            # 计算偏近点角E
            mean_anomaly = 2 * np.pi * self.current_time / self.comet_data['period']
            # 使用迭代法求解开普勒方程 E - e*sin(E) = M
            E = mean_anomaly  # 初始猜测值
            for _ in range(10):  # 迭代10次
                E = mean_anomaly + self.comet_data['eccentricity'] * np.sin(E)
            
            # 计算真近点角v和距离r
            v = 2 * np.arctan2(np.sqrt(1 + self.comet_data['eccentricity']) * np.sin(E/2), 
                              np.sqrt(1 - self.comet_data['eccentricity']) * np.cos(E/2))
            r = self.comet_data['semi_major_axis'] * (1 - self.comet_data['eccentricity']**2) / (1 + self.comet_data['eccentricity'] * np.cos(v))
            
            # 转换为3D坐标
            inclination_rad = np.radians(self.comet_data['inclination'])
            x = r * self.scale_factor * np.cos(v)
            y = r * self.scale_factor * np.sin(v) * np.cos(inclination_rad)
            z = r * self.scale_factor * np.sin(v) * np.sin(inclination_rad)
            
            # 保存当前位置用于彗尾
            self.comet_trail.append((x, y, z))
            
            # 限制彗尾长度
            if len(self.comet_trail) > self.max_trail_length:
                self.comet_trail.pop(0)
            
            # 更新彗星位置
            self.comet_nucleus.setPos(x, y)
            
            # 更新彗星名称位置
            self.comet_name.setPos(x + 20, y - 10)
            
            # 更新彗尾
            self.update_comet_tail()
    
    def update_comet_tail(self):
        if len(self.comet_trail) < 2:
            return
            
        # 创建彗尾路径
        path = QPainterPath()
        
        # 彗尾由多条曲线组成，模拟尘埃尾和离子尾的效果
        center_line = QPainterPath()
        center_line.moveTo(self.comet_trail[-1][0], self.comet_trail[-1][1])
        
        # 计算彗尾方向（与彗星运动方向相反）
        dx = self.comet_trail[-1][0] - self.comet_trail[-2][0]
        dy = self.comet_trail[-1][1] - self.comet_trail[-2][1]
        length = np.sqrt(dx*dx + dy*dy)
        if length > 0:
            dx /= length
            dy /= length
            # 垂直于运动方向的向量，用于彗尾的宽度
            perp_dx = -dy
            perp_dy = dx
        
        # 构建彗尾路径
        for i in range(len(self.comet_trail) - 1, 0, -1):
            # 彗尾宽度随距离增加而增加
            width_factor = 1.0 - i / len(self.comet_trail)
            tail_width = 5 + width_factor * 20
            
            # 彗尾透明度随距离增加而降低
            alpha = 255 * (1 - width_factor * 0.8)
            
            # 彗尾颜色渐变（蓝色到透明）
            color = QColor(100, 150, 255, int(alpha))
            
            # 彗尾由多个点组成，向运动反方向延伸
            current_x, current_y, _ = self.comet_trail[i]
            prev_x, prev_y, _ = self.comet_trail[max(0, i-1)]
            
            # 添加到中心线
            center_line.lineTo(current_x, current_y)
            
            # 计算彗尾边缘点
            if i < len(self.comet_trail) - 1:
                # 彗尾的宽度和透明度随距离增加
                tail_width = 3 + (len(self.comet_trail) - i) * 0.3
                alpha = 255 - (len(self.comet_trail) - i) * 2
                
                # 彗尾的颜色渐变
                r = 100 + (len(self.comet_trail) - i) * 1.5
                g = 150 + (len(self.comet_trail) - i) * 0.5
                b = 255
                
                # 限制颜色范围
                r = min(255, max(0, r))
                g = min(255, max(0, g))
                b = min(255, max(0, b))
                
                # 创建彗尾的线段
                pen = QPen(QColor(int(r), int(g), int(b), int(alpha)), tail_width)
                line = QGraphicsLineItem(current_x, current_y, prev_x, prev_y)
                line.setPen(pen)
                
                # 替换旧的彗尾线段
                if hasattr(self, f"tail_line_{i}"):
                    self.scene.removeItem(getattr(self, f"tail_line_{i}"))
                setattr(self, f"tail_line_{i}", line)
                self.scene.addItem(line)
        
        # 设置彗尾路径
        self.comet_tail.setPath(center_line)
        
        # 彗尾的笔刷（中心线）
        pen = QPen(QColor(150, 200, 255, 150), 2)
        self.comet_tail.setPen(pen)
    
    def toggle_pause(self):
        self.paused = not self.paused
        self.pause_button.setText("继续" if self.paused else "暂停")
    
    def reset_simulation(self):
        self.current_time = 0
        self.paused = False
        self.pause_button.setText("暂停")
        
        # 清除彗尾
        self.comet_trail = []
        
        # 移除所有彗尾线段
        for i in range(self.max_trail_length):
            if hasattr(self, f"tail_line_{i}"):
                self.scene.removeItem(getattr(self, f"tail_line_{i}"))
    
    def update_speed(self):
        # 将滑块值(1-100)映射到速度因子(0.1-10)
        self.speed_factor = self.speed_slider.value() / 10.0
    
    def update_tail_length(self):
        # 更新彗尾最大长度
        self.max_trail_length = self.tail_slider.value()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # 设置全局字体以确保中文显示正常
    font = QFont("SimHei")
    app.setFont(font)
    
    window = HalleyCometSimulation()
    window.show()
    sys.exit(app.exec_())    