import tkinter as tk
from tkinter import ttk
import sys
from PIL import Image, ImageTk, ImageFilter
import ctypes
from ctypes import wintypes
from PIL import Image, ImageDraw, ImageTk
class CustomWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        
        # 设置窗口无边框，隐藏默认的标题栏和按钮
        self.overrideredirect(True)
        
        # 获取屏幕尺寸
        self.screen_width = self.winfo_screenwidth()
        self.screen_height = self.winfo_screenheight()
        
        # 窗口初始尺寸和位置
        self.width = 800
        self.height = 600
        self.x = (self.screen_width - self.width) // 2
        self.y = (self.screen_height - self.height) // 2
        
        # 设置窗口位置和大小
        self.geometry(f"{self.width}x{self.height}+{self.x}+{self.y}")
        
        # 窗口属性
        self.maximized = False
        self.transparency = 0.9  # 透明度值 (0.0-1.0)
        self.round_radius = 20   # 圆角半径
        
        # 设置窗口透明度
        self.attributes('-alpha', self.transparency)
        
        # 尝试启用毛玻璃效果 (Windows系统)
        self.setup_acrylic_effect()
        
        # 创建自定义标题栏
        self.create_title_bar()
        
        # 创建内容区域
        self.create_content_area()
        
        # 创建底部控制面板
        self.create_control_panel()
        
        # 绑定事件
        self.bind_events()
        
        # 初始设置窗口区域
        self.after(100, self.update_window_region)  # 延迟调用，确保窗口已完全创建
    
    def setup_acrylic_effect(self):
        """尝试在Windows系统上设置毛玻璃效果"""
        try:
            # 仅在Windows系统上尝试设置毛玻璃效果
            if sys.platform.startswith('win'):
                # 加载user32.dll
                user32 = ctypes.windll.user32
                
                # 获取窗口句柄
                hwnd = user32.GetActiveWindow()
                
                # 定义DWM_BLURBEHIND结构
                class DWM_BLURBEHIND(ctypes.Structure):
                    _fields_ = [
                        ('dwFlags', ctypes.c_uint),
                        ('fEnable', ctypes.c_bool),
                        ('hRgnBlur', ctypes.c_void_p),
                        ('fTransitionOnMaximized', ctypes.c_bool)
                    ]
                
                # 定义相关常量
                DWM_BB_ENABLE = 0x00000001
                
                # 创建并设置DWM_BLURBEHIND结构
                bb = DWM_BLURBEHIND()
                bb.dwFlags = DWM_BB_ENABLE
                bb.fEnable = True
                bb.hRgnBlur = 0
                bb.fTransitionOnMaximized = False
                
                # 加载dwmapi.dll并调用DwmEnableBlurBehindWindow函数
                dwmapi = ctypes.windll.dwmapi
                dwmapi.DwmEnableBlurBehindWindow(hwnd, ctypes.byref(bb))
                
                # 设置窗口背景为透明
                self.configure(bg='#000000')
                self.attributes('-transparentcolor', '#000000')
                
                print("毛玻璃效果已启用")
            else:
                print("毛玻璃效果仅支持Windows系统")
        except Exception as e:
            print(f"无法启用毛玻璃效果: {e}")
    
    def create_title_bar(self):
        # 创建标题栏框架
        self.title_bar = tk.Frame(self, bg="#333333", height=30)
        self.title_bar.pack(fill="x")
        
        # 标题标签
        self.title_label = tk.Label(self.title_bar, text="自定义窗口", bg="#333333", fg="white", 
                                   font=("Arial", 10, "bold"))
        self.title_label.pack(side="left", padx=10, pady=5)
        
        # 按钮框架
        self.buttons_frame = tk.Frame(self.title_bar, bg="#333333")
        self.buttons_frame.pack(side="right", padx=5, pady=5)
        
        # 最小化按钮
        self.minimize_button = tk.Button(self.buttons_frame, text="_", bg="#333333", fg="white", 
                                        width=2, height=0, relief="flat",
                                        command=self.minimize_window)
        self.minimize_button.pack(side="left")
        
        # 最大化/还原按钮
        self.maximize_button = tk.Button(self.buttons_frame, text="□", bg="#333333", fg="white", 
                                        width=2, height=0, relief="flat",
                                        command=self.toggle_maximize)
        self.maximize_button.pack(side="left")
        
        # 关闭按钮
        self.close_button = tk.Button(self.buttons_frame, text="×", bg="#333333", fg="white", 
                                     width=2, height=0, relief="flat",
                                     command=self.close_window)
        self.close_button.pack(side="left")
    
    def create_content_area(self):
        # 创建内容区域框架
        self.content_area = tk.Frame(self, bg="#f0f0f0")
        self.content_area.pack(fill="both", expand=True)
        
        # 添加一些示例内容
        self.label = tk.Label(self.content_area, text="这是一个自定义窗口", font=("Arial", 16))
        self.label.pack(pady=50)
        
        self.button = ttk.Button(self.content_area, text="点击按钮", command=self.button_clicked)
        self.button.pack(pady=20)
    
    def create_control_panel(self):
        # 创建控制面板
        control_panel = tk.Frame(self, bg="#e0e0e0", height=40)
        control_panel.pack(fill="x", side="bottom")
        
        # 透明度调整
        tk.Label(control_panel, text="透明度:", bg="#e0e0e0").pack(side="left", padx=10)
        transparency_scale = tk.Scale(control_panel, from_=0.1, to=1.0, resolution=0.1, 
                                     orient="horizontal", length=100, bg="#e0e0e0",
                                     command=self.set_transparency)
        transparency_scale.set(self.transparency)
        transparency_scale.pack(side="left", padx=5)
        
        # 圆角调整
        tk.Label(control_panel, text="圆角半径:", bg="#e0e0e0").pack(side="left", padx=10)
        radius_scale = tk.Scale(control_panel, from_=0, to=50, orient="horizontal", 
                               length=100, bg="#e0e0e0", command=self.set_round_radius)
        radius_scale.set(self.round_radius)
        radius_scale.pack(side="left", padx=5)
    
    def bind_events(self):
        # 绑定标题栏拖动事件
        self.title_bar.bind("<Button-1>", self.start_drag)
        self.title_bar.bind("<B1-Motion>", self.on_drag)
        
        # 绑定按钮悬停效果
        self.minimize_button.bind("<Enter>", lambda e: self.minimize_button.config(bg="#555555"))
        self.minimize_button.bind("<Leave>", lambda e: self.minimize_button.config(bg="#333333"))
        
        self.maximize_button.bind("<Enter>", lambda e: self.maximize_button.config(bg="#555555"))
        self.maximize_button.bind("<Leave>", lambda e: self.maximize_button.config(bg="#333333"))
        
        self.close_button.bind("<Enter>", lambda e: self.close_button.config(bg="#e74c3c"))
        self.close_button.bind("<Leave>", lambda e: self.close_button.config(bg="#333333"))
    
    def start_drag(self, event):
        # 记录鼠标按下的位置
        self.x = event.x
        self.y = event.y
        # 获取窗口当前位置
        self.current_x = self.winfo_x()
        self.current_y = self.winfo_y()
    
    def on_drag(self, event):
        # 如果窗口处于最大化状态，拖动时先还原窗口
        if self.maximized:
            self.toggle_maximize()
            # 重新计算鼠标相对位置
            self.x = event.x
            self.y = event.y
            self.current_x = self.winfo_x()
            self.current_y = self.winfo_y()
            return
        
        # 获取鼠标在屏幕上的绝对位置
        x, y = self.winfo_pointerxy()
        
        # 计算新的窗口位置
        new_x = x - self.x
        new_y = y - self.y
        
        # 移动窗口
        self.geometry(f"+{new_x}+{new_y}")
        
        # 确保窗口保持在最上层
        self.lift()
    
    def minimize_window(self):
        # 最小化窗口
        self.iconify()
    
    def toggle_maximize(self):
        if not self.maximized:
            # 保存当前窗口状态
            self.normal_geometry = self.geometry()
            
            # 最大化窗口
            self.geometry(f"{self.screen_width}x{self.screen_height}+0+0")
            self.maximize_button.config(text="🗗")  # 更改按钮文本为还原符号
            
            # 最大化时不使用圆角
            self.round_radius = 0
            self.update_window_region()
        else:
            # 还原窗口
            self.geometry(self.normal_geometry)
            self.maximize_button.config(text="□")  # 更改按钮文本为最大化符号
            
            # 还原默认圆角
            self.round_radius = 20
            self.update_window_region()
        
        # 切换最大化状态
        self.maximized = not self.maximized
    
    def close_window(self):
        # 关闭窗口
        self.destroy()
        sys.exit()
    
    def button_clicked(self):
        # 按钮点击事件处理
        print("按钮被点击了!")
    
    def set_transparency(self, value):
        """设置窗口透明度"""
        self.transparency = float(value)
        self.attributes('-alpha', self.transparency)
    
    def set_round_radius(self, value):
        """设置窗口圆角半径"""
        self.round_radius = int(value)
        self.update_window_region()

        
    def update_window_region(self):
        """使用PIL绘制圆角窗口效果"""
        try:
            # 获取窗口当前尺寸
            width = self.winfo_width()
            height = self.winfo_height()
            
            if width <= 1 or height <= 1:
                return  # 窗口太小，暂不处理
            
            # 创建一个与窗口大小相同的透明图像
            mask = Image.new('L', (width, height), 0)
            draw = ImageDraw.Draw(mask)
            
            # 绘制圆角矩形
            radius = self.round_radius
            draw.ellipse((0, 0, radius*2, radius*2), fill=255)  # 左上角
            draw.ellipse((width-radius*2, 0, width, radius*2), fill=255)  # 右上角
            draw.ellipse((0, height-radius*2, radius*2, height), fill=255)  # 左下角
            draw.ellipse((width-radius*2, height-radius*2, width, height), fill=255)  # 右下角
            
            draw.rectangle((radius, 0, width-radius, height), fill=255)  # 上下边
            draw.rectangle((0, radius, width, height-radius), fill=255)  # 左右边
            
            # 将PIL图像转换为Tkinter可用的格式
            mask_tk = ImageTk.PhotoImage(mask)
            
            # 创建一个标签用于显示遮罩
            if not hasattr(self, 'mask_label'):
                self.mask_label = tk.Label(self, bg='#000000')
                self.mask_label.place(x=0, y=0, relwidth=1, relheight=1)
            
            # 设置标签图像
            self.mask_label.config(image=mask_tk)
            self.mask_label.image = mask_tk
            
            # 设置窗口透明色
            self.attributes('-transparentcolor', '#000000')
            
        except Exception as e:
            print(f"无法设置圆角窗口: {e}")
    # def update_window_region(self):
    #     """更新窗口区域以实现圆角效果"""
    #     try:
    #         if sys.platform.startswith('win'):
    #             # 仅在Windows系统上实现圆角
    #             hwnd = self.winfo_id()  # 获取窗口句柄
                
    #             # 加载所需的Windows API函数
    #             gdi32 = ctypes.windll.gdi32
    #             user32 = ctypes.windll.user32
                
    #             # 定义HWND类型
    #             HWND = ctypes.c_void_p
                
    #             # 明确指定CreateRoundRectRgn的返回类型为HANDLE
    #             CreateRoundRectRgn = gdi32.CreateRoundRectRgn
    #             CreateRoundRectRgn.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    #             CreateRoundRectRgn.restype = ctypes.c_void_p
                
    #             # 明确指定SetWindowRgn的参数类型
    #             SetWindowRgn = user32.SetWindowRgn
    #             SetWindowRgn.argtypes = [HWND, ctypes.c_void_p, ctypes.c_bool]
    #             SetWindowRgn.restype = ctypes.c_int
                
    #             # 获取窗口当前尺寸
    #             # 确保尺寸为正值，避免负值导致的错误
    #             width = max(1, self.winfo_width())
    #             height = max(1, self.winfo_height())
                
    #             # 创建圆角区域
    #             region = CreateRoundRectRgn(0, 0, width, height, self.round_radius, self.round_radius)
                
    #             # 设置窗口区域
    #             if region:
    #                 SetWindowRgn(hwnd, region, True)
    #                 # 释放区域资源
    #                 gdi32.DeleteObject(region)
    #     except Exception as e:
    #      print(f"无法设置圆角窗口: {e}")
    # def update_window_region(self):
    #     """更新窗口区域以实现圆角效果"""
    #     try:
    #         if sys.platform.startswith('win'):
    #             # 仅在Windows系统上实现圆角
    #             hwnd = self.winfo_id()  # 获取窗口句柄
                
    #             # 加载所需的Windows API函数
    #             gdi32 = ctypes.windll.gdi32
    #             user32 = ctypes.windll.user32
                
    #             # 明确指定CreateRoundRectRgn的返回类型为HANDLE
    #             CreateRoundRectRgn = gdi32.CreateRoundRectRgn
    #             CreateRoundRectRgn.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    #             CreateRoundRectRgn.restype = ctypes.c_void_p
                
    #             # 明确指定SetWindowRgn的参数类型
    #             SetWindowRgn = user32.SetWindowRgn
    #             SetWindowRgn.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_bool]
    #             SetWindowRgn.restype = ctypes.c_int
                
    #             # 获取窗口当前尺寸
    #             width = self.winfo_width()
    #             height = self.winfo_height()
                
    #             # 创建圆角区域
    #             region = CreateRoundRectRgn(0, 0, width, height, self.round_radius, self.round_radius)
                
    #             # 设置窗口区域
    #             if region:
    #                 SetWindowRgn(hwnd, region, True)
    #                 # 释放区域资源
    #                 gdi32.DeleteObject(region)
    #     except Exception as e:
    #         print(f"无法设置圆角窗口: {e}")
    # def update_window_region(self):
    #     """更新窗口区域以实现圆角效果"""
    #     try:
    #         if sys.platform.startswith('win'):
    #             # 仅在Windows系统上实现圆角
    #             hwnd = self.winfo_id()  # 获取窗口句柄
                
    #             # 加载所需的Windows API函数
    #             windll = ctypes.windll.user32
                
    #             # 创建圆角矩形区域
    #             CreateRoundRectRgn = ctypes.windll.gdi32.CreateRoundRectRgn
    #             CreateRoundRectRgn.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    #             CreateRoundRectRgn.restype = ctypes.c_void_p
                
    #             # 获取窗口当前尺寸
    #             width = self.winfo_width()
    #             height = self.winfo_height()
                
    #             # 创建圆角区域
    #             region = CreateRoundRectRgn(0, 0, width, height, self.round_radius, self.round_radius)
                
    #             # 设置窗口区域
    #             windll.SetWindowRgn(hwnd, region, True)
                
    #             # 释放区域资源
    #             ctypes.windll.gdi32.DeleteObject(region)
    #     except Exception as e:
    #         print(f"无法设置圆角窗口: {e}")


if __name__ == "__main__":
    # 确保中文显示正常
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
    
    app = CustomWindow()
    app.mainloop()    