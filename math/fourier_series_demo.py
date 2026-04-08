import tkinter as tk
from tkinter import ttk, messagebox
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib
from matplotlib.animation import FuncAnimation
# 多种函数类型：支持方波、三角波、锯齿波、半波整流和全波整流等常见函数
# 参数调整：可以调整频率和傅里叶级数的项数
# 动态演示：提供动画功能，逐步增加级数项数，展示逼近过程
# 频谱分析：显示各次谐波的振幅，直观展示频率成分
# 误差分析：计算并显示原始函数与傅里叶级数之间的均方误差
# 设置matplotlib支持中文显示
matplotlib.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
matplotlib.rcParams["axes.unicode_minus"] = False  # 解决负号显示问题

class FourierSeriesDemoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("傅里叶级数演示")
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
        self.top_right_frame = ttk.LabelFrame(self.right_frame, text="函数逼近", padding=10)
        self.top_right_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=5)
        
        self.bottom_right_frame = ttk.LabelFrame(self.right_frame, text="频谱分析", padding=10)
        self.bottom_right_frame.pack(side=tk.BOTTOM, fill=tk.BOTH, expand=True, pady=5)
        
        # 初始化数据
        self.selected_function = "方波"  # 移动到这里确保在init_left_frame前初始化
        self.num_terms = 5
        self.x_range = (-np.pi, np.pi)
        self.frequency = 1.0
        self.animation = None
        
        # 初始化UI组件
        self.init_left_frame()
        self.init_top_right_frame()
        self.init_bottom_right_frame()
        
        # 生成初始图形
        self.update_plots()
    
    def init_left_frame(self):
        """初始化左侧参数设置面板"""
        # 函数类型选择
        ttk.Label(self.left_frame, text="函数类型:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.function_var = tk.StringVar(value="方波")
        function_types = ["方波", "三角波", "锯齿波", "半波整流", "全波整流"]
        function_combo = ttk.Combobox(self.left_frame, textvariable=self.function_var, values=function_types, width=15)
        function_combo.grid(row=0, column=1, sticky=tk.W, pady=5)
        function_combo.bind("<<ComboboxSelected>>", self.on_function_changed)
        
        # 频率设置
        ttk.Label(self.left_frame, text="频率 (Hz):").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.frequency_var = tk.DoubleVar(value=1.0)
        ttk.Scale(self.left_frame, variable=self.frequency_var, from_=0.1, to=5.0, orient=tk.HORIZONTAL,
                 command=lambda s: self.frequency_var.set(round(float(s), 1))).grid(row=1, column=1, sticky=(tk.W, tk.E), pady=2)
        self.frequency_label = ttk.Label(self.left_frame, textvariable=tk.StringVar(value="1.0"))
        self.frequency_label.grid(row=1, column=2, sticky=tk.W, padx=5, pady=2)
        self.frequency_var.trace_add("write", lambda *args: self.frequency_label.config(text=f"{self.frequency_var.get():.1f}"))
        
        # 项数设置
        ttk.Label(self.left_frame, text="级数项数:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.num_terms_var = tk.IntVar(value=5)
        ttk.Scale(self.left_frame, variable=self.num_terms_var, from_=1, to=50, orient=tk.HORIZONTAL,
                 command=lambda s: self.num_terms_var.set(int(float(s)))).grid(row=2, column=1, sticky=(tk.W, tk.E), pady=2)
        self.num_terms_label = ttk.Label(self.left_frame, textvariable=tk.StringVar(value="5"))
        self.num_terms_label.grid(row=2, column=2, sticky=tk.W, padx=5, pady=2)
        self.num_terms_var.trace_add("write", lambda *args: self.num_terms_label.config(text=str(self.num_terms_var.get())))
        
        # 动画控制
        self.animate_btn = ttk.Button(self.left_frame, text="播放动画", command=self.toggle_animation)
        self.animate_btn.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=20)
        
        # 函数公式说明
        self.formula_label = ttk.Label(self.left_frame, text="", wraplength=250, justify=tk.LEFT)
        self.formula_label.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        
        # 更新公式显示
        self.update_formula()
    
    def init_top_right_frame(self):
        """初始化右侧顶部函数逼近区域"""
        # 创建函数逼近图
        self.approx_fig = Figure(figsize=(6, 5), dpi=100)
        self.approx_ax = self.approx_fig.add_subplot(111)
        self.approx_canvas = FigureCanvasTkAgg(self.approx_fig, master=self.top_right_frame)
        self.approx_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def init_bottom_right_frame(self):
        """初始化右侧底部频谱分析区域"""
        # 创建频谱分析图
        self.spectrum_fig = Figure(figsize=(6, 5), dpi=100)
        self.spectrum_ax = self.spectrum_fig.add_subplot(111)
        self.spectrum_canvas = FigureCanvasTkAgg(self.spectrum_fig, master=self.bottom_right_frame)
        self.spectrum_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def on_function_changed(self, event=None):
        """处理函数类型变化事件"""
        self.selected_function = self.function_var.get()
        self.update_formula()
        self.update_plots()
    
    def update_formula(self):
        """更新函数公式显示"""
        formulas = {
            "方波": r"$f(t) = \frac{4}{\pi} \sum_{n=1,3,5...}^{\infty} \frac{1}{n} \sin(n\omega t)$",
            "三角波": r"$f(t) = \frac{8}{\pi^2} \sum_{n=1,3,5...}^{\infty} \frac{(-1)^{(n-1)/2}}{n^2} \cos(n\omega t)$",
            "锯齿波": r"$f(t) = \frac{2}{\pi} \sum_{n=1}^{\infty} \frac{(-1)^{n+1}}{n} \sin(n\omega t)$",
            "半波整流": r"$f(t) = \frac{1}{\pi} + \frac{1}{2} \sin(\omega t) - \frac{2}{\pi} \sum_{n=2,4,6...}^{\infty} \frac{1}{n^2-1} \cos(n\omega t)$",
            "全波整流": r"$f(t) = \frac{2}{\pi} - \frac{4}{\pi} \sum_{n=2,4,6...}^{\infty} \frac{1}{n^2-1} \cos(n\omega t)$"
        }
        
        self.formula_label.config(text=formulas.get(self.selected_function, ""))
    
    def toggle_animation(self):
        """切换动画状态"""
        # 安全检查动画是否正在运行
        animation_active = False
        if hasattr(self, 'animation') and self.animation is not None:
            try:
                # 尝试获取事件源状态
                animation_active = self.animation.event_source.is_running()
            except (AttributeError, RuntimeError):
                # 如果无法获取状态，默认认为没有运行
                animation_active = False
        
        if not animation_active:
            # 创建新动画
            self.animation = FuncAnimation(
                self.approx_fig,
                self.update_animation,
                frames=range(1, self.num_terms_var.get() + 1),
                interval=500,  # 每帧间隔500毫秒
                repeat=False   # 不重复播放
            )
            self.animate_btn.config(text="暂停动画")
            
            # 强制画布更新
            self.approx_canvas.draw_idle()
        else:
            # 暂停当前动画
            self.animation.event_source.stop()
            self.animate_btn.config(text="继续动画")
    
    def update_animation(self, frame):
        """更新动画帧"""
        self.num_terms_var.set(frame)
        self.update_plots()
        return self.approx_ax.lines  # 返回需要更新的艺术家对象
    
    def update_plots(self):
        """更新所有图表"""
        self.num_terms = self.num_terms_var.get()
        self.frequency = self.frequency_var.get()
        
        # 生成时间数据
        t = np.linspace(self.x_range[0], self.x_range[1], 1000)
        
        # 计算原始函数和傅里叶级数逼近
        original_function = self.get_original_function(t)
        fourier_approximation = self.calculate_fourier_series(t, self.num_terms)
        
        # 更新函数逼近图
        self.update_approximation_plot(t, original_function, fourier_approximation)
        
        # 更新频谱分析图
        self.update_spectrum_plot()
    
    def get_original_function(self, t):
        """获取原始函数值"""
        omega = 2 * np.pi * self.frequency
        
        if self.selected_function == "方波":
            return np.sign(np.sin(omega * t))
        elif self.selected_function == "三角波":
            return 2 * np.abs(2 * ((t * omega) / (2 * np.pi) - np.floor((t * omega) / (2 * np.pi) + 0.5))) - 1
        elif self.selected_function == "锯齿波":
            return 2 * ((t * omega) / (2 * np.pi) - np.floor((t * omega) / (2 * np.pi) + 0.5))
        elif self.selected_function == "半波整流":
            return np.maximum(np.sin(omega * t), 0)
        elif self.selected_function == "全波整流":
            return np.abs(np.sin(omega * t))
        else:
            return np.zeros_like(t)
    
    def calculate_fourier_series(self, t, num_terms):
        """计算傅里叶级数逼近"""
        omega = 2 * np.pi * self.frequency
        result = np.zeros_like(t)
        
        if self.selected_function == "方波":
            for n in range(1, num_terms + 1, 2):  # 仅奇数项
                result += (4 / (n * np.pi)) * np.sin(n * omega * t)
        elif self.selected_function == "三角波":
            for n in range(1, num_terms + 1, 2):  # 仅奇数项
                sign = (-1) ** ((n - 1) // 2)
                result += (8 / (np.pi ** 2 * n ** 2)) * sign * np.cos(n * omega * t)
        elif self.selected_function == "锯齿波":
            for n in range(1, num_terms + 1):
                sign = (-1) ** (n + 1)
                result += (2 / (np.pi * n)) * sign * np.sin(n * omega * t)
        elif self.selected_function == "半波整流":
            # 直流分量
            result += 1 / np.pi
            
            # 基波分量
            result += 0.5 * np.sin(omega * t)
            
            # 谐波分量
            for n in range(2, num_terms + 1, 2):  # 仅偶数项
                result += (-2 / (np.pi * (n ** 2 - 1))) * np.cos(n * omega * t)
        elif self.selected_function == "全波整流":
            # 直流分量
            result += 2 / np.pi
            
            # 谐波分量
            for n in range(2, num_terms + 1, 2):  # 仅偶数项
                result += (-4 / (np.pi * (n ** 2 - 1))) * np.cos(n * omega * t)
        
        return result
    
    def update_approximation_plot(self, t, original, approximation):
        """更新函数逼近图"""
        self.approx_ax.clear()
        
        # 绘制原始函数
        self.approx_ax.plot(t, original, 'b-', label='原始函数', alpha=0.7)
        
        # 绘制傅里叶级数逼近
        self.approx_ax.plot(t, approximation, 'r-', label=f'傅里叶级数 (n={self.num_terms})')
        
        # 设置图表属性
        self.approx_ax.set_title(f'{self.selected_function}的傅里叶级数逼近')
        self.approx_ax.set_xlabel('时间')
        self.approx_ax.set_ylabel('幅度')
        self.approx_ax.grid(True, linestyle='--', alpha=0.7)
        self.approx_ax.legend()
        
        # 添加误差说明
        error = np.mean((original - approximation) ** 2)
        self.approx_ax.text(0.05, 0.05, f'均方误差: {error:.6f}', transform=self.approx_ax.transAxes,
                         bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        self.approx_fig.tight_layout()
        self.approx_canvas.draw()
    
    def update_spectrum_plot(self):
        """更新频谱分析图"""
        self.spectrum_ax.clear()
        
        # 计算各谐波的振幅
        n_values = np.arange(1, self.num_terms + 1)
        amplitudes = np.zeros_like(n_values, dtype=float)
        
        if self.selected_function == "方波":
            amplitudes = [4 / (n * np.pi) if n % 2 != 0 else 0 for n in n_values]
        elif self.selected_function == "三角波":
            amplitudes = [8 / (np.pi ** 2 * n ** 2) if n % 2 != 0 else 0 for n in n_values]
            for i, n in enumerate(n_values):
                if n % 2 != 0:
                    amplitudes[i] *= (-1) ** ((n - 1) // 2)
            amplitudes = np.abs(amplitudes)
        elif self.selected_function == "锯齿波":
            amplitudes = [2 / (np.pi * n) for n in n_values]
        elif self.selected_function == "半波整流":
            amplitudes[0] = 1 / np.pi  # 直流分量
            amplitudes[1] = 0.5       # 基波分量
            for i, n in enumerate(n_values[2:]):
                if n % 2 == 0:
                    amplitudes[i+2] = 2 / (np.pi * (n ** 2 - 1))
        elif self.selected_function == "全波整流":
            amplitudes[0] = 2 / np.pi  # 直流分量
            for i, n in enumerate(n_values[1:]):
                if n % 2 == 0:
                    amplitudes[i+1] = 4 / (np.pi * (n ** 2 - 1))
        
        # 绘制频谱图
        self.spectrum_ax.stem(n_values, amplitudes, linefmt='b-', markerfmt='bo', basefmt='r-')
        
        # 设置图表属性
        self.spectrum_ax.set_title(f'{self.selected_function}的频谱分析')
        self.spectrum_ax.set_xlabel('谐波次数')
        self.spectrum_ax.set_ylabel('振幅')
        self.spectrum_ax.grid(True, linestyle='--', alpha=0.7)
        
        self.spectrum_fig.tight_layout()
        self.spectrum_canvas.draw()

if __name__ == "__main__":
    root = tk.Tk()
    app = FourierSeriesDemoApp(root)
    root.mainloop()  