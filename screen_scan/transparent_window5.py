import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import pyautogui
from PIL import Image, ImageDraw, ImageGrab
import threading
import time
import os
import logging
import pytesseract
import cv2
import numpy as np
from datetime import datetime
# C:\Program Files\Tesseract-OCR
# 配置Tesseract OCR路径（根据你的安装位置修改）
# pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

class ScreenSelector:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("屏幕区域选择器")
        self.root.geometry("400x300")
        self.root.resizable(False, False)
        
        # 设置中文字体支持
        self.style = ttk.Style()
        self.style.configure("TLabel", font=("SimHei", 10))
        self.style.configure("TButton", font=("SimHei", 10))
        self.style.configure("TScale", font=("SimHei", 10))
        
        # 透明度值(0-100)
        self.transparency = tk.IntVar(value=50)
        
        # 创建UI元素
        self.create_widgets()
        
        # 区域选择相关变量
        self.selection_start = None
        self.selection_end = None
        self.overlay = None
        self.selection_window = None
        self.control_panel = None
        
        # 窗口拖动相关变量
        self.dragging = False
        self.offset_x = 0
        self.offset_y = 0
        
        # 窗口固定相关变量
        self.pinned = False
        
        # 窗口置顶相关变量
        self.always_on_top = True
        self.target_window = None
        self.target_hwnd = None
        self.tracking_thread = None
        self.stop_tracking = threading.Event()
        
        # OCR相关变量
        self.ocr_result = None
        self.image_with_boxes = None
        
        # 初始化日志
        self.init_logging()
        
        # 创建下载目录
        self.download_dir = "download"
        os.makedirs(self.download_dir, exist_ok=True)

    def init_logging(self):
        """初始化日志配置"""
        logging.basicConfig(
            filename='ocr_records.log',
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
        self.logger.info("程序启动")

    def create_widgets(self):
        # 主框架
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(main_frame, text="屏幕区域选择器", font=("SimHei", 16, "bold"))
        title_label.pack(pady=10)
        
        # 透明度控制
        transparency_frame = ttk.Frame(main_frame)
        transparency_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(transparency_frame, text="透明度 (0-100):").pack(side=tk.LEFT, padx=5)
        
        transparency_scale = ttk.Scale(
            transparency_frame,
            from_=0,
            to=100,
            variable=self.transparency,
            orient=tk.HORIZONTAL,
            length=200
        )
        transparency_scale.pack(side=tk.LEFT, padx=5)
        
        transparency_value = ttk.Label(transparency_frame, textvariable=self.transparency)
        transparency_value.pack(side=tk.LEFT, padx=5)
        
        # 目标窗口选择
        window_frame = ttk.Frame(main_frame)
        window_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(window_frame, text="目标窗口:").pack(side=tk.LEFT, padx=5)
        
        self.target_window_var = tk.StringVar(value="咸鱼")
        target_options = ["咸鱼", "Chrome", "Edge", "Firefox", "自定义"]
        target_combo = ttk.Combobox(window_frame, textvariable=self.target_window_var, values=target_options, width=15)
        target_combo.pack(side=tk.LEFT, padx=5)
        
        self.custom_window_entry = ttk.Entry(window_frame, width=15)
        self.custom_window_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        self.custom_window_entry.insert(0, "输入窗口标题")
        
        # OCR语言选择
        ocr_frame = ttk.Frame(main_frame)
        ocr_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(ocr_frame, text="OCR语言:").pack(side=tk.LEFT, padx=5)
        
        self.ocr_lang = tk.StringVar(value="chi_sim")
        lang_options = [("中文简体", "chi_sim"), ("英文", "eng"), ("中英文混合", "chi_sim+eng")]
        
        for text, value in lang_options:
            ttk.Radiobutton(ocr_frame, text=text, variable=self.ocr_lang, value=value).pack(side=tk.LEFT, padx=5)
        
        # 选择区域按钮
        select_button = ttk.Button(
            main_frame,
            text="选择屏幕区域",
            command=self.start_selection
        )
        select_button.pack(pady=20, fill=tk.X)
        
        # 状态栏
        status_frame = ttk.Frame(self.root)
        status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.status_var = tk.StringVar(value="就绪")
        status_label = ttk.Label(status_frame, textvariable=self.status_var)
        status_label.pack(side=tk.LEFT, padx=10, pady=5)

    def start_selection(self):
        """开始选择屏幕区域"""
        target_window = self.target_window_var.get()
        if target_window == "自定义":
            self.target_window = self.custom_window_entry.get()
        else:
            self.target_window = target_window
            
        self.status_var.set(f"请在屏幕上拖动鼠标选择区域，将跟踪 '{self.target_window}' 窗口")
        self.root.iconify()  # 最小化主窗口
        
        # 等待主窗口最小化
        time.sleep(0.5)
        
        # 创建全屏覆盖窗口
        self.create_overlay()
        
        # 绑定鼠标事件
        self.overlay.bind("<Button-1>", self.on_selection_start)
        self.overlay.bind("<B1-Motion>", self.on_selection_drag)
        self.overlay.bind("<ButtonRelease-1>", self.on_selection_end)

    def create_overlay(self):
        """创建全屏覆盖窗口"""
        self.overlay = tk.Toplevel(self.root)
        self.overlay.attributes('-fullscreen', True)
        self.overlay.attributes('-alpha', 0.3)  # 半透明
        self.overlay.configure(bg='black')
        self.overlay.overrideredirect(True)  # 无边框
        
        # 创建画布用于绘制选择区域
        self.canvas = tk.Canvas(self.overlay, bg='black', highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # 绑定退出键
        self.overlay.bind("<Escape>", lambda e: self.cancel_selection())

    def on_selection_start(self, event):
        """处理选择开始事件"""
        self.selection_start = (event.x, event.y)
        self.selection_rect = self.canvas.create_rectangle(
            event.x, event.y, event.x, event.y, outline='red', width=2
        )

    def on_selection_drag(self, event):
        """处理选择拖动事件"""
        if self.selection_start:
            x1, y1 = self.selection_start
            x2, y2 = event.x, event.y
            
            # 更新选择矩形
            self.canvas.coords(self.selection_rect, x1, y1, x2, y2)

    def on_selection_end(self, event):
        """处理选择结束事件"""
        self.selection_end = (event.x, event.y)
        
        # 计算选择区域
        x1, y1 = self.selection_start
        x2, y2 = self.selection_end
        
        # 确保坐标正确
        x_start, x_end = min(x1, x2), max(x1, x2)
        y_start, y_end = min(y1, y2), max(y1, y2)
        
        # 关闭覆盖窗口
        self.overlay.destroy()
        
        # 恢复主窗口
        self.root.deiconify()
        
        # 创建半透明窗口
        if x_end - x_start > 10 and y_end - y_start > 10:  # 确保区域足够大
            self.create_transparent_window(x_start, y_start, x_end, y_end)
        else:
            messagebox.showwarning("警告", "选择的区域太小，请重新选择")
            self.status_var.set("就绪")

    def cancel_selection(self):
        """取消选择"""
        if self.overlay:
            self.overlay.destroy()
        self.root.deiconify()
        self.status_var.set("选择已取消")

    def create_transparent_window(self, x1, y1, x2, y2):
        """创建半透明窗口"""
        width = x2 - x1
        height = y2 - y1
        
        # 创建半透明窗口
        self.selection_window = tk.Toplevel(self.root)
        self.selection_window.geometry(f"{width}x{height}+{x1}+{y1}")
        self.selection_window.overrideredirect(True)  # 无边框
        
        # 设置透明度 (0.0 完全透明, 1.0 完全不透明)
        transparency_value = self.transparency.get() / 100.0
        self.selection_window.attributes('-alpha', transparency_value)
        
        # 创建绿色边框
        frame = ttk.Frame(self.selection_window, borderwidth=2, relief="solid")
        frame.configure(style="Green.TFrame")
        frame.pack(fill=tk.BOTH, expand=True)
        
        # 配置绿色边框样式
        self.style.configure("Green.TFrame", bordercolor="green", background="")
        
        # 绑定窗口拖动事件
        frame.bind("<Button-1>", self.on_drag_start)
        frame.bind("<B1-Motion>", self.on_drag_motion)
        frame.bind("<ButtonRelease-1>", self.on_drag_end)
        
        # 创建操作按钮工具栏
        self.create_control_panel(x1, y1, width, height)
        
        # 绑定窗口移动事件，用于更新工具栏位置
        self.selection_window.bind("<Configure>", self.on_window_configure)
        
        # 开始跟踪目标窗口
        self.find_target_window()
        self.start_tracking()
        
        self.status_var.set(f"半透明窗口已创建，跟踪 '{self.target_window}' 窗口")

    def create_control_panel(self, x, y, win_width, win_height):
        """创建操作按钮工具栏"""
        # 工具栏位置计算 (位于窗口右下方，相隔50像素)
        panel_width = 240
        panel_height = 40
        panel_x = x + win_width + 50
        panel_y = y + win_height - panel_height
        
        # 创建工具栏窗口
        self.control_panel = tk.Toplevel(self.root)
        self.control_panel.geometry(f"{panel_width}x{panel_height}+{panel_x}+{panel_y}")
        self.control_panel.overrideredirect(True)  # 无边框
        self.control_panel.attributes('-topmost', True)  # 始终置顶
        
        # 设置工具栏样式
        panel_frame = ttk.Frame(self.control_panel, padding="5")
        panel_frame.pack(fill=tk.BOTH, expand=True)
        
        # 添加OCR按钮
        ocr_btn = ttk.Button(
            panel_frame,
            text="识别文字",
            width=8,
            command=self.perform_ocr
        )
        ocr_btn.pack(side=tk.RIGHT, padx=2)
        
        # 添加框选图片按钮
        image_btn = ttk.Button(
            panel_frame,
            text="框选图片",
            width=8,
            command=self.detect_images
        )
        image_btn.pack(side=tk.RIGHT, padx=2)
        
        # 添加保存截图按钮
        save_btn = ttk.Button(
            panel_frame,
            text="保存截图",
            width=8,
            command=self.save_screenshot
        )
        save_btn.pack(side=tk.RIGHT, padx=2)
        
        # 添加关闭按钮
        close_btn = ttk.Button(
            panel_frame,
            text="关闭",
            width=5,
            command=self.close_transparent_window
        )
        close_btn.pack(side=tk.RIGHT, padx=2)
        
        # 添加图钉按钮
        self.pin_var = tk.StringVar(value="固定")
        pin_btn = ttk.Button(
            panel_frame,
            textvariable=self.pin_var,
            width=5,
            command=self.toggle_pin
        )
        pin_btn.pack(side=tk.RIGHT, padx=2)
        
        # 添加置顶按钮
        self.top_var = tk.StringVar(value="置顶")
        top_btn = ttk.Button(
            panel_frame,
            textvariable=self.top_var,
            width=5,
            command=self.toggle_topmost
        )
        top_btn.pack(side=tk.RIGHT, padx=2)

    def on_window_configure(self, event):
        """窗口位置或大小改变时更新工具栏位置"""
        if self.control_panel and event.widget == self.selection_window:
            # 获取窗口当前位置和大小
            x = self.selection_window.winfo_x()
            y = self.selection_window.winfo_y()
            width = self.selection_window.winfo_width()
            height = self.selection_window.winfo_height()
            
            # 更新工具栏位置
            panel_width = 240
            panel_height = 40
            panel_x = x + width + 50
            panel_y = y + height - panel_height
            
            self.control_panel.geometry(f"{panel_width}x{panel_height}+{panel_x}+{panel_y}")

    def on_drag_start(self, event):
        """开始拖动窗口"""
        if not self.pinned:  # 固定状态下不能拖动
            self.dragging = True
            self.offset_x = event.x
            self.offset_y = event.y

    def on_drag_motion(self, event):
        """拖动窗口过程中"""
        if self.dragging:
            x = self.selection_window.winfo_pointerx() - self.offset_x - self.root.winfo_rootx()
            y = self.selection_window.winfo_pointery() - self.offset_y - self.root.winfo_rooty()
            self.selection_window.geometry(f"+{x}+{y}")

    def on_drag_end(self, event):
        """结束拖动窗口"""
        self.dragging = False

    def toggle_pin(self):
        """切换窗口固定状态"""
        self.pinned = not self.pinned
        if self.pinned:
            self.pin_var.set("解锁")
            self.status_var.set("窗口已固定")
        else:
            self.pin_var.set("固定")
            self.status_var.set("窗口可拖动")

    def toggle_topmost(self):
        """切换窗口置顶状态"""
        self.always_on_top = not self.always_on_top
        if self.always_on_top:
            self.top_var.set("取消置顶")
            self.selection_window.attributes('-topmost', True)
            self.control_panel.attributes('-topmost', True)
            self.status_var.set(f"窗口始终置顶，跟踪 '{self.target_window}' 窗口")
        else:
            self.top_var.set("置顶")
            self.selection_window.attributes('-topmost', False)
            self.control_panel.attributes('-topmost', False)
            self.status_var.set(f"窗口不再置顶，跟踪 '{self.target_window}' 窗口")

    def find_target_window(self):
        """查找目标窗口句柄"""
        def callback(hwnd, extra):
            if win32gui.IsWindowVisible(hwnd):
                window_title = win32gui.GetWindowText(hwnd)
                if self.target_window.lower() in window_title.lower():
                    extra.append(hwnd)
            return True

        windows = []
        win32gui.EnumWindows(callback, windows)
        
        if windows:
            self.target_hwnd = windows[0]
            window_title = win32gui.GetWindowText(self.target_hwnd)
            self.status_var.set(f"已找到目标窗口: {window_title}")
            self.logger.info(f"找到目标窗口: {window_title}")
        else:
            self.status_var.set(f"未找到包含 '{self.target_window}' 的窗口")
            self.logger.warning(f"未找到目标窗口: {self.target_window}")
            self.target_hwnd = None

    def start_tracking(self):
        """开始跟踪目标窗口"""
        if self.tracking_thread and self.tracking_thread.is_alive():
            self.stop_tracking.set()
            self.tracking_thread.join()
        
        self.stop_tracking.clear()
        self.tracking_thread = threading.Thread(target=self.track_window, daemon=True)
        self.tracking_thread.start()

    def track_window(self):
        """跟踪目标窗口位置的线程函数"""
        while not self.stop_tracking.is_set():
            if self.target_hwnd and win32gui.IsWindow(self.target_hwnd):
                try:
                    # 获取目标窗口位置
                    rect = win32gui.GetWindowRect(self.target_hwnd)
                    target_x, target_y = rect[0], rect[1]
                    
                    # 获取当前窗口位置
                    current_x = self.selection_window.winfo_x()
                    current_y = self.selection_window.winfo_y()
                    
                    # 计算窗口位置偏移量
                    if hasattr(self, 'last_target_x') and hasattr(self, 'last_target_y'):
                        dx = target_x - self.last_target_x
                        dy = target_y - self.last_target_y
                        
                        # 如果目标窗口移动了，跟随移动
                        if dx != 0 or dy != 0 and not self.pinned:
                            new_x = current_x + dx
                            new_y = current_y + dy
                            self.selection_window.geometry(f"+{new_x}+{new_y}")
                    
                    # 保存当前目标窗口位置
                    self.last_target_x = target_x
                    self.last_target_y = target_y
                    
                except Exception as e:
                    print(f"跟踪窗口时出错: {e}")
                    self.logger.error(f"跟踪窗口时出错: {e}")
            
            # 检查目标窗口是否关闭
            if self.target_hwnd and not win32gui.IsWindow(self.target_hwnd):
                self.status_var.set(f"目标窗口 '{self.target_window}' 已关闭")
                self.logger.info(f"目标窗口 '{self.target_window}' 已关闭")
                self.target_hwnd = None
                self.find_target_window()
            
            time.sleep(0.1)  # 减少CPU使用率

    def capture_window_region(self):
        """捕获窗口区域的屏幕截图"""
        if not self.selection_window:
            return None
            
        x = self.selection_window.winfo_x()
        y = self.selection_window.winfo_y()
        width = self.selection_window.winfo_width()
        height = self.selection_window.winfo_height()
        
        # 临时隐藏窗口以避免捕获到自身
        self.selection_window.attributes('-alpha', 0)
        time.sleep(0.1)
        
        # 捕获屏幕区域
        screenshot = pyautogui.screenshot(region=(x, y, width, height))
        
        # 恢复窗口可见性
        self.selection_window.attributes('-alpha', self.transparency.get() / 100.0)
        
        return screenshot

    def save_screenshot(self):
        """保存当前窗口区域的截图"""
        screenshot = self.capture_window_region()
        if screenshot:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{self.download_dir}/screenshot_{timestamp}.png"
            screenshot.save(filename)
            self.status_var.set(f"截图已保存至: {filename}")
            self.logger.info(f"保存截图: {filename}")
            
            # 如果有OCR结果，记录到日志
            if self.ocr_result:
                self.logger.info(f"截图OCR结果: {self.ocr_result[:100]}...")

    def perform_ocr(self):
        """对窗口区域进行OCR文字识别"""
        self.status_var.set("正在识别文字...")
        screenshot = self.capture_window_region()
        
        if screenshot:
            try:
                # 保存原始截图
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                original_filename = f"{self.download_dir}/original_{timestamp}.png"
                screenshot.save(original_filename)
                
                # 执行OCR识别
                lang = self.ocr_lang.get()
                self.ocr_result = pytesseract.image_to_string(screenshot, lang=lang)
                
                # 显示识别结果
                result_window = tk.Toplevel(self.root)
                result_window.title("OCR识别结果")
                result_window.geometry("600x400")
                
                text_widget = tk.Text(result_window, wrap=tk.WORD, padx=10, pady=10)
                text_widget.pack(fill=tk.BOTH, expand=True)
                text_widget.insert(tk.END, self.ocr_result)
                
                scrollbar = ttk.Scrollbar(text_widget, command=text_widget.yview)
                scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
                text_widget.config(yscrollcommand=scrollbar.set)
                
                self.status_var.set("文字识别完成")
                self.logger.info(f"OCR识别完成，识别语言: {lang}")
                
                # 保存OCR结果到文件
                ocr_filename = f"{self.download_dir}/ocr_{timestamp}.txt"
                with open(ocr_filename, 'w', encoding='utf-8') as f:
                    f.write(self.ocr_result)
                self.logger.info(f"OCR结果已保存至: {ocr_filename}")
                
            except Exception as e:
                self.status_var.set(f"OCR识别失败: {str(e)}")
                self.logger.error(f"OCR识别失败: {str(e)}")
        else:
            self.status_var.set("无法捕获屏幕区域")
            self.logger.warning("无法捕获屏幕区域")

    def detect_images(self):
        """检测窗口区域中的图片并框选"""
        self.status_var.set("正在检测图片...")
        screenshot = self.capture_window_region()
        
        if screenshot:
            try:
                # 保存原始截图
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                original_filename = f"{self.download_dir}/original_{timestamp}.png"
                screenshot.save(original_filename)
                
                # 转换为OpenCV格式进行处理
                img_cv = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
                
                # 转换为灰度图
                gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
                
                # 使用Canny边缘检测
                edges = cv2.Canny(gray, 50, 150)
                
                # 查找轮廓
                contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                
                # 创建带框选的图像
                img_with_boxes = img_cv.copy()
                
                # 筛选并绘制轮廓
                image_regions = []
                for contour in contours:
                    x, y, w, h = cv2.boundingRect(contour)
                    
                    # 筛选条件：区域不能太小或太大
                    if w > 30 and h > 30 and w * h < (img_cv.shape[0] * img_cv.shape[1] * 0.8):
                        cv2.rectangle(img_with_boxes, (x, y), (x + w, y + h), (0, 255, 0), 2)
                        image_regions.append((x, y, w, h))
                
                # 转换回PIL格式
                self.image_with_boxes = Image.fromarray(cv2.cvtColor(img_with_boxes, cv2.COLOR_BGR2RGB))
                
                # 显示结果
                result_window = tk.Toplevel(self.root)
                result_window.title("图片检测结果")
                
                # 将PIL图像转换为Tkinter可用的格式
                from PIL import ImageTk
                photo = ImageTk.PhotoImage(self.image_with_boxes)
                
                # 显示图像
                label = ttk.Label(result_window, image=photo)
                label.image = photo  # 保持引用
                label.pack(padx=10, pady=10)
                
                self.status_var.set(f"图片检测完成，找到 {len(image_regions)} 个图片区域")
                self.logger.info(f"图片检测完成，找到 {len(image_regions)} 个图片区域")
                
                # 保存结果
                boxes_filename = f"{self.download_dir}/boxes_{timestamp}.png"
                self.image_with_boxes.save(boxes_filename)
                self.logger.info(f"带框选的图片已保存至: {boxes_filename}")
                
                # 记录图片区域信息
                if image_regions:
                    regions_info = "\n".join([f"区域 {i+1}: x={x}, y={y}, 宽度={w}, 高度={h}" 
                                           for i, (x, y, w, h) in enumerate(image_regions)])
                    self.logger.info(f"检测到的图片区域:\n{regions_info}")
                
            except Exception as e:
                self.status_var.set(f"图片检测失败: {str(e)}")
                self.logger.error(f"图片检测失败: {str(e)}")
        else:
            self.status_var.set("无法捕获屏幕区域")
            self.logger.warning("无法捕获屏幕区域")

    def close_transparent_window(self):
        """关闭半透明窗口和工具栏"""
        # 停止跟踪线程
        self.stop_tracking.set()
        if self.tracking_thread and self.tracking_thread.is_alive():
            self.tracking_thread.join()
        
        if self.selection_window:
            self.selection_window.destroy()
        if self.control_panel:
            self.control_panel.destroy()
        self.status_var.set("半透明窗口已关闭")
        self.logger.info("半透明窗口已关闭")

    def run(self):
        """运行应用程序"""
        self.root.mainloop()

if __name__ == "__main__":
    # 确保中文显示正常
    try:
        import matplotlib
        matplotlib.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
    except:
        pass
    
    app = ScreenSelector()
    app.run()    