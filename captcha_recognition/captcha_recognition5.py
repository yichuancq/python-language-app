import os
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import cv2
import numpy as np
from PIL import Image, ImageTk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import threading
import string
import logging
import time
import easyocr
from collections import Counter
import tensorflow as tf
from tensorflow.keras.models import load_model

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class CaptchaRecognitionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("验证码识别软件")
        self.root.geometry("1000x700")
        self.root.minsize(800, 600)
        
        # 设置中文字体
        plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
        
        # 数据存储
        self.images = []  # 存储图片路径
        self.results = []  # 存储识别结果
        
        # 验证码参数
        self.characters = string.digits + string.ascii_uppercase  # 验证码可能包含的字符
        self.max_length = 4  # 验证码最大长度
        
        # 初始化OCR阅读器
        self.reader = easyocr.Reader(['en'])
        
        # 模板匹配相关
        self.template_dict = self._load_templates()
        
        # 深度学习模型
        self.cnn_model = self._load_cnn_model()
        
        # 创建界面
        self._create_widgets()
    
    def _load_templates(self):
        """加载字符模板"""
        template_dict = {}
        template_dir = "templates"  # 模板图片所在目录
        
        if not os.path.exists(template_dir):
            logger.warning(f"模板目录 {template_dir} 不存在")
            return template_dict
            
        for char in self.characters:
            template_path = os.path.join(template_dir, f"{char}.png")
            if os.path.exists(template_path):
                template_img = cv2.imread(template_path, 0)
                if template_img is not None:
                    # 调整模板大小
                    template_img = cv2.resize(template_img, (30, 30))
                    template_dict[char] = template_img
                else:
                    logger.warning(f"无法加载模板: {template_path}")
            else:
                logger.warning(f"模板文件 {template_path} 不存在")
        
        return template_dict
    
    def _load_cnn_model(self):
        """加载CNN模型"""
        model_path = "captcha_cnn_model.h5"  # 模型文件路径
        
        try:
            if os.path.exists(model_path):
                model = load_model(model_path)
                logger.info("CNN模型加载成功")
                return model
            else:
                logger.warning(f"CNN模型文件 {model_path} 不存在，将仅使用模板匹配")
                return None
        except Exception as e:
            logger.error(f"加载CNN模型失败: {e}")
            return None
    
    def _create_widgets(self):
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 顶部操作区域
        top_frame = ttk.Frame(main_frame)
        top_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 选择文件夹按钮
        ttk.Button(top_frame, text="选择图片文件夹", command=self._select_directory).pack(side=tk.LEFT, padx=(0, 10))
        
        # 开始识别按钮
        self.start_button = ttk.Button(top_frame, text="开始识别", command=self._start_recognition_thread)
        self.start_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # 保存结果按钮
        ttk.Button(top_frame, text="保存结果", command=self._save_results).pack(side=tk.LEFT, padx=(0, 10))
        
        # 中间结果显示区域
        middle_frame = ttk.Frame(main_frame)
        middle_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 左侧图片预览
        left_frame = ttk.LabelFrame(middle_frame, text="图片预览")
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        self.image_frame = ttk.Frame(left_frame)
        self.image_frame.pack(fill=tk.BOTH, expand=True)
        
        self.image_canvas = tk.Canvas(self.image_frame, bg="white")
        self.image_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.scrollbar_y = ttk.Scrollbar(self.image_frame, orient=tk.VERTICAL, command=self.image_canvas.yview)
        self.scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.scrollbar_x = ttk.Scrollbar(left_frame, orient=tk.HORIZONTAL, command=self.image_canvas.xview)
        self.scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.image_canvas.configure(yscrollcommand=self.scrollbar_y.set, xscrollcommand=self.scrollbar_x.set)
        
        self.preview_frame = ttk.Frame(self.image_canvas)
        self.preview_window = self.image_canvas.create_window((0, 0), window=self.preview_frame, anchor=tk.NW)
        
        self.preview_frame.bind("<Configure>", self._on_preview_configure)
        self.image_canvas.bind("<Configure>", self._on_canvas_configure)
        
        # 右侧结果和统计
        right_frame = ttk.LabelFrame(middle_frame, text="识别结果")
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        # 结果表格
        columns = ("图片", "识别结果", "置信度", "识别方式")
        self.result_tree = ttk.Treeview(right_frame, columns=columns, show="headings")
        
        for col in columns:
            self.result_tree.heading(col, text=col)
            width = 100 if col != "图片" else 150
            self.result_tree.column(col, width=width, anchor=tk.CENTER)
        
        scrollbar_tree = ttk.Scrollbar(right_frame, orient=tk.VERTICAL, command=self.result_tree.yview)
        self.result_tree.configure(yscrollcommand=scrollbar_tree.set)
        
        self.result_tree.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=(0, 10))
        scrollbar_tree.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 统计信息
        stats_frame = ttk.LabelFrame(right_frame, text="统计信息")
        stats_frame.pack(fill=tk.BOTH, expand=True)
        
        self.stats_label = ttk.Label(stats_frame, text="等待识别...", font=("SimHei", 12))
        self.stats_label.pack(pady=10)
        
        # 创建图表
        self.figure, self.ax = plt.subplots(figsize=(5, 3))
        self.canvas = FigureCanvasTkAgg(self.figure, master=stats_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # 底部状态栏
        self.status_bar = ttk.Label(main_frame, text="就绪", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def _on_preview_configure(self, event):
        self.image_canvas.configure(scrollregion=self.image_canvas.bbox("all"))
    
    def _on_canvas_configure(self, event):
        width = event.width
        self.image_canvas.itemconfig(self.preview_window, width=width)
    
    def _select_directory(self):
        directory = filedialog.askdirectory(title="选择图片文件夹")
        if directory:
            self.images = []
            valid_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.gif']
            for root, _, files in os.walk(directory):
                for file in files:
                    if any(file.lower().endswith(ext) for ext in valid_extensions):
                        self.images.append(os.path.join(root, file))
            
            self._update_status(f"已加载 {len(self.images)} 张图片")
            self._update_image_preview()
    
    def _start_recognition_thread(self):
        """在单独线程中运行识别任务，避免界面卡顿"""
        if not self.images:
            messagebox.showwarning("警告", "请先选择图片文件夹")
            return
        
        self.start_button.config(state=tk.DISABLED)
        self.status_bar.config(text="正在准备识别...")
        self.root.update()
        
        # 在新线程中运行识别任务
        thread = threading.Thread(target=self._start_recognition)
        thread.daemon = True
        thread.start()
    
    def _start_recognition(self):
        try:
            self.results = []
            total = len(self.images)
            
            for i, img_path in enumerate(self.images):
                try:
                    result = self._recognize_captcha(img_path)
                    self.results.append(result)
                    
                    # 更新状态栏显示进度
                    self._update_status(f"识别中: {i+1}/{total}")
                except Exception as e:
                    logger.error(f"处理图片 {img_path} 时出错: {str(e)}")
                    self.results.append({"path": img_path, "code": "ERROR", "confidence": 0, "method": "ERROR"})
            
            # 在主线程中更新UI
            self.root.after(0, self._update_results_table)
            self.root.after(0, self._calculate_stats)
            self.root.after(0, self._update_status, f"识别完成，共处理 {len(self.results)} 张图片")
        finally:
            # 恢复按钮状态
            self.root.after(0, self.start_button.config, {"state": tk.NORMAL})
    
    def remove_noise_lines(self, img):
        """增强的干扰线去除算法"""
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        # 开运算去除小干扰线片段
        kernel_open = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        opened = cv2.morphologyEx(gray, cv2.MORPH_OPEN, kernel_open)
        edges = cv2.Canny(opened, 50, 150, apertureSize=3)
        lines = cv2.HoughLinesP(edges, 1, np.pi / 180, 100, minLineLength=10, maxLineGap=5)
        if lines is not None:
            mask = np.ones(img.shape[:2], dtype=np.uint8) * 255
            for line in lines:
                x1, y1, x2, y2 = line[0]
                cv2.line(mask, (x1, y1), (x2, y2), 0, 2)
            img = cv2.bitwise_and(img, img, mask=mask)
        # 闭运算连接字符
        kernel_close = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        img = cv2.morphologyEx(img, cv2.MORPH_CLOSE, kernel_close)
        return img
    
    def _preprocess_image(self, img_path):
        """增强的图像预处理流程"""
        try:
            # 读取图像
            img = cv2.imread(img_path)
            
            # 去除干扰线
            img = self.remove_noise_lines(img)
            
            # 转换为灰度图
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # 自适应阈值二值化
            binary = cv2.adaptiveThreshold(
                gray, 255, 
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY_INV, 11, 2
            )
            
            # 降噪 - 使用中值滤波
            denoised = cv2.medianBlur(binary, 3)
            
            # 形态学操作 - 去除小噪点
            kernel = np.ones((2, 2), np.uint8)
            cleaned = cv2.morphologyEx(denoised, cv2.MORPH_OPEN, kernel, iterations=1)
            
            # 字符分割准备 - 水平投影分析
            height, width = cleaned.shape
            horizontal_projection = np.sum(cleaned, axis=0) / 255
            
            # 找到字符之间的间隙
            gaps = []
            is_gap = True
            for i in range(width):
                if horizontal_projection[i] < height * 0.1:  # 如果某列像素很少，认为是间隙
                    if not is_gap:
                        gaps.append(i)
                        is_gap = True
                else:
                    if is_gap:
                        gaps.append(i)
                        is_gap = False
            
            # 将间隙分为字符区域
            char_regions = []
            if len(gaps) > 1:
                for i in range(0, len(gaps)-1, 2):
                    start = gaps[i]
                    end = gaps[i+1]
                    if end - start > width * 0.05:  # 忽略过小的区域
                        char_regions.append((start, end))
            
            # 如果没有找到足够的字符区域，使用整个图像
            if not char_regions or len(char_regions) < self.max_length:
                char_regions = [(0, width)]
            
            # 反色（EasyOCR期望文本为深色，背景为浅色）
            inverted = cv2.bitwise_not(cleaned)
            
            return inverted, char_regions
        except Exception as e:
            logger.error(f"图像预处理失败: {e}")
            return None, []
    
    def _template_match(self, char_img):
        """使用模板匹配识别字符"""
        if not self.template_dict:
            return None, 0
        
        # 调整字符图像大小
        char_img = cv2.resize(char_img, (30, 30))
        
        best_match = None
        best_score = -1
        
        for char, template in self.template_dict.items():
            # 使用归一化相关系数匹配
            result = cv2.matchTemplate(char_img, template, cv2.TM_CCOEFF_NORMED)
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
            
            if max_val > best_score:
                best_score = max_val
                best_match = char
        
        return best_match, best_score
    
    def _cnn_predict(self, char_img):
        """使用CNN模型识别字符"""
        if self.cnn_model is None:
            return None, 0
        
        # 调整字符图像大小并预处理
        char_img = cv2.resize(char_img, (30, 30))
        char_img = char_img.reshape(1, 30, 30, 1).astype('float32') / 255.0
        
        # 预测
        predictions = self.cnn_model.predict(char_img, verbose=0)
        predicted_index = np.argmax(predictions)
        confidence = float(predictions[0][predicted_index])
        predicted_char = self.characters[predicted_index]
        
        return predicted_char, confidence
    
    def _hybrid_recognize(self, char_img):
        """混合识别方法：先尝试模板匹配，失败则使用CNN"""
        # 模板匹配
        template_char, template_confidence = self._template_match(char_img)
        
        # 如果模板匹配置信度高，直接返回结果
        if template_confidence > 0.85:
            return template_char, template_confidence, "模板匹配"
        
        # 否则使用CNN模型
        if self.cnn_model is not None:
            cnn_char, cnn_confidence = self._cnn_predict(char_img)
            
            # 如果CNN置信度高，返回CNN结果
            if cnn_confidence > 0.7:
                return cnn_char, cnn_confidence, "CNN模型"
        
        # 如果两种方法都不自信，使用EasyOCR作为后备
        result = self.reader.readtext(char_img, detail=0, allowlist=self.characters)
        if result:
            char = result[0][0].upper()
            # 验证字符是否在允许的字符集中
            if char in self.characters:
                return char, 0.6, "EasyOCR"  # EasyOCR置信度设为固定值
        
        # 如果都失败，返回默认值
        return '?', 0.5, "默认"
    
    def _recognize_captcha(self, img_path):
        """改进的验证码识别算法"""
        try:
            # 预处理图像
            processed_img, char_regions = self._preprocess_image(img_path)
            if processed_img is None:
                return {"path": img_path, "code": "ERROR", "confidence": 0, "method": "ERROR"}
            
            # 对每个字符区域进行识别
            code = ""
            confidence = 1.0
            methods = []
            
            # 如果找到了足够的字符区域，逐个识别
            if len(char_regions) >= self.max_length:
                for i, (start, end) in enumerate(char_regions[:self.max_length]):
                    # 提取字符区域
                    char_img = processed_img[:, start:end]
                    
                    # 使用混合识别方法
                    char, char_conf, method = self._hybrid_recognize(char_img)
                    
                    code += char
                    confidence *= char_conf
                    methods.append(method)
            
            # 如果没有找到足够的字符区域，识别整个图像
            else:
                # 调整图像大小以提高识别准确率
                processed_img = cv2.resize(processed_img, (self.max_length * 50, 50))
                
                # 使用EasyOCR识别整个验证码
                result = self.reader.readtext(processed_img, detail=0, allowlist=self.characters)
                
                if result:
                    text = result[0].upper()
                    # 过滤不在允许字符集内的字符
                    filtered_text = ''.join([c for c in text if c in self.characters])
                    
                    # 如果过滤后的文本长度小于验证码长度，补充空格
                    if len(filtered_text) < self.max_length:
                        code = filtered_text.ljust(self.max_length)
                    else:
                        code = filtered_text[:self.max_length]
                    
                    # 计算置信度（简化处理）
                    confidence = len(filtered_text) / self.max_length
                    methods = ["EasyOCR"] * self.max_length
                else:
                    code = '?' * self.max_length
                    confidence = 0.0
                    methods = ["默认"] * self.max_length
            
            # 后处理 - 检查常见的混淆字符
            code = self._post_process(code)
            
            # 确定主要识别方法
            main_method = max(set(methods), key=methods.count)
            
            return {"path": img_path, "code": code, "confidence": confidence, "method": main_method}
        except Exception as e:
            logger.error(f"验证码识别失败: {e}")
            return {"path": img_path, "code": "ERROR", "confidence": 0, "method": "ERROR"}
    
    def _find_best_match(self, char):
        """找到与识别字符最接近的允许字符"""
        # 简化处理，实际应用中可以使用更复杂的字符匹配算法
        if char in self.characters:
            return char
        return '?'
    
    def _post_process(self, code):
        """验证码后处理，修复常见的识别错误"""
        # 字符替换映射表，用于修复常见的识别错误
        replacements = {
            '0': 'O', '1': 'I', '5': 'S', '2': 'Z', '8': 'B'
        }
        
        processed_code = ''
        for c in code:
            if c in replacements:
                processed_code += replacements[c]
            else:
                processed_code += c
        
        return processed_code
    
    def _update_image_preview(self):
        # 清空预览区域
        for widget in self.preview_frame.winfo_children():
            widget.destroy()
        
        # 显示图片预览
        max_preview_size = 150
        images_per_row = 4
        
        for i, img_path in enumerate(self.images):
            if i >= 20:  # 限制预览数量
                break
                
            try:
                img = Image.open(img_path)
                img.thumbnail((max_preview_size, max_preview_size))
                photo = ImageTk.PhotoImage(img)
                
                frame = ttk.Frame(self.preview_frame, padding=5)
                frame.grid(row=i//images_per_row, column=i%images_per_row, padx=5, pady=5)
                
                label = ttk.Label(frame, image=photo)
                label.image = photo  # 保持引用，防止被垃圾回收
                label.pack()
                
                # 显示图片名称
                img_name = os.path.basename(img_path)
                name_label = ttk.Label(frame, text=img_name, wraplength=max_preview_size)
                name_label.pack(pady=(5, 0))
            except Exception as e:
                logger.error(f"无法加载图片: {os.path.basename(img_path)}, 错误: {str(e)}")
                ttk.Label(self.preview_frame, text=f"无法加载图片: {os.path.basename(img_path)}").grid(row=i//images_per_row, column=i%images_per_row)
    
    def _update_results_table(self):
        # 清空表格
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)
        
        # 填充表格
        for result in self.results:
            img_name = os.path.basename(result["path"])
            confidence = f"{result['confidence']:.4f}"
            
            # 添加到表格
            self.result_tree.insert("", tk.END, values=(img_name, result["code"], confidence, result["method"]))
    
    def _calculate_stats(self):
        if not self.results:
            self.stats_label.config(text="没有识别结果")
            self._update_chart([])
            return
        
        # 计算平均置信度
        valid_results = [r for r in self.results if r["code"] != "ERROR"]
        if not valid_results:
            self.stats_label.config(text="没有有效识别结果")
            self._update_chart([])
            return
        
        total_confidence = sum(r["confidence"] for r in valid_results)
        avg_confidence = total_confidence / len(valid_results)
        
        # 统计各种置信度区间的数量
        confidence_bins = {
            "高(>0.9)": 0,
            "中(0.7-0.9)": 0,
            "低(<0.7)": 0
        }
        
        for result in valid_results:
            conf = result["confidence"]
            if conf > 0.9:
                confidence_bins["高(>0.9)"] += 1
            elif conf >= 0.7:
                confidence_bins["中(0.7-0.9)"] += 1
            else:
                confidence_bins["低(<0.7)"] += 1
        
        # 统计识别方法分布
        method_counts = {}
        for result in valid_results:
            method = result["method"]
            method_counts[method] = method_counts.get(method, 0) + 1
        
        # 更新统计信息
        stats_text = (f"总图片数: {len(self.results)}\n"
                     f"有效识别: {len(valid_results)}\n"
                     f"平均置信度: {avg_confidence:.4f}\n\n"
                     f"高置信度(>0.9): {confidence_bins['高(>0.9)']}\n"
                     f"中置信度(0.7-0.9): {confidence_bins['中(0.7-0.9)']}\n"
                     f"低置信度(<0.7): {confidence_bins['低(<0.7)']}\n\n"
                     f"识别方法分布:")
        
        for method, count in method_counts.items():
            stats_text += f"\n  - {method}: {count}"
        
        self.stats_label.config(text=stats_text)
        
        # 更新图表
        labels = list(confidence_bins.keys())
        values = list(confidence_bins.values())
        self._update_chart(labels, values)
    
    def _update_chart(self, labels, values):
        self.ax.clear()
        
        if not labels or not values:
            self.ax.text(0.5, 0.5, '无数据可显示', ha='center', va='center', transform=self.ax.transAxes)
            self.canvas.draw()
            return
        
        self.ax.bar(labels, values)
        self.ax.set_ylabel('数量')
        self.ax.set_title('置信度分布')
        
        for i, v in enumerate(values):
            self.ax.text(i, v + 0.5, str(v), ha='center')
        
        self.figure.tight_layout()
        self.canvas.draw()
    
    def _save_results(self):
        if not self.results:
            messagebox.showwarning("警告", "没有识别结果可保存")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="保存结果",
            defaultextension=".csv",
            filetypes=[("CSV文件", "*.csv"), ("文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        
        if not file_path:
            return
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write("图片名称,识别结果,置信度,识别方法\n")
                for result in self.results:
                    img_name = os.path.basename(result["path"])
                    f.write(f"{img_name},{result['code']},{result['confidence']:.4f},{result['method']}\n")
            
            messagebox.showinfo("成功", f"结果已保存到 {file_path}")
        except Exception as e:
            messagebox.showerror("错误", f"保存结果失败: {str(e)}")
    
    def _update_status(self, message):
        self.status_bar.config(text=message)
        self.root.update()

if __name__ == "__main__":
    root = tk.Tk()
    app = CaptchaRecognitionApp(root)
    root.mainloop()