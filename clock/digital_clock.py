import tkinter as tk
from tkinter import ttk
import time


def update_time():
    current_time = time.strftime("%H:%M:%S")
    clock_label.config(text=current_time)
    root.after(1000, update_time)


root = tk.Tk()
root.title("数字时钟")
root.geometry("300x150")
root.configure(bg="#2c3e50")

# 设置样式
style = ttk.Style()
style.theme_use('clam')
style.configure('TLabel', background="#2c3e50", foreground="#ecf0f1", font=('Arial', 48))

# 创建时钟标签
clock_label = ttk.Label(root, text="")
clock_label.pack(pady=50)

# 初始化时间更新
update_time()

root.mainloop()
    