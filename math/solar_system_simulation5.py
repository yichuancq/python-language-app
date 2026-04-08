
# import sys
# import random
# import numpy as np
# from PyQt5.QtWidgets import (QApplication, QMainWindow, QGraphicsScene, QGraphicsView, 
#                             QGraphicsEllipseItem, QGraphicsLineItem, QGraphicsTextItem,
#                             QGraphicsPathItem, QGraphicsDropShadowEffect, QGraphicsItemGroup,
#                             QWidget, QVBoxLayout, QHBoxLayout, QSlider, QPushButton, QLabel)
# from PyQt5.QtCore import Qt, QTimer, QPointF, QRectF, QPropertyAnimation, pyqtProperty, QObject
# from PyQt5.QtGui import (QPen, QBrush, QColor, QFont, QPainterPath, QPainter, 
#                         QLinearGradient, QRadialGradient, QConicalGradient, QTransform)

# # 为QGraphicsItem添加动画支持的包装类
# class AnimatedItem(QObject):
#     def __init__(self, item):
#         super().__init__()
#         self._item = item
        
#     def get_opacity(self):
#         return self._item.opacity()
        
#     def set_opacity(self, value):
#         self._item.setOpacity(value)
        
#     opacity = pyqtProperty(float, get_opacity, set_opacity)

# class SolarSystemSimulation(QMainWindow):
#     def __init__(self):
#         super().__init__()
        
#         # 设置窗口标题和大小
#         self.setWindowTitle("太阳系行星运动模拟")
#         self.setGeometry(100, 100, 1000, 800)
        
#         # 创建主部件和布局
#         central_widget = QWidget()
#         self.setCentralWidget(central_widget)
#         main_layout = QVBoxLayout(central_widget)
        
#         # 创建图形场景和视图
#         self.scene = QGraphicsScene()
#         self.scene.setSceneRect(-400, -400, 800, 800)
#         self.view = QGraphicsView(self.scene)
#         self.view.setRenderHint(QPainter.Antialiasing)
#         self.view.setStyleSheet("background-color: black;")
#         main_layout.addWidget(self.view)
        
#         # 创建控制面板
#         control_layout = QHBoxLayout()
        
#         # 暂停/继续按钮
#         self.pause_button = QPushButton("暂停")
#         self.pause_button.clicked.connect(self.toggle_pause)
#         control_layout.addWidget(self.pause_button)
        
#         # 重置按钮
#         self.reset_button = QPushButton("重置")
#         self.reset_button.clicked.connect(self.reset_simulation)
#         control_layout.addWidget(self.reset_button)
        
#         # 速度滑块
#         self.speed_label = QLabel("速度:")
#         control_layout.addWidget(self.speed_label)
        
#         self.speed_slider = QSlider(Qt.Horizontal)
#         self.speed_slider.setMinimum(1)
#         self.speed_slider.setMaximum(100)
#         self.speed_slider.setValue(50)
#         self.speed_slider.valueChanged.connect(self.update_speed)
#         control_layout.addWidget(self.speed_slider)
        
#         # 视角旋转滑块
#         self.tilt_label = QLabel("视角:")
#         control_layout.addWidget(self.tilt_label)
        
#         self.tilt_slider = QSlider(Qt.Horizontal)
#         self.tilt_slider.setMinimum(0)
#         self.tilt_slider.setMaximum(90)
#         self.tilt_slider.setValue(30)
#         self.tilt_slider.valueChanged.connect(self.update_tilt)
#         control_layout.addWidget(self.tilt_slider)
        
#         # 轨迹透明度滑块
#         self.trail_label = QLabel("轨迹透明度:")
#         control_layout.addWidget(self.trail_label)
        
#         self.trail_slider = QSlider(Qt.Horizontal)
#         self.trail_slider.setMinimum(50)
#         self.trail_slider.setMaximum(255)
#         self.trail_slider.setValue(150)
#         self.trail_slider.valueChanged.connect(self.update_trail_opacity)
#         control_layout.addWidget(self.trail_slider)
        
#         main_layout.addLayout(control_layout)
        
#         # 初始化数据
#         self.initialize_data()
        
#         # 创建太阳系
#         self.create_solar_system()
        
#         # 创建星空背景
#         self.create_starfield()
        
