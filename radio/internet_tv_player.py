import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import queue
import os
import sys
import requests
import json
from datetime import datetime

# 查找VLC库路径
def find_vlc_path():
    """查找VLC库的安装路径"""
    if sys.platform.startswith('win'):
        # Windows系统
        possible_paths = [
            r'C:\Program Files\VideoLAN\VLC',
            r'C:\Program Files (x86)\VideoLAN\VLC',
        ]
        for path in possible_paths:
            if os.path.exists(path) and os.path.exists(os.path.join(path, 'libvlc.dll')):
                return path
        return None
    elif sys.platform.startswith('linux'):
        # Linux系统
        possible_paths = [
            '/usr/lib/vlc',
            '/usr/lib/x86_64-linux-gnu/vlc',
        ]
        for path in possible_paths:
            if os.path.exists(path) and os.path.exists(os.path.join(path, 'libvlc.so')):
                return path
        return None
    elif sys.platform.startswith('darwin'):
        # macOS系统
        possible_path = '/Applications/VLC.app/Contents/MacOS/lib'
        if os.path.exists(possible_path) and os.path.exists(os.path.join(possible_path, 'libvlc.dylib')):
            return possible_path
        return None
    return None

# 设置VLC库路径
vlc_path = find_vlc_path()
if vlc_path:
    print(f"找到VLC库路径: {vlc_path}")
    try:
        # 对于Python 3.8+
        if hasattr(os, 'add_dll_directory'):
            os.add_dll_directory(vlc_path)
        else:
            os.environ['PATH'] = vlc_path + ';' + os.environ['PATH']
        import vlc
        print("VLC成功加载！")
    except Exception as e:
        print(f"加载VLC失败: {e}")
else:
    print("警告: 无法找到VLC库，请确保已安装VLC")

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

