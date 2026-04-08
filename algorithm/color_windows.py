import tkinter as tk
import random
import math

class CustomizableWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("彩色矩形环绕效果")
        self.geometry("600x400")
        
        # 设置窗口背景色
        self.configure(bg="#f0f0f0")
        
        # 创建画布
        self.canvas = tk.Canvas(self, bg="#ffffff", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # 创建按钮框架
        button_frame = tk.Frame(self, bg="#f0f0f0")
        button_frame.pack(pady=10)
        
        # 创建开始按钮
        self.start_button = tk.Button(
            button_frame, 
            text="开始环绕", 
            command=self.start_animation,
            font=("SimHei", 12),
            bg="#4CAF50",
            fg="white",
            padx=20,
            pady=5,
            relief=tk.RAISED,
            bd=2
        )
        self.start_button.pack(side=tk.LEFT, padx=10)
        
        # 创建停止按钮
        self.stop_button = tk.Button(
            button_frame, 
            text="停止环绕", 
            command=self.stop_animation,
            font=("SimHei", 12),
            bg="#F44336",
            fg="white",
            padx=20,
            pady=5,
            relief=tk.RAISED,
            bd=2,
            state=tk.DISABLED
        )
        self.stop_button.pack(side=tk.LEFT, padx=10)
        
        # 创建自定义选项框架
        options_frame = tk.Frame(self, bg="#f0f0f0")
        options_frame.pack(pady=10, fill=tk.X, padx=20)
        
        # 矩形大小调节
        tk.Label(options_frame, text="矩形大小:", bg="#f0f0f0", font=("SimHei", 10)).grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.rect_size = tk.Scale(options_frame, from_=20, to=100, orient=tk.HORIZONTAL, length=200, resolution=5)
        self.rect_size.set(50)
        self.rect_size.grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        
        # 动画速度调节
        tk.Label(options_frame, text="动画速度:", bg="#f0f0f0", font=("SimHei", 10)).grid(row=0, column=2, sticky=tk.W, padx=5, pady=5)
        self.animation_speed = tk.Scale(options_frame, from_=5, to=50, orient=tk.HORIZONTAL, length=200, resolution=5)
        self.animation_speed.set(20)
        self.animation_speed.grid(row=0, column=3, sticky=tk.W, padx=5, pady=5)
        
        # 动画变量
        self.animation_active = False
        self.rect_id = None
        self.angle = 0
        self.speed = 20
        self.rect_width = 50
        self.colors = ["#FF0000", "#FF7F00", "#FFFF00", "#00FF00", "#0000FF", "#4B0082", "#8A2BE2"]
        self.current_color_index = 0
        
        # 窗口调整大小时重新绘制
        self.bind("<Configure>", self.on_resize)
        
    def on_resize(self, event):
        # 窗口大小改变时，重绘画布
        if self.canvas.winfo_width() > 0 and self.canvas.winfo_height() > 0:
            self.canvas.delete("all")
            if self.animation_active:
                self.draw_rectangle()
    
    def start_animation(self):
        # 开始动画
        self.animation_active = True
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.rect_width = self.rect_size.get()
        self.speed = 60 - self.animation_speed.get()  # 反转速度值，使滑块右侧表示更快
        if not self.rect_id:
            self.draw_rectangle()
        self.animate()
    
    def stop_animation(self):
        # 停止动画
        self.animation_active = False
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
    
    def draw_rectangle(self):
        # 绘制矩形
        self.canvas.delete(self.rect_id)
        
        # 获取画布尺寸
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        
        # 计算矩形的位置
        margin = 20  # 距离边缘的距离
        path_width = width - 2 * margin
        path_height = height - 2 * margin
        radius_x = path_width / 2
        radius_y = path_height / 2
        center_x = width / 2
        center_y = height / 2
        
        # 使用椭圆参数方程计算矩形位置（模拟环绕效果）
        x = center_x + radius_x * math.cos(math.radians(self.angle))
        y = center_y + radius_y * math.sin(math.radians(self.angle))
        
        # 确保矩形不超出画布
        x1 = max(margin, min(x - self.rect_width/2, width - margin - self.rect_width))
        y1 = max(margin, min(y - self.rect_width/2, height - margin - self.rect_width))
        x2 = x1 + self.rect_width
        y2 = y1 + self.rect_width
        
        # 绘制矩形
        self.rect_id = self.canvas.create_rectangle(
            x1, y1, x2, y2, 
            fill=self.colors[self.current_color_index],
            outline=""
        )
    
    def animate(self):
        # 动画循环
        if not self.animation_active:
            return
        
        # 更新角度
        self.angle = (self.angle + 1) % 360
        
        # 每45度更改一次颜色
        if self.angle % 45 == 0:
            self.current_color_index = (self.current_color_index + 1) % len(self.colors)
        
        # 重绘矩形
        self.draw_rectangle()
        
        # 安排下一帧
        self.after(self.speed, self.animate)

if __name__ == "__main__":
    app = CustomizableWindow()
    app.mainloop()