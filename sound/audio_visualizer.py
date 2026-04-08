import tkinter as tk
import logging
import math
import numpy as np
import librosa
import librosa.display
import pyaudio
import threading
from tkinter import filedialog, ttk
import os

# 添加窗口关闭标志：
# 添加了self.window_closed标志来追踪窗口是否已关闭
# 在窗口关闭时设置此标志为 True
# 修改资源清理方式：
# 移除了__del__方法，改用显式的窗口关闭处理函数on_close
# 绑定WM_DELETE_WINDOW协议到on_close方法
# 增加 UI 操作保护：
# 在所有修改 UI 元素的地方添加了窗口关闭检查
# 使用 try-except 块捕获可能的 TclError 异常
# 改进线程管理：
# 在窗口关闭时等待音频线程结束
# 在音频播放循环中检查窗口状态
# 配置日志
logging.basicConfig(filename='audio_ui_operation.log', level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')

class AudioUI:
    def __init__(self, root):
        self.root = root
        self.root.title("音频波形可视化")
        self.root.configure(bg='#1a1a2e')
        self.root.geometry("1000x500+200+200")
        
        # 添加标志来追踪窗口是否已关闭
        self.window_closed = False
        
        # 音频相关变量
        self.audio_file = None
        self.audio_data = None
        self.sample_rate = None
        self.is_playing = False
        self.paused = False
        self.audio_thread = None
        self.current_frame = 0
        
        # 创建界面
        self.create_widgets()
        
        # 初始化音频
        self.p = pyaudio.PyAudio()
        self.stream = None
        
        # 初始化FFT参数
        self.fft_size = 1024
        self.hop_length = 512
        
        # 绑定窗口关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def create_widgets(self):
        # 顶部控制区
        control_frame = tk.Frame(self.root, bg='#16213e', bd=3)
        control_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # 文件选择按钮
        self.file_button = tk.Button(control_frame, text="选择音频文件", 
                                    command=self.select_audio_file,
                                    bg='#e94560', fg='white',
                                    font=('Arial', 10, 'bold'))
        self.file_button.pack(side=tk.LEFT, padx=10, pady=10)
        
        # 播放/暂停按钮
        self.play_button = tk.Button(control_frame, text="播放", 
                                    command=self.toggle_play,
                                    bg='#4CAF50', fg='white',
                                    font=('Arial', 10, 'bold'),
                                    state=tk.DISABLED)
        self.play_button.pack(side=tk.LEFT, padx=10, pady=10)
        
        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(control_frame, variable=self.progress_var, length=400)
        self.progress_bar.pack(side=tk.LEFT, padx=10, pady=10)
        
        # 当前时间标签
        self.time_label = tk.Label(control_frame, text="00:00/00:00", 
                                 bg='#16213e', fg='white',
                                 font=('Arial', 10))
        self.time_label.pack(side=tk.LEFT, padx=10, pady=10)
        
        # 频谱图Canvas
        self.canvas_frame = tk.Frame(self.root, bg='#16213e', bd=5)
        self.canvas_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        self.canvas = tk.Canvas(self.canvas_frame, bg='#16213e', highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # 状态标签
        self.status_label = tk.Label(self.root, text="就绪", 
                                  bg='#1a1a2e', fg='#e94560',
                                  font=('Arial', 12, 'bold'))
        self.status_label.pack(pady=5)
        
        # 初始化波形图
        self.bars = []
        self.time_counter = 0
        self.create_bars()

    def create_bars(self):
        bar_width = 4
        spacing = 4
        self.bar_count = 200  # 固定条形数量
        center_y = 200
        
        for i in range(self.bar_count):
            x = i * (bar_width + spacing) + 50
            bar = self.canvas.create_rectangle(x, center_y, x + bar_width, center_y, 
                                              fill='#4CAF50', outline='', width=0)
            self.bars.append(bar)
        
        # 添加频谱图标题和装饰线
        self.canvas.create_text(500, 30, text="音频波形可视化", fill="#e94560", font=("Arial", 16, "bold"))
        self.canvas.create_line(50, 350, 950, 350, fill="#3a3a59", width=2)
        self.canvas.create_line(50, 355, 950, 355, fill="#4a4a69", width=1)
        self.canvas.create_text(500, 380, text="频谱分析", fill="#e94560", font=("Arial", 10, "italic"))

    def select_audio_file(self):
        file_path = filedialog.askopenfilename(
            title="选择音频文件",
            filetypes=[("音频文件", "*.mp3 *.wav *.ogg *.flac")]
        )
        
        if file_path:
            self.audio_file = file_path
            self.load_audio()
            self.play_button.config(state=tk.NORMAL)
            self.status_label.config(text=f"已加载: {os.path.basename(file_path)}")

    def load_audio(self):
        try:
            # 加载音频文件
            self.audio_data, self.sample_rate = librosa.load(self.audio_file, sr=None)
            self.duration = librosa.get_duration(y=self.audio_data, sr=self.sample_rate)
            self.total_frames = len(self.audio_data)
            self.current_frame = 0
            
            # 计算FFT和频谱图数据
            self.stft = librosa.stft(self.audio_data, n_fft=self.fft_size, hop_length=self.hop_length)
            self.mag_db = librosa.amplitude_to_db(np.abs(self.stft), ref=np.max)
            
            # 更新进度条最大值
            self.progress_bar.config(maximum=self.duration)
            
            logging.info(f"成功加载音频文件: {self.audio_file}")
        except Exception as e:
            logging.error(f"加载音频文件时出错: {str(e)}")
            self.status_label.config(text=f"加载出错: {str(e)}")

    def toggle_play(self):
        if not self.is_playing:
            self.start_playback()
        elif self.paused:
            self.resume_playback()
        else:
            self.pause_playback()

    def start_playback(self):
        if self.audio_data is None or self.window_closed:
            return
            
        self.is_playing = True
        self.paused = False
        if not self.window_closed:
            self.play_button.config(text="暂停", bg='#FF5722')
            self.status_label.config(text="播放中")
        
        # 创建并启动音频播放线程
        self.audio_thread = threading.Thread(target=self.play_audio)
        self.audio_thread.daemon = True
        self.audio_thread.start()

    def pause_playback(self):
        if self.window_closed:
            return
            
        self.paused = True
        if not self.window_closed:
            self.play_button.config(text="继续", bg='#4CAF50')
            self.status_label.config(text="已暂停")

    def resume_playback(self):
        if self.window_closed:
            return
            
        self.paused = False
        if not self.window_closed:
            self.play_button.config(text="暂停", bg='#FF5722')
            self.status_label.config(text="播放中")

    def stop_playback(self):
        # 检查窗口是否已关闭
        if self.window_closed:
            return
            
        self.is_playing = False
        self.paused = False
        
        # 只在窗口未关闭时修改UI元素
        if not self.window_closed:
            try:
                self.play_button.config(text="播放", bg='#4CAF50')
            except tk.TclError:
                pass  # 忽略UI元素已销毁的错误
                
            self.current_frame = 0
            try:
                self.progress_var.set(0)
            except tk.TclError:
                pass  # 忽略UI元素已销毁的错误
                
            try:
                self.status_label.config(text="已停止")
            except tk.TclError:
                pass  # 忽略UI元素已销毁的错误

    def play_audio(self):
        try:
            # 打开音频流
            self.stream = self.p.open(
                format=pyaudio.paFloat32,
                channels=1,
                rate=self.sample_rate,
                output=True
            )
            
            # 播放音频
            while self.is_playing and self.current_frame < self.total_frames and not self.window_closed:
                if not self.paused:
                    # 计算当前时间和进度
                    current_time = self.current_frame / self.sample_rate
                    
                    # 只在窗口未关闭时更新UI
                    if not self.window_closed:
                        try:
                            self.progress_var.set(current_time)
                        except tk.TclError:
                            pass  # 忽略UI元素已销毁的错误
                            
                        # 更新时间显示
                        current_time_str = self.format_time(current_time)
                        duration_str = self.format_time(self.duration)
                        try:
                            self.time_label.config(text=f"{current_time_str}/{duration_str}")
                        except tk.TclError:
                            pass  # 忽略UI元素已销毁的错误
                            
                        # 计算并更新波形图
                        self.update_waveform(current_time)
                    
                    # 播放音频数据块
                    chunk_size = self.sample_rate // 20  # 20ms的音频数据
                    audio_chunk = self.audio_data[self.current_frame:self.current_frame + chunk_size]
                    self.stream.write(audio_chunk.astype(np.float32).tobytes())
                    self.current_frame += chunk_size
                else:
                    # 暂停时等待
                    import time
                    time.sleep(0.1)
            
            # 播放结束
            if self.current_frame >= self.total_frames:
                self.stop_playback()
                
        except Exception as e:
            logging.error(f"播放音频时出错: {str(e)}")
            if not self.window_closed:
                try:
                    self.status_label.config(text=f"播放出错: {str(e)}")
                except tk.TclError:
                    pass  # 忽略UI元素已销毁的错误
        finally:
            # 清理资源
            if self.stream:
                self.stream.stop_stream()
                self.stream.close()

    def format_time(self, seconds):
        minutes, secs = divmod(int(seconds), 60)
        return f"{minutes:02d}:{secs:02d}"

    def update_waveform(self, current_time):
        # 如果窗口已关闭，不执行任何操作
        if self.window_closed:
            return
            
        # 更新时间计数器
        self.time_counter += 1
        
        # 创建颜色渐变方案
        colors = [
            '#0f3460', '#1a4a7c', '#246098', '#2e76b4', '#388cd0',
            '#43a2ec', '#5eb5f0', '#79c8f4', '#94dbf8', '#aeeefc',
            '#c9e0f7', '#d6d4f2', '#e3c7ed', '#f0bae8', '#fdaee3',
            '#fdb6d8', '#fdbdcd', '#fdc4c2', '#fdcbb7', '#fdd2ac'
        ]
        
        # 计算当前帧在频谱图中的位置
        frame_index = int(current_time * self.sample_rate / self.hop_length)
        
        # 确保索引不越界
        if frame_index >= self.mag_db.shape[1]:
            return
            
        # 获取当前帧的频谱数据
        current_spectrum = self.mag_db[:, frame_index]
        
        # 归一化频谱数据
        max_db = np.max(current_spectrum)
        min_db = np.min(current_spectrum)
        normalized_spectrum = (current_spectrum - min_db) / (max_db - min_db)
        
        # 为了显示效果，只取频谱的前半部分（低频部分通常更明显）
        display_spectrum = normalized_spectrum[:len(normalized_spectrum)//2]
        
        # 调整频谱数据以匹配条形数量
        if len(display_spectrum) > self.bar_count:
            # 如果频谱数据点多于条形数量，进行下采样
            step = len(display_spectrum) // self.bar_count
            display_spectrum = display_spectrum[::step][:self.bar_count]
        else:
            # 如果频谱数据点少于条形数量，进行插值
            x = np.arange(len(display_spectrum))
            x_new = np.linspace(0, len(display_spectrum)-1, self.bar_count)
            display_spectrum = np.interp(x_new, x, display_spectrum)
        
        center_y = 200
        
        # 更新每个条形
        for i, value in enumerate(display_spectrum):
            # 计算高度，添加一些随机波动
            base_height = value * 150
            wave_factor = math.sin(i * 0.1 + self.time_counter * 0.01) * 5
            height = base_height + wave_factor
            
            # 获取条形坐标
            bar = self.bars[i]
            try:
                x1, _, x2, _ = self.canvas.coords(bar)
            except tk.TclError:
                continue  # 如果Canvas已销毁，跳过此条形
            
            # 计算顶部和底部坐标
            top_y = center_y - height
            bottom_y = center_y + height
            
            # 更新条形位置
            try:
                self.canvas.coords(bar, x1, top_y, x2, bottom_y)
            except tk.TclError:
                pass  # 忽略Canvas已销毁的错误
                
            # 根据高度选择颜色
            color_index = min(int((height / 150) * len(colors)), len(colors) - 1)
            try:
                self.canvas.itemconfig(bar, fill=colors[color_index])
            except tk.TclError:
                pass  # 忽略Canvas已销毁的错误
                
            # 添加边框效果
            border_color = '#ffffff' if height > 100 else '#f0f0f0'
            try:
                self.canvas.itemconfig(bar, outline=border_color, width=0.5)
            except tk.TclError:
                pass  # 忽略Canvas已销毁的错误

    def on_close(self):
        """窗口关闭时的处理函数"""
        self.window_closed = True
        self.stop_playback()
        
        # 等待音频线程结束
        if self.audio_thread and self.audio_thread.is_alive():
            self.audio_thread.join(timeout=1.0)
            
        # 清理音频资源
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            
        if self.p:
            self.p.terminate()
            
        # 销毁窗口
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = AudioUI(root)
    root.mainloop()    
