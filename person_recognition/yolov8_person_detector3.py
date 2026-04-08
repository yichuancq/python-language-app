
# 主要修改内容：
# 配置文件增强：
# 添加了ignored_dirs配置项，用于存储需要忽略的目录列表
# 默认忽略 "C:\Program Files" 和 "C:\Program Files (x86)" 目录
# 目录忽略功能：
# 实现了should_ignore_dir方法，用于检查目录是否需要被忽略
# 在遍历目录时，检查当前目录是否在忽略列表中，若是则跳过该目录及其子目录
# 记录并显示被忽略的目录数量
# 界面优化：
# 更新了配置信息标签，显示当前忽略的目录数量
# 在处理过程中，状态栏会显示已忽略的目录数量
# 处理完成后，日志会记录被忽略的目录数量
# 路径处理优化：
# 使用os.path.normpath标准化路径格式，确保路径比较的准确性
# 将路径转换为小写进行比较，提高匹配的准确性
# 配置日志
import os
import sys
import time
import logging
import configparser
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
        self.root.geometry("1200x800")  # 增加窗口宽度以容纳新列
        
        # 设置中文字体
        self.style = ttk.Style()
        
        # 创建模型
        self.model = YOLO("yolov8n.pt")
        
        # 读取或创建配置文件
        self.config = configparser.ConfigParser()
        self.config_file = "faceScanCfg.ini"
        self.min_image_size = 200  # 默认值: 200KB
        self.ignored_dirs = []  # 存储忽略的目录
        self.load_config()
        
        # 创建界面
        self.create_widgets()
        
        # 结果队列和线程
        self.result_queue = queue.Queue()
        self.processing = False
        
        # 存储当前选中的项
        self.selected_item = None
        
        # 存储所有图片路径
        self.image_path_dict = {}
        
        # 存储所有选中的项
        self.selected_items = set()
        
    def load_config(self):
        """加载配置文件，如果不存在则创建默认配置"""
        if os.path.exists(self.config_file):
            try:
                self.config.read(self.config_file)
                if 'Settings' in self.config:
                    settings = self.config['Settings']
                    if 'min_image_size' in settings:
                        self.min_image_size = int(settings['min_image_size'])
                        logging.info(f"从配置文件加载最小图片大小: {self.min_image_size}KB")
                    if 'ignored_dirs' in settings:
                        dirs_str = settings['ignored_dirs']
                        self.ignored_dirs = [d.strip() for d in dirs_str.split(',') if d.strip()]
                        logging.info(f"从配置文件加载忽略目录: {self.ignored_dirs}")
                else:
                    self.create_default_config()
            except Exception as e:
                logging.error(f"加载配置文件失败: {str(e)}")
                self.create_default_config()
        else:
            self.create_default_config()
    
    def create_default_config(self):
        """创建默认配置文件"""
        self.config['Settings'] = {
            'min_image_size': 200,  # 默认扫描大于等于200KB的照片
            'ignored_dirs': r'C:\Program Files,C:\Program Files (x86)'  # 默认忽略的目录
        }
        try:
            with open(self.config_file, 'w') as f:
                self.config.write(f)
            logging.info(f"创建默认配置文件: {self.config_file}")
            self.ignored_dirs = [r'C:\Program Files', r'C:\Program Files (x86)']
        except Exception as e:
            logging.error(f"创建配置文件失败: {str(e)}")
    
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
        
        # 显示当前配置的标签
        config_label = ttk.Label(control_frame, text=f"扫描条件: 图片大小 ≥ {self.min_image_size}KB, 忽略目录: {len(self.ignored_dirs)}个")
        config_label.pack(side=tk.LEFT, padx=20)
        
        # 状态标签
        self.status_var = tk.StringVar(value="就绪")
        status_label = ttk.Label(control_frame, textvariable=self.status_var)
        status_label.pack(side=tk.RIGHT, padx=5)
        
        # 批量操作按钮
        batch_frame = ttk.Frame(self.root)
        batch_frame.pack(fill=tk.X, padx=10, pady=5)
        
        select_all_btn = ttk.Button(batch_frame, text="全选", command=self.select_all_items)
        select_all_btn.pack(side=tk.LEFT, padx=5)
        
        clear_selection_btn = ttk.Button(batch_frame, text="取消选择", command=self.clear_selections)
        clear_selection_btn.pack(side=tk.LEFT, padx=5)
        
        save_selected_btn = ttk.Button(batch_frame, text="批量另存为", command=self.save_selected_images)
        save_selected_btn.pack(side=tk.LEFT, padx=5)
        
        # 结果表格 - 添加"完整路径"列
        columns = ("文件名", "完整路径", "人物数量", "处理时间", "文件大小")  # 添加"文件大小"列
        self.result_tree = ttk.Treeview(self.root, columns=columns, show="headings")
        
        for col in columns:
            self.result_tree.heading(col, text=col)
        
        # 调整列宽
        self.result_tree.column("文件名", width=200)
        self.result_tree.column("完整路径", width=400)  # 新增路径列
        self.result_tree.column("人物数量", width=80)
        self.result_tree.column("处理时间", width=120)
        self.result_tree.column("文件大小", width=100)  # 新增文件大小列
        
        self.result_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 滚动条
        scrollbar = ttk.Scrollbar(self.result_tree, orient="vertical", command=self.result_tree.yview)
        self.result_tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 状态栏
        self.status_bar = ttk.Label(self.root, text="就绪", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # 绑定点击事件 - 修改为Button-1，支持Ctrl多选
        self.result_tree.bind("<Button-1>", self.on_tree_select)
        
        # 配置样式
        self.style.configure("Treeview", 
                             background="white",
                             foreground="black",
                             rowheight=25,
                             fieldbackground="white")
        self.style.map('Treeview', background=[('selected', 'green')])
        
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
            
        # 清空图片路径字典
        self.image_path_dict = {}
            
        # 获取所有图片文件
        image_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.webp']
        self.image_files = []
        
        # 记录被忽略的目录数
        ignored_dir_count = 0
        
        for root, _, files in os.walk(folder_path):
            # 检查当前目录是否需要忽略
            if self.should_ignore_dir(root):
                ignored_dir_count += 1
                continue
                
            for file in files:
                if any(file.lower().endswith(ext) for ext in image_extensions):
                    self.image_files.append(os.path.join(root, file))
        
        if not self.image_files:
            messagebox.showinfo("提示", f"所选文件夹中没有找到图片文件，忽略了{ignored_dir_count}个目录")
            return
            
        # 开始处理
        self.processing = True
        total_images = len(self.image_files)
        self.status_var.set(f"正在处理: 0/{total_images}")
        self.status_bar.config(text=f"正在处理: 0/{total_images}, 已忽略目录: {ignored_dir_count}")
        
        # 启动处理线程
        processing_thread = threading.Thread(target=self.process_images)
        processing_thread.daemon = True
        processing_thread.start()
        
        # 启动队列处理
        self.root.after(100, self.check_queue)
        
    def should_ignore_dir(self, directory):
        """检查目录是否需要被忽略"""
        # 标准化路径格式，统一分隔符
        directory = os.path.normpath(directory).lower()
        
        for ignored_dir in self.ignored_dirs:
            ignored_dir = os.path.normpath(ignored_dir).lower()
            if directory.startswith(ignored_dir):
                return True
        return False
        
    def process_images(self):
        total = len(self.image_files)
        detected_count = 0  # 检测到人物的图片数量
        filtered_count = 0  # 因大小不符合条件被过滤的图片数量
        
        for i, image_path in enumerate(self.image_files, 1):
            try:
                start_time = time.time()
                
                # 获取文件大小(KB)
                file_size = os.path.getsize(image_path) / 1024
                
                # 检查文件大小是否符合要求
                if file_size < self.min_image_size:
                    filtered_count += 1
                    self.status_var.set(f"正在处理: {i}/{total}, 过滤: {filtered_count}, 已检测到人物: {detected_count}")
                    self.status_bar.config(text=f"正在处理: {i}/{total}, 过滤: {filtered_count}, 已检测到人物: {detected_count}")
                    continue
                
                # 加载图像
                img = cv2.imread(image_path)
                if img is None:
                    logging.error(f"无法加载图像: {image_path}")
                    self.status_var.set(f"正在处理: {i}/{total} (加载失败: {image_path})")
                    self.status_bar.config(text=f"正在处理: {i}/{total} (加载失败: {os.path.basename(image_path)})")
                    continue
                
                # 检测人脸 (0代表person类)
                results = self.model(img, classes=0)
                
                # 计算处理时间
                process_time = time.time() - start_time
                
                # 分析结果
                person_boxes = results[0].boxes.cpu().numpy()
                person_count = len(person_boxes)
                
                # 只处理含有人物的图片
                if person_count > 0:
                    detected_count += 1
                    
                    # 记录日志
                    logging.info(f"图片: {image_path}, 人物数量: {person_count}, 处理时间: {process_time:.2f}秒, 文件大小: {file_size:.2f}KB")
                    
                    # 将结果放入队列
                    self.result_queue.put((image_path, person_count, process_time, file_size))
                
                # 更新状态
                self.status_var.set(f"正在处理: {i}/{total}, 过滤: {filtered_count}, 已检测到人物: {detected_count}")
                self.status_bar.config(text=f"正在处理: {i}/{total}, 过滤: {filtered_count}, 已检测到人物: {detected_count}")
                
            except Exception as e:
                logging.error(f"处理图像时出错: {image_path}, 错误: {str(e)}")
                self.status_var.set(f"正在处理: {i}/{total} (处理错误: {image_path})")
                self.status_bar.config(text=f"正在处理: {i}/{total} (处理错误: {os.path.basename(image_path)})")
        
        # 处理完成
        self.processing = False
        self.status_var.set(f"处理完成: 共检测到 {detected_count} 张有人物的图片，过滤 {filtered_count} 张图片")
        self.status_bar.config(text=f"处理完成: 共{total}张图片，其中{detected_count}张有人物，{filtered_count}张因大小不足被过滤")
        logging.info(f"批量处理完成，共处理{total}张图片，检测到{detected_count}张有人物的图片，{filtered_count}张因大小不足被过滤")
    
    def check_queue(self):
        while not self.result_queue.empty():
            try:
                image_path, person_count, process_time, file_size = self.result_queue.get()
                file_name = os.path.basename(image_path)
                
                # 在表格中插入结果，包含完整路径和文件大小
                item_id = self.result_tree.insert("", tk.END, values=(file_name, image_path, person_count, f"{process_time:.2f}秒", f"{file_size:.2f}KB"))
                
                # 存储图片路径与item的映射关系
                self.image_path_dict[item_id] = image_path
                
            except queue.Empty:
                pass
        
        # 继续检查队列
        if self.processing:
            self.root.after(100, self.check_queue)
    
    def on_tree_select(self, event):
        """处理表格选择事件，支持Ctrl多选"""
        # 获取点击的项
        item = self.result_tree.identify_row(event.y)
        if not item:
            return
            
        # 检查是否按下Ctrl键
        ctrl_pressed = event.state & 0x4 != 0
        
        if ctrl_pressed:
            # Ctrl+点击：切换选中状态
            if item in self.selected_items:
                self.selected_items.remove(item)
                self.result_tree.selection_remove(item)
            else:
                self.selected_items.add(item)
                self.result_tree.selection_add(item)
        else:
            # 普通点击：单选
            self.selected_items.clear()
            self.selected_items.add(item)
            self.result_tree.selection_set(item)
        
        # 更新状态
        count = len(self.selected_items)
        self.status_bar.config(text=f"已选中 {count} 张图片")
        
        # 获取点击的列
        column = self.result_tree.identify_column(event.x)
        
        # 如果点击的是第一列(文件名)
        if column == '#1':
            # 获取图片路径
            image_path = self.image_path_dict.get(item, "")
            if image_path and os.path.exists(image_path):
                # 打开图片查看窗口
                self.open_image_viewer(image_path)
        
        # 阻止默认选择行为
        return "break"
    
    def select_all_items(self):
        """选中表格中所有项"""
        self.selected_items.clear()
        for item in self.result_tree.get_children():
            self.selected_items.add(item)
            self.result_tree.selection_add(item)
        
        # 更新状态
        count = len(self.selected_items)
        self.status_bar.config(text=f"已选中 {count} 张图片")
    
    def clear_selections(self):
        """清除所有选中项"""
        self.selected_items.clear()
        self.result_tree.selection_remove(*self.result_tree.selection())
        self.status_bar.config(text="就绪")
    
    def open_image_viewer(self, image_path):
        # 创建新窗口
        viewer = tk.Toplevel(self.root)
        viewer.title(f"查看图片: {os.path.basename(image_path)}")
        viewer.geometry("800x600")
        
        # 获取文件大小
        file_size = os.path.getsize(image_path) / 1024
        
        # 加载图像
        img = cv2.imread(image_path)
        if img is None:
            messagebox.showerror("错误", f"无法加载图片: {image_path}")
            return
        
        # 检测人脸
        results = self.model(img, classes=0)
        person_boxes = results[0].boxes.cpu().numpy()
        
        # 转换为RGB
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(img_rgb)
        
        # 绘制边界框
        draw = ImageDraw.Draw(pil_img)
        for box in person_boxes:
            x1, y1, x2, y2 = box.xyxy[0].astype(int)
            draw.rectangle([x1, y1, x2, y2], outline="red", width=2)
        
        # 调整图片大小以适应窗口
        max_width = 780
        max_height = 550
        width, height = pil_img.size
        
        if width > max_width or height > max_height:
            ratio = min(max_width/width, max_height/height)
            width = int(width * ratio)
            height = int(height * ratio)
            pil_img = pil_img.resize((width, height), Image.Resampling.LANCZOS)
        
        # 显示图片
        img_tk = ImageTk.PhotoImage(pil_img)
        img_label = tk.Label(viewer, image=img_tk)
        img_label.image = img_tk
        img_label.pack(padx=10, pady=10)
        
        # 添加图片信息
        info_label = tk.Label(viewer, text=f"文件名: {os.path.basename(image_path)}\n"
                                          f"完整路径: {image_path}\n"
                                          f"文件大小: {file_size:.2f}KB\n"
                                          f"人物数量: {len(person_boxes)}")
        info_label.pack(pady=5)
    
    def save_selected_images(self):
        """批量保存选中的图片"""
        if not self.selected_items:
            messagebox.showinfo("提示", "请先选择要保存的图片")
            return
            
        # 选择保存目录
        save_dir = filedialog.askdirectory(title="选择保存目录")
        if not save_dir:
            return
            
        try:
            # 创建保存目录（如果不存在）
            os.makedirs(save_dir, exist_ok=True)
            
            # 保存选中的图片
            success_count = 0
            failed_count = 0
            
            # 创建进度窗口
            progress_window = tk.Toplevel(self.root)
            progress_window.title("正在保存图片")
            progress_window.geometry("400x150")
            progress_window.transient(self.root)
            progress_window.grab_set()
            
            progress_label = ttk.Label(progress_window, text="正在保存图片...")
            progress_label.pack(pady=10)
            
            progress_var = tk.DoubleVar()
            progress_bar = ttk.Progressbar(progress_window, variable=progress_var, maximum=len(self.selected_items))
            progress_bar.pack(fill=tk.X, padx=20, pady=10)
            
            status_label = ttk.Label(progress_window, text="")
            status_label.pack(pady=10)
            
            def update_progress(current, total, status_text):
                progress_var.set(current)
                status_label.config(text=f"已保存: {current}/{total}, 当前: {status_text}")
                progress_window.update()
            
            # 在单独线程中执行保存操作
            def save_thread():
                nonlocal success_count, failed_count
                try:
                    current = 0
                    for item in list(self.selected_items):  # 转换为列表避免迭代过程中修改
                        image_path = self.image_path_dict.get(item, "")
                        if not image_path or not os.path.exists(image_path):
                            failed_count += 1
                            current += 1
                            update_progress(current, len(self.selected_items), os.path.basename(image_path) + " (失败)")
                            continue
                            
                        try:
                            # 获取文件名和扩展名
                            file_name = os.path.basename(image_path)
                            base_name, ext = os.path.splitext(file_name)
                            
                            # 处理文件重名问题
                            save_path = os.path.join(save_dir, file_name)
                            counter = 1
                            while os.path.exists(save_path):
                                new_base_name = f"{base_name}_{counter}"
                                save_path = os.path.join(save_dir, new_base_name + ext)
                                counter += 1
                            
                            # 直接复制原图，不进行任何处理和检测
                            import shutil
                            shutil.copy2(image_path, save_path)
                            
                            success_count += 1
                            
                        except Exception as e:
                            logging.error(f"保存图片失败: {image_path}, 错误: {str(e)}")
                            failed_count += 1
                            
                        current += 1
                        update_progress(current, len(self.selected_items), os.path.basename(save_path))
                    
                    # 关闭进度窗口
                    progress_window.destroy()
                    
                    # 显示结果
                    message = f"保存完成！成功: {success_count}, 失败: {failed_count}"
                    messagebox.showinfo("批量保存结果", message)
                    logging.info(message)
                    
                except Exception as e:
                    progress_window.destroy()
                    messagebox.showerror("错误", f"保存图片时出错: {str(e)}")
                    logging.error(f"批量保存出错: {str(e)}")
            
            # 启动保存线程
            threading.Thread(target=save_thread, daemon=True).start()
            
        except Exception as e:
            messagebox.showerror("错误", f"保存图片时出错: {str(e)}")
            logging.error(f"批量保存出错: {str(e)}")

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