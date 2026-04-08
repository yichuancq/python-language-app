import sys
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QSlider, QLabel)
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
        self.dragging = False
        self.drag_position = QPoint()
        
        # 初始化UI
        self.initUI()
    
    def initUI(self):
        # 设置窗口大小和标题
        self.setGeometry(300, 300, 400, 300)
        self.setWindowTitle('圆角窗口')
        
        # 创建主布局
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)  # 留出边距显示圆角
        
        # 创建顶部区域（包含关闭按钮）
        top_bar = QWidget(self)
        top_bar.setStyleSheet(f"background-color: #f0f0f0; border-radius: {self.radius}px {self.radius}px 0 0;")
        top_bar.setFixedHeight(30)
        
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(5, 5, 5, 5)
        top_layout.addStretch()  # 左侧留空
        
        # 关闭按钮
        close_button = QPushButton("×", self)
        close_button.setStyleSheet("""
            QPushButton {background-color: #f0f0f0; color: #333333; border: none; font-size: 16px; font-weight: bold;}
            QPushButton:hover {background-color: #e74c3c; color: white;}
        """)
        close_button.setFixedSize(20, 20)
        close_button.clicked.connect(self.close)
        top_layout.addWidget(close_button)
        
        # 创建内容区域
        content_widget = QWidget(self)
        content_widget.setStyleSheet(f"background-color: #f0f0f0; border-radius: 0 0 {self.radius}px {self.radius}px;")
        
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(20, 20, 20, 20)
        
        # 添加示例内容
        info_label = QLabel("这是一个圆角窗口示例", self)
        info_label.setAlignment(Qt.AlignCenter)
        content_layout.addWidget(info_label)
        
        # 添加滑块用于调整圆角半径
        slider_layout = QHBoxLayout()
        radius_label = QLabel("圆角半径:", self)
        slider_layout.addWidget(radius_label)
        
        radius_slider = QSlider(Qt.Horizontal, self)
        radius_slider.setRange(0, 50)
        radius_slider.setValue(self.radius)
        radius_slider.valueChanged.connect(self.set_radius)
        slider_layout.addWidget(radius_slider)
        
        content_layout.addLayout(slider_layout)
        
        # 添加所有部件到主布局
        main_layout.addWidget(top_bar)
        main_layout.addWidget(content_widget, 1)
    
    def set_radius(self, value):
        """设置窗口圆角半径"""
        self.radius = value
        
        # 更新顶部区域和内容区域的样式
        top_bar = self.layout().itemAt(0).widget()
        content_widget = self.layout().itemAt(1).widget()
        
        top_bar.setStyleSheet(f"background-color: #f0f0f0; border-radius: {value}px {value}px 0 0;")
        content_widget.setStyleSheet(f"background-color: #f0f0f0; border-radius: 0 0 {value}px {value}px;")
        
        # 重绘窗口
        self.update()
    
    def mousePressEvent(self, event):
        """鼠标按下事件 - 开始拖动窗口"""
        if event.button() == Qt.LeftButton:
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