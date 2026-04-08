import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from urllib.parse import urlparse
import threading
import queue
import json
from datetime import datetime
import os
import sys
import requests
import random
import math
import logging
from io import BytesIO
from PIL import Image, ImageTk, ImageDraw

# 配置日志
logging.basicConfig(
    filename='radio_player.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def find_vlc_path():
    """查找VLC库的安装路径"""
    if sys.platform.startswith('win'):
        # Windows系统
        possible_paths = [
            r'C:\Program Files\VideoLAN\VLC',
            r'C:\Program Files (x86)\VideoLAN\VLC',
            # 添加其他可能的路径
        ]
        for path in possible_paths:
            if os.path.exists(path) and os.path.exists(os.path.join(path, 'libvlc.dll')):
                return path
        return None
    elif sys.platform.startswith('linux'):
        # Linux系统
        for path in ['/usr/bin/vlc', '/usr/local/bin/vlc']:
            if os.path.exists(path):
                return os.path.dirname(path)
    elif sys.platform.startswith('darwin'):
        # macOS系统
        path = '/Applications/VLC.app/Contents/MacOS/lib'
        if os.path.exists(path):
            return path
    return None

# 设置VLC库路径
vlc_path = find_vlc_path()
if vlc_path:
    logging.info(f"找到VLC库路径: {vlc_path}")
    try:
        # 对于Python 3.8+
        if hasattr(os, 'add_dll_directory'):
            os.add_dll_directory(vlc_path)
        else:
            os.environ['PATH'] = vlc_path + ';' + os.environ['PATH']
        import vlc
        logging.info("VLC成功加载！")
    except Exception as e:
        logging.error(f"加载VLC失败: {e}")
else:
    logging.warning("警告: 无法找到VLC库，请确保已安装VLC")
    # 可以在这里提供手动设置路径的选项

class AsyncTask:
    """异步任务处理类"""
    def __init__(self, root):
        self.root = root
        self.queue = queue.Queue()
        self.root.after(100, self._process_queue)
    
    def run(self, func, callback=None, args=(), kwargs={}):
        """在后台线程中运行函数"""
        def wrapper():
            result = None
            error = None
            try:
                result = func(*args, **kwargs)
            except Exception as e:
                error = e
            self.queue.put((callback, result, error))
        
        threading.Thread(target=wrapper, daemon=True).start()
    
    def _process_queue(self):
        """处理队列中的回调"""
        while not self.queue.empty():
            try:
                callback, result, error = self.queue.get()
                if callback:
                    if error:
                        callback(None, error)
                    else:
                        callback(result, None)
            except queue.Empty:
                pass
        self.root.after(100, self._process_queue)

class Oscilloscope:
    """示波器声波可视化效果"""
    def __init__(self, canvas, width=300, height=100):
        self.canvas = canvas
        self.width = width
        self.height = height
        self.wave_points = []
        self.max_points = 100
        self.amplitude = height // 2
        self.center_y = height // 2
        self.wave_color = "#4a7abc"
        self.bg_color = "#ffffff"
        self.is_animating = False
        
        # 创建背景和波形
        self.canvas.configure(width=width, height=height, bg=self.bg_color)
        self.draw_wave()
    
    def start_animation(self):
        """开始动画"""
        self.is_animating = True
        self.update_wave()
    
    def stop_animation(self):
        """停止动画"""
        self.is_animating = False
        self.clear_wave()
    
    def clear_wave(self):
        """清除波形"""
        self.canvas.delete("all")
        self.wave_points = []
    
    def draw_wave(self):
        """绘制波形"""
        self.canvas.delete("wave")
        
        if not self.wave_points:
            # 绘制基线
            self.canvas.create_line(0, self.center_y, self.width, self.center_y, 
                                   fill="#cccccc", width=1, tags="wave")
            return
            
        # 绘制波形
        points = []
        for i, point in enumerate(self.wave_points):
            x = i * (self.width / self.max_points)
            y = self.center_y - point * self.amplitude
            points.append(x)
            points.append(y)
        
        if len(points) >= 4:  # 至少需要两个点来绘制线
            self.canvas.create_line(points, fill=self.wave_color, width=2, 
                                   smooth=True, tags="wave")
    
    def update_wave(self):
        """更新波形"""
        if not self.is_animating:
            return
            
        # 获取音频数据（模拟）
        # 实际应用中应从VLC播放器获取音频数据
        audio_data = self.get_audio_data()
        
        # 更新波形点
        self.wave_points.append(audio_data)
        if len(self.wave_points) > self.max_points:
            self.wave_points.pop(0)
        
        # 绘制新波形
        self.draw_wave()
        
        # 安排下一次更新
        self.canvas.after(50, self.update_wave)
    
    def get_audio_data(self):
        """获取音频数据（模拟）
        
        实际应用中应从VLC播放器获取音频数据
        这里使用随机值模拟音频波动
        """
        if not hasattr(self, 'last_value'):
            self.last_value = 0
        
        # 平滑过渡到新的随机值
        target = random.uniform(0.1, 0.9)
        self.last_value = self.last_value + (target - self.last_value) * 0.2
        return self.last_value

class RadioListItem(tk.Frame):
    """自定义电台列表项，模仿微信好友列表样式"""
    def __init__(self, parent, station, select_command=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.station = station
        self.select_command = select_command
        self.selected = False
        
        # 配置样式
        self.configure(bg="white")
        self.grid_columnconfigure(1, weight=1)
        
        # 创建电台图标容器
        self.icon_frame = tk.Frame(self, width=48, height=48, bg="#e0e0e0")
        self.icon_frame.grid(row=0, column=0, padx=(10, 10), pady=8, sticky="nsew")
        self.icon_frame.grid_propagate(False)
        
        # 电台图标
        self.station_icon = tk.Label(self.icon_frame, bg="#e0e0e0")
        self.station_icon.place(relx=0.5, rely=0.5, anchor="center")
        
        # 电台信息容器
        self.info_frame = tk.Frame(self, bg="white")
        self.info_frame.grid(row=0, column=1, sticky="nsew")
        
        # 电台名称
        self.name_label = tk.Label(self.info_frame, text=station.get("name", "未知电台"), 
                                  font=("SimHei", 10, "bold"), bg="white", anchor="w")
        self.name_label.pack(fill="x", padx=(0, 10), pady=(8, 0))
        
        # 电台国家/分类
        country = station.get("country", "")
        category = station.get("tags", "")
        info_text = ""
        if country:
            info_text += country
        if category:
            if info_text:
                info_text += " | "
            info_text += category.split(",")[0]  # 只显示第一个分类标签
        
        self.info_label = tk.Label(self.info_frame, text=info_text, 
                                  font=("SimHei", 9), bg="white", fg="#666666", anchor="w")
        self.info_label.pack(fill="x", padx=(0, 10), pady=(2, 8))
        
        # 添加分隔线
        self.separator = tk.Frame(self, height=1, bg="#e0e0e0")
        self.separator.grid(row=1, column=0, columnspan=2, sticky="ew")
        
        # 绑定点击事件
        self.bind("<Button-1>", self.on_click)
        self.name_label.bind("<Button-1>", self.on_click)
        self.info_label.bind("<Button-1>", self.on_click)
        self.icon_frame.bind("<Button-1>", self.on_click)
        self.station_icon.bind("<Button-1>", self.on_click)
    
    def on_click(self, event=None):
        """处理点击事件"""
        if self.select_command:
            self.select_command(self.station)
    
    def set_selected(self, selected):
        """设置选中状态"""
        self.selected = selected
        if selected:
            self.configure(bg="#f0f0f0")
            self.info_frame.configure(bg="#f0f0f0")
            self.name_label.configure(bg="#f0f0f0")
            self.info_label.configure(bg="#f0f0f0")
        else:
            self.configure(bg="white")
            self.info_frame.configure(bg="white")
            self.name_label.configure(bg="white")
            self.info_label.configure(bg="white")
    
    def set_icon(self, image):
        """设置图标"""
        self.station_icon.config(image=image)
        self.station_icon.image = image

class RadioListBox(tk.Frame):
    """自定义电台列表，模仿微信好友列表样式"""
    def __init__(self, parent, select_command=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.select_command = select_command
        self.items = []
        self.selected_item = None
        
        # 创建滚动条
        self.scrollbar = tk.Scrollbar(self, orient=tk.VERTICAL)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 创建画布
        self.canvas = tk.Canvas(self, yscrollcommand=self.scrollbar.set, bg="white")
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 配置滚动条
        self.scrollbar.config(command=self.canvas.yview)
        
        # 创建内容框架
        self.content_frame = tk.Frame(self.canvas, bg="white")
        self.canvas_frame = self.canvas.create_window((0, 0), window=self.content_frame, anchor="nw")
        
        # 绑定事件
        self.content_frame.bind("<Configure>", self.on_frame_configure)
        self.canvas.bind("<Configure>", self.on_canvas_configure)
        
        # 绑定鼠标滚轮事件
        self.canvas.bind_all("<MouseWheel>", self.on_mousewheel)
        self.canvas.bind_all("<Button-4>", self.on_mousewheel)
        self.canvas.bind_all("<Button-5>", self.on_mousewheel)
    
    def on_frame_configure(self, event):
        """当内容框架大小改变时，更新画布的滚动区域"""
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def on_canvas_configure(self, event):
        """当画布大小改变时，调整内容框架的宽度"""
        self.canvas.itemconfig(self.canvas_frame, width=event.width)
    
    def on_mousewheel(self, event):
        """处理鼠标滚轮事件"""
        if event.num == 4 or event.delta > 0:
            self.canvas.yview_scroll(-1, "units")
        else:
            self.canvas.yview_scroll(1, "units")
    
    def add_station(self, station):
        """添加电台到列表"""
        def select_callback(station):
            self.select_station(station)
            if self.select_command:
                self.select_command(station)
        
        item = RadioListItem(self.content_frame, station, select_callback)
        item.pack(fill=tk.X)
        self.items.append(item)
    
    def clear(self):
        """清空列表"""
        for item in self.items:
            item.destroy()
        self.items = []
        self.selected_item = None
    
    def select_station(self, station):
        """选中指定电台"""
        for item in self.items:
            if item.station == station:
                item.set_selected(True)
                self.selected_item = item
            else:
                item.set_selected(False)
    
    def populate(self, stations):
        """填充列表"""
        self.clear()
        for station in stations:
            self.add_station(station)

class InternetRadioPlayer:
    def __init__(self, root):
        self.root = root
        self.root.title("网络收音机ver1.0")
        self.root.geometry("700x650")  # 增加窗口高度以容纳示波器
        self.root.resizable(True, True)
        self.root.configure(bg="#f0f0f0")
        
        # 确保中文显示正常
        self.font_family = ("SimHei", "WenQuanYi Micro Hei", "Heiti TC", "Arial")
        
        # 初始化VLC实例和播放器
        self.instance = vlc.Instance()
        self.player = self.instance.media_player_new()
        
        # 存储电台数据
        self.radio_stations = []
        self.current_station = None
        self.current_volume = 70  # VLC使用0-100的音量范围
        self.is_playing = False
        
        # 异步任务处理器
        self.async_task = AsyncTask(root)
        
        # 配置文件路径
        self.config_file = "radioCfg.txt"
        
        # 图像缓存
        self.image_cache = {}
        
        # 创建UI组件
        self.create_widgets()
        
        # 加载电台数据（优先从配置文件加载）
        self.load_radio_stations()
        
        # 设置初始音量
        self.player.audio_set_volume(self.current_volume)
        self.volume_slider.set(self.current_volume)
    
    def create_widgets(self):
        # 顶部标题
        header_frame = tk.Frame(self.root, bg="#4a7abc", height=60)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        title_label = tk.Label(header_frame, text="网络收音机", font=(self.font_family[0], 24, "bold"), 
                             bg="#4a7abc", fg="white")
        title_label.pack(pady=10)
        
        # 主内容框架
        main_frame = tk.Frame(self.root, bg="#f0f0f0")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 左侧电台列表框架
        left_frame = tk.Frame(main_frame, bg="#f0f0f0", width=250)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        # 分类标签
        category_label = tk.Label(left_frame, text="电台分类", font=(self.font_family[0], 12, "bold"), 
                                bg="#f0f0f0")
        category_label.pack(anchor=tk.W, pady=(0, 5))
        
        # 分类下拉菜单
        self.category_var = tk.StringVar()
        self.category_var.set("全部")
        self.category_combo = ttk.Combobox(left_frame, textvariable=self.category_var, state="readonly",
                                         width=25)
        self.category_combo.pack(anchor=tk.W, pady=(0, 10))
        self.category_combo.bind("<<ComboboxSelected>>", self.filter_stations)
        
        # 创建自定义电台列表
        self.station_list = RadioListBox(left_frame, select_command=self.on_station_select)
        self.station_list.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 右侧播放控制框架
        right_frame = tk.Frame(main_frame, bg="#f0f0f0", width=400)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # 当前电台信息 - 使用更详细的信息面板
        info_frame = tk.Frame(right_frame, bg="#ffffff", relief=tk.RAISED, bd=1)
        info_frame.pack(fill=tk.X, padx=10, pady=(0, 10), ipady=5)
        
        # 信息面板分为左右两部分
        info_left_frame = tk.Frame(info_frame, bg="#ffffff")
        info_left_frame.pack(side=tk.LEFT, padx=10, pady=10)
        
        info_right_frame = tk.Frame(info_frame, bg="#ffffff")
        info_right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 电台图标
        self.station_icon_label = tk.Label(info_left_frame, bg="#ffffff", width=100, height=100)
        self.station_icon_label.pack()
        
        # 默认图标
        self.default_image = self.create_default_image(100, 100)
        self.station_icon_label.config(image=self.default_image)
        
        # 电台名称
        self.station_name_label = tk.Label(info_right_frame, text="选择一个电台开始播放", 
                                        font=(self.font_family[0], 14, "bold"), bg="#ffffff", wraplength=200)
        self.station_name_label.pack(pady=(5, 0), anchor=tk.W)
        
        # 分隔线
        separator = tk.Frame(info_right_frame, height=1, bg="#cccccc")
        separator.pack(fill=tk.X, padx=0, pady=5)
        
        # 电台详细信息
        self.station_info_frame = tk.Frame(info_right_frame, bg="#ffffff")
        self.station_info_frame.pack(fill=tk.X, padx=0, pady=(0, 5))
        
        # 创建标签网格来显示详细信息
        self.station_country_label = tk.Label(self.station_info_frame, text="国家: ", 
                                           font=(self.font_family[0], 10), bg="#ffffff", anchor=tk.W)
        self.station_country_label.grid(row=0, column=0, sticky=tk.W, pady=2)
        
        self.station_country_value = tk.Label(self.station_info_frame, text="未知", 
                                           font=(self.font_family[0], 10), bg="#ffffff", anchor=tk.W)
        self.station_country_value.grid(row=0, column=1, sticky=tk.W, pady=2)
        
        self.station_language_label = tk.Label(self.station_info_frame, text="语言: ", 
                                            font=(self.font_family[0], 10), bg="#ffffff", anchor=tk.W)
        self.station_language_label.grid(row=1, column=0, sticky=tk.W, pady=2)
        
        self.station_language_value = tk.Label(self.station_info_frame, text="未知", 
                                            font=(self.font_family[0], 10), bg="#ffffff", anchor=tk.W)
        self.station_language_value.grid(row=1, column=1, sticky=tk.W, pady=2)
        
        self.station_bitrate_label = tk.Label(self.station_info_frame, text="比特率: ", 
                                           font=(self.font_family[0], 10), bg="#ffffff", anchor=tk.W)
        self.station_bitrate_label.grid(row=2, column=0, sticky=tk.W, pady=2)
        
        self.station_bitrate_value = tk.Label(self.station_info_frame, text="未知", 
                                           font=(self.font_family[0], 10), bg="#ffffff", anchor=tk.W)
        self.station_bitrate_value.grid(row=2, column=1, sticky=tk.W, pady=2)
        
        self.station_codec_label = tk.Label(self.station_info_frame, text="编码: ", 
                                          font=(self.font_family[0], 10), bg="#ffffff", anchor=tk.W)
        self.station_codec_label.grid(row=3, column=0, sticky=tk.W, pady=2)
        
        self.station_codec_value = tk.Label(self.station_info_frame, text="未知", 
                                          font=(self.font_family[0], 10), bg="#ffffff", anchor=tk.W)
        self.station_codec_value.grid(row=3, column=1, sticky=tk.W, pady=2)
        
        # 播放状态
        self.play_status_frame = tk.Frame(info_right_frame, bg="#ffffff")
        self.play_status_frame.pack(fill=tk.X, padx=0, pady=(5, 0))
        
        self.play_status_label = tk.Label(self.play_status_frame, text="状态: 就绪", 
                                        font=(self.font_family[0], 10, "bold"), bg="#ffffff", fg="#666666")
        self.play_status_label.pack(anchor=tk.W)
        
        # 示波器波形显示
        oscilloscope_frame = tk.Frame(right_frame, bg="#f0f0f0")
        oscilloscope_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        oscilloscope_label = tk.Label(oscilloscope_frame, text="音频波形", 
                                    font=(self.font_family[0], 10, "bold"), bg="#f0f0f0")
        oscilloscope_label.pack(anchor=tk.W, pady=(0, 5))
        
        self.oscilloscope_canvas = tk.Canvas(oscilloscope_frame, bg="#ffffff", 
                                           width=380, height=100)
        self.oscilloscope_canvas.pack(fill=tk.X)
        
        # 创建示波器实例
        self.oscilloscope = Oscilloscope(self.oscilloscope_canvas, width=380, height=100)
        
        # 播放控制按钮
        control_frame = tk.Frame(right_frame, bg="#f0f0f0")
        control_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        self.play_button = tk.Button(control_frame, text="播放", font=(self.font_family[0], 12), 
                                    bg="#4CAF50", fg="white", width=10, command=self.play_radio)
        self.play_button.pack(side=tk.LEFT, padx=(0, 10))
        
        self.pause_button = tk.Button(control_frame, text="暂停", font=(self.font_family[0], 12), 
                                    bg="#f44336", fg="white", width=10, command=self.pause_radio)
        self.pause_button.pack(side=tk.LEFT, padx=(0, 10))
        self.pause_button.config(state=tk.DISABLED)
        
        self.stop_button = tk.Button(control_frame, text="停止", font=(self.font_family[0], 12), 
                                    bg="#FF9800", fg="white", width=10, command=self.stop_radio)
        self.stop_button.pack(side=tk.LEFT, padx=(0, 10))
        self.stop_button.config(state=tk.DISABLED)
        
        # 音量控制
        volume_frame = tk.Frame(right_frame, bg="#f0f0f0")
        volume_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        volume_label = tk.Label(volume_frame, text="音量:", font=(self.font_family[0], 10), bg="#f0f0f0")
        volume_label.pack(side=tk.LEFT, padx=(0, 5))
        
        self.volume_slider = tk.Scale(volume_frame, from_=0, to=100, orient=tk.HORIZONTAL, 
                                     length=200, command=self.set_volume)
        self.volume_slider.pack(side=tk.LEFT)
        
        # 状态栏
        status_frame = tk.Frame(self.root, bg="#e0e0e0", height=30)
        status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.status_label = tk.Label(status_frame, text="就绪", font=(self.font_family[0], 10), 
                                   bg="#e0e0e0", anchor=tk.W)
        self.status_label.pack(side=tk.LEFT, padx=10, pady=5)
        
        self.time_label = tk.Label(status_frame, text="", font=(self.font_family[0], 10), 
                                 bg="#e0e0e0", anchor=tk.E)
        self.time_label.pack(side=tk.RIGHT, padx=10, pady=5)
        self.update_time()
    
    def create_default_image(self, width, height):
        """创建默认图像"""
        image = Image.new('RGB', (width, height), color='#e0e0e0')
        draw = ImageDraw.Draw(image)
        draw.text((width//2 - 20, height//2 - 10), "No Image", fill=(100, 100, 100))
        return ImageTk.PhotoImage(image)
    
    def load_radio_stations(self):
        """加载电台数据（优先从配置文件加载）"""
        self.status_label.config(text="正在加载电台列表...")
        self.play_button.config(state=tk.DISABLED)
        
        # 检查配置文件是否存在
        if os.path.exists(self.config_file):
            logging.info(f"找到配置文件: {self.config_file}")
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    self.radio_stations = json.load(f)
                    logging.info(f"从配置文件加载了 {len(self.radio_stations)} 个电台")
                    self._on_radio_stations_loaded(self.radio_stations, None)
                    return
            except Exception as e:
                logging.error(f"读取配置文件失败: {e}")
                messagebox.showerror("错误", f"读取配置文件失败: {e}")
        
        # 如果配置文件不存在或读取失败，则从网络加载
        logging.info("配置文件不存在或读取失败，从网络加载电台数据")
        self.async_task.run(
            func=self._load_radio_stations,
            callback=self._on_radio_stations_loaded
        )
    
    def _load_radio_stations(self):
        """实际执行电台加载的函数"""
        try:
            # 获取热门电台
            url = "https://de1.api.radio-browser.info/json/stations/search?order=clickcount&reverse=true&limit=200"
            response = requests.get(url)
            
            if response.status_code == 200:
                return response.json()
            else:
                raise Exception(f"HTTP错误 {response.status_code}")
        except Exception as e:
            raise e
    
    def _on_radio_stations_loaded(self, result, error):
        """电台加载完成后的回调函数"""
        if error:
            self.status_label.config(text=f"加载电台失败: {str(error)}")
            messagebox.showerror("错误", f"无法获取电台列表: {str(error)}")
            self.play_button.config(state=tk.DISABLED)
            return
        
        self.radio_stations = result
        
        # 保存到配置文件
        self.save_radio_stations()
        
        # 提取分类
        categories = set()
        categories.add("全部")
        for station in self.radio_stations:
            if "tags" in station and station["tags"]:
                for tag in station["tags"].split(","):
                    categories.add(tag.strip())
        
        self.category_combo['values'] = sorted(list(categories))
        
        # 填充电台列表
        self.populate_station_list(self.radio_stations)
        self.status_label.config(text=f"已加载 {len(self.radio_stations)} 个电台")
        self.play_button.config(state=tk.NORMAL)
    
    def save_radio_stations(self):
        """保存电台数据到配置文件"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.radio_stations, f, ensure_ascii=False, indent=2)
            logging.info(f"成功保存 {len(self.radio_stations)} 个电台到配置文件")
        except Exception as e:
            logging.error(f"保存配置文件失败: {e}")
            messagebox.showerror("错误", f"保存配置文件失败: {e}")
    
    def populate_station_list(self, stations):
        """填充电台列表"""
        self.station_list.populate(stations)
    
    def filter_stations(self, event=None):
        """根据分类过滤电台"""
        selected_category = self.category_var.get()
        
        if selected_category == "全部":
            filtered_stations = self.radio_stations
        else:
            filtered_stations = []
            for station in self.radio_stations:
                tags = station.get("tags", "").split(",")
                tags = [tag.strip() for tag in tags]
                if selected_category in tags:
                    filtered_stations.append(station)
        
        self.populate_station_list(filtered_stations)
    
    def on_station_select(self, station):
        """处理电台选择事件"""
        self.current_station = station
        if self.current_station:
            # 更新电台信息显示
            self.update_station_info()
            
            # 更新按钮状态
            self.play_button.config(state=tk.NORMAL)
            self.pause_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.DISABLED)
    
    def update_station_info(self):
        """更新电台信息显示"""
        if not self.current_station:
            return
            
        name = self.current_station.get("name", "未知电台")
        country = self.current_station.get("country", "未知")
        language = self.current_station.get("language", "未知")
        bitrate = self.current_station.get("bitrate", 0)
        codec = self.current_station.get("codec", "未知")
        favicon = self.current_station.get("favicon", "")
        
        # 更新电台名称
        self.station_name_label.config(text=name)
        
        # 更新详细信息
        self.station_country_value.config(text=country)
        self.station_language_value.config(text=language)
        self.station_bitrate_value.config(text=f"{bitrate} kbps" if bitrate > 0 else "未知")
        self.station_codec_value.config(text=codec)
        
        # 更新播放状态
        status_text = "状态: 就绪"
        if self.is_playing:
            status_text = "状态: 正在播放"
        elif self.player.is_playing():
            status_text = "状态: 正在缓冲..."
        self.play_status_label.config(text=status_text)
        
        # 更新电台图标
        self.load_station_favicon(favicon)
    
    def load_station_favicon(self, url):
        """加载电台图标"""
        # 显示默认图标
        self.station_icon_label.config(image=self.default_image)
        
        # 如果没有URL，则返回
        if not url:
            return
        
        # 检查缓存
        if url in self.image_cache:
            self.station_icon_label.config(image=self.image_cache[url])
            return
        
        # 在后台线程中加载图像
        self.async_task.run(
            func=self._load_image,
            callback=self._on_image_loaded,
            args=(url,)
        )
    
    def _load_image(self, url):
        """在后台线程中加载图像"""
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                image_data = response.content
                image = Image.open(BytesIO(image_data))
                # 调整图像大小
                image = image.resize((100, 100), Image.LANCZOS)
                photo = ImageTk.PhotoImage(image)
                return photo
            else:
                raise Exception(f"HTTP错误 {response.status_code}")
        except Exception as e:
            logging.error(f"加载图像失败: {url}, 错误: {str(e)}")
            return None
    
    def _on_image_loaded(self, result, error):
        """图像加载完成后的回调"""
        if error or not result:
            logging.warning("使用默认图像")
            return
        
        # 缓存图像
        if self.current_station and 'favicon' in self.current_station:
            self.image_cache[self.current_station['favicon']] = result
            # 检查当前显示的电台是否仍然是加载图像的电台
            if self.current_station and self.current_station.get('favicon') == self.current_station['favicon']:
                self.station_icon_label.config(image=result)
    
    def check_url_availability(self, url):
        """检查URL可用性"""
        logging.info(f"开始检查URL可用性: {url}")
        
        try:
            # 尝试HEAD请求获取响应头
            response = requests.head(url, timeout=5)
            
            # 记录响应状态码
            logging.info(f"URL检查响应状态码: {response.status_code}")
            
            # 检查响应状态码
            if response.status_code in (200, 301, 302, 307, 308):
                # 获取实际播放URL（处理重定向）
                actual_url = response.url
                if actual_url != url:
                    logging.info(f"实际播放URL: {actual_url}")
                
                # 检查Content-Type头是否为音频类型
                content_type = response.headers.get('Content-Type', '')
                logging.info(f"Content-Type: {content_type}")
                
                # 简单检查Content-Type是否为音频类型
                if 'audio' in content_type or 'mpeg' in content_type or 'ogg' in content_type:
                    return True, actual_url, None
                else:
                    error_msg = f"不支持的Content-Type: {content_type}"
                    logging.warning(error_msg)
                    return False, url, error_msg
            else:
                error_msg = f"HTTP错误 {response.status_code}"
                logging.warning(error_msg)
                return False, url, error_msg
                
        except requests.exceptions.Timeout:
            error_msg = "连接超时"
            logging.warning(error_msg)
            return False, url, error_msg
        except requests.exceptions.SSLError:
            error_msg = "SSL证书验证失败"
            logging.warning(error_msg)
            return False, url, error_msg
        except requests.exceptions.ConnectionError:
            error_msg = "连接错误，无法访问服务器"
            logging.warning(error_msg)
            return False, url, error_msg
        except Exception as e:
            error_msg = f"未知错误: {str(e)}"
            logging.error(error_msg)
            return False, url, error_msg
    
    def play_radio(self):
        """播放选定的电台"""
        if not self.current_station:
            messagebox.showinfo("提示", "请先选择一个电台")
            return
            
        url = self.current_station.get("url", "")
        if not url:
            messagebox.showinfo("提示", "该电台没有可用的播放URL")
            return
        
        # 更新电台信息显示
        self.update_station_info()
        
        self.status_label.config(text=f"正在检查 {self.current_station.get('name', '电台')} 的链接可用性...")
        self.root.update()
        
        # 在单独的线程中检查URL可用性并播放
        threading.Thread(target=self._play_radio_thread, daemon=True).start()
    
    def _play_radio_thread(self):
        """在后台线程中检查URL可用性并播放电台"""
        try:
            url = self.current_station.get("url", "")
            
            # 检查URL可用性
            is_available, actual_url, error = self.check_url_availability(url)
            
            if not is_available:
                # 使用after方法在主线程中更新UI
                self.root.after(0, lambda: self.status_label.config(text=f"播放失败: {error}"))
                self.root.after(0, lambda: messagebox.showerror("播放错误", f"无法连接到电台: {error}"))
                self.root.after(0, lambda: self.play_button.config(state=tk.NORMAL))
                self.root.after(0, lambda: self.pause_button.config(state=tk.DISABLED))
                self.root.after(0, lambda: self.stop_button.config(state=tk.DISABLED))
                self.root.after(0, lambda: self.update_station_info())
                return
            
            logging.info(f"URL可用，准备播放: {actual_url}")
            
            # 更新UI显示实际播放URL
            self.root.after(0, lambda: self.status_label.config(text=f"正在连接到 {self.current_station.get('name', '电台')}..."))
            self.root.after(0, lambda: self.current_station.update({"url": actual_url}))
            
            # 停止当前示波器动画
            self.root.after(0, self.oscilloscope.stop_animation)
            
            # 停止当前播放
            if self.is_playing:
                self.player.stop()
            
            # 创建新的媒体对象并设置到播放器
            media = self.instance.media_new(actual_url)
            self.player.set_media(media)
            
            # 修复：设置音频输出设备
            self.player.audio_output_set("default")  # 设置默认音频输出设备
            
            # 播放媒体
            if self.player.play() == -1:
                raise Exception("无法播放该电台")
            
            # 等待媒体开始播放
            import time
            start_time = time.time()
            while not self.player.is_playing() and (time.time() - start_time) < 10:
                time.sleep(0.1)
            
            if not self.player.is_playing():
                raise Exception("无法播放该电台，可能是格式不支持")
            
            # 修复：确保音量设置生效
            self.player.audio_set_volume(self.current_volume)
            
            self.is_playing = True
            logging.info(f"开始播放电台: {self.current_station.get('name', '未知')}")
            
            # 使用after方法在主线程中更新UI
            self.root.after(0, lambda: self.status_label.config(text=f"正在播放: {self.current_station.get('name', '电台')}"))
            self.root.after(0, lambda: self.play_button.config(state=tk.DISABLED))
            self.root.after(0, lambda: self.pause_button.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.stop_button.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.update_station_info())
            
            # 启动示波器动画
            self.root.after(1000, self.oscilloscope.start_animation)  # 延迟启动以确保音频已开始
            
        except Exception as e:
            self.is_playing = False
            logging.error(f"播放电台失败: {str(e)}")
            
            # 使用after方法在主线程中更新UI
            self.root.after(0, lambda: self.status_label.config(text=f"播放失败: {str(e)}"))
            self.root.after(0, lambda: messagebox.showerror("播放错误", f"无法播放电台: {str(e)}"))
            self.root.after(0, lambda: self.play_button.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.pause_button.config(state=tk.DISABLED))
            self.root.after(0, lambda: self.stop_button.config(state=tk.DISABLED))
            self.root.after(0, lambda: self.update_station_info())
    
    def pause_radio(self):
        """暂停播放"""
        if self.is_playing:
            self.player.pause()
            self.is_playing = self.player.is_playing()
            status = "已暂停" if not self.is_playing else "已恢复"
            logging.info(f"电台播放{status}: {self.current_station.get('name', '未知')}")
            
            self.status_label.config(text=f"{status}: {self.current_station.get('name', '电台')}")
            
            # 更新按钮状态
            self.play_button.config(state=tk.DISABLED if self.is_playing else tk.NORMAL)
            self.pause_button.config(state=tk.NORMAL if self.is_playing else tk.DISABLED)
            
            # 更新播放状态
            self.update_station_info()
            
            # 暂停/恢复示波器动画
            if self.is_playing:
                self.oscilloscope.start_animation()
            else:
                self.oscilloscope.stop_animation()
    
    def stop_radio(self):
        """停止播放"""
        if self.is_playing or self.player.is_playing():
            self.player.stop()
            self.is_playing = False
            logging.info(f"停止播放电台: {self.current_station.get('name', '未知')}")
            self.status_label.config(text="播放已停止")
            
            # 更新按钮状态
            self.play_button.config(state=tk.NORMAL)
            self.pause_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.DISABLED)
            
            # 更新播放状态
            self.update_station_info()
            
            # 停止示波器动画
            self.oscilloscope.stop_animation()
    
    def set_volume(self, volume_level):
        """设置音量"""
        try:
            volume = int(volume_level)
            self.current_volume = volume
            self.player.audio_set_volume(volume)
            logging.info(f"音量已设置为: {volume}")
        except ValueError:
            pass
    
    def update_time(self):
        """更新时间显示"""
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.time_label.config(text=current_time)
        self.root.after(1000, self.update_time)

if __name__ == "__main__":
    logging.info("网络收音机应用程序启动")
    root = tk.Tk()
    app = InternetRadioPlayer(root)
    root.mainloop()
    logging.info("网络收音机应用程序关闭")    