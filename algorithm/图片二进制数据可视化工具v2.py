import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import matplotlib.pyplot as plt
from PIL import Image
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import os

class ImageBinaryVisualizer:
    def __init__(self, root):
        self.root = root
        self.root.title("图片二进制数据可视化工具")
        self.root.geometry("1200x800")
        
        # 初始化变量
        self.image_path = None
        self.image = None
        self.binary_data = None  # 图片原始二进制字节数据
        self.pixel_data = None
        self.save_dir = "binaryFiles"  # 二进制字符串文件保存目录
        
        # 自动创建保存目录
        self._create_save_dir()
        
        # 创建UI组件
        self._create_widgets()
    
    def _create_save_dir(self):
        """创建二进制字符串文件保存目录，不存在则新建"""
        if not os.path.exists(self.save_dir):
            os.makedirs(self.save_dir)
            print(f"创建保存目录：{self.save_dir}")
    
    def _create_widgets(self):
        # 1. 顶部操作区
        top_frame = ttk.Frame(self.root, padding="10")
        top_frame.pack(fill=tk.X)
        
        # 选择图片按钮
        self.select_btn = ttk.Button(
            top_frame, text="选择图片", command=self.select_image
        )
        self.select_btn.pack(side=tk.LEFT, padx=5)
        
        # 保存二进制字符串按钮（修改按钮文字更精准）
        self.save_btn = ttk.Button(
            top_frame, text="保存二进制字符串文本", command=self.save_binary_string,
            state=tk.DISABLED  # 初始禁用，选图后启用
        )
        self.save_btn.pack(side=tk.LEFT, padx=5)
        
        # 可视化模式选择
        self.mode_var = tk.StringVar(value="binary_str")
        mode_frame = ttk.LabelFrame(top_frame, text="可视化模式", padding="5")
        mode_frame.pack(side=tk.LEFT, padx=10)
        
        ttk.Radiobutton(
            mode_frame, text="完整二进制字符串", variable=self.mode_var,
            value="binary_str", command=self.update_visualization
        ).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(
            mode_frame, text="像素矩阵(灰度)", variable=self.mode_var,
            value="pixel_matrix", command=self.update_visualization
        ).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(
            mode_frame, text="二进制热力图", variable=self.mode_var,
            value="heatmap", command=self.update_visualization
        ).pack(side=tk.LEFT, padx=5)
        
        # 2. 中间显示区
        self.main_frame = ttk.Frame(self.root, padding="10")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 二进制字符串显示框（带滚动条）- 初始显示
        self.binary_frame = ttk.Frame(self.main_frame)
        self.binary_frame.pack(fill=tk.BOTH, expand=True)
        
        # 垂直滚动条
        v_scroll = ttk.Scrollbar(self.binary_frame, orient=tk.VERTICAL)
        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 水平滚动条
        h_scroll = ttk.Scrollbar(self.binary_frame, orient=tk.HORIZONTAL)
        h_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        
        # 二进制文本框：开启自动换行，绑定滚动条，设置字体和颜色
        self.binary_text = tk.Text(
            self.binary_frame, 
            wrap=tk.WORD,  # 按单词换行
            yscrollcommand=v_scroll.set,
            xscrollcommand=h_scroll.set,
            font=("Consolas", 9),  # 等宽字体
            fg="#00ff00",  # 字体颜色：绿色
            bg="#000000",  # 背景色：黑色（仿终端风格）
            insertbackground="white"  # 光标颜色
        )
        self.binary_text.pack(fill=tk.BOTH, expand=True)
        
        # 绑定滚动条到文本框
        v_scroll.config(command=self.binary_text.yview)
        h_scroll.config(command=self.binary_text.xview)
        
        # matplotlib画布（初始隐藏）
        self.fig, self.ax = plt.subplots(figsize=(8, 6))
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.main_frame)
        self.canvas_widget = self.canvas.get_tk_widget()
    
    def select_image(self):
        """选择图片文件并读取数据"""
        file_path = filedialog.askopenfilename(
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.bmp *.gif")]
        )
        if not file_path:
            return
        
        self.image_path = file_path
        # 读取图片并转换为灰度图
        self.image = Image.open(file_path).convert("L")
        # 读取图片全部原始二进制字节数据
        with open(file_path, "rb") as f:
            self.binary_data = f.read()
        # 提取像素数据
        self.pixel_data = np.array(self.image)
        
        # 启用保存按钮
        self.save_btn.config(state=tk.NORMAL)
        
        # 更新可视化
        self.update_visualization()
    
    def format_binary_data(self, binary_data, bytes_per_line=32):
        """格式化二进制数据为字符串（带行号、换行，用于显示和保存）"""
        formatted_lines = []
        # 添加头部信息（方便识别）
        formatted_lines.append(f"📌 图片二进制字符串文本")
        formatted_lines.append(f"原文件路径：{self.image_path}")
        formatted_lines.append(f"总字节数：{len(binary_data)}")
        formatted_lines.append("="*80)
        # 生成带行号的二进制字符串
        for i in range(0, len(binary_data), bytes_per_line):
            line_bytes = binary_data[i:i+bytes_per_line]
            line_str = " ".join(f"{byte:08b}" for byte in line_bytes)
            line_with_num = f"[{i:06d}-{i+len(line_bytes)-1:06d}]: {line_str}"
            formatted_lines.append(line_with_num)
        
        # 用换行符连接所有行
        return "\n".join(formatted_lines)
    
    def save_binary_string(self):
        """保存格式化后的二进制字符串文本到文件（.txt）"""
        if not self.image_path or not self.binary_data:
            messagebox.warning("保存失败", "请先选择有效的图片文件！")
            return
        
        # 提取原图片文件名，添加.txt后缀（如 test.png → test.png.txt）
        original_filename = os.path.basename(self.image_path)
        save_filename = f"{original_filename}.txt"
        # 拼接保存路径
        save_path = os.path.join(self.save_dir, save_filename)
        
        try:
            # 生成格式化的二进制字符串
            binary_string = self.format_binary_data(self.binary_data, bytes_per_line=32)
            # 以文本模式写入（utf-8编码）
            with open(save_path, "w", encoding="utf-8") as f:
                f.write(binary_string)
            
            # 提示保存成功
            messagebox.showinfo(
                "保存成功",
                f"二进制字符串文本已保存到：\n{save_path}\n\n文本行数：{len(binary_string.splitlines())}"
            )
        except Exception as e:
            messagebox.error("保存失败", f"保存过程出错：{str(e)}")
    
    def update_visualization(self):
        """根据选择的模式更新可视化内容"""
        if not self.image_path:
            # 提示用户选择图片
            self.binary_text.delete(1.0, tk.END)
            self.binary_text.insert(1.0, "请先点击【选择图片】按钮，选择一张图片文件！", "hint")
            # 设置提示文字颜色
            self.binary_text.tag_configure("hint", foreground="#ff6666")
            return
        
        # 隐藏所有显示组件，再按需显示
        self.binary_frame.pack_forget()
        self.canvas_widget.pack_forget()
        self.ax.clear()
        
        mode = self.mode_var.get()
        if mode == "binary_str":
            # 清空文本框并显示完整二进制字符串
            self.binary_text.delete(1.0, tk.END)
            # 生成格式化的二进制字符串
            formatted_binary = self.format_binary_data(self.binary_data, bytes_per_line=32)
            self.binary_text.insert(1.0, formatted_binary)
            
            # 设置文本样式
            self.binary_text.tag_configure("info", foreground="#ffff00", font=("Consolas", 10, "bold"))
            self.binary_text.tag_configure("binary", foreground="#00ff00", font=("Consolas", 9))
            
            # 显示二进制文本框
            self.binary_frame.pack(fill=tk.BOTH, expand=True)
            # 自动滚动到顶部
            self.binary_text.see(1.0)
        
        elif mode == "pixel_matrix":
            # 显示像素矩阵
            self.ax.set_title(
                f"图片像素矩阵（灰度值）\n尺寸：{self.pixel_data.shape[1]}x{self.pixel_data.shape[0]}", 
                fontsize=12
            )
            self.ax.imshow(self.pixel_data, cmap="gray")
            self.ax.set_xlabel("列")
            self.ax.set_ylabel("行")
            self.canvas.draw()
            self.canvas_widget.pack(fill=tk.BOTH, expand=True)
        
        elif mode == "heatmap":
            # 显示二进制热力图（自适应尺寸）
            data_len = len(self.binary_data)
            side_len = int(np.ceil(np.sqrt(data_len)))
            padded_data = np.pad(
                np.frombuffer(self.binary_data, dtype=np.uint8),
                (0, side_len*side_len - data_len),
                mode='constant'
            ).reshape(side_len, side_len)
            
            self.ax.set_title(f"图片二进制数据热力图\n总字节数：{data_len}", fontsize=12)
            im = self.ax.imshow(padded_data, cmap="viridis")
            self.fig.colorbar(im, ax=self.ax, label="字节值 (0-255)")
            self.ax.set_xlabel("列")
            self.ax.set_ylabel("行")
            self.canvas.draw()
            self.canvas_widget.pack(fill=tk.BOTH, expand=True)

if __name__ == "__main__":
    # 解决matplotlib中文显示问题
    plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
    plt.rcParams["axes.unicode_minus"] = False
    
    root = tk.Tk()
    app = ImageBinaryVisualizer(root)
    root.mainloop()