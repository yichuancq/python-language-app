# import sys
# import numpy as np
# import matplotlib.pyplot as plt
# from matplotlib.figure import Figure
# from matplotlib.animation import FuncAnimation
# from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
# from matplotlib import cm
# import matplotlib.colors as mcolors
# from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
#                             QHBoxLayout, QLabel, QSlider, QPushButton, QComboBox,
#                             QGroupBox, QGridLayout, QSplitter, QSizePolicy)
# from PyQt5.QtCore import Qt, pyqtSignal, QThread, pyqtSlot
# from PyQt5.QtGui import QFont
# import random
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
                            QGroupBox, QGridLayout, QSplitter, QSizePolicy)
from PyQt5.QtCore import Qt, pyqtSignal, QThread, pyqtSlot
from PyQt5.QtGui import QFont
import random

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

class Nebula:
    """星云类，用于创建和渲染星云效果"""
    def __init__(self, center, radius, color_map, density=1000):
        self.center = center  # 星云中心
        self.radius = radius  # 星云半径
        self.color_map = color_map  # 星云颜色映射
        self.density = density  # 星云中的粒子密度
        self.particles = self.create_particles()  # 星云中的粒子
        
    def create_particles(self):
        """创建星云中的粒子"""
        # 使用球坐标系生成随机分布的粒子
        r = self.radius * np.random.power(2, self.density)  # 幂律分布，使中心更密集
        theta = np.random.uniform(0, np.pi, self.density)
        phi = np.random.uniform(0, 2 * np.pi, self.density)
        
        # 转换为笛卡尔坐标系
        x = r * np.sin(theta) * np.cos(phi) + self.center[0]
        y = r * np.sin(theta) * np.sin(phi) + self.center[1]
        z = r * np.cos(theta) + self.center[2]
        
        # 为每个粒子分配颜色和大小
        colors = self.color_map(np.random.rand(self.density))
        sizes = np.random.uniform(5, 20, self.density) * (1 - r/self.radius) ** 2
        
        return {
            'x': x,
            'y': y,
            'z': z,
            'colors': colors,
            'sizes': sizes
        }
    
    def draw(self, ax):
        """在3D轴上绘制星云"""
        ax.scatter(
            self.particles['x'], self.particles['y'], self.particles['z'],
            s=self.particles['sizes'], c=self.particles['colors'], alpha=0.5,
            edgecolors='none'
        )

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
        self.show_nebula = True  # 是否显示星云
        self.show_earth_day_night = True  # 是否显示地球昼夜
        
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
        
        self.nebula_checkbox = QPushButton("显示星云")
        self.nebula_checkbox.setCheckable(True)
        self.nebula_checkbox.setChecked(self.show_nebula)
        self.nebula_checkbox.clicked.connect(self.toggle_nebula)
        
        self.day_night_checkbox = QPushButton("显示地球昼夜")
        self.day_night_checkbox.setCheckable(True)
        self.day_night_checkbox.setChecked(self.show_earth_day_night)
        self.day_night_checkbox.clicked.connect(self.toggle_day_night)
        
        self.display_layout.addWidget(self.orbits_checkbox)
        self.display_layout.addWidget(self.names_checkbox)
        self.display_layout.addWidget(self.stars_checkbox)
        self.display_layout.addWidget(self.nebula_checkbox)
        self.display_layout.addWidget(self.day_night_checkbox)
        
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
        
        # 初始化星空背景 - 减少星星数量
        self.stars = self.create_stars(1500)
        
        # 创建星云
        self.nebulas = self.create_nebulas(3)
        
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
        
        # 绘制星云
        if self.show_nebula:
            self.draw_nebulas()
        
        # 绘制轨道
        if self.show_orbits:
            self.draw_orbits()
        
        # 绘制天体
        self.draw_celestial_bodies()
        
        # 设置视角
        self.canvas.axes.view_init(elev=30, azim=45)
        
        self.canvas.draw()
    
    def create_stars(self, num_stars):
        """创建星空背景 - 优化分布算法，减少星星数量"""
        max_range = max(self.earth.orbit_radius, self.moon.orbit_radius * 5) * 1.5
        
        # 使用更真实的星星分布算法
        # 创建两类星星：主要星星和背景星星
        main_stars = {
            'x': [],
            'y': [],
            'z': [],
            'size': [],
            'color': []
        }
        
        background_stars = {
            'x': [],
            'y': [],
            'z': [],
            'size': [],
            'color': []
        }
        
        # 银河系平面
        galactic_plane_thickness = max_range * 0.1
        
        # 生成主要星星（集中在银河系平面）
        main_star_count = int(num_stars * 0.4)
        for _ in range(main_star_count):
            # 更偏向于银河系平面
            z = np.random.normal(0, galactic_plane_thickness/3)
            if abs(z) > galactic_plane_thickness:
                continue  # 超出平面范围的点丢弃
            
            r = np.random.uniform(0.5, 1) * max_range
            theta = np.random.uniform(0, 2 * np.pi)
            
            x = r * np.cos(theta)
            y = r * np.sin(theta)
            
            # 星星大小和亮度分布
            magnitude = np.random.normal(2, 1)
            if magnitude < 0:
                magnitude = 0
                
            size = 8 - magnitude  # 星等越小，星星越亮越大
            
            # 根据星等选择颜色
            if magnitude < 1:
                color = random.choice(['white', 'lightblue'])
            elif magnitude < 2.5:
                color = 'white'
            else:
                color = random.choice(['yellow', 'orange'])
            
            main_stars['x'].append(x)
            main_stars['y'].append(y)
            main_stars['z'].append(z)
            main_stars['size'].append(size)
            main_stars['color'].append(color)
        
        # 生成背景星星（更随机分布）
        background_star_count = int(num_stars * 0.6)
        for _ in range(background_star_count):
            # 更均匀的分布，但仍偏向于银河系平面
            z_dist = np.random.normal(0, galactic_plane_thickness/2)
            if abs(z_dist) > galactic_plane_thickness * 1.5:
                z_dist = np.random.choice([-1, 1]) * galactic_plane_thickness * 1.5
            
            x = np.random.uniform(-max_range, max_range)
            y = np.random.uniform(-max_range, max_range)
            z = z_dist
            
            # 背景星星较小且均匀
            size = np.random.uniform(0.5, 2)
            
            background_stars['x'].append(x)
            background_stars['y'].append(y)
            background_stars['z'].append(z)
            background_stars['size'].append(size)
            background_stars['color'].append('white')
        
        return {
            'main': main_stars,
            'background': background_stars
        }
    
    def create_nebulas(self, num_nebulas):
        """创建多个星云"""
        max_range = max(self.earth.orbit_radius, self.moon.orbit_radius * 5) * 2
        nebulas = []
        
        # 预定义几种星云颜色映射
        color_maps = [
            cm.get_cmap('viridis'),
            cm.get_cmap('plasma'),
            cm.get_cmap('inferno'),
            cm.get_cmap('magma'),
            cm.get_cmap('cividis')
        ]
        
        for _ in range(num_nebulas):
            center = (
                np.random.uniform(-max_range, max_range),
                np.random.uniform(-max_range, max_range),
                np.random.uniform(-max_range, max_range)
            )
            radius = np.random.uniform(max_range * 0.3, max_range * 0.7)
            color_map = random.choice(color_maps)
            nebulas.append(Nebula(center, radius, color_map, density=5000))
            
        return nebulas
    
    def draw_stars(self):
        """绘制星空背景"""
        # 绘制背景星星
        self.canvas.axes.scatter(
            self.stars['background']['x'], 
            self.stars['background']['y'], 
            self.stars['background']['z'],
            s=self.stars['background']['size'], 
            c=self.stars['background']['color'], 
            alpha=0.5
        )
        
        # 绘制主要星星
        self.canvas.axes.scatter(
            self.stars['main']['x'], 
            self.stars['main']['y'], 
            self.stars['main']['z'],
            s=self.stars['main']['size'], 
            c=self.stars['main']['color'], 
            alpha=1.0
        )
    
    def draw_nebulas(self):
        """绘制所有星云"""
        for nebula in self.nebulas:
            nebula.draw(self.canvas.axes)
    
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
        
        # 为太阳添加光晕效果
        self.canvas.axes.scatter(sun_x, sun_y, sun_z, s=self.sun.radius**2 * 40, 
                                c='yellow', alpha=0.3, marker='o')
        
        # 太阳本体
        self.canvas.axes.scatter(sun_x, sun_y, sun_z, s=self.sun.radius**2 * 10, 
                                c=self.sun.color, marker='o', label="太阳")
        
        # 地球
        earth_x, earth_y, earth_z = self.earth.position
        
        if self.show_earth_day_night:
            # 计算地球朝向太阳的向量
            sun_direction = np.array([sun_x - earth_x, sun_y - earth_y, sun_z - earth_z])
            sun_direction = sun_direction / np.linalg.norm(sun_direction)
            
            # 创建地球球面网格
            u = np.linspace(0, 2 * np.pi, 100)
            v = np.linspace(0, np.pi, 100)
            x = self.earth.radius * np.outer(np.cos(u), np.sin(v))
            y = self.earth.radius * np.outer(np.sin(u), np.sin(v))
            z = self.earth.radius * np.outer(np.ones(np.size(u)), np.cos(v))
            
            # 计算每个点的法向量
            normals = np.array([x, y, z])
            
            # 计算每个点的光照强度 (dot product with sun direction)
            intensities = np.zeros_like(x)
            for i in range(x.shape[0]):
                for j in range(x.shape[1]):
                    normal = np.array([x[i,j], y[i,j], z[i,j]])
                    normal = normal / np.linalg.norm(normal)
                    intensities[i,j] = max(0, np.dot(normal, sun_direction))
            
            # 创建颜色映射
            colors = np.zeros((x.shape[0], x.shape[1], 4))  # RGBA
            
            # 白天部分 - 蓝色
            day_color = np.array([0.0, 0.4, 0.8, 1.0])  # 蓝色
            
            # 夜晚部分 - 深蓝色/黑色
            night_color = np.array([0.0, 0.0, 0.1, 1.0])  # 深蓝色
            
            # 基于光照强度混合颜色
            for i in range(x.shape[0]):
                for j in range(x.shape[1]):
                    # 白天和黑夜的过渡
                    if intensities[i,j] > 0.5:
                        # 白天
                        colors[i,j] = day_color
                    elif intensities[i,j] > 0.1:
                        # 黄昏/黎明
                        mix = (intensities[i,j] - 0.1) / 0.4
                        colors[i,j] = mix * day_color + (1 - mix) * night_color
                    else:
                        # 夜晚
                        colors[i,j] = night_color
            
            # 旋转地球以模拟自转
            rotation_angle = self.time * 2 * np.pi / 365 * 30  # 每天约30度
            rotation_matrix = np.array([
                [np.cos(rotation_angle), 0, np.sin(rotation_angle)],
                [0, 1, 0],
                [-np.sin(rotation_angle), 0, np.cos(rotation_angle)]
            ])
            
            # 应用旋转
            for i in range(x.shape[0]):
                for j in range(x.shape[1]):
                    point = np.array([x[i,j], y[i,j], z[i,j]])
                    rotated_point = rotation_matrix @ point
                    x[i,j], y[i,j], z[i,j] = rotated_point
            
            # 绘制地球
            self.canvas.axes.plot_surface(
                x + earth_x, y + earth_y, z + earth_z,
                rstride=4, cstride=4, facecolors=colors,
                linewidth=0, antialiased=True, alpha=1.0
            )
        else:
            # 简单版本 - 不显示昼夜
            self.canvas.axes.scatter(earth_x, earth_y, earth_z, s=self.earth.radius**2 * 10, 
                                    c=self.earth.color, marker='o', label="地球")
        
        # 月球
        moon_rel_x, moon_rel_y, moon_rel_z = self.moon.position
        moon_x = earth_x + moon_rel_x
        moon_y = earth_y + moon_rel_y
        moon_z = earth_z + moon_rel_z
        
        # 为月球添加简单的光照效果
        moon_sun_distance = np.sqrt((moon_x - sun_x)**2 + (moon_y - sun_y)**2 + (moon_z - sun_z)**2)
        earth_moon_distance = np.sqrt((moon_x - earth_x)**2 + (moon_y - earth_y)**2 + (moon_z - earth_z)**2)
        
        # 月球的光照强度 (简化模型)
        moon_illumination = min(1.0, 20 / moon_sun_distance)  # 距离太阳越远，光照越弱
        
        # 调整月球颜色
        moon_color = tuple([c * moon_illumination for c in mcolors.to_rgba(self.moon.color)])
        
        self.canvas.axes.scatter(moon_x, moon_y, moon_z, s=self.moon.radius**2 * 10, 
                                c=moon_color, marker='o', label="月球")
        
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
            
            # 绘制星云
            if self.show_nebula:
                self.draw_nebulas()
            
            # 绘制轨道
            if self.show_orbits:
                x_earth, y_earth, z_earth = self.earth.orbit_points
                self.canvas.axes.plot(x_earth, y_earth, z_earth, 'b-', alpha=0.3, linewidth=1)
                
                x_moon, y_moon, z_moon = self.moon.orbit_points
                self.canvas.axes.plot(x_moon + earth_x, y_moon + earth_y, z_moon + earth_z, 
                                     'gray', alpha=0.3, linewidth=1)
            
            # 绘制天体
            self.draw_celestial_bodies()
            
            # 设置视角，添加缓慢旋转效果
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
    
    def toggle_nebula(self):
        """切换是否显示星云"""
        self.show_nebula = not self.show_nebula
        self.update_plot()
    
    def toggle_day_night(self):
        """切换是否显示地球昼夜"""
        self.show_earth_day_night = not self.show_earth_day_night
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
# # 设置中文字体支持
# plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC", "sans-serif"]
# plt.rcParams["axes.unicode_minus"] = False  # 正确显示负号