#         # 初始化动画
#         self.current_time = 0
#         self.paused = False
#         self.speed_factor = 1.0
#         self.tilt_angle = 30
#         self.trail_opacity = 150  # 轨迹默认透明度
        
#         # 创建定时器
#         self.timer = QTimer()
#         self.timer.timeout.connect(self.update_animation)
#         self.timer.start(20)  # 50 FPS
        
#     def initialize_data(self):
#         # 行星数据 (轨道半径, 公转周期, 名称, 颜色, 大小比例, 是否有光环)
#         self.planets_data = [
#             (0.39, 0.24, "水星", QColor(169, 169, 169), 0.38, False),  # 灰色
#             (0.72, 0.62, "金星", QColor(255, 165, 0), 0.95, False),    # 橙色
#             (1.0, 1.0, "地球", QColor(0, 0, 255), 1.0, False),          # 蓝色
#             (1.52, 1.88, "火星", QColor(255, 0, 0), 0.53, False),       # 红色
#             (5.2, 11.86, "木星", QColor(165, 42, 42), 11.2, False),     # 棕色
#             (9.54, 29.46, "土星", QColor(218, 165, 32), 9.45, True),    # 金色，带光环
#             (19.18, 84.01, "天王星", QColor(173, 216, 230), 4.0, False), # 浅蓝色
#             (30.07, 164.8, "海王星", QColor(0, 0, 139), 3.88, False)    # 深蓝色
#         ]
        
#         # 缩放因子，将天文单位转换为像素
#         self.scale_factor = 30
        
#         # 轨迹最大长度
#         self.max_trail_length = 300
        
#     def create_solar_system(self):
#         # 创建太阳（增强3D效果）
#         sun_size = 40
#         self.sun = QGraphicsEllipseItem(-sun_size/2, -sun_size/2, sun_size, sun_size)
        
#         # 创建太阳的径向渐变
#         gradient = QRadialGradient(QPointF(sun_size/4, sun_size/4), sun_size)
#         gradient.setColorAt(0, QColor(255, 255, 200))  # 中心亮黄色
#         gradient.setColorAt(0.5, QColor(255, 255, 0))   # 中间黄色
#         gradient.setColorAt(1, QColor(255, 165, 0, 100)) # 边缘橙色带透明度
        
#         self.sun.setBrush(QBrush(gradient))
        
#         # 添加发光效果
#         glow_effect = QGraphicsDropShadowEffect()
#         glow_effect.setBlurRadius(30)
#         glow_effect.setColor(QColor(255, 255, 0, 150))
#         glow_effect.setOffset(0, 0)
#         self.sun.setGraphicsEffect(glow_effect)
        
#         self.scene.addItem(self.sun)
        
#         # 创建行星和轨迹
#         self.planets = []
#         self.planet_trails = []
        
#         for data in self.planets_data:
#             radius, period, name, color, size, has_ring = data
            
#             # 创建行星组（包含行星和可能的光环）
#             planet_group = QGraphicsItemGroup()
            
#             # 创建行星（增强3D效果）
#             planet_size = size * 5
#             planet = QGraphicsEllipseItem(-planet_size/2, -planet_size/2, planet_size, planet_size)
            
#             # 为行星创建径向渐变，模拟光照效果
#             gradient = QRadialGradient(QPointF(planet_size/4, planet_size/4), planet_size)
#             light_color = color.lighter(130)
#             dark_color = color.darker(130)
            
#             gradient.setColorAt(0, light_color)  # 光照点（左上）
#             gradient.setColorAt(0.7, color)      # 中间颜色
#             gradient.setColorAt(1, dark_color)   # 阴影部分
            
#             planet.setBrush(QBrush(gradient))
            
#             # 添加阴影效果
#             shadow = QGraphicsDropShadowEffect()
#             shadow.setBlurRadius(planet_size/3)
#             shadow.setColor(QColor(0, 0, 0, 100))
#             shadow.setOffset(planet_size/8, planet_size/8)
#             planet.setGraphicsEffect(shadow)
            
#             planet_group.addToGroup(planet)
            
#             # 如果有光环，创建光环
#             if has_ring:
#                 ring_width = planet_size * 1.5
#                 ring_height = planet_size * 0.3
#                 ring = QGraphicsEllipseItem(-ring_width/2, -ring_height/2, ring_width, ring_height)
                
