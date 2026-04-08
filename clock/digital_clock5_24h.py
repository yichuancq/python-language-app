import tkinter as tk
import time
import math
# 24小时的时钟显示，并添加附加的电子时钟
def update_clock():
    current_time = time.localtime()
    hours = current_time.tm_hour  # 直接使用 24 小时制的小时数
    minutes = current_time.tm_min
    seconds = current_time.tm_sec

    # 计算时针、分针、秒针的角度
    hour_angle = (hours + minutes / 60) * (360 / 24)  # 按 24 小时制计算时针角度
    minute_angle = (minutes + seconds / 60) * (360 / 60)
    second_angle = seconds * (360 / 60)

    # 计算指针的终点坐标
    center_x = width // 2
    center_y = height // 2
    hour_length = radius * 0.5
    minute_length = radius * 0.7
    second_length = radius * 0.8

    hour_x = center_x + hour_length * math.sin(math.radians(hour_angle))
    hour_y = center_y - hour_length * math.cos(math.radians(hour_angle))
    minute_x = center_x + minute_length * math.sin(math.radians(minute_angle))
    minute_y = center_y - minute_length * math.cos(math.radians(minute_angle))
    second_x = center_x + second_length * math.sin(math.radians(second_angle))
    second_y = center_y - second_length * math.cos(math.radians(second_angle))

    # 更新指针位置
    canvas.coords(hour_hand, center_x, center_y, hour_x, hour_y)
    canvas.coords(minute_hand, center_x, center_y, minute_x, minute_y)
    canvas.coords(second_hand, center_x, center_y, second_x, second_y)

    # 更新数字显示
    time_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    canvas.itemconfig(time_text, text=time_str)

    # 每秒更新一次
    root.after(1000, update_clock)

# 创建主窗口
root = tk.Tk()
root.title("24 小时制带指针时钟")
width = 400
height = 400
root.geometry(f"{width}x{height}")
root.configure(bg="#e0e0e0")

# 创建画布
canvas = tk.Canvas(root, width=width, height=height, bg="#e0e0e0", highlightthickness=0)
canvas.pack()

# 时钟半径
radius = min(width, height) // 2 - 20

# 绘制时钟表盘，添加阴影效果
canvas.create_oval(width // 2 - radius - 5, height // 2 - radius - 5,
                   width // 2 + radius + 5, height // 2 + radius + 5,
                   fill="#f8f8f8", outline="#d0d0d0", width=2)
canvas.create_oval(width // 2 - radius, height // 2 - radius,
                   width // 2 + radius, height // 2 + radius,
                   fill="#ffffff", outline="#c0c0c0", width=4)

# 绘制 24 小时制时钟刻度，添加不同颜色和数字
for i in range(24):
    angle = i * (360 / 24)
    x1 = width // 2 + (radius - 10) * math.sin(math.radians(angle))
    y1 = height // 2 - (radius - 10) * math.cos(math.radians(angle))
    x2 = width // 2 + (radius - 20) * math.sin(math.radians(angle))
    y2 = height // 2 - (radius - 20) * math.cos(math.radians(angle))
    canvas.create_line(x1, y1, x2, y2, fill="#555555", width=3)
    # 绘制数字
    number_x = width // 2 + (radius - 30) * math.sin(math.radians(angle))
    number_y = height // 2 - (radius - 30) * math.cos(math.radians(angle))
    canvas.create_text(number_x, number_y, text=str(i), fill="#555555", font=("Arial", 12))

# 绘制分钟刻度
for i in range(60):
    angle = i * (360 / 60)
    x1 = width // 2 + (radius - 10) * math.sin(math.radians(angle))
    y1 = height // 2 - (radius - 10) * math.cos(math.radians(angle))
    if i % 5 != 0:
        x2 = width // 2 + (radius - 15) * math.sin(math.radians(angle))
        y2 = height // 2 - (radius - 15) * math.cos(math.radians(angle))
        canvas.create_line(x1, y1, x2, y2, fill="#999999", width=1)

# 初始化指针，添加渐变颜色和圆角
# hour_hand = canvas.create_line(width // 2, height // 2, width // 2, height // 2 - radius * 0.5,
#                                fill="#555555", width=8, capstyle=tk.ROUND)
# minute_hand = canvas.create_line(width // 2, height // 2, width // 2, height // 2 - radius * 0.7,
#                                  fill="#777777", width=6, capstyle=tk.ROUND)
# second_hand = canvas.create_line(width // 2, height // 2, width // 2, height // 2 - radius * 0.8,
#                                  fill="#ff5555", width=2, capstyle=tk.ROUND)

hour_hand = canvas.create_line(width // 2, height // 2, width // 2, height // 2 - radius * 0.5,
                               fill="#555555", width=8, capstyle=tk.ROUND, smooth=True)
minute_hand = canvas.create_line(width // 2, height // 2, width // 2, height // 2 - radius * 0.7,
                                 fill="#777777", width=6, capstyle=tk.ROUND, smooth=True)
second_hand = canvas.create_line(width // 2, height // 2, width // 2, height // 2 - radius * 0.8,
                                 fill="#ff5555", width=2, capstyle=tk.ROUND, smooth=True)

# 添加数字显示，将位置调整到表盘中间偏上，字体改为圆幼
time_text = canvas.create_text(width // 2, height // 2 - radius // 3, text="", font=("圆幼", 16))

# 启动时钟更新
update_clock()

root.mainloop()
    