# class MplCanvas(FigureCanvas):
#     """Matplotlib画布，用于在Qt中显示3D图形"""
#     def __init__(self, parent=None, width=8, height=6, dpi=100):
#         self.fig = Figure(figsize=(width, height), dpi=dpi)
#         self.axes = self.fig.add_subplot(111, projection='3d')
#         super(MplCanvas, self).__init__(self.fig)
#         self.setParent(parent)
        
#         # 设置大小策略
#         policy = QSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
#         self.setSizePolicy(policy)
#         FigureCanvas.updateGeometry(self)

# class CelestialBody:
#     """天体类，用于表示太阳系中的天体"""
#     def __init__(self, name, radius, color, orbit_radius, orbit_period, tilt=0):
#         self.name = name
#         self.radius = radius
#         self.color = color
#         self.orbit_radius = orbit_radius
#         self.orbit_period = orbit_period
#         self.tilt = tilt  # 轨道倾角
#         self.position = [orbit_radius, 0, 0]  # 初始位置
#         self.orbit_points = None  # 存储轨道点
        
#     def calculate_position(self, time):
#         """根据时间计算天体在轨道上的位置"""
#         angle = 2 * np.pi * time / self.orbit_period
#         x = self.orbit_radius * np.cos(angle)
#         y = self.orbit_radius * np.sin(angle)
#         z = self.orbit_radius * np.sin(self.tilt) * np.sin(angle)  # 考虑轨道倾角
#         self.position = [x, y, z]
#         return x, y, z
    
