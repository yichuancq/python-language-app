# import tkinter as tk
# from tkinter import ttk, messagebox
# import pyautogui
# from PIL import Image, ImageDraw, ImageGrab
# import threading
# import time
# import win32gui
# import win32con
# import win32process
# from datetime import datetime
# import platform
# import math
# import os
# from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
import pyautogui
from PIL import Image, ImageDraw, ImageGrab
import threading
import time
import win32gui
import win32con
import win32process
from datetime import datetime
import platform
import math
import os
from pathlib import Path

class ScreenSelector:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("屏幕区域选择器")
        self.root.geometry("400x300")
        self.root.resizable(False, False)
        
        # 设置中文字体支持
        self.style = ttk.Style()
        self.style.configure("TLabel", font=("SimHei", 10))
        self.style.configure("TButton", font=("SimHei", 10))
        self.style.configure("TScale", font=("SimHei", 10))
        
        # 透明度值(0-100)
        self.transparency = tk.IntVar(value=50)
        
        # 创建UI元素
        self.create_widgets()
        
        # 区域选择相关变量
        self.selection_start = None
        self.selection_end = None
        self.overlay = None
        self.selection_window = None
        self.control_panel = None
        
        # 窗口拖动相关变量
        self.dragging = False
        self.offset_x = 0
        self.offset_y = 0
        
        # 窗口固定相关变量
        self.pinned = False
        
        # 窗口置顶相关变量
        self.always_on_top = True
        self.target_window = None
        self.target_hwnd = None
        self.tracking_thread = None
        self.stop_tracking = threading.Event()
        
        # 采集功能相关变量
        self.capture_mode = False
        self.dashed_box = None
        self.box_thread = None
        self.box_positions = []
        self.current_box_pos = 0
        self.box_speed = 5  # 边框移动速度
        self.box_thickness = 2  # 边框厚度
        self.current_side = 0  # 当前所在边 (0:上, 1:右, 2:下, 3:左)
        self.current_progress = 0  # 当前边的进度(0-100)
        
        # 保存原始透明度值
        self.original_transparency = self.transparency.get() / 100.0
        
        # 边框与选择区域的间距(像素)
        self.box_offset = 2
        
        # 线程控制变量
        self.closing = False
        
        # 采集完成倒计时
        self.capture_countdown = 0
        self.countdown_timer = None

    def create_widgets(self):
        # 主框架
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(main_frame, text="屏幕区域选择器", font=("SimHei", 16, "bold"))
        title_label.pack(pady=10)
        
        # 透明度控制
        transparency_frame = ttk.Frame(main_frame)
        transparency_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(transparency_frame, text="透明度 (0-100):").pack(side=tk.LEFT, padx=5)
        
        transparency_scale = ttk.Scale(
            transparency_frame,
            from_=0,
            to=100,
            variable=self.transparency,
            orient=tk.HORIZONTAL,
            length=200
        )
        transparency_scale.pack(side=tk.LEFT, padx=5)
        
        transparency_value = ttk.Label(transparency_frame, textvariable=self.transparency)
        transparency_value.pack(side=tk.LEFT, padx=5)
        
        # 目标窗口选择
        window_frame = ttk.Frame(main_frame)
        window_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(window_frame, text="目标窗口:").pack(side=tk.LEFT, padx=5)
        
        self.target_window_var = tk.StringVar(value="咸鱼")
        target_options = ["咸鱼", "Chrome", "Edge", "Firefox", "自定义"]
        target_combo = ttk.Combobox(window_frame, textvariable=self.target_window_var, values=target_options, width=15)
        target_combo.pack(side=tk.LEFT, padx=5)
        
        self.custom_window_entry = ttk.Entry(window_frame, width=15)
        self.custom_window_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        self.custom_window_entry.insert(0, "输入窗口标题")
        
        # 选择区域按钮
        select_button = ttk.Button(
            main_frame,
            text="选择屏幕区域",
            command=self.start_selection
        )
        select_button.pack(pady=20, fill=tk.X)
        
        # 状态栏
        status_frame = ttk.Frame(self.root)
        status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.status_var = tk.StringVar(value="就绪")
        self.status_label = ttk.Label(status_frame, textvariable=self.status_var)
        self.status_label.pack(side=tk.LEFT, padx=10, pady=5)

    def start_selection(self):
        """开始选择屏幕区域"""
        target_window = self.target_window_var.get()
        if target_window == "自定义":
            self.target_window = self.custom_window_entry.get()
        else:
            self.target_window = target_window
            
        self.status_var.set(f"请在屏幕上拖动鼠标选择区域，将跟踪 '{self.target_window}' 窗口")
        self.root.iconify()  # 最小化主窗口
        
        # 等待主窗口最小化
        time.sleep(0.5)
        
        # 创建全屏覆盖窗口
        self.create_overlay()
        
        # 绑定鼠标事件
        self.overlay.bind("<Button-1>", self.on_selection_start)
        self.overlay.bind("<B1-Motion>", self.on_selection_drag)
        self.overlay.bind("<ButtonRelease-1>", self.on_selection_end)

    def create_overlay(self):
        """创建全屏覆盖窗口"""
        self.overlay = tk.Toplevel(self.root)
        self.overlay.attributes('-fullscreen', True)
        self.overlay.attributes('-alpha', 0.3)  # 半透明
        self.overlay.configure(bg='black')
        self.overlay.overrideredirect(True)  # 无边框
        
        # 创建画布用于绘制选择区域
        self.canvas = tk.Canvas(self.overlay, bg='black', highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # 绑定退出键
        self.overlay.bind("<Escape>", lambda e: self.cancel_selection())

    def on_selection_start(self, event):
        """处理选择开始事件"""
        self.selection_start = (event.x, event.y)
        self.selection_rect = self.canvas.create_rectangle(
            event.x, event.y, event.x, event.y, outline='red', width=2
        )

    def on_selection_drag(self, event):
        """处理选择拖动事件"""
        if self.selection_start:
            x1, y1 = self.selection_start
            x2, y2 = event.x, event.y
            
            # 更新选择矩形
            self.canvas.coords(self.selection_rect, x1, y1, x2, y2)

    def on_selection_end(self, event):
        """处理选择结束事件"""
        self.selection_end = (event.x, event.y)
        
        # 计算选择区域
        x1, y1 = self.selection_start
        x2, y2 = self.selection_end
        
        # 确保坐标正确
        x_start, x_end = min(x1, x2), max(x1, x2)
        y_start, y_end = min(y1, y2), max(y1, y2)
        
        # 关闭覆盖窗口
        self.overlay.destroy()
        
        # 恢复主窗口
        self.root.deiconify()
        
        # 创建半透明窗口
        if x_end - x_start > 10 and y_end - y_start > 10:  # 确保区域足够大
            self.create_transparent_window(x_start, y_start, x_end, y_end)
        else:
            messagebox.showwarning("警告", "选择的区域太小，请重新选择")
            self.status_var.set("就绪")

    def cancel_selection(self):
        """取消选择"""
        if self.overlay:
            self.overlay.destroy()
        self.root.deiconify()
        self.status_var.set("选择已取消")

    def create_transparent_window(self, x1, y1, x2, y2):
        """创建半透明窗口"""
        width = x2 - x1
        height = y2 - y1
        
        # 创建半透明窗口
        self.selection_window = tk.Toplevel(self.root)
        self.selection_window.geometry(f"{width}x{height}+{x1}+{y1}")
        self.selection_window.overrideredirect(True)  # 无边框
        
        # 设置透明度 (0.0 完全透明, 1.0 完全不透明)
        transparency_value = self.transparency.get() / 100.0
        self.selection_window.attributes('-alpha', transparency_value)
        self.original_transparency = transparency_value  # 保存原始透明度
        
        # 创建绿色边框
        frame = ttk.Frame(self.selection_window, borderwidth=2, relief="solid")
        frame.configure(style="Green.TFrame")
        frame.pack(fill=tk.BOTH, expand=True)
        
        # 配置绿色边框样式
        self.style.configure("Green.TFrame", bordercolor="green", background="")
        
        # 绑定窗口拖动事件
        frame.bind("<Button-1>", self.on_drag_start)
        frame.bind("<B1-Motion>", self.on_drag_motion)
        frame.bind("<ButtonRelease-1>", self.on_drag_end)
        
        # 创建操作按钮工具栏
        self.create_control_panel(x1, y1, width, height)
        
        # 绑定窗口移动事件，用于更新工具栏位置
        self.selection_window.bind("<Configure>", self.on_window_configure)
        
        # 开始跟踪目标窗口
        self.find_target_window()
        self.start_tracking()
        
        self.status_var.set(f"半透明窗口已创建，跟踪 '{self.target_window}' 窗口")

    def create_control_panel(self, x, y, win_width, win_height):
        """创建操作按钮工具栏"""
        # 计算工具栏宽度 (根据按钮数量和内容动态调整)
        button_widths = [80, 80, 80, 60]  # 采集、置顶、固定、关闭按钮的估计宽度
        padding = 20  # 左右边距
        panel_width = sum(button_widths) + padding * 2
        panel_height = 40
        
        # 工具栏位置计算 (位于窗口右下方，相隔50像素)
        panel_x = x + win_width + 50
        panel_y = y + win_height - panel_height
        
        # 创建工具栏窗口
        self.control_panel = tk.Toplevel(self.root)
        self.control_panel.geometry(f"{panel_width}x{panel_height}+{panel_x}+{panel_y}")
        self.control_panel.overrideredirect(True)  # 无边框
        self.control_panel.attributes('-topmost', True)  # 始终置顶
        
        # 设置工具栏样式
        panel_frame = ttk.Frame(self.control_panel, padding="5")
        panel_frame.pack(fill=tk.BOTH, expand=True)
        
        # 添加采集按钮
        self.capture_btn = ttk.Button(
            panel_frame,
            text="采集",
            width=8,
            command=self.toggle_capture_mode
        )
        self.capture_btn.pack(side=tk.RIGHT, padx=2)
        
        # 添加关闭按钮
        close_btn = ttk.Button(
            panel_frame,
            text="关闭",
            width=8,
            command=self.close_transparent_window
        )
        close_btn.pack(side=tk.RIGHT, padx=2)
        
        # 添加图钉按钮
        self.pin_var = tk.StringVar(value="固定")
        pin_btn = ttk.Button(
            panel_frame,
            textvariable=self.pin_var,
            width=8,
            command=self.toggle_pin
        )
        pin_btn.pack(side=tk.RIGHT, padx=2)
        
        # 添加置顶按钮
        self.top_var = tk.StringVar(value="置顶")
        top_btn = ttk.Button(
            panel_frame,
            textvariable=self.top_var,
            width=8,
            command=self.toggle_topmost
        )
        top_btn.pack(side=tk.RIGHT, padx=2)

    def on_window_configure(self, event):
        """窗口位置或大小改变时更新工具栏位置"""
        if self.control_panel and event.widget == self.selection_window:
            # 获取窗口当前位置和大小
            x = self.selection_window.winfo_x()
            y = self.selection_window.winfo_y()
            width = self.selection_window.winfo_width()
            height = self.selection_window.winfo_height()
            
            # 更新工具栏位置
            panel_width = self.control_panel.winfo_width()
            panel_height = 40
            panel_x = x + width + 50
            panel_y = y + height - panel_height
            
            self.control_panel.geometry(f"{panel_width}x{panel_height}+{panel_x}+{panel_y}")
            
            # 如果采集模式开启，更新虚线框位置
            if self.capture_mode and self.dashed_box:
                self.update_dashed_box()

    def on_drag_start(self, event):
        """开始拖动窗口"""
        if not self.pinned:  # 固定状态下不能拖动
            self.dragging = True
            self.offset_x = event.x
            self.offset_y = event.y

    def on_drag_motion(self, event):
        """拖动窗口过程中"""
        if self.dragging:
            x = self.selection_window.winfo_pointerx() - self.offset_x - self.root.winfo_rootx()
            y = self.selection_window.winfo_pointery() - self.offset_y - self.root.winfo_rooty()
            self.selection_window.geometry(f"+{x}+{y}")

    def on_drag_end(self, event):
        """结束拖动窗口"""
        self.dragging = False

    def toggle_pin(self):
        """切换窗口固定状态"""
        self.pinned = not self.pinned
        if self.pinned:
            self.pin_var.set("解锁")
            self.status_var.set("窗口已固定")
        else:
            self.pin_var.set("固定")
            self.status_var.set("窗口可拖动")

    def toggle_topmost(self):
        """切换窗口置顶状态"""
        self.always_on_top = not self.always_on_top
        if self.always_on_top:
            self.top_var.set("取消置顶")
            self.selection_window.attributes('-topmost', True)
            self.control_panel.attributes('-topmost', True)
            if self.dashed_box:
                self.dashed_box.attributes('-topmost', True)
            self.status_var.set(f"窗口始终置顶，跟踪 '{self.target_window}' 窗口")
        else:
            self.top_var.set("置顶")
            self.selection_window.attributes('-topmost', False)
            self.control_panel.attributes('-topmost', False)
            if self.dashed_box:
                self.dashed_box.attributes('-topmost', False)
            self.status_var.set(f"窗口不再置顶，跟踪 '{self.target_window}' 窗口")

    def find_target_window(self):
        """查找目标窗口句柄"""
        def callback(hwnd, extra):
            if win32gui.IsWindowVisible(hwnd):
                window_title = win32gui.GetWindowText(hwnd)
                if self.target_window.lower() in window_title.lower():
                    extra.append(hwnd)
            return True

        windows = []
        win32gui.EnumWindows(callback, windows)
        
        if windows:
            self.target_hwnd = windows[0]
            window_title = win32gui.GetWindowText(self.target_hwnd)
            self.status_var.set(f"已找到目标窗口: {window_title}")
        else:
            self.status_var.set(f"未找到包含 '{self.target_window}' 的窗口")
            self.target_hwnd = None

    def start_tracking(self):
        """开始跟踪目标窗口"""
        if self.tracking_thread and self.tracking_thread.is_alive():
            self.stop_tracking.set()
            self.tracking_thread.join()
        
        self.stop_tracking.clear()
        self.tracking_thread = threading.Thread(target=self.track_window, daemon=True)
        self.tracking_thread.start()

    def track_window(self):
        """跟踪目标窗口位置的线程函数"""
        while not self.stop_tracking.is_set() and not self.closing:
            if self.target_hwnd and win32gui.IsWindow(self.target_hwnd):
                try:
                    # 获取目标窗口位置
                    rect = win32gui.GetWindowRect(self.target_hwnd)
                    target_x, target_y = rect[0], rect[1]
                    
                    # 获取当前窗口位置
                    current_x = self.selection_window.winfo_x()
                    current_y = self.selection_window.winfo_y()
                    
                    # 计算窗口位置偏移量
                    if hasattr(self, 'last_target_x') and hasattr(self, 'last_target_y'):
                        dx = target_x - self.last_target_x
                        dy = target_y - self.last_target_y
                        
                        # 如果目标窗口移动了，跟随移动
                        if dx != 0 or dy != 0 and not self.pinned:
                            new_x = current_x + dx
                            new_y = current_y + dy
                            self.root.after(0, lambda: self.selection_window.geometry(f"+{new_x}+{new_y}"))
                    
                    # 保存当前目标窗口位置
                    self.last_target_x = target_x
                    self.last_target_y = target_y
                    
                except Exception as e:
                    if not self.closing:
                        print(f"跟踪窗口时出错: {e}")
            
            # 检查目标窗口是否关闭
            if self.target_hwnd and not win32gui.IsWindow(self.target_hwnd):
                if not self.closing:
                    self.status_var.set(f"目标窗口 '{self.target_window}' 已关闭")
                    self.target_hwnd = None
                    self.find_target_window()
            
            time.sleep(0.1)  # 减少CPU使用率

    def toggle_capture_mode(self):
        """切换采集模式"""
        if not self.capture_mode:
            self.capture_mode = True
            self.status_var.set("采集模式已开启")
            self.create_dashed_box()
            self.start_box_animation()
            
            # 启动截图线程
            threading.Thread(target=self.capture_and_save, daemon=True).start()
        else:
            # 用户手动关闭采集模式
            self.status_var.set("采集模式已关闭")
            self.remove_dashed_box()
            if self.box_thread and self.box_thread.is_alive():
                self.box_thread.join()
            
            # 恢复原始透明度
            if self.selection_window:
                self.selection_window.attributes('-alpha', self.original_transparency)
                
            self.capture_mode = False

    def capture_and_save(self):
        """截图并保存到Download目录"""
        try:
            # 等待一小段时间，确保绿色框完全显示
            time.sleep(0.5)
            
            # 获取选择区域的位置和大小
            x = self.selection_window.winfo_x()
            y = self.selection_window.winfo_y()
            width = self.selection_window.winfo_width()
            height = self.selection_window.winfo_height()
            
            # 隐藏半透明窗口以便截图
            self.root.after(0, lambda: self.selection_window.attributes('-alpha', 0))
            time.sleep(0.1)  # 等待窗口完全隐藏
            
            # 截图
            screenshot = pyautogui.screenshot(region=(x, y, width, height))
            
            # 恢复半透明窗口可见性
            self.root.after(0, lambda: self.selection_window.attributes('-alpha', self.original_transparency))
            
            # 创建Download目录（如果不存在）
            download_dir = os.path.join(str(Path.home()), "download", "屏幕截图")
            os.makedirs(download_dir, exist_ok=True)
            
            # 生成文件名（带时间戳）
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"截图_{timestamp}.png"
            file_path = os.path.join(download_dir, filename)
            
            # 保存截图
            screenshot.save(file_path)
            
            # 更新状态
            self.root.after(0, lambda: self.status_var.set(f"截图已保存到: {file_path}"))
            
            # 开始倒计时
            self.capture_countdown = 3
            self.update_countdown()
            
        except Exception as e:
            self.root.after(0, lambda: self.status_var.set(f"截图失败: {str(e)}"))
            # 关闭采集模式
            self.root.after(0, self.toggle_capture_mode)

    def update_countdown(self):
        """更新倒计时显示"""
        if self.capture_countdown > 0:
            self.capture_btn.configure(text=f"采集 ({self.capture_countdown})")
            self.capture_countdown -= 1
            self.countdown_timer = self.root.after(1000, self.update_countdown)
        else:
            # 倒计时结束，关闭采集模式
            self.capture_btn.configure(text="采集")
            self.root.after(0, self.toggle_capture_mode)

    def create_dashed_box(self):
        """创建沿边旋转的矩形框窗口"""
        if self.selection_window:
            # 获取当前窗口位置和大小
            x = self.selection_window.winfo_x() - self.box_offset - self.box_thickness
            y = self.selection_window.winfo_y() - self.box_offset - self.box_thickness
            width = self.selection_window.winfo_width() + (self.box_offset + self.box_thickness) * 2
            height = self.selection_window.winfo_height() + (self.box_offset + self.box_thickness) * 2
            
            # 创建矩形框窗口
            self.dashed_box = tk.Toplevel(self.root)
            self.dashed_box.geometry(f"{width}x{height}+{x}+{y}")
            self.dashed_box.overrideredirect(True)  # 无边框
            self.dashed_box.attributes('-alpha', 1.0)  # 完全不透明
            
            # 设置窗口置顶属性
            self.dashed_box.attributes('-topmost', self.always_on_top)
            
            # 根据平台设置透明背景
            try:
                if platform.system() == "Windows":
                    # Windows系统使用特定方法
                    hwnd = win32gui.FindWindow(None, self.dashed_box.title())
                    win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE,
                                          win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE) | win32con.WS_EX_LAYERED)
                    win32gui.SetLayeredWindowAttributes(hwnd, 0x000001, 0, win32con.LWA_COLORKEY)
                    bg_color = "#000001"  # 这个颜色将被视为透明
                else:
                    # 其他系统使用默认方法
                    bg_color = ""  # 空字符串表示系统默认透明
                    
                # 创建画布用于绘制矩形框
                self.box_canvas = tk.Canvas(
                    self.dashed_box,
                    bg=bg_color,
                    highlightthickness=0
                )
                self.box_canvas.pack(fill=tk.BOTH, expand=True)
                
                # 绘制初始矩形框
                self.draw_moving_box()
                
            except Exception as e:
                print(f"创建透明窗口时出错: {e}")
                # 回退到使用非透明背景
                self.box_canvas = tk.Canvas(
                    self.dashed_box,
                    bg="white",  # 非透明背景作为备选
                    highlightthickness=0
                )
                self.box_canvas.pack(fill=tk.BOTH, expand=True)
                
                # 绘制初始矩形框
                self.draw_moving_box()

    def draw_moving_box(self):
        """绘制沿边移动的矩形框"""
        if self.box_canvas and not self.closing:
            # 清除之前的图形
            self.box_canvas.delete("all")
            
            # 获取画布尺寸
            width = self.box_canvas.winfo_width()
            height = self.box_canvas.winfo_height()
            
            # 如果画布尺寸为0，使用默认值
            if width == 0:
                width = self.selection_window.winfo_width() + (self.box_offset + self.box_thickness) * 2
            if height == 0:
                height = self.selection_window.winfo_height() + (self.box_offset + self.box_thickness) * 2
            
            # 绘制完整的矩形框轮廓（透明）
            self.box_canvas.create_rectangle(
                self.box_thickness, self.box_thickness,
                width - self.box_thickness, height - self.box_thickness,
                outline="#000001", width=self.box_thickness
            )
            
            # 计算每条边的长度
            top_length = width - self.box_thickness * 2
            right_length = height - self.box_thickness * 2
            bottom_length = width - self.box_thickness * 2
            left_length = height - self.box_thickness * 2
            
            # 根据当前进度绘制移动的绿色边框
            if self.current_side == 0:  # 上边
                progress_pixels = int(top_length * self.current_progress / 100)
                self.box_canvas.create_line(
                    self.box_thickness, self.box_thickness,
                    self.box_thickness + progress_pixels, self.box_thickness,
                    fill="green", width=self.box_thickness
                )
            elif self.current_side == 1:  # 右边
                progress_pixels = int(right_length * self.current_progress / 100)
                self.box_canvas.create_line(
                    width - self.box_thickness, self.box_thickness,
                    width - self.box_thickness, self.box_thickness + progress_pixels,
                    fill="green", width=self.box_thickness
                )
            elif self.current_side == 2:  # 下边
                progress_pixels = int(bottom_length * self.current_progress / 100)
                self.box_canvas.create_line(
                    width - self.box_thickness, height - self.box_thickness,
                    width - self.box_thickness - progress_pixels, height - self.box_thickness,
                    fill="green", width=self.box_thickness
                )
            elif self.current_side == 3:  # 左边
                progress_pixels = int(left_length * self.current_progress / 100)
                self.box_canvas.create_line(
                    self.box_thickness, height - self.box_thickness,
                    self.box_thickness, height - self.box_thickness - progress_pixels,
                    fill="green", width=self.box_thickness
                )

    def start_box_animation(self):
        """开始矩形框动画"""
        if self.box_thread and self.box_thread.is_alive():
            self.box_thread.join()
        
        self.box_thread = threading.Thread(target=self.animate_box, daemon=True)
        self.box_thread.start()

    def animate_box(self):
        """矩形框动画线程函数"""
        while self.capture_mode and self.dashed_box and not self.closing:
            try:
                # 更新当前进度
                self.current_progress += self.box_speed
                
                # 如果当前边完成，移动到下一条边
                if self.current_progress >= 100:
                    self.current_progress = 0
                    self.current_side = (self.current_side + 1) % 4
                
                # 在主线程中更新UI
                self.root.after(0, self.draw_moving_box)
                
                # 暂停一段时间
                time.sleep(0.05)
            except Exception as e:
                if not self.closing:
                    print(f"矩形框动画出错: {e}")
                    break

    def update_dashed_box(self):
        """更新矩形框位置"""
        if self.dashed_box and self.selection_window and not self.closing:
            # 获取当前窗口位置和大小
            x = self.selection_window.winfo_x() - self.box_offset - self.box_thickness
            y = self.selection_window.winfo_y() - self.box_offset - self.box_thickness
            width = self.selection_window.winfo_width() + (self.box_offset + self.box_thickness) * 2
            height = self.selection_window.winfo_height() + (self.box_offset + self.box_thickness) * 2
            
            # 更新矩形框窗口位置和大小
            self.dashed_box.geometry(f"{width}x{height}+{x}+{y}")
            
            # 重绘矩形框
            self.draw_moving_box()

    def remove_dashed_box(self):
        """移除矩形框窗口"""
        if self.dashed_box and not self.closing:
            self.dashed_box.destroy()
            self.dashed_box = None
            self.box_canvas = None

    def close_transparent_window(self):
        """关闭半透明窗口和工具栏"""
        # 取消任何正在进行的倒计时
        if self.countdown_timer:
            self.root.after_cancel(self.countdown_timer)
            self.countdown_timer = None
            
        self.closing = True  # 设置关闭标志
        
        # 停止跟踪线程和矩形框动画
        self.stop_tracking.set()
        if self.tracking_thread and self.tracking_thread.is_alive():
            self.tracking_thread.join(timeout=1.0)
        
        self.capture_mode = False
        self.remove_dashed_box()
        if self.box_thread and self.box_thread.is_alive():
            self.box_thread.join(timeout=1.0)
        
        # 关闭窗口
        if self.selection_window:
            self.selection_window.destroy()
            self.selection_window = None
        if self.control_panel:
            self.control_panel.destroy()
            self.control_panel = None
            
        self.dashed_box = None
        
        self.status_var.set("半透明窗口已关闭")
        self.closing = False  # 重置关闭标志

    def run(self):
        """运行应用程序"""
        self.root.mainloop()

