import tkinter as tk
from tkinter import messagebox
import matplotlib.pyplot as plt
import numpy as np

# 解决matplotlib和tkinter兼容问题
plt.switch_backend('TkAgg')

def char_to_binary(char):
    """将单个英文字母转换为8位二进制字符串"""
    if not char.isalpha():
        raise ValueError(f"字符 '{char}' 不是英文字母！")
    ascii_code = ord(char)
    binary_str = bin(ascii_code)[2:].zfill(8)
    return binary_str

def word_to_binaries(word):
    """将英文单词转换为字典，key=字符，value=(ASCII码, 8位二进制字符串)"""
    if not word.isalpha():
        raise ValueError("请输入纯英文字母组成的单词（不含数字、符号、空格）！")
    
    result = {}
    for char in word:
        result[char] = (ord(char), char_to_binary(char))
    return result

def visualize_word_binary(word_binaries):
    """可视化整个单词的二进制矩阵（每个字符一个子图）"""
    word = "".join(word_binaries.keys())
    char_count = len(word_binaries)
    
    # 设置画布大小（根据字符数量自适应宽度）
    fig_width = char_count * 4
    fig, axes = plt.subplots(1, char_count, figsize=(fig_width, 2), dpi=100)
    
    # 处理单个字符的特殊情况（axes不是数组）
    if char_count == 1:
        axes = [axes]
    
    # 逐个字符绘制子图
    for idx, (char, (ascii_code, binary_str)) in enumerate(word_binaries.items()):
        ax = axes[idx]
        # 转换为2x4矩阵
        binary_arr = np.array([int(bit) for bit in binary_str]).reshape(2, 4)
        # 绘制色块矩阵
        im = ax.imshow(binary_arr, cmap='Blues', vmin=0, vmax=1)
        
        # 标注每个格子的二进制值
        for i in range(2):
            for j in range(4):
                ax.text(j, i, binary_arr[i, j], ha='center', va='center', 
                        fontsize=16, color='white' if binary_arr[i,j]==1 else 'black')
        
        # 设置子图标题和隐藏坐标轴
        ax.set_title(f"'{char}' (ASCII: {ascii_code})", fontsize=10)
        ax.set_xticks([])
        ax.set_yticks([])
    
    # 设置总标题
    fig.suptitle(f"单词 '{word}' 的二进制可视化", fontsize=14, y=1.02)
    plt.tight_layout()
    plt.show()

def on_convert():
    """转换按钮的事件响应函数"""
    input_word = entry_word.get().strip()
    try:
        # 清空之前的结果
        text_result.delete(1.0, tk.END)
        
        # 批量转换单词
        global current_word_binaries
        current_word_binaries = word_to_binaries(input_word)
        
        # 格式化显示结果
        result_text = f"单词: {input_word}\n\n"
        for char, (ascii_code, binary_str) in current_word_binaries.items():
            result_text += f"字符 '{char}':\n  ASCII码: {ascii_code}\n  8位二进制: {binary_str}\n\n"
        
        text_result.insert(tk.END, result_text.strip())
        
    except ValueError as e:
        messagebox.showerror("输入错误", str(e))
        text_result.delete(1.0, tk.END)
        current_word_binaries = {}

def on_visualize():
    """可视化按钮的事件响应函数"""
    try:
        if current_word_binaries:
            visualize_word_binary(current_word_binaries)
        else:
            messagebox.showwarning("提示", "请先转换单词为二进制！")
    except NameError:
        messagebox.showwarning("提示", "请先转换单词为二进制！")

# 全局变量，存储当前单词的二进制结果
current_word_binaries = {}

# 搭建主GUI窗口
if __name__ == "__main__":
    # 创建主窗口
    root = tk.Tk()
    root.title("英文单词二进制可视化工具")
    root.geometry("500x400")  # 放大窗口适配多字符结果
    root.resizable(False, False)  # 禁止窗口缩放

    # 1. 输入区域
    frame_input = tk.Frame(root, padx=10, pady=10)
    frame_input.pack(fill=tk.X)
    
    label_word = tk.Label(frame_input, text="输入英文单词：", font=("Arial", 12))
    label_word.pack(side=tk.LEFT)
    
    entry_word = tk.Entry(frame_input, font=("Arial", 12), width=20)  # 加宽输入框
    entry_word.pack(side=tk.LEFT, padx=5)
    
    btn_convert = tk.Button(frame_input, text="转换为二进制", font=("Arial", 12), 
                            command=on_convert)
    btn_convert.pack(side=tk.LEFT, padx=5)

    # 2. 结果显示区域
    frame_result = tk.Frame(root, padx=10, pady=5)
    frame_result.pack(fill=tk.BOTH, expand=True)
    
    label_result = tk.Label(frame_result, text="转换结果：", font=("Arial", 12))
    label_result.pack(anchor=tk.W)
    
    text_result = tk.Text(frame_result, font=("Arial", 10), height=10, width=50)  # 加高加宽文本框
    text_result.pack(fill=tk.BOTH, expand=True, pady=5)

    # 3. 可视化按钮区域
    frame_visual = tk.Frame(root, padx=10, pady=10)
    frame_visual.pack(fill=tk.X)
    
    btn_visualize = tk.Button(frame_visual, text="生成单词可视化图形", font=("Arial", 12),
                              command=on_visualize, bg="#4CAF50", fg="white")
    btn_visualize.pack()

    # 启动主循环
    root.mainloop()