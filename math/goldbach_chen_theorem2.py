import tkinter as tk
from tkinter import ttk, scrolledtext
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib
import random
from sympy import sieve, isprime

# 设置matplotlib支持中文显示
matplotlib.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
matplotlib.rcParams["axes.unicode_minus"] = False  # 解决负号显示问题

class GoldbachChenDemoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("哥德巴赫猜想与陈氏定理演示")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)
        
        # 设置样式
        self.style = ttk.Style()
        self.style.configure("TButton", font=("SimHei", 10))
        self.style.configure("TLabel", font=("SimHei", 10))
        self.style.configure("TFrame", background="#f8fafc")
        self.style.configure("TNotebook", background="#f8fafc")
        self.style.configure("TNotebook.Tab", font=("SimHei", 10))
        
        # 创建主框架
        self.main_frame = ttk.Frame(root, padding=10)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建左侧框架 (参数设置和日志)
        self.left_frame = ttk.LabelFrame(self.main_frame, text="参数设置", padding=10)
        self.left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=5, pady=5)
        
        # 创建右侧框架 (图表)
        self.right_frame = ttk.Frame(self.main_frame)
        self.right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 创建右侧的上下框架
        self.top_right_frame = ttk.LabelFrame(self.right_frame, text="哥德巴赫猜想演示", padding=10)
        self.top_right_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=5)
        
        self.bottom_right_frame = ttk.LabelFrame(self.right_frame, text="陈氏定理(1+2)演示", padding=10)
        self.bottom_right_frame.pack(side=tk.BOTTOM, fill=tk.BOTH, expand=True, pady=5)
        
        # 初始化数据
        self.even_number = 20
        self.max_number = 1000
        self.animation = None
        
        # 创建控制变量
        self.even_var = tk.IntVar(value=20)
        self.show_all_var = tk.BooleanVar(value=False)
        self.auto_run_var = tk.BooleanVar(value=False)
        
        # 初始化UI组件
        self.init_left_frame()
        self.init_top_right_frame()
        self.init_bottom_right_frame()
        
        # 生成初始图形
        self.log("程序已启动，请选择一个大于2的偶数进行演示")
        self.update_goldbach_demo()
        self.update_chen_theorem_demo()
    
    def init_left_frame(self):
        """初始化左侧参数设置面板"""
        # 创建上部参数设置区域
        self.param_frame = ttk.Frame(self.left_frame)
        self.param_frame.pack(fill=tk.X, expand=False, pady=5)
        
        # 偶数选择
        ttk.Label(self.param_frame, text="选择偶数:").grid(row=0, column=0, sticky=tk.W, pady=5)
        ttk.Scale(self.param_frame, variable=self.even_var, from_=4, to=100, orient=tk.HORIZONTAL,
                 command=lambda s: self.even_var.set(int(float(s)))).grid(row=0, column=1, sticky=(tk.W, tk.E), pady=2)
        self.even_label = ttk.Label(self.param_frame, textvariable=tk.StringVar(value="20"))
        self.even_label.grid(row=0, column=2, sticky=tk.W, padx=5, pady=2)
        self.even_var.trace_add("write", lambda *args: self.even_label.config(text=str(self.even_var.get())))
        
        # 显示所有分解选项
        ttk.Checkbutton(self.param_frame, text="显示所有分解", variable=self.show_all_var,
                       command=self.update_goldbach_demo).grid(row=1, column=0, columnspan=3, sticky=tk.W, pady=5)
        
        # 自动运行选项
        ttk.Checkbutton(self.param_frame, text="自动演示", variable=self.auto_run_var,
                       command=self.toggle_auto_run).grid(row=2, column=0, columnspan=3, sticky=tk.W, pady=5)
        
        # 运行按钮
        self.run_btn = ttk.Button(self.param_frame, text="运行演示", command=self.run_demo)
        self.run_btn.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=20)
        
        # 创建日志区域
        self.log_frame = ttk.LabelFrame(self.left_frame, text="日志")
        self.log_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        self.log_text = scrolledtext.ScrolledText(self.log_frame, wrap=tk.WORD, width=30, height=15)
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.log_text.config(state=tk.DISABLED)
        
        # 理论说明
        ttk.Label(self.left_frame, text="哥德巴赫猜想:", font=("SimHei", 10, "bold")).pack(anchor=tk.W, pady=5)
        ttk.Label(self.left_frame, text="任何一个大于2的偶数都可以表示为两个素数之和",
                 wraplength=250, justify=tk.LEFT).pack(anchor=tk.W, pady=2)
        
        ttk.Label(self.left_frame, text="陈氏定理:", font=("SimHei", 10, "bold")).pack(anchor=tk.W, pady=5)
        ttk.Label(self.left_frame, text="任何一个充分大的偶数都可以表示为一个素数和一个不超过两个素数的乘积之和，即'1+2'",
                 wraplength=250, justify=tk.LEFT).pack(anchor=tk.W, pady=2)
    
    def init_top_right_frame(self):
        """初始化右侧顶部哥德巴赫猜想演示区域"""
        self.goldbach_fig = Figure(figsize=(6, 5), dpi=100)
        self.goldbach_ax = self.goldbach_fig.add_subplot(111)
        self.goldbach_canvas = FigureCanvasTkAgg(self.goldbach_fig, master=self.top_right_frame)
        self.goldbach_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # 结果文本框
        self.goldbach_result_frame = ttk.Frame(self.top_right_frame)
        self.goldbach_result_frame.pack(fill=tk.X, padx=5, pady=5)
        self.goldbach_result_label = ttk.Label(self.goldbach_result_frame, text="", font=("SimHei", 10))
        self.goldbach_result_label.pack(anchor=tk.W)
    
    def init_bottom_right_frame(self):
        """初始化右侧底部陈氏定理演示区域"""
        self.chen_fig = Figure(figsize=(6, 5), dpi=100)
        self.chen_ax = self.chen_fig.add_subplot(111)
        self.chen_canvas = FigureCanvasTkAgg(self.chen_fig, master=self.bottom_right_frame)
        self.chen_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # 结果文本框
        self.chen_result_frame = ttk.Frame(self.bottom_right_frame)
        self.chen_result_frame.pack(fill=tk.X, padx=5, pady=5)
        self.chen_result_label = ttk.Label(self.chen_result_frame, text="", font=("SimHei", 10))
        self.chen_result_label.pack(anchor=tk.W)
    
    def log(self, message):
        """添加日志信息到日志面板"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)  # 滚动到底部
        self.log_text.config(state=tk.DISABLED)
    
    def toggle_auto_run(self):
        """切换自动运行状态"""
        if self.auto_run_var.get():
            self.run_btn.config(state=tk.DISABLED)
            self.log("开始自动演示...")
            self.auto_demo()
        else:
            self.run_btn.config(state=tk.NORMAL)
            self.log("自动演示已暂停")
            if hasattr(self, 'auto_demo_id'):
                self.root.after_cancel(self.auto_demo_id)
    
    def auto_demo(self):
        """自动演示下一个偶数"""
        current_even = self.even_var.get()
        next_even = current_even + 2 if current_even < 100 else 4
        self.even_var.set(next_even)
        self.log(f"自动演示: 选择偶数 {next_even}")
        self.update_goldbach_demo()
        self.update_chen_theorem_demo()
        
        if self.auto_run_var.get():
            self.auto_demo_id = self.root.after(1000, self.auto_demo)
    
    def run_demo(self):
        """运行演示"""
        n = self.even_var.get()
        self.log(f"开始演示偶数 {n} 的分解...")
        self.update_goldbach_demo()
        self.update_chen_theorem_demo()
    
    def update_goldbach_demo(self):
        """更新哥德巴赫猜想演示"""
        n = self.even_var.get()
        
        # 检查是否为偶数且大于2
        if n <= 2 or n % 2 != 0:
            self.log("错误: 请选择大于2的偶数")
            return
        
        # 计算所有可能的素数对
        pairs = self.find_goldbach_pairs(n)
        
        # 更新图表
        self.goldbach_ax.clear()
        
        if self.show_all_var.get():
            # 显示所有分解方式
            x = [p[0] for p in pairs]
            y = [p[1] for p in pairs]
            
            self.goldbach_ax.scatter(x, y, color='blue', s=50, alpha=0.7)
            self.goldbach_ax.plot([0, n], [n, 0], 'r--', alpha=0.5)
            
            # 添加分解方式的文本
            for i, (a, b) in enumerate(pairs):
                self.goldbach_ax.annotate(f"{a} + {b}", (a, b), xytext=(5, 5),
                                         textcoords='offset points')
            
            self.goldbach_ax.set_title(f"{n}的哥德巴赫分解 ({len(pairs)}种方式)")
            self.goldbach_ax.set_xlabel("素数 p")
            self.goldbach_ax.set_ylabel("素数 q")
            self.goldbach_ax.grid(True, linestyle='--', alpha=0.7)
            self.goldbach_ax.set_xlim(0, n)
            self.goldbach_ax.set_ylim(0, n)
            
            # 更新结果文本
            result_text = f"{n} = {pairs[0][0]} + {pairs[0][1]}"
            if len(pairs) > 1:
                result_text += f" 等 {len(pairs)} 种分解方式"
            self.goldbach_result_label.config(text=result_text)
            self.log(f"哥德巴赫分解: {n} = {pairs[0][0]} + {pairs[0][1]} ({len(pairs)}种方式)")
        else:
            # 只显示一种分解方式
            if pairs:
                a, b = pairs[0]
                self.goldbach_ax.bar(['p', 'q'], [a, b], color=['blue', 'green'])
                self.goldbach_ax.set_title(f"{n} = {a} + {b}")
                self.goldbach_ax.set_ylim(0, n)
                
                # 更新结果文本
                self.goldbach_result_label.config(text=f"{n} = {a} + {b}")
                self.log(f"哥德巴赫分解: {n} = {a} + {b}")
        
        self.goldbach_fig.tight_layout()
        self.goldbach_canvas.draw()
    
    def update_chen_theorem_demo(self):
        """更新陈氏定理演示"""
        n = self.even_var.get()
        
        # 检查是否为偶数且大于2
        if n <= 2 or n % 2 != 0:
            self.log("错误: 请选择大于2的偶数")
            return
        
        # 计算陈氏定理的分解
        decomposition = self.find_chen_decomposition(n)
        
        # 更新图表
        self.chen_ax.clear()
        
        if decomposition:
            p, q, r = decomposition
            
            if r == 1:
                # 这是一个真正的"1+1"情况
                self.chen_ax.bar(['p', 'q'], [p, q], color=['blue', 'green'])
                self.chen_ax.set_title(f"{n} = {p} + {q} (素数+素数)")
                result_text = f"{n} = {p} + {q}"
                self.log(f"陈氏定理分解: {n} = {p} + {q} (1+1)")
            else:
                # 这是一个"1+2"情况
                self.chen_ax.bar(['p', 'q×r'], [p, q*r], color=['blue', 'orange'])
                self.chen_ax.set_title(f"{n} = {p} + {q}×{r} (素数+殆素数)")
                result_text = f"{n} = {p} + {q}×{r}"
                self.log(f"陈氏定理分解: {n} = {p} + {q}×{r} (1+2)")
            
            self.chen_ax.set_ylim(0, n)
            self.chen_ax.grid(True, linestyle='--', alpha=0.7)
            
            # 更新结果文本
            self.chen_result_label.config(text=result_text)
        else:
            self.chen_result_label.config(text=f"未能找到{n}的陈氏分解 (这在数学上是不可能的)")
            self.log(f"错误: 未能找到{n}的陈氏分解 (这在数学上是不可能的)")
        
        self.chen_fig.tight_layout()
        self.chen_canvas.draw()
    
    def find_goldbach_pairs(self, n):
        """找到偶数n的所有哥德巴赫分解方式"""
        pairs = []
        for p in range(2, n//2 + 1):
            if isprime(p) and isprime(n - p):
                pairs.append((p, n - p))
        return pairs
    
    def find_chen_decomposition(self, n):
        """找到偶数n的陈氏定理分解方式（p + q*r）"""
        # 首先尝试找到真正的"1+1"分解
        for p in range(2, n):
            if isprime(p) and isprime(n - p):
                return (p, n - p, 1)  # 返回(p, q, 1)表示这是一个真正的"1+1"
        
        # 如果找不到"1+1"分解，则寻找"1+2"分解
        for p in range(2, n):
            if not isprime(p):
                continue
                
            remainder = n - p
            if remainder < 2:
                continue
                
            # 尝试将remainder分解为q*r，其中q是素数，r是素数或1
            if isprime(remainder):
                return (p, remainder, 1)  # remainder是素数的情况
            
            # 尝试找到remainder的最小素因子
            for q in sieve.primerange(2, int(remainder**0.5) + 1):
                if remainder % q == 0:
                    r = remainder // q
                    if isprime(r) or r == 1:
                        return (p, q, r)
            
            # 如果remainder是一个大合数，我们简单地选择它的最小素因子和商
            for q in sieve.primerange(2, int(remainder**0.5) + 1):
                if remainder % q == 0:
                    r = remainder // q
                    return (p, q, r)
        
        # 如果都失败了（在数学上这是不可能的）
        return None

if __name__ == "__main__":
    root = tk.Tk()
    app = GoldbachChenDemoApp(root)
    root.mainloop()  