if __name__ == "__main__":
    # 确保中文显示正常
    try:
        import matplotlib
        matplotlib.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
    except:
        pass
    
    app = ScreenSelector()
    app.run()    
# class ScreenSelector:
#     def __init__(self):
#         self.root = tk.Tk()
#         self.root.title("屏幕区域选择器")
#         self.root.geometry("400x300")
#         self.root.resizable(False, False)
        
#         # 设置中文字体支持
#         self.style = ttk.Style()
#         self.style.configure("TLabel", font=("SimHei", 10))
#         self.style.configure("TButton", font=("SimHei", 10))
#         self.style.configure("TScale", font=("SimHei", 10))
        
#         # 透明度值(0-100)
#         self.transparency = tk.IntVar(value=50)
        
#         # 创建UI元素
#         self.create_widgets()
        
#         # 区域选择相关变量
#         self.selection_start = None
#         self.selection_end = None
#         self.overlay = None
#         self.selection_window = None
#         self.control_panel = None
        
#         # 窗口拖动相关变量
#         self.dragging = False
#         self.offset_x = 0
#         self.offset_y = 0
        
#         # 窗口固定相关变量
#         self.pinned = False
        
#         # 窗口置顶相关变量
#         self.always_on_top = True
#         self.target_window = None
#         self.target_hwnd = None
#         self.tracking_thread = None
#         self.stop_tracking = threading.Event()
        
