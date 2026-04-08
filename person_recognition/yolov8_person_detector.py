import os
import sys
import cv2
import torch
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk, ImageDraw
from pathlib import Path
from collections import defaultdict
from datetime import datetime
from ultralytics import YOLO

class YOLOv8PersonDetector:
    def __init__(self, root):
        self.root = root
        self.root.title("YOLOv8 人物识别工具")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 600)
        
        # 设置中文字体
        self.font_config()
        
        # 加载模型
        self.model = None
        self.load_model()
        
        # 图片数据
        self.images_data = []
        self.current_page = 1
        self.items_per_page = 50
        
        # 创建界面
        self.create_widgets()
        
    def font_config(self):
        """配置字体以确保中文显示正常"""
        if sys.platform.startswith('win'):
            self.font_family = "SimHei"
        elif sys.platform.startswith('darwin'):
            self.font_family = "Heiti TC"
        else:  # Linux
            self.font_family = "WenQuanYi Micro Hei"
    
    def load_model(self):
        """加载 YOLOv8 模型"""
        try:
              # 创建模型
            self.model = YOLO("yolov8n.pt")
           # self.model = torch.hub.load('ultralytics/yolov8', 'yolov8n', pretrained=True)
            # 设置模型为人物检测模式
            self.model.classes = [0]  # 0 是 COCO 数据集中人物的类别ID
            #messagebox.showinfo("成功", "YOLOv8 模型加载成功")
        except Exception as e:
            messagebox.showerror("错误", f"模型加载失败: {str(e)}")
            self.root.destroy()
    
    def create_widgets(self):
        """创建界面组件"""
        # 顶部按钮区域
        top_frame = tk.Frame(self.root)
        top_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.select_folder_btn = tk.Button(
            top_frame, 
            text="选择文件夹", 
            font=(self.font_family, 12),
            command=self.select_folder
        )
        self.select_folder_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.scan_btn = tk.Button(
            top_frame, 
            text="开始扫描", 
            font=(self.font_family, 12),
            command=self.scan_images,
            state=tk.DISABLED
        )
        self.scan_btn.pack(side=tk.LEFT)
        
        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(
            top_frame, 
            variable=self.progress_var, 
            maximum=100,
            length=300
        )
        self.progress_bar.pack(side=tk.LEFT, padx=10)
        
        # 状态标签
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        self.status_label = tk.Label(
            top_frame, 
            textvariable=self.status_var, 
            font=(self.font_family, 10),
            fg="gray"
        )
        self.status_label.pack(side=tk.LEFT, fill=tk.X, expand=True, anchor=tk.W)
        
        # 表格区域
        table_frame = tk.Frame(self.root)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 创建表格
        columns = ("filename", "person_count", "path", "size")
        self.tree = ttk.Treeview(
            table_frame, 
            columns=columns, 
            show="headings",
            selectmode="browse"
        )
        
        # 设置列标题
        self.tree.heading("filename", text="文件名称")
        self.tree.heading("person_count", text="人物数量")
        self.tree.heading("path", text="完整路径")
        self.tree.heading("size", text="文件大小")
        
        # 设置列宽
        self.tree.column("filename", width=150)
        self.tree.column("person_count", width=80, anchor=tk.CENTER)
        self.tree.column("path", width=500)
        self.tree.column("size", width=100, anchor=tk.E)
        
        # 设置列字体
        style = ttk.Style()
        style.configure("Treeview", font=(self.font_family, 10))
        style.configure("Treeview.Heading", font=(self.font_family, 10, "bold"))
        
        # 添加滚动条
        scrollbar_y = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscroll=scrollbar_y.set, xscroll=scrollbar_x.set)
        
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # 绑定点击事件
        self.tree.bind("<Double-1>", self.on_double_click)
        
        # 分页控制区域
        pagination_frame = tk.Frame(self.root)
        pagination_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.prev_btn = tk.Button(
            pagination_frame, 
            text="上一页", 
            font=(self.font_family, 10),
            command=self.prev_page,
            state=tk.DISABLED
        )
        self.prev_btn.pack(side=tk.LEFT)
        
        self.page_info_var = tk.StringVar()
        self.page_info_var.set("第 0 页，共 0 页")
        self.page_info_label = tk.Label(
            pagination_frame, 
            textvariable=self.page_info_var, 
            font=(self.font_family, 10)
        )
        self.page_info_label.pack(side=tk.LEFT, padx=10)
        
        self.next_btn = tk.Button(
            pagination_frame, 
            text="下一页", 
            font=(self.font_family, 10),
            command=self.next_page,
            state=tk.DISABLED
        )
        self.next_btn.pack(side=tk.LEFT)
    
    def select_folder(self):
        """选择文件夹"""
        folder_path = filedialog.askdirectory()
        if folder_path:
            self.folder_path = folder_path
            self.status_var.set(f"已选择文件夹: {folder_path}")
            self.scan_btn.config(state=tk.NORMAL)
    
    def scan_images(self):
        """扫描文件夹中的图片并进行人物识别"""
        if not hasattr(self, 'folder_path'):
            messagebox.showerror("错误", "请先选择文件夹")
            return
        
        # 清空之前的数据
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.images_data = []
        self.current_page = 1
        
        # 获取所有图片文件
        image_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.gif']
        image_files = []
        
        try:
            for root, _, files in os.walk(self.folder_path):
                for file in files:
                    if any(file.lower().endswith(ext) for ext in image_extensions):
                        image_files.append(os.path.join(root, file))
            
            total_images = len(image_files)
            if total_images == 0:
                messagebox.showinfo("提示", "所选文件夹中没有找到图片文件")
                return
            
            # 更新状态
            self.status_var.set(f"开始扫描图片，共 {total_images} 张")
            self.progress_var.set(0)
            self.root.update()
            
            # 处理每张图片
            for i, image_path in enumerate(image_files):
                try:
                    # 更新进度条
                    progress = (i + 1) / total_images * 100
                    self.progress_var.set(progress)
                    self.status_var.set(f"正在处理: {image_path} ({i+1}/{total_images})")
                    self.root.update()
                    
                    # 获取文件信息
                    file_name = os.path.basename(image_path)
                    file_size = self.format_size(os.path.getsize(image_path))
                    
                    # 进行人物识别
                    person_count = self.detect_persons(image_path)
                    
                    # 保存图片信息
                    self.images_data.append({
                        "filename": file_name,
                        "person_count": person_count,
                        "path": image_path,
                        "size": file_size
                    })
                    
                except Exception as e:
                    print(f"处理图片 {image_path} 时出错: {str(e)}")
            
            # 更新表格显示
            self.update_table()
            
            # 更新分页信息
            self.update_pagination()
            
            # 更新状态
            self.status_var.set(f"扫描完成，共发现 {len(self.images_data)} 张图片")
            self.progress_var.set(100)
            
        except Exception as e:
            messagebox.showerror("错误", f"扫描过程中出错: {str(e)}")
            self.status_var.set("扫描出错")
    
    def detect_persons(self, image_path):
        """使用 YOLOv8 检测图片中的人物"""
        try:
            results = self.model(image_path)
            return len(results.xyxy[0])  # 返回检测到的目标数量
        except Exception as e:
            print(f"人物检测出错: {str(e)}")
            return 0
    
    def format_size(self, size_bytes):
        """格式化文件大小"""
        units = ['B', 'KB', 'MB', 'GB']
        unit_index = 0
        while size_bytes >= 1024 and unit_index < len(units) - 1:
            size_bytes /= 1024
            unit_index += 1
        return f"{size_bytes:.2f} {units[unit_index]}"
    
    def update_table(self):
        """更新表格显示"""
        # 清空表格
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 计算当前页的数据范围
        start_idx = (self.current_page - 1) * self.items_per_page
        end_idx = min(start_idx + self.items_per_page, len(self.images_data))
        
        # 添加当前页的数据到表格
        for i in range(start_idx, end_idx):
            data = self.images_data[i]
            self.tree.insert(
                "", 
                tk.END, 
                values=(data["filename"], data["person_count"], data["path"], data["size"])
            )
    
    def update_pagination(self):
        """更新分页信息"""
        total_pages = max(1, (len(self.images_data) + self.items_per_page - 1) // self.items_per_page)
        
        # 更新分页按钮状态
        self.prev_btn.config(state=tk.NORMAL if self.current_page > 1 else tk.DISABLED)
        self.next_btn.config(state=tk.NORMAL if self.current_page < total_pages else tk.DISABLED)
        
        # 更新分页信息标签
        self.page_info_var.set(f"第 {self.current_page} 页，共 {total_pages} 页")
    
    def prev_page(self):
        """上一页"""
        if self.current_page > 1:
            self.current_page -= 1
            self.update_table()
            self.update_pagination()
    
    def next_page(self):
        """下一页"""
        total_pages = max(1, (len(self.images_data) + self.items_per_page - 1) // self.items_per_page)
        if self.current_page < total_pages:
            self.current_page += 1
            self.update_table()
            self.update_pagination()
    
    def on_double_click(self, event):
        """双击表格行，显示图片详情"""
        selection = self.tree.selection()
        if selection:
            item = self.tree.item(selection[0])
            values = item["values"]
            image_path = values[2]
            person_count = values[1]
            self.show_image_detail(image_path, person_count)
    
    def show_image_detail(self, image_path, person_count):
        """显示图片详情窗口"""
        # 创建详情窗口
        detail_window = tk.Toplevel(self.root)
        detail_window.title(f"图片详情 - {os.path.basename(image_path)}")
        detail_window.geometry("900x700")
        detail_window.minsize(800, 600)
        
        # 确保中文字体正常显示
        for widget in detail_window.winfo_children():
            widget.configure(font=(self.font_family, 10))
        
        # 显示图片信息
        info_frame = tk.Frame(detail_window)
        info_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(info_frame, text="文件名称:", font=(self.font_family, 10)).grid(row=0, column=0, sticky=tk.W)
        tk.Label(info_frame, text=os.path.basename(image_path), font=(self.font_family, 10)).grid(row=0, column=1, sticky=tk.W)
        
        tk.Label(info_frame, text="人物数量:", font=(self.font_family, 10)).grid(row=1, column=0, sticky=tk.W)
        tk.Label(info_frame, text=str(person_count), font=(self.font_family, 10)).grid(row=1, column=1, sticky=tk.W)
        
        tk.Label(info_frame, text="文件路径:", font=(self.font_family, 10)).grid(row=2, column=0, sticky=tk.NW)
        path_label = tk.Label(info_frame, text=image_path, font=(self.font_family, 10), wraplength=600)
        path_label.grid(row=2, column=1, sticky=tk.W)
        
        # 图片显示区域
        image_frame = tk.Frame(detail_window)
        image_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 滚动条
        canvas = tk.Canvas(image_frame)
        scrollbar_y = tk.Scrollbar(image_frame, orient=tk.VERTICAL, command=canvas.yview)
        scrollbar_x = tk.Scrollbar(image_frame, orient=tk.HORIZONTAL, command=canvas.xview)
        canvas.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        canvas.pack(fill=tk.BOTH, expand=True)
        
        # 加载并显示图片
        try:
            # 检测人物并绘制边界框
            img = cv2.imread(image_path)
            results = self.model(img)
            
            # 将OpenCV图像转换为PIL格式
            pil_img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_img)
            
            # 绘制边界框
            for box in results.xyxy[0]:
                x1, y1, x2, y2 = box[:4].tolist()
                draw.rectangle([x1, y1, x2, y2], outline="red", width=2)
            
            # 调整图片大小以适应窗口
            max_width = 800
            max_height = 500
            
            width, height = pil_img.size
            ratio = min(max_width/width, max_height/height)
            pil_img = pil_img.resize((int(width*ratio), int(height*ratio)), Image.LANCZOS)
            
            # 显示图片
            img_tk = ImageTk.PhotoImage(pil_img)
            canvas.create_image(0, 0, anchor=tk.NW, image=img_tk)
            canvas.config(scrollregion=canvas.bbox(tk.ALL))
            
            # 保存图片引用，防止被垃圾回收
            detail_window.image = img_tk
            
        except Exception as e:
            tk.Label(canvas, text=f"无法显示图片: {str(e)}", font=(self.font_family, 12)).pack(pady=20)

if __name__ == "__main__":
    root = tk.Tk()
    app = YOLOv8PersonDetector(root)
    root.mainloop()    