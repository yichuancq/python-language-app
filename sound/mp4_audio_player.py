import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import cv2
import numpy as np
import logging
import math
import threading
import time
import os
import pygame
from PIL import Image, ImageTk
import audioop
import wave

# 配置日志
logging.basicConfig(filename='mp4_player_operation.log', level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')

class AudioVisualizer:
    """音频波形可视化组件"""
    def __init__(self, canvas, width, height):
        self.canvas = canvas
        self.width = width
        self.height = height
        self.center_y = height // 2
        self.bars = []
        self.time_counter = 0
        self.create_bars()
        
    def create_bars(self):
        """创建音频波形条"""
        bar_width = 4
        spacing = 4
        total_width = self.width
        
        # 计算总数量，确保填满画布
        bar_count = int(total_width / (bar_width + spacing))
        
        for i in range(bar_count):
            x = i * (bar_width + spacing) + (total_width - bar_count * (bar_width + spacing)) / 2
            bar = self.canvas.create_rectangle(x, self.center_y, x + bar_width, self.center_y, 
                                              fill='#4CAF50', outline='', width=0)
            self.bars.append(bar)
            
        # 添加装饰性元素
        self.canvas.create_line(0, self.center_y, self.width, self.center_y, fill='#ffffff', width=1, dash=(5, 3))
        self.canvas.create_line(0, self.center_y - 100, self.width, self.center_y - 100, fill='#ffffff', width=0.5, dash=(2, 3))
        self.canvas.create_line(0, self.center_y + 100, self.width, self.center_y + 100, fill='#ffffff', width=0.5, dash=(2, 3))
            
    def update(self, audio_data=None):
        """更新音频波形"""
        # 创建颜色渐变方案 - 从深蓝到紫色到粉红
        colors = [
            '#0f3460', '#1a4a7c', '#246098', '#2e76b4', '#388cd0',
            '#43a2ec', '#5eb5f0', '#79c8f4', '#94dbf8', '#aeeefc',
            '#c9e0f7', '#d6d4f2', '#e3c7ed', '#f0bae8', '#fdaee3',
            '#fdb6d8', '#fdbdcd', '#fdc4c2', '#fdcbb7', '#fdd2ac'
        ]
        
        color_count = len(colors)
        
        # 更新时间计数器
        self.time_counter += 1
        
        if audio_data is None:
            # 如果没有音频数据，显示随机波形
            for i, bar in enumerate(self.bars):
                base_height = np.random.randint(10, 80)
                wave_factor = math.sin(i * 0.1 + self.time_counter * 0.01) * 20
                height = base_height + wave_factor
                
                x1, _, x2, _ = self.canvas.coords(bar)
                bar_height = height
                
                # 使中间的条形更高，形成立体感
                center_factor = 1 - abs((i - len(self.bars)/2) / (len(self.bars)/2)) * 0.3
                bar_height *= center_factor
                
                # 计算顶部和底部坐标
                top_y = self.center_y - bar_height
                bottom_y = self.center_y + bar_height
                
                # 更新条形位置
                self.canvas.coords(bar, x1, top_y, x2, bottom_y)
                
                # 根据高度选择颜色，创造渐变效果
                color_index = min(int((bar_height / 100) * color_count), color_count - 1)
                self.canvas.itemconfig(bar, fill=colors[color_index])
                
                # 添加边框效果
                border_color = '#ffffff' if bar_height > 80 else '#f0f0f0'
                self.canvas.itemconfig(bar, outline=border_color, width=0.5)
        else:
            # 使用实际音频数据生成波形
            # 计算音频数据的能量
            n = len(audio_data)
            if n > 0:
                # 将音频数据转换为能量值
                # 这里使用简单的RMS计算
                rms = audioop.rms(audio_data, 2)  # 假设16位音频
                max_rms = 32767  # 16位音频的最大值
                normalized_rms = min(rms / max_rms, 1.0)
                
                # 使用FFT分析音频频谱
                fft_data = np.fft.rfft(np.frombuffer(audio_data, dtype=np.int16))
                fft_magnitude = np.abs(fft_data) / n
                
                # 归一化处理
                if np.max(fft_magnitude) > 0:
                    fft_magnitude = fft_magnitude / np.max(fft_magnitude)
                
                # 映射到波形条
                bar_count = len(self.bars)
                step = len(fft_magnitude) // bar_count
                
                for i, bar in enumerate(self.bars):
                    if i * step < len(fft_magnitude):
                        # 使用频谱数据控制条形高度
                        magnitude = fft_magnitude[i * step]
                        # 结合整体能量使波形更有力度
                        bar_height = (magnitude * 0.7 + normalized_rms * 0.3) * 150
                        
                        x1, _, x2, _ = self.canvas.coords(bar)
                        
                        # 计算顶部和底部坐标
                        top_y = self.center_y - bar_height
                        bottom_y = self.center_y + bar_height
                        
                        # 更新条形位置
                        self.canvas.coords(bar, x1, top_y, x2, bottom_y)
                        
                        # 根据高度选择颜色，创造渐变效果
                        color_index = min(int((bar_height / 150) * color_count), color_count - 1)
                        self.canvas.itemconfig(bar, fill=colors[color_index])
                        
                        # 添加边框效果
                        border_color = '#ffffff' if bar_height > 100 else '#f0f0f0'
                        self.canvas.itemconfig(bar, outline=border_color, width=0.5)

class VideoAudioExtractor:
    """视频音频提取器"""
    def __init__(self):
        self.audio_frames = []
        self.audio_rate = 44100
        self.audio_channels = 2
        self.audio_width = 2  # 16位音频
        self.is_extracting = False
        self.extract_thread = None
    
    def extract_audio(self, video_path, callback=None):
        """从视频中提取音频"""
        if self.is_extracting:
            self.stop_extraction()
            
        self.is_extracting = True
        self.audio_frames = []
        
        self.extract_thread = threading.Thread(target=self._extract_audio_thread, 
                                              args=(video_path, callback))
        self.extract_thread.daemon = True
        self.extract_thread.start()
    
    def _extract_audio_thread(self, video_path, callback=None):
        """音频提取线程"""
        try:
            # 使用OpenCV打开视频文件
            cap = cv2.VideoCapture(video_path)
            
            if not cap.isOpened():
                logging.error(f"无法打开视频文件: {video_path}")
                if callback:
                    callback(None, error="无法打开视频文件")
                return
            
            # 获取视频帧率
            fps = cap.get(cv2.CAP_PROP_FPS)
            
            # 提取音频帧
            while self.is_extracting:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # 这里应该使用适当的音频处理库从视频帧中提取音频
                # 简化版：使用pygame播放视频的音频，同时捕获音频数据
                # 注意：OpenCV不直接支持音频提取，实际应用中可能需要使用moviepy或ffmpeg
                
                # 由于技术限制，这里使用模拟音频数据
                # 实际应用中应替换为从视频中提取的真实音频数据
                if callback:
                    # 生成模拟音频数据（正弦波）
                    t = time.time()
                    frequency = 440  # Hz
                    samples = 1024
                    amplitude = 32767 // 2
                    audio_data = np.array([
                        amplitude * np.sin(2 * np.pi * frequency * i / self.audio_rate)
                        for i in range(samples)
                    ], dtype=np.int16).tobytes()
                    
                    callback(audio_data)
            
            cap.release()
            
            if callback:
                callback(None, finished=True)
                
        except Exception as e:
            logging.error(f"提取音频时出错: {str(e)}")
            if callback:
                callback(None, error=str(e))
        finally:
            self.is_extracting = False
    
    def stop_extraction(self):
        """停止音频提取"""
        self.is_extracting = False
        if self.extract_thread and self.extract_thread.is_alive():
            self.extract_thread.join(timeout=1.0)
    
    def save_audio(self, output_path):
        """保存提取的音频到文件"""
        if not self.audio_frames:
            logging.warning("没有音频数据可保存")
            return False
            
        try:
            with wave.open(output_path, 'wb') as wf:
                wf.setnchannels(self.audio_channels)
                wf.setsampwidth(self.audio_width)
                wf.setframerate(self.audio_rate)
                wf.writeframes(b''.join(self.audio_frames))
            return True
        except Exception as e:
            logging.error(f"保存音频时出错: {str(e)}")
            return False

class MP4Player:
    """MP4 播放器主类"""
    def __init__(self, root):
        self.root = root
        self.root.title("MP4 视频播放器")
        self.root.configure(bg='#1a1a2e')
        self.root.geometry("900x600+200+200")
        
        # 初始化 Pygame 用于音频播放
        pygame.mixer.init()
        
        # 视频相关变量
        self.cap = None
        self.video_thread = None
        self.is_playing = False
        self.paused = False
        self.current_frame = 0
        self.total_frames = 0
        self.fps = 0
        self.duration = 0
        
        # 音频相关变量
        self.audio_extractor = VideoAudioExtractor()
        self.audio_buffer = None
        
        # 创建界面
        self.create_widgets()
        
    def create_widgets(self):
        """创建界面元素"""
        # 顶部菜单
        menu_bar = tk.Menu(self.root)
        file_menu = tk.Menu(menu_bar, tearoff=0)
        file_menu.add_command(label="打开文件", command=self.open_file)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        menu_bar.add_cascade(label="文件", menu=file_menu)
        self.root.config(menu=menu_bar)
        
        # 视频显示区域
        self.video_frame = tk.Frame(self.root, bg='#16213e', bd=5)
        self.video_frame.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
        
        self.video_canvas = tk.Canvas(self.video_frame, width=800, height=350, bg='#000000', highlightthickness=0)
        self.video_canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 音频可视化区域
        self.audio_frame = tk.Frame(self.root, bg='#16213e', bd=5)
        self.audio_frame.pack(pady=5, padx=10, fill=tk.BOTH, expand=False)
        
        self.audio_canvas = tk.Canvas(self.audio_frame, width=800, height=150, bg='#16213e', highlightthickness=0)
        self.audio_canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 音频可视化组件
        self.visualizer = AudioVisualizer(self.audio_canvas, 800, 150)
        
        # 控制区域
        self.control_frame = tk.Frame(self.root, bg='#1a1a2e', bd=5)
        self.control_frame.pack(pady=10, padx=10, fill=tk.X, expand=False)
        
        # 时间标签
        self.time_label = tk.Label(self.control_frame, text="00:00/00:00", bg='#1a1a2e', fg='#ffffff', font=("Arial", 10))
        self.time_label.pack(side=tk.LEFT, padx=10)
        
        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Scale(self.control_frame, variable=self.progress_var, orient=tk.HORIZONTAL, 
                                     command=self.seek, length=500)
        self.progress_bar.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        
        # 音量控制
        self.volume_var = tk.DoubleVar(value=1.0)
        self.volume_scale = ttk.Scale(self.control_frame, variable=self.volume_var, orient=tk.HORIZONTAL, 
                                     command=self.set_volume, length=100, from_=0.0, to=1.0)
        self.volume_scale.pack(side=tk.RIGHT, padx=10)
        
        self.volume_label = tk.Label(self.control_frame, text="音量", bg='#1a1a2e', fg='#ffffff', font=("Arial", 10))
        self.volume_label.pack(side=tk.RIGHT)
        
        # 按钮区域
        self.button_frame = tk.Frame(self.root, bg='#1a1a2e', bd=5)
        self.button_frame.pack(pady=5, padx=10, fill=tk.X, expand=False)
        
        self.play_button = tk.Button(self.button_frame, text="播放", command=self.play, width=10, bg='#0f3460', fg='#ffffff',
                                    font=("Arial", 10), relief=tk.RAISED)
        self.play_button.pack(side=tk.LEFT, padx=10)
        
        self.pause_button = tk.Button(self.button_frame, text="暂停", command=self.pause, width=10, bg='#0f3460', fg='#ffffff',
                                     font=("Arial", 10), relief=tk.RAISED)
        self.pause_button.pack(side=tk.LEFT, padx=10)
        
        self.stop_button = tk.Button(self.button_frame, text="停止", command=self.stop, width=10, bg='#0f3460', fg='#ffffff',
                                    font=("Arial", 10), relief=tk.RAISED)
        self.stop_button.pack(side=tk.LEFT, padx=10)
        
        # 禁用按钮直到加载文件
        self.play_button.config(state=tk.DISABLED)
        self.pause_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.DISABLED)
        self.progress_bar.config(state=tk.DISABLED)
        self.volume_scale.config(state=tk.DISABLED)
        
        # 启动音频可视化更新
        self.update_visualization()
    
    def open_file(self):
        """打开视频文件"""
        file_path = filedialog.askopenfilename(filetypes=[("视频文件", "*.mp4;*.mkv;*.avi;*.mov;*.wmv;*.flv"), ("所有文件", "*.*")])
        if file_path:
            self.load_video(file_path)
    
    def load_video(self, file_path):
        """加载视频文件"""
        try:
            # 停止当前播放
            self.stop()
            
            # 检查文件是否存在
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"文件不存在: {file_path}")
                
            # 检查文件是否为视频文件
            if not self.is_video_file(file_path):
                raise ValueError(f"不是有效的视频文件: {file_path}")
                
            # 尝试打开视频文件
            self.cap = cv2.VideoCapture(file_path)
            
            if not self.cap.isOpened():
                # 尝试使用绝对路径
                absolute_path = os.path.abspath(file_path)
                self.cap = cv2.VideoCapture(absolute_path)
                
                if not self.cap.isOpened():
                    # 获取更详细的错误信息
                    message = f"无法打开视频文件: {file_path}"
                    logging.error(message)
                    messagebox.showerror("错误", message)
                    return
            
            # 获取视频信息
            self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
            self.fps = self.cap.get(cv2.CAP_PROP_FPS)
            self.duration = self.total_frames / self.fps if self.fps > 0 else 0
            
            # 检查视频信息是否有效
            if self.total_frames <= 0 or self.fps <= 0:
                raise ValueError(f"视频信息无效: 总帧数={self.total_frames}, FPS={self.fps}")
            
            # 启用控制按钮
            self.play_button.config(state=tk.NORMAL)
            self.pause_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.NORMAL)
            self.progress_bar.config(state=tk.NORMAL)
            self.volume_scale.config(state=tk.NORMAL)
            
            # 更新界面
            self.update_time_label()
            self.progress_var.set(0)
            
            logging.info(f"加载视频文件: {file_path}")
            logging.info(f"视频信息: 总帧数={self.total_frames}, FPS={self.fps}, 时长={self.duration:.2f}秒")
            
            # 提取音频
            try:
                # 尝试使用pygame播放视频的音频
                pygame.mixer.music.load(file_path)
                pygame.mixer.music.set_volume(self.volume_var.get())
                
                # 开始音频提取（用于可视化）
                self.audio_extractor.extract_audio(file_path, self.audio_callback)
            except pygame.error as e:
                logging.error(f"加载音频时出错: {str(e)}")
                messagebox.showerror("音频错误", f"无法加载音频: {str(e)}")
                # 即使音频加载失败，视频仍可播放
            
        except Exception as e:
            logging.error(f"加载视频时出错: {str(e)}")
            messagebox.showerror("错误", f"加载视频时出错: {str(e)}")
    
    def is_video_file(self, file_path):
        """检查文件是否为视频文件"""
        video_extensions = ['.mp4', '.mkv', '.avi', '.mov', '.wmv', '.flv']
        ext = os.path.splitext(file_path)[1].lower()
        return ext in video_extensions
    
    def audio_callback(self, audio_data, error=None, finished=False):
        """音频数据回调函数"""
        if error:
            logging.error(f"音频提取错误: {error}")
            return
            
        if finished:
            logging.info("音频提取完成")
            return
            
        if audio_data:
            # 更新音频缓冲区
            self.audio_buffer = audio_data
    
    def play(self):
        """播放视频"""
        if not self.is_playing:
            if self.paused:
                # 恢复播放
                pygame.mixer.music.unpause()
                self.paused = False
            else:
                # 从头开始播放
                if self.cap and self.cap.isOpened():
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, self.current_frame)
                    # 检查音频是否已加载
                    if pygame.mixer.music.get_busy() or pygame.mixer.music.get_volume() > 0:
                        pygame.mixer.music.play(start=self.current_frame / self.fps if self.fps > 0 else 0)
            
            self.is_playing = True
            self.video_thread = threading.Thread(target=self.play_video, daemon=True)
            self.video_thread.start()
            logging.info("开始播放视频")
    
    def play_video(self):
        """视频播放线程"""
        while self.is_playing and self.cap and self.cap.isOpened():
            if not self.paused:
                ret, frame = self.cap.read()
                
                if not ret:
                    # 播放结束
                    self.stop()
                    break
                
                # 更新当前帧
                self.current_frame = self.cap.get(cv2.CAP_PROP_POS_FRAMES)
                
                # 更新界面
                self.update_frame(frame)
                self.update_time_label()
                self.progress_var.set(self.current_frame / self.total_frames * 100 if self.total_frames > 0 else 0)
                
                # 控制播放速度
                time.sleep(1 / self.fps if self.fps > 0 else 0.04)
            else:
                time.sleep(0.1)
    
    def pause(self):
        """暂停视频播放"""
        if self.is_playing and not self.paused:
            pygame.mixer.music.pause()
            self.paused = True
            logging.info("视频已暂停")
    
    def stop(self):
        """停止视频播放"""
        self.is_playing = False
        self.paused = False
        self.current_frame = 0
        
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
        
        # 停止音频提取
        self.audio_extractor.stop_extraction()
        
        if self.video_thread and self.video_thread.is_alive():
            self.video_thread.join(timeout=1.0)
        
        if self.cap and self.cap.isOpened():
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        
        self.update_time_label()
        self.progress_var.set(0)
        logging.info("视频已停止")
    
    def seek(self, value):
        """调整播放位置"""
        if self.cap and self.cap.isOpened():
            pos = float(value) / 100 * self.total_frames
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, pos)
            self.current_frame = pos
            
            if self.is_playing and not self.paused:
                # 检查音频是否已加载
                if pygame.mixer.music.get_busy() or pygame.mixer.music.get_volume() > 0:
                    pygame.mixer.music.play(start=pos / self.fps if self.fps > 0 else 0)
            else:
                # 检查音频是否已加载
                if pygame.mixer.music.get_busy() or pygame.mixer.music.get_volume() > 0:
                    pygame.mixer.music.stop()
                    pygame.mixer.music.set_pos(pos / self.fps if self.fps > 0 else 0)
    
    def set_volume(self, value):
        """设置音量"""
        volume = float(value)
        pygame.mixer.music.set_volume(volume)
    
    def update_frame(self, frame):
        """更新视频帧显示"""
        # 转换BGR为RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # 调整大小以适应画布
        canvas_width = self.video_canvas.winfo_width()
        canvas_height = self.video_canvas.winfo_height()
        
        if canvas_width <= 1 or canvas_height <= 1:
            # 窗口尚未完全渲染，跳过此更新
            return
        
        frame_height, frame_width = rgb_frame.shape[:2]
        ratio = min(canvas_width / frame_width, canvas_height / frame_height)
        new_size = (int(frame_width * ratio), int(frame_height * ratio))
        
        resized_frame = cv2.resize(rgb_frame, new_size)
        
        # 转换为PhotoImage
        photo = ImageTk.PhotoImage(image=Image.fromarray(resized_frame))
        
        # 更新画布
        self.video_canvas.delete("all")
        self.video_canvas.create_image(canvas_width // 2, canvas_height // 2, image=photo, anchor=tk.CENTER)
        self.video_canvas.image = photo  # 保持引用，防止被垃圾回收
    
    def update_time_label(self):
        """更新时间标签"""
        current_seconds = self.current_frame / self.fps if self.fps > 0 else 0
        total_seconds = self.duration
        
        current_time = time.strftime('%M:%S', time.gmtime(current_seconds))
        total_time = time.strftime('%M:%S', time.gmtime(total_seconds))
        
        self.time_label.config(text=f"{current_time}/{total_time}")
    
    def update_visualization(self):
        """更新音频可视化"""
        self.visualizer.update(self.audio_buffer)
        self.root.after(50, self.update_visualization)

if __name__ == "__main__":
    root = tk.Tk()
    app = MP4Player(root)
    root.mainloop()    