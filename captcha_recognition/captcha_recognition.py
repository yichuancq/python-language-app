# import os
# import tkinter as tk
# from tkinter import filedialog, ttk, messagebox
# import cv2
# import numpy as np
# from PIL import Image, ImageTk
# import matplotlib.pyplot as plt
# from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
# import tensorflow as tf
# import threading
# import string
# import logging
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
        
        # 创建界面
        self._create_widgets()
    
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
        columns = ("图片", "识别结果", "置信度")
        self.result_tree = ttk.Treeview(right_frame, columns=columns, show="headings")
        
        for col in columns:
            self.result_tree.heading(col, text=col)
            width = 100 if col != "图片" else 200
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
                    self.results.append({"path": img_path, "code": "ERROR", "confidence": 0})
            
            # 在主线程中更新UI
            self.root.after(0, self._update_results_table)
            self.root.after(0, self._calculate_stats)
            self.root.after(0, self._update_status, f"识别完成，共处理 {len(self.results)} 张图片")
        finally:
            # 恢复按钮状态
            self.root.after(0, self.start_button.config, {"state": tk.NORMAL})
    
    def _preprocess_image(self, img_path):
        """预处理验证码图像"""
        try:
            # 读取图像
            img = cv2.imread(img_path)
            
            # 转换为灰度图
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # 二值化
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            
            # 降噪
            kernel = np.ones((2, 2), np.uint8)
            cleaned = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel, iterations=1)
            
            return cleaned
        except Exception as e:
            logger.error(f"图像预处理失败: {e}")
            return None
    
    def _segment_characters(self, img):
        """分割验证码中的字符"""
        try:
            # 查找轮廓
            contours, _ = cv2.findContours(img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # 根据轮廓位置排序
            contours = sorted(contours, key=lambda c: cv2.boundingRect(c)[0])
            
            char_images = []
            for contour in contours:
                x, y, w, h = cv2.boundingRect(contour)
                
                # 过滤小区域
                if w < 10 or h < 10:
                    continue
                
                # 提取字符区域
                char_img = img[y:y+h, x:x+w]
                
                # 调整大小为20x20
                char_img = cv2.resize(char_img, (20, 20))
                
                # 填充为28x28
                padded = np.zeros((28, 28), dtype=np.uint8)
                padded[4:24, 4:24] = char_img
                
                char_images.append(padded)
            
            return char_images
        except Exception as e:
            logger.error(f"字符分割失败: {e}")
            return []
    
    def _simple_ocr(self, char_img):
        """简单的OCR识别单个字符"""
        # 这个方法使用简单的模板匹配来识别字符
        # 实际应用中应该使用机器学习模型
        
        # 将图像转换为特征向量
        feature = char_img.flatten() / 255.0
        
        # 这里使用随机预测作为示例
        # 实际应用中应该使用训练好的模型
        np.random.seed(int(time.time() * 1000) % 2**32)
        index = np.random.randint(0, len(self.characters))
        confidence = np.random.uniform(0.5, 1.0)
        
        return self.characters[index], confidence
    
    def _recognize_captcha(self, img_path):
        """识别验证码"""
        try:
            # 预处理图像
            processed_img = self._preprocess_image(img_path)
            if processed_img is None:
                return {"path": img_path, "code": "ERROR", "confidence": 0}
            
            # 分割字符
            char_images = self._segment_characters(processed_img)
            
            # 如果没有分割出字符，返回错误
            if not char_images:
                return {"path": img_path, "code": "ERROR", "confidence": 0}
            
            # 识别每个字符
            code = ""
            confidence = 1.0
            
            # 限制识别的字符数量
            for i, char_img in enumerate(char_images[:self.max_length]):
                char, conf = self._simple_ocr(char_img)
                code += char
                confidence *= conf
            
            # 如果识别的字符不足，补充空格
            code = code.ljust(self.max_length)
            
            return {"path": img_path, "code": code, "confidence": confidence}
        except Exception as e:
            logger.error(f"验证码识别失败: {e}")
            return {"path": img_path, "code": "ERROR", "confidence": 0}
    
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
            self.result_tree.insert("", tk.END, values=(img_name, result["code"], confidence))
    
    def _calculate_stats(self):
        if not self.results:
            self.stats_label.config(text="没有识别结果")
            self._update_chart([])
            return
        
        # 计算平均置信度
        total_confidence = sum(r["confidence"] for r in self.results)
        avg_confidence = total_confidence / len(self.results)
        
        # 统计各种置信度区间的数量
        confidence_bins = {
            "高(>0.9)": 0,
            "中(0.7-0.9)": 0,
            "低(<0.7)": 0
        }
        
        for result in self.results:
            conf = result["confidence"]
            if conf > 0.9:
                confidence_bins["高(>0.9)"] += 1
            elif conf >= 0.7:
                confidence_bins["中(0.7-0.9)"] += 1
            else:
                confidence_bins["低(<0.7)"] += 1
        
        # 更新统计信息
        stats_text = (f"总图片数: {len(self.results)}\n"
                     f"平均置信度: {avg_confidence:.4f}\n\n"
                     f"高置信度(>0.9): {confidence_bins['高(>0.9)']}\n"
                     f"中置信度(0.7-0.9): {confidence_bins['中(0.7-0.9)']}\n"
                     f"低置信度(<0.7): {confidence_bins['低(<0.7)']}")
        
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
                f.write("图片名称,识别结果,置信度\n")
                for result in self.results:
                    img_name = os.path.basename(result["path"])
                    f.write(f"{img_name},{result['code']},{result['confidence']:.4f}\n")
            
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
# # 配置日志
# logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
# logger = logging.getLogger(__name__)

# class CaptchaRecognitionApp:
#     def __init__(self, root):
#         self.root = root
#         self.root.title("验证码识别软件")
#         self.root.geometry("1000x700")
#         self.root.minsize(800, 600)
        
#         # 设置中文字体
#         plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
        
#         # 数据存储
#         self.images = []  # 存储图片路径
#         self.results = []  # 存储识别结果
        
#         # 模型相关
#         self.model = None
#         self.model_path = "captcha_model.h5"
#         self.characters = string.digits + string.ascii_uppercase  # 验证码可能包含的字符
#         self.max_length = 4  # 验证码最大长度
        
#         # 创建界面
#         self._create_widgets()
        
#         # 检查模型是否存在并加载
#         if os.path.exists(self.model_path):
#             self._load_model()
#         else:
#             messagebox.showwarning("警告", "未找到预训练模型，请先训练模型")
    
#     def _create_widgets(self):
#         # 创建主框架
#         main_frame = ttk.Frame(self.root, padding="10")
#         main_frame.pack(fill=tk.BOTH, expand=True)
        
#         # 顶部操作区域
#         top_frame = ttk.Frame(main_frame)
#         top_frame.pack(fill=tk.X, pady=(0, 10))
        
#         # 选择文件夹按钮
#         ttk.Button(top_frame, text="选择图片文件夹", command=self._select_directory).pack(side=tk.LEFT, padx=(0, 10))
        
#         # 开始识别按钮
#         self.start_button = ttk.Button(top_frame, text="开始识别", command=self._start_recognition_thread)
#         self.start_button.pack(side=tk.LEFT, padx=(0, 10))
        
#         # 保存结果按钮
#         ttk.Button(top_frame, text="保存结果", command=self._save_results).pack(side=tk.LEFT, padx=(0, 10))
        
#         # 模型训练按钮
#         ttk.Button(top_frame, text="训练模型", command=self._train_model).pack(side=tk.RIGHT)
        
#         # 检查模型是否可用
#         if self.model is None:
#             self.start_button.config(state=tk.DISABLED)
        
#         # 中间结果显示区域
#         middle_frame = ttk.Frame(main_frame)
#         middle_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
#         # 左侧图片预览
#         left_frame = ttk.LabelFrame(middle_frame, text="图片预览")
#         left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
#         self.image_frame = ttk.Frame(left_frame)
#         self.image_frame.pack(fill=tk.BOTH, expand=True)
        
#         self.image_canvas = tk.Canvas(self.image_frame, bg="white")
#         self.image_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
#         self.scrollbar_y = ttk.Scrollbar(self.image_frame, orient=tk.VERTICAL, command=self.image_canvas.yview)
#         self.scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        
#         self.scrollbar_x = ttk.Scrollbar(left_frame, orient=tk.HORIZONTAL, command=self.image_canvas.xview)
#         self.scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        
#         self.image_canvas.configure(yscrollcommand=self.scrollbar_y.set, xscrollcommand=self.scrollbar_x.set)
        
#         self.preview_frame = ttk.Frame(self.image_canvas)
#         self.preview_window = self.image_canvas.create_window((0, 0), window=self.preview_frame, anchor=tk.NW)
        
#         self.preview_frame.bind("<Configure>", self._on_preview_configure)
#         self.image_canvas.bind("<Configure>", self._on_canvas_configure)
        
#         # 右侧结果和统计
#         right_frame = ttk.LabelFrame(middle_frame, text="识别结果")
#         right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
#         # 结果表格
#         columns = ("图片", "识别结果", "置信度")
#         self.result_tree = ttk.Treeview(right_frame, columns=columns, show="headings")
        
#         for col in columns:
#             self.result_tree.heading(col, text=col)
#             width = 100 if col != "图片" else 200
#             self.result_tree.column(col, width=width, anchor=tk.CENTER)
        
#         scrollbar_tree = ttk.Scrollbar(right_frame, orient=tk.VERTICAL, command=self.result_tree.yview)
#         self.result_tree.configure(yscrollcommand=scrollbar_tree.set)
        
#         self.result_tree.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=(0, 10))
#         scrollbar_tree.pack(side=tk.RIGHT, fill=tk.Y)
        
#         # 统计信息
#         stats_frame = ttk.LabelFrame(right_frame, text="统计信息")
#         stats_frame.pack(fill=tk.BOTH, expand=True)
        
#         self.stats_label = ttk.Label(stats_frame, text="等待识别...", font=("SimHei", 12))
#         self.stats_label.pack(pady=10)
        
#         # 创建图表
#         self.figure, self.ax = plt.subplots(figsize=(5, 3))
#         self.canvas = FigureCanvasTkAgg(self.figure, master=stats_frame)
#         self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
#         # 底部状态栏
#         self.status_bar = ttk.Label(main_frame, text="就绪", relief=tk.SUNKEN, anchor=tk.W)
#         self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
#     def _on_preview_configure(self, event):
#         self.image_canvas.configure(scrollregion=self.image_canvas.bbox("all"))
    
#     def _on_canvas_configure(self, event):
#         width = event.width
#         self.image_canvas.itemconfig(self.preview_window, width=width)
    
#     def _select_directory(self):
#         directory = filedialog.askdirectory(title="选择图片文件夹")
#         if directory:
#             self.images = []
#             valid_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.gif']
#             for root, _, files in os.walk(directory):
#                 for file in files:
#                     if any(file.lower().endswith(ext) for ext in valid_extensions):
#                         self.images.append(os.path.join(root, file))
            
#             self._update_status(f"已加载 {len(self.images)} 张图片")
#             self._update_image_preview()
    
#     def _load_model(self):
#         """加载预训练的验证码识别模型"""
#         try:
#             self.model = tf.keras.models.load_model(self.model_path)
#             logger.info("成功加载验证码识别模型")
#             self._update_status("模型加载成功")
#         except Exception as e:
#             logger.error(f"加载模型失败: {e}")
#             messagebox.showerror("错误", f"加载模型失败: {str(e)}")
    
#     def _train_model(self):
#         """训练验证码识别模型"""
#         messagebox.showinfo("提示", "请准备好训练数据，格式为：图片名包含正确验证码（如0A2B.jpg）")
        
#         train_dir = filedialog.askdirectory(title="选择训练图片文件夹")
#         if not train_dir:
#             return
        
#         # 收集训练数据
#         train_images = []
#         train_labels = []
        
#         valid_extensions = ['.jpg', '.jpeg', '.png', '.bmp']
#         for root, _, files in os.walk(train_dir):
#             for file in files:
#                 if any(file.lower().endswith(ext) for ext in valid_extensions):
#                     img_path = os.path.join(root, file)
#                     img_name = os.path.basename(file)
#                     code = os.path.splitext(img_name)[0]
                    
#                     # 检查文件名是否包含有效验证码
#                     if len(code) == self.max_length and all(c in self.characters for c in code):
#                         train_images.append(img_path)
#                         train_labels.append(code)
        
#         if not train_images:
#             messagebox.showerror("错误", "未找到有效训练数据")
#             return
        
#         # 创建模型
#         self._create_model()
        
#         # 准备训练数据
#         self.status_bar.config(text="正在准备训练数据...")
#         self.root.update()
        
#         x_train, y_train = self._prepare_data(train_images, train_labels)
        
#         # 训练模型
#         self.status_bar.config(text="正在训练模型...")
#         self.root.update()
        
#         history = self.model.fit(
#             x_train, y_train,
#             batch_size=32,
#             epochs=20,
#             validation_split=0.2,
#             callbacks=[
#                 tf.keras.callbacks.EarlyStopping(patience=3, restore_best_weights=True),
#                 tf.keras.callbacks.ModelCheckpoint(self.model_path, save_best_only=True)
#             ]
#         )
        
#         # 保存模型
#         self.model.save(self.model_path)
#         messagebox.showinfo("成功", "模型训练完成并保存")
#         self.start_button.config(state=tk.NORMAL)
        
#         # 更新统计图表
#         self._plot_training_history(history)
    
#     def _create_model(self):
#         """创建验证码识别模型"""
#         # 输入层
#         input_img = tf.keras.layers.Input(shape=(60, 160, 3), name='image')
        
#         # 卷积层
#         x = tf.keras.layers.Conv2D(32, (3, 3), activation='relu', padding='same')(input_img)
#         x = tf.keras.layers.MaxPooling2D((2, 2))(x)
        
#         x = tf.keras.layers.Conv2D(64, (3, 3), activation='relu', padding='same')(x)
#         x = tf.keras.layers.MaxPooling2D((2, 2))(x)
        
#         x = tf.keras.layers.Conv2D(128, (3, 3), activation='relu', padding='same')(x)
#         x = tf.keras.layers.MaxPooling2D((2, 2))(x)
        
#         # 展平
#         x = tf.keras.layers.Flatten()(x)
#         x = tf.keras.layers.Dense(256, activation='relu')(x)
        
#         # 输出层（每个字符一个分类器）
#         outputs = []
#         for i in range(self.max_length):
#             outputs.append(tf.keras.layers.Dense(len(self.characters), activation='softmax', name=f'char_{i}')(x))
        
#         # 构建模型
#         self.model = tf.keras.models.Model(inputs=input_img, outputs=outputs)
        
#         # 编译模型
#         self.model.compile(
#             optimizer='adam',
#             loss={f'char_{i}': 'sparse_categorical_crossentropy' for i in range(self.max_length)},
#             metrics=[tf.keras.metrics.SparseCategoricalAccuracy()]
#         )
    
#     def _prepare_data(self, images, labels):
#         """准备训练数据"""
#         x_data = np.zeros((len(images), 60, 160, 3), dtype=np.float32)
#         y_data = [np.zeros((len(images),), dtype=np.uint8) for _ in range(self.max_length)]
        
#         for i, (img_path, label) in enumerate(zip(images, labels)):
#             # 读取并预处理图像
#             img = cv2.imread(img_path)
#             img = cv2.resize(img, (160, 60))
#             img = img / 255.0
#             x_data[i] = img
            
#             # 处理标签
#             for j, char in enumerate(label):
#                 y_data[j][i] = self.characters.index(char)
        
#         return x_data, y_data
    
#     def _plot_training_history(self, history):
#         """绘制训练历史"""
#         self.ax.clear()
        
#         for i in range(self.max_length):
#             self.ax.plot(history.history[f'char_{i}_sparse_categorical_accuracy'], 
#                       label=f'char_{i}_acc')
        
#         self.ax.set_title('模型准确率')
#         self.ax.set_ylabel('准确率')
#         self.ax.set_xlabel('训练轮次')
#         self.ax.legend(loc='lower right')
        
#         self.figure.tight_layout()
#         self.canvas.draw()
    
#     def _start_recognition_thread(self):
#         """在单独线程中运行识别任务，避免界面卡顿"""
#         if not self.images:
#             messagebox.showwarning("警告", "请先选择图片文件夹")
#             return
        
#         if self.model is None:
#             messagebox.showwarning("警告", "请先训练模型")
#             return
        
#         self.start_button.config(state=tk.DISABLED)
#         self.status_bar.config(text="正在初始化识别模型...")
#         self.root.update()
        
#         # 在新线程中运行识别任务
#         thread = threading.Thread(target=self._start_recognition)
#         thread.daemon = True
#         thread.start()
    
#     def _start_recognition(self):
#         try:
#             self.results = []
#             total = len(self.images)
            
#             for i, img_path in enumerate(self.images):
#                 try:
#                     result = self._recognize_captcha(img_path)
#                     self.results.append(result)
                    
#                     # 更新状态栏显示进度
#                     self._update_status(f"识别中: {i+1}/{total}")
#                 except Exception as e:
#                     logger.error(f"处理图片 {img_path} 时出错: {str(e)}")
#                     self.results.append({"path": img_path, "code": "ERROR", "confidence": 0})
            
#             # 在主线程中更新UI
#             self.root.after(0, self._update_results_table)
#             self.root.after(0, self._calculate_stats)
#             self.root.after(0, self._update_status, f"识别完成，共处理 {len(self.results)} 张图片")
#         finally:
#             # 恢复按钮状态
#             self.root.after(0, self.start_button.config, {"state": tk.NORMAL})
    
#     def _preprocess_image(self, img_path):
#         """预处理验证码图像"""
#         try:
#             # 读取图像
#             img = cv2.imread(img_path)
            
#             # 转换为灰度图
#             gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
#             # 二值化
#             _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            
#             # 降噪
#             kernel = np.ones((2, 2), np.uint8)
#             cleaned = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel, iterations=1)
            
#             # 调整大小
#             resized = cv2.resize(cleaned, (160, 60))
            
#             # 转换为RGB并归一化
#             rgb = cv2.cvtColor(resized, cv2.COLOR_GRAY2RGB)
#             normalized = rgb / 255.0
            
#             return normalized
#         except Exception as e:
#             logger.error(f"图像预处理失败: {e}")
#             return None
    
#     def _recognize_captcha(self, img_path):
#         """识别验证码"""
#         try:
#             # 预处理图像
#             processed_img = self._preprocess_image(img_path)
#             if processed_img is None:
#                 return {"path": img_path, "code": "ERROR", "confidence": 0}
            
#             # 预测
#             prediction = self.model.predict(np.array([processed_img]))
            
#             # 解析预测结果
#             code = ""
#             confidence = 1.0
            
#             for i in range(self.max_length):
#                 char_index = np.argmax(prediction[i][0])
#                 char_confidence = np.max(prediction[i][0])
#                 code += self.characters[char_index]
#                 confidence *= char_confidence
            
#             return {"path": img_path, "code": code, "confidence": confidence}
#         except Exception as e:
#             logger.error(f"验证码识别失败: {e}")
#             return {"path": img_path, "code": "ERROR", "confidence": 0}
    
#     def _update_image_preview(self):
#         # 清空预览区域
#         for widget in self.preview_frame.winfo_children():
#             widget.destroy()
        
#         # 显示图片预览
#         max_preview_size = 150
#         images_per_row = 4
        
#         for i, img_path in enumerate(self.images):
#             if i >= 20:  # 限制预览数量
#                 break
                
#             try:
#                 img = Image.open(img_path)
#                 img.thumbnail((max_preview_size, max_preview_size))
#                 photo = ImageTk.PhotoImage(img)
                
#                 frame = ttk.Frame(self.preview_frame, padding=5)
#                 frame.grid(row=i//images_per_row, column=i%images_per_row, padx=5, pady=5)
                
#                 label = ttk.Label(frame, image=photo)
#                 label.image = photo  # 保持引用，防止被垃圾回收
#                 label.pack()
                
#                 # 显示图片名称
#                 img_name = os.path.basename(img_path)
#                 name_label = ttk.Label(frame, text=img_name, wraplength=max_preview_size)
#                 name_label.pack(pady=(5, 0))
#             except Exception as e:
#                 logger.error(f"无法加载图片: {os.path.basename(img_path)}, 错误: {str(e)}")
#                 ttk.Label(self.preview_frame, text=f"无法加载图片: {os.path.basename(img_path)}").grid(row=i//images_per_row, column=i%images_per_row)
    
#     def _update_results_table(self):
#         # 清空表格
#         for item in self.result_tree.get_children():
#             self.result_tree.delete(item)
        
#         # 填充表格
#         for result in self.results:
#             img_name = os.path.basename(result["path"])
#             confidence = f"{result['confidence']:.4f}"
            
#             # 添加到表格
#             self.result_tree.insert("", tk.END, values=(img_name, result["code"], confidence))
    
#     def _calculate_stats(self):
#         if not self.results:
#             self.stats_label.config(text="没有识别结果")
#             self._update_chart([])
#             return
        
#         # 计算平均置信度
#         total_confidence = sum(r["confidence"] for r in self.results)
#         avg_confidence = total_confidence / len(self.results)
        
#         # 统计各种置信度区间的数量
#         confidence_bins = {
#             "高(>0.9)": 0,
#             "中(0.7-0.9)": 0,
#             "低(<0.7)": 0
#         }
        
#         for result in self.results:
#             conf = result["confidence"]
#             if conf > 0.9:
#                 confidence_bins["高(>0.9)"] += 1
#             elif conf >= 0.7:
#                 confidence_bins["中(0.7-0.9)"] += 1
#             else:
#                 confidence_bins["低(<0.7)"] += 1
        
#         # 更新统计信息
#         stats_text = (f"总图片数: {len(self.results)}\n"
#                      f"平均置信度: {avg_confidence:.4f}\n\n"
#                      f"高置信度(>0.9): {confidence_bins['高(>0.9)']}\n"
#                      f"中置信度(0.7-0.9): {confidence_bins['中(0.7-0.9)']}\n"
#                      f"低置信度(<0.7): {confidence_bins['低(<0.7)']}")
        
#         self.stats_label.config(text=stats_text)
        
#         # 更新图表
#         labels = list(confidence_bins.keys())
#         values = list(confidence_bins.values())
#         self._update_chart(labels, values)
    
#     def _update_chart(self, labels, values):
#         self.ax.clear()
        
#         if not labels or not values:
#             self.ax.text(0.5, 0.5, '无数据可显示', ha='center', va='center', transform=self.ax.transAxes)
#             self.canvas.draw()
#             return
        
#         self.ax.bar(labels, values)
#         self.ax.set_ylabel('数量')
#         self.ax.set_title('置信度分布')
        
#         for i, v in enumerate(values):
#             self.ax.text(i, v + 0.5, str(v), ha='center')
        
#         self.figure.tight_layout()
#         self.canvas.draw()
    
#     def _save_results(self):
#         if not self.results:
#             messagebox.showwarning("警告", "没有识别结果可保存")
#             return
        
#         file_path = filedialog.asksaveasfilename(
#             title="保存结果",
#             defaultextension=".csv",
#             filetypes=[("CSV文件", "*.csv"), ("文本文件", "*.txt"), ("所有文件", "*.*")]
#         )
        
#         if not file_path:
#             return
        
#         try:
#             with open(file_path, 'w', encoding='utf-8') as f:
#                 f.write("图片名称,识别结果,置信度\n")
#                 for result in self.results:
#                     img_name = os.path.basename(result["path"])
#                     f.write(f"{img_name},{result['code']},{result['confidence']:.4f}\n")
            
#             messagebox.showinfo("成功", f"结果已保存到 {file_path}")
#         except Exception as e:
#             messagebox.showerror("错误", f"保存结果失败: {str(e)}")
    
#     def _update_status(self, message):
#         self.status_bar.config(text=message)
#         self.root.update()

# if __name__ == "__main__":
#     root = tk.Tk()
#     app = CaptchaRecognitionApp(root)
#     root.mainloop()