#         # 采集功能相关变量
#         self.capture_mode = False
#         self.dashed_box = None
#         self.box_thread = None
#         self.box_positions = []
#         self.current_box_pos = 0
#         self.box_speed = 5  # 边框移动速度
#         self.box_thickness = 2  # 边框厚度
#         self.current_side = 0  # 当前所在边 (0:上, 1:右, 2:下, 3:左)
#         self.current_progress = 0  # 当前边的进度(0-100)
        
#         # 保存原始透明度值
#         self.original_transparency = self.transparency.get() / 100.0
        
#         # 边框与选择区域的间距(像素)
#         self.box_offset = 2
        
#         # 线程控制变量
#         self.closing = False
        
#         # 采集完成倒计时
#         self.capture_countdown = 0
#         self.countdown_timer = None

#     def create_widgets(self):
#         # 主框架
#         main_frame = ttk.Frame(self.root, padding="20")
#         main_frame.pack(fill=tk.BOTH, expand=True)
        
#         # 标题
#         title_label = ttk.Label(main_frame, text="屏幕区域选择器", font=("SimHei", 16, "bold"))
#         title_label.pack(pady=10)
        
#         # 透明度控制
#         transparency_frame = ttk.Frame(main_frame)
#         transparency_frame.pack(fill=tk.X, pady=10)
        
