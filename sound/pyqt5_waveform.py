import sys
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.animation import FuncAnimation
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QTextEdit, QLabel, QSplitter)
from PyQt5.QtCore import Qt

# 设置matplotlib支持中文显示
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]

# 初始化日志列表
log_messages = []

class WaveformApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("动态波形图")
        self.resize(900, 700)
        
        # 创建中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QVBoxLayout(central_widget)
        
        # 创建分割器
        splitter = QSplitter(Qt.Vertical)
        
        # 创建图形区域
        self.fig, self.ax = plt.subplots(figsize=(8, 5))
        self.canvas = FigureCanvas(self.fig)
        toolbar = NavigationToolbar(self.canvas, self)
        
        # 创建日志区域
        log_widget = QWidget()
        log_layout = QVBoxLayout(log_widget)
        
        log_label = QLabel("操作日志:")
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        
        log_layout.addWidget(log_label)
        log_layout.addWidget(self.log_text)
        
        # 添加到分割器
        splitter.addWidget(self.canvas)
        splitter.addWidget(log_widget)
        splitter.setSizes([400, 200])
        
        # 添加到主布局
        main_layout.addWidget(toolbar)
        main_layout.addWidget(splitter)
        
        # 初始化数据和图形
        self.t, self.data = self.init_data()
        self.line, = self.ax.plot(self.t, self.data)
        self.ax.set_xlabel('时间')
        self.ax.set_ylabel('幅度')
        self.ax.set_title('动态波形图')
        self.fig.tight_layout()
        
        # 创建动画
        self.ani = FuncAnimation(self.fig, self.update, frames=range(100), 
                                interval=100, repeat=False, blit=True)
        
    def init_data(self):
        t = np.linspace(0, 10, 1000)
        data = np.sin(2 * np.pi * t) + 0.5 * np.random.randn(len(t))
        log_msg = "初始化数据完成，生成了包含1000个点的时间序列和对应的波形数据"
        log_messages.append(log_msg)
        self.update_log(log_msg)
        return t, data
    
    def update(self, frame):
        new_data = np.sin(2 * np.pi * self.t + frame * 0.1) + 0.5 * np.random.randn(len(self.t))
        self.line.set_ydata(new_data)
        log_msg = f"第{frame}帧更新，生成新的波形数据并更新到图形上"
        log_messages.append(log_msg)
        self.update_log(log_msg)
        return self.line,
    
    def update_log(self, message):
        self.log_text.append(message)
        # 滚动到底部
        cursor = self.log_text.textCursor()
        cursor.movePosition(cursor.End)
        self.log_text.setTextCursor(cursor)

def main():
    app = QApplication(sys.argv)
    window = WaveformApp()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()    