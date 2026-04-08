# writer.WriteLine("KEXP=http://live-mp3-128.kexp.org/kexp128.mp3");
# 设置中文字体支持

import tkinter as tk
from tkinter import ttk, messagebox, font
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.animation as animation
import threading
import time
import vlc
import asyncio
import aiohttp
from matplotlib.colors import LinearSegmentedColormap
import platform

# 设置中文字体支持
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

class InternetRadio:
    def __init__(self, root):
        self.root = root
        self.root.title("🎶 网络收音机")
        self.root.geometry("850x650")
        self.root.configure(bg="#f5f5f7")
        self.root.resizable(True, True)
        
        # 确保高DPI显示支持
        if platform.system() == 'Windows':
            from ctypes import windll
            windll.shcore.SetProcessDpiAwareness(1)
        
        # VLC 实例
        self.instance = vlc.Instance("--no-video")
        self.player = self.instance.media_player_new()
        
        # 音频分析相关
        self.is_playing = False
        self.analyzer_thread = None
        self.stop_analyzer = False
        self.audio_data = np.zeros(64)  # 存储音频数据用于可视化
        
        # 预设电台列表
        self.radio_stations = {
            "KEXP": "http://live-mp3-128.kexp.org/kexp128.mp3",
            "法国国际广播": "http://rfim.ice.infomaniak.ch/rfim-128.mp3",
            "德国之声": "http://st01.dlf.de/dlf/01/128/mp3/stream.mp3",
        }
        
        # 创建界面
        self.create_widgets()
        
        # 启动事件循环
        self.loop = asyncio.get_event_loop()
        self.asyncio_thread = threading.Thread(target=self.run_asyncio_loop, daemon=True)
        self.asyncio_thread.start()
    
    def run_asyncio_loop(self):
        """在单独的线程中运行asyncio事件循环"""
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()
    
    def create_widgets(self):
        """创建苹果风格的界面"""
        # 创建自定义字体
        title_font = font.Font(family="SF Pro Display", size=24, weight="bold")
        subtitle_font = font.Font(family="SF Pro Display", size=16, weight="bold")
        normal_font = font.Font(family="SF Pro Display", size=13)
        
        # 顶部标题
        title_frame = tk.Frame(self.root, bg="#ffffff", height=60, relief=tk.FLAT)
        title_frame.pack(fill=tk.X, pady=(10, 5), padx=15)
        title_frame.pack_propagate(0)
        title_frame.configure(highlightbackground="#d2d2d7", highlightthickness=1, bd=0)
        
        title_label = tk.Label(title_frame, text="网络收音机", font=title_font, bg="#ffffff", fg="#000000")
        title_label.pack(expand=True)
        
        # 电台选择框架
        control_frame = tk.Frame(self.root, bg="#f5f5f7", padx=15, pady=10)
        control_frame.pack(fill=tk.X)
        
        # 左侧电台选择
        select_frame = tk.Frame(control_frame, bg="#f5f5f7")
        select_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        tk.Label(select_frame, text="选择电台:", bg="#f5f5f7", fg="#636366", font=subtitle_font).pack(side=tk.LEFT, padx=(0, 10), pady=5)
        
        # 电台下拉菜单
        self.station_var = tk.StringVar()
        self.station_combo = ttk.Combobox(select_frame, textvariable=self.station_var, width=30, font=normal_font)
        self.station_combo['values'] = list(self.radio_stations.keys())
        self.station_combo.current(0)
        self.station_combo.pack(side=tk.LEFT, padx=(0, 10), pady=5)
        
        # 自定义下拉菜单样式
        style = ttk.Style()
        style.configure('TCombobox', fieldbackground='#ffffff', background='#ffffff', bordercolor='#d2d2d7', darkcolor='#d2d2d7', lightcolor='#d2d2d7', relief=tk.FLAT)
        style.map('TCombobox', fieldbackground=[('readonly', '#ffffff')])
        
        # 右侧控制区域
        control_buttons = tk.Frame(control_frame, bg="#f5f5f7")
        control_buttons.pack(side=tk.RIGHT, pady=5)
        
        # 音量控制
        volume_frame = tk.Frame(control_buttons, bg="#f5f5f7")
        volume_frame.pack(side=tk.RIGHT, padx=(10, 0))
        
        tk.Label(volume_frame, text="音量:", bg="#f5f5f7", fg="#636366", font=normal_font).pack(side=tk.LEFT, padx=(0, 5), pady=5)
        
        # 创建自定义音量滑块
        self.volume_scale = tk.Scale(volume_frame, from_=0, to=100, orient=tk.HORIZONTAL, 
                                    length=120, bg="#f5f5f7", fg="#0071e3", troughcolor="#d2d2d7",
                                    highlightthickness=0, command=self.set_volume, relief=tk.FLAT)
        self.volume_scale.set(70)
        self.volume_scale.pack(side=tk.LEFT, pady=5)
        
        # 播放/暂停按钮
        self.play_pause_btn = tk.Button(control_buttons, text="播放", font=normal_font, 
                                       bg="#0071e3", fg="white", width=10, command=self.toggle_playback, 
                                       relief=tk.FLAT, padx=10, pady=5)
        self.play_pause_btn.pack(side=tk.RIGHT, padx=(0, 10), pady=5)
        self.play_pause_btn.configure(highlightbackground="#0071e3", highlightthickness=2, bd=0)
        
        # 当前播放信息框架
        info_frame = tk.Frame(self.root, bg="#ffffff", padx=20, pady=10, relief=tk.FLAT)
        info_frame.pack(fill=tk.X, pady=(5, 10), padx=15)
        info_frame.configure(highlightbackground="#d2d2d7", highlightthickness=1, bd=0)
        
        self.current_station = tk.Label(info_frame, text="当前电台: KEXP", 
                                       font=subtitle_font, bg="#ffffff", fg="#000000")
        self.current_station.pack(side=tk.LEFT)
        
        self.status_label = tk.Label(info_frame, text="状态: 就绪", 
                                    font=normal_font, bg="#ffffff", fg="#636366")
        self.status_label.pack(side=tk.RIGHT)
        
        # 波形显示框架 - 移除标题
        waveform_frame = tk.Frame(self.root, bg="#ffffff", padx=0, pady=0, relief=tk.FLAT)
        waveform_frame.pack(fill=tk.BOTH, expand=True, pady=(5, 15), padx=15)
        waveform_frame.configure(highlightbackground="#d2d2d7", highlightthickness=1, bd=0)
        
        # 创建波形图 - 使用垂直矩形，调整y轴范围使波形可以接触顶部
        self.fig = Figure(figsize=(7, 4), dpi=100)
        self.ax = self.fig.add_subplot(111)
        
        # 设置渐变背景
        self.fig.patch.set_facecolor('#ffffff')
        self.ax.set_facecolor('#f5f5f7')
        
        # 创建渐变色 - 苹果风格蓝色渐变
        self.colors = LinearSegmentedColormap.from_list('apple_cmap', ['#5ac8fa', '#0071e3'])
        
        # 初始化柱状图
        self.x = np.arange(64)
        self.bar_container = self.ax.bar(self.x, np.zeros(64), width=0.8, 
                                       color=self.colors(0.5), edgecolor='#ffffff')
        
        # 设置图表属性 - 调整y轴范围使波形可以接触顶部
        self.ax.set_ylim(0, 1.0)  # 减小上限，使波形更容易接触顶部
        self.ax.set_xlim(-0.5, 63.5)
        self.ax.set_title("音频波形", color='#000000', fontsize=12)
        self.ax.set_xlabel("频率", color='#636366', fontsize=10)
        self.ax.set_ylabel("振幅", color='#636366', fontsize=10)
        
        # 隐藏刻度线
        self.ax.tick_params(axis='x', colors='#636366')
        self.ax.tick_params(axis='y', colors='#636366')
        
        # 添加网格线
        self.ax.grid(True, linestyle='--', alpha=0.3, color='#d2d2d7')
        
        # 创建画布，填充整个框架
        self.canvas = FigureCanvasTkAgg(self.fig, master=waveform_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # 初始化动画
        self.ani = animation.FuncAnimation(self.fig, self.update_waveform, interval=50, 
                                          blit=True, cache_frame_data=False)
    
    def update_waveform(self, frame):
        """更新波形图"""
        # 使用音频数据更新柱状图高度和颜色
        for i, rect in enumerate(self.bar_container):
            # 增加波形幅度，使其更容易接触顶部
            height = min(1.0, self.audio_data[i] * 1.2)  # 放大1.2倍，确保不超过上限
            rect.set_height(height)
            # 根据高度设置颜色（渐变效果）
            color_val = min(1.0, height * 1.5)  # 增强颜色变化
            rect.set_color(self.colors(color_val))
        
        return self.bar_container
    
    def toggle_playback(self):
        if self.is_playing:
            self.stop_playback()
        else:
            self.start_playback()
    
    async def check_url_valid(self, url):
        """异步检查URL是否有效"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.head(url, timeout=5) as response:
                    return response.status < 400
        except Exception as e:
            print(f"URL检查失败: {e}")
            return False
    
    async def load_radio_async(self, url):
        """异步加载电台"""
        valid = await self.check_url_valid(url)
        if not valid:
            return False
            
        # 停止当前播放
        self.player.stop()
        
        # 设置新的媒体
        media = self.instance.media_new(url)
        self.player.set_media(media)
        
        # 添加网络选项以提高兼容性
        media.add_option(":network-caching=1500")  # 增加缓存以提高稳定性
        media.add_option(":http-reconnect")
        
        # 开始播放
        self.player.play()
        
        # 更可靠的状态检查
        start_time = time.time()
        while time.time() - start_time < 8:  # 增加等待时间
            state = self.player.get_state()
            if state == vlc.State.Playing:
                return True
            elif state in [vlc.State.Error, vlc.State.Ended]:
                break
            await asyncio.sleep(0.1)
        
        return False
    
    def start_playback(self):
        """开始播放电台"""
        station_name = self.station_var.get()
        station_url = self.radio_stations.get(station_name)
        
        if not station_url:
            messagebox.showerror("错误", "未找到所选电台的URL")
            return
        
        # 更新状态
        self.current_station.config(text=f"当前电台: {station_name}")
        self.status_label.config(text="状态: 连接中...")
        self.play_pause_btn.config(text="暂停", bg="#ff3b30")
        
        # 禁用按钮防止重复点击
        self.play_pause_btn.config(state=tk.DISABLED)
        
        # 异步加载电台
        asyncio.run_coroutine_threadsafe(self._start_playback_coro(station_url), self.loop)
    
    async def _start_playback_coro(self, url):
        """异步播放协程"""
        success = await self.load_radio_async(url)
        
        # 在主线程中更新UI
        self.root.after(0, lambda: self._on_playback_started(success))
    
    def _on_playback_started(self, success):
        """播放开始后的回调"""
        # 重新启用按钮
        self.play_pause_btn.config(state=tk.NORMAL)
        
        if success:
            self.is_playing = True
            self.status_label.config(text="状态: 正在播放")
            
            # 启动音频分析线程
            self.stop_analyzer = False
            if self.analyzer_thread is None or not self.analyzer_thread.is_alive():
                self.analyzer_thread = threading.Thread(target=self.analyze_audio)
                self.analyzer_thread.daemon = True
                self.analyzer_thread.start()
        else:
            self.status_label.config(text="状态: 播放失败")
            self.play_pause_btn.config(text="播放", bg="#0071e3")
            
            # 获取更详细的错误信息
            error_msg = "无法连接到所选电台。\n\n"
            error_msg += "可能的原因:\n"
            error_msg += "- 电台地址已更改或不可用\n"
            error_msg += "- 网络连接问题\n"
            error_msg += "- VLC播放器配置不正确"
            
            messagebox.showerror("播放错误", error_msg)
    
    def stop_playback(self):
        """停止播放"""
        self.is_playing = False
        self.stop_analyzer = True
        self.player.stop()
        self.play_pause_btn.config(text="播放", bg="#0071e3")
        self.status_label.config(text="状态: 已停止")
        
        # 清空波形图
        self.audio_data = np.zeros(64)
    
    def set_volume(self, volume):
        """设置音量"""
        self.player.audio_set_volume(int(volume))
    
    def analyze_audio(self):
        """音频分析线程，更新波形显示"""
        # 尝试使用PyAudio获取真实音频数据
        try:
            import pyaudio
            
            # 尝试获取默认音频输入设备
            pa = pyaudio.PyAudio()
            device_index = None
            
            # 查找默认输入设备
            for i in range(pa.get_device_count()):
                device_info = pa.get_device_info_by_index(i)
                if device_info['maxInputChannels'] > 0 and "default" in device_info['name'].lower():
                    device_index = i
                    break
            
            # 如果没有找到默认设备，使用第一个可用设备
            if device_index is None:
                for i in range(pa.get_device_count()):
                    device_info = pa.get_device_info_by_index(i)
                    if device_info['maxInputChannels'] > 0:
                        device_index = i
                        break
            
            if device_index is None:
                raise RuntimeError("未找到可用的音频输入设备")
            
            # 打开音频流
            stream = pa.open(format=pyaudio.paInt16,
                             channels=1,
                             rate=44100,
                             input=True,
                             input_device_index=device_index,
                             frames_per_buffer=1024)
            
            print(f"使用音频设备: {pa.get_device_info_by_index(device_index)['name']}")
            
            while not self.stop_analyzer and self.is_playing:
                try:
                    # 读取音频数据
                    data = stream.read(1024, exception_on_overflow=False)
                    audio_data = np.frombuffer(data, dtype=np.int16)
                    
                    # 归一化音频数据
                    if len(audio_data) > 0:
                        # 计算FFT获取频谱
                        fft_data = np.abs(np.fft.rfft(audio_data))
                        fft_data = fft_data / np.max(fft_data) if np.max(fft_data) > 0 else fft_data
                        
                        # 下采样到64个频段
                        target_bins = 64
                        bin_width = len(fft_data) // target_bins
                        downsampled = np.zeros(target_bins)
                        
                        for i in range(target_bins):
                            start = i * bin_width
                            end = min(start + bin_width, len(fft_data))
                            if start < end:
                                downsampled[i] = np.mean(fft_data[start:end])
                        
                        # 更新音频数据
                        self.audio_data = downsampled
                    
                    # 控制更新频率
                    time.sleep(0.03)
                except Exception as e:
                    print(f"音频分析错误: {e}")
                    # 回退到随机波形
                    self.audio_data = np.random.uniform(0, 1, 64)
                    time.sleep(0.1)
            
            # 关闭音频流
            if stream:
                stream.stop_stream()
                stream.close()
            if pa:
                pa.terminate()
                
        except Exception as e:
            print(f"无法使用PyAudio: {e}")
            print("使用随机波形代替")
            
            # 如果没有安装pyaudio或无法获取音频设备，使用随机波形
            while not self.stop_analyzer and self.is_playing:
                try:
                    # 生成随机波形，模拟音频
                    random_wave = np.random.uniform(0, 1, 64)
                    
                    # 添加一些连贯性，使波形变化更自然
                    self.audio_data = 0.7 * self.audio_data + 0.3 * random_wave
                    
                    # 控制更新频率
                    time.sleep(0.05)
                except Exception as e:
                    print(f"随机波形生成错误: {e}")
                    break

if __name__ == "__main__":
    root = tk.Tk()
    app = InternetRadio(root)
    
    # 添加窗口关闭时的清理代码
    def on_closing():
        app.stop_playback()
        app.loop.call_soon_threadsafe(app.loop.stop)
        root.destroy()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()        