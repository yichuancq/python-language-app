import sys
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QSlider, QLabel, QSpacerItem, QSizePolicy)
from PyQt5.QtCore import Qt, QPoint
from PyQt5.QtGui import QColor, QPainter, QBrush, QPen

class RoundedWindow(QWidget):
    def __init__(self):
        super().__init__()
        
        # 设置无边框窗口并启用透明背景
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        # 窗口属性
        self.radius = 20
        self.transparency = 0.95  # 初始透明度
        self.dragging = False
        self.drag_position = QPoint()
        
        # 初始化UI
        self.initUI()
    
    def initUI(self):
        # 设置窗口大小
        self.setGeometry(300, 300, 800, 600)  # 默认大小800x600
        self.setWindowTitle('圆角窗口')
        
        # 创建主布局
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)  # 留出边距显示圆角
        
        # 创建内容区域
        content_widget = QWidget(self)
        content_widget.setStyleSheet(f"""
            background-color: #f0f0f0; 
            border-radius: {self.radius}px;  # 整个内容区域圆角
        """)
        
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        
        # 顶部区域 - 使用水平布局放置关闭按钮
        top_layout = QHBoxLayout()
        top_layout.setContentsMargins(10, 10, 10, 0)
        
        # 左侧留空
        top_layout.addStretch()
        
        # 关闭按钮
        self.close_button = QPushButton("×", self)
        self.close_button.setStyleSheet("""
            QPushButton {background-color: #f0f0f0; color: #333333; border: none; 
                         font-size: 18px; font-weight: bold; border-radius: 12px;}
            QPushButton:hover {background-color: #e74c3c; color: white;}
        """)
        self.close_button.setFixedSize(24, 24)
        self.close_button.clicked.connect(self.close)
        top_layout.addWidget(self.close_button)
        
        content_layout.addLayout(top_layout)
        
        # 添加内容间隔
        content_layout.addSpacing(10)
        
        # 内容区域
        inner_content = QWidget(self)
        inner_content.setStyleSheet("background-color: #f0f0f0;")
        
        inner_layout = QVBoxLayout(inner_content)
        inner_layout.setContentsMargins(20, 20, 20, 20)
        
        # 添加示例内容
        info_label = QLabel("这是一个圆角窗口示例", self)
        info_label.setStyleSheet("font-size: 16px;")
        info_label.setAlignment(Qt.AlignCenter)
        inner_layout.addWidget(info_label)
        
        # 添加控制面板
        control_layout = QVBoxLayout()
        control_layout.setSpacing(15)
        
        # 圆角滑块
        radius_layout = QHBoxLayout()
        radius_label = QLabel("圆角半径:", self)
        radius_layout.addWidget(radius_label)
        
        self.radius_slider = QSlider(Qt.Horizontal, self)
        self.radius_slider.setRange(0, 50)
        self.radius_slider.setValue(self.radius)
        self.radius_slider.valueChanged.connect(self.set_radius)
        radius_layout.addWidget(self.radius_slider)
        
        # 透明度滑块
        transparency_layout = QHBoxLayout()
        transparency_label = QLabel("透明度:", self)
        transparency_layout.addWidget(transparency_label)
        
        self.transparency_slider = QSlider(Qt.Horizontal, self)
        self.transparency_slider.setRange(50, 100)  # 50% 到 100%
        self.transparency_slider.setValue(int(self.transparency * 100))
        self.transparency_slider.valueChanged.connect(self.set_transparency)
        transparency_layout.addWidget(self.transparency_slider)
        
        control_layout.addLayout(radius_layout)
        control_layout.addLayout(transparency_layout)
        
        inner_layout.addLayout(control_layout)
        inner_layout.addStretch()  # 添加伸缩项，使内容居中
        
        content_layout.addWidget(inner_content, 1)
        
        # 添加所有部件到主布局
        main_layout.addWidget(content_widget, 1)
    
    def set_radius(self, value):
        """设置窗口圆角半径"""
        self.radius = value
        
        # 更新内容区域的样式
        content_widget = self.layout().itemAt(0).widget()
        content_widget.setStyleSheet(f"""
            background-color: #f0f0f0; 
            border-radius: {value}px;
        """)
        
        # 重绘窗口
        self.update()
    
    def set_transparency(self, value):
        """设置窗口透明度"""
        self.transparency = value / 100.0
        self.setWindowOpacity(self.transparency)
    
    def mousePressEvent(self, event):
        """鼠标按下事件 - 开始拖动窗口"""
        # 避免在关闭按钮上拖动
        if event.button() == Qt.LeftButton and event.pos() not in self.close_button.geometry():
            self.dragging = True
            self.drag_position = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()
    
    def mouseMoveEvent(self, event):
        """鼠标移动事件 - 拖动窗口"""
        if event.buttons() & Qt.LeftButton and self.dragging:
            self.move(event.globalPos() - self.drag_position)
            event.accept()
    
    def mouseReleaseEvent(self, event):
        """鼠标释放事件 - 停止拖动窗口"""
        self.dragging = False
        event.accept()
    
    def paintEvent(self, event):
        """绘制窗口 - 设置圆角"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # 创建圆角矩形路径
        rect = self.rect()
        painter.setPen(QPen(QColor("#f0f0f0"), 2))
        painter.setBrush(QBrush(QColor(0, 0, 0, 0)))  # 透明背景
        painter.drawRoundedRect(rect, self.radius, self.radius)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # 设置全局字体，确保中文正常显示
    font = app.font()
    font.setFamily("SimHei")
    app.setFont(font)
    
    window = RoundedWindow()
    window.show()
    
    sys.exit(app.exec_())    