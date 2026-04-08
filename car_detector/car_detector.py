import cv2
from PIL import Image, ImageTk
import numpy as np
from ultralytics import YOLO
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import os
# 汽车目标检测
class CarDetector:
    def __init__(self, model_path='yolov8n.pt'):
        """初始化汽车检测器"""
        self.model = YOLO(model_path)
        self.car_class_id = 2  # YOLOv8 中汽车的类别ID

    def detect_cars(self, image_path, confidence_threshold=0.5):
        """检测图片中的汽车并返回结果"""
        results = self.model(image_path, classes=self.car_class_id, conf=confidence_threshold)
        return results

    def draw_rectangles(self, image_path, results):
        """在图片上绘制检测到的汽车矩形框并返回处理后的图像"""
        img = cv2.imread(image_path)
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        car_count = 0
        car_info = []
        
        for box in results[0].boxes:
            # 获取边界框坐标
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
            # 获取置信度
            confidence = box.conf[0].cpu().numpy()
            # 绘制矩形框
            cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 2)
            # 添加置信度文本
            cv2.putText(img, f'Car: {confidence:.2f}', (x1, y1-10), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
            
            car_count += 1
            car_info.append({
                'id': car_count,
                'confidence': f'{confidence:.2f}',
                'location': f'({x1}, {y1}), ({x2}, {y2})',
                'size': f'{x2-x1}x{y2-y1}'
            })
        
        return Image.fromarray(img), car_info

class CarDetectorUI:
    def __init__(self, root):
        self.root = root
        self.root.title("汽车检测系统")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)
        
        self.detector = CarDetector()
        self.current_image_path = None
        self.current_results = None
        self.current_processed_img = None
        
        self.setup_ui()
        
    def setup_ui(self):
        """设置用户界面"""
        # 创建顶部按钮区域
        btn_frame = tk.Frame(self.root, padx=10, pady=10)
        btn_frame.pack(fill=tk.X)
        
        self.open_btn = tk.Button(btn_frame, text="打开图片", command=self.open_image, 
                                  width=15, font=("SimHei", 10))
        self.open_btn.pack(side=tk.LEFT, padx=5)
        
        self.detect_btn = tk.Button(btn_frame, text="检测汽车", command=self.detect_cars, 
                                    width=15, font=("SimHei", 10), state=tk.DISABLED)
        self.detect_btn.pack(side=tk.LEFT, padx=5)
        
        # 创建中间图像显示区域
        img_frame = tk.Frame(self.root, padx=10, pady=10)
        img_frame.pack(fill=tk.BOTH, expand=True)
        
        # 原始图像区域
        orig_frame = tk.LabelFrame(img_frame, text="原始图像", font=("SimHei", 10))
        orig_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.orig_img_label = tk.Label(orig_frame)
        self.orig_img_label.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 处理后图像区域
        processed_frame = tk.LabelFrame(img_frame, text="检测结果", font=("SimHei", 10))
        processed_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.processed_img_label = tk.Label(processed_frame)
        self.processed_img_label.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 创建底部表格区域
        table_frame = tk.LabelFrame(self.root, text="检测信息", font=("SimHei", 10), padx=10, pady=10)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # 创建表格
        columns = ("ID", "置信度", "位置", "大小")
        self.result_table = ttk.Treeview(table_frame, columns=columns, show="headings", height=5)
        
        for col in columns:
            self.result_table.heading(col, text=col)
            # 根据列名设置不同的宽度
            if col == "ID":
                self.result_table.column(col, width=50, anchor=tk.CENTER)
            elif col == "置信度":
                self.result_table.column(col, width=80, anchor=tk.CENTER)
            elif col == "位置":
                self.result_table.column(col, width=250, anchor=tk.CENTER)
            else:  # 大小列
                self.result_table.column(col, width=100, anchor=tk.CENTER)
        
        self.result_table.pack(fill=tk.BOTH, expand=True)
        
        # 创建状态栏
        self.status_bar = tk.Label(self.root, text="就绪", bd=1, relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def open_image(self):
        """打开图片文件"""
        file_path = filedialog.askopenfilename(
            title="选择图片",
            filetypes=[("图片文件", "*.jpg;*.jpeg;*.png;*.bmp")]
        )
        
        if file_path:
            self.current_image_path = file_path
            self.display_image(self.orig_img_label, file_path)
            self.detect_btn.config(state=tk.NORMAL)
            self.status_bar.config(text=f"已加载图片: {os.path.basename(file_path)}")
            
            # 清空之前的检测结果
            self.clear_results()
    
    def detect_cars(self):
        """检测图片中的汽车"""
        if not self.current_image_path:
            return
        
        try:
            self.status_bar.config(text="正在检测汽车...")
            self.root.update()  # 更新界面
            
            # 执行检测
            results = self.detector.detect_cars(self.current_image_path)
            self.current_results = results
            
            # 绘制检测结果
            processed_img, car_info = self.detector.draw_rectangles(self.current_image_path, results)
            self.current_processed_img = processed_img
            
            # 显示处理后的图像
            self.display_image(self.processed_img_label, image=processed_img)
            
            # 更新表格数据
            self.update_result_table(car_info)
            
            car_count = len(car_info)
            self.status_bar.config(text=f"检测完成，共发现 {car_count} 辆汽车")
            
        except Exception as e:
            messagebox.showerror("错误", f"检测过程中出错: {str(e)}")
            self.status_bar.config(text="检测失败")
    
    def display_image(self, label, image_path=None, image=None):
        """在标签上显示图像"""
        if image_path:
            img = Image.open(image_path)
        elif image:
            img = image
        else:
            return
        
        # 调整图像大小以适应显示区域
        max_width = label.winfo_width() if label.winfo_width() > 0 else 500
        max_height = label.winfo_height() if label.winfo_height() > 0 else 400
        
        if max_width == 0:
            max_width = 500
        if max_height == 0:
            max_height = 400
        
        img.thumbnail((max_width, max_height), Image.LANCZOS)
        photo = ImageTk.PhotoImage(img)
        
        # 更新标签显示
        label.config(image=photo)
        label.image = photo
    
    def update_result_table(self, car_info):
        """更新结果表格"""
        # 清空表格
        for item in self.result_table.get_children():
            self.result_table.delete(item)
        
        # 添加检测结果
        for car in car_info:
            self.result_table.insert("", tk.END, values=(
                car['id'], car['confidence'], car['location'], car['size']
            ))
    
    def clear_results(self):
        """清空检测结果"""
        # 清空表格
        for item in self.result_table.get_children():
            self.result_table.delete(item)
        
        # 清空处理后的图像
        self.processed_img_label.config(image="")
        self.processed_img_label.image = None
        self.current_results = None
        self.current_processed_img = None

if __name__ == "__main__":
    root = tk.Tk()
    # 确保中文正常显示
    root.option_add("*Font", "SimHei 10")
    app = CarDetectorUI(root)
    root.mainloop()  