class InternetTVPlayer:
    def __init__(self, root):
        self.root = root
        self.root.title("网络电视播放器")
        self.root.geometry("900x600")
        self.root.resizable(True, True)
        self.root.configure(bg="#f0f0f0")
        
        # 确保中文显示正常
        self.font_family = ("SimHei", "WenQuanYi Micro Hei", "Heiti TC", "Arial")
        
        # 初始化VLC实例和播放器
        self.instance = None
        self.player = None
        if 'vlc' in sys.modules:
            self.instance = vlc.Instance()
            self.player = self.instance.media_player_new()
        
        # 存储电视频道数据
        self.channels = []
        self.current_channel = None
        self.current_volume = 70
        self.is_playing = False
        
        # 异步任务处理器
        self.async_task = AsyncTask(root)
        
        # 创建UI组件
        self.create_widgets()
        
        # 异步加载电视频道
        self.load_channels_async()
    
    def create_widgets(self):
        # 顶部标题
        header_frame = tk.Frame(self.root, bg="#4a7abc", height=60)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        title_label = tk.Label(header_frame, text="网络电视播放器", font=(self.font_family[0], 24, "bold"), 
                             bg="#4a7abc", fg="white")
        title_label.pack(pady=10)
        
        # 主内容框架
        main_frame = tk.Frame(self.root, bg="#f0f0f0")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 左侧频道列表框架
        left_frame = tk.Frame(main_frame, bg="#f0f0f0", width=250)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        # 分类标签
        category_label = tk.Label(left_frame, text="频道分类", font=(self.font_family[0], 12, "bold"), 
                                bg="#f0f0f0")
        category_label.pack(anchor=tk.W, pady=(0, 5))
        
        # 分类下拉菜单
        self.category_var = tk.StringVar()
        self.category_var.set("全部")
        self.category_combo = ttk.Combobox(left_frame, textvariable=self.category_var, state="readonly",
                                         width=25)
        self.category_combo.pack(anchor=tk.W, pady=(0, 10))
        self.category_combo.bind("<<ComboboxSelected>>", self.filter_channels)
        
        # 创建一个框架来包含列表框和滚动条
        list_frame = tk.Frame(left_frame, bg="#f0f0f0")
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 创建垂直滚动条
        self.channel_scrollbar = tk.Scrollbar(list_frame, orient=tk.VERTICAL)
        self.channel_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 频道列表
        self.channel_listbox = tk.Listbox(list_frame, font=(self.font_family[0], 10), width=30, height=15,
                                         selectbackground="#4a7abc", selectforeground="white",
                                         yscrollcommand=self.channel_scrollbar.set)
        self.channel_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 配置滚动条
        self.channel_scrollbar.config(command=self.channel_listbox.yview)
        
        # 绑定列表项选择事件
        self.channel_listbox.bind('<<ListboxSelect>>', self.on_channel_select)
        
        # 右侧视频播放框架
        right_frame = tk.Frame(main_frame, bg="#000000", width=600)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # 创建视频播放区域
        self.video_frame = tk.Frame(right_frame, bg="#000000")
        self.video_frame.pack(fill=tk.BOTH, expand=True)
        
        # 播放控制按钮
        control_frame = tk.Frame(right_frame, bg="#f0f0f0")
        control_frame.pack(fill=tk.X, padx=10, pady=(10, 0))
        
        self.play_button = tk.Button(control_frame, text="播放", font=(self.font_family[0], 12), 
                                    bg="#4CAF50", fg="white", width=10, command=self.play_channel)
        self.play_button.pack(side=tk.LEFT, padx=(0, 10))
        
        self.pause_button = tk.Button(control_frame, text="暂停", font=(self.font_family[0], 12), 
                                    bg="#f44336", fg="white", width=10, command=self.pause_channel)
        self.pause_button.pack(side=tk.LEFT, padx=(0, 10))
        self.pause_button.config(state=tk.DISABLED)
        
        self.stop_button = tk.Button(control_frame, text="停止", font=(self.font_family[0], 12), 
                                    bg="#FF9800", fg="white", width=10, command=self.stop_channel)
        self.stop_button.pack(side=tk.LEFT, padx=(0, 10))
        self.stop_button.config(state=tk.DISABLED)
        
        # 音量控制
        volume_frame = tk.Frame(right_frame, bg="#f0f0f0")
        volume_frame.pack(fill=tk.X, padx=10, pady=(10, 10))
        
        volume_label = tk.Label(volume_frame, text="音量:", font=(self.font_family[0], 10), bg="#f0f0f0")
        volume_label.pack(side=tk.LEFT, padx=(0, 5))
        
        self.volume_slider = tk.Scale(volume_frame, from_=0, to=100, orient=tk.HORIZONTAL, 
                                     length=200, command=self.set_volume)
        self.volume_slider.pack(side=tk.LEFT)
        self.volume_slider.set(self.current_volume)
        
        # 频道信息显示
        self.channel_info_label = tk.Label(right_frame, text="选择一个频道开始播放", 
                                         font=(self.font_family[0], 12), bg="#f0f0f0")
        self.channel_info_label.pack(pady=5)
        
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
    
    def load_channels_async(self):
        """异步加载电视频道"""
        self.status_label.config(text="正在加载电视频道...")
        self.play_button.config(state=tk.DISABLED)
        
        # 在后台线程中执行网络请求
        self.async_task.run(
            func=self._load_channels,
            callback=self._on_channels_loaded
        )
    
    def _load_channels(self):
        """实际执行频道加载的函数"""
        try:
            # 使用IPTV-org的开源频道列表
            channels = []
            
            # 国内频道
            china_channels = [
                {"name": "CCTV1 综合", "url": "https://ivi.bupt.edu.cn/hls/cctv1hd.m3u8", "category": "国内"},
                {"name": "CCTV2 财经", "url": "https://ivi.bupt.edu.cn/hls/cctv2hd.m3u8", "category": "国内"},
                {"name": "CCTV3 综艺", "url": "https://ivi.bupt.edu.cn/hls/cctv3hd.m3u8", "category": "国内"},
                {"name": "CCTV4 中文国际", "url": "https://ivi.bupt.edu.cn/hls/cctv4hd.m3u8", "category": "国内"},
                {"name": "CCTV5 体育", "url": "https://ivi.bupt.edu.cn/hls/cctv5hd.m3u8", "category": "国内"},
                {"name": "CCTV5+ 体育赛事", "url": "https://ivi.bupt.edu.cn/hls/cctv5phd.m3u8", "category": "国内"},
                {"name": "CCTV6 电影", "url": "https://ivi.bupt.edu.cn/hls/cctv6hd.m3u8", "category": "国内"},
                {"name": "CCTV8 电视剧", "url": "https://ivi.bupt.edu.cn/hls/cctv8hd.m3u8", "category": "国内"},
                {"name": "CCTV13 新闻", "url": "https://ivi.bupt.edu.cn/hls/cctv13hd.m3u8", "category": "国内"},
                {"name": "北京卫视", "url": "https://ivi.bupt.edu.cn/hls/bjhd.m3u8", "category": "国内"},
                {"name": "东方卫视", "url": "https://ivi.bupt.edu.cn/hls/dftv.m3u8", "category": "国内"},
                {"name": "广东卫视", "url": "https://ivi.bupt.edu.cn/hls/gdhd.m3u8", "category": "国内"},
            ]
            
            # 国际频道
            international_channels = [
                {"name": "BBC News", "url": "http://a.files.bbci.co.uk/media/live/manifesto/audio_video/simulcast/hls/uk/hls_tablet/ak/bbc_news.m3u8", "category": "国际"},
                {"name": "CNN International", "url": "http://fccnewsroom-us-live.hls.adaptive.level3.net/fccnewsroom/live/cnnhls_7000/playlist.m3u8", "category": "国际"},
                {"name": "Al Jazeera English", "url": "https://live-jabal-aje.akamaized.net/hls/live/2000111/aje/index.m3u8", "category": "国际"},
                {"name": "NHK World Japan", "url": "https://nhkworld-jp.akamaized.net/hls/live/512000/world/master.m3u8", "category": "国际"},
                {"name": "France 24 English", "url": "https://f24-eng-live.f24.fr/f24_eng_live/playlist.m3u8", "category": "国际"},
                {"name": "RT English", "url": "https://rt-eng-apple-live.secure.footprint.net/rt-eng/live/rt-eng.stream/playlist.m3u8", "category": "国际"},
            ]
            
            # 娱乐频道
            entertainment_channels = [
                {"name": "MTV", "url": "https://hls.mtv.com/hls/live/2000111/mtv/index.m3u8", "category": "娱乐"},
                {"name": "Discovery Channel", "url": "https://discovery-us-live.akamaized.net/hls/live/2000111/discovery/index.m3u8", "category": "娱乐"},
                {"name": "National Geographic", "url": "https://natgeowild-us-live.akamaized.net/hls/live/2000111/natgeowild/index.m3u8", "category": "娱乐"},
                {"name": "Cartoon Network", "url": "https://cartoon-us-live.akamaized.net/hls/live/2000111/cartoon/index.m3u8", "category": "娱乐"},
            ]
            
            channels.extend(china_channels)
            channels.extend(international_channels)
            channels.extend(entertainment_channels)
            
            return channels
        except Exception as e:
            raise e
    
    def _on_channels_loaded(self, result, error):
        """频道加载完成后的回调函数"""
        if error:
            self.status_label.config(text=f"加载频道失败: {str(error)}")
            messagebox.showerror("错误", f"无法获取频道列表: {str(error)}")
            self.play_button.config(state=tk.DISABLED)
            return
        
        self.channels = result
        
        # 提取分类
        categories = set()
        categories.add("全部")
        for channel in self.channels:
            categories.add(channel.get("category", "未知"))
        
        self.category_combo['values'] = sorted(list(categories))
        
        # 填充频道列表
        self.populate_channel_list(self.channels)
        self.status_label.config(text=f"已加载 {len(self.channels)} 个频道")
        
        # 检查VLC是否加载成功
        if self.player:
            self.play_button.config(state=tk.NORMAL)
        else:
            self.play_button.config(state=tk.DISABLED)
            messagebox.showerror("错误", "无法加载VLC播放器，请确保已安装VLC")
    
    def populate_channel_list(self, channels):
        """填充频道列表"""
        self.channel_listbox.delete(0, tk.END)
        for idx, channel in enumerate(channels):
            name = channel.get("name", "未知频道")
            self.channel_listbox.insert(tk.END, name)
            # 存储频道索引
            self.channel_listbox.itemconfig(idx, {"fg": "#333333"})
    
    def filter_channels(self, event=None):
        """根据分类过滤频道"""
        selected_category = self.category_var.get()
        
        if selected_category == "全部":
            filtered_channels = self.channels
        else:
            filtered_channels = []
            for channel in self.channels:
                if channel.get("category") == selected_category:
                    filtered_channels.append(channel)
        
        self.populate_channel_list(filtered_channels)
    
    def on_channel_select(self, event):
        """处理频道选择事件"""
        selection = self.channel_listbox.curselection()
        if selection:
            index = selection[0]
            selected_category = self.category_var.get()
            
            if selected_category == "全部":
                self.current_channel = self.channels[index]
            else:
                # 重新过滤以获取正确的频道
                filtered_channels = []
                for channel in self.channels:
                    if channel.get("category") == selected_category:
                        filtered_channels.append(channel)
                
                if index < len(filtered_channels):
                    self.current_channel = filtered_channels[index]
            
            if self.current_channel:
                name = self.current_channel.get("name", "未知频道")
                category = self.current_channel.get("category", "未知分类")
                
                info_text = f"当前频道: {name} [{category}]"
                self.channel_info_label.config(text=info_text)
                
                # 更新按钮状态
                self.play_button.config(state=tk.NORMAL if self.player else tk.DISABLED)
                self.pause_button.config(state=tk.DISABLED)
                self.stop_button.config(state=tk.DISABLED)
    
    def play_channel(self):
        """播放选定的频道"""
        if not self.current_channel:
            messagebox.showinfo("提示", "请先选择一个频道")
            return
            
        if not self.player:
            messagebox.showinfo("提示", "VLC播放器未初始化，请确保已安装VLC")
            return
            
        url = self.current_channel.get("url", "")
        if not url:
            messagebox.showinfo("提示", "该频道没有可用的播放URL")
            return
            
        name = self.current_channel.get("name", "未知频道")
        self.status_label.config(text=f"正在连接到 {name}...")
        self.root.update()
        
        # 在单独的线程中播放，避免阻塞UI
        threading.Thread(target=self._play_channel_thread, daemon=True).start()
    
    def _play_channel_thread(self):
        """在后台线程中播放频道"""
        max_retries = 3
        retries = 0
        
        while retries < max_retries:
            try:
                url = self.current_channel.get("url", "")
                
                # 停止当前播放
                if self.is_playing:
                    self.player.stop()
                
                # 获取视频窗口ID
                if sys.platform.startswith('win'):
                    video_id = self.video_frame.winfo_id()
                else:
                    video_id = self.video_frame.winfo_id()
                
                # 设置VLC播放器的输出窗口
                self.player.set_xwindow(video_id)
                
                # 创建新的媒体对象并设置到播放器
                media = self.instance.media_new(url)
                self.player.set_media(media)
                
                # 设置音量
                self.player.audio_set_volume(self.current_volume)
                
                # 播放媒体
                if self.player.play() == -1:
                    raise Exception("无法播放该频道")
                
                self.is_playing = True
                
                # 使用after方法在主线程中更新UI
                name = self.current_channel.get("name", "未知频道")
                self.root.after(0, lambda: self.status_label.config(text=f"正在播放: {name}"))
                self.root.after(0, lambda: self.play_button.config(state=tk.DISABLED))
                self.root.after(0, lambda: self.pause_button.config(state=tk.NORMAL))
                self.root.after(0, lambda: self.stop_button.config(state=tk.NORMAL))
                
                # 播放成功，退出重试循环
                return
                
            except Exception as e:
                retries += 1
                self.is_playing = False
                
                if retries < max_retries:
                    # 重试逻辑
                    self.root.after(0, lambda: self.status_label.config(text=f"连接失败，尝试重试 ({retries}/{max_retries})..."))
                    # 等待一段时间再重试
                    import time
                    time.sleep(2)
                else:
                    # 所有重试都失败
                    self.root.after(0, lambda: self.status_label.config(text=f"播放失败: {str(e)}"))
                    self.root.after(0, lambda: messagebox.showerror("播放错误", f"无法播放频道: {str(e)}\n\n请检查网络连接或尝试其他频道。"))
                    self.root.after(0, lambda: self.play_button.config(state=tk.NORMAL))
                    self.root.after(0, lambda: self.pause_button.config(state=tk.DISABLED))
                    self.root.after(0, lambda: self.stop_button.config(state=tk.DISABLED))
    
    def pause_channel(self):
        """暂停播放"""
        if self.is_playing:
            self.player.pause()
            self.is_playing = self.player.is_playing()
            status = "已暂停" if not self.is_playing else "已恢复"
            
            name = self.current_channel.get("name", "未知频道")
            self.status_label.config(text=f"{status}: {name}")
            
            # 更新按钮状态
            self.play_button.config(state=tk.DISABLED if self.is_playing else tk.NORMAL)
            self.pause_button.config(state=tk.NORMAL if self.is_playing else tk.DISABLED)
    
    def stop_channel(self):
        """停止播放"""
        if self.is_playing or self.player.is_playing():
            self.player.stop()
            self.is_playing = False
            self.status_label.config(text="播放已停止")
            
            # 更新按钮状态
            self.play_button.config(state=tk.NORMAL)
            self.pause_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.DISABLED)
    
    def set_volume(self, volume_level):
        """设置音量"""
        try:
            volume = int(volume_level)
            self.current_volume = volume
            if self.player:
                self.player.audio_set_volume(volume)
        except ValueError:
            pass
    
    def update_time(self):
        """更新时间显示"""
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.time_label.config(text=current_time)
        self.root.after(1000, self.update_time)

if __name__ == "__main__":
    root = tk.Tk()
    app = InternetTVPlayer(root)
    root.mainloop()    