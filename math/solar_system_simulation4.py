import sys
import random
import numpy as np
from PyQt5.QtCore import Qt, QTimer, QPointF
from PyQt5.QtGui import QPen, QBrush, QColor, QFont, QPainterPath
from PyQt5.QtGui import QPen, QBrush, QColor, QFont, QPainterPath, QPainter

from PyQt5.QtWidgets import (QApplication, QMainWindow, QGraphicsScene, QGraphicsView, 
                            QGraphicsEllipseItem, QGraphicsLineItem, QGraphicsTextItem,
                            QGraphicsPathItem,  # 添加这一行
                            QSlider, QPushButton, QVBoxLayout, QHBoxLayout, QWidget, QLabel)
#太阳系行星运动模拟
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
        
        self.speed_label = QLabel("速度:")  # 修正：添加QLabel导入
        control_layout.addWidget(self.speed_label)
        
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setMinimum(1)
        self.speed_slider.setMaximum(100)
        self.speed_slider.setValue(50)
        self.speed_slider.valueChanged.connect(self.update_speed)
        control_layout.addWidget(self.speed_slider)
        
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
        
        # 创建定时器
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_animation)
        self.timer.start(20)  # 50 FPS
        
    def initialize_data(self):
        # 行星数据 (轨道半径, 公转周期, 名称, 颜色, 大小比例)
        self.planets_data = [
            (0.39, 0.24, "水星", QColor(169, 169, 169), 0.38),  # 灰色
            (0.72, 0.62, "金星", QColor(255, 165, 0), 0.95),    # 橙色
            (1.0, 1.0, "地球", QColor(0, 0, 255), 1.0),          # 蓝色
            (1.52, 1.88, "火星", QColor(255, 0, 0), 0.53),       # 红色
            (5.2, 11.86, "木星", QColor(165, 42, 42), 11.2),     # 棕色
            (9.54, 29.46, "土星", QColor(218, 165, 32), 9.45),   # 金色
            (19.18, 84.01, "天王星", QColor(173, 216, 230), 4.0), # 浅蓝色
            (30.07, 164.8, "海王星", QColor(0, 0, 139), 3.88)    # 深蓝色
        ]
        
        # 缩放因子，将天文单位转换为像素
        self.scale_factor = 30
        
        # 轨迹最大长度
        self.max_trail_length = 300
        
    def create_solar_system(self):
        # 创建太阳
        sun_size = 20
        self.sun = QGraphicsEllipseItem(-sun_size/2, -sun_size/2, sun_size, sun_size)
        self.sun.setBrush(QBrush(QColor(255, 255, 0)))  # 黄色
        self.scene.addItem(self.sun)
        
        # 创建行星和轨迹
        self.planets = []
        self.planet_trails = []
        
        for data in self.planets_data:
            radius, period, name, color, size = data
            
            # 创建行星
            planet_size = size * 3
            planet = QGraphicsEllipseItem(-planet_size/2, -planet_size/2, planet_size, planet_size)
            planet.setBrush(QBrush(color))
            planet.setPos(0, 0)
            self.scene.addItem(planet)
            
            # 创建行星名称标签
            text = QGraphicsTextItem(name)
            text.setFont(QFont("SimHei", 8))
            text.setDefaultTextColor(color)
            self.scene.addItem(text)
            
            # 创建轨迹
            trail = []
            self.planet_trails.append(trail)
            
            self.planets.append((planet, text, radius, period, name))
    
    def create_starfield(self):
        # 创建随机分布的星星
        num_stars = 200
        for _ in range(num_stars):
            x = random.randint(-400, 400)
            y = random.randint(-400, 400)
            size = random.uniform(0.5, 2)
            brightness = random.randint(150, 255)
            
            star = QGraphicsEllipseItem(x, y, size, size)
            star.setBrush(QBrush(QColor(brightness, brightness, brightness)))
            self.scene.addItem(star)
    
    def update_animation(self):
        if not self.paused:
            self.current_time += 0.01 * self.speed_factor
            
            # 更新行星位置
            for i, (planet, text, radius, period, name) in enumerate(self.planets):
                # 计算行星在轨道上的位置
                angle = 2 * np.pi * self.current_time / period
                x = radius * self.scale_factor * np.cos(angle)
                y = radius * self.scale_factor * np.sin(angle)
                
                # 更新行星位置
                planet.setPos(x, y)
                
                # 更新行星名称位置
                text.setPos(x + 10, y - 5)
                
                # 更新轨迹
                trail = self.planet_trails[i]
                trail.append((x, y))
                
                # 限制轨迹长度
                if len(trail) > self.max_trail_length:
                    trail.pop(0)
                
                # 绘制轨迹
                pen = QPen(self.planets[i][0].brush().color(), 0.5, Qt.SolidLine)
                path = QPainterPath()  # 修正：添加QPainterPath导入
                
                if trail:
                    path.moveTo(trail[0][0], trail[0][1])
                    for point in trail[1:]:
                        path.lineTo(point[0], point[1])
                
                # 清除旧轨迹并添加新轨迹
                if hasattr(self, f"trail_item_{i}"):
                    self.scene.removeItem(getattr(self, f"trail_item_{i}"))
                
                # trail_item = QGraphicsPathItem(path)
                trail_item = QGraphicsPathItem(path)  # 这行现在可以正常工作
                trail_item.setPen(pen)
                self.scene.addItem(trail_item)
                setattr(self, f"trail_item_{i}", trail_item)
    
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

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # 设置全局字体以确保中文显示正常
    font = QFont("SimHei")
    app.setFont(font)
    
    window = SolarSystemSimulation()
    window.show()
    sys.exit(app.exec_())    