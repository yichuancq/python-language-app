import tkinter as tk
from tkinter import ttk
import random
from typing import Tuple

class ButtonDemoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("40种不同风格的按钮演示")
        self.root.geometry("1000x800")
        
        # 确保中文正常显示
        self.font_family = "SimHei"
        
        # 定义可用的皮肤
        self.skins = {
            "默认": {
                "bg_color": "#f0f0f0",
                "title_color": "#333333",
                "frame_color": "#ffffff",
                "text_color": "#333333",
                "status_bg": "#e0e0e0",
                "base_style": "Base1.TButton"
            },
            "蓝色": {
                "bg_color": "#e6f2ff",
                "title_color": "#1a5276",
                "frame_color": "#ffffff",
                "text_color": "#1a5276",
                "status_bg": "#d4e6f1",
                "base_style": "Base1.TButton"
            },
            "红色": {
                "bg_color": "#ffe6e6",
                "title_color": "#990000",
                "frame_color": "#ffffff",
                "text_color": "#990000",
                "status_bg": "#ffcccc",
                "base_style": "Base2.TButton"
            },
            "绿色": {
                "bg_color": "#e6ffe6",
                "title_color": "#006600",
                "frame_color": "#ffffff",
                "text_color": "#006600",
                "status_bg": "#ccffcc",
                "base_style": "Base3.TButton"
            },
            "紫色": {
                "bg_color": "#f2e6ff",
                "title_color": "#6600cc",
                "frame_color": "#ffffff",
                "text_color": "#6600cc",
                "status_bg": "#e6ccff",
                "base_style": "Base5.TButton"
            },
            "橙色": {
                "bg_color": "#fff6e6",
                "title_color": "#e67e22",
                "frame_color": "#ffffff",
                "text_color": "#e67e22",
                "status_bg": "#ffe6cc",
                "base_style": "Base4.TButton"
            }
        }
        
        # 当前皮肤
        self.current_skin = "默认"
        
        # 创建主框架
        self.main_frame = ttk.Frame(root, padding="20")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建皮肤选择区域
        self.create_skin_selector()
        
        # 创建标题
        self.title_label = ttk.Label(
            self.main_frame, 
            text="按钮样式演示", 
            font=(self.font_family, 24, "bold"),
            padding=10
        )
        self.title_label.pack(pady=(0, 20))
        
        # 创建按钮容器
        self.button_frame = ttk.LabelFrame(
            self.main_frame, 
            text="按钮展示区", 
            padding="10",
            labelanchor="n"
        )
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
        self.status_var = tk.StringVar(value="点击按钮查看效果")
        self.status_bar = ttk.Label(
            root, 
            textvariable=self.status_var, 
            relief=tk.SUNKEN, 
            anchor=tk.W,
            padding=(10, 5)
        )
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # 应用初始皮肤
        self.apply_skin(self.current_skin)
    
    def create_skin_selector(self):
        """创建皮肤选择区域"""
        skin_frame = ttk.Frame(self.main_frame)
        skin_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(skin_frame, text="选择皮肤:", font=(self.font_family, 10, "bold")).pack(side=tk.LEFT, padx=(0, 10))
        
        for skin_name in self.skins:
            btn = ttk.Button(
                skin_frame, 
                text=skin_name, 
                width=8,
                command=lambda s=skin_name: self.change_skin(s)
            )
            btn.pack(side=tk.LEFT, padx=5)
    
    def change_skin(self, skin_name):
        """更改应用皮肤"""
        self.current_skin = skin_name
        self.apply_skin(skin_name)
        self.status_var.set(f"已切换到 {skin_name} 皮肤")
    
    def apply_skin(self, skin_name):
        """应用指定皮肤"""
        skin = self.skins[skin_name]
        
        # 应用皮肤颜色
        self.root.configure(bg=skin["bg_color"])
        self.main_frame.configure(style="Main.TFrame")
        self.button_frame.configure(style="Main.TLabelframe")
        self.title_label.configure(foreground=skin["title_color"], style="Main.TLabel")
        self.status_bar.configure(background=skin["status_bg"], style="Main.TLabel")
        
        # 配置样式
        style = ttk.Style()
        style.configure("Main.TFrame", background=skin["bg_color"])
        style.configure("Main.TLabelframe", background=skin["bg_color"], foreground=skin["text_color"])
        style.configure("Main.TLabelframe.Label", background=skin["bg_color"], foreground=skin["text_color"], font=(self.font_family, 12, "bold"))
        style.configure("Main.TLabel", background=skin["bg_color"], foreground=skin["text_color"])
        style.configure("Main.TButton", background=skin["bg_color"], foreground=skin["text_color"])
    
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
            bg_color, fg_color, hover_bg, hover_fg, rounded, shadow, gradient = config
            
            # 创建按钮
            btn = ttk.Button(
                self.grid_frame, 
                text=f"按钮 {i+1}",
                width=20,
                command=lambda s=style_name: self.button_clicked(s)
            )
            btn.grid(row=row, column=col, padx=15, pady=15, sticky="nsew")
            
            # 配置按钮样式
            self.configure_button_style(style_name, bg_color, fg_color, hover_bg, hover_fg, rounded, shadow, gradient)
            
            # 应用样式
            btn.configure(style=style_name)
            
            # 添加悬停提示
            btn.bind("<Enter>", lambda e, s=style_name: self.status_var.set(f"当前样式: {s}"))
            btn.bind("<Leave>", lambda e: self.status_var.set("点击按钮查看效果"))
        
        # 设置网格权重，使按钮均匀分布
        for i in range(rows):
            self.grid_frame.grid_rowconfigure(i, weight=1)
        for i in range(cols):
            self.grid_frame.grid_columnconfigure(i, weight=1)
    
    def generate_button_styles(self) -> dict:
        """生成40种不同的按钮样式配置"""
        styles = {}
        
        # 基础颜色方案
        base_colors = [
            ("#3498db", "#ffffff", "#2980b9", "#ffffff", True, True, False),  # 蓝色
            ("#e74c3c", "#ffffff", "#c0392b", "#ffffff", True, True, False),  # 红色
            ("#2ecc71", "#ffffff", "#27ae60", "#ffffff", True, True, False),  # 绿色
            ("#f39c12", "#ffffff", "#e67e22", "#ffffff", True, True, False),  # 橙色
            ("#9b59b6", "#ffffff", "#8e44ad", "#ffffff", True, True, False),  # 紫色
            ("#34495e", "#ffffff", "#2c3e50", "#ffffff", True, True, False),  # 深蓝色
            ("#1abc9c", "#ffffff", "#16a085", "#ffffff", True, True, False),  # 青色
            ("#d35400", "#ffffff", "#a04000", "#ffffff", True, True, False),  # 棕色
            ("#f1c40f", "#000000", "#f39c12", "#000000", True, True, False),  # 黄色
            ("#ecf0f1", "#000000", "#bdc3c7", "#000000", True, True, False),  # 浅灰色
            ("#95a5a6", "#000000", "#7f8c8d", "#000000", True, True, False),  # 灰色
            ("#e67e22", "#ffffff", "#d35400", "#ffffff", True, True, False),  # 橙色2
            ("#8e44ad", "#ffffff", "#9b59b6", "#ffffff", True, True, False),  # 紫色2
            ("#27ae60", "#ffffff", "#2ecc71", "#ffffff", True, True, False),  # 绿色2
            ("#c0392b", "#ffffff", "#e74c3c", "#ffffff", True, True, False),  # 红色2
            ("#2980b9", "#ffffff", "#3498db", "#ffffff", True, True, False),  # 蓝色2
            
            # 渐变按钮
            ("#3498db", "#ffffff", "#2980b9", "#ffffff", True, True, True),  # 蓝色渐变
            ("#e74c3c", "#ffffff", "#c0392b", "#ffffff", True, True, True),  # 红色渐变
            ("#2ecc71", "#ffffff", "#27ae60", "#ffffff", True, True, True),  # 绿色渐变
            ("#f39c12", "#ffffff", "#e67e22", "#ffffff", True, True, True),  # 橙色渐变
            ("#9b59b6", "#ffffff", "#8e44ad", "#ffffff", True, True, True),  # 紫色渐变
            
            # 圆角按钮
            ("#3498db", "#ffffff", "#2980b9", "#ffffff", True, False, False),  # 蓝色圆角
            ("#e74c3c", "#ffffff", "#c0392b", "#ffffff", True, False, False),  # 红色圆角
            ("#2ecc71", "#ffffff", "#27ae60", "#ffffff", True, False, False),  # 绿色圆角
            ("#f39c12", "#ffffff", "#e67e22", "#ffffff", True, False, False),  # 橙色圆角
            ("#9b59b6", "#ffffff", "#8e44ad", "#ffffff", True, False, False),  # 紫色圆角
        ]
        
        # 添加基础颜色方案
        for i, colors in enumerate(base_colors):
            styles[f"Base{i+1}.TButton"] = colors
        
        # 生成20种随机颜色方案
        for i in range(20):
            bg_color = self.generate_random_color()
            fg_color = self.get_contrast_color(bg_color)
            
            # 生成悬停颜色（比背景色深或浅）
            hover_bg = self.generate_hover_color(bg_color)
            
            # 确保悬停前景色与背景色不同
            hover_fg_options = ["#ffffff", "#000000"]
            if fg_color in hover_fg_options:
                hover_fg_options.remove(fg_color)  # 移除与当前前景色相同的选项
            hover_fg = random.choice(hover_fg_options)  # 从剩余选项中选择
            
            # 随机决定样式特性
            rounded = random.choice([True, False])
            shadow = random.choice([True, False])
            gradient = random.choice([True, False])
            
            styles[f"Random{i+1}.TButton"] = (bg_color, fg_color, hover_bg, hover_fg, rounded, shadow, gradient)
        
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
    
    def configure_button_style(self, style_name: str, bg_color: str, fg_color: str, hover_bg: str, hover_fg: str, rounded: bool, shadow: bool, gradient: bool):
        """配置按钮样式"""
        style = ttk.Style()
        
        # 配置普通状态
        style.configure(
            style_name,
            background=bg_color,
            foreground=fg_color,
            borderwidth=1,
            relief=tk.RAISED,
            font=(self.font_family, 10, "bold"),
            padding=8
        )
        
        # 配置悬停状态
        style.map(
            style_name,
            background=[('active', hover_bg)],
            foreground=[('active', hover_fg)],
            relief=[('pressed', tk.SUNKEN), ('active', tk.RAISED)]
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
                                "font": (self.font_family, 10, "bold")
                            }
                        }
                    }
                )
                style.theme_use("rounded")
        
        # 添加阴影效果
        if shadow and not hasattr(self, 'shadow_effect_added'):
            self.shadow_effect_added = True
            # 注意：tkinter不直接支持阴影效果，这里只能做一些基础的视觉调整
            # 可以考虑使用Canvas绘制自定义按钮来实现更复杂的效果
    
    def button_clicked(self, style_name: str):
        """按钮点击事件处理"""
        # 获取按钮样式的颜色
        styles = self.generate_button_styles()
        config = styles.get(style_name, ("#000000", "#ffffff", "#000000", "#ffffff", False, False, False))
        bg_color, fg_color, hover_bg, hover_fg, rounded, shadow, gradient = config
        
        # 根据按钮颜色智能选择匹配的皮肤
        skin_name = self.get_matching_skin(bg_color)
        self.change_skin(skin_name)
        
        # 创建一个弹出窗口显示按钮信息
        popup = tk.Toplevel(self.root)
        popup.title(f"按钮样式: {style_name}")
        popup.geometry("400x450")
        popup.configure(bg=self.skins[self.current_skin]["bg_color"])
        popup.resizable(False, False)
        
        # 添加标题
        title_label = ttk.Label(
            popup, 
            text=f"按钮样式详情 - {style_name}", 
            font=(self.font_family, 16, "bold"),
            background=self.skins[self.current_skin]["bg_color"],
            foreground=self.skins[self.current_skin]["text_color"]
        )
        title_label.pack(pady=15)
        
        # 创建信息面板
        info_frame = ttk.Frame(popup, padding="10")
        info_frame.pack(fill=tk.BOTH, expand=True, padx=20)
        
        # 显示按钮信息
        ttk.Label(info_frame, text="背景颜色:", font=(self.font_family, 10, "bold")).grid(row=0, column=0, sticky="w", pady=5)
        bg_color_label = ttk.Label(info_frame, text=bg_color, background=bg_color, foreground=fg_color, width=20)
        bg_color_label.grid(row=0, column=1, sticky="w", pady=5, padx=10)
        
        ttk.Label(info_frame, text="前景颜色:", font=(self.font_family, 10, "bold")).grid(row=1, column=0, sticky="w", pady=5)
        ttk.Label(info_frame, text=fg_color, background=self.skins[self.current_skin]["bg_color"], width=20).grid(row=1, column=1, sticky="w", pady=5, padx=10)
        
        ttk.Label(info_frame, text="悬停背景:", font=(self.font_family, 10, "bold")).grid(row=2, column=0, sticky="w", pady=5)
        hover_bg_label = ttk.Label(info_frame, text=hover_bg, background=hover_bg, foreground=hover_fg, width=20)
        hover_bg_label.grid(row=2, column=1, sticky="w", pady=5, padx=10)
        
        ttk.Label(info_frame, text="悬停前景:", font=(self.font_family, 10, "bold")).grid(row=3, column=0, sticky="w", pady=5)
        ttk.Label(info_frame, text=hover_fg, background=self.skins[self.current_skin]["bg_color"], width=20).grid(row=3, column=1, sticky="w", pady=5, padx=10)
        
        ttk.Label(info_frame, text="圆角效果:", font=(self.font_family, 10, "bold")).grid(row=4, column=0, sticky="w", pady=5)
        ttk.Label(info_frame, text="是" if rounded else "否", background=self.skins[self.current_skin]["bg_color"], width=20).grid(row=4, column=1, sticky="w", pady=5, padx=10)
        
        ttk.Label(info_frame, text="阴影效果:", font=(self.font_family, 10, "bold")).grid(row=5, column=0, sticky="w", pady=5)
        ttk.Label(info_frame, text="是" if shadow else "否", background=self.skins[self.current_skin]["bg_color"], width=20).grid(row=5, column=1, sticky="w", pady=5, padx=10)
        
        ttk.Label(info_frame, text="渐变效果:", font=(self.font_family, 10, "bold")).grid(row=6, column=0, sticky="w", pady=5)
        ttk.Label(info_frame, text="是" if gradient else "否", background=self.skins[self.current_skin]["bg_color"], width=20).grid(row=6, column=1, sticky="w", pady=5, padx=10)
        
        # 创建一个相同样式的按钮
        btn_frame = ttk.Frame(popup, padding="20")
        btn_frame.pack(fill=tk.X)
        
        ttk.Label(btn_frame, text="示例按钮:", font=(self.font_family, 10, "bold")).pack(side=tk.LEFT, padx=(0, 10))
        btn = ttk.Button(btn_frame, text="点击这里", style=style_name)
        btn.pack(side=tk.LEFT)
        
        # 关闭按钮
        close_btn = ttk.Button(
            popup, 
            text="关闭", 
            command=popup.destroy,
            style=self.skins[self.current_skin]["base_style"]
        )
        close_btn.pack(pady=20)
    
    def get_matching_skin(self, color):
        """根据按钮颜色获取匹配的皮肤"""
        # 移除#号
        color = color.lstrip('#')
        r, g, b = tuple(int(color[i:i+2], 16) for i in (0, 2, 4))
        
        # 颜色到皮肤的映射
        color_skins = {
            "blue": "蓝色",
            "red": "红色",
            "green": "绿色",
            "purple": "紫色",
            "orange": "橙色"
        }
        
        # 判断颜色属于哪种主色调
        max_val = max(r, g, b)
        min_val = min(r, g, b)
        diff = max_val - min_val
        
        # 如果颜色接近灰色，返回默认皮肤
        if diff < 30:
            return "默认"
        
        # 判断主色调
        if max_val == r and g < r * 0.7 and b < r * 0.7:
            return color_skins.get("red", "默认")
        elif max_val == g and r < g * 0.7 and b < g * 0.7:
            return color_skins.get("green", "默认")
        elif max_val == b and r < b * 0.7 and g < b * 0.7:
            return color_skins.get("blue", "默认")
        elif r > 100 and g > 100 and b > 180 and r < b and g < b:
            return color_skins.get("purple", "默认")
        elif r > 180 and g > 100 and b < 100 and r > g:
            return color_skins.get("orange", "默认")
        else:
            return "默认"

if __name__ == "__main__":
    root = tk.Tk()
    app = ButtonDemoApp(root)
    root.mainloop()