#         ttk.Label(transparency_frame, text="透明度 (0-100):").pack(side=tk.LEFT, padx=5)
        
#         transparency_scale = ttk.Scale(
#             transparency_frame,
#             from_=0,
#             to=100,
#             variable=self.transparency,
#             orient=tk.HORIZONTAL,
#             length=200
#         )
#         transparency_scale.pack(side=tk.LEFT, padx=5)
        
#         transparency_value = ttk.Label(transparency_frame, textvariable=self.transparency)
#         transparency_value.pack(side=tk.LEFT, padx=5)
        
#         # 目标窗口选择
#         window_frame = ttk.Frame(main_frame)
#         window_frame.pack(fill=tk.X, pady=10)
        
#         ttk.Label(window_frame, text="目标窗口:").pack(side=tk.LEFT, padx=5)
        
#         self.target_window_var = tk.StringVar(value="咸鱼")
#         target_options = ["咸鱼", "Chrome", "Edge", "Firefox", "自定义"]
#         target_combo = ttk.Combobox(window_frame, textvariable=self.target_window_var, values=target_options, width=15)
#         target_combo.pack(side=tk.LEFT, padx=5)
        
#         self.custom_window_entry = ttk.Entry(window_frame, width=15)
#         self.custom_window_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
#         self.custom_window_entry.insert(0, "输入窗口标题")
        