#     def calculate_orbit(self, num_points=360):
#         """计算完整的轨道"""
#         times = np.linspace(0, self.orbit_period, num_points)
#         x_points = np.zeros(num_points)
#         y_points = np.zeros(num_points)
#         z_points = np.zeros(num_points)
        
#         for i, t in enumerate(times):
#             x, y, z = self.calculate_position(t)
#             x_points[i] = x
#             y_points[i] = y
#             z_points[i] = z
            
#         self.orbit_points = (x_points, y_points, z_points)
#         return x_points, y_points, z_points

# class Nebula:
#     """星云类，用于创建和渲染星云效果"""
#     def __init__(self, center, radius, color_map, density=1000):
#         self.center = center  # 星云中心
#         self.radius = radius  # 星云半径
#         self.color_map = color_map  # 星云颜色映射
#         self.density = density  # 星云中的粒子密度
#         self.particles = self.create_particles()  # 星云中的粒子
        
#     def create_particles(self):
#         """创建星云中的粒子"""
#         # 使用球坐标系生成随机分布的粒子
#         r = self.radius * np.random.power(2, self.density)  # 幂律分布，使中心更密集
#         theta = np.random.uniform(0, np.pi, self.density)
#         phi = np.random.uniform(0, 2 * np.pi, self.density)
        
