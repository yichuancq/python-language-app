import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QSlider, QFrame)
from PyQt5.QtCore import Qt, QPoint, QSize
from PyQt5.QtGui import QColor, QPainter, QBrush, QPen, QFont, QRegion

class CustomRoundedWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # 禁用系统标题栏并设置窗口透明
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        # 窗口属性
        self.round_radius = 20
        self.transparency = 0.95
        self.setWindowOpacity(self.transparency)
        
        # 拖动相关变量
        self.dragging = False
        self.drag_position = QPoint()
        
        # 创建UI
        self.setup_ui()
    
    def setup_ui(self):
        # 主窗口设置
        self.setMinimumSize(800, 600)
        self.setWindowTitle("自定义圆角窗口")
        
        # 中央部件 - 这个部件将包含所有内容
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(1, 1, 1, 1)  # 留出一点边距
        main_layout.setSpacing(0)
        
        # 内容容器 - 应用圆角样式到整个外部
        self.content_container = QFrame(self)
        self.content_container.setStyleSheet("""
            background-color: #f0f0f0; 
            border-radius: {}px;
        """.format(self.round_radius))
        
        container_layout = QVBoxLayout(self.content_container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)
        
        # 标题栏 - 现在是容器内部的一部分
        title_bar = QFrame(self.content_container)
        title_bar.setFixedHeight(35)
        title_bar.setStyleSheet("background-color: #333333;")
        
        title_bar_layout = QHBoxLayout(title_bar)
        title_bar_layout.setContentsMargins(10, 0, 10, 0)
        
        # 标题文本
        title_label = QLabel("自定义圆角窗口", self)
        title_label.setStyleSheet("color: white; font-weight: bold;")
        title_bar_layout.addWidget(title_label, alignment=Qt.AlignLeft)
        
        # 关闭按钮
        self.close_button = QPushButton("×", self)
        self.close_button.setFixedSize(25, 25)
        self.close_button.setStyleSheet("""
            QPushButton {background-color: #333333; color: white; border: none; font-size: 14px;}
            QPushButton:hover {background-color: #e74c3c;}
        """)
        self.close_button.clicked.connect(self.close)
        title_bar_layout.addWidget(self.close_button, alignment=Qt.AlignRight)
        
        # 内容区域
        content_widget = QWidget(self.content_container)
        content_widget.setStyleSheet("background-color: #f0f0f0;")
        
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(20, 20, 20, 20)
        
        # 消息标签
        message_label = QLabel("这是一个自定义圆角窗口", self)
        message_label.setStyleSheet("font-size: 16px;")
        message_label.setAlignment(Qt.AlignCenter)
        content_layout.addWidget(message_label)
        
        # 测试按钮
        test_button = QPushButton("测试按钮", self)
        test_button.clicked.connect(self.on_test_button_click)
        content_layout.addWidget(test_button, alignment=Qt.AlignCenter)
        content_layout.addStretch()
        
        # 控制面板
        control_widget = QWidget(self.content_container)
        control_widget.setStyleSheet("background-color: #e0e0e0;")
        control_widget.setFixedHeight(40)
        
        control_layout = QHBoxLayout(control_widget)
        control_layout.setContentsMargins(10, 0, 10, 0)
        
        # 圆角滑块
        radius_label = QLabel("圆角半径:", self)
        radius_label.setStyleSheet("color: #333333;")
        control_layout.addWidget(radius_label)
        
        self.radius_slider = QSlider(Qt.Horizontal, self)
        self.radius_slider.setRange(0, 50)
        self.radius_slider.setValue(self.round_radius)
        self.radius_slider.setFixedWidth(100)
        self.radius_slider.valueChanged.connect(self.set_round_radius)
        control_layout.addWidget(self.radius_slider)
        
        # 透明度滑块
        transparency_label = QLabel("透明度:", self)
        transparency_label.setStyleSheet("color: #333333;")
        control_layout.addWidget(transparency_label)
        
        self.transparency_slider = QSlider(Qt.Horizontal, self)
        self.transparency_slider.setRange(50, 100)
        self.transparency_slider.setValue(int(self.transparency * 100))
        self.transparency_slider.setFixedWidth(100)
        self.transparency_slider.valueChanged.connect(self.set_transparency)
        control_layout.addWidget(self.transparency_slider)
        
        control_layout.addStretch()
        
        # 添加所有部件到容器布局
        container_layout.addWidget(title_bar)
        container_layout.addWidget(content_widget, 1)
        container_layout.addWidget(control_widget)
        
        # 将容器添加到主布局
        main_layout.addWidget(self.content_container)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and event.y() <= 36:  # 调整范围以适应新布局
            self.dragging = True
            self.drag_position = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()
    
    def mouseMoveEvent(self, event):
        if Qt.LeftButton and self.dragging:
            self.move(event.globalPos() - self.drag_position)
            event.accept()
    
    def mouseReleaseEvent(self, event):
        self.dragging = False
        event.accept()
    
    def on_test_button_click(self):
        print("测试按钮被点击了!")
    
    def set_round_radius(self, value):
        self.round_radius = value
        # 更新整个容器的圆角样式
        self.content_container.setStyleSheet("""
            background-color: #f0f0f0; 
            border-radius: {}px;
        """.format(value))
    
    def set_transparency(self, value):
        self.transparency = value / 100.0
        self.setWindowOpacity(self.transparency)
    
    def paintEvent(self, event):
        # 不再需要绘制圆角，因为我们通过样式表实现了
        pass

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # 设置全局字体，确保中文正常显示
    font = QFont()
    font.setFamily("SimHei")
    app.setFont(font)
    
    window = CustomRoundedWindow()
    window.show()
    
    sys.exit(app.exec_())    