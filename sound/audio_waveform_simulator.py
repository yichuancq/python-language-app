import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("audio_waveform.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class AudioWaveformSimulator:
    def __init__(self):
        """初始化音频波形模拟器"""
        self.duration = 10  # 模拟时长（秒）
        self.fps = 30       # 帧率
        self.num_points = 1000  # 波形点数
        self.colors = plt.cm.viridis(np.linspace(0, 1, 5))  # 渐变色
        
        # 创建图形和轴
        self.fig, self.ax = plt.subplots(figsize=(10, 6))
        self.ax.set_facecolor('black')  # 设置背景为黑色
        self.ax.set_xlim(0, self.num_points)
        self.ax.set_ylim(-1.5, 1.5)
        self.ax.set_xticks([])  # 隐藏x轴刻度
        self.ax.set_yticks([])  # 隐藏y轴刻度
        self.fig.patch.set_facecolor('black')  # 设置图形背景为黑色
        
        # 创建线条对象列表
        self.lines = []
        for i in range(len(self.colors)):
            line, = self.ax.plot([], [], lw=2, color=self.colors[i])
            self.lines.append(line)
        
        logger.info("音频波形模拟器初始化完成")
    
    def generate_waveform(self, t):
        """生成音频波形数据"""
        x = np.linspace(0, self.num_points, self.num_points)
        
        # 生成基础波形（正弦波）
        base_wave = 0.5 * np.sin(2 * np.pi * x / 500 + t)
        
        # 添加一些随机噪声和泛音，使波形更像音频
        noise = 0.1 * np.random.randn(self.num_points)
        overtone1 = 0.3 * np.sin(2 * np.pi * x / 250 + t * 1.5)
        overtone2 = 0.2 * np.sin(2 * np.pi * x / 125 + t * 2)
        
        return base_wave + overtone1 + overtone2 + noise
    
    def update(self, frame):
        """更新每一帧的波形"""
        t = frame / self.fps  # 当前时间
        waveform = self.generate_waveform(t)
        
        # 更新每条线的位置和透明度
        for i, line in enumerate(self.lines):
            alpha = 1.0 - i * 0.2  # 透明度递减
            offset = i * 0.2       # 垂直偏移
            line.set_data(np.arange(self.num_points), waveform * (1 - i * 0.15) + offset)
            line.set_alpha(alpha)
        
        # 每10帧记录一次日志
        if frame % 10 == 0:
            logger.info(f"渲染帧 {frame}/{self.duration * self.fps}, 时间: {t:.2f}s")
        
        return self.lines
    
    def run(self):
        """运行动画"""
        logger.info("开始渲染音频波形动画")
        ani = FuncAnimation(
            self.fig, 
            self.update, 
            frames=int(self.duration * self.fps),
            interval=1000/self.fps,
            blit=True
        )
        
        plt.tight_layout()
        plt.show()
        
        logger.info("音频波形动画渲染完成")

if __name__ == "__main__":
    simulator = AudioWaveformSimulator()
    simulator.run()    