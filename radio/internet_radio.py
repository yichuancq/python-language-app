import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import pygame
import requests
from urllib.parse import urlparse
import threading
import json
import os
from datetime import datetime

class InternetRadioPlayer:
    def __init__(self, root):
        self.root = root
        self.root.title("网络收音机")
        self.root.geometry("700x550")
        self.root.resizable(True, True)
        self.root.configure(bg="#f0f0f0")
        
        # 确保中文显示正常
        self.font_family = ("SimHei", "WenQuanYi Micro Hei", "Heiti TC", "Arial")
        
        # 初始化pygame混音器
        pygame.mixer.init()
        
        # 存储电台数据
        self.radio_stations = []
        self.current_station = None
        self.current_volume = 0.7
        self.is_playing = False
        
        # 创建UI组件
        self.create_widgets()
        
        # 加载电台数据
        self.load_radio_stations()
        
        # 设置初始音量
        pygame.mixer.music.set_volume(self.current_volume)
        self.volume_slider.set(self.current_volume * 100)
    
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
        
        # 电台列表
        self.station_listbox = tk.Listbox(left_frame, font=(self.font_family[0], 10), width=30, height=15,
                                         selectbackground="#4a7abc", selectforeground="white")
        self.station_listbox.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        self.station_listbox.bind('<<ListboxSelect>>', self.on_station_select)
        
        # 右侧播放控制框架
        right_frame = tk.Frame(main_frame, bg="#f0f0f0", width=400)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # 当前电台信息
        info_frame = tk.Frame(right_frame, bg="#ffffff", relief=tk.RAISED, bd=1)
        info_frame.pack(fill=tk.X, padx=10, pady=(0, 10), ipady=5)
        
        self.station_label = tk.Label(info_frame, text="选择一个电台开始播放", font=(self.font_family[0], 14, "bold"),
                                    bg="#ffffff", wraplength=350)
        self.station_label.pack(pady=10)
        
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
    
    def load_radio_stations(self):
        """加载电台数据"""
        # 使用RadioBrowser API获取电台列表
        self.status_label.config(text="正在加载电台列表...")
        self.root.update()
        
        try:
            # 获取热门电台
            url = "https://de1.api.radio-browser.info/json/stations/search?order=clickcount&reverse=true&limit=50"
            response = requests.get(url)
            
            if response.status_code == 200:
                self.radio_stations = response.json()
                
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
            else:
                self.status_label.config(text=f"加载电台失败: HTTP {response.status_code}")
                messagebox.showerror("错误", f"无法获取电台列表: HTTP {response.status_code}")
        except Exception as e:
            self.status_label.config(text=f"加载电台失败: {str(e)}")
            messagebox.showerror("错误", f"无法获取电台列表: {str(e)}")
    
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
                name = self.current_station.get("name", "未知电台")
                country = self.current_station.get("country", "未知国家")
                language = self.current_station.get("language", "未知语言")
                bitrate = self.current_station.get("bitrate", 0)
                
                info_text = f"{name}\n国家: {country} | 语言: {language} | 比特率: {bitrate} kbps"
                self.station_label.config(text=info_text)
                
                # 更新按钮状态
                self.play_button.config(state=tk.NORMAL)
                self.pause_button.config(state=tk.DISABLED)
                self.stop_button.config(state=tk.DISABLED)
    
    def play_radio(self):
        """播放选定的电台"""
        if not self.current_station:
            messagebox.showinfo("提示", "请先选择一个电台")
            return
        
        url = self.current_station.get("url", "")
        if not url:
            messagebox.showinfo("提示", "该电台没有可用的播放URL")
            return
        
        self.status_label.config(text=f"正在连接到 {self.current_station.get('name', '电台')}...")
        self.root.update()
        
        # 在单独的线程中播放，避免阻塞UI
        threading.Thread(target=self._play_radio_thread, daemon=True).start()
    
    def _play_radio_thread(self):
        """在后台线程中播放电台"""
        try:
            url = self.current_station.get("url", "")
            
            # 停止当前播放
            if self.is_playing:
                pygame.mixer.music.stop()
            
            # 加载并播放新的电台
            pygame.mixer.music.load(url)
            pygame.mixer.music.play()
            
            self.is_playing = True
            self.status_label.config(text=f"正在播放: {self.current_station.get('name', '电台')}")
            
            # 更新按钮状态
            self.root.after(0, lambda: self.play_button.config(state=tk.DISABLED))
            self.root.after(0, lambda: self.pause_button.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.stop_button.config(state=tk.NORMAL))
            
        except Exception as e:
            self.is_playing = False
            self.status_label.config(text=f"播放失败: {str(e)}")
            self.root.after(0, lambda: messagebox.showerror("播放错误", f"无法播放电台: {str(e)}"))
            
            # 恢复按钮状态
            self.root.after(0, lambda: self.play_button.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.pause_button.config(state=tk.DISABLED))
            self.root.after(0, lambda: self.stop_button.config(state=tk.DISABLED))
    
    def pause_radio(self):
        """暂停播放"""
        if self.is_playing:
            pygame.mixer.music.pause()
            self.is_playing = False
            self.status_label.config(text=f"已暂停: {self.current_station.get('name', '电台')}")
            
            # 更新按钮状态
            self.play_button.config(state=tk.NORMAL)
            self.pause_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.NORMAL)
    
    def stop_radio(self):
        """停止播放"""
        if self.is_playing or pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
            self.is_playing = False
            self.status_label.config(text="播放已停止")
            
            # 更新按钮状态
            self.play_button.config(state=tk.NORMAL)
            self.pause_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.DISABLED)
    
    def set_volume(self, volume_level):
        """设置音量"""
        try:
            volume = float(volume_level) / 100.0
            self.current_volume = volume
            pygame.mixer.music.set_volume(volume)
        except ValueError:
            pass
    
    def update_time(self):
        """更新时间显示"""
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.time_label.config(text=current_time)
        self.root.after(1000, self.update_time)

if __name__ == "__main__":
    root = tk.Tk()
    app = InternetRadioPlayer(root)
    root.mainloop()    