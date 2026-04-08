import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import logging
import queue
import re
from datetime import datetime
from PIL import Image, ImageTk
import math
from concurrent.futures import ThreadPoolExecutor

# 配置日志
logging.basicConfig(
    filename='image_scan.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

class ImageScannerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("磁盘图片扫描工具")
        self.root.geometry("1000x600")
        self.root.minsize(800, 500)
        
        # 设置中文字体
        self.font = ('Microsoft YaHei UI', 10)
        
        # 存储扫描结果
        self.scan_results = []
        self.current_page = 1
        self.items_per_page = 50
        
        # 线程安全队列用于存储扫描结果
        self.result_queue = queue.Queue()
        
        # 扫描控制标志
        self.is_scanning = False
        self.executor = None
        
        # 创建UI
        self.create_widgets()
        
    def create_widgets(self):
        # 顶部控制区
        top_frame = ttk.Frame(self.root, padding="10")
        top_frame.pack(fill=tk.X)
        
        # 选择驱动器
        ttk.Label(top_frame, text="选择驱动器:", font=self.font).pack(side=tk.LEFT, padx=5)
        self.drive_var = tk.StringVar()
        drive_combobox = ttk.Combobox(top_frame, textvariable=self.drive_var, width=5, font=self.font)
        drive_combobox['values'] = self.get_available_drives()
        drive_combobox.current(0)
        drive_combobox.pack(side=tk.LEFT, padx=5)
        
        # 扫描按钮
        self.scan_button = ttk.Button(top_frame, text="开始扫描", command=self.start_scan, 
                                     width=10, style='Accent.TButton')
        self.scan_button.pack(side=tk.LEFT, padx=10)
        
        # 状态标签
        self.status_var = tk.StringVar(value="就绪")
        ttk.Label(top_frame, textvariable=self.status_var, font=self.font).pack(side=tk.LEFT, padx=10)
        
        # 统计信息
        stats_frame = ttk.Frame(self.root, padding="10")
        stats_frame.pack(fill=tk.X)
        
        self.total_files_var = tk.StringVar(value="总图片数: 0")
        ttk.Label(stats_frame, textvariable=self.total_files_var, font=self.font).pack(side=tk.LEFT, padx=5)
        
        # 表格区域
        table_frame = ttk.Frame(self.root, padding="10")
        table_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建表格 - 添加了"序号"列
        columns = ("no", "path", "name", "size")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
        self.tree.heading("no", text="序号")
        self.tree.heading("path", text="完整路径")
        self.tree.heading("name", text="文件名")
        self.tree.heading("size", text="文件大小")
        
        self.tree.column("no", width=50, anchor=tk.CENTER)  # 序号列居中显示
        self.tree.column("path", width=350)
        self.tree.column("name", width=200)
        self.tree.column("size", width=100, anchor=tk.E)
        
        # 绑定点击事件
        self.tree.bind("<ButtonRelease-1>", self.on_tree_select)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # 分页控制
        pagination_frame = ttk.Frame(self.root, padding="10")
        pagination_frame.pack(fill=tk.X)
        
        self.first_button = ttk.Button(pagination_frame, text="首页", command=self.first_page, state=tk.DISABLED)
        self.first_button.pack(side=tk.LEFT, padx=5)
        
        self.prev_button = ttk.Button(pagination_frame, text="上一页", command=self.prev_page, state=tk.DISABLED)
        self.prev_button.pack(side=tk.LEFT, padx=5)
        
        self.page_var = tk.StringVar(value="第 1 页")
        ttk.Label(pagination_frame, textvariable=self.page_var, font=self.font).pack(side=tk.LEFT, padx=10)
        
        self.next_button = ttk.Button(pagination_frame, text="下一页", command=self.next_page, state=tk.DISABLED)
        self.next_button.pack(side=tk.LEFT, padx=5)
        
        self.last_button = ttk.Button(pagination_frame, text="末页", command=self.last_page, state=tk.DISABLED)
        self.last_button.pack(side=tk.LEFT, padx=5)
        
        # 设置样式
        style = ttk.Style()
        style.configure('Accent.TButton', font=self.font)
        style.configure('Treeview', font=self.font)
        style.configure('Treeview.Heading', font=self.font)
        
    def get_available_drives(self):
        """获取可用的驱动器"""
        available_drives = []
        for drive in range(ord('C'), ord('Z') + 1):
            drive_letter = f"{chr(drive)}:"
            if os.path.exists(drive_letter):
                available_drives.append(drive_letter)
        return available_drives
    
    def start_scan(self):
        """开始扫描线程"""
        if self.is_scanning:
            self.stop_scan()
            return
            
        drive = self.drive_var.get()
        if not drive:
            messagebox.showerror("错误", "请选择一个驱动器")
            return
        
        # 清空之前的结果
        self.scan_results = []
        self.current_page = 1
        
        # 更新UI状态
        self.status_var.set(f"正在扫描 {drive}...")
        self.scan_button.config(text="停止扫描")
        self.total_files_var.set("总图片数: 0")
        self.clear_tree()
        self.update_pagination_buttons()
        
        # 清空队列
        while not self.result_queue.empty():
            try:
                self.result_queue.get_nowait()
            except queue.Empty:
                continue
        
        # 设置扫描标志
        self.is_scanning = True
        
        # 启动扫描线程
        self.executor = ThreadPoolExecutor(max_workers=5)  # 限制最大线程数
        scan_thread = threading.Thread(target=self.scan_drive, args=(drive,))
        scan_thread.daemon = True
        scan_thread.start()
        
        # 启动队列处理线程
        self.root.after(100, self.process_results)
    
    def stop_scan(self):
        """停止扫描"""
        self.is_scanning = False
        if self.executor:
            self.executor.shutdown(wait=False)
            self.executor = None
        self.status_var.set("扫描已停止")
        self.scan_button.config(text="开始扫描")
        self.update_ui()
    
    def scan_drive(self, drive):
        """扫描指定驱动器"""
        try:
            logging.info(f"开始扫描驱动器: {drive}，查找所有图片")
            image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp']
            
            # Windows系统中用户相关目录的优先列表
            user_directories = [
                os.path.join(drive, "Users"),
                os.path.join(drive, "ProgramData"),
                os.path.join(drive, "Documents and Settings")  # 兼容旧Windows系统
            ]
            
            # 系统关键目录，应该避免扫描
            system_directories = [
                os.path.join(drive, "Windows"),
                os.path.join(drive, "Program Files"),
                os.path.join(drive, "Program Files (x86)"),
                os.path.join(drive, "$Recycle.Bin"),
                os.path.join(drive, "System Volume Information")
            ]
            
            # 首先扫描用户相关目录
            for user_dir in user_directories:
                if not self.is_scanning:
                    break
                if os.path.exists(user_dir) and os.path.isdir(user_dir):
                    logging.info(f"正在扫描用户目录: {user_dir}")
                    self.scan_directory(user_dir, image_extensions)
            
            # 然后扫描其他目录，但排除系统关键目录
            for root, dirs, files in os.walk(drive):
                if not self.is_scanning:
                    break
                
                # 跳过系统目录
                if any(system_dir in root for system_dir in system_directories):
                    dirs.clear()  # 不进入子目录
                    continue
                
                # 跳过已扫描的用户目录
                if any(user_dir in root for user_dir in user_directories):
                    continue
                
                # 扫描当前目录
                for file in files:
                    if not self.is_scanning:
                        break
                        
                    ext = os.path.splitext(file)[1].lower()
                    if ext in image_extensions:
                        file_path = os.path.join(root, file)
                        future = self.executor.submit(self.process_file, file_path)
                        try:
                            result = future.result(timeout=5)
                            if result:
                                self.result_queue.put(result)
                        except Exception as e:
                            logging.error(f"处理文件时出错: {str(e)}")
            
            # 扫描完成后更新UI
            self.is_scanning = False
            self.root.after(0, lambda: self.status_var.set(f"扫描完成，找到 {len(self.scan_results)} 张图片"))
            logging.info(f"扫描完成，找到 {len(self.scan_results)} 张图片")
        except Exception as e:
            self.is_scanning = False
            self.root.after(0, lambda: self.status_var.set(f"扫描出错: {str(e)}"))
            logging.error(f"扫描出错: {str(e)}")
        finally:
            self.root.after(0, lambda: self.scan_button.config(text="开始扫描"))
    
    def scan_directory(self, directory, image_extensions):
        """扫描指定目录及其子目录"""
        for root, dirs, files in os.walk(directory):
            if not self.is_scanning:
                break
                
            for file in files:
                if not self.is_scanning:
                    break
                    
                ext = os.path.splitext(file)[1].lower()
                if ext in image_extensions:
                    file_path = os.path.join(root, file)
                    future = self.executor.submit(self.process_file, file_path)
                    try:
                        result = future.result(timeout=5)
                        if result:
                            self.result_queue.put(result)
                    except Exception as e:
                        logging.error(f"处理文件时出错: {str(e)}")
    
    def process_file(self, file_path):
        """处理单个文件，移除了大小限制"""
        try:
            file_size = os.path.getsize(file_path)
            size_str = self.format_size(file_size)
            file_name = os.path.basename(file_path)
            return (file_path, file_name, size_str, file_size)
        except Exception as e:
            logging.error(f"无法获取文件 {file_path} 的大小: {str(e)}")
        return None
    
    def process_results(self):
        """处理队列中的扫描结果"""
        if not self.is_scanning and self.result_queue.empty():
            return
            
        # 批量处理结果，避免频繁更新UI
        batch_size = 10
        processed = 0
        
        while not self.result_queue.empty() and processed < batch_size:
            try:
                result = self.result_queue.get_nowait()
                if result:
                    self.scan_results.append(result)
                    # 如果在第一页，直接添加到表格
                    if self.current_page == 1 and len(self.scan_results) <= self.items_per_page:
                        # 计算序号（从1开始）
                        row_number = len(self.scan_results)
                        self.tree.insert("", tk.END, values=(row_number, result[0], result[1], result[2]))
                    processed += 1
            except queue.Empty:
                break
        
        # 更新统计信息
        self.total_files_var.set(f"总图片数: {len(self.scan_results)}")
        self.update_pagination_buttons()
        
        # 继续处理队列
        if self.is_scanning or not self.result_queue.empty():
            self.root.after(100, self.process_results)
    
    def update_ui(self):
        """更新UI显示"""
        self.root.after(0, lambda: self.total_files_var.set(f"总图片数: {len(self.scan_results)}"))
        self.root.after(0, self.update_table)
        self.root.after(0, self.update_pagination_buttons)
    
    def clear_tree(self):
        """清空表格"""
        for item in self.tree.get_children():
            self.tree.delete(item)
    
    def update_table(self):
        """更新表格显示"""
        self.clear_tree()
        
        start_idx = (self.current_page - 1) * self.items_per_page
        end_idx = min(start_idx + self.items_per_page, len(self.scan_results))
        
        # 按文件大小降序排列
        sorted_results = sorted(self.scan_results, key=lambda x: x[3], reverse=True)
        
        # 添加序号列
        for i in range(start_idx, end_idx):
            path, name, size_str, _ = sorted_results[i]
            # 计算当前页的序号（从1开始）
            row_number = i + 1
            self.tree.insert("", tk.END, values=(row_number, path, name, size_str))
    
    def update_pagination_buttons(self):
        """更新分页按钮状态"""
        total_pages = max(1, math.ceil(len(self.scan_results) / self.items_per_page))
        
        self.page_var.set(f"第 {self.current_page} 页，共 {total_pages} 页")
        
        self.first_button.config(state=tk.NORMAL if self.current_page > 1 else tk.DISABLED)
        self.prev_button.config(state=tk.NORMAL if self.current_page > 1 else tk.DISABLED)
        self.next_button.config(state=tk.NORMAL if self.current_page < total_pages else tk.DISABLED)
        self.last_button.config(state=tk.NORMAL if self.current_page < total_pages else tk.DISABLED)
    
    def first_page(self):
        """跳转到首页"""
        if self.current_page > 1:
            self.current_page = 1
            self.update_table()
    
    def prev_page(self):
        """跳转到上一页"""
        if self.current_page > 1:
            self.current_page -= 1
            self.update_table()
    
    def next_page(self):
        """跳转到下一页"""
        total_pages = math.ceil(len(self.scan_results) / self.items_per_page)
        if self.current_page < total_pages:
            self.current_page += 1
            self.update_table()
    
    def last_page(self):
        """跳转到末页"""
        total_pages = math.ceil(len(self.scan_results) / self.items_per_page)
        if self.current_page < total_pages:
            self.current_page = total_pages
            self.update_table()
    
    def on_tree_select(self, event):
        """表格行选择事件处理"""
        selection = self.tree.selection()
        if selection:
            item = self.tree.item(selection[0])
            path = item['values'][1]  # 注意：路径现在在索引1的位置
            directory = os.path.dirname(path)
            
            # 尝试打开文件资源管理器
            try:
                if os.name == 'nt':  # Windows系统
                    os.startfile(directory)
                    logging.info(f"打开目录: {directory}")
                else:  # 其他系统
                    messagebox.showinfo("提示", f"目录已复制到剪贴板: {directory}")
            except Exception as e:
                messagebox.showerror("错误", f"无法打开目录: {str(e)}")
                logging.error(f"无法打开目录 {directory}: {str(e)}")
    
    def format_size(self, size_bytes):
        """格式化文件大小显示"""
        units = ['B', 'KB', 'MB', 'GB', 'TB']
        unit_index = 0
        while size_bytes >= 1024 and unit_index < len(units) - 1:
            size_bytes /= 1024
            unit_index += 1
        return f"{size_bytes:.2f} {units[unit_index]}"

if __name__ == "__main__":
    root = tk.Tk()
    app = ImageScannerApp(root)
    root.mainloop()    