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
vlc_instance = None
player = None

if vlc_path:
    logging.info(f"找到VLC库路径: {vlc_path}")
    try:
        # 对于Python 3.8+
        if hasattr(os, 'add_dll_directory'):
            os.add_dll_directory(vlc_path)
        else:
            os.environ['PATH'] = vlc_path + ';' + os.environ['PATH']
        import vlc
        # 初始化VLC实例并添加日志参数以便调试
        vlc_instance = vlc.Instance("--verbose=3")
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

class InternetRadioPlayer:
    def __init__(self, root):
        global vlc_instance, player
        
        self.root = root
        self.root.title("网络收音机ver1.2")
        self.root.geometry("700x650")  # 增加窗口高度以容纳示波器
        self.root.resizable(True, True)
        self.root.configure(bg="#f0f0f0")
        
        # 确保中文显示正常
        self.font_family = ("SimHei", "WenQuanYi Micro Hei", "Heiti TC", "Arial")
        
        # 初始化VLC实例和播放器
        if vlc_instance is not None:
            self.instance = vlc_instance
            self.player = self.instance.media_player_new()
            logging.info("成功创建VLC播放器实例")
        else:
            self.player = None
            logging.error("无法创建VLC播放器实例，VLC未正确初始化")
            messagebox.showerror("错误", "无法初始化VLC播放器，请确保已安装VLC并正确配置")
        
        # 存储电台数据
        self.radio_stations = []
        self.current_station = None
        self.current_volume = 70  # VLC使用0-100的音量范围
        self.is_playing = False
        
        # 收藏功能相关
        self.favorite_stations = []
        self.favorite_file = "radioFavorites.txt"
        self.load_favorite_stations()
        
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
        if self.player:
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
        
        # 创建一个框架来包含列表框和滚动条
        list_frame = tk.Frame(left_frame, bg="#f0f0f0")
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 创建垂直滚动条
        self.station_scrollbar = tk.Scrollbar(list_frame, orient=tk.VERTICAL)
        self.station_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 电台列表 - 修改为与滚动条关联
        self.station_listbox = tk.Listbox(list_frame, font=(self.font_family[0], 10), width=30, height=15,
                                         selectbackground="#4a7abc", selectforeground="white",
                                         yscrollcommand=self.station_scrollbar.set)
        self.station_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 配置滚动条
        self.station_scrollbar.config(command=self.station_listbox.yview)
        
        # 绑定列表项选择事件
        self.station_listbox.bind('<<ListboxSelect>>', self.on_station_select)
        
        # 收藏控制按钮
        favorites_control_frame = tk.Frame(left_frame, bg="#f0f0f0")
        favorites_control_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.add_favorite_button = tk.Button(favorites_control_frame, text="添加到收藏", 
                                          font=(self.font_family[0], 10), bg="#4a7abc", fg="white",
                                          command=self.add_to_favorites)
        self.add_favorite_button.pack(side=tk.LEFT, padx=(0, 5), fill=tk.X, expand=True)
        
        self.view_favorites_button = tk.Button(favorites_control_frame, text="查看收藏", 
                                           font=(self.font_family[0], 10), bg="#4a7abc", fg="white",
                                           command=self.view_favorites)
        self.view_favorites_button.pack(side=tk.RIGHT, padx=(5, 0), fill=tk.X, expand=True)
        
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
        self.station_listbox.delete(0, tk.END)
        for idx, station in enumerate(stations):
            name = station.get("name", "未知电台")
            country = station.get("country", "")
            if country:
                self.station_listbox.insert(tk.END, f"{name} [{country}]")
            else:
                self.station_listbox.insert(tk.END, name)
            # 存储电台索引
            self.station_listbox.itemconfig(idx, {"fg": "#333333"})
    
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
    
    def on_station_select(self, event):
        """处理电台选择事件"""
        selection = self.station_listbox.curselection()
        if selection:
            index = selection[0]
            selected_category = self.category_var.get()
            
            if selected_category == "全部":
                self.current_station = self.radio_stations[index]
            else:
                # 重新过滤以获取正确的电台
                filtered_stations = []
                for station in self.radio_stations:
                    tags = station.get("tags", "").split(",")
                    tags = [tag.strip() for tag in tags]
                    if selected_category in tags:
                        filtered_stations.append(station)
                
                if index < len(filtered_stations):
                    self.current_station = filtered_stations[index]
            
            if self.current_station:
                # 更新电台信息显示
                self.update_station_info()
                
                # 更新按钮状态
                if self.player:
                    self.play_button.config(state=tk.NORMAL)
                else:
                    self.play_button.config(state=tk.DISABLED)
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
        elif self.player and self.player.is_playing():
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
    
    def play_radio(self):
        """播放选定的电台"""
        if not self.player:
            messagebox.showerror("错误", "VLC播放器未初始化，请确保已安装VLC并正确配置")
            return
            
        # 获取当前选中项
        selection = self.station_listbox.curselection()
        if not selection:
            messagebox.showinfo("提示", "请先选择一个电台")
            return
            
        # 确保current_station已正确设置
        index = selection[0]
        selected_category = self.category_var.get()
        
        if selected_category == "全部":
            self.current_station = self.radio_stations[index]
        else:
            # 重新过滤以获取正确的电台
            filtered_stations = []
            for station in self.radio_stations:
                tags = station.get("tags", "").split(",")
                tags = [tag.strip() for tag in tags]
                if selected_category in tags:
                    filtered_stations.append(station)
            
            if index < len(filtered_stations):
                self.current_station = filtered_stations[index]
        
        # 验证current_station是否正确设置
        if not self.current_station:
            messagebox.showinfo("提示", "无法获取选中的电台信息")
            return
        
        url = self.current_station.get("url", "")
        if not url:
            messagebox.showinfo("提示", "该电台没有可用的播放URL")
            return
        
        # 检查URL是否有效
        try:
            result = urlparse(url)
            if not all([result.scheme, result.netloc]):
                raise ValueError("无效的URL")
        except ValueError as e:
            messagebox.showinfo("提示", f"无效的电台URL: {str(e)}")
            return
        
        # 更新电台信息显示
        self.update_station_info()
        
        self.status_label.config(text=f"正在连接到 {self.current_station.get('name', '电台')}...")
        self.root.update()
        
        # 停止当前示波器动画
        self.oscilloscope.stop_animation()
        
        # 在单独的线程中播放，避免阻塞UI
        threading.Thread(target=self._play_radio_thread, daemon=True).start()
    
    def _play_radio_thread(self):
        """在后台线程中播放电台"""
        try:
            url = self.current_station.get("url", "")
            
            # 停止当前播放
            if self.is_playing:
                self.player.stop()
            
            # 创建新的媒体对象并设置到播放器
            media = self.instance.media_new(url)
            self.player.set_media(media)
            
            # 设置音频输出设备（默认使用系统默认）
            # 可以尝试不同的输出设备，例如：
            # self.player.audio_output_set("waveout")  # Windows音频输出
            
            # 播放媒体
            if self.player.play() == -1:
                # 获取更详细的错误信息
                error_message = "无法播放该电台"
                state = self.player.get_state()
                if state == vlc.State.Error:
                    error_message += " (播放错误)"
                elif state == vlc.State.NothingSpecial:
                    error_message += " (未初始化)"
                elif state == vlc.State.Opening:
                    error_message += " (正在打开)"
                elif state == vlc.State.Buffering:
                    error_message += " (缓冲中)"
                elif state == vlc.State.Paused:
                    error_message += " (已暂停)"
                elif state == vlc.State.Stopped:
                    error_message += " (已停止)"
                
                raise Exception(error_message)
            
            # 检查是否成功开始播放
            import time
            start_time = time.time()
            while time.time() - start_time < 5:  # 等待最多5秒
                state = self.player.get_state()
                if state == vlc.State.Playing:
                    self.is_playing = True
                    logging.info(f"开始播放电台: {self.current_station.get('name', '未知')}")
                    break
                elif state == vlc.State.Error:
                    raise Exception("播放过程中发生错误")
                time.sleep(0.1)
            else:
                if not self.player.is_playing():
                    raise Exception("超时: 无法开始播放")
            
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
        if not self.player:
            return
            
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
        if not self.player:
            return
            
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
        if not self.player:
            return
            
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
    
    # ===== 收藏功能相关方法 =====
    
    def load_favorite_stations(self):
        """加载收藏的电台"""
        if os.path.exists(self.favorite_file):
            try:
                with open(self.favorite_file, 'r', encoding='utf-8') as f:
                    self.favorite_stations = json.load(f)
                logging.info(f"从文件加载了 {len(self.favorite_stations)} 个收藏电台")
            except Exception as e:
                logging.error(f"加载收藏文件失败: {e}")
                self.favorite_stations = []
        else:
            self.favorite_stations = []
    
    def save_favorite_stations(self):
        """保存收藏的电台"""
        try:
            with open(self.favorite_file, 'w', encoding='utf-8') as f:
                json.dump(self.favorite_stations, f, ensure_ascii=False, indent=2)
            logging.info(f"保存了 {len(self.favorite_stations)} 个收藏电台")
        except Exception as e:
            logging.error(f"保存收藏文件失败: {e}")
    
    def add_to_favorites(self):
        """将当前选中的电台添加到收藏"""
        if not self.current_station:
            messagebox.showinfo("提示", "请先选择一个电台")
            return
            
        station_id = self.current_station.get("stationuuid", "")
        if not station_id:
            messagebox.showinfo("提示", "无法获取电台ID")
            return
            
        # 检查是否已收藏
        for station in self.favorite_stations:
            if station.get("stationuuid") == station_id:
                messagebox.showinfo("提示", "该电台已在收藏列表中")
                return
        
        # 添加到收藏
        self.favorite_stations.append(self.current_station)
        self.save_favorite_stations()
        messagebox.showinfo("成功", f"已将 '{self.current_station.get('name', '未知电台')}' 添加到收藏")
    
    def view_favorites(self):
        """查看收藏的电台"""
        if not self.favorite_stations:
            messagebox.showinfo("提示", "收藏列表为空")
            return
            
        # 创建收藏列表窗口
        self.favorites_window = tk.Toplevel(self.root)
        self.favorites_window.title("我的收藏")
        self.favorites_window.geometry("400x400")
        self.favorites_window.resizable(True, True)
        self.favorites_window.configure(bg="#f0f0f0")
        
        # 创建列表框
        frame = tk.Frame(self.favorites_window, bg="#f0f0f0")
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 垂直滚动条
        scrollbar = tk.Scrollbar(frame, orient=tk.VERTICAL)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 收藏列表
        self.favorites_listbox = tk.Listbox(frame, font=(self.font_family[0], 10), width=50, height=15,
                                          selectbackground="#4a7abc", selectforeground="white",
                                          yscrollcommand=scrollbar.set)
        self.favorites_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 配置滚动条
        scrollbar.config(command=self.favorites_listbox.yview)
        
        # 填充电台列表
        for idx, station in enumerate(self.favorite_stations):
            name = station.get("name", "未知电台")
            country = station.get("country", "")
            if country:
                self.favorites_listbox.insert(tk.END, f"{name} [{country}]")
            else:
                self.favorites_listbox.insert(tk.END, name)
        
        # 绑定双击事件
        self.favorites_listbox.bind('<Double-1>', self.play_favorite_radio)
        
        # 控制按钮
        control_frame = tk.Frame(self.favorites_window, bg="#f0f0f0")
        control_frame.pack(fill=tk.X, padx=10, pady=10)
        
        play_button = tk.Button(control_frame, text="播放选中电台", font=(self.font_family[0], 10), 
                              bg="#4CAF50", fg="white", command=self.play_favorite_radio)
        play_button.pack(side=tk.LEFT, padx=(0, 5), fill=tk.X, expand=True)
        
        delete_button = tk.Button(control_frame, text="从收藏中移除", font=(self.font_family[0], 10), 
                               bg="#f44336", fg="white", command=self.remove_from_favorites)
        delete_button.pack(side=tk.RIGHT, padx=(5, 0), fill=tk.X, expand=True)
    
    def play_favorite_radio(self, event=None):
        """播放收藏的电台"""
        selection = self.favorites_listbox.curselection()
        if not selection:
            messagebox.showinfo("提示", "请先选择一个电台")
            return
            
        index = selection[0]
        if index < len(self.favorite_stations):
            self.current_station = self.favorite_stations[index]
            
            # 更新主界面的电台信息
            self.update_station_info()
            
            # 关闭收藏窗口
            if hasattr(self, 'favorites_window'):
                self.favorites_window.destroy()
            
            # 播放电台
            self.play_radio()
    
    def remove_from_favorites(self):
        """从收藏中移除选中的电台"""
        selection = self.favorites_listbox.curselection()
        if not selection:
            messagebox.showinfo("提示", "请先选择一个电台")
            return
            
        index = selection[0]
        if index < len(self.favorite_stations):
            station = self.favorite_stations[index]
            station_name = station.get("name", "未知电台")
            
            # 从收藏列表中移除
            del self.favorite_stations[index]
            self.save_favorite_stations()
            
            # 更新列表框
            self.favorites_listbox.delete(index)
            
            messagebox.showinfo("成功", f"已将 '{station_name}' 从收藏中移除")

if __name__ == "__main__":
    logging.info("网络收音机应用程序启动")
    root = tk.Tk()
    app = InternetRadioPlayer(root)
    root.mainloop()
    logging.info("网络收音机应用程序关闭")    