#         # 转换为笛卡尔坐标系
#         x = r * np.sin(theta) * np.cos(phi) + self.center[0]
#         y = r * np.sin(theta) * np.sin(phi) + self.center[1]
#         z = r * np.cos(theta) + self.center[2]
        
#         # 为每个粒子分配颜色和大小
#         colors = self.color_map(np.random.rand(self.density))
#         sizes = np.random.uniform(5, 20, self.density) * (1 - r/self.radius) ** 2
        
#         return {
#             'x': x,
#             'y': y,
#             'z': z,
#             'colors': colors,
#             'sizes': sizes
#         }
    
#     def draw(self, ax):
#         """在3D轴上绘制星云"""
#         ax.scatter(
#             self.particles['x'], self.particles['y'], self.particles['z'],
#             s=self.particles['sizes'], c=self.particles['colors'], alpha=0.5,
#             edgecolors='none'
#         )

# class SolarSystemSimulation(QMainWindow):
#     """太阳系模拟器主窗口"""
#     def __init__(self):
#         super(SolarSystemSimulation, self).__init__()
        
#         self.setWindowTitle("太阳系天体运动模拟器")
#         self.setGeometry(100, 100, 1200, 800)
        
#         # 模拟参数
#         self.time = 0  # 当前时间
#         self.speed_factor = 1  # 模拟速度因子
#         self.animation_running = False  # 动画状态
#         self.show_orbits = True  # 是否显示轨道
#         self.show_names = True  # 是否显示天体名称
#         self.show_stars = True  # 是否显示星空背景
#         self.show_nebula = True  # 是否显示星云
        
