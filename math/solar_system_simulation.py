import sys
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.animation import FuncAnimation
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib import cm
import matplotlib.colors as mcolors
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QSlider, QPushButton, QComboBox,
                            QGroupBox, QGridLayout, QSplitter, QSizePolicy)  # 添加QSizePolicy导入
from PyQt5.QtCore import Qt, pyqtSignal, QThread, pyqtSlot
from PyQt5.QtGui import QFont
import random

# 3D 可视化：使用 matplotlib 的 3D 绘图功能展示地球、太阳和月亮的运动
# 真实的物理模型：考虑了天体的轨道半径、周期和倾角
# 交互式控制：
# 可调整模拟速度
# 可暂停 / 开始 / 重置模拟
# 可选择显示 / 隐藏轨道、天体名称和星空背景
# 星空背景：随机生成大量星星，创造真实的宇宙环境
# 实时信息显示：显示各天体的当前位置坐标
# 你可以通过左侧控制面板调整各种参数，观察太阳系中这三个主要天体的运动关系。程序中使用了合理的比例和轨道参数，使模拟效果尽可能接近真实情况。

# 设置中文字体支持
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC", "sans-serif"]
plt.rcParams["axes.unicode_minus"] = False  # 正确显示负号

class MplCanvas(FigureCanvas):
    """Matplotlib画布，用于在Qt中显示3D图形"""
    def __init__(self, parent=None, width=8, height=6, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111, projection='3d')
        super(MplCanvas, self).__init__(self.fig)
        self.setParent(parent)
        
        # 设置大小策略
        policy = QSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setSizePolicy(policy)
        FigureCanvas.updateGeometry(self)

class CelestialBody:
    """天体类，用于表示太阳系中的天体"""
    def __init__(self, name, radius, color, orbit_radius, orbit_period, tilt=0):
        self.name = name
        self.radius = radius
        self.color = color
        self.orbit_radius = orbit_radius
        self.orbit_period = orbit_period
        self.tilt = tilt  # 轨道倾角
        self.position = [orbit_radius, 0, 0]  # 初始位置
        self.orbit_points = None  # 存储轨道点
        
    def calculate_position(self, time):
        """根据时间计算天体在轨道上的位置"""
        angle = 2 * np.pi * time / self.orbit_period
        x = self.orbit_radius * np.cos(angle)
        y = self.orbit_radius * np.sin(angle)
        z = self.orbit_radius * np.sin(self.tilt) * np.sin(angle)  # 考虑轨道倾角
        self.position = [x, y, z]
        return x, y, z
    
    def calculate_orbit(self, num_points=360):
        """计算完整的轨道"""
        times = np.linspace(0, self.orbit_period, num_points)
        x_points = np.zeros(num_points)
        y_points = np.zeros(num_points)
        z_points = np.zeros(num_points)
        
        for i, t in enumerate(times):
            x, y, z = self.calculate_position(t)
            x_points[i] = x
            y_points[i] = y
            z_points[i] = z
            
        self.orbit_points = (x_points, y_points, z_points)
        return x_points, y_points, z_points