#         # 选择区域按钮
#         select_button = ttk.Button(
#             main_frame,
#             text="选择屏幕区域",
#             command=self.start_selection
#         )
#         select_button.pack(pady=20, fill=tk.X)
        
#         # 状态栏
#         status_frame = ttk.Frame(self.root)
#         status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
#         self.status_var = tk.StringVar(value="就绪")
#         self.status_label = ttk.Label(status_frame, textvariable=self.status_var)
#         self.status_label.pack(side=tk.LEFT, padx=10, pady=5)

#     def start_selection(self):
#         """开始选择屏幕区域"""
#         target_window = self.target_window_var.get()
#         if target_window == "自定义":
#             self.target_window = self.custom_window_entry.get()
#         else:
#             self.target_window = target_window
            
#         self.status_var.set(f"请在屏幕上拖动鼠标选择区域，将跟踪 '{self.target_window}' 窗口")
#         self.root.iconify()  # 最小化主窗口
        
#         # 等待主窗口最小化
#         time.sleep(0.5)
        
#         # 创建全屏覆盖窗口
#         self.create_overlay()
        
#         # 绑定鼠标事件
#         self.overlay.bind("<Button-1>", self.on_selection_start)
#         self.overlay.bind("<B1-Motion>", self.on_selection_drag)
#         self.overlay.bind("<ButtonRelease-1>", self.on_selection_end)

#     def create_overlay(self):
#         """创建全屏覆盖窗口"""
#         self.overlay = tk.Toplevel(self.root)
#         self.overlay.attributes('-fullscreen', True)
#         self.overlay.attributes('-alpha', 0.3)  # 半透明
#         self.overlay.configure(bg='black')
#         self.overlay.overrideredirect(True)  # 无边框
        
#         # 创建画布用于绘制选择区域
#         self.canvas = tk.Canvas(self.overlay, bg='black', highlightthickness=0)
#         self.canvas.pack(fill=tk.BOTH, expand=True)
        
#         # 绑定退出键
#         self.overlay.bind("<Escape>", lambda e: self.cancel_selection())

#     def on_selection_start(self, event):
#         """处理选择开始事件"""
#         self.selection_start = (event.x, event.y)
#         self.selection_rect = self.canvas.create_rectangle(
#             event.x, event.y, event.x, event.y, outline='red', width=2
#         )

#     def on_selection_drag(self, event):
#         """处理选择拖动事件"""
#         if self.selection_start:
#             x1, y1 = self.selection_start
#             x2, y2 = event.x, event.y
            
#             # 更新选择矩形
#             self.canvas.coords(self.selection_rect, x1, y1, x2, y2)

#     def on_selection_end(self, event):
#         """处理选择结束事件"""
#         self.selection_end = (event.x, event.y)
        
#         # 计算选择区域
#         x1, y1 = self.selection_start
#         x2, y2 = self.selection_end
        
#         # 确保坐标正确
#         x_start, x_end = min(x1, x2), max(x1, x2)
#         y_start, y_end = min(y1, y2), max(y1, y2)
        
#         # 关闭覆盖窗口
#         self.overlay.destroy()
        
#         # 恢复主窗口
#         self.root.deiconify()
        
#         # 创建半透明窗口
#         if x_end - x_start > 10 and y_end - y_start > 10:  # 确保区域足够大
#             self.create_transparent_window(x_start, y_start, x_end, y_end)
#         else:
#             messagebox.showwarning("警告", "选择的区域太小，请重新选择")
#             self.status_var.set("就绪")

#     def cancel_selection(self):
#         """取消选择"""
#         if self.overlay:
#             self.overlay.destroy()
#         self.root.deiconify()
#         self.status_var.set("选择已取消")

#     def create_transparent_window(self, x1, y1, x2, y2):
#         """创建半透明窗口"""
#         width = x2 - x1
#         height = y2 - y1
        
