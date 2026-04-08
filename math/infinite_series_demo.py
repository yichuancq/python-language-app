
import tkinter as tk
from tkinter import ttk, messagebox
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib
from matplotlib.animation import FuncAnimation
# 多种级数类型：支持调和级数、交错调和级数、几何级数、p - 级数、莱布尼茨级数、指数级数以及泰勒级数等常见无穷级数
# 参数调整：可调整级数项数和级数参数（如几何级数的公比、泰勒级数的 x 值）
# 动态演示：通过动画逐步增加级数项数，展示收敛过程
# 可视化分析：
# 上方图表显示部分和随项数增加的变化趋势
# 下方图表以离散形式展示部分和序列
# 收敛的级数会显示极限值作为参考线
# 数学公式显示：直观展示级数的数学表达式和理论和值
# 设置matplotlib支持中文显示
# 设置matplotlib支持中文显示
matplotlib.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
matplotlib.rcParams["axes.unicode_minus"] = False  # 解决负号显示问题

class InfiniteSeriesDemoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("无穷级数演示")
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
        
        # 创建左右框架
        self.left_frame = ttk.LabelFrame(self.main_frame, text="参数设置", padding=10)
        self.left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=5, pady=5)
        
        self.right_frame = ttk.Frame(self.main_frame)
        self.right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 创建右侧的上下框架
        self.top_right_frame = ttk.LabelFrame(self.right_frame, text="级数收敛", padding=10)
        self.top_right_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=5)
        
        self.bottom_right_frame = ttk.LabelFrame(self.right_frame, text="部分和序列", padding=10)
        self.bottom_right_frame.pack(side=tk.BOTTOM, fill=tk.BOTH, expand=True, pady=5)
        
        # 初始化数据
        self.selected_series = "调和级数"
        self.num_terms = 20
        self.x_range = (1, 100)
        self.animation = None
        
        # 创建控制变量
        self.series_var = tk.StringVar(value="调和级数")
        self.param_var = tk.DoubleVar(value=0.5)
        self.num_terms_var = tk.IntVar(value=20)
        
        # 初始化UI组件
        self.init_left_frame()
        self.init_top_right_frame()
        self.init_bottom_right_frame()
        
        # 生成初始图形
        self.update_plots()
    
    def init_left_frame(self):
        """初始化左侧参数设置面板"""
        # 级数类型选择
        ttk.Label(self.left_frame, text="级数类型:").grid(row=0, column=0, sticky=tk.W, pady=5)
        series_types = [
            "调和级数", "交错调和级数", "几何级数", 
            "p-级数 (p=2)", "p-级数 (p=3)", "莱布尼茨级数", 
            "指数级数", "泰勒级数 (e^x)", "泰勒级数 (sinx)"
        ]
        series_combo = ttk.Combobox(self.left_frame, textvariable=self.series_var, values=series_types, width=20)
        series_combo.grid(row=0, column=1, sticky=tk.W, pady=5)
        series_combo.bind("<<ComboboxSelected>>", self.on_series_changed)
        
        # 参数设置 (针对几何级数和泰勒级数)
        ttk.Label(self.left_frame, text="参数 (r/x):").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Scale(self.left_frame, variable=self.param_var, from_=-0.9, to=0.9, orient=tk.HORIZONTAL,
                 command=lambda s: self.param_var.set(round(float(s), 2))).grid(row=1, column=1, sticky=(tk.W, tk.E), pady=2)
        self.param_label = ttk.Label(self.left_frame, textvariable=tk.StringVar(value="0.5"))
        self.param_label.grid(row=1, column=2, sticky=tk.W, padx=5, pady=2)
        self.param_var.trace_add("write", lambda *args: self.param_label.config(text=f"{self.param_var.get():.2f}"))
        
        # 项数设置
        ttk.Label(self.left_frame, text="级数项数:").grid(row=2, column=0, sticky=tk.W, pady=5)
        ttk.Scale(self.left_frame, variable=self.num_terms_var, from_=5, to=200, orient=tk.HORIZONTAL,
                 command=lambda s: self.num_terms_var.set(int(float(s)))).grid(row=2, column=1, sticky=(tk.W, tk.E), pady=2)
        self.num_terms_label = ttk.Label(self.left_frame, textvariable=tk.StringVar(value="20"))
        self.num_terms_label.grid(row=2, column=2, sticky=tk.W, padx=5, pady=2)
        self.num_terms_var.trace_add("write", lambda *args: self.num_terms_label.config(text=str(self.num_terms_var.get())))
        
        # 动画控制
        self.animate_btn = ttk.Button(self.left_frame, text="播放动画", command=self.toggle_animation)
        self.animate_btn.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=20)
        
        # 级数公式说明
        self.formula_label = ttk.Label(self.left_frame, text="", wraplength=250, justify=tk.LEFT)
        self.formula_label.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        
        # 级数和说明
        self.sum_label = ttk.Label(self.left_frame, text="", wraplength=250, justify=tk.LEFT)
        self.sum_label.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        
        # 更新公式显示
        self.update_formula_and_sum()
    
    def init_top_right_frame(self):
        """初始化右侧顶部级数收敛区域"""
        self.approx_fig = Figure(figsize=(6, 5), dpi=100)
        self.approx_ax = self.approx_fig.add_subplot(111)
        self.approx_canvas = FigureCanvasTkAgg(self.approx_fig, master=self.top_right_frame)
        self.approx_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def init_bottom_right_frame(self):
        """初始化右侧底部部分和序列区域"""
        self.partial_sum_fig = Figure(figsize=(6, 5), dpi=100)
        self.partial_sum_ax = self.partial_sum_fig.add_subplot(111)
        self.partial_sum_canvas = FigureCanvasTkAgg(self.partial_sum_fig, master=self.bottom_right_frame)
        self.partial_sum_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def on_series_changed(self, event=None):
        """处理级数类型变化事件"""
        self.selected_series = self.series_var.get()
        self.update_formula_and_sum()
        self.update_plots()
    
    def update_formula_and_sum(self):
        """动态生成公式和级数和的文本"""
        param = self.param_var.get()
        series = self.selected_series
        
        # 动态生成LaTeX公式
        formula = self.get_series_formula(series, param)
        series_sum = self.get_series_sum(series, param)
        
        self.formula_label.config(text=formula)
        self.sum_label.config(text=series_sum)
    
  
    def get_series_formula(self, series_type, param):
        """根据级数类型返回LaTeX公式字符串"""
        if series_type == "几何级数":
            return fr"$\sum_{{n=0}}^{{\infty}} ar^n = 1 + r + r^2 + \cdots \quad (r = {param})$" 
        elif series_type == "泰勒级数 (e^x)":
            return fr"$\sum_{{{{n=0}}}}^{{\infty}} \frac{{x^n}}{{n!}} \quad (x = {param})$"  
        elif series_type == "泰勒级数 (sinx)":
            return fr"$\sum_{{{{n=0}}}}^{{\infty}} \frac{{(-1)^n x^{{{{2n+1}}}}}}{{(2n+1)!}} \quad (x = {param})$"
         #其他级数类型（无参数的情况）
        elif series_type == "调和级数":
            return r"$\sum_{n=1}^{\infty} \frac{1}{n} = 1 + \frac{1}{2} + \frac{1}{3} + \cdots$"
        elif series_type == "交错调和级数":
            return r"$\sum_{n=1}^{\infty} \frac{(-1)^{n+1}}{n} = 1 - \frac{1}{2} + \frac{1}{3} - \cdots$"
        # 其他无参数的级数公式...
        else:
            return ""

    
    def get_series_sum(self, series_type, param):
        """根据级数类型返回收敛性描述"""
        if series_type == "几何级数":
            if abs(param) < 1:
                return fr"收敛到 $\frac{{1}}{{1-{param}}} = {1/(1-param):.4f}$ (当 $|r| < 1$ 时)"
            else:
                return "发散（公比绝对值≥1）"
        elif series_type == "泰勒级数 (e^x)":
            return fr"收敛到 $e^{{{param}}} \approx {np.exp(param):.4f}$"
        elif series_type == "泰勒级数 (sinx)":
            return fr"收敛到 $\sin({param}) \approx {np.sin(param):.4f}$"
        elif series_type == "调和级数":
            return "发散到无穷大"
        elif series_type == "交错调和级数":
            return "收敛到 $\ln 2 \approx 0.6931$"
        elif series_type == "p-级数 (p=2)":
            return "收敛到 $\frac{\pi^2}{6} \approx 1.6449$"
        elif series_type == "p-级数 (p=3)":
            return "收敛到 $\zeta(3) \approx 1.2021$"
        elif series_type == "莱布尼茨级数":
            return "收敛到 $\frac{\pi}{4} \approx 0.7854$"
        elif series_type == "指数级数":
            return "收敛到 $e \approx 2.7183$"
        else:
            return ""
    
    def toggle_animation(self):
        """切换动画状态"""
        animation_active = False
        if hasattr(self, 'animation') and self.animation is not None:
            try:
                animation_active = self.animation.event_source.is_running()
            except (AttributeError, RuntimeError):
                animation_active = False
        
        if not animation_active:
            self.animation = FuncAnimation(
                self.approx_fig,
                self.update_animation,
                frames=range(5, self.num_terms_var.get() + 1, 5),
                interval=300,
                repeat=False
            )
            self.animate_btn.config(text="暂停动画")
            self.approx_canvas.draw_idle()
        else:
            self.animation.event_source.stop()
            self.animate_btn.config(text="继续动画")
    
    def update_animation(self, frame):
        """更新动画帧"""
        self.num_terms_var.set(frame)
        self.update_plots()
        return self.approx_ax.lines
    
    def update_plots(self):
        """更新所有图表"""
        self.num_terms = self.num_terms_var.get()
        param = self.param_var.get()
        
        # 计算级数的部分和
        n_values = np.arange(1, self.num_terms + 1)
        partial_sums = np.zeros_like(n_values, dtype=float)
        
        for i in range(len(n_values)):
            partial_sums[i] = self.calculate_partial_sum(n_values[i], param)
        
        # 更新级数收敛图
        self.update_convergence_plot(n_values, partial_sums, param)
        
        # 更新部分和序列图
        self.update_partial_sum_plot(n_values, partial_sums, param)
    
    def calculate_partial_sum(self, n, param):
        """计算前n项的部分和"""
        if self.selected_series == "调和级数":
            return sum(1/k for k in range(1, n+1))
        elif self.selected_series == "交错调和级数":
            return sum((-1)**(k+1)/k for k in range(1, n+1))
        elif self.selected_series == "几何级数":
            return sum(param**k for k in range(n))
        elif self.selected_series == "p-级数 (p=2)":
            return sum(1/(k**2) for k in range(1, n+1))
        elif self.selected_series == "p-级数 (p=3)":
            return sum(1/(k**3) for k in range(1, n+1))
        elif self.selected_series == "莱布尼茨级数":
            return sum((-1)**k/(2*k+1) for k in range(n))
        elif self.selected_series == "指数级数":
            return sum(1/np.math.factorial(k) for k in range(n))
        elif self.selected_series == "泰勒级数 (e^x)":
            return sum(param**k/np.math.factorial(k) for k in range(n))
        elif self.selected_series == "泰勒级数 (sinx)":
            return sum((-1)**k * param**(2*k+1)/np.math.factorial(2*k+1) for k in range(n))
        return 0
    
    def get_series_limit(self, param):
        """获取级数的极限值（如果存在）"""
        if self.selected_series == "交错调和级数":
            return np.log(2)
        elif self.selected_series == "几何级数":
            return 1 / (1 - param) if abs(param) < 1 else None
        elif self.selected_series == "p-级数 (p=2)":
            return (np.pi**2) / 6
        elif self.selected_series == "p-级数 (p=3)":
            return 1.2020569  # ζ(3)
        elif self.selected_series == "莱布尼茨级数":
            return np.pi / 4
        elif self.selected_series == "指数级数":
            return np.e
        elif self.selected_series == "泰勒级数 (e^x)":
            return np.exp(param)
        elif self.selected_series == "泰勒级数 (sinx)":
            return np.sin(param)
        return None
    
    def update_convergence_plot(self, n_values, partial_sums, param):
        """更新级数收敛图"""
        self.approx_ax.clear()
        
        # 绘制部分和
        self.approx_ax.plot(n_values, partial_sums, 'b-', label='部分和')
        
        # 如果级数收敛，绘制极限值
        limit = self.get_series_limit(param)
        if limit is not None:
            self.approx_ax.axhline(y=limit, color='r', linestyle='--', label='极限值')
            
            # 计算误差
            errors = np.abs(partial_sums - limit)
            self.approx_ax.text(0.05, 0.95, f'当前误差: {errors[-1]:.6f}', transform=self.approx_ax.transAxes,
                             bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        # 设置图表属性
        self.approx_ax.set_title(f'{self.selected_series}的收敛性')
        self.approx_ax.set_xlabel('项数 n')
        self.approx_ax.set_ylabel('部分和')
        self.approx_ax.grid(True, linestyle='--', alpha=0.7)
        self.approx_ax.legend()
        
        self.approx_fig.tight_layout()
        self.approx_canvas.draw()
    
    def update_partial_sum_plot(self, n_values, partial_sums, param):
        """更新部分和序列图"""
        self.partial_sum_ax.clear()
        
        # 绘制部分和序列
        self.partial_sum_ax.stem(n_values, partial_sums, linefmt='b-', markerfmt='bo', basefmt='r-')
        
        # 如果级数收敛，绘制极限值
        limit = self.get_series_limit(param)
        if limit is not None:
            self.partial_sum_ax.axhline(y=limit, color='r', linestyle='--', label='极限值')
        
        # 设置图表属性
        self.partial_sum_ax.set_title(f'{self.selected_series}的部分和序列')
        self.partial_sum_ax.set_xlabel('项数 n')
        self.partial_sum_ax.set_ylabel('部分和')
        self.partial_sum_ax.grid(True, linestyle='--', alpha=0.7)
        self.partial_sum_ax.legend()
        
        self.partial_sum_fig.tight_layout()
        self.partial_sum_canvas.draw()

if __name__ == "__main__":
    root = tk.Tk()
    app = InfiniteSeriesDemoApp(root)
    root.mainloop()
    