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

class DistributionDemoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("二维随机变量分布演示")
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
        self.samples = []
        self.distribution_type = "normal"
        self.sample_size = 1000
        
        # 生成初始分布
        self.generate_distribution()
    
    def init_left_frame(self):
        """初始化左侧参数设置面板"""
        # 分布类型选择
        ttk.Label(self.left_frame, text="分布类型:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.distribution_var = tk.StringVar(value="normal")
        distribution_types = [("二维正态分布", "normal"), ("二维均匀分布", "uniform"), ("二维指数分布", "exponential")]
        
        for i, (text, value) in enumerate(distribution_types):
            ttk.Radiobutton(self.left_frame, text=text, variable=self.distribution_var, value=value,
                           command=self.update_parameter_frame).grid(row=i+1, column=0, sticky=tk.W, pady=2)
        
        # 参数面板框架
        self.param_frame = ttk.LabelFrame(self.left_frame, text="分布参数", padding=10)
        self.param_frame.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=10)
        
        # 样本量设置
        ttk.Label(self.left_frame, text="样本量:").grid(row=5, column=0, sticky=tk.W, pady=5)
        self.sample_size_var = tk.IntVar(value=1000)
        ttk.Scale(self.left_frame, variable=self.sample_size_var, from_=100, to=5000, orient=tk.HORIZONTAL,
                 command=lambda s: self.sample_size_var.set(int(float(s)))).grid(row=6, column=0, sticky=(tk.W, tk.E), pady=2)
        ttk.Label(self.left_frame, textvariable=self.sample_size_var).grid(row=7, column=0, sticky=tk.E, pady=2)
        
        # 生成按钮
        self.generate_btn = ttk.Button(self.left_frame, text="生成分布", command=self.generate_distribution)
        self.generate_btn.grid(row=8, column=0, sticky=(tk.W, tk.E), pady=20)
        
        # 初始化参数面板
        self.update_parameter_frame()
    
    def init_top_right_frame(self):
        """初始化右侧顶部图表区域"""
        # 创建笔记本（选项卡）
        self.notebook = ttk.Notebook(self.top_right_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # 散点图选项卡
        self.scatter_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.scatter_frame, text="散点图")
        
        # 密度图选项卡
        self.density_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.density_frame, text="概率密度函数")
        
        # 创建散点图
        self.scatter_fig = Figure(figsize=(6, 5), dpi=100)
        self.scatter_ax = self.scatter_fig.add_subplot(111)
        self.scatter_canvas = FigureCanvasTkAgg(self.scatter_fig, master=self.scatter_frame)
        self.scatter_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # 创建密度图
        self.density_fig = Figure(figsize=(6, 5), dpi=100)
        self.density_ax = self.density_fig.add_subplot(111)
        self.density_canvas = FigureCanvasTkAgg(self.density_fig, master=self.density_frame)
        self.density_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def init_bottom_right_frame(self):
        """初始化右侧底部统计信息区域"""
        # 创建统计信息表格
        columns = ("统计量", "值")
        self.stats_tree = ttk.Treeview(self.bottom_right_frame, columns=columns, show="headings", height=4)
        
        for col in columns:
            self.stats_tree.heading(col, text=col)
            if col == "统计量":
                self.stats_tree.column(col, width=150, anchor=tk.CENTER)
            else:
                self.stats_tree.column(col, width=100, anchor=tk.CENTER)
        
        self.stats_tree.pack(fill=tk.BOTH, expand=True)
    
    def update_parameter_frame(self):
        """更新参数面板根据选择的分布类型"""
        # 清除当前参数面板
        for widget in self.param_frame.winfo_children():
            widget.destroy()
        
        # 获取当前分布类型
        self.distribution_type = self.distribution_var.get()
        
        # 根据分布类型创建不同的参数控件
        if self.distribution_type == "normal":
            # 二维正态分布参数
            ttk.Label(self.param_frame, text="均值 μ₁ (X轴):").grid(row=0, column=0, sticky=tk.W, pady=2)
            self.mu1_var = tk.DoubleVar(value=0)
            ttk.Scale(self.param_frame, variable=self.mu1_var, from_=-3, to=3, orient=tk.HORIZONTAL,
                     command=lambda s: self.mu1_var.set(round(float(s), 1))).grid(row=0, column=1, sticky=(tk.W, tk.E), pady=2)
            self.mu1_label = ttk.Label(self.param_frame, textvariable=tk.StringVar(value="0.0"))
            self.mu1_label.grid(row=0, column=2, sticky=tk.W, padx=5, pady=2)
            self.mu1_var.trace_add("write", lambda *args: self.mu1_label.config(text=f"{self.mu1_var.get():.1f}"))
            
            ttk.Label(self.param_frame, text="均值 μ₂ (Y轴):").grid(row=1, column=0, sticky=tk.W, pady=2)
            self.mu2_var = tk.DoubleVar(value=0)
            ttk.Scale(self.param_frame, variable=self.mu2_var, from_=-3, to=3, orient=tk.HORIZONTAL,
                     command=lambda s: self.mu2_var.set(round(float(s), 1))).grid(row=1, column=1, sticky=(tk.W, tk.E), pady=2)
            self.mu2_label = ttk.Label(self.param_frame, textvariable=tk.StringVar(value="0.0"))
            self.mu2_label.grid(row=1, column=2, sticky=tk.W, padx=5, pady=2)
            self.mu2_var.trace_add("write", lambda *args: self.mu2_label.config(text=f"{self.mu2_var.get():.1f}"))
            
            ttk.Label(self.param_frame, text="标准差 σ₁ (X轴):").grid(row=2, column=0, sticky=tk.W, pady=2)
            self.sigma1_var = tk.DoubleVar(value=1)
            ttk.Scale(self.param_frame, variable=self.sigma1_var, from_=0.5, to=3, orient=tk.HORIZONTAL,
                     command=lambda s: self.sigma1_var.set(round(float(s), 1))).grid(row=2, column=1, sticky=(tk.W, tk.E), pady=2)
            self.sigma1_label = ttk.Label(self.param_frame, textvariable=tk.StringVar(value="1.0"))
            self.sigma1_label.grid(row=2, column=2, sticky=tk.W, padx=5, pady=2)
            self.sigma1_var.trace_add("write", lambda *args: self.sigma1_label.config(text=f"{self.sigma1_var.get():.1f}"))
            
            ttk.Label(self.param_frame, text="标准差 σ₂ (Y轴):").grid(row=3, column=0, sticky=tk.W, pady=2)
            self.sigma2_var = tk.DoubleVar(value=1)
            ttk.Scale(self.param_frame, variable=self.sigma2_var, from_=0.5, to=3, orient=tk.HORIZONTAL,
                     command=lambda s: self.sigma2_var.set(round(float(s), 1))).grid(row=3, column=1, sticky=(tk.W, tk.E), pady=2)
            self.sigma2_label = ttk.Label(self.param_frame, textvariable=tk.StringVar(value="1.0"))
            self.sigma2_label.grid(row=3, column=2, sticky=tk.W, padx=5, pady=2)
            self.sigma2_var.trace_add("write", lambda *args: self.sigma2_label.config(text=f"{self.sigma2_var.get():.1f}"))
            
            ttk.Label(self.param_frame, text="相关系数 ρ:").grid(row=4, column=0, sticky=tk.W, pady=2)
            self.rho_var = tk.DoubleVar(value=0)
            ttk.Scale(self.param_frame, variable=self.rho_var, from_=-0.9, to=0.9, orient=tk.HORIZONTAL,
                     command=lambda s: self.rho_var.set(round(float(s), 1))).grid(row=4, column=1, sticky=(tk.W, tk.E), pady=2)
            self.rho_label = ttk.Label(self.param_frame, textvariable=tk.StringVar(value="0.0"))
            self.rho_label.grid(row=4, column=2, sticky=tk.W, padx=5, pady=2)
            self.rho_var.trace_add("write", lambda *args: self.rho_label.config(text=f"{self.rho_var.get():.1f}"))
            
        elif self.distribution_type == "uniform":
            # 二维均匀分布参数
            ttk.Label(self.param_frame, text="X轴范围 [a, b]:").grid(row=0, column=0, sticky=tk.W, pady=2)
            self.a_var = tk.DoubleVar(value=-2)
            ttk.Entry(self.param_frame, textvariable=self.a_var, width=8).grid(row=0, column=1, sticky=tk.W, pady=2)
            
            self.b_var = tk.DoubleVar(value=2)
            ttk.Entry(self.param_frame, textvariable=self.b_var, width=8).grid(row=0, column=1, sticky=tk.E, pady=2)
            
            ttk.Label(self.param_frame, text="Y轴范围 [c, d]:").grid(row=1, column=0, sticky=tk.W, pady=2)
            self.c_var = tk.DoubleVar(value=-2)
            ttk.Entry(self.param_frame, textvariable=self.c_var, width=8).grid(row=1, column=1, sticky=tk.W, pady=2)
            
            self.d_var = tk.DoubleVar(value=2)
            ttk.Entry(self.param_frame, textvariable=self.d_var, width=8).grid(row=1, column=1, sticky=tk.E, pady=2)
            
        elif self.distribution_type == "exponential":
            # 二维指数分布参数
            ttk.Label(self.param_frame, text="参数 λ₁ (X轴):").grid(row=0, column=0, sticky=tk.W, pady=2)
            self.lambda1_var = tk.DoubleVar(value=1)
            ttk.Scale(self.param_frame, variable=self.lambda1_var, from_=0.1, to=3, orient=tk.HORIZONTAL,
                     command=lambda s: self.lambda1_var.set(round(float(s), 1))).grid(row=0, column=1, sticky=(tk.W, tk.E), pady=2)
            self.lambda1_label = ttk.Label(self.param_frame, textvariable=tk.StringVar(value="1.0"))
            self.lambda1_label.grid(row=0, column=2, sticky=tk.W, padx=5, pady=2)
            self.lambda1_var.trace_add("write", lambda *args: self.lambda1_label.config(text=f"{self.lambda1_var.get():.1f}"))
            
            ttk.Label(self.param_frame, text="参数 λ₂ (Y轴):").grid(row=1, column=0, sticky=tk.W, pady=2)
            self.lambda2_var = tk.DoubleVar(value=1)
            ttk.Scale(self.param_frame, variable=self.lambda2_var, from_=0.1, to=3, orient=tk.HORIZONTAL,
                     command=lambda s: self.lambda2_var.set(round(float(s), 1))).grid(row=1, column=1, sticky=(tk.W, tk.E), pady=2)
            self.lambda2_label = ttk.Label(self.param_frame, textvariable=tk.StringVar(value="1.0"))
            self.lambda2_label.grid(row=1, column=2, sticky=tk.W, padx=5, pady=2)
            self.lambda2_var.trace_add("write", lambda *args: self.lambda2_label.config(text=f"{self.lambda2_var.get():.1f}"))
            
            ttk.Label(self.param_frame, text="相关系数 ρ:").grid(row=2, column=0, sticky=tk.W, pady=2)
            self.exp_rho_var = tk.DoubleVar(value=0)
            ttk.Scale(self.param_frame, variable=self.exp_rho_var, from_=0, to=0.8, orient=tk.HORIZONTAL,
                     command=lambda s: self.exp_rho_var.set(round(float(s), 1))).grid(row=2, column=1, sticky=(tk.W, tk.E), pady=2)
            self.exp_rho_label = ttk.Label(self.param_frame, textvariable=tk.StringVar(value="0.0"))
            self.exp_rho_label.grid(row=2, column=2, sticky=tk.W, padx=5, pady=2)
            self.exp_rho_var.trace_add("write", lambda *args: self.exp_rho_label.config(text=f"{self.exp_rho_var.get():.1f}"))
    
    def generate_distribution(self):
        """生成并显示分布"""
        try:
            self.sample_size = self.sample_size_var.get()
            
            if self.distribution_type == "normal":
                # 生成二维正态分布
                mu1 = self.mu1_var.get()
                mu2 = self.mu2_var.get()
                sigma1 = self.sigma1_var.get()
                sigma2 = self.sigma2_var.get()
                rho = self.rho_var.get()
                
                # 生成相关的正态分布样本
                mean = [mu1, mu2]
                cov = [[sigma1**2, rho*sigma1*sigma2], [rho*sigma1*sigma2, sigma2**2]]
                self.samples = np.random.multivariate_normal(mean, cov, self.sample_size)
            
            elif self.distribution_type == "uniform":
                # 生成二维均匀分布
                a = self.a_var.get()
                b = self.b_var.get()
                c = self.c_var.get()
                d = self.d_var.get()
                
                # 确保a < b 和 c < d
                if a >= b or c >= d:
                    messagebox.showerror("参数错误", "请确保 a < b 且 c < d")
                    return
                
                x = np.random.uniform(a, b, self.sample_size)
                y = np.random.uniform(c, d, self.sample_size)
                self.samples = np.column_stack((x, y))
            
            elif self.distribution_type == "exponential":
                # 生成二维指数分布 (使用Farlie-Gumbel-Morgenstern copula)
                lambda1 = self.lambda1_var.get()
                lambda2 = self.lambda2_var.get()
                rho = self.exp_rho_var.get()
                
                u = np.random.uniform(0, 1, self.sample_size)
                v = np.random.uniform(0, 1, self.sample_size)
                
                # 应用FGM copula并确保结果在[0,1]范围内
                v_copula = v + rho * v * (1 - v)
                v_copula = np.clip(v_copula, 1e-10, 1 - 1e-10)  # 更严格的边界处理
                
                # 转换为指数分布
                x = -np.log(u) / lambda1
                y = -np.log(v_copula) / lambda2
                self.samples = np.column_stack((x, y))
            
            # 确保样本有效
            if len(self.samples) == 0 or np.isnan(self.samples).any() or np.isinf(self.samples).any():
                raise ValueError("生成的样本包含无效值")
            
            # 更新图表
            self.update_scatter_plot()
            self.update_density_plot()
            self.update_statistics()
            
        except Exception as e:
            print(f"生成分布时出错: {e}")
            #messagebox.showerror("错误", f"生成分布时出错: {str(e)}")
    
    def update_scatter_plot(self):
        """更新散点图"""
        self.scatter_ax.clear()
        
        x = self.samples[:, 0]
        y = self.samples[:, 1]
        
        self.scatter_ax.scatter(x, y, alpha=0.5, color='blue')
        self.scatter_ax.set_title('二维随机变量散点图')
        self.scatter_ax.set_xlabel('X值')
        self.scatter_ax.set_ylabel('Y值')
        self.scatter_ax.grid(True, linestyle='--', alpha=0.7)
        
        # 调整坐标轴范围以更好地显示数据
        x_min, x_max = np.percentile(x, [1, 99])
        y_min, y_max = np.percentile(y, [1, 99])
        padding_x = (x_max - x_min) * 0.1
        padding_y = (y_max - y_min) * 0.1
        self.scatter_ax.set_xlim(x_min - padding_x, x_max + padding_x)
        self.scatter_ax.set_ylim(y_min - padding_y, y_max + padding_y)
        
        self.scatter_fig.tight_layout()
        self.scatter_canvas.draw()
    
    def update_density_plot(self):
        """更新密度图"""
        self.density_ax.clear()
        
        x = self.samples[:, 0]
        y = self.samples[:, 1]
        
        # 创建二维直方图
        self.density_ax.hist2d(x, y, bins=30, cmap='Reds')
        self.density_ax.set_title('联合概率密度函数')
        self.density_ax.set_xlabel('X值')
        self.density_ax.set_ylabel('Y值')
        self.density_ax.grid(True, linestyle='--', alpha=0.7)
        
        # 添加颜色条
        cbar = self.density_fig.colorbar(self.density_ax.images[0], ax=self.density_ax)
        cbar.set_label('密度')
        
        self.density_fig.tight_layout()
        self.density_canvas.draw()
    
    def update_statistics(self):
        """更新统计信息"""
        try:
            # 清除现有统计信息
            for item in self.stats_tree.get_children():
                self.stats_tree.delete(item)
            
            x = self.samples[:, 0]
            y = self.samples[:, 1]
            
            # 计算统计量
            stats = {
                "均值 X": np.mean(x),
                "均值 Y": np.mean(y),
                "标准差 X": np.std(x),
                "标准差 Y": np.std(y),
                "协方差": float('nan'),  # 初始化为NaN，若计算失败则保持
                "相关系数": float('nan'),  # 初始化为NaN，若计算失败则保持
                "偏度 X": self.calculate_skewness(x),
                "偏度 Y": self.calculate_skewness(y)
            }
            
            # 单独计算协方差和相关系数，处理可能的异常
            try:
                cov_matrix = np.cov(x, y)
                stats["协方差"] = cov_matrix[0, 1]
            except Exception as e:
                print(f"计算协方差时出错: {e}")
            
            try:
                corr_matrix = np.corrcoef(x, y)
                stats["相关系数"] = corr_matrix[0, 1]
            except Exception as e:
                print(f"计算相关系数时出错: {e}")
            
            # 添加统计信息到表格
            for stat, value in stats.items():
                value_str = f"{value:.4f}" if not np.isnan(value) else "N/A"
                self.stats_tree.insert("", tk.END, values=(stat, value_str))
                
        except Exception as e:
            print(f"更新统计信息时出错: {e}")
            # 确保至少显示错误信息
            self.stats_tree.insert("", tk.END, values=("错误", "无法计算统计信息"))
    
    def calculate_skewness(self, data):
        """计算偏度"""
        mean = np.mean(data)
        std = np.std(data)
        
        if std == 0:
            return 0
        
        # 使用更稳健的计算方法
        n = len(data)
        if n < 3:
            return 0
            
        # 计算三阶中心矩
        third_moment = np.mean(((data - mean) / std) ** 3)
        
        # 调整为无偏估计
        return third_moment * np.sqrt(n*(n-1))/(n-2)

if __name__ == "__main__":
    root = tk.Tk()
    app = DistributionDemoApp(root)
    root.mainloop()  