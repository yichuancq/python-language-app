import tkinter as tk
from tkinter import filedialog, ttk
import cv2
from PIL import Image, ImageTk
import time
import threading
import os
import logging

class VideoPlayer:
    def __init__(self, root):
        self.root = root
        self.root.title("简易视频播放器")
        self.root.geometry("1000x600")
        self.root.minsize(800, 500)
        
        # 视频播放相关变量
        self.cap = None
        self.video_files = []
        self.current_video_index = 0
        self.is_playing = False
        self.total_frames = 0
        self.fps = 0
        self.current_frame = 0
        self.video_duration = 0
        self.thread = None
        self.stop_event = threading.Event()
        self.is_dragging = False  # 标记是否正在拖动进度条
        
        # 支持的视频格式
        self.VIDEO_EXTENSIONS = ['.mp4', '.avi', '.mkv', '.mov', '.flv', '.wmv', '.mpg', '.mpeg']
        
        # 配置日志
        self.setup_logging()
        
        # 创建UI组件
        self.create_widgets()
        
    def setup_logging(self):
        """配置日志记录"""
        logging.basicConfig(
            filename='video_player.log',
            level=logging.ERROR,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        # 创建logger实例
        self.logger = logging.getLogger("VideoPlayer")
        
    def create_widgets(self):
        """创建UI组件"""
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建顶部框架 - 按钮区域
        top_frame = ttk.Frame(main_frame, padding="10")
        top_frame.pack(fill=tk.X)
        
        # 打开文件夹按钮
        self.open_folder_btn = ttk.Button(top_frame, text="打开文件夹", command=self.open_folder)
        self.open_folder_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # 上一个视频按钮
        self.prev_btn = ttk.Button(top_frame, text="上一个", command=self.prev_video)
        self.prev_btn.pack(side=tk.LEFT, padx=(0, 10))
        self.prev_btn.config(state=tk.DISABLED)
        
        # 播放/暂停按钮
        self.play_pause_btn = ttk.Button(top_frame, text="播放", command=self.toggle_play_pause)
        self.play_pause_btn.pack(side=tk.LEFT, padx=(0, 10))
        self.play_pause_btn.config(state=tk.DISABLED)
        
        # 下一个视频按钮
        self.next_btn = ttk.Button(top_frame, text="下一个", command=self.next_video)
        self.next_btn.pack(side=tk.LEFT, padx=(0, 10))
        self.next_btn.config(state=tk.DISABLED)
        
        # 创建中间框架 - 视频和播放列表
        middle_frame = ttk.Frame(main_frame)
        middle_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
        # 使用PanedWindow分隔视频区域和播放列表
        paned_window = ttk.PanedWindow(middle_frame, orient=tk.HORIZONTAL)
        paned_window.pack(fill=tk.BOTH, expand=True)
        
        # 创建视频显示区域
        video_frame = ttk.LabelFrame(paned_window, text="视频播放", padding="5")
        paned_window.add(video_frame, weight=3)  # 视频区域占3份
        
        # 视频显示标签
        self.video_label = ttk.Label(video_frame)
        self.video_label.pack(fill=tk.BOTH, expand=True)
        
        # 创建播放列表区域
        playlist_frame = ttk.LabelFrame(paned_window, text="播放列表", padding="5")
        paned_window.add(playlist_frame, weight=1)  # 播放列表占1份
        
        # 创建视频列表
        columns = ("序号", "文件名", "时长")
        self.video_tree = ttk.Treeview(playlist_frame, columns=columns, show="headings", height=15)
        
        # 设置列属性
        self.video_tree.column("序号", width=50, anchor=tk.CENTER)
        self.video_tree.column("文件名", width=200, anchor=tk.W)
        self.video_tree.column("时长", width=100, anchor=tk.CENTER)
        
        for col in columns:
            self.video_tree.heading(col, text=col)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(self.video_tree, orient=tk.VERTICAL, command=self.video_tree.yview)
        self.video_tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.video_tree.pack(fill=tk.BOTH, expand=True)
        
        # 绑定播放列表双击事件
        self.video_tree.bind("<Double-1>", self.on_playlist_double_click)
        
        # 创建底部框架 - 进度条和时间显示
        bottom_frame = ttk.Frame(main_frame, padding="10")
        bottom_frame.pack(fill=tk.X, side=tk.BOTTOM)
        
        # 时间显示标签
        self.time_label = ttk.Label(bottom_frame, text="00:00/00:00")
        self.time_label.pack(side=tk.LEFT, padx=(0, 10))
        
        # 可拖动进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Scale(bottom_frame, variable=self.progress_var, from_=0, to=100,
                                      orient=tk.HORIZONTAL, command=self.on_progress_scroll)
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        # 绑定进度条事件
        self.progress_bar.bind("<Button-1>", self.on_progress_click)
        self.progress_bar.bind("<ButtonRelease-1>", self.on_progress_release)
        
    def open_folder(self):
        """打开文件夹并加载其中的视频文件"""
        try:
            folder_path = filedialog.askdirectory()
            
            if folder_path:
                # 清空现有视频列表
                self.video_files = []
                self.current_video_index = 0
                
                # 获取文件夹中所有支持的视频文件
                for file_name in os.listdir(folder_path):
                    file_ext = os.path.splitext(file_name)[1].lower()
                    if file_ext in self.VIDEO_EXTENSIONS:
                        file_path = os.path.join(folder_path, file_name)
                        # 检查文件是否存在且可读
                        if os.path.isfile(file_path) and os.access(file_path, os.R_OK):
                            self.video_files.append(file_path)
                
                # 如果找到视频文件，则加载第一个
                if self.video_files:
                    self.load_video(self.video_files[0])
                    self.update_video_list()
                    self.root.title(f"简易视频播放器 - {os.path.basename(folder_path)}")
                    
                    # 更新按钮状态
                    if len(self.video_files) > 1:
                        self.next_btn.config(state=tk.NORMAL)
                    else:
                        self.next_btn.config(state=tk.DISABLED)
                    self.prev_btn.config(state=tk.DISABLED)
                else:
                    self.show_error("所选文件夹中没有找到支持的视频文件")
        except Exception as e:
            error_msg = f"打开文件夹失败: {str(e)}"
            self.logger.error(error_msg)
            self.show_error("打开文件夹失败")
    
    def load_video(self, file_path):
        """加载视频文件"""
        self.logger.info(f"加载视频: {file_path}")
        
        # 释放当前视频
        if self.cap:
            self.cap.release()
        
        # 打开新视频
        self.cap = cv2.VideoCapture(file_path)
        
        if not self.cap.isOpened():
            error_msg = f"无法打开视频文件: {file_path}"
            self.logger.error(error_msg)
            self.show_error(error_msg)
            return
        
        # 获取视频属性
        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.current_frame = 0
        
        # 计算视频时长（秒）
        self.video_duration = self.total_frames / self.fps if self.fps > 0 else 0
        
        # 更新UI
        self.update_time_label()
        self.update_progress_bar()
        self.play_pause_btn.config(state=tk.NORMAL)
        
        # 更新播放列表选中项
        self.update_video_list()
    
    def update_video_list(self):
        """更新视频列表"""
        # 清空现有项
        for item in self.video_tree.get_children():
            self.video_tree.delete(item)
        
        # 添加新项
        for i, file_path in enumerate(self.video_files, 1):
            duration = self.get_video_duration(file_path)
            # 高亮显示当前播放的视频
            tags = ("current",) if i == self.current_video_index + 1 else ()
            self.video_tree.insert("", tk.END, values=(i, os.path.basename(file_path), duration), tags=tags)
        
        # 配置当前视频的样式
        self.video_tree.tag_configure("current", background="#DBEAFE")
        
        # 确保当前选中项可见
        if self.video_files:
            self.video_tree.selection_set(self.video_tree.get_children()[self.current_video_index])
            self.video_tree.see(self.video_tree.get_children()[self.current_video_index])
    
    def get_video_duration(self, file_path):
        """获取视频时长（格式化的字符串）"""
        try:
            cap = cv2.VideoCapture(file_path)
            frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            cap.release()
            
            if fps > 0:
                seconds = frames / fps
                return time.strftime('%H:%M:%S', time.gmtime(seconds))
            return "未知"
        except Exception as e:
            self.logger.error(f"获取视频时长失败: {file_path}, 错误: {str(e)}")
            return "未知"
    
    def toggle_play_pause(self):
        """切换播放/暂停状态"""
        if not self.cap:
            return
            
        if self.is_playing:
            self.pause()
        else:
            self.play()
    
    def play(self):
        """开始播放视频"""
        if not self.is_playing and self.cap:
            self.is_playing = True
            self.play_pause_btn.config(text="暂停")
            self.logger.info(f"开始播放视频: {self.video_files[self.current_video_index] if self.video_files else '无'}")
            
            # 如果线程不存在或已停止，创建新线程
            if not self.thread or not self.thread.is_alive():
                self.stop_event.clear()
                self.thread = threading.Thread(target=self.play_video)
                self.thread.daemon = True
                self.thread.start()
    
    def pause(self):
        """暂停播放视频"""
        if self.is_playing:
            self.is_playing = False
            self.play_pause_btn.config(text="播放")
            self.logger.info(f"暂停播放视频: {self.video_files[self.current_video_index] if self.video_files else '无'}")
    
    def play_video(self):
        """视频播放线程函数"""
        while self.is_playing and not self.stop_event.is_set():
            if self.is_dragging:  # 如果正在拖动进度条，则不读取帧
                time.sleep(0.1)
                continue
                
            if self.current_frame >= self.total_frames:
                # 当前视频播放完毕，尝试播放下一个
                self.logger.info(f"视频播放完毕: {self.video_files[self.current_video_index] if self.video_files else '无'}")
                self.next_video()
                break
                
            try:
                ret, frame = self.cap.read()
                
                if not ret:
                    error_msg = f"读取视频帧失败: {self.video_files[self.current_video_index] if self.video_files else '无'}"
                    self.logger.error(error_msg)
                    self.show_error(error_msg)
                    self.next_video()  # 尝试播放下一个视频
                    break
                    
                self.current_frame += 1
                
                # 显示帧
                self.display_frame(frame)
                
                # 更新进度条和时间（仅在不拖动时更新）
                if not self.is_dragging:
                    self.update_progress_bar()
                    self.update_time_label()
                
                # 控制播放速度
                time.sleep(1 / self.fps)
            except Exception as e:
                error_msg = f"播放视频时发生异常: {str(e)}"
                self.logger.error(error_msg)
                self.show_error("播放视频时发生异常")
                self.next_video()  # 尝试播放下一个视频
                break
    
    def display_frame(self, frame):
        """显示视频帧"""
        try:
            # 调整帧大小以适应窗口
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, _ = frame.shape
            
            # 获取标签尺寸
            label_width = self.video_label.winfo_width()
            label_height = self.video_label.winfo_height()
            
            if label_width <= 0 or label_height <= 0:
                # 如果标签尺寸不可用，使用默认大小
                label_width, label_height = 640, 480
            
            # 计算调整后的尺寸，保持宽高比
            ratio = min(label_width / w, label_height / h)
            new_w, new_h = int(w * ratio), int(h * ratio)
            
            frame = cv2.resize(frame, (new_w, new_h))
            
            # 转换为PhotoImage
            image = Image.fromarray(frame)
            photo = ImageTk.PhotoImage(image=image)
            
            # 更新标签
            self.video_label.config(image=photo)
            self.video_label.image = photo
        except Exception as e:
            self.logger.error(f"显示视频帧失败: {str(e)}")
    
    def update_progress_bar(self):
        """更新进度条"""
        if self.total_frames > 0 and not self.is_dragging:
            progress = (self.current_frame / self.total_frames) * 100
            self.progress_var.set(progress)
    
    def update_time_label(self):
        """更新时间标签"""
        current_seconds = self.current_frame / self.fps if self.fps > 0 else 0
        total_seconds = self.total_frames / self.fps if self.fps > 0 else 0
        
        current_time = time.strftime('%M:%S', time.gmtime(current_seconds))
        total_time = time.strftime('%M:%S', time.gmtime(total_seconds))
        
        self.time_label.config(text=f"{current_time}/{total_time}")
    
    def on_progress_click(self, event):
        """处理进度条点击事件"""
        self.is_dragging = True
    
    def on_progress_release(self, event):
        """处理进度条释放事件"""
        if not self.cap:
            self.is_dragging = False
            return
            
        # 获取当前进度条位置
        progress = self.progress_var.get()
        
        # 计算对应的帧号
        new_frame = int((progress / 100) * self.total_frames)
        
        # 确保帧号在有效范围内
        new_frame = max(0, min(new_frame, self.total_frames - 1))
        
        # 设置当前帧
        self.current_frame = new_frame
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, new_frame)
        
        # 更新显示
        ret, frame = self.cap.read()
        if ret:
            self.display_frame(frame)
            self.update_time_label()
        
        self.is_dragging = False
    
    def on_progress_scroll(self, value):
        """处理进度条滚动事件"""
        # 拖动过程中不更新时间和进度条，避免卡顿
        pass
    
    def prev_video(self):
        """播放上一个视频"""
        if not self.video_files:
            return
            
        # 暂停当前播放
        self.pause()
        
        # 计算上一个视频索引
        self.current_video_index = (self.current_video_index - 1) % len(self.video_files)
        
        # 加载并播放上一个视频
        prev_video = self.video_files[self.current_video_index]
        self.logger.info(f"切换到上一个视频: {prev_video}")
        self.load_video(prev_video)
        self.play()
        
        # 更新按钮状态
        if len(self.video_files) > 1:
            self.next_btn.config(state=tk.NORMAL)
            self.prev_btn.config(state=tk.NORMAL)
    
    def next_video(self):
        """播放下一个视频"""
        if not self.video_files:
            return
            
        # 暂停当前播放
        self.pause()
        
        # 计算下一个视频索引
        next_index = (self.current_video_index + 1) % len(self.video_files)
        
        # 检查下一个视频是否可以打开
        next_video = self.video_files[next_index]
        self.logger.info(f"尝试切换到下一个视频: {next_video}")
        
        # 保存当前状态，用于恢复
        current_index = self.current_video_index
        
        # 更新索引
        self.current_video_index = next_index
        
        try:
            # 尝试加载下一个视频
            self.load_video(next_video)
            self.play()
            
            # 更新按钮状态
            if len(self.video_files) > 1:
                self.next_btn.config(state=tk.NORMAL)
                self.prev_btn.config(state=tk.NORMAL)
        except Exception as e:
            error_msg = f"加载下一个视频失败: {next_video}, 错误: {str(e)}"
            self.logger.error(error_msg)
            self.show_error("加载下一个视频失败")
            
            # 恢复原来的索引
            self.current_video_index = current_index
            self.update_video_list()
    
    def on_playlist_double_click(self, event):
        """处理播放列表双击事件"""
        # 获取选中项
        selection = self.video_tree.selection()
        if not selection:
            return
            
        # 获取选中项的索引
        item = selection[0]
        index = int(self.video_tree.item(item, "values")[0]) - 1
        
        # 如果点击的不是当前视频
        if index != self.current_video_index and 0 <= index < len(self.video_files):
            # 暂停当前播放
            self.pause()
            
            # 更新当前视频索引
            self.current_video_index = index
            
            # 加载并播放选中的视频
            selected_video = self.video_files[self.current_video_index]
            self.logger.info(f"从播放列表选择视频: {selected_video}")
            self.load_video(selected_video)
            self.play()
    
    def show_error(self, message):
        """显示错误消息"""
        self.root.after(0, lambda: tk.messagebox.showerror("错误", message))
    
    def on_closing(self):
        """处理窗口关闭事件"""
        self.logger.info("关闭视频播放器")
        self.is_playing = False
        self.stop_event.set()
        
        if self.thread and self.thread.is_alive():
            self.thread.join(1.0)
        
        if self.cap:
            self.cap.release()
            
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = VideoPlayer(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()