import tkinter as tk
import time
import math
# 抽象艺术时钟
class ClockApp:
    def __init__(self, root):
        self.root = root
        self.root.title("抽象艺术时钟")
        self.width = 400
        self.height = 400
        self.root.geometry(f"{self.width}x{self.height}")
        # 使用更具艺术感的背景颜色
        self.root.configure(bg="#222222")

        self.canvas = tk.Canvas(self.root, width=self.width, height=self.height,
                                bg="#222222", highlightthickness=0)
        self.canvas.pack()

        self.radius = min(self.width, self.height) // 2 - 20

        self.draw_clock_face()
        self.init_hands()
        # 初始化日期显示，调整位置到时钟中间偏上部分
        self.date_text = self.canvas.create_text(
            self.width // 2, self.height // 2 - self.radius // 2, text="", fill="#FFA500", font=("Arial", 12, "bold")
        )
        self.update_clock()

    def draw_clock_face(self):
        # 绘制抽象的时钟表盘，使用不同的颜色和样式
        self.canvas.create_oval(self.width // 2 - self.radius - 5, self.height // 2 - self.radius - 5,
                                self.width // 2 + self.radius + 5, self.height // 2 + self.radius + 5,
                                fill="#333333", outline="#FFA500", width=5)
        self.canvas.create_oval(self.width // 2 - self.radius, self.height // 2 - self.radius,
                                self.width // 2 + self.radius, self.height // 2 + self.radius,
                                fill="#444444", outline="#FF8C00", width=8)

        for i in range(60):
            angle = i * (360 / 60)
            x1 = self.width // 2 + (self.radius - 10) * math.sin(math.radians(angle))
            y1 = self.height // 2 - (self.radius - 10) * math.cos(math.radians(angle))
            if i % 5 == 0:
                x2 = self.width // 2 + (self.radius - 20) * math.sin(math.radians(angle))
                y2 = self.height // 2 - (self.radius - 20) * math.cos(math.radians(angle))
                # 使用更鲜艳的颜色和不同的线条样式
                self.canvas.create_line(x1, y1, x2, y2, fill="#FF6347", width=5, dash=(5, 2))
                number = i // 5 if i // 5 != 0 else 12
                number_x = self.width // 2 + (self.radius - 30) * math.sin(math.radians(angle))
                number_y = self.height // 2 - (self.radius - 30) * math.cos(math.radians(angle))
                self.canvas.create_text(number_x, number_y, text=str(number), fill="#FFA500", font=("Arial", 14, "bold"))
            else:
                x2 = self.width // 2 + (self.radius - 15) * math.sin(math.radians(angle))
                y2 = self.height // 2 - (self.radius - 15) * math.cos(math.radians(angle))
                self.canvas.create_line(x1, y1, x2, y2, fill="#FFD700", width=2, dash=(2, 2))

    def init_hands(self):
        # 使用不同的颜色和线条样式来绘制指针
        self.hour_hand = self.canvas.create_line(self.width // 2, self.height // 2, self.width // 2,
                                                 self.height // 2 - self.radius * 0.5,
                                                 fill="#FF00FF", width=10, capstyle=tk.ROUND, dash=(10, 5))
        self.minute_hand = self.canvas.create_line(self.width // 2, self.height // 2, self.width // 2,
                                                   self.height // 2 - self.radius * 0.7,
                                                   fill="#00FFFF", width=8, capstyle=tk.ROUND, dash=(8, 4))
        self.second_hand = self.canvas.create_line(self.width // 2, self.height // 2, self.width // 2,
                                                   self.height // 2 - self.radius * 0.8,
                                                   fill="#FFFF00", width=4, capstyle=tk.ROUND, dash=(6, 3))

    def update_clock(self):
        current_time = time.localtime()
        hours = current_time.tm_hour % 12
        minutes = current_time.tm_min
        seconds = current_time.tm_sec
        # 获取当前日期
        year = current_time.tm_year
        month = current_time.tm_mon
        day = current_time.tm_mday

        hour_angle = (hours + minutes / 60) * (360 / 12)
        minute_angle = (minutes + seconds / 60) * (360 / 60)
        second_angle = seconds * (360 / 60)

        center_x = self.width // 2
        center_y = self.height // 2
        hour_length = self.radius * 0.5
        minute_length = self.radius * 0.7
        second_length = self.radius * 0.8

        hour_x = center_x + hour_length * math.sin(math.radians(hour_angle))
        hour_y = center_y - hour_length * math.cos(math.radians(hour_angle))
        minute_x = center_x + minute_length * math.sin(math.radians(minute_angle))
        minute_y = center_y - minute_length * math.cos(math.radians(minute_angle))
        second_x = center_x + second_length * math.sin(math.radians(second_angle))
        second_y = center_y - second_length * math.cos(math.radians(second_angle))

        self.canvas.coords(self.hour_hand, center_x, center_y, hour_x, hour_y)
        self.canvas.coords(self.minute_hand, center_x, center_y, minute_x, minute_y)
        self.canvas.coords(self.second_hand, center_x, center_y, second_x, second_y)

        # 更新日期显示
        date_str = f"{year}-{month:02d}-{day:02d}"
        self.canvas.itemconfig(self.date_text, text=date_str)

        self.root.after(1000, self.update_clock)

if __name__ == "__main__":
    root = tk.Tk()
    app = ClockApp(root)
    root.mainloop()