#                 # 创建光环渐变
#                 ring_gradient = QLinearGradient(-ring_width/2, 0, ring_width/2, 0)
#                 ring_color = QColor(218, 165, 32, 150)  # 半透明金色
#                 ring_gradient.setColorAt(0, ring_color)
#                 ring_gradient.setColorAt(0.5, QColor(218, 165, 32, 200))  # 中间更亮
#                 ring_gradient.setColorAt(1, ring_color)
                
#                 ring.setBrush(QBrush(ring_gradient))
#                 ring.setPen(QPen(Qt.NoPen))  # 无边框
                
#                 # 旋转光环以获得3D效果
#                 ring.setRotation(90)
#                 planet_group.addToGroup(ring)
            
#             # 设置行星组位置
#             planet_group.setPos(0, 0)
#             self.scene.addItem(planet_group)
            
#             # 创建行星名称标签
#             text = QGraphicsTextItem(name)
#             text.setFont(QFont("SimHei", 8))
#             text.setDefaultTextColor(color)
#             self.scene.addItem(text)
            
#             # 创建轨迹
#             trail = []
#             self.planet_trails.append(trail)
            
#             self.planets.append((planet_group, text, radius, period, name, has_ring))
    
#     def create_starfield(self):
#         # 创建随机分布的星星
#         num_stars = 300
#         self.animated_items = []  # 存储动画对象，防止被垃圾回收
        
#         for _ in range(num_stars):
#             x = random.randint(-400, 400)
#             y = random.randint(-400, 400)
#             size = random.uniform(0.5, 2)
#             brightness = random.randint(150, 255)
            
#             # 创建星星
#             star = QGraphicsEllipseItem(x, y, size, size)
            
#             # 随机闪烁效果
#             if random.random() > 0.8:
#                 star.setBrush(QBrush(QColor(255, 255, 255)))
                
#                 # 使用包装类支持属性动画
#                 animated_star = AnimatedItem(star)
#                 self.animated_items.append(animated_star)
                
#                 # 添加闪烁动画
#                 opacity_animation = QPropertyAnimation(animated_star, b"opacity")
#                 opacity_animation.setDuration(random.randint(1000, 3000))
#                 opacity_animation.setStartValue(0.5)
#                 opacity_animation.setEndValue(1.0)
#                 opacity_animation.setLoopCount(-1)  # 无限循环
#                 opacity_animation.start()
#             else:
#                 star.setBrush(QBrush(QColor(brightness, brightness, brightness)))
            
#             self.scene.addItem(star)
    
#     def update_animation(self):
#         if not self.paused:
#             self.current_time += 0.01 * self.speed_factor
            
#             # 更新行星位置
#             for i, (planet_group, text, radius, period, name, has_ring) in enumerate(self.planets):
#                 # 计算行星在轨道上的位置
#                 angle = 2 * np.pi * self.current_time / period
#                 x = radius * self.scale_factor * np.cos(angle)
#                 y = radius * self.scale_factor * np.sin(angle) * np.cos(np.radians(self.tilt_angle))
                
#                 # 更新行星位置
#                 planet_group.setPos(x, y)
                
#                 # 为行星添加自转效果
#                 planet_group.setRotation(self.current_time * 10 / period)
                
#                 # 更新行星名称位置
#                 text.setPos(x + 10, y - 5)
                
#                 # 更新轨迹
#                 trail = self.planet_trails[i]
#                 trail.append((x, y))
                
#                 # 限制轨迹长度
#                 if len(trail) > self.max_trail_length:
#                     trail.pop(0)
                
#                 # 绘制轨迹 - 使用白色虚线
#                 pen = QPen(QColor(255, 255, 255, self.trail_opacity), 0.8, Qt.DashLine)
#                 pen.setDashPattern([3, 3])  # 虚线样式：3像素实线，3像素空白
#                 path = QPainterPath()
                
#                 if trail:
#                     path.moveTo(trail[0][0], trail[0][1])
#                     for point in trail[1:]:
#                         path.lineTo(point[0], point[1])
                
#                 # 清除旧轨迹并添加新轨迹
#                 if hasattr(self, f"trail_item_{i}"):
#                     self.scene.removeItem(getattr(self, f"trail_item_{i}"))
                
#                 trail_item = QGraphicsPathItem(path)
#                 trail_item.setPen(pen)
#                 self.scene.addItem(trail_item)
#                 setattr(self, f"trail_item_{i}", trail_item)
    
