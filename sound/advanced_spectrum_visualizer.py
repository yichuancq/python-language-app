import sys
import time
import logging
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QWidget, 
                            QSlider, QLabel, QHBoxLayout, QPushButton)
from PyQt5.QtCore import Qt, QTimer
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
from matplotlib import cm

# 配置中文显示
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]

# 配置日志记录
logging.basicConfig(filename='spectrum_operation.log', level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')


class SpectrumCanvas(FigureCanvas):
    """语谱图画布类，负责生成和更新语谱图"""
    
    def __init__(self, parent=None, width=6, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        super().__init__(self.fig)
        self.setParent(parent)
        
        # 创建频谱图子图
        self.ax = self.fig.add_subplot(111)
        self.fig.subplots_adjust(left=0.05, right=0.95, bottom=0.1, top=0.95)
        self._setup_plot()
        
        # 音频参数
        self.fs = 44100  # 采样率
        self.duration = 2.0  # 音频时长(秒)
        self.time_points = np.linspace(0, self.duration, int(self.fs * self.duration))
        self.data = np.zeros_like(self.time_points)
        
        # 动画参数
        self.frame_count = 0
        self.colormaps = ['viridis', 'plasma', 'inferno', 'magma', 'cividis', 'rainbow']
        self.current_cmap_index = 0
        
    def _setup_plot(self):
        """设置初始图表样式"""
        self.ax.set_title('实时语谱图')
        self.ax.set_xlabel('时间 (秒)')
        self.ax.set_ylabel('频率 (Hz)')
        self.ax.grid(False)
        self.fig.tight_layout()
    
    def update_spectrum(self, frequency=440, amplitude=0.5, noise_level=0.1):
        """更新语谱图数据"""
        self.frame_count += 1
        
        # 生成动态音频信号
        t = self.time_points
        self.data = amplitude * np.sin(2 * np.pi * frequency * t)
        self.data += 0.3 * amplitude * np.sin(2 * np.pi * (frequency*2) * t)  # 二次谐波
        self.data += 0.2 * amplitude * np.sin(2 * np.pi * (frequency*3) * t)  # 三次谐波
        self.data += noise_level * np.random.randn(len(t))  # 添加随机噪声
        
        # 清除旧的语谱图
        self.ax.clear()
        self._setup_plot()
        
        # 生成语谱图 (使用specgram函数)
        cmap = self.colormaps[self.current_cmap_index % len(self.colormaps)]
        spec, freqs, bins, im = self.ax.specgram(
            self.data, Fs=self.fs, NFFT=1024, noverlap=512, 
            cmap=cmap, scale='dB', vmin=-100, vmax=0
        )
        
        # 添加颜色条
        if not hasattr(self, 'colorbar'):
            self.colorbar = self.fig.colorbar(im, ax=self.ax)
            self.colorbar.set_label('强度 (dB)')
        else:
            self.colorbar.update_normal(im)
        
        # 动态改变颜色映射以增强视觉效果
        if self.frame_count % 60 == 0:  # 每60帧切换一次颜色映射
            self.current_cmap_index += 1
            logging.info(f"切换颜色映射为: {cmap}")
        
        # 更新画布
        self.draw()
        self.flush_events()


class SpectrumWindow(QMainWindow):
    """主窗口类，包含控制面板和语谱图显示"""
    
    def __init__(self):
        super().__init__()
        
        # 在调用init_ui之前定义所有必要的属性
        self.timer = None
        self.frequency = 440  # 默认频率 (Hz)
        self.amplitude = 0.5  # 默认振幅
        self.noise_level = 0.1  # 默认噪声水平
        self.is_running = False
        
        self.init_ui()
        
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle('高级语谱图可视化工具')
        self.setGeometry(100, 100, 900, 700)
        
        # 创建中心部件和布局
        central_widget = QWidget()
        main_layout = QVBoxLayout(central_widget)
        
        # 创建语谱图画布
        self.canvas = SpectrumCanvas(self, width=8, height=5, dpi=100)
        main_layout.addWidget(self.canvas)
        
        # 创建控制面板
        control_layout = QVBoxLayout()
        
        # 频率控制
        freq_layout = QHBoxLayout()
        self.freq_label = QLabel(f"频率: {self.frequency} Hz")
        self.freq_slider = QSlider(Qt.Horizontal)
        self.freq_slider.setRange(50, 1000)
        self.freq_slider.setValue(self.frequency)
        self.freq_slider.valueChanged.connect(self.update_frequency)
        freq_layout.addWidget(QLabel("频率控制:"))
        freq_layout.addWidget(self.freq_slider)
        freq_layout.addWidget(self.freq_label)
        
        # 振幅控制
        amp_layout = QHBoxLayout()
        self.amp_label = QLabel(f"振幅: {self.amplitude:.1f}")
        self.amp_slider = QSlider(Qt.Horizontal)
        self.amp_slider.setRange(1, 10)
        self.amp_slider.setValue(int(self.amplitude * 10))
        self.amp_slider.valueChanged.connect(self.update_amplitude)
        amp_layout.addWidget(QLabel("振幅控制:"))
        amp_layout.addWidget(self.amp_slider)
        amp_layout.addWidget(self.amp_label)
        
        # 噪声控制
        noise_layout = QHBoxLayout()
        self.noise_label = QLabel(f"噪声: {self.noise_level:.1f}")
        self.noise_slider = QSlider(Qt.Horizontal)
        self.noise_slider.setRange(0, 10)
        self.noise_slider.setValue(int(self.noise_level * 10))
        self.noise_slider.valueChanged.connect(self.update_noise)
        noise_layout.addWidget(QLabel("噪声控制:"))
        noise_layout.addWidget(self.noise_slider)
        noise_layout.addWidget(self.noise_label)
        
        # 按钮控制
        btn_layout = QHBoxLayout()
        self.start_btn = QPushButton("开始")
        self.start_btn.clicked.connect(self.toggle_spectrum)
        self.save_btn = QPushButton("保存截图")
        self.save_btn.clicked.connect(self.save_screenshot)
        btn_layout.addWidget(self.start_btn)
        btn_layout.addWidget(self.save_btn)
        
        # 添加所有控制到控制面板
        control_layout.addLayout(freq_layout)
        control_layout.addLayout(amp_layout)
        control_layout.addLayout(noise_layout)
        control_layout.addLayout(btn_layout)
        
        # 添加控制面板到主布局
        main_layout.addLayout(control_layout)
        
        # 设置中心部件
        self.setCentralWidget(central_widget)
        
        # 初始化定时器
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_visualization)
    
    def update_frequency(self, value):
        """更新频率值"""
        self.frequency = value
        self.freq_label.setText(f"频率: {self.frequency} Hz")
        logging.info(f"频率更新为: {self.frequency} Hz")
    
    def update_amplitude(self, value):
        """更新振幅值"""
        self.amplitude = value / 10.0
        self.amp_label.setText(f"振幅: {self.amplitude:.1f}")
        logging.info(f"振幅更新为: {self.amplitude:.1f}")
    
    def update_noise(self, value):
        """更新噪声水平"""
        self.noise_level = value / 10.0
        self.noise_label.setText(f"噪声: {self.noise_level:.1f}")
        logging.info(f"噪声水平更新为: {self.noise_level:.1f}")
    
    def toggle_spectrum(self):
        """切换语谱图的启动/停止状态"""
        self.is_running = not self.is_running
        
        if self.is_running:
            self.start_btn.setText("停止")
            self.timer.start(50)  # 每50ms更新一次，约20FPS
            logging.info("开始更新语谱图")
        else:
            self.start_btn.setText("开始")
            self.timer.stop()
            logging.info("停止更新语谱图")
    
    def update_visualization(self):
        """更新可视化效果"""
        self.canvas.update_spectrum(self.frequency, self.amplitude, self.noise_level)
    
    def save_screenshot(self):
        """保存当前语谱图为图片"""
        filename = f"spectrum_{time.strftime('%Y%m%d-%H%M%S')}.png"
        self.canvas.figure.savefig(filename, dpi=300)
        logging.info(f"保存截图: {filename}")


if __name__ == '__main__':
    # 确保中文显示正常
    plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
    
    app = QApplication(sys.argv)
    window = SpectrumWindow()
    window.show()
    
    # 记录程序启动
    logging.info("程序启动")
    
    sys.exit(app.exec_())    