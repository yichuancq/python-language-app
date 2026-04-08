import os
import sys
import time
import logging
from datetime import datetime
from PIL import Image, ImageTk, ImageDraw
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import threading
import queue
import cv2
import numpy as np
from ultralytics import YOLO

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    filename='face_detection.log',
    encoding='utf-8'
)

class FaceDetectionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("YOLOv8人物头像识别")
        self.root.geometry("1200x800")
        
        # 设置中文字体
        self.style = ttk.Style()
        self.style.configure('Treeview', rowheight=80)  # 调整行高以适应缩略图
        
        # 创建模型
        self.model = YOLO("yolov8n.pt")
        
        # 创建界面
        self.create_widgets()
        
        # 结果队列和线程
        self.result_queue = queue.Queue()
        self.processing = False
        
    def create_widgets(self):
        # 顶部控制区
        control_frame = ttk.Frame(self.root)
        control_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.folder_path_var = tk.StringVar()
        folder_entry = ttk.Entry(control_frame, textvariable=self.folder_path_var, width=50)
        folder_entry.pack(side=tk.LEFT, padx=5)
        
        browse_btn = ttk.Button(control_frame, text="浏览文件夹", command=self.browse_folder)
        browse_btn.pack(side=tk.LEFT, padx=5)
        
        start_btn = ttk.Button(control_frame, text="开始识别", command=self.start_detection)
        start_btn.pack(side=tk.LEFT, padx=5)
        
        # 状态标签
        self.status_var = tk.StringVar(value="就绪")
        status_label = ttk.Label(control_frame, textvariable=self.status_var)
        status_label.pack(side=tk.RIGHT, padx=5)
        
        # 结果表格
        columns = ("缩略图", "文件名", "识别结果", "人脸数量", "处理时间")
        self.result_tree = ttk.Treeview(self.root, columns=columns, show="headings")
        
        for col in columns:
            self.result_tree.heading(col, text=col)
        
        self.result_tree.column("缩略图", width=120)
        self.result_tree.column("文件名", width=250)
        self.result_tree.column("识别结果", width=120)
        self.result_tree.column("人脸数量", width=80)
        self.result_tree.column("处理时间", width=120)
        
        self.result_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 滚动条
        scrollbar = ttk.Scrollbar(self.result_tree, orient="vertical", command=self.result_tree.yview)
        self.result_tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 状态栏
        self.status_bar = ttk.Label(self.root, text="就绪", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
    def browse_folder(self):
        folder_path = filedialog.askdirectory()
        if folder_path:
            self.folder_path_var.set(folder_path)
            
    def start_detection(self):
        folder_path = self.folder_path_var.get()
        if not folder_path or not os.path.isdir(folder_path):
            messagebox.showerror("错误", "请选择有效的文件夹路径")
            return
            
        if self.processing:
            messagebox.showinfo("提示", "正在处理中，请等待...")
            return
            
        # 清空表格
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)
            
        # 获取所有图片文件
        image_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.webp']
        self.image_files = []
        
        for root, _, files in os.walk(folder_path):
            for file in files:
                if any(file.lower().endswith(ext) for ext in image_extensions):
                    self.image_files.append(os.path.join(root, file))
        
        if not self.image_files:
            messagebox.showinfo("提示", "所选文件夹中没有找到图片文件")
            return
            
        # 开始处理
        self.processing = True
        self.status_var.set(f"正在处理: 0/{len(self.image_files)}")
        self.status_bar.config(text=f"正在处理: 0/{len(self.image_files)}")
        
        # 启动处理线程
        processing_thread = threading.Thread(target=self.process_images)
        processing_thread.daemon = True
        processing_thread.start()
        
        # 启动队列处理
        self.root.after(100, self.check_queue)
        
    def process_images(self):
        total = len(self.image_files)
        for i, image_path in enumerate(self.image_files, 1):
            try:
                start_time = time.time()
                
                # 加载图像
                img = cv2.imread(image_path)
                if img is None:
                    logging.error(f"无法加载图像: {image_path}")
                    self.result_queue.put((image_path, None, "加载失败", 0, time.time() - start_time))
                    continue
                
                # 检测人脸
                results = self.model(img, classes=0)  # 0代表person类
                
                # 计算处理时间
                process_time = time.time() - start_time
                
                # 分析结果
                person_boxes = results[0].boxes.cpu().numpy()
                person_count = len(person_boxes)
                
                # 判断是否含有人脸
                has_face = person_count > 0
                result_text = "含有人物" if has_face else "不含人物"
                
                # 记录日志
                logging.info(f"图片: {image_path}, 人物数量: {person_count}, 处理时间: {process_time:.2f}秒")
                
                # 准备缩略图
                thumbnail = self.create_thumbnail(img, person_boxes)
                
                # 将结果放入队列
                self.result_queue.put((image_path, thumbnail, result_text, person_count, process_time))
                
                # 更新状态
                self.status_var.set(f"正在处理: {i}/{total}")
                self.status_bar.config(text=f"正在处理: {i}/{total}")
                
            except Exception as e:
                logging.error(f"处理图像时出错: {image_path}, 错误: {str(e)}")
                self.result_queue.put((image_path, None, "处理错误", 0, time.time() - start_time))
        
        # 处理完成
        self.processing = False
        self.status_var.set(f"处理完成: {total}/{total}")
        self.status_bar.config(text=f"处理完成: 共{total}张图片")
        logging.info(f"批量处理完成，共处理{total}张图片")
    
    def create_thumbnail(self, img, boxes, size=(100, 100)):
        # 转换为RGB
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(img_rgb)
        
        # 绘制边界框
        draw = ImageDraw.Draw(pil_img)
        for box in boxes:
            x1, y1, x2, y2 = box.xyxy[0].astype(int)
            draw.rectangle([x1, y1, x2, y2], outline="red", width=2)
        
        # 创建缩略图
        pil_img.thumbnail(size, Image.Resampling.LANCZOS)
        return ImageTk.PhotoImage(pil_img)
    
    def check_queue(self):
        while not self.result_queue.empty():
            try:
                image_path, thumbnail, result_text, person_count, process_time = self.result_queue.get()
                file_name = os.path.basename(image_path)
                
                # 在表格中插入结果
                values = (thumbnail, file_name, result_text, person_count, f"{process_time:.2f}秒")
                self.result_tree.insert("", tk.END, values=values)
                
                # 存储缩略图引用，防止被垃圾回收
                if thumbnail:
                    item = self.result_tree.get_children()[-1]
                    self.result_tree.item(item, tags=(thumbnail,))
                    
            except queue.Empty:
                pass
        
        # 继续检查队列
        if self.processing:
            self.root.after(100, self.check_queue)

def main():
    # 确保中文显示正常
    import matplotlib
    matplotlib.use('Agg')
    
    root = tk.Tk()
    app = FaceDetectionApp(root)
    
    # 记录启动信息
    logging.info("程序启动")
    
    root.mainloop()
    
    # 记录关闭信息
    logging.info("程序关闭")

if __name__ == "__main__":
    main()    