#     def toggle_pause(self):
#         self.paused = not self.paused
#         self.pause_button.setText("继续" if self.paused else "暂停")
    
#     def reset_simulation(self):
#         self.current_time = 0
#         self.paused = False
#         self.pause_button.setText("暂停")
        
#         # 清除所有轨迹
#         for i in range(len(self.planets)):
#             self.planet_trails[i] = []
#             if hasattr(self, f"trail_item_{i}"):
#                 self.scene.removeItem(getattr(self, f"trail_item_{i}"))
    
#     def update_speed(self):
#         # 将滑块值(1-100)映射到速度因子(0.1-10)
#         self.speed_factor = self.speed_slider.value() / 10.0
    
#     def update_tilt(self):
#         # 更新视角倾斜角度
#         self.tilt_angle = self.tilt_slider.value()
    
#     def update_trail_opacity(self):
#         # 更新轨迹透明度
#         self.trail_opacity = self.trail_slider.value()
        
#         # 刷新所有轨迹以应用新的透明度
#         for i in range(len(self.planets)):
#             if hasattr(self, f"trail_item_{i}"):
#                 trail_item = getattr(self, f"trail_item_{i}")
#                 pen = trail_item.pen()
#                 pen.setColor(QColor(255, 255, 255, self.trail_opacity))
#                 trail_item.setPen(pen)

# if __name__ == "__main__":
#     app = QApplication(sys.argv)
    
#     # 设置全局字体以确保中文显示正常
#     font = QFont("SimHei")
#     app.setFont(font)
    
#     window = SolarSystemSimulation()
#     window.show()
#     sys.exit(app.exec_())           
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