#         # 创建半透明窗口
#         self.selection_window = tk.Toplevel(self.root)
#         self.selection_window.geometry(f"{width}x{height}+{x1}+{y1}")
#         self.selection_window.overrideredirect(True)  # 无边框
        
#         # 设置透明度 (0.0 完全透明, 1.0 完全不透明)
#         transparency_value = self.transparency.get() / 100.0
#         self.selection_window.attributes('-alpha', transparency_value)
#         self.original_transparency = transparency_value  # 保存原始透明度
        
#         # 创建绿色边框
#         frame = ttk.Frame(self.selection_window, borderwidth=2, relief="solid")
#         frame.configure(style="Green.TFrame")
#         frame.pack(fill=tk.BOTH, expand=True)
        
#         # 配置绿色边框样式
#         self.style.configure("Green.TFrame", bordercolor="green", background="")
        
#         # 绑定窗口拖动事件
#         frame.bind("<Button-1>", self.on_drag_start)
#         frame.bind("<B1-Motion>", self.on_drag_motion)
#         frame.bind("<ButtonRelease-1>", self.on_drag_end)
        
#         # 创建操作按钮工具栏
#         self.create_control_panel(x1, y1, width, height)
        
#         # 绑定窗口移动事件，用于更新工具栏位置
#         self.selection_window.bind("<Configure>", self.on_window_configure)
        
#         # 开始跟踪目标窗口
#         self.find_target_window()
#         self.start_tracking()
        
#         self.status_var.set(f"半透明窗口已创建，跟踪 '{self.target_window}' 窗口")

#     def create_control_panel(self, x, y, win_width, win_height):
#         """创建操作按钮工具栏"""
#         # 计算工具栏宽度 (根据按钮数量和内容动态调整)
#         button_widths = [80, 80, 80, 60]  # 采集、置顶、固定、关闭按钮的估计宽度
#         padding = 20  # 左右边距
#         panel_width = sum(button_widths) + padding * 2
#         panel_height = 40
        
#         # 工具栏位置计算 (位于窗口右下方，相隔50像素)
#         panel_x = x + win_width + 50
#         panel_y = y + win_height - panel_height
        
#         # 创建工具栏窗口
#         self.control_panel = tk.Toplevel(self.root)
#         self.control_panel.geometry(f"{panel_width}x{panel_height}+{panel_x}+{panel_y}")
#         self.control_panel.overrideredirect(True)  # 无边框
#         self.control_panel.attributes('-topmost', True)  # 始终置顶
        
#         # 设置工具栏样式
#         panel_frame = ttk.Frame(self.control_panel, padding="5")
#         panel_frame.pack(fill=tk.BOTH, expand=True)
        
#         # 添加采集按钮
#         self.capture_btn = ttk.Button(
#             panel_frame,
#             text="采集",
#             width=8,
#             command=self.toggle_capture_mode
#         )
#         self.capture_btn.pack(side=tk.RIGHT, padx=2)
        
#         # 添加关闭按钮
#         close_btn = ttk.Button(
#             panel_frame,
#             text="关闭",
#             width=8,
#             command=self.close_transparent_window
#         )
#         close_btn.pack(side=tk.RIGHT, padx=2)
        
#         # 添加图钉按钮
#         self.pin_var = tk.StringVar(value="固定")
#         pin_btn = ttk.Button(
#             panel_frame,
#             textvariable=self.pin_var,
#             width=8,
#             command=self.toggle_pin
#         )
#         pin_btn.pack(side=tk.RIGHT, padx=2)
        
#         # 添加置顶按钮
#         self.top_var = tk.StringVar(value="置顶")
#         top_btn = ttk.Button(
#             panel_frame,
#             textvariable=self.top_var,
#             width=8,
#             command=self.toggle_topmost
#         )
#         top_btn.pack(side=tk.RIGHT, padx=2)

#     def on_window_configure(self, event):
#         """窗口位置或大小改变时更新工具栏位置"""
#         if self.control_panel and event.widget == self.selection_window:
#             # 获取窗口当前位置和大小
#             x = self.selection_window.winfo_x()
#             y = self.selection_window.winfo_y()
#             width = self.selection_window.winfo_width()
#             height = self.selection_window.winfo_height()
            
#             # 更新工具栏位置
#             panel_width = self.control_panel.winfo_width()
#             panel_height = 40
#             panel_x = x + width + 50
#             panel_y = y + height - panel_height
            
#             self.control_panel.geometry(f"{panel_width}x{panel_height}+{panel_x}+{panel_y}")
            
#             # 如果采集模式开启，更新虚线框位置
#             if self.capture_mode and self.dashed_box:
#                 self.update_dashed_box()

#     def on_drag_start(self, event):
#         """开始拖动窗口"""
#         if not self.pinned:  # 固定状态下不能拖动
#             self.dragging = True
#             self.offset_x = event.x
#             self.offset_y = event.y

#     def on_drag_motion(self, event):
#         """拖动窗口过程中"""
#         if self.dragging:
#             x = self.selection_window.winfo_pointerx() - self.offset_x - self.root.winfo_rootx()
#             y = self.selection_window.winfo_pointery() - self.offset_y - self.root.winfo_rooty()
#             self.selection_window.geometry(f"+{x}+{y}")

#     def on_drag_end(self, event):
#         """结束拖动窗口"""
#         self.dragging = False

#     def toggle_pin(self):
#         """切换窗口固定状态"""
#         self.pinned = not self.pinned
#         if self.pinned:
#             self.pin_var.set("解锁")
#             self.status_var.set("窗口已固定")
#         else:
#             self.pin_var.set("固定")
#             self.status_var.set("窗口可拖动")

#     def toggle_topmost(self):
#         """切换窗口置顶状态"""
#         self.always_on_top = not self.always_on_top
#         if self.always_on_top:
#             self.top_var.set("取消置顶")
#             self.selection_window.attributes('-topmost', True)
#             self.control_panel.attributes('-topmost', True)
#             if self.dashed_box:
#                 self.dashed_box.attributes('-topmost', True)
#             self.status_var.set(f"窗口始终置顶，跟踪 '{self.target_window}' 窗口")
#         else:
#             self.top_var.set("置顶")
#             self.selection_window.attributes('-topmost', False)
#             self.control_panel.attributes('-topmost', False)
#             if self.dashed_box:
#                 self.dashed_box.attributes('-topmost', False)
#             self.status_var.set(f"窗口不再置顶，跟踪 '{self.target_window}' 窗口")

#     def find_target_window(self):
#         """查找目标窗口句柄"""
#         def callback(hwnd, extra):
#             if win32gui.IsWindowVisible(hwnd):
#                 window_title = win32gui.GetWindowText(hwnd)
#                 if self.target_window.lower() in window_title.lower():
#                     extra.append(hwnd)
#             return True