#         # 创建天体
#         self.sun = CelestialBody("太阳", 10, "yellow", 0, 1, 0)
#         self.earth = CelestialBody("地球", 5, "blue", 50, 365, 0.4)  # 倾角约23.5度
#         self.moon = CelestialBody("月球", 2, "gray", 12, 29.5, 0.2)  # 倾角约5度
        
#         # 计算轨道
#         self.sun.calculate_orbit()
#         self.earth.calculate_orbit()
#         self.moon.calculate_orbit()
        
#         # 创建主布局
#         self.central_widget = QWidget()
#         self.setCentralWidget(self.central_widget)
#         self.main_layout = QHBoxLayout(self.central_widget)
        
#         # 创建左侧控制面板
#         self.control_panel = QWidget()
#         self.control_layout = QVBoxLayout(self.control_panel)
#         self.control_panel.setMaximumWidth(300)
        
#         # 添加模拟控制
#         self.simulation_group = QGroupBox("模拟控制")
#         self.simulation_layout = QVBoxLayout(self.simulation_group)
        
#         self.speed_label = QLabel(f"模拟速度: {self.speed_factor}x")
#         self.speed_slider = QSlider(Qt.Horizontal)
#         self.speed_slider.setMinimum(1)
#         self.speed_slider.setMaximum(20)
#         self.speed_slider.setValue(1)
#         self.speed_slider.valueChanged.connect(self.update_speed)
        
#         self.start_stop_button = QPushButton("开始模拟")
#         self.start_stop_button.clicked.connect(self.toggle_simulation)
        
#         self.reset_button = QPushButton("重置模拟")
#         self.reset_button.clicked.connect(self.reset_simulation)
        
#         self.simulation_layout.addWidget(self.speed_label)
#         self.simulation_layout.addWidget(self.speed_slider)
#         self.simulation_layout.addWidget(self.start_stop_button)
#         self.simulation_layout.addWidget(self.reset_button)
        
#         self.control_layout.addWidget(self.simulation_group)
        
#         # 添加显示选项
#         self.display_group = QGroupBox("显示选项")
#         self.display_layout = QVBoxLayout(self.display_group)
        
#         self.orbits_checkbox = QPushButton("显示轨道")
#         self.orbits_checkbox.setCheckable(True)
#         self.orbits_checkbox.setChecked(self.show_orbits)
#         self.orbits_checkbox.clicked.connect(self.toggle_orbits)
        
#         self.names_checkbox = QPushButton("显示名称")
#         self.names_checkbox.setCheckable(True)
#         self.names_checkbox.setChecked(self.show_names)
#         self.names_checkbox.clicked.connect(self.toggle_names)
        
#         self.stars_checkbox = QPushButton("显示星空")
#         self.stars_checkbox.setCheckable(True)
#         self.stars_checkbox.setChecked(self.show_stars)
#         self.stars_checkbox.clicked.connect(self.toggle_stars)
        
#         self.nebula_checkbox = QPushButton("显示星云")
#         self.nebula_checkbox.setCheckable(True)
#         self.nebula_checkbox.setChecked(self.show_nebula)
#         self.nebula_checkbox.clicked.connect(self.toggle_nebula)
        
#         self.display_layout.addWidget(self.orbits_checkbox)
#         self.display_layout.addWidget(self.names_checkbox)
#         self.display_layout.addWidget(self.stars_checkbox)
#         self.display_layout.addWidget(self.nebula_checkbox)
        
#         self.control_layout.addWidget(self.display_group)
        
#         # 添加信息显示
#         self.info_group = QGroupBox("天体信息")
#         self.info_layout = QVBoxLayout(self.info_group)
        
