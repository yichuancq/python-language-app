# 这个应用程序专门针对微信图片目录进行了优化，主要特点：
# 自动识别微信默认图片目录（支持 Windows 和 macOS）
# 配置文件中保存微信目录设置和最小图片大小
# 优化了微信图片扫描逻辑，跳过临时目录
# 新增 "发送时间" 列，尝试从微信图片文件名提取时间信息
# 界面和功能保持一致，但针对微信图片特点进行了调整
# 使用方法：
# 程序会自动检测微信默认图片目录
# 点击 "开始扫描微信图片" 按钮开始检测
# 表格会显示所有检测到人物的图片
# 可以点击文件名查看图片详情
# 支持批量保存选中的图片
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
# C:/Users/yichuan/Documents/WeChat Files
# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    filename='wechat_face_detection.log',
    encoding='utf-8'
)

class WechatFaceDetectionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("微信人物头像识别")
        self.root.geometry("1200x800")
        
        # 设置中文字体
        self.style = ttk.Style()
        
        # 创建模型
        self.model = YOLO("yolov8n.pt")
        
        # 读取或创建配置文件
        self.config = configparser.ConfigParser()
        self.config_file = "wechat_face_scan.ini"
        self.min_image_size = 50  # 微信图片通常较小，默认50KB
        # 设置默认微信目录
        self.default_wechat_dir = r"C:/Users/yichuan/Documents/WeChat Files"
        self.wechat_dir = self.get_default_wechat_dir()  # 微信默认图片目录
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
        
    def get_default_wechat_dir(self):
        """获取微信默认图片目录"""
        # 如果有自定义默认路径，则使用它
        if hasattr(self, 'default_wechat_dir'):
            return self.default_wechat_dir
            
        # Windows默认路径
        if sys.platform.startswith('win'):
            documents_path = os.path.expanduser("~/Documents")
            return os.path.join(documents_path, "WeChat Files", "All Users", "FileStorage", "Image")
        # macOS默认路径
        elif sys.platform.startswith('darwin'):
            return os.path.join(os.path.expanduser("~/Library/Containers/com.tencent.xinWeChat/Data/Library/Application Support/com.tencent.xinWeChat/2.0b4.0.9/Message/MessageTemp"))
        # Linux等其他系统
        else:
            return ""
        
    def get_default_wechat_dir(self):
        """获取微信默认图片目录"""
        # Windows默认路径
        if sys.platform.startswith('win'):
            documents_path = os.path.expanduser("~/Documents")
            return os.path.join(documents_path, "WeChat Files", "All Users", "FileStorage", "Image")
        # macOS默认路径
        elif sys.platform.startswith('darwin'):
            return os.path.join(os.path.expanduser("C:/Users/yichuan/Documents/WeChat Files"))
        # Linux等其他系统
        else:
            return ""
        
        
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
                    if 'wechat_dir' in settings:
                        self.wechat_dir = settings['wechat_dir']
                        logging.info(f"从配置文件加载微信目录: {self.wechat_dir}")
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
            'min_image_size': 50,  # 微信图片通常较小，默认50KB
            'wechat_dir': self.get_default_wechat_dir()  # 使用自定义默认微信目录
        }
        try:
            with open(self.config_file, 'w') as f:
                self.config.write(f)
            logging.info(f"创建默认配置文件: {self.config_file}")
        except Exception as e:
            logging.error(f"创建配置文件失败: {str(e)}")

    # def load_config(self):
    #     """加载配置文件，如果不存在则创建默认配置"""
    #     if os.path.exists(self.config_file):
    #         try:
    #             self.config.read(self.config_file)
    #             if 'Settings' in self.config:
    #                 settings = self.config['Settings']
    #                 if 'min_image_size' in settings:
    #                     self.min_image_size = int(settings['min_image_size'])
    #                     logging.info(f"从配置文件加载最小图片大小: {self.min_image_size}KB")
    #                 if 'wechat_dir' in settings:
    #                     self.wechat_dir = settings['wechat_dir']
    #                     logging.info(f"从配置文件加载微信目录: {self.wechat_dir}")
    #             else:
    #                 self.create_default_config()
    #         except Exception as e:
    #             logging.error(f"加载配置文件失败: {str(e)}")
    #             self.create_default_config()
    #     else:
    #         self.create_default_config()
    
    def create_default_config(self):
        """创建默认配置文件"""
        self.config['Settings'] = {
            'min_image_size': 50,  # 微信图片通常较小，默认50KB
            'wechat_dir': self.wechat_dir  # 默认微信图片目录
        }
        try:
            with open(self.config_file, 'w') as f:
                self.config.write(f)
            logging.info(f"创建默认配置文件: {self.config_file}")
        except Exception as e:
            logging.error(f"创建配置文件失败: {str(e)}")
    
    def create_widgets(self):
        # 顶部控制区
        control_frame = ttk.Frame(self.root)
        control_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.wechat_dir_var = tk.StringVar(value=self.wechat_dir)
        wechat_dir_entry = ttk.Entry(control_frame, textvariable=self.wechat_dir_var, width=50)
        wechat_dir_entry.pack(side=tk.LEFT, padx=5)
        
        browse_btn = ttk.Button(control_frame, text="浏览文件夹", command=self.browse_folder)
        browse_btn.pack(side=tk.LEFT, padx=5)
        
        save_dir_btn = ttk.Button(control_frame, text="保存配置", command=self.save_config)
        save_dir_btn.pack(side=tk.LEFT, padx=5)
        
        start_btn = ttk.Button(control_frame, text="开始扫描微信图片", command=self.start_detection)
        start_btn.pack(side=tk.LEFT, padx=5)
        
        # 显示当前配置的标签
        config_label = ttk.Label(control_frame, text=f"扫描条件: 图片大小 ≥ {self.min_image_size}KB")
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
        
        # 结果表格
        columns = ("文件名", "完整路径", "人物数量", "处理时间", "文件大小", "发送时间")
        self.result_tree = ttk.Treeview(self.root, columns=columns, show="headings")
        
        for col in columns:
            self.result_tree.heading(col, text=col)
        
        # 调整列宽
        self.result_tree.column("文件名", width=180)
        self.result_tree.column("完整路径", width=350)
        self.result_tree.column("人物数量", width=80)
        self.result_tree.column("处理时间", width=120)
        self.result_tree.column("文件大小", width=100)
        self.result_tree.column("发送时间", width=150)
        
        self.result_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 滚动条
        scrollbar = ttk.Scrollbar(self.result_tree, orient="vertical", command=self.result_tree.yview)
        self.result_tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 状态栏
        self.status_bar = ttk.Label(self.root, text="就绪", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # 绑定点击事件
        self.result_tree.bind("<Button-1>", self.on_tree_select)
        
        # 配置样式
        self.style.configure("Treeview", 
                             background="white",
                             foreground="black",
                             rowheight=25,
                             fieldbackground="white")
        self.style.map('Treeview', background=[('selected', 'green')])
        
    def browse_folder(self):
        folder_path = filedialog.askdirectory(title="选择微信图片目录")
        if folder_path:
            self.wechat_dir_var.set(folder_path)
    
    def save_config(self):
        """保存当前配置"""
        self.wechat_dir = self.wechat_dir_var.get()
        self.config['Settings'] = {
            'min_image_size': self.min_image_size,
            'wechat_dir': self.wechat_dir
        }
        try:
            with open(self.config_file, 'w') as f:
                self.config.write(f)
            messagebox.showinfo("提示", "配置已保存")
            logging.info(f"配置已保存: 微信目录={self.wechat_dir}, 最小图片大小={self.min_image_size}KB")
        except Exception as e:
            messagebox.showerror("错误", f"保存配置失败: {str(e)}")
            logging.error(f"保存配置失败: {str(e)}")
            
    def start_detection(self):
        self.wechat_dir = self.wechat_dir_var.get()
        if not self.wechat_dir or not os.path.isdir(self.wechat_dir):
            messagebox.showerror("错误", "请选择有效的微信图片目录")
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
        
        # 微信图片目录结构特殊，需要特别处理
        for root, _, files in os.walk(self.wechat_dir):
            # 跳过临时目录
            if 'Temp' in root or 'temp' in root:
                continue
                
            for file in files:
                if any(file.lower().endswith(ext) for ext in image_extensions):
                    # 检查文件大小
                    file_path = os.path.join(root, file)
                    try:
                        file_size = os.path.getsize(file_path) / 1024
                        if file_size >= self.min_image_size:
                            self.image_files.append(file_path)
                    except Exception as e:
                        logging.error(f"获取文件大小失败: {file_path}, 错误: {str(e)}")
        
        if not self.image_files:
            messagebox.showinfo("提示", f"所选微信目录中没有找到符合条件的图片文件")
            return
            
        # 开始处理
        self.processing = True
        total_images = len(self.image_files)
        self.status_var.set(f"正在扫描: 0/{total_images}")
        self.status_bar.config(text=f"正在扫描: 0/{total_images}")
        
        # 启动处理线程
        processing_thread = threading.Thread(target=self.process_images)
        processing_thread.daemon = True
        processing_thread.start()
        
        # 启动队列处理
        self.root.after(100, self.check_queue)
        
    def process_images(self):
        total = len(self.image_files)
        detected_count = 0  # 检测到人物的图片数量
        processed_count = 0  # 已处理的图片数量
        
        for i, image_path in enumerate(self.image_files, 1):
            try:
                start_time = time.time()
                
                # 加载图像
                img = cv2.imread(image_path)
                if img is None:
                    logging.error(f"无法加载图像: {image_path}")
                    self.status_var.set(f"正在扫描: {i}/{total} (加载失败: {image_path})")
                    self.status_bar.config(text=f"正在扫描: {i}/{total} (加载失败: {os.path.basename(image_path)})")
                    continue
                
                # 检测人脸 (0代表person类)
                results = self.model(img, classes=0)
                
                # 计算处理时间
                process_time = time.time() - start_time
                
                # 分析结果
                person_boxes = results[0].boxes.cpu().numpy()
                person_count = len(person_boxes)
                
                # 获取文件大小(KB)
                file_size = os.path.getsize(image_path) / 1024
                
                # 获取微信图片发送时间
                send_time = self.get_wechat_image_time(image_path)
                
                # 只处理含有人物的图片
                if person_count > 0:
                    detected_count += 1
                    
                    # 记录日志
                    logging.info(f"图片: {image_path}, 人物数量: {person_count}, 处理时间: {process_time:.2f}秒, 文件大小: {file_size:.2f}KB, 发送时间: {send_time}")
                    
                    # 将结果放入队列
                    self.result_queue.put((image_path, person_count, process_time, file_size, send_time))
                
                processed_count += 1
                
                # 更新状态
                self.status_var.set(f"正在扫描: {processed_count}/{total}, 已发现人物: {detected_count}")
                self.status_bar.config(text=f"正在扫描: {processed_count}/{total}, 已发现人物: {detected_count}")
                
            except Exception as e:
                logging.error(f"处理图像时出错: {image_path}, 错误: {str(e)}")
                self.status_var.set(f"正在扫描: {i}/{total} (处理错误: {image_path})")
                self.status_bar.config(text=f"正在扫描: {i}/{total} (处理错误: {os.path.basename(image_path)})")
        
        # 处理完成
        self.processing = False
        self.status_var.set(f"扫描完成: 共检测到 {detected_count} 张有人物的图片")
        self.status_bar.config(text=f"扫描完成: 共{total}张图片，其中{detected_count}张有人物")
        logging.info(f"批量处理完成，共处理{total}张图片，检测到{detected_count}张有人物的图片")
    
    def get_wechat_image_time(self, image_path):
        """尝试从微信图片文件名提取发送时间"""
        try:
            file_name = os.path.basename(image_path)
            # 微信图片文件名通常包含时间戳信息
            # 例如: mmexport1612345678901.jpg
            if 'mmexport' in file_name.lower():
                parts = file_name.split('mmexport')
                if len(parts) > 1:
                    timestamp_part = parts[1].split('.')[0]
                    if timestamp_part.isdigit():
                        # 微信时间戳通常是13位(毫秒)
                        timestamp = int(timestamp_part) / 1000.0
                        return datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')
            
            # 如果无法从文件名提取，则使用文件修改时间
            mtime = os.path.getmtime(image_path)
            return datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M:%S')
            
        except Exception as e:
            logging.error(f"提取图片时间失败: {image_path}, 错误: {str(e)}")
            return "未知时间"
    
    def check_queue(self):
        while not self.result_queue.empty():
            try:
                image_path, person_count, process_time, file_size, send_time = self.result_queue.get()
                file_name = os.path.basename(image_path)
                
                # 在表格中插入结果
                item_id = self.result_tree.insert("", tk.END, values=(
                    file_name, 
                    image_path, 
                    person_count, 
                    f"{process_time:.2f}秒", 
                    f"{file_size:.2f}KB",
                    send_time
                ))
                
                # 存储图片路径与item的映射关系
                self.image_path_dict[item_id] = image_path
                
            except queue.Empty:
                pass
        
        # 继续检查队列
        if self.processing:
            self.root.after(100, self.check_queue)
    
    def on_tree_select(self, event):
        """处理表格选择事件"""
        # 获取点击的项
        item = self.result_tree.identify_row(event.y)
        if not item:
            return
            
        # 清除之前的选择并选择当前项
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
        
        # 获取文件信息
        file_size = os.path.getsize(image_path) / 1024
        send_time = self.get_wechat_image_time(image_path)
        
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
                                          f"发送时间: {send_time}\n"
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
    app = WechatFaceDetectionApp(root)
    
    # 记录启动信息
    logging.info("微信人物头像识别程序启动")
    
    root.mainloop()
    
    # 记录关闭信息
    logging.info("微信人物头像识别程序关闭")

if __name__ == "__main__":
    main()