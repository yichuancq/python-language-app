import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import tkinter as tk
from matplotlib.animation import FuncAnimation

# 设置matplotlib支持中文显示
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]

# 初始化日志列表
log_messages = []

class WaveformApp:
    def __init__(self, root):
        self.root = root
        self.root.title("动态波形图")
        
        # 创建主框架
        main_frame = tk.Frame(root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 创建图形区域
        self.fig, self.ax = plt.subplots(figsize=(8, 5))
        self.canvas = FigureCanvasTkAgg(self.fig, master=main_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # 创建日志区域
        log_frame = tk.Frame(main_frame)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        log_label = tk.Label(log_frame, text="操作日志:")
        log_label.pack(anchor=tk.W)
        
        self.log_text = tk.Text(log_frame, height=10, width=80)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        scrollbar = tk.Scrollbar(self.log_text, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=scrollbar.set)
        
        # 初始化数据和图形
        self.t, self.data = self.init_data()
        self.line, = self.ax.plot(self.t, self.data)
        self.ax.set_xlabel('时间')
        self.ax.set_ylabel('幅度')
        self.ax.set_title('动态波形图')
        self.fig.tight_layout()
        
        # 创建动画
        self.ani = FuncAnimation(self.fig, self.update, frames=range(100), 
                                interval=100, repeat=False, blit=True)
        
    def init_data(self):
        t = np.linspace(0, 10, 1000)
        data = np.sin(2 * np.pi * t) + 0.5 * np.random.randn(len(t))
        log_msg = "初始化数据完成，生成了包含1000个点的时间序列和对应的波形数据"
        log_messages.append(log_msg)
        self.update_log(log_msg)
        return t, data
    
    def update(self, frame):
        new_data = np.sin(2 * np.pi * self.t + frame * 0.1) + 0.5 * np.random.randn(len(self.t))
        self.line.set_ydata(new_data)
        log_msg = f"第{frame}帧更新，生成新的波形数据并更新到图形上"
        log_messages.append(log_msg)
        self.update_log(log_msg)
        return self.line,
    
    def update_log(self, message):
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()

def main():
    root = tk.Tk()
    app = WaveformApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()    