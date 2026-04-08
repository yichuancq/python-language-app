import tkinter as tk
from tkinter import ttk, messagebox
import logging
import time
import os

# -------------------------- 日志配置 --------------------------
if not os.path.exists("binary_calculator_logs"):
    os.makedirs("binary_calculator_logs")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(f"binary_calculator_logs/calculator_{time.strftime('%Y%m%d')}.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

# -------------------------- 核心计算函数 --------------------------
def decimal_to_binary(num, keep_leading_zero=False):
    """
    十进制转二进制（无位数限制，支持动态长度展示）
    :param num: 十进制数（0-10位）
    :param keep_leading_zero: 是否保留前导零（仅用于计算结果展示）
    :return: 二进制字符串、实际有效位数
    """
    if num == 0:
        bin_str = "0"
        effective_bits = 1
    elif num < 0:
        # 负数补码计算（无位数限制，展示完整补码）
        abs_bin = bin(abs(num))[2:]
        # 取反
        inverted = ''.join(['1' if c == '0' else '0' for c in abs_bin])
        # 加1
        inverted_int = int(inverted, 2) + 1
        bin_str = bin(inverted_int)[2:]
        effective_bits = len(bin_str)
    else:
        bin_str = bin(num)[2:]
        effective_bits = len(bin_str)
    
    # 固定位数展示时补前导零（仅用于计算结果对比）
    if keep_leading_zero:
        max_len = max(len(bin_str), 8)  # 至少8位
        bin_str = bin_str.zfill(max_len)
    
    return bin_str, effective_bits

def validate_decimal_input(num_str):
    """验证十进制输入是否为0-10位有效数字"""
    if not num_str:
        return False, "输入不能为空！"
    
    try:
        num = int(num_str)
    except ValueError:
        return False, "请输入有效的整数（仅包含数字和负号）！"
    
    num_abs_str = str(abs(num))
    if len(num_abs_str) > 10:
        return False, f"输入超出10位十进制数范围！当前输入位数：{len(num_abs_str)}"
    
    return True, num

def binary_calculate(num1, num2, operator):
    """二进制计算核心函数（无二进制位数限制）"""
    bin1, _ = decimal_to_binary(num1, keep_leading_zero=True)
    bin2, _ = decimal_to_binary(num2, keep_leading_zero=True)
    
    if operator == "+":
        result = num1 + num2
        result_abs_str = str(abs(result))
        dec_bit_note = f"\n📌 十进制位数：输入数1({len(str(abs(num1)))}位) + 输入数2({len(str(abs(num2)))}位) = 结果({len(result_abs_str)}位)"
        
        explanation = (
            f"二进制加法计算过程：\n"
            f"1. 十进制运算：{num1} + {num2} = {result}{dec_bit_note}\n"
            f"2. 二进制转换：\n   数字1：{num1} → {bin1}\n   数字2：{num2} → {bin2}\n   结果：{result} → {decimal_to_binary(result, keep_leading_zero=True)[0]}\n"
            f"3. 二进制加法规则：0+0=0，0+1=1，1+0=1，1+1=0（向高位进1）"
        )
        
    elif operator == "-":
        result = num1 - num2
        result_abs_str = str(abs(result))
        dec_bit_note = f"\n📌 十进制位数：输入数1({len(str(abs(num1)))}位) - 输入数2({len(str(abs(num2)))}位) = 结果({len(result_abs_str)}位)"
        
        explanation = (
            f"二进制减法计算过程：\n"
            f"1. 十进制运算：{num1} - {num2} = {result}{dec_bit_note}\n"
            f"2. 二进制转换：\n   数字1：{num1} → {bin1}\n   数字2：{num2} → {bin2}\n   结果：{result} → {decimal_to_binary(result, keep_leading_zero=True)[0]}\n"
            f"3. 二进制减法规则：0-0=0，1-0=1，1-1=0，0-1=1（向高位借1）"
        )
    else:
        result = None
        explanation = "不支持的运算符，仅支持 + / -"
    
    logging.info(
        f"计算操作 - 十进制数1：{num1}({len(str(abs(num1)))}位)→{bin1}，"
        f"十进制数2：{num2}({len(str(abs(num2)))}位)→{bin2}，运算符：{operator}，"
        f"结果：{result}({len(str(abs(result)))}位 if result else '无')→{decimal_to_binary(result, keep_leading_zero=True)[0] if result else '无'}"
    )
    return result, explanation

# -------------------------- UI界面类 --------------------------
class BinaryCalculatorUI:
    def __init__(self, root):
        self.root = root
        self.root.title("二进制模拟简易计算（精致色块版）")
        self.root.geometry("1000x700")
        self.root.resizable(True, True)
        
        # 初始化变量
        self.num1_var = tk.StringVar()
        self.num2_var = tk.StringVar()
        self.operator_var = tk.StringVar(value="+")
        self.result_var = tk.StringVar()
        
        # 存储二进制可视化元素
        self.bin1_frames = []
        self.bin2_frames = []
        self.result_bin_frames = []
        
        # 滚动容器相关变量
        self.visual_canvas = None
        self.visual_scroll_x = None
        self.visual_scroll_y = None
        self.visual_container = None
        
        # 创建UI组件
        self.create_widgets()
        
        logging.info("二进制计算器UI初始化完成（精致色块版）")

    def create_widgets(self):
        """创建所有UI组件（支持全屏滚动+精致色块）"""
        # 配置主窗口权重
        self.root.grid_rowconfigure(3, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        
        # 1. 提示信息区域
        tip_frame = ttk.LabelFrame(self.root, text="输入提示")
        tip_frame.pack(padx=20, pady=5, fill="x")
        tip_label = ttk.Label(
            tip_frame, 
            text="✅ 支持0-10位十进制整数 | 📌 二进制色块无长度限制 | 📜 可视化区域支持横竖滚动 | 💄 精致色块样式",
            foreground="#0066CC"
        )
        tip_label.pack(padx=10, pady=5)
        
        # 2. 输入区域
        input_frame = ttk.LabelFrame(self.root, text="十进制数值输入（0-10位）")
        input_frame.pack(padx=20, pady=10, fill="x")
        
        ttk.Label(input_frame, text="数字1：").grid(row=0, column=0, padx=5, pady=8, sticky="e")
        num1_entry = ttk.Entry(input_frame, textvariable=self.num1_var, width=30, font=("Arial", 10))
        num1_entry.grid(row=0, column=1, padx=5, pady=8)
        ttk.Label(input_frame, text="（支持0-10位整数，可输负数）").grid(row=0, column=2, padx=5, pady=8, sticky="w")
        
        ttk.Label(input_frame, text="运算符：").grid(row=0, column=3, padx=15, pady=8, sticky="e")
        operator_combo = ttk.Combobox(input_frame, textvariable=self.operator_var, values=["+", "-"], width=8, font=("Arial", 10))
        operator_combo.grid(row=0, column=4, padx=5, pady=8)
        
        ttk.Label(input_frame, text="数字2：").grid(row=1, column=0, padx=5, pady=8, sticky="e")
        num2_entry = ttk.Entry(input_frame, textvariable=self.num2_var, width=30, font=("Arial", 10))
        num2_entry.grid(row=1, column=1, padx=5, pady=8)
        ttk.Label(input_frame, text="（支持0-10位整数，可输负数）").grid(row=1, column=2, padx=5, pady=8, sticky="w")
        
        calc_btn = ttk.Button(input_frame, text="执行计算", command=self.calculate, width=12)
        calc_btn.grid(row=1, column=3, columnspan=2, padx=20, pady=8)
        
        # 3. 二进制可视化区域（支持横竖滚动）
        visual_frame = ttk.LabelFrame(self.root, text="二进制动态可视化（精致色块）")
        visual_frame.pack(padx=20, pady=10, fill="both", expand=True)
        
        # 创建主Canvas和滚动条
        # 水平滚动条
        self.visual_scroll_x = ttk.Scrollbar(visual_frame, orient="horizontal")
        self.visual_scroll_x.pack(side="bottom", fill="x")
        
        # 垂直滚动条
        self.visual_scroll_y = ttk.Scrollbar(visual_frame, orient="vertical")
        self.visual_scroll_y.pack(side="right", fill="y")
        
        # 主Canvas
        self.visual_canvas = tk.Canvas(
            visual_frame, 
            xscrollcommand=self.visual_scroll_x.set,
            yscrollcommand=self.visual_scroll_y.set,
            bg="white"
        )
        self.visual_canvas.pack(side="left", fill="both", expand=True)
        
        # 关联滚动条
        self.visual_scroll_x.config(command=self.visual_canvas.xview)
        self.visual_scroll_y.config(command=self.visual_canvas.yview)
        
        # 创建容器Frame
        self.visual_container = ttk.Frame(self.visual_canvas)
        self.visual_container_id = self.visual_canvas.create_window(
            (0, 0), window=self.visual_container, anchor="nw"
        )
        
        # 绑定尺寸变化事件
        self.visual_container.bind("<Configure>", self._on_container_configure)
        self.visual_canvas.bind("<Configure>", self._on_canvas_configure)
        
        # 初始化可视化区域
        self.reset_visual_display()
        
        # 4. 结果展示区域
        result_frame = ttk.LabelFrame(self.root, text="计算结果与详细解释")
        result_frame.pack(padx=20, pady=10, fill="both", expand=True)
        
        ttk.Label(result_frame, text="十进制计算结果：").grid(row=0, column=0, padx=10, pady=8, sticky="w")
        result_label = ttk.Label(result_frame, textvariable=self.result_var, font=("Arial", 12, "bold"), foreground="#CC0000")
        result_label.grid(row=0, column=1, padx=10, pady=8, sticky="w")
        
        ttk.Label(result_frame, text="计算过程详细解释：").grid(row=1, column=0, padx=10, pady=5, sticky="nw")
        
        scrollbar = ttk.Scrollbar(result_frame)
        scrollbar.grid(row=2, column=2, sticky="ns", padx=2, pady=5)
        
        self.explanation_text = tk.Text(result_frame, width=80, height=10, wrap="word", yscrollcommand=scrollbar.set, font=("Arial", 10))
        self.explanation_text.grid(row=2, column=0, columnspan=2, padx=10, pady=5, sticky="nsew")
        scrollbar.config(command=self.explanation_text.yview)
        
        result_frame.grid_rowconfigure(2, weight=1)
        result_frame.grid_columnconfigure(1, weight=1)
        
        # 绑定事件
        self.num1_var.trace_add("write", self.update_binary_visual)
        self.num2_var.trace_add("write", self.update_binary_visual)

    def _on_container_configure(self, event):
        """容器尺寸变化时更新滚动区域"""
        self.visual_canvas.configure(scrollregion=self.visual_canvas.bbox("all"))
        
    def _on_canvas_configure(self, event):
        """Canvas尺寸变化时调整容器位置"""
        canvas_width = event.width
        self.visual_canvas.itemconfig(self.visual_container_id, width=canvas_width)

    def reset_visual_display(self, *args):
        """重置可视化区域"""
        # 清空原有色块
        for frame_list in [self.bin1_frames, self.bin2_frames, self.result_bin_frames]:
            for frame in frame_list:
                frame["frame"].destroy()
        self.bin1_frames.clear()
        self.bin2_frames.clear()
        self.result_bin_frames.clear()
        
        # 创建基础标签
        self._create_visual_label(0, 0, "数字1二进制：")
        self._create_visual_label(1, 0, "数字2二进制：")
        self._create_visual_label(2, 0, "结果二进制：")
        
        # 初始显示一个默认色块
        self._create_bit_block(0, 1, "0", self.bin1_frames)
        self._create_bit_block(1, 1, "0", self.bin2_frames)
        self._create_bit_block(2, 1, "0", self.result_bin_frames)
        
        # 实时更新可视化
        self.update_binary_visual()

    def _create_visual_label(self, row, col, text):
        """创建可视化区域的文本标签"""
        label = ttk.Label(self.visual_container, text=text, font=("Arial", 9, "bold"))
        label.grid(row=row, column=col, padx=10, pady=5, sticky="e")
        return label

    def _create_bit_block(self, row, col, value, frame_list):
        """创建缩小版二进制色块（原大小的1/2，更精致）"""
        # 创建容器frame（缩小边框和间距）
        block_frame = ttk.Frame(self.visual_container, relief="groove", borderwidth=1)
        block_frame.grid(row=row, column=col, padx=1, pady=4)
        
        # 二进制数值色块（尺寸缩小到1/2）
        bit_label = tk.Label(
            block_frame, text=value, width=2, height=2,  # 原宽5→2，高4→2
            bg="white" if value == "0" else "lightgreen", 
            relief="solid", font=("Arial", 10, "bold")  # 原14→10
        )
        bit_label.pack(padx=1, pady=1)  # 原padx=2→1，pady=2→1
        
        # 位数标注（缩小字体）
        bit_pos = len(frame_list)  # 位数位置
        pos_label = ttk.Label(block_frame, text=f"2^{bit_pos}", font=("Arial", 7))  # 原9→7
        pos_label.pack()
        
        # 存储控件引用
        frame_list.append({
            "frame": block_frame,
            "bit_label": bit_label,
            "pos_label": pos_label,
            "column": col
        })
        
        return bit_label

    def update_binary_visual(self, *args):
        """动态更新二进制可视化（无位数限制+精致色块）"""
        # ---------------- 处理数字1 ----------------
        try:
            is_valid, num1 = validate_decimal_input(self.num1_var.get())
            if not is_valid:
                raise ValueError(num1)
            
            # 获取实际二进制字符串和有效位数（无限制）
            bin1, effective_bits1 = decimal_to_binary(num1)
            
            # 清空原有色块
            for frame in self.bin1_frames:
                frame["frame"].destroy()
            self.bin1_frames.clear()
            
            # 从高位到低位创建色块（反转字符串，便于从左到右显示高位）
            bin1_reversed = bin1[::-1]  # 反转，低位在前
            for i, bit in enumerate(bin1_reversed):
                self._create_bit_block(0, i+1, bit, self.bin1_frames)
            
            logging.info(f"数字1动态可视化 - 十进制：{num1}，二进制：{bin1}，有效位数：{effective_bits1}")
        except ValueError:
            # 输入无效时重置为单个0色块
            for frame in self.bin1_frames:
                frame["frame"].destroy()
            self.bin1_frames.clear()
            self._create_bit_block(0, 1, "0", self.bin1_frames)
        
        # ---------------- 处理数字2 ----------------
        try:
            is_valid, num2 = validate_decimal_input(self.num2_var.get())
            if not is_valid:
                raise ValueError(num2)
            
            bin2, effective_bits2 = decimal_to_binary(num2)
            
            for frame in self.bin2_frames:
                frame["frame"].destroy()
            self.bin2_frames.clear()
            
            bin2_reversed = bin2[::-1]
            for i, bit in enumerate(bin2_reversed):
                self._create_bit_block(1, i+1, bit, self.bin2_frames)
            
            logging.info(f"数字2动态可视化 - 十进制：{num2}，二进制：{bin2}，有效位数：{effective_bits2}")
        except ValueError:
            for frame in self.bin2_frames:
                frame["frame"].destroy()
            self.bin2_frames.clear()
            self._create_bit_block(1, 1, "0", self.bin2_frames)

    def update_result_visual(self, result):
        """更新结果的动态可视化（精致色块）"""
        # 清空原有色块
        for frame in self.result_bin_frames:
            frame["frame"].destroy()
        self.result_bin_frames.clear()
        
        if result is None:
            self._create_bit_block(2, 1, "0", self.result_bin_frames)
            return
        
        # 获取结果的二进制和有效位数（无限制）
        bin_result, effective_bits = decimal_to_binary(result)
        bin_result_reversed = bin_result[::-1]
        
        # 创建结果色块
        for i, bit in enumerate(bin_result_reversed):
            bit_label = self._create_bit_block(2, i+1, bit, self.result_bin_frames)
            # 结果色块用浅蓝色区分
            bit_label.config(bg="lightblue" if bit == "1" else "white")
        
        logging.info(f"结果动态可视化 - 十进制：{result}，二进制：{bin_result}，有效位数：{effective_bits}")

    def calculate(self):
        """执行计算并展示结果"""
        self.result_var.set("")
        self.explanation_text.delete(1.0, tk.END)
        
        # 验证输入
        is_valid1, num1 = validate_decimal_input(self.num1_var.get())
        if not is_valid1:
            messagebox.showerror("输入错误", num1)
            logging.error(f"数字1输入错误：{num1}")
            return
        
        is_valid2, num2 = validate_decimal_input(self.num2_var.get())
        if not is_valid2:
            messagebox.showerror("输入错误", num2)
            logging.error(f"数字2输入错误：{num2}")
            return
        
        operator = self.operator_var.get()
        
        try:
            result, explanation = binary_calculate(num1, num2, operator)
            
            if result is not None:
                self.result_var.set(str(result))
                # 更新结果的动态可视化
                self.update_result_visual(result)
            else:
                self.result_var.set("计算失败")
                self.update_result_visual(None)
            
            self.explanation_text.insert(1.0, explanation)
            
        except Exception as e:
            messagebox.showerror("计算错误", f"计算过程出错：{str(e)}")
            logging.error(f"计算异常 - {str(e)}，输入数1：{num1}，数2：{num2}，运算符：{operator}")

# -------------------------- 主程序入口 --------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = BinaryCalculatorUI(root)
    logging.info("二进制模拟简易计算机程序启动（精致色块版）")
    root.mainloop()
    logging.info("二进制模拟简易计算机程序退出")