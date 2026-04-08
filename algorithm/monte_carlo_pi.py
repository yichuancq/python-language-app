import sys
import random
import math
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QPushButton, QSpinBox, 
                            QProgressBar, QTextEdit, QFrame)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QPainter, QColor, QPen

class MonteCarloThread(QThread):
    """蒙特卡罗模拟的工作线程"""
    update_signal = pyqtSignal(int, int, float)
    finished_signal = pyqtSignal(float, int)
    
    def __init__(self, total_points):
        super().__init__()
        self.total_points = total_points
        self.iterations = 100  # 将计算分成100次迭代，便于更新UI
        
    def run(self):
        points_inside = 0
        points_outside = 0
        
        # 每次迭代计算一部分点
        points_per_iteration = self.total_points // self.iterations
        
        for i in range(self.iterations):
            # 每次迭代计算points_per_iteration个点
            for _ in range(points_per_iteration):
                x = random.random()
                y = random.random()
                distance = math.sqrt(x**2 + y**2)
                if distance <= 1:
                    points_inside += 1
                else:
                    points_outside += 1
            
            # 计算当前的pi估计值
            total = points_inside + points_outside
            pi_estimate = 4 * points_inside / total if total > 0 else 0
            
            # 发送更新信号
            self.update_signal.emit(points_inside, points_outside, pi_estimate)
            
            # 更新进度
            progress = (i + 1) * 100 // self.iterations
            self.setProgress(progress)
        
        # 计算最终的pi估计值
        total = points_inside + points_outside
        final_pi = 4 * points_inside / total if total > 0 else 0
        self.finished_signal.emit(final_pi, total)

