import tkinter as tk
from tkinter import ttk, messagebox, Menu
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.patches import Rectangle

# 设置中文字体（避免中文乱码）
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
plt.rcParams['axes.unicode_minus'] = False

class BinaryHeatmapApp:
    def __init__(self, root):
        self.root = root
        self.root.title("二进制位分布热力图")
        self.root.geometry("1000x600")  # 增大窗口尺寸
        self.root.minsize(800, 500)     # 设置最小尺寸
        
        # 默认位数
        self.bits = 32
        self.current_matrix = None
        
        # 初始化UI组件
        self._init_ui()
        
        # 控制台输出初始化信息
        print("="*60)
        print("二进制位分布热力图工具（优化版）已启动")
        print(f"默认显示位数：{self.bits}位 | 布局：左侧操作区，右侧展示区")
        print("="*60)

    def _init_ui(self):
        """初始化优化后的UI界面"""
        # 主容器（分栏布局）
        main_container = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # ---------------------- 左侧操作区 ----------------------
        left_frame = ttk.Frame(main_container, width=300)
        main_container.add(left_frame, weight=1)
        
        # 标题
        title_label = ttk.Label(
            left_frame, 
            text="二进制位分布分析", 
            font=("微软雅黑", 16, "bold")
        )
        title_label.pack(pady=20)
        
        # 输入组
        input_group = ttk.LabelFrame(left_frame, text="输入设置", padding="15")
        input_group.pack(fill=tk.X, padx=15, pady=10)
        
        # 输入提示
        tip_label = ttk.Label(
            input_group, 
            text="支持：十进制数字（如123）| 二进制串（如0b1010）",
            foreground="#666666",
            font=("微软雅黑", 9)
        )
        tip_label.pack(anchor=tk.W, pady=(0, 8))
        
        # 输入框（更大尺寸）
        self.input_var = tk.StringVar()
        # 输入变化实时提示
        self.input_var.trace_add("write", self._on_input_change)
        input_entry = ttk.Entry(
            input_group, 
            textvariable=self.input_var, 
            font=("微软雅黑", 12),
            width=30
        )
        input_entry.pack(fill=tk.X, pady=8)
        
        # 位数选择
        bit_frame = ttk.Frame(input_group)
        bit_frame.pack(fill=tk.X, pady=8)
        
        ttk.Label(
            bit_frame, 
            text="显示位数：", 
            font=("微软雅黑", 10)
        ).pack(side=tk.LEFT, padx=(0, 10))
        
        self.bit_var = tk.StringVar(value=str(self.bits))
        bit_combobox = ttk.Combobox(
            bit_frame, 
            textvariable=self.bit_var, 
            values=["8", "16", "32", "64"], 
            width=8,
            font=("微软雅黑", 10),
            state="readonly"  # 只读，防止手动输入
        )
        bit_combobox.pack(side=tk.LEFT)
        
        # 生成按钮（更大更醒目）
        generate_btn = ttk.Button(
            input_group,
            text="生成热力图",
            command=self.generate_heatmap,
            style="Accent.TButton",
            padding=(10, 5)
        )
        generate_btn.pack(fill=tk.X, pady=15)
        
        # 信息展示区
        info_group = ttk.LabelFrame(left_frame, text="数据信息", padding="15")
        info_group.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
        
        # 十进制值显示
        ttk.Label(info_group, text="十进制值：", font=("微软雅黑", 10)).pack(anchor=tk.W)
        self.decimal_var = tk.StringVar(value="——")
        decimal_label = ttk.Label(
            info_group, 
            textvariable=self.decimal_var,
            font=("微软雅黑", 11, "bold"),
            foreground="#2196F3"
        )
        decimal_label.pack(anchor=tk.W, pady=(0, 10))
        
        # 二进制串显示（自动换行）
        ttk.Label(info_group, text="二进制串：", font=("微软雅黑", 10)).pack(anchor=tk.W)
        self.binary_var = tk.StringVar(value="——")
        binary_label = ttk.Label(
            info_group,
            textvariable=self.binary_var,
            font=("微软雅黑", 10),
            wraplength=250,
            justify=tk.LEFT
        )
        binary_label.pack(anchor=tk.W, pady=(0, 10))
        
        # ---------------------- 右侧热力图展示区 ----------------------
        right_frame = ttk.Frame(main_container)
        main_container.add(right_frame, weight=3)  # 占更大比例
        
        # 热力图标题
        self.heatmap_title = ttk.Label(
            right_frame,
            text="二进制位分布热力图",
            font=("微软雅黑", 14, "bold")
        )
        self.heatmap_title.pack(pady=15)
        
        # 热力图说明
        legend_frame = ttk.Frame(right_frame)
        legend_frame.pack(pady=(0, 10))
        
        # 图例
        ttk.Label(legend_frame, text="■ 1（置位）", foreground="#4CAF50", font=("微软雅黑", 10)).pack(side=tk.LEFT, padx=15)
        ttk.Label(legend_frame, text="■ 0（未置位）", foreground="#666666", font=("微软雅黑", 10)).pack(side=tk.LEFT, padx=15)
        ttk.Label(legend_frame, text="位序号：从高位到低位", font=("微软雅黑", 9, "italic"), foreground="#999").pack(side=tk.LEFT, padx=20)
        
        # 热力图画布（更大尺寸）
        self.fig, self.ax = plt.subplots(figsize=(12, 2))
        self.canvas = FigureCanvasTkAgg(self.fig, master=right_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # 初始化空热力图
        self._init_empty_heatmap()
        
        # 设置按钮样式
        style = ttk.Style()
        style.configure("Accent.TButton", font=("微软雅黑", 11))

    def _on_input_change(self, *args):
        """输入框内容变化时的实时提示"""
        input_str = self.input_var.get().strip()
        if input_str and not input_str.startswith("0b"):
            try:
                num = int(input_str)
                # 实时预览十进制转二进制
                binary_preview = bin(num)[2:].zfill(int(self.bit_var.get()))
                print(f"实时预览：{input_str} → 二进制 {binary_preview}")
            except:
                pass

    def _init_empty_heatmap(self):
        """初始化空的热力图（优化样式）"""
        empty_matrix = np.zeros((1, self.bits))
        self._draw_heatmap(empty_matrix)
        self.ax.set_title("请输入数字并点击生成", fontsize=12, pad=20)
        self.heatmap_title.config(text="二进制位分布热力图（未生成）")

    def parse_input(self, input_str):
        """解析输入内容，转换为二进制数组（优化逻辑）"""
        print(f"\n{'='*20} 开始解析输入 {'='*20}")
        print(f"原始输入：{input_str}")
        
        # 处理空输入
        if not input_str.strip():
            raise ValueError("输入不能为空！")
        
        # 更新显示位数
        self.bits = int(self.bit_var.get())
        print(f"目标显示位数：{self.bits}位")
        
        # 区分十进制/二进制输入
        if input_str.startswith("0b"):
            # 二进制串处理
            binary_str = input_str[2:]
            print(f"识别为二进制串：{binary_str}")
            # 转换为十进制用于显示
            try:
                decimal_val = int(binary_str, 2)
            except:
                raise ValueError("二进制串格式错误！")
        else:
            # 十进制数字处理
            try:
                decimal_val = int(input_str)
                binary_str = bin(decimal_val)[2:]
                print(f"十进制 {decimal_val} → 二进制 {binary_str}")
            except ValueError:
                raise ValueError("输入格式错误！请输入十进制数字或以0b开头的二进制串")
        
        # 位数适配（优化补零/截断逻辑）
        if len(binary_str) > self.bits:
            binary_str = binary_str[-self.bits:]
            print(f"二进制串过长，截断后（保留低{self.bits}位）：{binary_str}")
        else:
            binary_str = binary_str.zfill(self.bits)
            print(f"补零到{self.bits}位：{binary_str}")
        
        # 更新信息展示区
        self.decimal_var.set(f"{decimal_val}")
        self.binary_var.set(f"0b{binary_str}")
        
        # 转换为数组（反转，让高位在左，符合阅读习惯）
        binary_array = [int(bit) for bit in binary_str][::-1]
        print(f"最终位分布（高位→低位）：{binary_array}")
        print(f"{'='*50}")
        
        return np.array(binary_array).reshape(1, -1)

    def _draw_heatmap(self, matrix):
        """绘制优化后的热力图"""
        # 清除原有内容
        self.ax.clear()
        
        # 绘制热力图（优化配色和样式）
        im = self.ax.imshow(
            matrix, 
            cmap="Greens",  # 绿色系：0=深灰，1=亮绿
            vmin=0, 
            vmax=1,
            aspect="auto",
            interpolation="none"  # 无插值，保持像素感
        )
        
        # 设置刻度（优化显示）
        self.ax.set_xticks(range(self.bits))
        # 位序号从高位到低位（如32位：31,30...0）
        self.ax.set_xticklabels([f"{self.bits-1-i}" for i in range(self.bits)], fontsize=10)
        self.ax.set_yticks([])  # 隐藏y轴
        
        # 设置标签
        self.ax.set_xlabel("位序号（高位 → 低位）", fontsize=11, labelpad=15)
        
        # 添加单元格边框（增强区分度）
        for i in range(matrix.shape[0]):
            for j in range(matrix.shape[1]):
                # 添加数值标注
                text = self.ax.text(
                    j, i, int(matrix[i, j]),
                    ha="center", va="center", 
                    color="white" if matrix[i, j] == 1 else "black",
                    fontsize=11, fontweight="bold"
                )
                # 添加边框
                rect = Rectangle(
                    (j-0.5, i-0.5), 1, 1,
                    linewidth=1, edgecolor="gray", facecolor="none"
                )
                self.ax.add_patch(rect)
        
        # 调整布局
        self.ax.spines['top'].set_visible(False)
        self.ax.spines['right'].set_visible(False)
        self.ax.spines['left'].set_visible(False)
        self.ax.tick_params(axis='x', length=0, pad=10)
        
        # 移除颜色条（用图例替代，更简洁）
        # self.fig.colorbar(im, ax=self.ax, shrink=0.8)
        
        self.fig.tight_layout()
        self.canvas.draw()

    def generate_heatmap(self):
        """生成热力图的主函数（优化交互）"""
        try:
            # 1. 解析输入
            input_str = self.input_var.get()
            self.current_matrix = self.parse_input(input_str)
            
            # 2. 绘制热力图
            self._draw_heatmap(self.current_matrix)
            
            # 3. 更新UI标题
            decimal_val = self.decimal_var.get()
            self.heatmap_title.config(text=f"二进制位分布热力图（{self.bits}位 | 十进制：{decimal_val}）")
            
            # 控制台输出完成信息
            print(f"✅ 热力图生成完成！显示{self.bits}位，十进制值：{decimal_val}")
            
        except Exception as e:
            # 异常处理（优化提示）
            error_msg = f"生成失败：{str(e)}"
            print(f"❌ 错误：{error_msg}")
            messagebox.showerror("生成失败", error_msg, parent=self.root)
            self._init_empty_heatmap()

if __name__ == "__main__":
    # 启动应用
    root = tk.Tk()
    app = BinaryHeatmapApp(root)
    root.mainloop()