#         windows = []
#         win32gui.EnumWindows(callback, windows)
        
#         if windows:
#             self.target_hwnd = windows[0]
#             window_title = win32gui.GetWindowText(self.target_hwnd)
#             self.status_var.set(f"已找到目标窗口: {window_title}")
#         else:
#             self.status_var.set(f"未找到包含 '{self.target_window}' 的窗口")
#             self.target_hwnd = None

#     def start_tracking(self):
#         """开始跟踪目标窗口"""
#         if self.tracking_thread and self.tracking_thread.is_alive():
#             self.stop_tracking.set()
#             self.tracking_thread.join()
        
#         self.stop_tracking.clear()
#         self.tracking_thread = threading.Thread(target=self.track_window, daemon=True)
#         self.tracking_thread.start()

#     def track_window(self):
#         """跟踪目标窗口位置的线程函数"""
#         while not self.stop_tracking.is_set() and not self.closing:
#             if self.target_hwnd and win32gui.IsWindow(self.target_hwnd):
#                 try:
#                     # 获取目标窗口位置
#                     rect = win32gui.GetWindowRect(self.target_hwnd)
#                     target_x, target_y = rect[0], rect[1]
                    
#                     # 获取当前窗口位置
#                     current_x = self.selection_window.winfo_x()
#                     current_y = self.selection_window.winfo_y()
                    
#                     # 计算窗口位置偏移量
#                     if hasattr(self, 'last_target_x') and hasattr(self, 'last_target_y'):
#                         dx = target_x - self.last_target_x
#                         dy = target_y - self.last_target_y
                        
#                         # 如果目标窗口移动了，跟随移动
#                         if dx != 0 or dy != 0 and not self.pinned:
#                             new_x = current_x + dx
#                             new_y = current_y + dy
#                             self.root.after(0, lambda: self.selection_window.geometry(f"+{new_x}+{new_y}"))
                    
#                     # 保存当前目标窗口位置
#                     self.last_target_x = target_x
#                     self.last_target_y = target_y
                    
#                 except Exception as e:
#                     if not self.closing:
#                         print(f"跟踪窗口时出错: {e}")
            
#             # 检查目标窗口是否关闭
#             if self.target_hwnd and not win32gui.IsWindow(self.target_hwnd):
#                 if not self.closing:
#                     self.status_var.set(f"目标窗口 '{self.target_window}' 已关闭")
#                     self.target_hwnd = None
#                     self.find_target_window()
            
#             time.sleep(0.1)  # 减少CPU使用率

#     def toggle_capture_mode(self):
#         """切换采集模式"""
#         if not self.capture_mode:
#             self.capture_mode = True
#             self.status_var.set("采集模式已开启")
#             self.create_dashed_box()
#             self.start_box_animation()
            
#             # 启动截图线程
#             threading.Thread(target=self.capture_and_save, daemon=True).start()
#         else:
#             # 用户手动关闭采集模式
#             self.status_var.set("采集模式已关闭")
#             self.remove_dashed_box()
#             if self.box_thread and self.box_thread.is_alive():
#                 self.box_thread.join()
            
#             # 恢复原始透明度
#             if self.selection_window:
#                 self.selection_window.attributes('-alpha', self.original_transparency)
                
#             self.capture_mode = False

#     def capture_and_save(self):
#         """截图并保存到Download目录"""
#         try:
#             # 等待一小段时间，确保绿色框完全显示
#             time.sleep(0.5)
            
#             # 获取选择区域的位置和大小
#             x = self.selection_window.winfo_x()
#             y = self.selection_window.winfo_y()
#             width = self.selection_window.winfo_width()
#             height = self.selection_window.winfo_height()
            
#             # 隐藏半透明窗口以便截图
#             self.root.after(0, lambda: self.selection_window.attributes('-alpha', 0))
#             time.sleep(0.1)  # 等待窗口完全隐藏
            
#             # 截图
#             screenshot = pyautogui.screenshot(region=(x, y, width, height))
            
#             # 恢复半透明窗口可见性
#             self.root.after(0, lambda: self.selection_window.attributes('-alpha', self.original_transparency))
            
#             # 创建Download目录（如果不存在）
#             download_dir = os.path.join(str(Path.home()), "Downloads", "屏幕截图")
#             os.makedirs(download_dir, exist_ok=True)
            
#             # 生成文件名（带时间戳）
#             timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
#             filename = f"截图_{timestamp}.png"
#             file_path = os.path.join(download_dir, filename)
            
#             # 保存截图
#             screenshot.save(file_path)
            
#             # 更新状态
#             self.root.after(0, lambda: self.status_var.set(f"截图已保存到: {file_path}"))
            
#             # 开始倒计时
#             self.capture_countdown = 3
#             #self.capture_countdown = 3 默认3秒
#             self.update_countdown()
            
#         except Exception as e:
#             self.root.after(0, lambda: self.status_var.set(f"截图失败: {str(e)}"))
#             # 关闭采集模式
#             self.root.after(0, self.toggle_capture_mode)

#     def update_countdown(self):
#         """更新倒计时显示"""
#         if self.capture_countdown > 0:
#             self.capture_btn.configure(text=f"采集 ({self.capture_countdown})")
#             self.capture_countdown -= 1
#             self.countdown_timer = self.root.after(1000, self.update_countdown)
#         else:
#             # 倒计时结束，关闭采集模式
#             self.capture_btn.configure(text="采集")
#             self.root.after(0, self.toggle_capture_mode)

#     def create_dashed_box(self):
#         """创建沿边旋转的矩形框窗口"""
#         if self.selection_window:
#             # 获取当前窗口位置和大小
#             x = self.selection_window.winfo_x() - self.box_offset - self.box_thickness
#             y = self.selection_window.winfo_y() - self.box_offset - self.box_thickness
#             width = self.selection_window.winfo_width() + (self.box_offset + self.box_thickness) * 2
#             height = self.selection_window.winfo_height() + (self.box_offset + self.box_thickness) * 2
            
#             # 创建矩形框窗口
#             self.dashed_box = tk.Toplevel(self.root)
#             self.dashed_box.geometry(f"{width}x{height}+{x}+{y}")
#             self.dashed_box.overrideredirect(True)  # 无边框
#             self.dashed_box.attributes('-alpha', 1.0)  # 完全不透明
            
#             # 设置窗口置顶属性
#             self.dashed_box.attributes('-topmost', self.always_on_top)
            
#             # 根据平台设置透明背景
#             try:
#                 if platform.system() == "Windows":
#                     # Windows系统使用特定方法
#                     hwnd = win32gui.FindWindow(None, self.dashed_box.title())
#                     win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE,
#                                           win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE) | win32con.WS_EX_LAYERED)
#                     win32gui.SetLayeredWindowAttributes(hwnd, 0x000001, 0, win32con.LWA_COLORKEY)
#                     bg_color = "#000001"  # 这个颜色将被视为透明
#                 else:
#                     # 其他系统使用默认方法
#                     bg_color = ""  # 空字符串表示系统默认透明
                    
