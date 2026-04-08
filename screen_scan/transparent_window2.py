import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import pyautogui
from PIL import Image, ImageDraw, ImageGrab
import threading
import time
# 左键点击并拖动半透明窗口可以移动它
# 右键点击半透明窗口可以关闭它
# 透明度调整功能保持不变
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
        
        # 窗口拖动相关变量
        self.dragging = False
        self.offset_x = 0
        self.offset_y = 0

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
        status_label = ttk.Label(status_frame, textvariable=self.status_var)
        status_label.pack(side=tk.LEFT, padx=10, pady=5)

    def start_selection(self):
        """开始选择屏幕区域"""
        self.status_var.set("请在屏幕上拖动鼠标选择区域...")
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
        
        # 绑定关闭事件
        self.selection_window.bind("<Button-3>", lambda e: self.close_transparent_window())
        
        self.status_var.set("半透明窗口已创建，右键点击可关闭")

    def on_drag_start(self, event):
        """开始拖动窗口"""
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

    def close_transparent_window(self):
        """关闭半透明窗口"""
        if self.selection_window:
            self.selection_window.destroy()
            self.status_var.set("半透明窗口已关闭")

    def run(self):
        """运行应用程序"""
        self.root.mainloop()

if __name__ == "__main__":
    app = ScreenSelector()
    app.run()    