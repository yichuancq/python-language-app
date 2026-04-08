# import tkinter as tk
# import time
# import math
# #梵高风格带指针时钟
import tkinter as tk
import time
import math


class ClockApp:
    def __init__(self, root):
        self.root = root
        self.root.title("梵高风格带指针时钟")
        self.width = 400
        self.height = 400
        self.root.geometry(f"{self.width}x{self.height}")
        # 梵高作品常用的暖色调背景
        self.root.configure(bg="#F5E6BE")

        self.canvas = tk.Canvas(self.root, width=self.width, height=self.height,
                                bg="#F5E6BE", highlightthickness=0)
        self.canvas.pack()

        self.radius = min(self.width, self.height) // 2 - 20

        self.draw_clock_face()
        self.init_hands()
        # 初始化日期显示，调整位置到时钟中间偏上部分
        self.date_text = self.canvas.create_text(
            self.width // 2, self.height // 2 - self.radius // 2, text="", fill="#555555", font=("Arial", 12)
        )
        self.update_clock()

    def draw_clock_face(self):
        # 模拟梵高风格的背景，用渐变颜色填充，增加步数让过渡更平滑
        gradient_colors = ["#FF6B6B", "#FFD93D", "#6BCB77", "#4D96FF"]
        num_steps = 20
        for i in range(num_steps):
            start_radius = self.radius - (i * (self.radius // num_steps))
            end_radius = start_radius - (self.radius // num_steps)
            color_index = i % len(gradient_colors)
            color = gradient_colors[color_index]
            self.canvas.create_oval(self.width // 2 - start_radius, self.height // 2 - start_radius,
                                    self.width // 2 + start_radius, self.height // 2 + start_radius,
                                    fill=color, outline="", width=0)

        for i in range(60):
            angle = i * (360 / 60)
            x1 = self.width // 2 + (self.radius - 10) * math.sin(math.radians(angle))
            y1 = self.height // 2 - (self.radius - 10) * math.cos(math.radians(angle))
            if i % 5 == 0:
                x2 = self.width // 2 + (self.radius - 20) * math.sin(math.radians(angle))
                y2 = self.height // 2 - (self.radius - 20) * math.cos(math.radians(angle))
                # 使用梵高作品中常用的黄色作为刻度线颜色，开启抗锯齿
                self.canvas.create_line(x1, y1, x2, y2, fill="#FFD93D", width=3,
                                        capstyle=tk.ROUND, smooth=True)
                number = i // 5 if i // 5 != 0 else 12
                number_x = self.width // 2 + (self.radius - 30) * math.sin(math.radians(angle))
                number_y = self.height // 2 - (self.radius - 30) * math.cos(math.radians(angle))
                self.canvas.create_text(number_x, number_y, text=str(number), fill="#FF6B6B", font=("Arial", 12))
            else:
                x2 = self.width // 2 + (self.radius - 15) * math.sin(math.radians(angle))
                y2 = self.height // 2 - (self.radius - 15) * math.cos(math.radians(angle))
                # 开启抗锯齿
                self.canvas.create_line(x1, y1, x2, y2, fill="#6BCB77", width=1,
                                        capstyle=tk.ROUND, smooth=True)

    def init_hands(self):
        # 时针颜色为梵高作品中常用的蓝色，开启抗锯齿
        self.hour_hand = self.canvas.create_line(self.width // 2, self.height // 2, self.width // 2,
                                                 self.height // 2 - self.radius * 0.5,
                                                 fill="#4D96FF", width=8, capstyle=tk.ROUND,
                                                 smooth=True)
        # 分针颜色为黄色，开启抗锯齿
        self.minute_hand = self.canvas.create_line(self.width // 2, self.height // 2, self.width // 2,
                                                   self.height // 2 - self.radius * 0.7,
                                                   fill="#FFD93D", width=6, capstyle=tk.ROUND,
                                                   smooth=True)
        # 秒针颜色为红色，开启抗锯齿
        self.second_hand = self.canvas.create_line(self.width // 2, self.height // 2, self.width // 2,
                                                   self.height // 2 - self.radius * 0.8,
                                                   fill="#FF6B6B", width=2, capstyle=tk.ROUND,
                                                   smooth=True)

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
    
# class ClockApp:
#     def __init__(self, root):
#         self.root = root
#         self.root.title("梵高风格带指针时钟")
#         self.width = 400
#         self.height = 400
#         self.root.geometry(f"{self.width}x{self.height}")
#         # 梵高作品常用的暖色调背景
#         self.root.configure(bg="#F5E6BE")

#         self.canvas = tk.Canvas(self.root, width=self.width, height=self.height,
#                                 bg="#F5E6BE", highlightthickness=0)
#         self.canvas.pack()

#         self.radius = min(self.width, self.height) // 2 - 20

#         self.draw_clock_face()
#         self.init_hands()
#         # 初始化日期显示，调整位置到时钟中间偏上部分
#         self.date_text = self.canvas.create_text(
#             self.width // 2, self.height // 2 - self.radius // 2, text="", fill="#555555", font=("Arial", 12)
#         )
#         self.update_clock()

#     def draw_clock_face(self):
#         # 模拟梵高风格的背景，用渐变颜色填充
#         gradient_colors = ["#FF6B6B", "#FFD93D", "#6BCB77", "#4D96FF"]
#         num_steps = 10
#         for i in range(num_steps):
#             start_radius = self.radius - (i * (self.radius // num_steps))
#             end_radius = start_radius - (self.radius // num_steps)
#             color_index = i % len(gradient_colors)
#             color = gradient_colors[color_index]
#             self.canvas.create_oval(self.width // 2 - start_radius, self.height // 2 - start_radius,
#                                     self.width // 2 + start_radius, self.height // 2 + start_radius,
#                                     fill=color, outline="", width=0)

#         for i in range(60):
#             angle = i * (360 / 60)
#             x1 = self.width // 2 + (self.radius - 10) * math.sin(math.radians(angle))
#             y1 = self.height // 2 - (self.radius - 10) * math.cos(math.radians(angle))
#             if i % 5 == 0:
#                 x2 = self.width // 2 + (self.radius - 20) * math.sin(math.radians(angle))
#                 y2 = self.height // 2 - (self.radius - 20) * math.cos(math.radians(angle))
#                 # 使用梵高作品中常用的黄色作为刻度线颜色
#                 self.canvas.create_line(x1, y1, x2, y2, fill="#FFD93D", width=3)
#                 number = i // 5 if i // 5 != 0 else 12
#                 number_x = self.width // 2 + (self.radius - 30) * math.sin(math.radians(angle))
#                 number_y = self.height // 2 - (self.radius - 30) * math.cos(math.radians(angle))
#                 self.canvas.create_text(number_x, number_y, text=str(number), fill="#FF6B6B", font=("Arial", 12))
#             else:
#                 x2 = self.width // 2 + (self.radius - 15) * math.sin(math.radians(angle))
#                 y2 = self.height // 2 - (self.radius - 15) * math.cos(math.radians(angle))
#                 self.canvas.create_line(x1, y1, x2, y2, fill="#6BCB77", width=1)

#     def init_hands(self):
#         # 时针颜色为梵高作品中常用的蓝色
#         self.hour_hand = self.canvas.create_line(self.width // 2, self.height // 2, self.width // 2,
#                                                  self.height // 2 - self.radius * 0.5,
#                                                  fill="#4D96FF", width=8, capstyle=tk.ROUND)
#         # 分针颜色为黄色
#         self.minute_hand = self.canvas.create_line(self.width // 2, self.height // 2, self.width // 2,
#                                                    self.height // 2 - self.radius * 0.7,
#                                                    fill="#FFD93D", width=6, capstyle=tk.ROUND)
#         # 秒针颜色为红色
#         self.second_hand = self.canvas.create_line(self.width // 2, self.height // 2, self.width // 2,
#                                                    self.height // 2 - self.radius * 0.8,
#                                                    fill="#FF6B6B", width=2, capstyle=tk.ROUND)

#     def update_clock(self):
#         current_time = time.localtime()
#         hours = current_time.tm_hour % 12
#         minutes = current_time.tm_min
#         seconds = current_time.tm_sec
#         # 获取当前日期
#         year = current_time.tm_year
#         month = current_time.tm_mon
#         day = current_time.tm_mday

#         hour_angle = (hours + minutes / 60) * (360 / 12)
#         minute_angle = (minutes + seconds / 60) * (360 / 60)
#         second_angle = seconds * (360 / 60)

#         center_x = self.width // 2
#         center_y = self.height // 2
#         hour_length = self.radius * 0.5
#         minute_length = self.radius * 0.7
#         second_length = self.radius * 0.8

#         hour_x = center_x + hour_length * math.sin(math.radians(hour_angle))
#         hour_y = center_y - hour_length * math.cos(math.radians(hour_angle))
#         minute_x = center_x + minute_length * math.sin(math.radians(minute_angle))
#         minute_y = center_y - minute_length * math.cos(math.radians(minute_angle))
#         second_x = center_x + second_length * math.sin(math.radians(second_angle))
#         second_y = center_y - second_length * math.cos(math.radians(second_angle))

#         self.canvas.coords(self.hour_hand, center_x, center_y, hour_x, hour_y)
#         self.canvas.coords(self.minute_hand, center_x, center_y, minute_x, minute_y)
#         self.canvas.coords(self.second_hand, center_x, center_y, second_x, second_y)

#         # 更新日期显示
#         date_str = f"{year}-{month:02d}-{day:02d}"
#         self.canvas.itemconfig(self.date_text, text=date_str)

#         self.root.after(1000, self.update_clock)


# if __name__ == "__main__":
#     root = tk.Tk()
#     app = ClockApp(root)
#     root.mainloop()