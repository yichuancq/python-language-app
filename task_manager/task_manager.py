import tkinter as tk
from tkinter import ttk
import psutil
import time

# 运行此代码前，请确保已经安装了 psutil 库，可以使用 pip install psutil 进行安装。
# 由于获取进程信息可能会受到权限限制，某些进程的信息可能无法获取，代码中已经对可能出现的异常进行了处理。

def update_process_table():
    # 清空表格
    for item in process_table.get_children():
        process_table.delete(item)
    # 获取所有进程信息
    for proc in psutil.process_iter(['pid', 'name', 'memory_percent']):
        try:
            pid = proc.info['pid']
            name = proc.info['name']
            mem_percent = proc.info['memory_percent']
            process_table.insert('', 'end', values=(pid, name, f'{mem_percent:.2f}%'))
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass
    # 每秒更新一次表格
    root.after(1000, update_process_table)


root = tk.Tk()
root.title("任务管理器")
root.geometry("600x400")
root.configure(bg="#f0f0f0")

# 设置样式
style = ttk.Style()
style.theme_use('clam')
style.configure('Treeview', background="#f0f0f0", foreground="#333333", fieldbackground="#f0f0f0")
style.map('Treeview', background=[('selected', '#0078d7')])
style.configure('Treeview.Heading', background="#d3d3d3", foreground="#333333", font=('Arial', 10, 'bold'))

# 创建表格
columns = ('PID', '进程名称', '内存占用率')
process_table = ttk.Treeview(root, columns=columns, show='headings')
for col in columns:
    process_table.heading(col, text=col)
    process_table.column(col, width=150, anchor='center')
process_table.pack(pady=20, padx=20, fill=tk.BOTH, expand=True)

# 启动表格更新
update_process_table()

root.mainloop()
    