#         self.sun_info = QLabel("太阳: 位置 (0, 0, 0)")
#         self.earth_info = QLabel("地球: 位置 (50, 0, 0)")
#         self.moon_info = QLabel("月球: 位置 (62, 0, 0)")
        
#         self.info_layout.addWidget(self.sun_info)
#         self.info_layout.addWidget(self.earth_info)
#         self.info_layout.addWidget(self.moon_info)
        
#         self.control_layout.addWidget(self.info_group)
        
#         self.control_layout.addStretch(1)
        
#         # 创建右侧3D绘图区域
#         self.canvas = MplCanvas(self, width=8, height=6, dpi=100)
        
#         # 添加分割器
#         self.splitter = QSplitter(Qt.Horizontal)
#         self.splitter.addWidget(self.control_panel)
#         self.splitter.addWidget(self.canvas)
#         self.splitter.setSizes([300, 900])
        
#         self.main_layout.addWidget(self.splitter)
        
#         # 初始化星空背景
#         self.stars = self.create_stars(3000)
        
#         # 创建星云
#         self.nebulas = self.create_nebulas(3)
        
#         # 初始化图形
#         self.init_plot()
        
#         # 创建动画
#         self.animation = FuncAnimation(self.canvas.fig, self.update, interval=50, blit=False)
        
#     def init_plot(self):
#         """初始化3D图形"""
#         self.canvas.axes.clear()
        
#         # 设置坐标轴范围
#         max_range = max(self.earth.orbit_radius, self.moon.orbit_radius * 5)
#         self.canvas.axes.set_xlim([-max_range, max_range])
#         self.canvas.axes.set_ylim([-max_range, max_range])
#         self.canvas.axes.set_zlim([-max_range, max_range])
        
#         # 设置背景色为黑色
#         self.canvas.axes.set_facecolor('black')
#         self.canvas.fig.set_facecolor('black')
        
#         # 隐藏坐标轴
#         self.canvas.axes.axis('off')
        
#         # 设置标题
#         self.canvas.axes.set_title("太阳系天体运动模拟", color='white')
        
#         # 绘制星空背景
#         if self.show_stars:
#             self.draw_stars()
        
#         # 绘制星云
#         if self.show_nebula:
#             self.draw_nebulas()
        
#         # 绘制轨道
#         if self.show_orbits:
#             self.draw_orbits()
        
#         # 绘制天体
#         self.draw_celestial_bodies()
        
#         # 设置视角
#         self.canvas.axes.view_init(elev=30, azim=45)
        
#         self.canvas.draw()
    
#     def create_stars(self, num_stars):
#         """创建星空背景"""
#         max_range = max(self.earth.orbit_radius, self.moon.orbit_radius * 5) * 1.5
        
#         # 创建两类星星：主要星星和背景星星
#         main_stars = {
#             'x': np.random.uniform(-max_range, max_range, int(num_stars * 0.3)),
#             'y': np.random.uniform(-max_range, max_range, int(num_stars * 0.3)),
#             'z': np.random.uniform(-max_range, max_range, int(num_stars * 0.3)),
#             'size': np.random.uniform(2, 8, int(num_stars * 0.3)),
#             'color': [random.choice(['white', 'lightblue', 'yellow', 'orange', 'red']) 
#                      for _ in range(int(num_stars * 0.3))]
#         }
        
#         background_stars = {
#             'x': np.random.uniform(-max_range, max_range, int(num_stars * 0.7)),
#             'y': np.random.uniform(-max_range, max_range, int(num_stars * 0.7)),
#             'z': np.random.uniform(-max_range, max_range, int(num_stars * 0.7)),
#             'size': np.random.uniform(0.5, 2, int(num_stars * 0.7)),
#             'color': ['white' for _ in range(int(num_stars * 0.7))]
#         }
        
#         return {
#             'main': main_stars,
#             'background': background_stars
#         }
    
#     def create_nebulas(self, num_nebulas):
#         """创建多个星云"""
#         max_range = max(self.earth.orbit_radius, self.moon.orbit_radius * 5) * 2
#         nebulas = []
        
#         # 预定义几种星云颜色映射
#         color_maps = [
#             cm.get_cmap('viridis'),
#             cm.get_cmap('plasma'),
#             cm.get_cmap('inferno'),
#             cm.get_cmap('magma'),
#             cm.get_cmap('cividis')
#         ]
        