#                 # 创建画布用于绘制矩形框
#                 self.box_canvas = tk.Canvas(
#                     self.dashed_box,
#                     bg=bg_color,
#                     highlightthickness=0
#                 )
#                 self.box_canvas.pack(fill=tk.BOTH, expand=True)
                
#                 # 绘制初始矩形框
#                 self.draw_moving_box()
                
#             except Exception as e:
#                 print(f"创建透明窗口时出错: {e}")
#                 # 回退到使用非透明背景
#                 self.box_canvas = tk.Canvas(
#                     self.dashed_box,
#                     bg="white",  # 非透明背景作为备选
#                     highlightthickness=0
#                 )
#                 self.box_canvas.pack(fill=tk.BOTH, expand=True)
                
#                 # 绘制初始矩形框
#                 self.draw_moving_box()

#     def draw_moving_box(self):
#         """绘制沿边移动的矩形框"""
#         if self.box_canvas and not self.closing:
#             # 清除之前的图形
#             self.box_canvas.delete("all")
            
#             # 获取画布尺寸
#             width = self.box_canvas.winfo_width()
#             height = self.box_canvas.winfo_height()
            
#             # 如果画布尺寸为0，使用默认值
#             if width == 0:
#                 width = self.selection_window.winfo_width() + (self.box_offset + self.box_thickness) * 2
#             if height == 0:
#                 height = self.selection_window.winfo_height() + (self.box_offset + self.box_thickness) * 2
            
#             # 绘制完整的矩形框轮廓（透明）
#             self.box_canvas.create_rectangle(
#                 self.box_thickness, self.box_thickness,
#                 width - self.box_thickness, height - self.box_thickness,
#                 outline="#000001", width=self.box_thickness
#             )
            
#             # 计算每条边的长度
#             top_length = width - self.box_thickness * 2
#             right_length = height - self.box_thickness * 2
#             bottom_length = width - self.box_thickness * 2
#             left_length = height - self.box_thickness * 2
            
#             # 根据当前进度绘制移动的绿色边框
#             if self.current_side == 0:  # 上边
#                 progress_pixels = int(top_length * self.current_progress / 100)
#                 self.box_canvas.create_line(
#                     self.box_thickness, self.box_thickness,
#                     self.box_thickness + progress_pixels, self.box_thickness,
#                     fill="green", width=self.box_thickness
#                 )
#             elif self.current_side == 1:  # 右边
#                 progress_pixels = int(right_length * self.current_progress / 100)
#                 self.box_canvas.create_line(
#                     width - self.box_thickness, self.box_thickness,
#                     width - self.box_thickness, self.box_thickness + progress_pixels,
#                     fill="green", width=self.box_thickness
#                 )
#             elif self.current_side == 2:  # 下边
#                 progress_pixels = int(bottom_length * self.current_progress / 100)
#                 self.box_canvas.create_line(
#                     width - self.box_thickness, height - self.box_thickness,
#                     width - self.box_thickness - progress_pixels, height - self.box_thickness,
#                     fill="green", width=self.box_thickness
#                 )
#             elif self.current_side == 3:  # 左边
#                 progress_pixels = int(left_length * self.current_progress / 100)
#                 self.box_canvas.create_line(
#                     self.box_thickness, height - self.box_thickness,
#                     self.box_thickness, height - self.box_thickness - progress_pixels,
#                     fill="green", width=self.box_thickness
#                 )

#     def start_box_animation(self):
#         """开始矩形框动画"""
#         if self.box_thread and self.box_thread.is_alive():
#             self.box_thread.join()
        
#         self.box_thread = threading.Thread(target=self.animate_box, daemon=True)
#         self.box_thread.start()

#     def animate_box(self):
#         """矩形框动画线程函数"""
#         while self.capture_mode and self.dashed_box and not self.closing:
#             try:
#                 # 更新当前进度
#                 self.current_progress += self.box_speed
                
#                 # 如果当前边完成，移动到下一条边
#                 if self.current_progress >= 100:
#                     self.current_progress = 0
#                     self.current_side = (self.current_side + 1) % 4
                
#                 # 在主线程中更新UI
#                 self.root.after(0, self.draw_moving_box)
                
#                 # 暂停一段时间
#                 time.sleep(0.05)
#             except Exception as e:
#                 if not self.closing:
#                     print(f"矩形框动画出错: {e}")
#                     break

#     def update_dashed_box(self):
#         """更新矩形框位置"""
#         if self.dashed_box and self.selection_window and not self.closing:
#             # 获取当前窗口位置和大小
#             x = self.selection_window.winfo_x() - self.box_offset - self.box_thickness
#             y = self.selection_window.winfo_y() - self.box_offset - self.box_thickness
#             width = self.selection_window.winfo_width() + (self.box_offset + self.box_thickness) * 2
#             height = self.selection_window.winfo_height() + (self.box_offset + self.box_thickness) * 2
            
#             # 更新矩形框窗口位置和大小
#             self.dashed_box.geometry(f"{width}x{height}+{x}+{y}")
            
#             # 重绘矩形框
#             self.draw_moving_box()

#     def remove_dashed_box(self):
#         """移除矩形框窗口"""
#         if self.dashed_box and not self.closing:
#             self.dashed_box.destroy()
#             self.dashed_box = None
#             self.box_canvas = None

#     def close_transparent_window(self):
#         """关闭半透明窗口和工具栏"""
#         # 取消任何正在进行的倒计时
#         if self.countdown_timer:
#             self.root.after_cancel(self.countdown_timer)
#             self.countdown_timer = None
            
#         self.closing = True  # 设置关闭标志
        
#         # 停止跟踪线程和矩形框动画
#         self.stop_tracking.set()
#         if self.tracking_thread and self.tracking_thread.is_alive():
#             self.tracking_thread.join(timeout=1.0)
        
#         self.capture_mode = False
#         self.remove_dashed_box()
#         if self.box_thread and self.box_thread.is_alive():
#             self.box_thread.join(timeout=1.0)
        
#         # 关闭窗口
#         if self.selection_window:
#             self.selection_window.destroy()
#             self.selection_window = None
#         if self.control_panel:
#             self.control_panel.destroy()
#             self.control_panel = None
            
#         self.dashed_box = None
        
#         self.status_var.set("半透明窗口已关闭")
#         self.closing = False  # 重置关闭标志

#     def run(self):
#         """运行应用程序"""
#         self.root.mainloop()

# if __name__ == "__main__":
#     # 确保中文显示正常
#     try:
#         import matplotlib
#         matplotlib.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
#     except:
#         pass
    
#     app = ScreenSelector()
#     app.run()    