class VisualizationWidget(QWidget):
    """可视化随机点分布的Widget"""
    def __init__(self):
        super().__init__()
        self.points_inside = []
        self.points_outside = []
        self.setMinimumSize(400, 400)
        
    def add_point(self, x, y, is_inside):
        """添加一个点"""
        if is_inside:
            self.points_inside.append((x, y))
        else:
            self.points_outside.append((x, y))
        self.update()  # 重绘Widget
        
    def clear_points(self):
        """清除所有点"""
        self.points_inside = []
        self.points_outside = []
        self.update()
        
    def paintEvent(self, event):
        """绘制事件"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # 计算绘图区域
        size = min(self.width(), self.height())
        margin = 20
        rect_size = size - 2 * margin
        
        # 绘制正方形
        painter.drawRect(margin, margin, rect_size, rect_size)
        
        # 绘制圆形
        painter.drawEllipse(margin, margin, rect_size, rect_size)
        
        # 绘制点
        point_size = 2
        # 绘制圆内的点（红色）
        painter.setPen(QPen(QColor(255, 0, 0), point_size))
        for x, y in self.points_inside:
            px = margin + x * rect_size
            py = margin + y * rect_size
            painter.drawPoint(px, py)
            
        # 绘制圆外的点（蓝色）
        painter.setPen(QPen(QColor(0, 0, 255), point_size))
        for x, y in self.points_outside:
            px = margin + x * rect_size
            py = margin + y * rect_size
            painter.drawPoint(px, py)

class MainWindow(QMainWindow):
    """主窗口类"""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("蒙特卡罗法计算圆周率")
        self.setGeometry(100, 100, 800, 600)
        
        self.visualization_widget = VisualizationWidget()
        self.setup_ui()
        
        self.thread = None
        
    def setup_ui(self):
        """设置UI界面"""
        # 创建主Widget和布局
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # 顶部控制区域
        control_layout = QHBoxLayout()
        
        # 点数设置
        points_layout = QVBoxLayout()
        points_label = QLabel("模拟点数:")
        self.points_spinbox = QSpinBox()
        self.points_spinbox.setRange(1000, 1000000)
        self.points_spinbox.setValue(10000)
        self.points_spinbox.setSuffix(" 点")
        points_layout.addWidget(points_label)
        points_layout.addWidget(self.points_spinbox)
        
        # 按钮
        button_layout = QVBoxLayout()
        self.start_button = QPushButton("开始计算")
        self.start_button.clicked.connect(self.start_calculation)
        self.clear_button = QPushButton("清除")
        self.clear_button.clicked.connect(self.clear_all)
        button_layout.addWidget(self.start_button)
        button_layout.addWidget(self.clear_button)
        
        # 统计信息
        stats_layout = QVBoxLayout()
        self.inside_label = QLabel("圆内点数: 0")
        self.outside_label = QLabel("圆外点数: 0")
        self.total_label = QLabel("总点数: 0")
        self.pi_label = QLabel("π 估计值: ")
        stats_layout.addWidget(self.inside_label)
        stats_layout.addWidget(self.outside_label)
        stats_layout.addWidget(self.total_label)
        stats_layout.addWidget(self.pi_label)
        
        # 添加到控制布局
        control_layout.addLayout(points_layout)
        control_layout.addLayout(button_layout)
        control_layout.addLayout(stats_layout)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        
        # 结果文本
        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        self.result_text.setMinimumHeight(100)
        
        # 添加所有组件到主布局
        main_layout.addLayout(control_layout)
        main_layout.addWidget(self.visualization_widget)
        main_layout.addWidget(self.progress_bar)
        main_layout.addWidget(self.result_text)
        
        # 添加分割线
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        main_layout.insertWidget(1, line)
        
        line2 = QFrame()
        line2.setFrameShape(QFrame.HLine)
        line2.setFrameShadow(QFrame.Sunken)
        main_layout.insertWidget(4, line2)
        
    def start_calculation(self):
        """开始蒙特卡罗计算"""
        # 禁用开始按钮
        self.start_button.setEnabled(False)
        self.clear_button.setEnabled(False)
        
        # 清除之前的结果
        self.visualization_widget.clear_points()
        self.result_text.clear()
        
        # 获取点数
        total_points = self.points_spinbox.value()
        
        # 创建并启动线程
        self.thread = MonteCarloThread(total_points)
        self.thread.update_signal.connect(self.update_visualization)
        self.thread.finished_signal.connect(self.calculation_finished)
        self.thread.start()
        
    def update_visualization(self, inside, outside, pi):
        """更新可视化和统计信息"""
        # 随机添加一些点用于可视化（避免绘制过多点导致性能问题）
        if (inside + outside) % 100 == 0 or inside + outside < 1000:
            # 生成一个在圆内的点
            if inside > len(self.visualization_widget.points_inside):
                r = random.random()**0.5  # 半径，确保均匀分布
                theta = random.uniform(0, 2 * math.pi)  # 角度
                x = r * math.cos(theta)
                y = r * math.sin(theta)
                self.visualization_widget.add_point((x + 1) / 2, (y + 1) / 2, True)
                
            # 生成一个在圆外的点
            if outside > len(self.visualization_widget.points_outside):
                while True:
                    x = random.uniform(-1, 1)
                    y = random.uniform(-1, 1)
                    if x**2 + y**2 > 1:
                        self.visualization_widget.add_point((x + 1) / 2, (y + 1) / 2, False)
                        break
        
        # 更新统计信息
        total = inside + outside
        self.inside_label.setText(f"圆内点数: {inside}")
        self.outside_label.setText(f"圆外点数: {outside}")
        self.total_label.setText(f"总点数: {total}")
        self.pi_label.setText(f"π 估计值: {pi:.8f}")
        
        # 更新进度条
        progress = int(100 * total / self.points_spinbox.value())
        self.progress_bar.setValue(progress)
        
        # 在文本区域显示当前估计值
        self.result_text.append(f"总点数: {total}, π ≈ {pi:.8f}")
        # 滚动到底部
        self.result_text.moveCursor(self.result_text.textCursor().End)
        
    def calculation_finished(self, final_pi, total):
        """计算完成后的处理"""
        # 启用按钮
        self.start_button.setEnabled(True)
        self.clear_button.setEnabled(True)
        
        # 更新结果
        error = abs(final_pi - math.pi) / math.pi * 100
        self.result_text.append("\n--- 计算完成 ---")
        self.result_text.append(f"总点数: {total}")
        self.result_text.append(f"π 估计值: {final_pi:.10f}")
        self.result_text.append(f"实际π值: {math.pi:.10f}")
        self.result_text.append(f"相对误差: {error:.4f}%")
        
        # 滚动到底部
        self.result_text.moveCursor(self.result_text.textCursor().End)
        
        # 重置进度条
        self.progress_bar.setValue(100)
        
    def clear_all(self):
        """清除所有结果"""
        self.visualization_widget.clear_points()
        self.result_text.clear()
        self.inside_label.setText("圆内点数: 0")
        self.outside_label.setText("圆外点数: 0")
        self.total_label.setText("总点数: 0")
        self.pi_label.setText("π 估计值: ")
        self.progress_bar.setValue(0)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())    