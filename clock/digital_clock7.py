import tkinter as tk
import time
import math

# 大表盘带小表盘的绘制
class ClockApp:
    def __init__(self, root):
        self.root = root
        self.root.title("带指针时钟")
        self.width = 400
        self.height = 400
        self.root.geometry(f"{self.width}x{self.height}")
        self.root.configure(bg="#e0e0e0")

        self.canvas = tk.Canvas(self.root, width=self.width, height=self.height,
                                bg="#e0e0e0", highlightthickness=0)
        self.canvas.pack()

        self.radius = min(self.width, self.height) // 2 - 20

        self.draw_clock_face()
        self.init_hands()
        # 初始化日期显示，调整位置到时钟下方
        self.date_text = self.canvas.create_text(
            self.width // 2, self.height // 2 + self.radius * 0.9, text="", fill="#555555", font=("Arial", 12)
        )
        # 绘制秒钟小表盘，放在大表盘圆心和 12 点的中间
        self.draw_second_clock_face()
        self.init_second_hand()
        # 提高大表盘指针的图层
        self.canvas.tag_raise(self.hour_hand)
        self.canvas.tag_raise(self.minute_hand)
        self.canvas.tag_raise(self.second_hand)
        self.update_clock()

    def draw_clock_face(self):
        self.canvas.create_oval(self.width // 2 - self.radius - 5, self.height // 2 - self.radius - 5,
                                self.width // 2 + self.radius + 5, self.height // 2 + self.radius + 5,
                                fill="#f8f8f8", outline="#d0d0d0", width=2)
        self.canvas.create_oval(self.width // 2 - self.radius, self.height // 2 - self.radius,
                                self.width // 2 + self.radius, self.height // 2 + self.radius,
                                fill="#ffffff", outline="#c0c0c0", width=4)

        for i in range(60):
            angle = i * (360 / 60)
            x1 = self.width // 2 + (self.radius - 10) * math.sin(math.radians(angle))
            y1 = self.height // 2 - (self.radius - 10) * math.cos(math.radians(angle))
            if i % 5 == 0:
                x2 = self.width // 2 + (self.radius - 20) * math.sin(math.radians(angle))
                y2 = self.height // 2 - (self.radius - 20) * math.cos(math.radians(angle))
                self.canvas.create_line(x1, y1, x2, y2, fill="#555555", width=3)
                number = i // 5 if i // 5 != 0 else 12
                number_x = self.width // 2 + (self.radius - 30) * math.sin(math.radians(angle))
                number_y = self.height // 2 - (self.radius - 30) * math.cos(math.radians(angle))
                self.canvas.create_text(number_x, number_y, text=str(number), fill="#555555", font=("Arial", 12))
            else:
                x2 = self.width // 2 + (self.radius - 15) * math.sin(math.radians(angle))
                y2 = self.height // 2 - (self.radius - 15) * math.cos(math.radians(angle))
                self.canvas.create_line(x1, y1, x2, y2, fill="#999999", width=1)

    def init_hands(self):
        self.hour_hand = self.canvas.create_line(self.width // 2, self.height // 2, self.width // 2,
                                                 self.height // 2 - self.radius * 0.5,
                                                 fill="#555555", width=8, capstyle=tk.ROUND)
        self.minute_hand = self.canvas.create_line(self.width // 2, self.height // 2, self.width // 2,
                                                   self.height // 2 - self.radius * 0.7,
                                                   fill="#777777", width=6, capstyle=tk.ROUND)
        self.second_hand = self.canvas.create_line(self.width // 2, self.height // 2, self.width // 2,
                                                   self.height // 2 - self.radius * 0.8,
                                                   fill="#ff5555", width=2, capstyle=tk.ROUND)

    def draw_second_clock_face(self):
        # 进一步缩小小表盘半径
        second_radius = self.radius // 5
        # 调整小表盘的圆心位置到圆心和 12 点中间
        second_x = self.width // 2
        second_y = self.height // 2 - self.radius // 2
        self.canvas.create_oval(second_x - second_radius, second_y - second_radius,
                                second_x + second_radius, second_y + second_radius,
                                fill="#ffffff", outline="#c0c0c0", width=2)
        for i in range(60):
            angle = i * (360 / 60)
            x1 = second_x + (second_radius - 3) * math.sin(math.radians(angle))
            y1 = second_y - (second_radius - 3) * math.cos(math.radians(angle))
            if i % 5 == 0:
                x2 = second_x + (second_radius - 6) * math.sin(math.radians(angle))
                y2 = second_y - (second_radius - 6) * math.cos(math.radians(angle))
                self.canvas.create_line(x1, y1, x2, y2, fill="#555555", width=1)
            else:
                x2 = second_x + (second_radius - 4) * math.sin(math.radians(angle))
                y2 = second_y - (second_radius - 4) * math.cos(math.radians(angle))
                self.canvas.create_line(x1, y1, x2, y2, fill="#999999", width=1)

    def init_second_hand(self):
        second_radius = self.radius // 5
        # 调整小表盘指针的起始位置到圆心和 12 点中间
        second_x = self.width // 2
        second_y = self.height // 2 - self.radius // 2
        self.second_small_hand = self.canvas.create_line(second_x, second_y, second_x,
                                                         second_y - second_radius * 0.8,
                                                         fill="#ff5555", width=1, capstyle=tk.ROUND)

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
        # date_str = f"{year}-{month:02d}-{day:02d}"
        # self.canvas.itemconfig(self.date_text, text=date_str)

        # 更新秒钟小表盘指针
        second_radius = self.radius // 5
        second_x = self.width // 2
        second_y = self.height // 2 - self.radius // 2
        second_small_x = second_x + second_radius * 0.8 * math.sin(math.radians(second_angle))
        second_small_y = second_y - second_radius * 0.8 * math.cos(math.radians(second_angle))
        self.canvas.coords(self.second_small_hand, second_x, second_y, second_small_x, second_small_y)

        self.root.after(1000, self.update_clock)


if __name__ == "__main__":
    root = tk.Tk()
    app = ClockApp(root)
    root.mainloop()
    