class SolarSystemSimulation(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # 设置窗口标题和大小
        self.setWindowTitle("太阳系行星运动模拟")
        self.setGeometry(100, 100, 1000, 800)
        
        # 创建主部件和布局
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # 创建图形场景和视图
        self.scene = QGraphicsScene()
        self.scene.setSceneRect(-400, -400, 800, 800)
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
        
        # 视角旋转滑块
        self.tilt_label = QLabel("视角:")
        control_layout.addWidget(self.tilt_label)
        
        self.tilt_slider = QSlider(Qt.Horizontal)
        self.tilt_slider.setMinimum(0)
        self.tilt_slider.setMaximum(90)
        self.tilt_slider.setValue(30)
        self.tilt_slider.valueChanged.connect(self.update_tilt)
        control_layout.addWidget(self.tilt_slider)
        
        # 轨迹透明度滑块
        self.trail_label = QLabel("轨迹透明度:")
        control_layout.addWidget(self.trail_label)
        
        self.trail_slider = QSlider(Qt.Horizontal)
        self.trail_slider.setMinimum(50)
        self.trail_slider.setMaximum(255)
        self.trail_slider.setValue(150)
        self.trail_slider.valueChanged.connect(self.update_trail_opacity)
        control_layout.addWidget(self.trail_slider)
        
        # 3D效果滑块
        self.depth_label = QLabel("3D效果:")
        control_layout.addWidget(self.depth_label)
        
        self.depth_slider = QSlider(Qt.Horizontal)
        self.depth_slider.setMinimum(0)
        self.depth_slider.setMaximum(90)
        self.depth_slider.setValue(30)
        self.depth_slider.valueChanged.connect(self.update_depth)
        control_layout.addWidget(self.depth_slider)
        
        main_layout.addLayout(control_layout)
        
        # 初始化数据
        self.initialize_data()
        
        # 创建太阳系
        self.create_solar_system()
        
        # 创建星空背景
        self.create_starfield()
        
        # 初始化动画
        self.current_time = 0
        self.paused = False
        self.speed_factor = 1.0
        self.tilt_angle = 30
        self.trail_opacity = 150  # 轨迹默认透明度
        self.depth_factor = 30    # 3D效果因子
        
        # 创建定时器
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_animation)
        self.timer.start(20)  # 50 FPS
        
    def initialize_data(self):
        # 行星数据 (轨道半径, 公转周期, 名称, 颜色, 大小比例, 是否有光环, 轨道倾角)
        self.planets_data = [
            (0.39, 0.24, "水星", QColor(169, 169, 169), 0.38, False, 7.0),  # 灰色
            (0.72, 0.62, "金星", QColor(255, 165, 0), 0.95, False, 3.4),    # 橙色
            (1.0, 1.0, "地球", QColor(0, 0, 255), 1.2, False, 0.0),          # 蓝色 - 体积增大
            (1.52, 1.88, "火星", QColor(255, 0, 0), 0.53, False, 1.9),       # 红色
            (5.2, 11.86, "木星", QColor(165, 42, 42), 11.2, False, 1.3),     # 棕色
            (9.54, 29.46, "土星", QColor(218, 165, 32), 9.45, True, 2.5),    # 金色，带光环
            (19.18, 84.01, "天王星", QColor(173, 216, 230), 4.0, False, 0.8), # 浅蓝色
            (30.07, 164.8, "海王星", QColor(0, 0, 139), 3.88, False, 1.8)    # 深蓝色
        ]
        
        # 月球数据
        self.moon_data = (0.00257, 0.074, "月球", QColor(200, 200, 200), 0.34, False, 5.1)  # 增大月球体积
        
        # 缩放因子，将天文单位转换为像素
        self.scale_factor = 30
        
        # 轨迹最大长度
        self.max_trail_length = 300
        
    def create_solar_system(self):
        # 创建太阳（增强3D效果）
        sun_size = 40
        self.sun = QGraphicsEllipseItem(-sun_size/2, -sun_size/2, sun_size, sun_size)
        
        # 创建太阳的径向渐变
        gradient = QRadialGradient(QPointF(sun_size/4, sun_size/4), sun_size)
        gradient.setColorAt(0, QColor(255, 255, 200))  # 中心亮黄色
        gradient.setColorAt(0.5, QColor(255, 255, 0))   # 中间黄色
        gradient.setColorAt(1, QColor(255, 165, 0, 100)) # 边缘橙色带透明度
        
        self.sun.setBrush(QBrush(gradient))
        
        # 添加发光效果
        glow_effect = QGraphicsDropShadowEffect()
        glow_effect.setBlurRadius(30)
        glow_effect.setColor(QColor(255, 255, 0, 150))
        glow_effect.setOffset(0, 0)
        self.sun.setGraphicsEffect(glow_effect)
        
        self.scene.addItem(self.sun)
        
        # 创建行星和轨迹
        self.planets = []
        self.planet_trails = []
        self.moon = None
        
        for data in self.planets_data:
            radius, period, name, color, size, has_ring, inclination = data
            
            # 创建行星组（包含行星和可能的光环）
            planet_group = QGraphicsItemGroup()
            
            # 创建行星（增强3D效果）
            planet_size = size * 5
            planet = QGraphicsEllipseItem(-planet_size/2, -planet_size/2, planet_size, planet_size)
            
            # 为行星创建径向渐变，模拟光照效果
            gradient = QRadialGradient(QPointF(planet_size/4, planet_size/4), planet_size)
            light_color = color.lighter(130)
            dark_color = color.darker(130)
            
            gradient.setColorAt(0, light_color)  # 光照点（左上）
            gradient.setColorAt(0.7, color)      # 中间颜色
            gradient.setColorAt(1, dark_color)   # 阴影部分
            
            planet.setBrush(QBrush(gradient))
            
            # 添加阴影效果
            shadow = QGraphicsDropShadowEffect()
            shadow.setBlurRadius(planet_size/3)
            shadow.setColor(QColor(0, 0, 0, 100))
            shadow.setOffset(planet_size/8, planet_size/8)
            planet.setGraphicsEffect(shadow)
            
            planet_group.addToGroup(planet)
            
            # 如果有光环，创建光环
            if has_ring:
                ring_width = planet_size * 1.5
                ring_height = planet_size * 0.3
                ring = QGraphicsEllipseItem(-ring_width/2, -ring_height/2, ring_width, ring_height)
                
                # 创建光环渐变
                ring_gradient = QLinearGradient(-ring_width/2, 0, ring_width/2, 0)
                ring_color = QColor(218, 165, 32, 150)  # 半透明金色
                ring_gradient.setColorAt(0, ring_color)
                ring_gradient.setColorAt(0.5, QColor(218, 165, 32, 200))  # 中间更亮
                ring_gradient.setColorAt(1, ring_color)
                
                ring.setBrush(QBrush(ring_gradient))
                ring.setPen(QPen(Qt.NoPen))  # 无边框
                
                # 旋转光环以获得3D效果
                ring.setRotation(90)
                planet_group.addToGroup(ring)
            
            # 设置行星组位置
            planet_group.setPos(0, 0)
            self.scene.addItem(planet_group)
            
            # 创建行星名称标签
            text = QGraphicsTextItem(name)
            text.setFont(QFont("SimHei", 8))
            text.setDefaultTextColor(color)
            self.scene.addItem(text)
            
            # 创建轨迹
            trail = []
            self.planet_trails.append(trail)
            
            # 保存行星数据
            planet_data = {
                'group': planet_group,
                'text': text,
                'radius': radius,
                'period': period,
                'name': name,
                'has_ring': has_ring,
                'inclination': inclination,
                'planet': planet
            }
            
            self.planets.append(planet_data)
            
            # 特别处理地球，为其添加月球
            if name == "地球":
                self.create_moon(planet_group)
    
    def create_moon(self, earth_group):
        # 月球数据
        moon_radius, moon_period, moon_name, moon_color, moon_size, moon_has_ring, moon_inclination = self.moon_data
        
        # 创建月球组
        moon_group = QGraphicsItemGroup()
        
        # 创建月球
        moon_size = moon_size * 5
        moon = QGraphicsEllipseItem(-moon_size/2, -moon_size/2, moon_size, moon_size)
        
        # 为月球创建径向渐变
        gradient = QRadialGradient(QPointF(moon_size/4, moon_size/4), moon_size)
        light_color = moon_color.lighter(130)
        dark_color = moon_color.darker(130)
        
        gradient.setColorAt(0, light_color)
        gradient.setColorAt(0.7, moon_color)
        gradient.setColorAt(1, dark_color)
        
        moon.setBrush(QBrush(gradient))
        
        # 添加阴影效果
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(moon_size/3)
        shadow.setColor(QColor(0, 0, 0, 100))
        shadow.setOffset(moon_size/8, moon_size/8)
        moon.setGraphicsEffect(shadow)
        
        moon_group.addToGroup(moon)
        
        # 设置月球组初始位置
        moon_group.setPos(0, 0)
        earth_group.addToGroup(moon_group)
        
        # 创建月球名称标签
        text = QGraphicsTextItem(moon_name)
        text.setFont(QFont("SimHei", 6))
        text.setDefaultTextColor(moon_color)
        earth_group.addToGroup(text)
        
        # 保存月球数据
        self.moon = {
            'group': moon_group,
            'text': text,
            'radius': moon_radius,
            'period': moon_period,
            'name': moon_name,
            'has_ring': moon_has_ring,
            'inclination': moon_inclination,
            'moon': moon
        }
    
    def create_starfield(self):
        # 创建随机分布的星星
        num_stars = 300
        self.animated_items = []  # 存储动画对象，防止被垃圾回收
        
        for _ in range(num_stars):
            x = random.randint(-400, 400)
            y = random.randint(-400, 400)
            z = random.uniform(0, 1)  # 星星的Z轴深度
            size = random.uniform(0.5, 2) * (0.5 + z/2)  # 深度影响大小
            brightness = random.randint(150, 255)
            
            # 创建星星
            star = QGraphicsEllipseItem(x, y, size, size)
            
            # 深度影响亮度
            alpha = int(brightness * (0.5 + z/2))
            star.setBrush(QBrush(QColor(255, 255, 255, alpha)))
            
            # 随机闪烁效果
            if random.random() > 0.8:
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
    
    def update_animation(self):
        if not self.paused:
            self.current_time += 0.01 * self.speed_factor
            
            # 更新行星位置
            for i, planet_data in enumerate(self.planets):
                planet_group = planet_data['group']
                text = planet_data['text']
                radius = planet_data['radius']
                period = planet_data['period']
                inclination = planet_data['inclination']
                
                # 计算3D轨道位置
                angle = 2 * np.pi * self.current_time / period
                inclination_rad = np.radians(inclination)
                
                # 3D轨道计算
                x = radius * self.scale_factor * np.cos(angle)
                z = radius * self.scale_factor * np.sin(angle) * np.sin(inclination_rad) * (self.depth_factor / 90)
                y = radius * self.scale_factor * np.sin(angle) * np.cos(inclination_rad) * np.cos(np.radians(self.tilt_angle))
                
                # 更新行星位置
                planet_group.setPos(x, y)
                
                # 为行星添加自转效果
                planet_group.setRotation(self.current_time * 10 / period)
                
                # 更新行星名称位置
                text.setPos(x + 10, y - 5)
                
                # 更新轨迹
                trail = self.planet_trails[i]
                trail.append((x, y, z))
                
                # 限制轨迹长度
                if len(trail) > self.max_trail_length:
                    trail.pop(0)
                
                # 绘制轨迹 - 使用白色虚线，根据深度调整透明度
                pen = QPen(QColor(255, 255, 255, self.trail_opacity), 0.8, Qt.DashLine)
                pen.setDashPattern([3, 3])  # 虚线样式：3像素实线，3像素空白
                path = QPainterPath()
                
                if trail:
                    path.moveTo(trail[0][0], trail[0][1])
                    for point in trail[1:]:
                        # 根据Z轴位置调整Y轴，模拟深度
                        depth_factor = 1 - abs(point[2]) / (radius * self.scale_factor)
                        adjusted_y = point[1] * depth_factor
                        path.lineTo(point[0], adjusted_y)
                
                # 清除旧轨迹并添加新轨迹
                if hasattr(self, f"trail_item_{i}"):
                    self.scene.removeItem(getattr(self, f"trail_item_{i}"))
                
                trail_item = QGraphicsPathItem(path)
                trail_item.setPen(pen)
                self.scene.addItem(trail_item)
                setattr(self, f"trail_item_{i}", trail_item)
            
            # 更新月球位置
            if self.moon:
                earth_index = next((i for i, p in enumerate(self.planets) if p['name'] == "地球"), None)
                if earth_index is not None:
                    earth_pos = self.planets[earth_index]['group'].pos()
                    
                    moon_group = self.moon['group']
                    text = self.moon['text']
                    radius = self.moon['radius']
                    period = self.moon['period']
                    inclination = self.moon['inclination']
                    
                    # 计算月球绕地球的位置
                    angle = 2 * np.pi * self.current_time / period
                    inclination_rad = np.radians(inclination)
                    
                    # 3D轨道计算
                    x_moon = radius * self.scale_factor * 100 * np.cos(angle)  # 放大月球轨道
                    z_moon = radius * self.scale_factor * 100 * np.sin(angle) * np.sin(inclination_rad) * (self.depth_factor / 90)
                    y_moon = radius * self.scale_factor * 100 * np.sin(angle) * np.cos(inclination_rad) * np.cos(np.radians(self.tilt_angle))
                    
                    # 更新月球位置（相对于地球）
                    moon_group.setPos(x_moon, y_moon)
                    
                    # 更新月球名称位置
                    text.setPos(x_moon + 8, y_moon - 4)
    
    def toggle_pause(self):
        self.paused = not self.paused
        self.pause_button.setText("继续" if self.paused else "暂停")
    
    def reset_simulation(self):
        self.current_time = 0
        self.paused = False
        self.pause_button.setText("暂停")
        
        # 清除所有轨迹
        for i in range(len(self.planets)):
            self.planet_trails[i] = []
            if hasattr(self, f"trail_item_{i}"):
                self.scene.removeItem(getattr(self, f"trail_item_{i}"))
    
    def update_speed(self):
        # 将滑块值(1-100)映射到速度因子(0.1-10)
        self.speed_factor = self.speed_slider.value() / 10.0
    
    def update_tilt(self):
        # 更新视角倾斜角度
        self.tilt_angle = self.tilt_slider.value()
    
    def update_trail_opacity(self):
        # 更新轨迹透明度
        self.trail_opacity = self.trail_slider.value()
        
        # 刷新所有轨迹以应用新的透明度
        for i in range(len(self.planets)):
            if hasattr(self, f"trail_item_{i}"):
                trail_item = getattr(self, f"trail_item_{i}")
                pen = trail_item.pen()
                pen.setColor(QColor(255, 255, 255, self.trail_opacity))
                trail_item.setPen(pen)
    
    def update_depth(self):
        # 更新3D效果因子
        self.depth_factor = self.depth_slider.value()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # 设置全局字体以确保中文显示正常
    font = QFont("SimHei")
    app.setFont(font)
    
    window = SolarSystemSimulation()
    window.show()
    sys.exit(app.exec_())    