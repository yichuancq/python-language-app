import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import logging
import platform
from datetime import datetime
from pathlib import Path
import webbrowser
from tkinter import font
import threading
import queue
import pandas as pd
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font, Alignment
import time

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    filename='image_scan.log',
    encoding='utf-8'
)

class ImageScannerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("磁盘图片扫描工具")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 600)
        
        # 确保中文显示正常
        self.font_family = "SimHei" if platform.system() == "Windows" else "WenQuanYi Micro Hei"
        
        # 设置主题颜色
        self.primary_color = "#4A6FA5"
        self.secondary_color = "#E07A5F"
        self.tertiary_color = "#F4F1DE"
        self.dark_color = "#3D405B"
        
        # 图片扩展名列表
        self.IMAGE_EXTS = [
            '.jpg', '.jpeg', '.png', '.gif', '.bmp', 
            '.tiff', '.tif', '.webp', '.svg', '.heic'
        ]
        
        # 数据和分页
        self.all_images = []
        self.current_page = 1
        self.items_per_page = 50
        self.total_pages = 1
        
        # 线程和队列
        self.scan_thread = None
        self.scan_queue = queue.Queue()
        self.is_scanning = False
        
        # Excel相关
        self.excel_file = None
        self.excel_workbook = None
        self.excel_sheet = None
        self.excel_row = 2  # 从第2行开始写入数据（第1行是标题）
        
        # 创建UI
        self._create_ui()
        
    def _create_ui(self):
        # 配置样式
        self.style = ttk.Style()
        self.style.configure('TButton', font=(self.font_family, 10), padding=5)
        self.style.configure('TLabel', font=(self.font_family, 10))
        self.style.configure('TFrame', background=self.tertiary_color)
        self.style.configure('Header.TLabel', font=(self.font_family, 12, 'bold'))
        self.style.configure('Treeview', font=(self.font_family, 10), rowheight=25)
        self.style.configure('Treeview.Heading', font=(self.font_family, 10, 'bold'))
        
        # 创建自定义按钮样式
        self.style.configure('Primary.TButton', 
            background=self.primary_color, 
            foreground='white',
            font=(self.font_family, 10),
            padding=5
        )
        
        # 主框架
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 顶部框架 - 扫描控制
        top_frame = ttk.Frame(main_frame)
        top_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 选择磁盘
        ttk.Label(top_frame, text="选择磁盘:", font=(self.font_family, 10)).pack(side=tk.LEFT, padx=(0, 10))
        self.drive_var = tk.StringVar()
        drive_combobox = ttk.Combobox(top_frame, textvariable=self.drive_var, width=5)
        drive_combobox.pack(side=tk.LEFT, padx=(0, 10))
        self._update_drive_list(drive_combobox)
        
        # 扫描按钮
        self.scan_btn = ttk.Button(
            top_frame, 
            text="开始扫描", 
            command=self._toggle_scan
        )
        self.scan_btn.pack(side=tk.LEFT, padx=(0, 10))
        self.scan_btn.configure(style='Primary.TButton')
        
        # 保存Excel按钮
        self.save_excel_btn = ttk.Button(
            top_frame, 
            text="保存Excel", 
            command=self._save_excel,
            state=tk.DISABLED
        )
        self.save_excel_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # 日志按钮
        log_btn = ttk.Button(
            top_frame, 
            text="查看日志", 
            command=self._show_logs
        )
        log_btn.pack(side=tk.LEFT)
        
        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(
            top_frame, 
            variable=self.progress_var, 
            length=300, 
            mode='indeterminate'
        )
        self.progress_bar.pack(side=tk.RIGHT, padx=(10, 0))
        
        # 统计信息
        stats_frame = ttk.Frame(main_frame)
        stats_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(
            stats_frame, 
            text="扫描统计:", 
            font=(self.font_family, 12, 'bold')
        ).pack(side=tk.LEFT, padx=(0, 10))
        
        self.stats_var = tk.StringVar(value="共扫描到 0 个图片文件")
        ttk.Label(
            stats_frame, 
            textvariable=self.stats_var, 
            font=(self.font_family, 12)
        ).pack(side=tk.LEFT)
        
        # 表格框架
        table_frame = ttk.LabelFrame(main_frame, text="图片列表", padding=10)
        table_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 创建表格
        columns = ("#", "路径", "文件名", "大小")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings")
        
        # 设置列宽和标题
        self.tree.column("#", width=50, anchor=tk.CENTER)
        self.tree.column("路径", width=500)
        self.tree.column("文件名", width=200)
        self.tree.column("大小", width=100, anchor=tk.E)  # 右对齐
        
        self.tree.heading("#", text="#")
        self.tree.heading("路径", text="图片完整路径")
        self.tree.heading("文件名", text="文件名称")
        self.tree.heading("大小", text="文件大小")
        
        # 添加滚动条
        scrollbar_y = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscroll=scrollbar_y.set, xscroll=scrollbar_x.set)
        
        # 放置表格和滚动条
        self.tree.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        # 绑定点击事件
        self.tree.bind("<ButtonRelease-1>", self._on_tree_click)
        
        # 分页控制
        pagination_frame = ttk.Frame(main_frame)
        pagination_frame.pack(fill=tk.X)
        
        # 首页按钮
        self.first_btn = ttk.Button(
            pagination_frame, 
            text="首页", 
            command=lambda: self._change_page(1),
            state=tk.DISABLED
        )
        self.first_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # 上一页按钮
        self.prev_btn = ttk.Button(
            pagination_frame, 
            text="上一页", 
            command=self._prev_page,
            state=tk.DISABLED
        )
        self.prev_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # 页码显示
        self.page_var = tk.StringVar(value="第 1 页，共 1 页")
        ttk.Label(
            pagination_frame, 
            textvariable=self.page_var, 
            font=(self.font_family, 10)
        ).pack(side=tk.LEFT, padx=(10, 10))
        
        # 下一页按钮
        self.next_btn = ttk.Button(
            pagination_frame, 
            text="下一页", 
            command=self._next_page,
            state=tk.DISABLED
        )
        self.next_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # 末页按钮
        self.last_btn = ttk.Button(
            pagination_frame, 
            text="末页", 
            command=lambda: self._change_page(self.total_pages),
            state=tk.DISABLED
        )
        self.last_btn.pack(side=tk.LEFT)
        
        # 启动队列处理
        self.root.after(100, self._process_queue)
    
    def _update_drive_list(self, combobox):
        """更新可用磁盘列表"""
        if platform.system() == "Windows":
            # 获取所有逻辑驱动器
            import win32api
            drives = win32api.GetLogicalDriveStrings()
            drives = drives.split('\000')[:-1]
            combobox['values'] = drives
            if drives:
                combobox.current(0)
        else:
            # Linux 或 macOS
            combobox['values'] = ["/"]
            combobox.current(0)
    
    def _toggle_scan(self):
        """开始或停止扫描"""
        if self.is_scanning:
            # 停止扫描
            self.is_scanning = False
            self.scan_btn.configure(text="开始扫描")
            self.progress_bar.stop()
            self.progress_bar.configure(mode='indeterminate')
            logging.info("用户停止了扫描")
            messagebox.showinfo("提示", "扫描已停止")
        else:
            # 开始扫描
            drive = self.drive_var.get()
            if not drive:
                messagebox.showwarning("警告", "请选择要扫描的磁盘")
                return
            
            # 清空表格和数据
            for item in self.tree.get_children():
                self.tree.delete(item)
            self.all_images = []
            self.current_page = 1
            
            # 重置Excel
            self._init_excel()
            
            # 显示扫描中
            self.stats_var.set(f"正在扫描 {drive}...")
            self.scan_btn.configure(text="停止扫描")
            self.progress_bar.start()
            
            # 记录日志
            logging.info(f"开始扫描磁盘: {drive}")
            
            # 启动扫描线程
            self.is_scanning = True
            self.scan_thread = threading.Thread(target=self._start_scan, args=(drive,))
            self.scan_thread.daemon = True
            self.scan_thread.start()
    
    def _start_scan(self, drive):
        """在线程中执行扫描任务"""
        try:
            # 扫描磁盘
            self._scan_directory(drive)
            
            # 扫描完成
            self.scan_queue.put(('scan_complete', len(self.all_images)))
            
        except Exception as e:
            self.scan_queue.put(('error', str(e)))
    
    def _scan_directory(self, directory):
        """递归扫描目录中的图片文件"""
        if not self.is_scanning:
            return
            
        try:
            for entry in os.scandir(directory):
                if not self.is_scanning:
                    return
                    
                if entry.is_file():
                    # 检查文件扩展名
                    ext = os.path.splitext(entry.name)[1].lower()
                    if ext in self.IMAGE_EXTS:
                        try:
                            # 获取文件大小
                            size = entry.stat().st_size
                            # 转换为可读格式
                            size_str = self._format_size(size)
                            # 添加到结果列表
                            image_data = (entry.path, entry.name, size_str, size)
                            self.all_images.append(image_data)
                            
                            # 将结果放入队列
                            self.scan_queue.put(('new_image', image_data))
                            
                            # 写入Excel
                            self._write_to_excel(image_data)
                            
                        except Exception as e:
                            logging.warning(f"无法获取文件 {entry.path} 的信息: {str(e)}")
                elif entry.is_dir():
                    # 递归扫描子目录
                    self._scan_directory(entry.path)
        except Exception as e:
            logging.warning(f"无法访问目录 {directory}: {str(e)}")
    
    def _process_queue(self):
        """处理队列中的消息"""
        while not self.scan_queue.empty():
            try:
                msg_type, data = self.scan_queue.get()
                
                if msg_type == 'new_image':
                    # 添加新图片到表格
                    self._add_image_to_table(data)
                    
                elif msg_type == 'scan_complete':
                    # 扫描完成
                    self.is_scanning = False
                    self.scan_btn.configure(text="开始扫描")
                    self.progress_bar.stop()
                    
                    total_files = data
                    self.stats_var.set(f"共扫描到 {total_files} 个图片文件")
                    
                    # 更新分页信息
                    self.total_pages = max(1, (total_files + self.items_per_page - 1) // self.items_per_page)
                    self._update_pagination_buttons()
                    
                    # 启用保存Excel按钮
                    if total_files > 0:
                        self.save_excel_btn.configure(state=tk.NORMAL)
                    
                    logging.info(f"扫描完成，共找到 {total_files} 个图片文件")
                    
                elif msg_type == 'error':
                    # 处理错误
                    self.is_scanning = False
                    self.scan_btn.configure(text="开始扫描")
                    self.progress_bar.stop()
                    messagebox.showerror("错误", f"扫描过程中发生错误: {data}")
                    logging.error(f"扫描过程中发生错误: {data}")
                    
            except queue.Empty:
                pass
        
        # 继续处理队列
        self.root.after(100, self._process_queue)
    
    def _add_image_to_table(self, image_data):
        """将图片添加到表格"""
        path, name, size_str, size = image_data
        index = len(self.all_images)
        
        # 只有当图片在当前页时才显示
        start_idx = (self.current_page - 1) * self.items_per_page + 1
        end_idx = min(start_idx + self.items_per_page - 1, len(self.all_images))
        
        if start_idx <= index <= end_idx:
            # 计算表格中的序号
            display_idx = index - start_idx + 1
            
            # 添加到表格
            tags = ("clickable",) if index % 2 == 0 else ("clickable", "odd")
            self.tree.insert("", tk.END, values=(display_idx, path, name, size_str), tags=tags)
        
        # 更新统计信息
        self.stats_var.set(f"共扫描到 {len(self.all_images)} 个图片文件")
    
    def _format_size(self, size_bytes):
        """将字节大小转换为可读格式"""
        units = ['B', 'KB', 'MB', 'GB', 'TB']
        unit_index = 0
        while size_bytes >= 1024 and unit_index < len(units) - 1:
            size_bytes /= 1024
            unit_index += 1
        return f"{size_bytes:.2f} {units[unit_index]}"
    
    def _display_page(self, page_num):
        """显示指定页的数据"""
        # 清空表格
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 计算显示的项目范围
        start_idx = (page_num - 1) * self.items_per_page
        end_idx = min(start_idx + self.items_per_page, len(self.all_images))
        
        # 按文件大小排序（降序）
        sorted_images = sorted(self.all_images, key=lambda x: x[3], reverse=True)
        
        # 显示当前页的数据
        for i, (path, name, size_str, _) in enumerate(sorted_images[start_idx:end_idx], start=1):
            display_idx = (page_num - 1) * self.items_per_page + i
            tags = ("clickable",) if i % 2 == 0 else ("clickable", "odd")
            self.tree.insert("", tk.END, values=(display_idx, path, name, size_str), tags=tags)
        
        # 设置行样式
        self.tree.tag_configure("clickable", foreground=self.primary_color)
        self.tree.tag_configure("odd", background="#f0f0f0")
        
        # 更新当前页
        self.current_page = page_num
        self.page_var.set(f"第 {page_num} 页，共 {self.total_pages} 页")
        self._update_pagination_buttons()
    
    def _update_pagination_buttons(self):
        """更新分页按钮状态"""
        if self.total_pages <= 1:
            self.first_btn.config(state=tk.DISABLED)
            self.prev_btn.config(state=tk.DISABLED)
            self.next_btn.config(state=tk.DISABLED)
            self.last_btn.config(state=tk.DISABLED)
        else:
            self.first_btn.config(state=tk.NORMAL if self.current_page > 1 else tk.DISABLED)
            self.prev_btn.config(state=tk.NORMAL if self.current_page > 1 else tk.DISABLED)
            self.next_btn.config(state=tk.NORMAL if self.current_page < self.total_pages else tk.DISABLED)
            self.last_btn.config(state=tk.NORMAL if self.current_page < self.total_pages else tk.DISABLED)
    
    def _prev_page(self):
        """显示上一页"""
        if self.current_page > 1:
            self._display_page(self.current_page - 1)
    
    def _next_page(self):
        """显示下一页"""
        if self.current_page < self.total_pages:
            self._display_page(self.current_page + 1)
    
    def _change_page(self, page_num):
        """切换到指定页"""
        if 1 <= page_num <= self.total_pages:
            self._display_page(page_num)
    
    def _on_tree_click(self, event):
        """处理表格点击事件"""
        region = self.tree.identify_region(event.x, event.y)
        if region == "cell":
            column = int(self.tree.identify_column(event.x).replace('#', ''))
            if column == 2:  # 第二列是路径
                item_id = self.tree.identify_row(event.y)
                path = self.tree.item(item_id, "values")[1]  # 获取路径
                directory = os.path.dirname(path)
                try:
                    # 打开文件所在目录
                    if platform.system() == "Windows":
                        os.startfile(directory)
                    elif platform.system() == "Darwin":  # macOS
                        os.system(f'open "{directory}"')
                    else:  # Linux
                        os.system(f'xdg-open "{directory}"')
                    logging.info(f"打开目录: {directory}")
                except Exception as e:
                    logging.error(f"无法打开目录 {directory}: {str(e)}")
                    messagebox.showerror("错误", f"无法打开目录: {str(e)}")
    
    def _show_logs(self):
        """显示日志窗口"""
        log_window = tk.Toplevel(self.root)
        log_window.title("扫描日志")
        log_window.geometry("800x600")
        log_window.minsize(600, 400)
        
        # 创建日志文本区域
        log_text = scrolledtext.ScrolledText(log_window, wrap=tk.WORD, font=(self.font_family, 10))
        log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 读取日志文件
        try:
            with open('image_scan.log', 'r', encoding='utf-8') as f:
                logs = f.read()
                log_text.insert(tk.END, logs)
        except Exception as e:
            log_text.insert(tk.END, f"无法读取日志文件: {str(e)}")
        
        # 使文本区域只读
        log_text.config(state=tk.DISABLED)
        
        # 添加关闭按钮
        close_btn = ttk.Button(log_window, text="关闭", command=log_window.destroy)
        close_btn.pack(pady=10)
    
    def _init_excel(self):
        """初始化Excel工作簿"""
        # 创建新的工作簿和工作表
        self.excel_workbook = Workbook()
        self.excel_sheet = self.excel_workbook.active
        self.excel_sheet.title = "图片扫描结果"
        
        # 设置标题行
        headers = ["序号", "图片完整路径", "文件名称", "文件大小"]
        for col_idx, header in enumerate(headers, 1):
            cell = self.excel_sheet.cell(row=1, column=col_idx)
            cell.value = header
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # 调整列宽
        self.excel_sheet.column_dimensions['A'].width = 8
        self.excel_sheet.column_dimensions['B'].width = 80
        self.excel_sheet.column_dimensions['C'].width = 30
        self.excel_sheet.column_dimensions['D'].width = 15
        
        # 行号从2开始
        self.excel_row = 2
    
    def _write_to_excel(self, image_data):
        """将图片信息写入Excel"""
        if not self.excel_workbook:
            return
            
        path, name, size_str, _ = image_data
        
        # 写入数据
        self.excel_sheet.cell(row=self.excel_row, column=1, value=self.excel_row - 1)
        self.excel_sheet.cell(row=self.excel_row, column=2, value=path)
        self.excel_sheet.cell(row=self.excel_row, column=3, value=name)
        self.excel_sheet.cell(row=self.excel_row, column=4, value=size_str)
        
        # 递增行号
        self.excel_row += 1
    
    def _save_excel(self):
        """保存Excel文件"""
        if not self.excel_workbook or len(self.all_images) == 0:
            messagebox.showinfo("提示", "没有数据可保存")
            return
            
        try:
            # 获取保存路径
            default_filename = f"图片扫描结果_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            file_path = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")],
                initialfile=default_filename
            )
            
            if file_path:
                # 保存文件
                self.excel_workbook.save(file_path)
                messagebox.showinfo("成功", f"Excel文件已保存到: {file_path}")
                logging.info(f"Excel文件保存成功: {file_path}")
        except Exception as e:
            messagebox.showerror("错误", f"保存Excel文件时发生错误: {str(e)}")
            logging.error(f"保存Excel文件时发生错误: {str(e)}")

if __name__ == "__main__":
    try:
        import win32api
    except ImportError:
        print("警告: 缺少win32api模块，Windows系统功能可能受限。请安装pywin32库: pip install pywin32")
    
    # 确保pandas和openpyxl已安装
    try:
        import pandas
        import openpyxl
    except ImportError:
        print("警告: 缺少pandas或openpyxl模块，Excel导出功能可能受限。请安装: pip install pandas openpyxl")
    
    root = tk.Tk()
    app = ImageScannerApp(root)
    root.mainloop()        