#         for _ in range(num_nebulas):
#             center = (
#                 np.random.uniform(-max_range, max_range),
#                 np.random.uniform(-max_range, max_range),
#                 np.random.uniform(-max_range, max_range)
#             )
#             radius = np.random.uniform(max_range * 0.3, max_range * 0.7)
#             color_map = random.choice(color_maps)
#             nebulas.append(Nebula(center, radius, color_map, density=5000))
            
#         return nebulas
    
#     def draw_stars(self):
#         """绘制星空背景"""
#         # 绘制背景星星
#         self.canvas.axes.scatter(
#             self.stars['background']['x'], 
#             self.stars['background']['y'], 
#             self.stars['background']['z'],
#             s=self.stars['background']['size'], 
#             c=self.stars['background']['color'], 
#             alpha=0.5
#         )
        
#         # 绘制主要星星
#         self.canvas.axes.scatter(
#             self.stars['main']['x'], 
#             self.stars['main']['y'], 
#             self.stars['main']['z'],
#             s=self.stars['main']['size'], 
#             c=self.stars['main']['color'], 
#             alpha=1.0
#         )
    
#     def draw_nebulas(self):
#         """绘制所有星云"""
#         for nebula in self.nebulas:
#             nebula.draw(self.canvas.axes)
    
#     def draw_orbits(self):
#         """绘制天体轨道"""
#         # 地球轨道
#         x_earth, y_earth, z_earth = self.earth.orbit_points
#         self.canvas.axes.plot(x_earth, y_earth, z_earth, 'b-', alpha=0.3, linewidth=1)
        
#         # 月球轨道（以地球为中心）
#         x_moon, y_moon, z_moon = self.moon.orbit_points
#         self.canvas.axes.plot(x_moon + self.earth.position[0], 
#                              y_moon + self.earth.position[1], 
#                              z_moon + self.earth.position[2], 
#                              'gray', alpha=0.3, linewidth=1)
    
#     def draw_celestial_bodies(self):
#         """绘制天体"""
#         # 太阳
#         sun_x, sun_y, sun_z = self.sun.position
        
#         # 为太阳添加光晕效果
#         self.canvas.axes.scatter(sun_x, sun_y, sun_z, s=self.sun.radius**2 * 40, 
#                                 c='yellow', alpha=0.3, marker='o')
        
#         # 太阳本体
#         self.canvas.axes.scatter(sun_x, sun_y, sun_z, s=self.sun.radius**2 * 10, 
#                                 c=self.sun.color, marker='o', label="太阳")
        
#         # 地球
#         earth_x, earth_y, earth_z = self.earth.position
#         self.canvas.axes.scatter(earth_x, earth_y, earth_z, s=self.earth.radius**2 * 10, 
#                                 c=self.earth.color, marker='o', label="地球")
        
#         # 月球
#         moon_rel_x, moon_rel_y, moon_rel_z = self.moon.position
#         moon_x = earth_x + moon_rel_x
#         moon_y = earth_y + moon_rel_y
#         moon_z = earth_z + moon_rel_z
#         self.canvas.axes.scatter(moon_x, moon_y, moon_z, s=self.moon.radius**2 * 10, 
#                                 c=self.moon.color, marker='o', label="月球")
        
#         # 添加天体名称
#         if self.show_names:
#             self.canvas.axes.text(sun_x, sun_y, sun_z, "太阳", color='white')
#             self.canvas.axes.text(earth_x, earth_y, earth_z, "地球", color='white')
#             self.canvas.axes.text(moon_x, moon_y, moon_z, "月球", color='white')
    
#     def update(self, frame):
#         """更新动画帧"""
#         if self.animation_running:
#             # 更新时间
#             self.time += 1 * self.speed_factor
            
#             # 更新地球位置
#             earth_x, earth_y, earth_z = self.earth.calculate_position(self.time)
            
#             # 更新月球位置（相对于地球）
#             moon_rel_x, moon_rel_y, moon_rel_z = self.moon.calculate_position(self.time)
#             moon_x = earth_x + moon_rel_x
#             moon_y = earth_y + moon_rel_y
#             moon_z = earth_z + moon_rel_z
            
#             # 清除之前的图形
#             self.canvas.axes.clear()
            
#             # 设置坐标轴范围
#             max_range = max(self.earth.orbit_radius, self.moon.orbit_radius * 5)
#             self.canvas.axes.set_xlim([-max_range, max_range])
#             self.canvas.axes.set_ylim([-max_range, max_range])
#             self.canvas.axes.set_zlim([-max_range, max_range])
            
