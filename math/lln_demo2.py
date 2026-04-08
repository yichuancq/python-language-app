import tkinter as tk
from tkinter import ttk, messagebox
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib
import random

# 设置matplotlib支持中文显示
matplotlib.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
matplotlib.rcParams["axes.unicode_minus"] = False  # 解决负号显示问题

class LLNDemoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("大数定理演示")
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
        self.top_right_frame = ttk.Frame(self.right_frame)
        self.top_right_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        
        self.bottom_right_frame = ttk.LabelFrame(self.right_frame, text="统计信息", padding=10)
        self.bottom_right_frame.pack(side=tk.BOTTOM, fill=tk.X, expand=False, pady=5)
        
        # 初始化UI组件
        self.init_left_frame()
        self.init_top_right_frame()
        self.init_bottom_right_frame()
        
        # 初始化数据
        self.sample_means = []
        self.population_distribution = "normal"
        self.max_sample_size = 1000
        self.step_size = 10
        self.num_trials = 5
        
        # 生成初始分布
        self.generate_distribution()
    
    def init_left_frame(self):
        """初始化左侧参数设置面板"""
        # 总体分布类型选择
        ttk.Label(self.left_frame, text="总体分布类型:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.distribution_var = tk.StringVar(value="normal")
        distribution_types = [
            ("正态分布", "normal"), 
            ("均匀分布", "uniform"),
            ("指数分布", "exponential"),
            ("二项分布", "binomial"),
            ("泊松分布", "poisson")
        ]
        
        for i, (text, value) in enumerate(distribution_types):
            ttk.Radiobutton(self.left_frame, text=text, variable=self.distribution_var, value=value,
                           command=self.update_parameter_frame).grid(row=i+1, column=0, sticky=tk.W, pady=2)
        
        # 参数面板框架
        self.param_frame = ttk.LabelFrame(self.left_frame, text="分布参数", padding=10)
        self.param_frame.grid(row=6, column=0, sticky=(tk.W, tk.E), pady=10)
        
        # 最大样本量设置
        ttk.Label(self.left_frame, text="最大样本量:").grid(row=7, column=0, sticky=tk.W, pady=5)
        self.max_sample_size_var = tk.IntVar(value=1000)
        ttk.Scale(self.left_frame, variable=self.max_sample_size_var, from_=100, to=5000, orient=tk.HORIZONTAL,
                 command=lambda s: self.max_sample_size_var.set(int(float(s)))).grid(row=8, column=0, sticky=(tk.W, tk.E), pady=2)
        self.max_sample_size_label = ttk.Label(self.left_frame, textvariable=tk.StringVar(value="1000"))
        self.max_sample_size_label.grid(row=9, column=0, sticky=tk.E, pady=2)
        self.max_sample_size_var.trace_add("write", lambda *args: self.max_sample_size_label.config(text=str(self.max_sample_size_var.get())))
        
        # 步长设置
        ttk.Label(self.left_frame, text="步长:").grid(row=10, column=0, sticky=tk.W, pady=5)
        self.step_size_var = tk.IntVar(value=10)
        ttk.Scale(self.left_frame, variable=self.step_size_var, from_=1, to=100, orient=tk.HORIZONTAL,
                 command=lambda s: self.step_size_var.set(int(float(s)))).grid(row=11, column=0, sticky=(tk.W, tk.E), pady=2)
        self.step_size_label = ttk.Label(self.left_frame, textvariable=tk.StringVar(value="10"))
        self.step_size_label.grid(row=12, column=0, sticky=tk.E, pady=2)
        self.step_size_var.trace_add("write", lambda *args: self.step_size_label.config(text=str(self.step_size_var.get())))
        
        # 试验次数设置
        ttk.Label(self.left_frame, text="试验次数:").grid(row=13, column=0, sticky=tk.W, pady=5)
        self.num_trials_var = tk.IntVar(value=5)
        ttk.Scale(self.left_frame, variable=self.num_trials_var, from_=1, to=20, orient=tk.HORIZONTAL,
                 command=lambda s: self.num_trials_var.set(int(float(s)))).grid(row=14, column=0, sticky=(tk.W, tk.E), pady=2)
        self.num_trials_label = ttk.Label(self.left_frame, textvariable=tk.StringVar(value="5"))
        self.num_trials_label.grid(row=15, column=0, sticky=tk.E, pady=2)
        self.num_trials_var.trace_add("write", lambda *args: self.num_trials_label.config(text=str(self.num_trials_var.get())))
        
        # 生成按钮
        self.generate_btn = ttk.Button(self.left_frame, text="生成样本", command=self.generate_distribution)
        self.generate_btn.grid(row=16, column=0, sticky=(tk.W, tk.E), pady=20)
        
        # 初始化参数面板
        self.update_parameter_frame()
    
    def init_top_right_frame(self):
        """初始化右侧顶部图表区域"""
        # 创建笔记本（选项卡）
        self.notebook = ttk.Notebook(self.top_right_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # 总体分布图选项卡
        self.population_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.population_frame, text="总体分布")
        
        # 样本均值收敛图选项卡
        self.convergence_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.convergence_frame, text="样本均值收敛")
        
        # 创建总体分布图
        self.population_fig = Figure(figsize=(6, 5), dpi=100)
        self.population_ax = self.population_fig.add_subplot(111)
        self.population_canvas = FigureCanvasTkAgg(self.population_fig, master=self.population_frame)
        self.population_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # 创建样本均值收敛图
        self.convergence_fig = Figure(figsize=(6, 5), dpi=100)
        self.convergence_ax = self.convergence_fig.add_subplot(111)
        self.convergence_canvas = FigureCanvasTkAgg(self.convergence_fig, master=self.convergence_frame)
        self.convergence_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def init_bottom_right_frame(self):
        """初始化右侧底部统计信息区域"""
        # 创建统计信息表格
        columns = ("统计量", "总体", "样本均值分布")
        self.stats_tree = ttk.Treeview(self.bottom_right_frame, columns=columns, show="headings", height=4)
        
        for col in columns:
            self.stats_tree.heading(col, text=col)
            if col == "统计量":
                self.stats_tree.column(col, width=150, anchor=tk.CENTER)
            else:
                self.stats_tree.column(col, width=200, anchor=tk.CENTER)
        
        self.stats_tree.pack(fill=tk.BOTH, expand=True)
    
    def update_parameter_frame(self):
        """更新参数面板根据选择的分布类型"""
        # 清除当前参数面板
        for widget in self.param_frame.winfo_children():
            widget.destroy()
        
        # 获取当前分布类型
        self.population_distribution = self.distribution_var.get()
        
        # 根据分布类型创建不同的参数控件
        if self.population_distribution == "normal":
            # 正态分布参数
            ttk.Label(self.param_frame, text="均值 μ:").grid(row=0, column=0, sticky=tk.W, pady=2)
            self.mu_var = tk.DoubleVar(value=0)
            ttk.Scale(self.param_frame, variable=self.mu_var, from_=-5, to=5, orient=tk.HORIZONTAL,
                     command=lambda s: self.mu_var.set(round(float(s), 1))).grid(row=0, column=1, sticky=(tk.W, tk.E), pady=2)
            self.mu_label = ttk.Label(self.param_frame, textvariable=tk.StringVar(value="0.0"))
            self.mu_label.grid(row=0, column=2, sticky=tk.W, padx=5, pady=2)
            self.mu_var.trace_add("write", lambda *args: self.mu_label.config(text=f"{self.mu_var.get():.1f}"))
            
            ttk.Label(self.param_frame, text="标准差 σ:").grid(row=1, column=0, sticky=tk.W, pady=2)
            self.sigma_var = tk.DoubleVar(value=1)
            ttk.Scale(self.param_frame, variable=self.sigma_var, from_=0.1, to=5, orient=tk.HORIZONTAL,
                     command=lambda s: self.sigma_var.set(round(float(s), 1))).grid(row=1, column=1, sticky=(tk.W, tk.E), pady=2)
            self.sigma_label = ttk.Label(self.param_frame, textvariable=tk.StringVar(value="1.0"))
            self.sigma_label.grid(row=1, column=2, sticky=tk.W, padx=5, pady=2)
            self.sigma_var.trace_add("write", lambda *args: self.sigma_label.config(text=f"{self.sigma_var.get():.1f}"))
            
        elif self.population_distribution == "uniform":
            # 均匀分布参数
            ttk.Label(self.param_frame, text="下限 a:").grid(row=0, column=0, sticky=tk.W, pady=2)
            self.a_var = tk.DoubleVar(value=0)
            ttk.Entry(self.param_frame, textvariable=self.a_var, width=10).grid(row=0, column=1, sticky=tk.W, pady=2)
            
            ttk.Label(self.param_frame, text="上限 b:").grid(row=1, column=0, sticky=tk.W, pady=2)
            self.b_var = tk.DoubleVar(value=1)
            ttk.Entry(self.param_frame, textvariable=self.b_var, width=10).grid(row=1, column=1, sticky=tk.W, pady=2)
            
        elif self.population_distribution == "exponential":
            # 指数分布参数
            ttk.Label(self.param_frame, text="参数 λ:").grid(row=0, column=0, sticky=tk.W, pady=2)
            self.lambda_var = tk.DoubleVar(value=1)
            ttk.Scale(self.param_frame, variable=self.lambda_var, from_=0.1, to=5, orient=tk.HORIZONTAL,
                     command=lambda s: self.lambda_var.set(round(float(s), 1))).grid(row=0, column=1, sticky=(tk.W, tk.E), pady=2)
            self.lambda_label = ttk.Label(self.param_frame, textvariable=tk.StringVar(value="1.0"))
            self.lambda_label.grid(row=0, column=2, sticky=tk.W, padx=5, pady=2)
            self.lambda_var.trace_add("write", lambda *args: self.lambda_label.config(text=f"{self.lambda_var.get():.1f}"))
            
        elif self.population_distribution == "binomial":
            # 二项分布参数
            ttk.Label(self.param_frame, text="试验次数 n:").grid(row=0, column=0, sticky=tk.W, pady=2)
            self.binomial_n_var = tk.IntVar(value=10)
            ttk.Scale(self.param_frame, variable=self.binomial_n_var, from_=1, to=50, orient=tk.HORIZONTAL,
                     command=lambda s: self.binomial_n_var.set(int(float(s)))).grid(row=0, column=1, sticky=(tk.W, tk.E), pady=2)
            self.binomial_n_label = ttk.Label(self.param_frame, textvariable=tk.StringVar(value="10"))
            self.binomial_n_label.grid(row=0, column=2, sticky=tk.W, padx=5, pady=2)
            self.binomial_n_var.trace_add("write", lambda *args: self.binomial_n_label.config(text=str(self.binomial_n_var.get())))
            
            ttk.Label(self.param_frame, text="成功概率 p:").grid(row=1, column=0, sticky=tk.W, pady=2)
            self.binomial_p_var = tk.DoubleVar(value=0.5)
            ttk.Scale(self.param_frame, variable=self.binomial_p_var, from_=0.1, to=0.9, orient=tk.HORIZONTAL,
                     command=lambda s: self.binomial_p_var.set(round(float(s), 1))).grid(row=1, column=1, sticky=(tk.W, tk.E), pady=2)
            self.binomial_p_label = ttk.Label(self.param_frame, textvariable=tk.StringVar(value="0.5"))
            self.binomial_p_label.grid(row=1, column=2, sticky=tk.W, padx=5, pady=2)
            self.binomial_p_var.trace_add("write", lambda *args: self.binomial_p_label.config(text=f"{self.binomial_p_var.get():.1f}"))
            
        elif self.population_distribution == "poisson":
            # 泊松分布参数
            ttk.Label(self.param_frame, text="参数 λ:").grid(row=0, column=0, sticky=tk.W, pady=2)
            self.poisson_lambda_var = tk.DoubleVar(value=3)
            ttk.Scale(self.param_frame, variable=self.poisson_lambda_var, from_=0.1, to=10, orient=tk.HORIZONTAL,
                     command=lambda s: self.poisson_lambda_var.set(round(float(s), 1))).grid(row=0, column=1, sticky=(tk.W, tk.E), pady=2)
            self.poisson_lambda_label = ttk.Label(self.param_frame, textvariable=tk.StringVar(value="3.0"))
            self.poisson_lambda_label.grid(row=0, column=2, sticky=tk.W, padx=5, pady=2)
            self.poisson_lambda_var.trace_add("write", lambda *args: self.poisson_lambda_label.config(text=f"{self.poisson_lambda_var.get():.1f}"))
    
    def generate_distribution(self):
        """生成并显示分布"""
        try:
            self.max_sample_size = self.max_sample_size_var.get()
            self.step_size = self.step_size_var.get()
            self.num_trials = self.num_trials_var.get()
            
            # 生成总体样本（用于可视化总体分布）
            population_size = 100000
            if self.population_distribution == "normal":
                mu = self.mu_var.get()
                sigma = self.sigma_var.get()
                population = np.random.normal(mu, sigma, population_size)
                theoretical_mean = mu
                theoretical_std = sigma
                
            elif self.population_distribution == "uniform":
                a = self.a_var.get()
                b = self.b_var.get()
                if a >= b:
                    messagebox.showerror("参数错误", "请确保 a < b")
                    return
                population = np.random.uniform(a, b, population_size)
                theoretical_mean = (a + b) / 2
                theoretical_std = np.sqrt((b - a)**2 / 12)
                
            elif self.population_distribution == "exponential":
                lambda_val = self.lambda_var.get()
                population = np.random.exponential(1/lambda_val, population_size)
                theoretical_mean = 1/lambda_val
                theoretical_std = 1/lambda_val
                
            elif self.population_distribution == "binomial":
                n = self.binomial_n_var.get()
                p = self.binomial_p_var.get()
                population = np.random.binomial(n, p, population_size)
                theoretical_mean = n * p
                theoretical_std = np.sqrt(n * p * (1 - p))
                
            elif self.population_distribution == "poisson":
                lambda_val = self.poisson_lambda_var.get()
                population = np.random.poisson(lambda_val, population_size)
                theoretical_mean = lambda_val
                theoretical_std = np.sqrt(lambda_val)
            
            # 生成不同样本量下的样本均值
            sample_sizes = np.arange(self.step_size, self.max_sample_size + 1, self.step_size)
            self.sample_means = np.zeros((self.num_trials, len(sample_sizes)))
            
            for trial in range(self.num_trials):
                for i, size in enumerate(sample_sizes):
                    sample = np.random.choice(population, size)
                    self.sample_means[trial, i] = np.mean(sample)
            
            # 更新图表
            self.update_population_plot(population)
            self.update_convergence_plot(sample_sizes, theoretical_mean)
            self.update_statistics(population, theoretical_mean, theoretical_std, theoretical_std/np.sqrt(self.max_sample_size))
            
        except Exception as e:
            messagebox.showerror("错误", f"生成分布时出错: {str(e)}")
    
    def update_population_plot(self, population):
        """更新总体分布图"""
        self.population_ax.clear()
        
        # 根据分布类型调整直方图参数
        if self.population_distribution in ["binomial", "poisson"]:
            # 离散分布使用条形图
            unique, counts = np.unique(population, return_counts=True)
            self.population_ax.bar(unique, counts/sum(counts), alpha=0.7)
            self.population_ax.set_title(f"总体分布 ({self.get_distribution_name()})")
            self.population_ax.set_xlabel("值")
            self.population_ax.set_ylabel("概率")
        else:
            # 连续分布使用直方图
            self.population_ax.hist(population, bins=50, density=True, alpha=0.7, color='skyblue')
            self.population_ax.set_title(f"总体分布 ({self.get_distribution_name()})")
            self.population_ax.set_xlabel("值")
            self.population_ax.set_ylabel("密度")
        
        # 添加总体均值参考线
        self.population_ax.axvline(np.mean(population), color='red', linestyle='--', label=f'总体均值: {np.mean(population):.4f}')
        self.population_ax.legend()
        
        self.population_ax.grid(True, linestyle='--', alpha=0.7)
        self.population_fig.tight_layout()
        self.population_canvas.draw()
    
    def update_convergence_plot(self, sample_sizes, theoretical_mean):
        """更新样本均值收敛图"""
        self.convergence_ax.clear()
        
        # 绘制多次试验的样本均值随样本量变化的曲线
        colors = plt.cm.rainbow(np.linspace(0, 1, self.num_trials))
        for trial in range(self.num_trials):
            self.convergence_ax.plot(sample_sizes, self.sample_means[trial], label=f'试验 {trial+1}', 
                                    color=colors[trial], alpha=0.7)
        
        # 添加理论均值参考线
        self.convergence_ax.axhline(y=theoretical_mean, color='r', linestyle='--', 
                                  label=f'理论均值: {theoretical_mean:.4f}')
        
        # 添加说明文本
        self.convergence_ax.text(0.05, 0.05, 
                                f"最大样本量 = {self.max_sample_size}\n"
                                f"步长 = {self.step_size}\n"
                                f"试验次数 = {self.num_trials}",
                                transform=self.convergence_ax.transAxes,
                                verticalalignment='bottom',
                                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        self.convergence_ax.set_title("样本均值随样本量的收敛趋势")
        self.convergence_ax.set_xlabel("样本量")
        self.convergence_ax.set_ylabel("样本均值")
        self.convergence_ax.grid(True, linestyle='--', alpha=0.7)
        self.convergence_ax.legend(loc='best')
        
        # 设置x轴为对数刻度，更清晰地展示小样本量的变化
        self.convergence_ax.set_xscale('log')
        
        self.convergence_fig.tight_layout()
        self.convergence_canvas.draw()
    
    def update_statistics(self, population, theoretical_mean, theoretical_std, theoretical_std_of_means):
        """更新统计信息"""
        # 清除现有统计信息
        for item in self.stats_tree.get_children():
            self.stats_tree.delete(item)
        
        # 计算实际统计量
        actual_mean = np.mean(population)
        actual_std = np.std(population)
        
        # 计算最大样本量下的样本均值统计量
        final_means = self.sample_means[:, -1]  # 最后一列是最大样本量的均值
        mean_of_means = np.mean(final_means)
        std_of_means = np.std(final_means)
        bias = abs(mean_of_means - theoretical_mean)
        
        # 添加统计信息到表格
        stats = [
            ("总体均值", f"{actual_mean:.4f} (理论: {theoretical_mean:.4f})", ""),
            ("总体标准差", f"{actual_std:.4f} (理论: {theoretical_std:.4f})", ""),
            ("样本均值的均值", f"", f"{mean_of_means:.4f} (理论: {theoretical_mean:.4f})"),
            ("样本均值的标准差", f"", f"{std_of_means:.4f} (理论: {theoretical_std_of_means:.4f})"),
            ("偏差 (样本均值-总体均值)", f"", f"{bias:.6f}")
        ]
        
        for stat in stats:
            self.stats_tree.insert("", tk.END, values=stat)
    
    def get_distribution_name(self):
        """获取分布的中文名称"""
        names = {
            "normal": "正态分布",
            "uniform": "均匀分布",
            "exponential": "指数分布",
            "binomial": "二项分布",
            "poisson": "泊松分布"
        }
        return names.get(self.population_distribution, "")

if __name__ == "__main__":
    root = tk.Tk()
    app = LLNDemoApp(root)
    root.mainloop()  