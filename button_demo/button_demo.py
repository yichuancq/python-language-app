import tkinter as tk
from tkinter import ttk
import random
from typing import Tuple

class ButtonDemoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("40种不同风格的按钮演示")
        self.root.geometry("1000x800")
        
        # 创建主框架
        main_frame = ttk.Frame(root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建按钮容器
        self.button_frame = ttk.LabelFrame(main_frame, text="按钮演示区", padding="10")
        self.button_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建滚动条
        scrollbar = ttk.Scrollbar(self.button_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 创建画布
        self.canvas = tk.Canvas(self.button_frame, yscrollcommand=scrollbar.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 配置滚动条
        scrollbar.config(command=self.canvas.yview)
        
        # 创建按钮网格框架
        self.grid_frame = ttk.Frame(self.canvas)
        self.canvas_frame = self.canvas.create_window((0, 0), window=self.grid_frame, anchor=tk.NW)
        
        # 绑定事件
        self.grid_frame.bind("<Configure>", self.on_frame_configure)
        self.canvas.bind("<Configure>", self.on_canvas_configure)
        
        # 生成40种不同风格的按钮
        self.create_buttons()
        
        # 状态栏
        status_bar = ttk.Label(root, text="点击按钮查看效果", relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def on_frame_configure(self, event):
        """当按钮框架大小改变时，更新画布的滚动区域"""
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def on_canvas_configure(self, event):
        """当画布大小改变时，调整按钮框架的宽度"""
        self.canvas.itemconfig(self.canvas_frame, width=event.width)
    
    def create_buttons(self):
        """创建40种不同风格的按钮"""
        styles = self.generate_button_styles()
        
        # 计算网格的行列数
        cols = 4
        rows = (len(styles) + cols - 1) // cols
        
        for i, (style_name, config) in enumerate(styles.items()):
            row, col = divmod(i, cols)
            bg_color, fg_color, hover_bg, hover_fg, rounded = config
            
            # 创建按钮
            btn = ttk.Button(
                self.grid_frame, 
                text=f"按钮 {i+1}",
                width=20,
                command=lambda s=style_name: self.button_clicked(s)
            )
            btn.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
            
            # 配置按钮样式
            self.configure_button_style(style_name, bg_color, fg_color, hover_bg, hover_fg, rounded)
            
            # 应用样式
            btn.configure(style=style_name)
        
        # 设置网格权重，使按钮均匀分布
        for i in range(rows):
            self.grid_frame.grid_rowconfigure(i, weight=1)
        for i in range(cols):
            self.grid_frame.grid_columnconfigure(i, weight=1)
    
    def generate_button_styles(self) -> dict:
        """生成40种不同的按钮样式配置"""
        styles = {}
        
        # 基础颜色方案 - 确保悬停前景色与背景色不同
        base_colors = [
            ("#3498db", "#ffffff", "#2980b9", "#f0f0f0", False),  # 蓝色
            ("#e74c3c", "#ffffff", "#c0392b", "#f5f5f5", False),  # 红色
            ("#2ecc71", "#ffffff", "#27ae60", "#f8f8f8", False),  # 绿色
            ("#f39c12", "#ffffff", "#e67e22", "#fafafa", False),  # 橙色
            ("#9b59b6", "#ffffff", "#8e44ad", "#fefefe", False),  # 紫色
            ("#34495e", "#ffffff", "#2c3e50", "#eeeeee", False),  # 深蓝色
            ("#1abc9c", "#ffffff", "#16a085", "#f2f2f2", False),  # 青色
            ("#d35400", "#ffffff", "#a04000", "#f9f9f9", False),  # 棕色
            ("#f1c40f", "#000000", "#f39c12", "#111111", False),  # 黄色
            ("#ecf0f1", "#000000", "#bdc3c7", "#222222", False),  # 浅灰色
            ("#95a5a6", "#000000", "#7f8c8d", "#333333", False),  # 灰色
            ("#e67e22", "#ffffff", "#d35400", "#fcfcfc", True),   # 橙色2 - 圆角
            ("#8e44ad", "#ffffff", "#9b59b6", "#fdfdfd", True),   # 紫色2 - 圆角
            ("#27ae60", "#ffffff", "#2ecc71", "#fbfbfb", True),   # 绿色2 - 圆角
            ("#c0392b", "#ffffff", "#e74c3c", "#fefefe", True),   # 红色2 - 圆角
            ("#2980b9", "#ffffff", "#3498db", "#fafafa", True),   # 蓝色2 - 圆角
        ]
        
        # 添加基础颜色方案
        for i, colors in enumerate(base_colors):
            styles[f"Base{i+1}.TButton"] = colors
        
        # 生成25种随机颜色方案
        for i in range(25):
            bg_color = self.generate_random_color()
            fg_color = self.get_contrast_color(bg_color)
            
            # 生成悬停颜色（比背景色深或浅）
            hover_bg = self.generate_hover_color(bg_color)
            
            # 确保悬停前景色与背景色不同
            hover_fg_options = ["#ffffff", "#000000"]
            if fg_color in hover_fg_options:
                hover_fg_options.remove(fg_color)  # 移除与当前前景色相同的选项
            hover_fg = random.choice(hover_fg_options)  # 从剩余选项中选择
            
            # 随机决定是否为圆角
            rounded = random.choice([True, False])
            
            styles[f"Random{i+1}.TButton"] = (bg_color, fg_color, hover_bg, hover_fg, rounded)
        
        return styles
    
    def generate_random_color(self) -> str:
        """生成随机颜色"""
        r = random.randint(0, 255)
        g = random.randint(0, 255)
        b = random.randint(0, 255)
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def get_contrast_color(self, bg_color: str) -> str:
        """根据背景色获取对比明显的前景色（黑色或白色）"""
        # 移除#号
        color = bg_color.lstrip('#')
        r, g, b = tuple(int(color[i:i+2], 16) for i in (0, 2, 4))
        
        # 计算亮度
        luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
        
        # 如果亮度大于0.5，使用黑色，否则使用白色
        return "#000000" if luminance > 0.5 else "#ffffff"
    
    def generate_hover_color(self, bg_color: str) -> str:
        """生成按钮悬停时的颜色"""
        # 移除#号
        color = bg_color.lstrip('#')
        r, g, b = tuple(int(color[i:i+2], 16) for i in (0, 2, 4))
        
        # 判断颜色是亮色还是暗色
        luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
        
        # 亮色变深，暗色变亮
        if luminance > 0.5:
            # 变深15%
            r = max(0, r - int(r * 0.15))
            g = max(0, g - int(g * 0.15))
            b = max(0, b - int(b * 0.15))
        else:
            # 变亮15%
            r = min(255, r + int((255 - r) * 0.15))
            g = min(255, g + int((255 - g) * 0.15))
            b = min(255, b + int((255 - b) * 0.15))
        
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def configure_button_style(self, style_name: str, bg_color: str, fg_color: str, hover_bg: str, hover_fg: str, rounded: bool):
        """配置按钮样式"""
        style = ttk.Style()
        
        # 配置普通状态
        style.configure(
            style_name,
            background=bg_color,
            foreground=fg_color,
            borderwidth=1,
            relief=tk.RAISED
        )
        
        # 配置悬停状态
        style.map(
            style_name,
            background=[('active', hover_bg)],
            foreground=[('active', hover_fg)],
            relief=[('active', tk.RAISED)]
        )
        
        # 设置圆角（使用ttk.Style的theme_create和theme_settings）
        # 注意：tkinter的原生ttk不直接支持圆角，但可以通过自定义主题来模拟
        if rounded:
            # 创建自定义主题
            if not hasattr(self, 'rounded_theme_created'):
                self.rounded_theme_created = True
                style.theme_create(
                    "rounded", 
                    parent="alt", 
                    settings={
                        "TButton": {
                            "configure": {
                                "borderwidth": 0,
                                "padding": 8,
                                "font": ("Arial", 10)
                            }
                        }
                    }
                )
                style.theme_use("rounded")
    
    def button_clicked(self, style_name: str):
        """按钮点击事件处理"""
        print(f"按钮 {style_name} 被点击")

if __name__ == "__main__":
    root = tk.Tk()
    app = ButtonDemoApp(root)
    root.mainloop()