import tkinter as tk
import math
import time
from datetime import datetime

class VanGoghClock:
    def __init__(self, root):
        self.root = root
        self.root.title("梵高艺术风格时钟")
        self.root.geometry("600x700")
        self.root.configure(bg="#F5F5DC")  # 米色背景，模仿画布
        
        # 创建画布
        self.canvas = tk.Canvas(root, width=500, height=500, bg="#F5F5DC", highlightthickness=0)
        self.canvas.pack(pady=20)
        
        # 添加标题
        self.title_label = tk.Label(root, text="梵高艺术风格时钟", font=("Georgia", 24, "bold"), 
                                   bg="#F5F5DC", fg="#0a2463")
        self.title_label.pack(pady=10)
        
        # 梵高签名
        self.signature = tk.Label(root, text="✦ Vincent van Gogh ✦", font=("Brush Script MT", 18), 
                                 bg="#F5F5DC", fg="#f7b801")
        self.signature.pack(pady=5)
        
        # 绘制时钟
        self.draw_clock()
        self.update_time()
    
    def draw_clock(self):
        # 清空画布
        self.canvas.delete("all")
        
        # 绘制梵高风格背景（星空效果）
        self.draw_background()
        
        # 时钟外框
        self.canvas.create_oval(50, 50, 450, 450, outline="#0a2463", width=6)
        
        # 绘制12个小时刻度
        for i in range(12):
            angle = i * math.pi / 6 - math.pi/2  # 从12点开始
            x1 = 250 + 180 * math.cos(angle)
            y1 = 250 + 180 * math.sin(angle)
            x2 = 250 + 200 * math.cos(angle)
            y2 = 250 + 200 * math.sin(angle)
            
            # 小时刻度 - 模仿梵高笔触
            self.canvas.create_line(x1, y1, x2, y2, fill="#f7b801", width=5, capstyle=tk.ROUND)
            
            # 小时数字
            hour_angle = angle + math.pi/2  # 调整角度以正确放置数字
            hour_x = 250 + 160 * math.cos(hour_angle)
            hour_y = 250 + 160 * math.sin(hour_angle)
            hour_text = str(i if i != 0 else 12)
            self.canvas.create_text(hour_x, hour_y, text=hour_text, font=("Georgia", 16, "bold"), 
                                   fill="#0a2463")
        
        # 绘制60个分钟刻度
        for i in range(60):
            if i % 5 != 0:  # 跳过小时刻度
                angle = i * math.pi / 30 - math.pi/2
                x1 = 250 + 190 * math.cos(angle)
                y1 = 250 + 190 * math.sin(angle)
                x2 = 250 + 195 * math.cos(angle)
                y2 = 250 + 195 * math.sin(angle)
                
                # 分钟刻度
                self.canvas.create_line(x1, y1, x2, y2, fill="#247ba0", width=2, capstyle=tk.ROUND)
    
    def draw_background(self):
        # 绘制星空背景 - 模仿梵高《星空》的笔触和色彩
        colors = ["#0a2463", "#247ba0", "#3e92cc", "#f7b801", "#f18805", "#f35b04"]
        
        # 绘制漩涡背景
        for i in range(100):
            size = i * 2
            alpha = 1 - (i / 100)
            color = self._blend_colors(colors[i % len(colors)], "#F5F5DC", alpha)
            self.canvas.create_oval(250-size, 250-size, 250+size, 250+size, 
                                outline=color, width=2, dash=(3, 3))
        
        # 添加星星
        for _ in range(50):
            x = 50 + random.randint(0, 400)
            y = 50 + random.randint(0, 400)
            size = random.randint(1, 3)
            brightness = random.randint(150, 255)
            
            # 修复颜色生成，确保格式为 #RRGGBB
            g_value = min(brightness + 20, 255)
            color = f"#{brightness:02x}{brightness:02x}{g_value:02x}"
            
            self.canvas.create_oval(x-size, y-size, x+size, y+size, fill=color, outline="")

    def _blend_colors(self, color1, color2, alpha):
        # 辅助函数：混合两种颜色
        r1, g1, b1 = int(color1[1:3], 16), int(color1[3:5], 16), int(color1[5:7], 16)
        r2, g2, b2 = int(color2[1:3], 16), int(color2[3:5], 16), int(color2[5:7], 16)
        
        r = int(r1 * alpha + r2 * (1 - alpha))
        g = int(g1 * alpha + g2 * (1 - alpha))
        b = int(b1 * alpha + b2 * (1 - alpha))
        
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def update_time(self):
        # 清空指针
        self.canvas.delete("hour_hand", "minute_hand", "second_hand", "center")
        
        # 获取当前时间
        now = datetime.now()
        hour = now.hour % 12
        minute = now.minute
        second = now.second
        
        # 计算指针角度
        second_angle = (second / 60) * 2 * math.pi - math.pi/2
        minute_angle = ((minute + second/60) / 60) * 2 * math.pi - math.pi/2
        hour_angle = ((hour + minute/60) / 12) * 2 * math.pi - math.pi/2
        
        # 绘制秒针 - 黄色，细
        second_length = 180
        second_x = 250 + second_length * math.cos(second_angle)
        second_y = 250 + second_length * math.sin(second_angle)
        self.canvas.create_line(250, 250, second_x, second_y, fill="#f7b801", 
                               width=2, tags="second_hand", capstyle=tk.ROUND)
        
        # 绘制分针 - 蓝色，中等粗细
        minute_length = 150
        minute_x = 250 + minute_length * math.cos(minute_angle)
        minute_y = 250 + minute_length * math.sin(minute_angle)
        self.canvas.create_line(250, 250, minute_x, minute_y, fill="#0a2463", 
                               width=4, tags="minute_hand", capstyle=tk.ROUND)
        
        # 绘制时针 - 深蓝色，粗
        hour_length = 120
        hour_x = 250 + hour_length * math.cos(hour_angle)
        hour_y = 250 + hour_length * math.sin(hour_angle)
        self.canvas.create_line(250, 250, hour_x, hour_y, fill="#0a2463", 
                               width=6, tags="hour_hand", capstyle=tk.ROUND)
        
        # 中心圆点
        self.canvas.create_oval(245, 245, 255, 255, fill="#f35b04", outline="", tags="center")
        
        # 更新日期和时间文本
        self.canvas.delete("datetime_text")
        date_str = now.strftime("%Y-%m-%d")
        time_str = now.strftime("%H:%M:%S")
        self.canvas.create_text(250, 470, text=date_str, font=("Georgia", 14), 
                               fill="#0a2463", tags="datetime_text")
        self.canvas.create_text(250, 490, text=time_str, font=("Georgia", 16, "bold"), 
                               fill="#f18805", tags="datetime_text")
        
        # 每秒更新一次
        self.root.after(1000, self.update_time)

if __name__ == "__main__":
    try:
        import random
        root = tk.Tk()
        app = VanGoghClock(root)
        root.mainloop()
    except Exception as e:
        print(f"An error occurred: {e}")