class SolarSystemSimulation(QMainWindow):
    """太阳系模拟器主窗口"""
    def __init__(self):
        super(SolarSystemSimulation, self).__init__()
        
        self.setWindowTitle("太阳系天体运动模拟器")
        self.setGeometry(100, 100, 1200, 800)
        
        # 模拟参数
        self.time = 0  # 当前时间
        self.speed_factor = 1  # 模拟速度因子
        self.animation_running = False  # 动画状态
        self.show_orbits = True  # 是否显示轨道
        self.show_names = True  # 是否显示天体名称
        self.show_stars = True  # 是否显示星空背景
        
        # 创建天体
        self.sun = CelestialBody("太阳", 10, "yellow", 0, 1, 0)
        self.earth = CelestialBody("地球", 5, "blue", 50, 365, 0.4)  # 倾角约23.5度
        self.moon = CelestialBody("月球", 2, "gray", 12, 29.5, 0.2)  # 倾角约5度
        
        # 计算轨道
        self.sun.calculate_orbit()
        self.earth.calculate_orbit()
        self.moon.calculate_orbit()
        
        # 创建主布局
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QHBoxLayout(self.central_widget)
        
        # 创建左侧控制面板
        self.control_panel = QWidget()
        self.control_layout = QVBoxLayout(self.control_panel)
        self.control_panel.setMaximumWidth(300)
        
        # 添加模拟控制
        self.simulation_group = QGroupBox("模拟控制")
        self.simulation_layout = QVBoxLayout(self.simulation_group)
        
        self.speed_label = QLabel(f"模拟速度: {self.speed_factor}x")
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setMinimum(1)
        self.speed_slider.setMaximum(20)
        self.speed_slider.setValue(1)
        self.speed_slider.valueChanged.connect(self.update_speed)
        
        self.start_stop_button = QPushButton("开始模拟")
        self.start_stop_button.clicked.connect(self.toggle_simulation)
        
        self.reset_button = QPushButton("重置模拟")
        self.reset_button.clicked.connect(self.reset_simulation)
        
        self.simulation_layout.addWidget(self.speed_label)
        self.simulation_layout.addWidget(self.speed_slider)
        self.simulation_layout.addWidget(self.start_stop_button)
        self.simulation_layout.addWidget(self.reset_button)
        
        self.control_layout.addWidget(self.simulation_group)
        
        # 添加显示选项
        self.display_group = QGroupBox("显示选项")
        self.display_layout = QVBoxLayout(self.display_group)
        
        self.orbits_checkbox = QPushButton("显示轨道")
        self.orbits_checkbox.setCheckable(True)
        self.orbits_checkbox.setChecked(self.show_orbits)
        self.orbits_checkbox.clicked.connect(self.toggle_orbits)
        
        self.names_checkbox = QPushButton("显示名称")
        self.names_checkbox.setCheckable(True)
        self.names_checkbox.setChecked(self.show_names)
        self.names_checkbox.clicked.connect(self.toggle_names)
        
        self.stars_checkbox = QPushButton("显示星空")
        self.stars_checkbox.setCheckable(True)
        self.stars_checkbox.setChecked(self.show_stars)
        self.stars_checkbox.clicked.connect(self.toggle_stars)
        
        self.display_layout.addWidget(self.orbits_checkbox)
        self.display_layout.addWidget(self.names_checkbox)
        self.display_layout.addWidget(self.stars_checkbox)
        
        self.control_layout.addWidget(self.display_group)
        
        # 添加信息显示
        self.info_group = QGroupBox("天体信息")
        self.info_layout = QVBoxLayout(self.info_group)
        
        self.sun_info = QLabel("太阳: 位置 (0, 0, 0)")
        self.earth_info = QLabel("地球: 位置 (50, 0, 0)")
        self.moon_info = QLabel("月球: 位置 (62, 0, 0)")
        
        self.info_layout.addWidget(self.sun_info)
        self.info_layout.addWidget(self.earth_info)
        self.info_layout.addWidget(self.moon_info)
        
        self.control_layout.addWidget(self.info_group)
        
        self.control_layout.addStretch(1)
        
        # 创建右侧3D绘图区域
        self.canvas = MplCanvas(self, width=8, height=6, dpi=100)
        
        # 添加分割器
        self.splitter = QSplitter(Qt.Horizontal)
        self.splitter.addWidget(self.control_panel)
        self.splitter.addWidget(self.canvas)
        self.splitter.setSizes([300, 900])
        
        self.main_layout.addWidget(self.splitter)
        
        # 初始化星空背景
        self.stars = self.create_stars(1000)
        
        # 初始化图形
        self.init_plot()
        
        # 创建动画
        self.animation = FuncAnimation(self.canvas.fig, self.update, interval=50, blit=False)
        
    def init_plot(self):
        """初始化3D图形"""
        self.canvas.axes.clear()
        
        # 设置坐标轴范围
        max_range = max(self.earth.orbit_radius, self.moon.orbit_radius * 5)
        self.canvas.axes.set_xlim([-max_range, max_range])
        self.canvas.axes.set_ylim([-max_range, max_range])
        self.canvas.axes.set_zlim([-max_range, max_range])
        
        # 设置背景色为黑色
        self.canvas.axes.set_facecolor('black')
        self.canvas.fig.set_facecolor('black')
        
        # 隐藏坐标轴
        self.canvas.axes.axis('off')
        
        # 设置标题
        self.canvas.axes.set_title("太阳系天体运动模拟", color='white')
        
        # 绘制星空背景
        if self.show_stars:
            self.draw_stars()
        
        # 绘制轨道
        if self.show_orbits:
            self.draw_orbits()
        
        # 绘制天体
        self.draw_celestial_bodies()
        
        # 设置视角
        self.canvas.axes.view_init(elev=30, azim=45)
        
        self.canvas.draw()
    
    def create_stars(self, num_stars):
        """创建星空背景"""
        max_range = max(self.earth.orbit_radius, self.moon.orbit_radius * 5) * 1.5
        stars = {
            'x': np.random.uniform(-max_range, max_range, num_stars),
            'y': np.random.uniform(-max_range, max_range, num_stars),
            'z': np.random.uniform(-max_range, max_range, num_stars),
            'size': np.random.uniform(1, 5, num_stars),
            'color': [random.choice(['white', 'lightblue', 'yellow', 'orange', 'red']) 
                     for _ in range(num_stars)]
        }
        return stars
    
    def draw_stars(self):
        """绘制星空背景"""
        self.canvas.axes.scatter(
            self.stars['x'], self.stars['y'], self.stars['z'],
            s=self.stars['size'], c=self.stars['color'], alpha=0.8
        )
    
    def draw_orbits(self):
        """绘制天体轨道"""
        # 地球轨道
        x_earth, y_earth, z_earth = self.earth.orbit_points
        self.canvas.axes.plot(x_earth, y_earth, z_earth, 'b-', alpha=0.3, linewidth=1)
        
        # 月球轨道（以地球为中心）
        x_moon, y_moon, z_moon = self.moon.orbit_points
        self.canvas.axes.plot(x_moon + self.earth.position[0], 
                             y_moon + self.earth.position[1], 
                             z_moon + self.earth.position[2], 
                             'gray', alpha=0.3, linewidth=1)
    
    def draw_celestial_bodies(self):
        """绘制天体"""
        # 太阳
        sun_x, sun_y, sun_z = self.sun.position
        self.canvas.axes.scatter(sun_x, sun_y, sun_z, s=self.sun.radius**2 * 10, 
                                c=self.sun.color, marker='o', label="太阳")
        
        # 地球
        earth_x, earth_y, earth_z = self.earth.position
        self.canvas.axes.scatter(earth_x, earth_y, earth_z, s=self.earth.radius**2 * 10, 
                                c=self.earth.color, marker='o', label="地球")
        
        # 月球
        moon_x, moon_y, moon_z = self.moon.position[0] + earth_x, self.moon.position[1] + earth_y, self.moon.position[2] + earth_z
        self.canvas.axes.scatter(moon_x, moon_y, moon_z, s=self.moon.radius**2 * 10, 
                                c=self.moon.color, marker='o', label="月球")
        
        # 添加天体名称
        if self.show_names:
            self.canvas.axes.text(sun_x, sun_y, sun_z, "太阳", color='white')
            self.canvas.axes.text(earth_x, earth_y, earth_z, "地球", color='white')
            self.canvas.axes.text(moon_x, moon_y, moon_z, "月球", color='white')
    
    def update(self, frame):
        """更新动画帧"""
        if self.animation_running:
            # 更新时间
            self.time += 1 * self.speed_factor
            
            # 更新地球位置
            earth_x, earth_y, earth_z = self.earth.calculate_position(self.time)
            
            # 更新月球位置（相对于地球）
            moon_rel_x, moon_rel_y, moon_rel_z = self.moon.calculate_position(self.time)
            moon_x = earth_x + moon_rel_x
            moon_y = earth_y + moon_rel_y
            moon_z = earth_z + moon_rel_z
            
            # 清除之前的图形
            self.canvas.axes.clear()
            
            # 设置坐标轴范围
            max_range = max(self.earth.orbit_radius, self.moon.orbit_radius * 5)
            self.canvas.axes.set_xlim([-max_range, max_range])
            self.canvas.axes.set_ylim([-max_range, max_range])
            self.canvas.axes.set_zlim([-max_range, max_range])
            
            # 设置背景色为黑色
            self.canvas.axes.set_facecolor('black')
            self.canvas.fig.set_facecolor('black')
            
            # 隐藏坐标轴
            self.canvas.axes.axis('off')
            
            # 设置标题
            self.canvas.axes.set_title("太阳系天体运动模拟", color='white')
            
            # 绘制星空背景
            if self.show_stars:
                self.draw_stars()
            
            # 绘制轨道
            if self.show_orbits:
                x_earth, y_earth, z_earth = self.earth.orbit_points
                self.canvas.axes.plot(x_earth, y_earth, z_earth, 'b-', alpha=0.3, linewidth=1)
                
                x_moon, y_moon, z_moon = self.moon.orbit_points
                self.canvas.axes.plot(x_moon + earth_x, y_moon + earth_y, z_moon + earth_z, 
                                     'gray', alpha=0.3, linewidth=1)
            
            # 绘制天体
            self.canvas.axes.scatter(self.sun.position[0], self.sun.position[1], self.sun.position[2], 
                                    s=self.sun.radius**2 * 10, c=self.sun.color, marker='o', label="太阳")
            
            self.canvas.axes.scatter(earth_x, earth_y, earth_z, 
                                    s=self.earth.radius**2 * 10, c=self.earth.color, marker='o', label="地球")
            
            self.canvas.axes.scatter(moon_x, moon_y, moon_z, 
                                    s=self.moon.radius**2 * 10, c=self.moon.color, marker='o', label="月球")
            
            # 添加天体名称
            if self.show_names:
                self.canvas.axes.text(self.sun.position[0], self.sun.position[1], self.sun.position[2], "太阳", color='white')
                self.canvas.axes.text(earth_x, earth_y, earth_z, "地球", color='white')
                self.canvas.axes.text(moon_x, moon_y, moon_z, "月球", color='white')
            
            # 设置视角
            self.canvas.axes.view_init(elev=30, azim=45 + self.time * 0.1)
            
            # 更新信息显示
            self.sun_info.setText(f"太阳: 位置 ({self.sun.position[0]:.2f}, {self.sun.position[1]:.2f}, {self.sun.position[2]:.2f})")
            self.earth_info.setText(f"地球: 位置 ({earth_x:.2f}, {earth_y:.2f}, {earth_z:.2f})")
            self.moon_info.setText(f"月球: 位置 ({moon_x:.2f}, {moon_y:.2f}, {moon_z:.2f})")
            
            self.canvas.draw()
        
        return self.canvas.axes,
    
    def update_speed(self, value):
        """更新模拟速度"""
        self.speed_factor = value / 10
        self.speed_label.setText(f"模拟速度: {self.speed_factor:.1f}x")
    
    def toggle_simulation(self):
        """切换模拟状态（开始/暂停）"""
        self.animation_running = not self.animation_running
        if self.animation_running:
            self.start_stop_button.setText("暂停模拟")
        else:
            self.start_stop_button.setText("开始模拟")
    
    def reset_simulation(self):
        """重置模拟"""
        self.time = 0
        self.init_plot()
    
    def toggle_orbits(self):
        """切换是否显示轨道"""
        self.show_orbits = not self.show_orbits
        self.update_plot()
    
    def toggle_names(self):
        """切换是否显示天体名称"""
        self.show_names = not self.show_names
        self.update_plot()
    
    def toggle_stars(self):
        """切换是否显示星空背景"""
        self.show_stars = not self.show_stars
        self.update_plot()
    
    def update_plot(self):
        """更新图形"""
        self.canvas.axes.clear()
        self.init_plot()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SolarSystemSimulation()
    window.show()
    sys.exit(app.exec_())    