#             # 设置背景色为黑色
#             self.canvas.axes.set_facecolor('black')
#             self.canvas.fig.set_facecolor('black')
            
#             # 隐藏坐标轴
#             self.canvas.axes.axis('off')
            
#             # 设置标题
#             self.canvas.axes.set_title("太阳系天体运动模拟", color='white')
            
#             # 绘制星空背景
#             if self.show_stars:
#                 self.draw_stars()
            
#             # 绘制星云
#             if self.show_nebula:
#                 self.draw_nebulas()
            
#             # 绘制轨道
#             if self.show_orbits:
#                 x_earth, y_earth, z_earth = self.earth.orbit_points
#                 self.canvas.axes.plot(x_earth, y_earth, z_earth, 'b-', alpha=0.3, linewidth=1)
                
#                 x_moon, y_moon, z_moon = self.moon.orbit_points
#                 self.canvas.axes.plot(x_moon + earth_x, y_moon + earth_y, z_moon + earth_z, 
#                                      'gray', alpha=0.3, linewidth=1)
            
#             # 绘制天体
#             # 太阳光晕
#             self.canvas.axes.scatter(self.sun.position[0], self.sun.position[1], self.sun.position[2], 
#                                     s=self.sun.radius**2 * 40, c='yellow', alpha=0.3, marker='o')
            
#             # 太阳本体
#             self.canvas.axes.scatter(self.sun.position[0], self.sun.position[1], self.sun.position[2], 
#                                     s=self.sun.radius**2 * 10, c=self.sun.color, marker='o', label="太阳")
            
#             # 地球
#             self.canvas.axes.scatter(earth_x, earth_y, earth_z, 
#                                     s=self.earth.radius**2 * 10, c=self.earth.color, marker='o', label="地球")
            
#             # 月球
#             self.canvas.axes.scatter(moon_x, moon_y, moon_z, 
#                                     s=self.moon.radius**2 * 10, c=self.moon.color, marker='o', label="月球")
            
#             # 添加天体名称
#             if self.show_names:
#                 self.canvas.axes.text(self.sun.position[0], self.sun.position[1], self.sun.position[2], "太阳", color='white')
#                 self.canvas.axes.text(earth_x, earth_y, earth_z, "地球", color='white')
#                 self.canvas.axes.text(moon_x, moon_y, moon_z, "月球", color='white')
            
#             # 设置视角，添加缓慢旋转效果
#             self.canvas.axes.view_init(elev=30, azim=45 + self.time * 0.1)
            
#             # 更新信息显示
#             self.sun_info.setText(f"太阳: 位置 ({self.sun.position[0]:.2f}, {self.sun.position[1]:.2f}, {self.sun.position[2]:.2f})")
#             self.earth_info.setText(f"地球: 位置 ({earth_x:.2f}, {earth_y:.2f}, {earth_z:.2f})")
#             self.moon_info.setText(f"月球: 位置 ({moon_x:.2f}, {moon_y:.2f}, {moon_z:.2f})")
            
#             self.canvas.draw()
        
#         return self.canvas.axes,
    
#     def update_speed(self, value):
#         """更新模拟速度"""
#         self.speed_factor = value / 10
#         self.speed_label.setText(f"模拟速度: {self.speed_factor:.1f}x")
    
#     def toggle_simulation(self):
#         """切换模拟状态（开始/暂停）"""
#         self.animation_running = not self.animation_running
#         if self.animation_running:
#             self.start_stop_button.setText("暂停模拟")
#         else:
#             self.start_stop_button.setText("开始模拟")
    
#     def reset_simulation(self):
#         """重置模拟"""
#         self.time = 0
#         self.init_plot()
    
#     def toggle_orbits(self):
#         """切换是否显示轨道"""
#         self.show_orbits = not self.show_orbits
#         self.update_plot()
    
#     def toggle_names(self):
#         """切换是否显示天体名称"""
#         self.show_names = not self.show_names
#         self.update_plot()
    
#     def toggle_stars(self):
#         """切换是否显示星空背景"""
#         self.show_stars = not self.show_stars
#         self.update_plot()
    
#     def toggle_nebula(self):
#         """切换是否显示星云"""
#         self.show_nebula = not self.show_nebula
#         self.update_plot()
    
#     def update_plot(self):
#         """更新图形"""
#         self.canvas.axes.clear()
#         self.init_plot()

# if __name__ == "__main__":
#     app = QApplication(sys.argv)
#     window = SolarSystemSimulation()
#     window.show()
#     sys.exit(app.exec_())    