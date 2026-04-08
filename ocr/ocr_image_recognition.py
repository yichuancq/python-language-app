import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import cv2
import numpy as np
import pytesseract
from PIL import Image, ImageTk, ImageDraw
import os
from datetime import datetime
import logging

# 设置pytesseract路径（根据你的安装路径调整）
# pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
# 配置Tesseract路径
pytesseract.pytesseract.tesseract_cmd = r'C:/Program Files/Tesseract-OCR/tesseract.exe'
class OCRApp:
    def __init__(self, root):
        self.root = root
        self.root.title("图片OCR文本识别")
        self.root.geometry("1000x700")
        self.root.minsize(800, 600)
        
        # 设置中文字体支持
        self.style = ttk.Style()
        self.style.configure("TLabel", font=("SimHei", 10))
        self.style.configure("TButton", font=("SimHei", 10))
        self.style.configure("TCheckbutton", font=("SimHei", 10))
        
        # 创建主框架
        self.main_frame = ttk.Frame(self.root, padding="10")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建顶部控制区
        self.control_frame = ttk.Frame(self.main_frame)
        self.control_frame.pack(fill=tk.X, pady=5)
        
        # 创建文件选择按钮
        self.file_button = ttk.Button(self.control_frame, text="打开图片", command=self.open_image)
        self.file_button.pack(side=tk.LEFT, padx=5)
        
        # 创建OCR识别按钮
        self.ocr_button = ttk.Button(self.control_frame, text="识别文本", command=self.perform_ocr, state=tk.DISABLED)
        self.ocr_button.pack(side=tk.LEFT, padx=5)
        
        # 创建保存日志按钮
        self.save_button = ttk.Button(self.control_frame, text="保存日志", command=self.save_log, state=tk.DISABLED)
        self.save_button.pack(side=tk.LEFT, padx=5)
        
        # 创建清除按钮
        self.clear_button = ttk.Button(self.control_frame, text="清除", command=self.clear_all)
        self.clear_button.pack(side=tk.LEFT, padx=5)
        
        # 创建语言选择下拉框
        ttk.Label(self.control_frame, text="识别语言:").pack(side=tk.LEFT, padx=5)
        self.language_var = tk.StringVar(value="chi_sim+eng")
        language_combo = ttk.Combobox(self.control_frame, textvariable=self.language_var, 
                                     values=["chi_sim+eng", "chi_sim", "eng", "jpn", "kor"], width=10)
        language_combo.pack(side=tk.LEFT, padx=5)
        
        # 创建置信度阈值滑块
        ttk.Label(self.control_frame, text="置信度阈值:").pack(side=tk.LEFT, padx=5)
        self.confidence_var = tk.DoubleVar(value=30)
        confidence_scale = ttk.Scale(self.control_frame, from_=0, to=100, variable=self.confidence_var,
                                   orient=tk.HORIZONTAL, length=100)
        confidence_scale.pack(side=tk.LEFT, padx=5)
        confidence_value = ttk.Label(self.control_frame, textvariable=tk.StringVar(value=f"{self.confidence_var.get():.0f}"))
        confidence_value.pack(side=tk.LEFT, padx=5)
        
        # 创建分割线
        ttk.Separator(self.main_frame).pack(fill=tk.X, pady=5)
        
        # 创建图像和结果显示区域
        self.display_frame = ttk.Frame(self.main_frame)
        self.display_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建图像显示区域
        self.image_frame = ttk.LabelFrame(self.display_frame, text="原图")
        self.image_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.image_canvas = tk.Canvas(self.image_frame, bg="white")
        self.image_canvas.pack(fill=tk.BOTH, expand=True)
        
        # 创建结果显示区域
        self.result_frame = ttk.LabelFrame(self.display_frame, text="识别结果")
        self.result_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 创建日志文本框
        self.log_text = tk.Text(self.result_frame, wrap=tk.WORD, font=("SimHei", 10))
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 创建滚动条
        scrollbar = ttk.Scrollbar(self.log_text, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=scrollbar.set)
        
        # 初始化变量
        self.original_image = None
        self.display_image = None
        self.photo_image = None
        self.ocr_results = []
        
        # 配置日志
        self.setup_logging()
        
        # 状态栏
        self.status_var = tk.StringVar(value="就绪")
        self.status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # 绑定窗口大小变化事件
        self.root.bind("<Configure>", self.on_window_resize)
        
    def setup_logging(self):
        """配置日志记录"""
        self.logger = logging.getLogger("OCRApp")
        self.logger.setLevel(logging.INFO)
        
        # 创建控制台处理器
        ch = logging.StreamHandler()
        ch.setLevel(logging.INFO)
        
        # 创建格式化器并添加到处理器
        formatter = logging.Formatter('%(asctime)s - %(message)s')
        ch.setFormatter(formatter)
        
        # 添加处理器到logger
        self.logger.addHandler(ch)
        
    def open_image(self):
        """打开图片文件"""
        file_path = filedialog.askopenfilename(
            title="选择图片文件",
            filetypes=[("图片文件", "*.png;*.jpg;*.jpeg;*.bmp;*.gif")]
        )
        
        if file_path:
            try:
                # 读取图片
                self.original_image = cv2.imread(file_path)
                if self.original_image is None:
                    messagebox.showerror("错误", "无法读取图片，请检查文件格式")
                    return
                
                # 转换为RGB格式
                self.original_image = cv2.cvtColor(self.original_image, cv2.COLOR_BGR2RGB)
                
                # 显示图片
                self.display_image = self.original_image.copy()
                self.update_image_display()
                
                # 启用OCR按钮
                self.ocr_button.config(state=tk.NORMAL)
                
                # 更新状态栏
                self.status_var.set(f"已加载图片: {os.path.basename(file_path)}")
                
                # 记录日志
                self.log_text.insert(tk.END, f"已加载图片: {os.path.basename(file_path)}\n")
                self.logger.info(f"已加载图片: {file_path}")
                
            except Exception as e:
                messagebox.showerror("错误", f"加载图片时出错: {str(e)}")
                self.status_var.set("加载图片失败")
    
    def update_image_display(self):
        """更新图像显示"""
        if self.display_image is not None:
            # 调整图像大小以适应画布
            canvas_width = self.image_canvas.winfo_width()
            canvas_height = self.image_canvas.winfo_height()
            
            if canvas_width <= 0:
                canvas_width = 400
            if canvas_height <= 0:
                canvas_height = 400
            
            # 计算调整后的图像尺寸
            img_height, img_width = self.display_image.shape[:2]
            scale = min(canvas_width/img_width, canvas_height/img_height)
            new_width = int(img_width * scale)
            new_height = int(img_height * scale)
            
            # 调整图像大小
            resized_image = cv2.resize(self.display_image, (new_width, new_height))
            
            # 转换为PIL图像
            pil_image = Image.fromarray(resized_image)
            
            # 转换为Tkinter可用的格式
            self.photo_image = ImageTk.PhotoImage(image=pil_image)
            
            # 显示图像
            self.image_canvas.delete("all")
            self.image_canvas.create_image(0, 0, anchor=tk.NW, image=self.photo_image)
    
    def perform_ocr(self):
        """执行OCR识别"""
        if self.original_image is None:
            messagebox.showwarning("警告", "请先打开一张图片")
            return
        
        try:
            # 清空之前的结果
            self.log_text.delete(1.0, tk.END)
            self.ocr_results = []
            
            # 更新状态栏
            self.status_var.set("正在识别文本...")
            self.root.update()
            
            # 转换为灰度图
            gray = cv2.cvtColor(self.original_image, cv2.COLOR_RGB2GRAY)
            
            # 文本区域检测
            boxes = pytesseract.image_to_boxes(gray, lang=self.language_var.get())
            
            # 绘制文本区域
            display_img = self.original_image.copy()
            h, w = display_img.shape[:2]
            
            # 解析OCR结果
            data = pytesseract.image_to_data(gray, lang=self.language_var.get(), output_type=pytesseract.Output.DICT)
            
            # 记录总文本区域数
            total_boxes = len(data['text'])
            detected_boxes = 0
            
            # 记录日志
            log_message = f"开始识别文本，语言: {self.language_var.get()}, 阈值: {self.confidence_var.get()}\n"
            self.log_text.insert(tk.END, log_message)
            self.logger.info(log_message)
            
            # 遍历每个识别结果
            for i in range(total_boxes):
                # 获取置信度
                conf = float(data['conf'][i])
                
                # 过滤低置信度结果
                if conf > self.confidence_var.get():
                    detected_boxes += 1
                    
                    # 获取文本和位置
                    text = data['text'][i]
                    x = data['left'][i]
                    y = data['top'][i]
                    w_box = data['width'][i]
                    h_box = data['height'][i]
                    
                    # 记录识别结果
                    result = f"位置: ({x}, {y}), 大小: ({w_box}, {h_box}), 置信度: {conf:.2f}, 文本: {text}"
                    self.ocr_results.append(result)
                    
                    # 绘制边界框和文本
                    cv2.rectangle(display_img, (x, y), (x + w_box, y + h_box), (0, 255, 0), 2)
                    cv2.putText(display_img, text, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                    
                    # 记录到日志
                    self.log_text.insert(tk.END, result + "\n")
            
            # 更新显示图像
            self.display_image = display_img
            self.update_image_display()
            
            # 更新状态栏
            self.status_var.set(f"识别完成，共检测到 {detected_boxes} 个文本区域，总区域: {total_boxes}")
            
            # 启用保存按钮
            self.save_button.config(state=tk.NORMAL)
            
        except Exception as e:
            messagebox.showerror("错误", f"OCR识别时出错: {str(e)}")
            self.status_var.set("OCR识别失败")
            self.logger.error(f"OCR识别失败: {str(e)}")
    
    def save_log(self):
        """保存识别结果到日志文件"""
        if not self.ocr_results:
            messagebox.showwarning("警告", "没有识别结果可保存")
            return
        
        try:
            # 创建保存目录
            save_dir = os.path.join(os.getcwd(), "ocr_logs")
            os.makedirs(save_dir, exist_ok=True)
            
            # 生成文件名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_path = os.path.join(save_dir, f"ocr_result_{timestamp}.txt")
            
            # 保存日志
            with open(file_path, "w", encoding="utf-8") as f:
                f.write("OCR识别结果\n")
                f.write(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"语言: {self.language_var.get()}\n")
                f.write(f"置信度阈值: {self.confidence_var.get()}\n")
                f.write("-" * 50 + "\n")
                
                for result in self.ocr_results:
                    f.write(result + "\n")
            
            # 更新状态栏
            self.status_var.set(f"日志已保存到: {file_path}")
            
            # 显示提示
            messagebox.showinfo("成功", f"日志已保存到:\n{file_path}")
            
        except Exception as e:
            messagebox.showerror("错误", f"保存日志时出错: {str(e)}")
            self.status_var.set("保存日志失败")
    
    def clear_all(self):
        """清除所有内容"""
        self.original_image = None
        self.display_image = None
        self.photo_image = None
        self.image_canvas.delete("all")
        self.log_text.delete(1.0, tk.END)
        self.ocr_results = []
        self.ocr_button.config(state=tk.DISABLED)
        self.save_button.config(state=tk.DISABLED)
        self.status_var.set("就绪")
    
    def on_window_resize(self, event):
        """窗口大小改变时调整图像显示"""
        if event.widget == self.root:
            self.update_image_display()

if __name__ == "__main__":
    # 确保中文显示正常
    try:
        import matplotlib
        matplotlib.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
    except:
        pass
    
    root = tk.Tk()
    app = OCRApp(root)
    root.mainloop()    