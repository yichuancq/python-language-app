import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import cv2
import numpy as np
from PIL import Image, ImageTk, ImageEnhance
import os
import threading
from queue import Queue

class WatermarkRemover:
    def __init__(self, root):
        self.root = root
        self.root.title("图片水印去除工具")
        self.root.geometry("1000x700")
        self.root.resizable(True, True)
        
        # 设置中文字体
        self.style = ttk.Style()
        self.style.configure(".", font=("SimHei", 10))
        
        # 初始化变量
        self.original_img = None
        self.processed_img = None
        self.display_img = None
        self.file_path = None
        self.scale_factor = 1.0
        self.watermark_area = None
        
        # 鼠标选择区域相关变量
        self.selecting = False
        self.start_x = None
        self.start_y = None
        self.rect_id = None
        
        # 线程和队列相关
        self.thread = None
        self.queue = Queue()
        self.is_loading = False
        
        # 创建界面
        self.create_widgets()
        
    def create_widgets(self):
        # 创建顶部菜单
        menubar = tk.Menu(self.root)
        filemenu = tk.Menu(menubar, tearoff=0)
        filemenu.add_command(label="打开", command=self.open_image, accelerator="Ctrl+O")
        filemenu.add_command(label="保存", command=self.save_image, accelerator="Ctrl+S")
        filemenu.add_separator()
        filemenu.add_command(label="退出", command=self.root.quit, accelerator="Ctrl+Q")
        menubar.add_cascade(label="文件", menu=filemenu)
        
        helpmenu = tk.Menu(menubar, tearoff=0)
        helpmenu.add_command(label="使用说明", command=self.show_help)
        helpmenu.add_separator()
        helpmenu.add_command(label="关于", command=self.show_about)
        menubar.add_cascade(label="帮助", menu=helpmenu)
        
        self.root.config(menu=menubar)
        
        # 创建快捷键
        self.root.bind("<Control-o>", lambda event: self.open_image())
        self.root.bind("<Control-s>", lambda event: self.save_image())
        self.root.bind("<Control-q>", lambda event: self.root.quit())
        
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建左侧控制面板
        control_frame = ttk.LabelFrame(main_frame, text="控制面板", padding="10")
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        
        # 文件操作按钮
        self.open_button = ttk.Button(control_frame, text="打开图片", command=self.open_image)
        self.open_button.pack(fill=tk.X, pady=5)
        ttk.Button(control_frame, text="保存处理后图片", command=self.save_image).pack(fill=tk.X, pady=5)
        
        # 处理区域选择
        area_frame = ttk.LabelFrame(control_frame, text="水印区域选择", padding="10")
        area_frame.pack(fill=tk.X, pady=10)
        
        # 鼠标选择按钮
        self.select_mode_var = tk.BooleanVar(value=False)
        self.select_button = ttk.Checkbutton(area_frame, text="鼠标选择区域", variable=self.select_mode_var,
                      command=self.toggle_select_mode)
        self.select_button.pack(anchor=tk.W, pady=5)
        self.select_button.config(state=tk.DISABLED)  # 初始禁用选择按钮
        
        # 处理方法选择
        method_frame = ttk.LabelFrame(control_frame, text="处理方法", padding="10")
        method_frame.pack(fill=tk.X, pady=10)
        
        self.process_method = tk.StringVar(value="inpaint")
        ttk.Radiobutton(method_frame, text="图像修复", variable=self.process_method, value="inpaint").pack(anchor=tk.W)
        ttk.Radiobutton(method_frame, text="均值填充", variable=self.process_method, value="average").pack(anchor=tk.W)
        ttk.Radiobutton(method_frame, text="模糊处理", variable=self.process_method, value="blur").pack(anchor=tk.W)
        ttk.Radiobutton(method_frame, text="文字轮廓检测", variable=self.process_method, value="text_contour").pack(anchor=tk.W)
        
        # 处理参数
        param_frame = ttk.LabelFrame(control_frame, text="处理参数", padding="10")
        param_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(param_frame, text="处理强度:").pack(anchor=tk.W)
        self.strength_scale = ttk.Scale(param_frame, from_=0, to=100, orient=tk.HORIZONTAL, length=200, value=50)
        self.strength_scale.pack(fill=tk.X, pady=5)
        self.strength_value = tk.StringVar(value=str(int(self.strength_scale.get())))
        ttk.Label(param_frame, textvariable=self.strength_value).pack(anchor=tk.E)
        self.strength_scale.bind("<Motion>", lambda event: self.strength_value.set(str(int(self.strength_scale.get()))))
        
        # 文字检测参数
        text_frame = ttk.LabelFrame(control_frame, text="文字检测参数", padding="10")
        text_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(text_frame, text="文字敏感度:").pack(anchor=tk.W)
        self.text_sensitivity = ttk.Scale(text_frame, from_=1, to=10, orient=tk.HORIZONTAL, length=200, value=5)
        self.text_sensitivity.pack(fill=tk.X, pady=5)
        self.text_sensitivity_value = tk.StringVar(value=str(int(self.text_sensitivity.get())))
        ttk.Label(text_frame, textvariable=self.text_sensitivity_value).pack(anchor=tk.E)
        self.text_sensitivity.bind("<Motion>", lambda event: self.text_sensitivity_value.set(str(int(self.text_sensitivity.get()))))
        
        # 处理按钮
        self.process_button = ttk.Button(control_frame, text="处理图片", command=self.process_image)
        self.process_button.pack(fill=tk.X, pady=20)
        self.process_button.config(state=tk.DISABLED)  # 初始禁用处理按钮
        
        # 创建右侧显示区域
        display_frame = ttk.Frame(main_frame)
        display_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # 创建原图和处理后图像的标签
        view_frame = ttk.Frame(display_frame)
        view_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(view_frame, text="原图").grid(row=0, column=0, padx=5, pady=5)
        ttk.Label(view_frame, text="处理后").grid(row=0, column=1, padx=5, pady=5)
        
        self.original_frame = ttk.LabelFrame(view_frame, text="原图", padding="5")
        self.original_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        
        self.processed_frame = ttk.LabelFrame(view_frame, text="处理后", padding="5")
        self.processed_frame.grid(row=1, column=1, sticky="nsew", padx=5, pady=5)
        
        view_frame.grid_columnconfigure(0, weight=1)
        view_frame.grid_columnconfigure(1, weight=1)
        view_frame.grid_rowconfigure(1, weight=1)
        
        # 创建滚动条
        self.original_canvas = tk.Canvas(self.original_frame, bg="white")
        self.original_scrollbar_y = ttk.Scrollbar(self.original_frame, orient="vertical", command=self.original_canvas.yview)
        self.original_scrollbar_x = ttk.Scrollbar(self.original_frame, orient="horizontal", command=self.original_canvas.xview)
        self.original_canvas.configure(yscrollcommand=self.original_scrollbar_y.set, xscrollcommand=self.original_scrollbar_x.set)
        
        self.processed_canvas = tk.Canvas(self.processed_frame, bg="white")
        self.processed_scrollbar_y = ttk.Scrollbar(self.processed_frame, orient="vertical", command=self.processed_canvas.yview)
        self.processed_scrollbar_x = ttk.Scrollbar(self.processed_frame, orient="horizontal", command=self.processed_canvas.xview)
        self.processed_canvas.configure(yscrollcommand=self.processed_scrollbar_y.set, xscrollcommand=self.processed_scrollbar_x.set)
        
        # 放置滚动条和画布
        self.original_scrollbar_y.pack(side="right", fill="y")
        self.original_scrollbar_x.pack(side="bottom", fill="x")
        self.original_canvas.pack(side="left", fill="both", expand=True)
        
        self.processed_scrollbar_y.pack(side="right", fill="y")
        self.processed_scrollbar_x.pack(side="bottom", fill="x")
        self.processed_canvas.pack(side="left", fill="both", expand=True)
        
        # 绑定鼠标事件
        self.original_canvas.bind("<Button-1>", self.on_canvas_click)
        self.original_canvas.bind("<B1-Motion>", self.on_canvas_drag)
        self.original_canvas.bind("<ButtonRelease-1>", self.on_canvas_release)
        
        # 绑定鼠标右键保存
        self.processed_canvas.bind("<Button-3>", self.show_save_menu)
        
        # 绑定鼠标滚轮事件
        self.original_canvas.bind_all("<MouseWheel>", lambda event: self._on_mousewheel(event, self.original_canvas))
        self.processed_canvas.bind_all("<MouseWheel>", lambda event: self._on_mousewheel(event, self.processed_canvas))
        
        # 创建状态栏
        self.status_var = tk.StringVar(value="就绪")
        self.status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # 创建右键菜单
        self.save_menu = tk.Menu(self.root, tearoff=0)
        self.save_menu.add_command(label="保存图片", command=self.save_image)
        
        # 开始队列处理
        self.root.after(100, self.process_queue)
        
    def _on_mousewheel(self, event, canvas):
        """处理鼠标滚轮事件"""
        if event.delta > 0:
            canvas.yview_scroll(-1, "units")
        else:
            canvas.yview_scroll(1, "units")
    
    def open_image(self, event=None):
        """打开图片文件"""
        if self.is_loading:
            return
            
        file_path = filedialog.askopenfilename(
            title="选择图片",
            filetypes=[("图片文件", "*.png;*.jpg;*.jpeg;*.bmp;*.webp")]
        )
        
        if file_path:
            self.file_path = file_path
            self.is_loading = True
            self.open_button.config(state=tk.DISABLED)
            self.status_var.set(f"正在加载图片: {os.path.basename(file_path)}")
            
            # 创建加载进度条
            self.progress_window = tk.Toplevel(self.root)
            self.progress_window.title("加载中")
            self.progress_window.geometry("300x100")
            self.progress_window.transient(self.root)
            self.progress_window.grab_set()
            self.progress_window.resizable(False, False)
            
            ttk.Label(self.progress_window, text="正在加载图片，请稍候...").pack(pady=10)
            
            self.progress_bar = ttk.Progressbar(self.progress_window, mode="indeterminate", length=250)
            self.progress_bar.pack(pady=10)
            self.progress_bar.start()
            
            # 在新线程中加载图片
            self.thread = threading.Thread(target=self.load_image_thread, args=(file_path,))
            self.thread.daemon = True
            self.thread.start()
    
    def load_image_thread(self, file_path):
        """在线程中加载图片"""
        try:
            # 检查文件是否存在
            if not os.path.exists(file_path):
                self.queue.put(("error", f"文件不存在:\n{file_path}"))
                return
                
            # 检查文件是否可读
            if not os.access(file_path, os.R_OK):
                self.queue.put(("error", f"文件不可读:\n{file_path}\n请确保文件未被其他程序占用。"))
                return
                
            # 尝试读取图片
            img = cv2.imread(file_path)
            
            # 检查图片是否成功加载
            if img is None:
                # 尝试使用PIL读取图片，获取更多信息
                try:
                    pil_img = Image.open(file_path)
                    pil_img.verify()  # 验证图片完整性
                    self.queue.put(("error", f"无法加载图片:\n{file_path}\n图片格式可能不被OpenCV支持。"))
                except Exception as e:
                    self.queue.put(("error", f"无法加载图片:\n{file_path}\n图片可能已损坏或格式不支持。\n错误详情: {str(e)}"))
                return
                
            # 调整图片大小以优化性能
            max_size = 2000  # 最大尺寸
            h, w = img.shape[:2]
            if max(w, h) > max_size:
                scale = max_size / max(w, h)
                img = cv2.resize(img, (int(w * scale), int(h * scale)))
            
            self.queue.put(("success", img))
            
        except Exception as e:
            self.queue.put(("error", f"加载图片时出错:\n{str(e)}"))
    
    def process_queue(self):
        """处理队列中的消息"""
        while not self.queue.empty():
            try:
                msg_type, msg_data = self.queue.get()
                
                if msg_type == "success":
                    self.original_img = msg_data
                    self.processed_img = self.original_img.copy()  # 处理后的图像初始化为原图
                    self.display_img = self.original_img.copy()    # 显示的图像初始化为原图
                    self.update_display()
                    self.status_var.set(f"已加载图片: {os.path.basename(self.file_path)}")
                    
                    # 启用选择和处理按钮
                    self.select_button.config(state=tk.NORMAL)
                    self.process_button.config(state=tk.NORMAL)
                elif msg_type == "error":
                    messagebox.showerror("错误", msg_data)
                    self.status_var.set(f"加载失败: {os.path.basename(self.file_path)}")
                
                # 关闭进度窗口
                if hasattr(self, 'progress_window') and self.progress_window:
                    self.progress_window.destroy()
                    self.progress_window = None
                
                self.is_loading = False
                self.open_button.config(state=tk.NORMAL)
                
            except Exception as e:
                print(f"处理队列消息时出错: {str(e)}")
        
        self.root.after(100, self.process_queue)
    
    def toggle_select_mode(self):
        """切换鼠标选择模式"""
        if self.original_img is None:
            messagebox.showwarning("警告", "请先打开图片再选择水印区域")
            self.select_mode_var.set(False)
            return
            
        if self.select_mode_var.get():
            self.status_var.set("鼠标选择模式: 请在原图上拖动选择水印区域")
        else:
            self.status_var.set("就绪")
            # 清除选择框
            if self.rect_id:
                self.original_canvas.delete(self.rect_id)
                self.rect_id = None
    
    def on_canvas_click(self, event):
        """处理画布点击事件"""
        if not self.select_mode_var.get() or self.original_img is None:
            return
            
        self.selecting = True
        self.start_x = event.x
        self.start_y = event.y
        
        # 清除之前的选择框
        if self.rect_id:
            self.original_canvas.delete(self.rect_id)
            self.rect_id = None
            
        # 创建新的选择框
        self.rect_id = self.original_canvas.create_rectangle(
            self.start_x, self.start_y, self.start_x, self.start_y,
            outline="red", width=2
        )
    
    def on_canvas_drag(self, event):
        """处理画布拖动事件"""
        if not self.selecting or self.rect_id is None:
            return
            
        # 更新选择框
        self.original_canvas.coords(
            self.rect_id, 
            self.start_x, self.start_y,
            event.x, event.y
        )
    
    def on_canvas_release(self, event):
        """处理画布释放事件"""
        if not self.selecting or self.rect_id is None:
            return
            
        self.selecting = False
        
        # 获取选择区域的坐标
        x1, y1, x2, y2 = self.original_canvas.coords(self.rect_id)
        
        # 确保x1 < x2, y1 < y2
        x1, x2 = min(x1, x2), max(x1, x2)
        y1, y2 = min(y1, y2), max(y1, y2)
        
        # 转换为原始图像坐标
        original_x1 = int(x1 / self.scale_factor)
        original_y1 = int(y1 / self.scale_factor)
        original_x2 = int(x2 / self.scale_factor)
        original_y2 = int(y2 / self.scale_factor)
        
        # 存储水印区域
        self.watermark_area = (original_x1, original_y1, original_x2, original_y2)
        
        # 更新显示
        self.update_watermark_preview()
        
        self.status_var.set(f"已选择区域: ({original_x1}, {original_y1}) - ({original_x2}, {original_y2})")
    
    def update_watermark_preview(self, event=None):
        """更新水印预览区域"""
        if self.original_img is None or self.watermark_area is None:
            return
            
        # 复制原图
        preview_img = self.original_img.copy()
        
        # 获取用户选择的区域
        x1, y1, x2, y2 = self.watermark_area
        
        # 在预览图上绘制水印区域
        cv2.rectangle(preview_img, (x1, y1), (x2, y2), (0, 255, 0), 2)
        
        # 更新显示
        self.display_img = preview_img
        self.update_display()
    
    def process_image(self):
        """处理图片，去除水印"""
        if self.original_img is None or self.watermark_area is None:
            messagebox.showwarning("警告", "请先打开图片并选择水印区域")
            return
            
        # 获取水印区域
        x1, y1, x2, y2 = self.watermark_area
        
        # 确保区域有效
        if x1 >= x2 or y1 >= y2:
            messagebox.showwarning("警告", "请选择有效的水印区域")
            return
            
        # 复制原图进行处理
        processed = self.original_img.copy()
        
        # 获取处理方法和强度
        method = self.process_method.get()
        strength = int(self.strength_scale.get())
        text_sensitivity = int(self.text_sensitivity.get())
        
        # 根据选择的方法处理水印区域
        if method == "inpaint":
            # 创建掩码
            mask = np.zeros(processed.shape[:2], dtype=np.uint8)
            mask[y1:y2, x1:x2] = 255
            
            # 使用图像修复方法
            processed = cv2.inpaint(processed, mask, strength, cv2.INPAINT_TELEA)
            
        elif method == "average":
            # 计算水印区域周围的平均颜色
            border_size = min(y2 - y1, x2 - x1) // 3
            if border_size < 1:
                border_size = 1
                
            # 获取周围区域
            if y1 - border_size >= 0 and x1 - border_size >= 0:
                surrounding = processed[y1-border_size:y2+border_size, x1-border_size:x2+border_size]
                # 计算平均颜色
                avg_color = np.mean(surrounding, axis=(0, 1))
                # 填充水印区域
                processed[y1:y2, x1:x2] = avg_color
        
        elif method == "blur":
            # 使用增强的模糊处理
            if strength <= 10:
                # 低强度使用高斯模糊
                kernel_size = (max(1, strength//2)*2+1, max(1, strength//2)*2+1)
                processed[y1:y2, x1:x2] = cv2.GaussianBlur(processed[y1:y2, x1:x2], kernel_size, 0)
            else:
                # 高强度使用多轮模糊和像素混合
                roi = processed[y1:y2, x1:x2].copy()
                
                # 计算迭代次数
                iterations = min(5, max(1, strength // 20))
                
                # 多轮模糊
                for i in range(iterations):
                    # 每次迭代增加模糊强度
                    kernel_size = (min(15, (i+1)*3 + (strength % 20)//4)*2+1, 
                                  min(15, (i+1)*3 + (strength % 20)//4)*2+1)
                    roi = cv2.GaussianBlur(roi, kernel_size, 0)
                
                # 当强度非常高时，添加像素混合
                if strength >= 80:
                    # 创建噪点
                    noise = np.random.randint(0, 50, roi.shape, dtype=np.uint8)
                    # 应用噪点
                    roi = cv2.addWeighted(roi, 0.8, noise, 0.2, 0)
                
                processed[y1:y2, x1:x2] = roi
                
        elif method == "text_contour":
            # 文字轮廓检测与修复
            roi = processed[y1:y2, x1:x2].copy()
            
            # 转换为灰度图
            gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
            
            # 自适应阈值处理
            thresh = cv2.adaptiveThreshold(
                gray, 255, 
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                cv2.THRESH_BINARY_INV,
                blockSize=11 + (text_sensitivity-5)*2,  # 根据敏感度调整块大小
                C=2 + text_sensitivity//2  # 根据敏感度调整常数
            )
            
            # 形态学操作：闭运算连接文字区域
            kernel_size = 3 + (text_sensitivity-5)//2
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (kernel_size, kernel_size))
            closed = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel, iterations=2)
            
            # 寻找轮廓
            contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # 创建掩码
            mask = np.zeros_like(thresh)
            
            # 过滤小轮廓并绘制到掩码上
            min_area = 50 * (text_sensitivity / 5)
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > min_area:
                    cv2.drawContours(mask, [contour], -1, 255, -1)
            
            # 膨胀掩码，确保覆盖所有文字区域
            mask = cv2.dilate(mask, kernel, iterations=1)
            
            # 计算每个轮廓区域的背景色
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > min_area:
                    # 创建轮廓的掩码
                    contour_mask = np.zeros_like(mask)
                    cv2.drawContours(contour_mask, [contour], -1, 255, -1)
                    
                    # 计算轮廓周围的背景色
                    background = roi.copy()
                    background[contour_mask > 0] = 0  # 清空轮廓内的区域
                    
                    # 计算背景色的平均颜色
                    non_zero_pixels = background[np.nonzero(background)]
                    if len(non_zero_pixels) > 0:
                        avg_color = np.mean(non_zero_pixels.reshape(-1, 3), axis=0)
                        
                        # 使用背景色填充轮廓区域
                        roi[contour_mask > 0] = avg_color
            
            # 可选：使用图像修复进一步处理
            if strength > 50:
                roi = cv2.inpaint(roi, mask, strength//10, cv2.INPAINT_TELEA)
            
            # 将处理后的区域放回原图
            processed[y1:y2, x1:x2] = roi
        
        # 更新处理后的图像
        self.processed_img = processed
        self.update_display()
        self.status_var.set("图片处理完成")
    
    def update_display(self):
        """更新显示区域"""
        if self.original_img is None:
            return
            
        # 计算适合显示的缩放比例
        original_frame_width = self.original_frame.winfo_width() - 20
        original_frame_height = self.original_frame.winfo_height() - 20
        
        if original_frame_width <= 0 or original_frame_height <= 0:
            return
            
        h, w = self.original_img.shape[:2]
        
        # 计算缩放比例
        scale_w = original_frame_width / w
        scale_h = original_frame_height / h
        self.scale_factor = min(scale_w, scale_h, 1.0)  # 确保不放大
        
        # 调整图像大小
        original_display = cv2.resize(self.original_img, (int(w * self.scale_factor), int(h * self.scale_factor)))
        processed_display = cv2.resize(self.processed_img, (int(w * self.scale_factor), int(h * self.scale_factor)))
        
        # 如果有预览图，也调整大小
        if self.display_img is not None:
            display_img = cv2.resize(self.display_img, (int(w * self.scale_factor), int(h * self.scale_factor)))
            # 转换为RGB并显示
            display_img_rgb = cv2.cvtColor(display_img, cv2.COLOR_BGR2RGB)
            display_img_pil = Image.fromarray(display_img_rgb)
            display_img_tk = ImageTk.PhotoImage(image=display_img_pil)
            
            # 更新原图显示
            self.original_canvas.delete("all")
            self.original_canvas.create_image(0, 0, anchor=tk.NW, image=display_img_tk)
            self.original_canvas.image = display_img_tk
            self.original_canvas.config(scrollregion=self.original_canvas.bbox("all"))
        else:
            # 如果没有预览图，直接显示原图
            original_rgb = cv2.cvtColor(original_display, cv2.COLOR_BGR2RGB)
            original_pil = Image.fromarray(original_rgb)
            original_tk = ImageTk.PhotoImage(image=original_pil)
            
            self.original_canvas.delete("all")
            self.original_canvas.create_image(0, 0, anchor=tk.NW, image=original_tk)
            self.original_canvas.image = original_tk
            self.original_canvas.config(scrollregion=self.original_canvas.bbox("all"))
        
        # 转换处理后的图像为RGB
        processed_rgb = cv2.cvtColor(processed_display, cv2.COLOR_BGR2RGB)
        processed_pil = Image.fromarray(processed_rgb)
        processed_tk = ImageTk.PhotoImage(image=processed_pil)
        
        # 更新处理后图像显示
        self.processed_canvas.delete("all")
        self.processed_canvas.create_image(0, 0, anchor=tk.NW, image=processed_tk)
        self.processed_canvas.image = processed_tk
        self.processed_canvas.config(scrollregion=self.processed_canvas.bbox("all"))
    
    def show_save_menu(self, event):
        """显示右键菜单"""
        if self.processed_img is not None:
            self.save_menu.post(event.x_root, event.y_root)
    
    def save_image(self, event=None):
        """保存处理后的图片"""
        if self.processed_img is None:
            messagebox.showwarning("警告", "没有处理后的图片可保存")
            return
            
        # 获取保存路径
        if self.file_path:
            default_dir = os.path.dirname(self.file_path)
            default_name = os.path.splitext(os.path.basename(self.file_path))[0] + "_removed"
            default_ext = os.path.splitext(self.file_path)[1]
        else:
            default_dir = ""
            default_name = "removed_watermark"
            default_ext = ".png"
            
        save_path = filedialog.asksaveasfilename(
            title="保存图片",
            initialdir=default_dir,
            initialfile=default_name,
            defaultextension=default_ext,
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg;*.jpeg"), ("BMP", "*.bmp"), ("WebP", "*.webp")]
        )
        
        if save_path:
            try:
                # 保存图片
                cv2.imwrite(save_path, self.processed_img)
                self.status_var.set(f"图片已保存至: {save_path}")
                messagebox.showinfo("成功", f"图片已成功保存至:\n{save_path}")
            except Exception as e:
                self.status_var.set(f"保存失败: {str(e)}")
                messagebox.showerror("错误", f"保存图片时出错:\n{str(e)}")
    
    def show_help(self):
        """显示帮助信息"""
        help_text = """图片水印去除工具使用说明：

1. 打开图片：点击"打开图片"按钮或使用快捷键Ctrl+O选择要处理的图片
2. 选择水印区域：
   - 勾选"鼠标选择区域"，在原图上拖动鼠标选择自定义区域
3. 选择处理方法：
   - 图像修复：使用图像修复算法填充水印区域
   - 均值填充：使用水印区域周围的颜色平均值填充
   - 模糊处理：对水印区域进行模糊处理（强度范围0-100）
   - 文字轮廓检测：检测文字轮廓并用背景色填充
4. 调整处理强度：根据水印的复杂程度调整处理强度
5. 调整文字敏感度：仅用于"文字轮廓检测"方法，控制文字检测的敏感度
6. 处理图片：点击"处理图片"按钮开始去除水印
7. 保存图片：
   - 点击"保存处理后图片"按钮
   - 或在处理后的图片上右键点击选择"保存图片"
   - 或使用快捷键Ctrl+S

文字轮廓检测提示：
- 文字敏感度较低值(1-3)：适合检测大而粗的文字
- 文字敏感度中等值(4-6)：适合检测普通大小和粗细的文字
- 文字敏感度较高值(7-10)：适合检测小而细的文字

快捷键：
- Ctrl+O：打开图片
- Ctrl+S：保存图片
- Ctrl+Q：退出程序
"""
        messagebox.showinfo("使用说明", help_text)
    
    def show_about(self):
        """显示关于信息"""
        about_text = """图片水印去除工具 v1.0
        
这是一个简单的图片水印去除工具，
支持多种水印去除方法和自定义区域选择。

支持的图片格式：PNG, JPG, BMP, WebP

© 2025 图片处理工具开发组
"""
        messagebox.showinfo("关于", about_text)

def main():
    root = tk.Tk()
    app = WatermarkRemover(root)
    
    # 窗口大小变化时更新显示
    root.bind("<Configure>", lambda event: app.update_display() if event.widget == root else None)
    
    root.mainloop()

if __name__ == "__main__":
    main()    