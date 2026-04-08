import tkinter as tk
from tkinter import ttk, messagebox
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib
from matplotlib.patches import FancyArrowPatch
from mpl_toolkits.mplot3d import proj3d

matplotlib.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
matplotlib.rcParams["axes.unicode_minus"] = False  # 解决负号显示问题

class Vector3DArrow(FancyArrowPatch):
    """3D箭头类，用于在3D图中绘制向量"""
    def __init__(self, xs, ys, zs, *args, **kwargs):
        super().__init__((0, 0), (0, 0), *args, **kwargs)
        self._verts3d = xs, ys, zs

    def do_3d_projection(self, renderer=None):
        xs3d, ys3d, zs3d = self._verts3d
        xs, ys, zs = proj3d.proj_transform(xs3d, ys3d, zs3d, self.axes.M)
        self.set_positions((xs[0], ys[0]), (xs[1], ys[1]))
        return np.min(zs)

class LinearIndependenceDemoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("向量组线性相关性演示")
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
        self.left_frame = ttk.LabelFrame(self.main_frame, text="向量组选择", padding=10)
        self.left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=5, pady=5)
        
        self.right_frame = ttk.Frame(self.main_frame)
        self.right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 创建右侧的上下框架
        self.top_right_frame = ttk.LabelFrame(self.right_frame, text="向量可视化", padding=10)
        self.top_right_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=5)
        
        self.bottom_right_frame = ttk.LabelFrame(self.right_frame, text="线性相关性分析", padding=10)
        self.bottom_right_frame.pack(side=tk.BOTTOM, fill=tk.BOTH, expand=True, pady=5)
        
        # 初始化数据
        self.vectors = []
        self.dimension = 3  # 默认3D向量
        self.colors = ['r', 'g', 'b', 'c', 'm', 'y', 'k']
        
        # 预设向量组
        self.preset_vector_groups = self.create_preset_vector_groups()
        
        # 初始化UI组件
        self.init_left_frame()
        self.init_top_right_frame()
        self.init_bottom_right_frame()
        
        # 默认选择第一个预设向量组
        self.vector_group_var.set(list(self.preset_vector_groups.keys())[0])
        self.on_vector_group_changed()
    
    def init_left_frame(self):
        """初始化左侧向量设置面板"""
        # 向量组选择
        ttk.Label(self.left_frame, text="选择向量组:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.vector_group_var = tk.StringVar()
        
        # 创建预设向量组下拉列表
        self.vector_group_combo = ttk.Combobox(self.left_frame, textvariable=self.vector_group_var, 
                                              values=list(self.preset_vector_groups.keys()), width=30)
        self.vector_group_combo.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=5)
        self.vector_group_combo.bind("<<ComboboxSelected>>", self.on_vector_group_changed)
        
        # 向量组说明
        self.group_desc_label = ttk.Label(self.left_frame, text="", wraplength=250, justify=tk.LEFT)
        self.group_desc_label.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=10)
        
        # 分析按钮
        self.analyze_btn = ttk.Button(self.left_frame, text="分析线性相关性", command=self.analyze_vectors)
        self.analyze_btn.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=20)
    
    def init_top_right_frame(self):
        """初始化右侧顶部向量可视化区域"""
        # 创建向量可视化图
        self.vector_fig = Figure(figsize=(6, 5), dpi=100)
        if self.dimension == 3:
            self.vector_ax = self.vector_fig.add_subplot(111, projection='3d')
        else:
            self.vector_ax = self.vector_fig.add_subplot(111)
        self.vector_canvas = FigureCanvasTkAgg(self.vector_fig, master=self.top_right_frame)
        self.vector_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def init_bottom_right_frame(self):
        """初始化右侧底部线性相关性分析区域"""
        # 创建结果文本框
        self.result_text = tk.Text(self.bottom_right_frame, wrap=tk.WORD, height=10, font=("SimHei", 10))
        self.result_text.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 创建滚动条
        scrollbar = ttk.Scrollbar(self.result_text, command=self.result_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.result_text.config(yscrollcommand=scrollbar.set)
        
        # 初始提示信息
        self.result_text.insert(tk.END, "请从左侧选择一个向量组并点击'分析线性相关性'按钮查看结果...\n\n"
                                   "线性相关性判断规则:\n"
                                   "1. 向量组线性无关: 仅当所有系数均为0时，线性组合才为零向量\n"
                                   "2. 向量组线性相关: 存在不全为0的系数，使得线性组合为零向量")
        self.result_text.config(state=tk.DISABLED)
    
    def create_preset_vector_groups(self):
        """创建预设向量组"""
        return {
            "3D标准基 (线性无关)": {
                "vectors": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
                "description": "三个3D标准基向量，构成R³空间的一组基，线性无关。",
                "dimension": 3
            },
            "3D共面向量 (线性相关)": {
                "vectors": [[1, 0, 0], [0, 1, 0], [1, 1, 0]],
                "description": "三个3D向量位于XY平面上，线性相关。第三个向量是前两个的和。",
                "dimension": 3
            },
            "3D共线向量 (线性相关)": {
                "vectors": [[1, 1, 1], [2, 2, 2], [3, 3, 3]],
                "description": "三个3D向量位于同一条直线上，线性相关。每个向量都是第一个向量的倍数。",
                "dimension": 3
            },
            "3D包含零向量 (线性相关)": {
                "vectors": [[1, 2, 3], [0, 0, 0], [4, 5, 6]],
                "description": "任何包含零向量的向量组都线性相关。",
                "dimension": 3
            },
            "2D标准基 (线性无关)": {
                "vectors": [[1, 0], [0, 1]],
                "description": "两个2D标准基向量，构成R²空间的一组基，线性无关。",
                "dimension": 2
            },
            "2D共线向量 (线性相关)": {
                "vectors": [[1, 2], [2, 4], [3, 6]],
                "description": "三个2D向量位于同一条直线上，线性相关。每个向量都是第一个向量的倍数。",
                "dimension": 2
            },
            "2D不共线向量 (线性无关)": {
                "vectors": [[1, 0], [1, 1]],
                "description": "两个2D不共线向量，线性无关。",
                "dimension": 2
            },
            "4D标准基中的3个向量 (线性无关)": {
                "vectors": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]],
                "description": "四个4D标准基向量中的三个，线性无关。",
                "dimension": 4
            },
            "4D中的4个向量 (线性相关)": {
                "vectors": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [1, 1, 1, 0]],
                "description": "四个4D向量，第四个向量是前三个的和，线性相关。",
                "dimension": 4
            }
        }
    
    def on_vector_group_changed(self, event=None):
        """处理向量组变化事件"""
        group_name = self.vector_group_var.get()
        if group_name in self.preset_vector_groups:
            group = self.preset_vector_groups[group_name]
            self.vectors = group["vectors"]
            self.dimension = group["dimension"]
            self.group_desc_label.config(text=group["description"])
            
            # 更新向量图
            self.update_vector_plot()
    
    def update_vector_plot(self):
        """更新向量图"""
        self.vector_ax.clear()
        
        vectors = self.vectors
        vector_count = len(vectors)
        
        # 如果是4D向量，只显示前3个维度
        display_dimension = min(self.dimension, 3)
        
        # 设置坐标轴
        if display_dimension == 3:
            self.vector_ax.set_xlim([-3, 3])
            self.vector_ax.set_ylim([-3, 3])
            self.vector_ax.set_zlim([-3, 3])
            self.vector_ax.set_xlabel('X')
            self.vector_ax.set_ylabel('Y')
            self.vector_ax.set_zlabel('Z')
            self.vector_ax.set_title('向量可视化 (3D)')
            
            # 绘制坐标轴
            self.vector_ax.plot([-3, 3], [0, 0], [0, 0], 'k-', alpha=0.3)
            self.vector_ax.plot([0, 0], [-3, 3], [0, 0], 'k-', alpha=0.3)
            self.vector_ax.plot([0, 0], [0, 0], [-3, 3], 'k-', alpha=0.3)
            
            # 绘制向量
            for i, vector in enumerate(vectors):
                color = self.colors[i % len(self.colors)]
                arrow = Vector3DArrow([0, vector[0]], [0, vector[1]], [0, vector[2]], 
                                     mutation_scale=20, lw=2, arrowstyle="-|>", color=color)
                self.vector_ax.add_artist(arrow)
                self.vector_ax.text(vector[0], vector[1], vector[2], f'v{i+1}', color=color)
        else:
            self.vector_ax.set_xlim([-3, 3])
            self.vector_ax.set_ylim([-3, 3])
            self.vector_ax.set_xlabel('X')
            self.vector_ax.set_ylabel('Y')
            self.vector_ax.set_title('向量可视化 (2D)')
            self.vector_ax.grid(True)
            
            # 绘制坐标轴
            self.vector_ax.axhline(y=0, color='k', alpha=0.3)
            self.vector_ax.axvline(x=0, color='k', alpha=0.3)
            
            # 绘制向量
            for i, vector in enumerate(vectors):
                color = self.colors[i % len(self.colors)]
                self.vector_ax.arrow(0, 0, vector[0], vector[1], head_width=0.1, head_length=0.1, 
                                   fc=color, ec=color, lw=2)
                self.vector_ax.text(vector[0], vector[1], f'v{i+1}', color=color)
        
        self.vector_fig.tight_layout()
        self.vector_canvas.draw()
    
    def analyze_vectors(self):
        """分析向量组的线性相关性"""
        vectors = self.vectors
        if not vectors:
            messagebox.showerror("错误", "请选择一个向量组！")
            return
        
        # 显示向量组
        result = f"向量组: {self.vector_group_var.get()}\n\n"
        for i, vector in enumerate(vectors):
            result += f"v{i+1} = {vector}\n"
        result += "\n"
        
        # 转换为numpy数组
        matrix = np.array(vectors).T  # 每列是一个向量
        
        # 计算秩
        rank = np.linalg.matrix_rank(matrix)
        vector_count = len(vectors)
        dimension = len(vectors[0]) if vector_count > 0 else 0
        
        result += f"向量数量: {vector_count}\n"
        result += f"向量维度: {dimension}\n"
        result += f"矩阵秩: {rank}\n\n"
        
        # 判断线性相关性
        if rank == vector_count:
            result += "结论: 向量组线性无关\n\n"
            result += "解释:\n"
            result += f"- 矩阵的秩等于向量数量({rank} = {vector_count})\n"
            result += "- 向量组中的任何一个向量都不能由其他向量线性表示\n"
            result += "- 方程组 Ax=0 只有零解"
        else:
            result += "结论: 向量组线性相关\n\n"
            result += "解释:\n"
            result += f"- 矩阵的秩小于向量数量({rank} < {vector_count})\n"
            result += "- 向量组中至少存在一个向量可以由其他向量线性表示\n"
            result += "- 方程组 Ax=0 有非零解"
        
        # 计算线性组合（如果线性相关）
        if rank < vector_count:
            # 创建增广矩阵 [A|0]
            augmented_matrix = np.hstack((matrix, np.zeros((dimension, 1))))
            
            # 使用高斯消元法求解
            try:
                # 计算零空间（解向量）
                from scipy.linalg import null_space
                null_space_basis = null_space(matrix)
                
                if null_space_basis.size > 0:
                    # 取一个非零解
                    solution = null_space_basis[:, 0]
                    
                    # 规范化解向量，使最大系数为1
                    max_coef = np.max(np.abs(solution))
                    if max_coef > 0:
                        solution = solution / max_coef
                    
                    # 显示线性组合
                    result += "\n\n线性组合示例:\n"
                    combination = ""
                    for i, coef in enumerate(solution):
                        if i > 0:
                            if coef >= 0:
                                combination += " + "
                            else:
                                combination += " - "
                        combination += f"{abs(coef):.4f}v{i+1}"
                    
                    combination += " = 0"
                    result += combination
            except Exception as e:
                result += f"\n\n无法计算具体线性组合: {str(e)}"
        
        # 更新结果文本
        self.result_text.config(state=tk.NORMAL)
        self.result_text.delete(1.0, tk.END)
        self.result_text.insert(tk.END, result)
        self.result_text.config(state=tk.DISABLED)
        
        # 更新向量图
        self.update_vector_plot()

if __name__ == "__main__":
    root = tk.Tk()
    app = LinearIndependenceDemoApp(root)
    root.mainloop()  