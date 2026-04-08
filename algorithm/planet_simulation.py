import sys
import math
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QSlider, QComboBox, QPushButton)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QPointF
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QFont


class CelestialBody:
    """天体类，代表太阳系中的天体"""
    def __init__(self, name, radius, color, orbit_radius, orbit_period, parent=None):
        self.name = name           # 天体名称
        self.radius = radius       # 天体半径
        self.color = color         # 天体颜色
        self.orbit_radius = orbit_radius  # 轨道半径
        self.orbit_period = orbit_period  # 公转周期
        self.parent = parent       # 父天体
        self.angle = 0             # 当前角度位置
        
    def update_position(self, dt):
        """更新天体位置"""
        # 根据时间增量更新角度
        self.angle = (self.angle + 360 * dt / self.orbit_period) % 360
        
    def get_position(self):
        """获取天体在画布上的位置"""
        if self.parent:
            parent_pos = self.parent.get_position()
        else:
            parent_pos = QPointF(0, 0)
            
        # 计算相对于父天体的位置
        x = parent_pos.x() + self.orbit_radius * math.cos(math.radians(self.angle))
        y = parent_pos.y() + self.orbit_radius * math.sin(math.radians(self.angle))
        
        return QPointF(x, y)


class SolarSystemSimulation(QWidget):
    """太阳系模拟画布"""
    
    def __init__(self):
        super().__init__()
        self.init_solar_system()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_simulation)
        self.animation_speed = 1.0  # 默认速度
        self.orbit_style = Qt.SolidLine  # 默认实线轨道
        self.is_running = False
        self.scale_factor = 1.0
        self.setMinimumSize(600, 600)
        
    def init_solar_system(self):
        """初始化太阳系"""
        # 创建太阳 (不需要轨道，因为它是中心)
        self.sun = CelestialBody("Sun", 40, QColor(255, 255, 0), 0, 0)
        
        # 创建地球 (围绕太阳运行)
        self.earth = CelestialBody("Earth", 15, QColor(0, 0, 255), 150, 365, self.sun)
        
        # 创建月亮 (围绕地球运行)
        self.moon = CelestialBody("Moon", 8, QColor(200, 200, 200), 40, 28, self.earth)
        
        # 天体列表
        self.bodies = [self.sun, self.earth, self.moon]
        
    def start_simulation(self):
        """开始模拟"""
        if not self.is_running:
            self.timer.start(30)  # 每30毫秒更新一次
            self.is_running = True
            
    def stop_simulation(self):
        """停止模拟"""
        if self.is_running:
            self.timer.stop()
            self.is_running = False
            
    def set_speed(self, speed):
        """设置模拟速度"""
        self.animation_speed = speed / 10.0  # 将滑块值(0-100)转换为速度因子(0-10)
        
    def set_orbit_style(self, style):
        """设置轨道样式"""
        if style == "实线":
            self.orbit_style = Qt.SolidLine
        elif style == "虚线":
            self.orbit_style = Qt.DashLine
            
    def update_simulation(self):
        """更新模拟状态"""
        # 更新所有天体的位置
        dt = 1.0 * self.animation_speed  # 时间增量
        for body in self.bodies[1:]:  # 跳过太阳，因为它不动
            body.update_position(dt)
            
        # 重绘
        self.update()
        
    def wheelEvent(self, event):
        """鼠标滚轮事件 - 用于缩放"""
        delta = event.angleDelta().y()
        if delta > 0:
            self.scale_factor *= 1.1
        else:
            self.scale_factor *= 0.9
        self.update()
            
    def paintEvent(self, event):
        """绘制事件"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # 清除背景
        painter.fillRect(self.rect(), QColor(10, 10, 40))
        
        # 计算中心
        center_x = self.width() / 2
        center_y = self.height() / 2
        
        # 缩放
        painter.scale(self.scale_factor, self.scale_factor)
        painter.translate(center_x / self.scale_factor, center_y / self.scale_factor)
        
        # 绘制轨道
        self.draw_orbits(painter)
        
        # 绘制天体
        self.draw_bodies(painter)
        
        # 绘制文本信息
        painter.resetTransform()
        self.draw_info(painter)
        
    def draw_orbits(self, painter):
        """绘制天体轨道"""
        pen = QPen(QColor(100, 100, 150), 1, self.orbit_style)
        painter.setPen(pen)
        
        # 地球轨道
        painter.drawEllipse(-self.earth.orbit_radius, -self.earth.orbit_radius,
                           self.earth.orbit_radius * 2, self.earth.orbit_radius * 2)
        
        # 月球轨道 (以地球为中心)
        earth_pos = self.earth.get_position()
        painter.drawEllipse(
            int(earth_pos.x() - self.moon.orbit_radius),
            int(earth_pos.y() - self.moon.orbit_radius),
            self.moon.orbit_radius * 2,
            self.moon.orbit_radius * 2
        )
        
    def draw_bodies(self, painter):
        """绘制天体"""
        # 绘制太阳
        painter.setBrush(QBrush(self.sun.color))
        painter.drawEllipse(-self.sun.radius, -self.sun.radius, 
                           self.sun.radius * 2, self.sun.radius * 2)
        
        # 绘制地球
        earth_pos = self.earth.get_position()
        painter.setBrush(QBrush(self.earth.color))
        painter.drawEllipse(int(earth_pos.x() - self.earth.radius), 
                           int(earth_pos.y() - self.earth.radius),
                           self.earth.radius * 2, self.earth.radius * 2)
        
        # 绘制月球
        moon_pos = self.moon.get_position()
        painter.setBrush(QBrush(self.moon.color))
        painter.drawEllipse(int(moon_pos.x() - self.moon.radius), 
                           int(moon_pos.y() - self.moon.radius),
                           self.moon.radius * 2, self.moon.radius * 2)
        
    def draw_info(self, painter):
        """绘制信息文本"""
        font = QFont()
        font.setPointSize(12)
        painter.setFont(font)
        painter.setPen(QColor(255, 255, 255))
        
        # 绘制状态信息
        status = "运行中" if self.is_running else "已暂停"
        painter.drawText(20, 30, f"状态: {status}")
        painter.drawText(20, 60, f"速度: {self.animation_speed:.1f}x")
        painter.drawText(20, 90, f"轨道样式: {'实线' if self.orbit_style == Qt.SolidLine else '虚线'}")
        
        # 绘制操作提示
        painter.drawText(20, self.height() - 30, "鼠标滚轮: 缩放")


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("太阳系运行轨迹模拟")
        self.setGeometry(100, 100, 800, 700)
        
        # 创建中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QVBoxLayout(central_widget)
        
        # 创建模拟画布
        self.simulation = SolarSystemSimulation()
        main_layout.addWidget(self.simulation)
        
        # 创建控制面板
        control_panel = QWidget()
        control_layout = QHBoxLayout(control_panel)
        
        # 添加速度控制
        speed_layout = QVBoxLayout()
        speed_label = QLabel("速度控制:")
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setRange(1, 100)
        self.speed_slider.setValue(50)  # 默认中等速度
        self.speed_slider.valueChanged.connect(self.simulation.set_speed)
        speed_layout.addWidget(speed_label)
        speed_layout.addWidget(self.speed_slider)
        control_layout.addLayout(speed_layout)
        
        # 添加轨道样式选择
        orbit_layout = QVBoxLayout()
        orbit_label = QLabel("轨道样式:")
        self.orbit_combo = QComboBox()
        self.orbit_combo.addItems(["实线", "虚线"])
        self.orbit_combo.currentTextChanged.connect(self.simulation.set_orbit_style)
        orbit_layout.addWidget(orbit_label)
        orbit_layout.addWidget(self.orbit_combo)
        control_layout.addLayout(orbit_layout)
        
        # 添加控制按钮
        button_layout = QVBoxLayout()
        self.start_button = QPushButton("开始")
        self.start_button.clicked.connect(self.simulation.start_simulation)
        self.stop_button = QPushButton("暂停")
        self.stop_button.clicked.connect(self.simulation.stop_simulation)
        button_layout.addWidget(self.start_button)
        button_layout.addWidget(self.stop_button)
        control_layout.addLayout(button_layout)
        
        # 将控制面板添加到主布局
        main_layout.addWidget(control_panel)
        
        # 初始设置
        self.simulation.set_orbit_style("实线")
        self.simulation.set_speed(50)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())    