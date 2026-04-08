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
from openpyxl import Workbook, styles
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
        
        self.font_family = "SimHei" if platform.system() == "Windows" else "WenQuanYi Micro Hei"
        self.primary_color = "#4A6FA5"
        self.IMAGE_EXTS = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.tif', '.webp', '.svg', '.heic']
        self.all_images = []
        self.current_page = 1
        self.items_per_page = 50
        self.total_pages = 1
        self.is_scanning = False
        self.scan_queue = queue.Queue()
        self.excel_workbook = None
        self.excel_row = 2
        
        self._create_ui()
        self.root.after(100, self._process_queue)

    def _create_ui(self):
        # 配置样式
        self.style = ttk.Style()
        self.style.configure('TButton', font=(self.font_family, 10), padding=5)
        self.style.configure('TLabel', font=(self.font_family, 10))
        self.style.configure('TFrame', background='#F0F0F0')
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
            command=self._toggle_scan,
            style='Primary.TButton'
        )
        self.scan_btn.pack(side=tk.LEFT, padx=(0, 10))
        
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
        self.tree.column("大小", width=100, anchor=tk.E)
        
        self.tree.heading("#", text="#")
        self.tree.heading("路径", text="图片完整路径")
        self.tree.heading("文件名", text="文件名称")
        self.tree.heading("大小", text="文件大小")
        
        # 添加垂直滚动条
        scrollbar_y = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar_y.set)
        
        # 添加水平滚动条
        scrollbar_x = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(xscroll=scrollbar_x.set)
        
        # 放置表格和滚动条 - 使用网格布局以确保正确排列
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar_y.grid(row=0, column=1, sticky="ns")
        scrollbar_x.grid(row=1, column=0, sticky="ew")
        
        # 配置表格框架的权重，使其能够正确扩展
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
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
        
        # 更新分页按钮状态
        self._update_pagination_buttons()
    
    def _update_drive_list(self, combobox):
        """更新可用磁盘列表"""
        if platform.system() == "Windows":
            try:
                import win32api
                drives = win32api.GetLogicalDriveStrings()
                drives = drives.split('\000')[:-1]
                combobox['values'] = drives
                if drives:
                    combobox.current(0)
            except ImportError:
                combobox['values'] = ["C:\\"]
                combobox.current(0)
        else:
            combobox['values'] = ["/"]
            combobox.current(0)
    
    def _toggle_scan(self):
        """开始或停止扫描"""
        if self.is_scanning:
            self.is_scanning = False
            self.scan_btn.configure(text="开始扫描")
            logging.info(f"用户手动停止扫描")
            return
        
        drive = self.drive_var.get()
        if not drive:
            messagebox.showwarning("警告", "请选择要扫描的磁盘")
            return
        
        # 记录扫描开始日志
        logging.info(f"开始扫描磁盘: {drive}")
        
        # 重置状态
        self.all_images.clear()
        self.tree.delete(*self.tree.get_children())
        self.current_page = 1
        self.total_pages = 1
        self.stats_var.set(f"共扫描到 0 个图片文件")
        self.page_var.set(f"第 1 页，共 1 页")
        self._update_pagination_buttons()
        self._init_excel()
        
        # 开始扫描
        self.is_scanning = True
        self.scan_btn.configure(text="停止扫描")
        self.save_excel_btn.configure(state=tk.DISABLED)
        threading.Thread(target=self._scan_disk, args=(drive,), daemon=True).start()
    
    def _scan_disk(self, root_dir):
        """扫描指定目录中的所有图片文件，优先扫描用户文件并忽略系统目录"""
        # Windows系统下的系统目录列表
        WINDOWS_SYSTEM_DIRS = {
            'Windows', '$Recycle.Bin', 'System Volume Information', 
            'Program Files', 'Program Files (x86)', 'ProgramData'
        }
        
        # 用户目录列表（优先扫描）
        USER_DIRS = ['Documents', 'Downloads', 'Pictures', 'Desktop', 'Videos']
        
        try:
            # 标准化根目录路径，确保以反斜杠结尾
            if platform.system() == "Windows" and not root_dir.endswith('\\'):
                root_dir += '\\'
                
            logging.info(f"开始扫描目录: {root_dir}")
            
            # 如果是Windows系统，构建完整的用户目录路径
            if platform.system() == "Windows":
                user_path = os.path.expanduser("~")
                user_dirs_full = [os.path.join(user_path, d) for d in USER_DIRS]
                
                # 检查用户是否选择了某个用户目录
                user_dir_selected = False
                for user_dir in user_dirs_full:
                    if not self.is_scanning:
                        break
                    # 确保路径比较的一致性
                    user_dir_normalized = os.path.normcase(os.path.normpath(user_dir))
                    root_dir_normalized = os.path.normcase(os.path.normpath(root_dir))
                    
                    if root_dir_normalized.startswith(user_dir_normalized):
                        user_dir_selected = True
                        logging.info(f"扫描用户目录: {user_dir}")
                        self._scan_directory(root_dir, WINDOWS_SYSTEM_DIRS)
                        break
                
                # 如果用户选择的是根目录或其他目录，则继续扫描其他目录
                if not user_dir_selected:
                    for dirpath, dirnames, filenames in os.walk(root_dir, followlinks=True):
                        if not self.is_scanning:
                            break
                            
                        # 跳过系统目录（Windows系统下）
                        if platform.system() == "Windows":
                            dir_basename = os.path.basename(dirpath)
                            if dir_basename in WINDOWS_SYSTEM_DIRS:
                                # 跳过当前目录及其子目录
                                dirnames[:] = []
                                continue
                                
                        # 处理当前目录中的文件
                        for filename in filenames:
                            if not self.is_scanning:
                                break
                            ext = os.path.splitext(filename)[1].lower()
                            if ext in self.IMAGE_EXTS:
                                file_path = os.path.join(dirpath, filename)
                                try:
                                    size = os.path.getsize(file_path)
                                    size_str = self._format_size(size)
                                    self.scan_queue.put((file_path, filename, size_str, size))
                                    self._write_to_excel(file_path, filename, size_str)
                                    logging.info(f"找到图片: {filename}, 大小: {size_str}, 路径: {file_path}")
                                except Exception as e:
                                    logging.warning(f"读取文件 {file_path} 失败: {str(e)}")
            else:
                # 非Windows系统直接扫描整个目录
                for dirpath, dirnames, filenames in os.walk(root_dir, followlinks=True):
                    if not self.is_scanning:
                        break
                        
                    # 处理当前目录中的文件
                    for filename in filenames:
                        if not self.is_scanning:
                            break
                        ext = os.path.splitext(filename)[1].lower()
                        if ext in self.IMAGE_EXTS:
                            file_path = os.path.join(dirpath, filename)
                            try:
                                size = os.path.getsize(file_path)
                                size_str = self._format_size(size)
                                self.scan_queue.put((file_path, filename, size_str, size))
                                self._write_to_excel(file_path, filename, size_str)
                                logging.info(f"找到图片: {filename}, 大小: {size_str}, 路径: {file_path}")
                            except Exception as e:
                                logging.warning(f"读取文件 {file_path} 失败: {str(e)}")
        except Exception as e:
            logging.error(f"扫描目录 {root_dir} 失败: {str(e)}")
        
        self.scan_queue.put(None)  # 扫描完成标记
    
    def _scan_directory(self, directory, system_dirs):
        """递归扫描指定目录中的所有图片文件，忽略系统目录"""
        try:
            for dirpath, dirnames, filenames in os.walk(directory, followlinks=True):
                if not self.is_scanning:
                    break
                    
                # 跳过系统目录（Windows系统下）
                if platform.system() == "Windows":
                    dir_basename = os.path.basename(dirpath)
                    if dir_basename in system_dirs:
                        # 跳过当前目录及其子目录
                        dirnames[:] = []
                        continue
                        
                # 处理当前目录中的文件
                for filename in filenames:
                    if not self.is_scanning:
                        break
                    ext = os.path.splitext(filename)[1].lower()
                    if ext in self.IMAGE_EXTS:
                        file_path = os.path.join(dirpath, filename)
                        try:
                            size = os.path.getsize(file_path)
                            size_str = self._format_size(size)
                            self.scan_queue.put((file_path, filename, size_str, size))
                            self._write_to_excel(file_path, filename, size_str)
                            logging.info(f"找到图片: {filename}, 大小: {size_str}, 路径: {file_path}")
                        except Exception as e:
                            logging.warning(f"读取文件 {file_path} 失败: {str(e)}")
        except Exception as e:
            logging.warning(f"扫描目录 {directory} 失败: {str(e)}")
    
    def _process_queue(self):
        """处理队列中的消息"""
        while not self.scan_queue.empty():
            item = self.scan_queue.get()
            if item is None:
                self._scan_complete()
                return
            
            file_path, filename, size_str, size = item
            self.all_images.append((file_path, filename, size_str, size))
            self._update_table_immediately(file_path, filename, size_str)
            self.stats_var.set(f"共扫描到 {len(self.all_images)} 个图片文件")
            self._update_pagination()
        
        self.root.after(100, self._process_queue)
    
    def _update_table_immediately(self, path, name, size_str):
        """立即更新表格显示（用于实时添加）"""
        # 确保当前页是第一页，以便实时显示新找到的图片
        if self.current_page != 1:
            self.current_page = 1
            self._display_page(1)
            return
            
        current_start = (self.current_page - 1) * self.items_per_page + 1
        current_end = current_start + self.items_per_page - 1
        index = len(self.all_images)  # 新图片索引（从1开始）
        
        if current_start <= index <= current_end:
            display_idx = index - (current_start - 1) + 1  # 表格序号从1开始
            tags = ("clickable", "odd" if index % 2 else "")
            self.tree.insert("", tk.END, values=(display_idx, path, name, size_str), tags=tags)
    
    def _update_pagination(self):
        """更新分页信息"""
        total = len(self.all_images)
        self.total_pages = max(1, (total + self.items_per_page - 1) // self.items_per_page)
        self.page_var.set(f"第 {self.current_page} 页，共 {self.total_pages} 页")
        self._update_pagination_buttons()
    
    def _display_page(self, page_num):
        """显示指定页的数据"""
        if page_num < 1 or page_num > self.total_pages:
            return
            
        self.current_page = page_num
        self.tree.delete(*self.tree.get_children())
        
        start_idx = (page_num - 1) * self.items_per_page
        end_idx = start_idx + self.items_per_page
        page_data = self.all_images[start_idx:end_idx]
        
        for idx, (path, name, size_str, _) in enumerate(page_data, start=1):
            tags = ("clickable", "odd" if (start_idx + idx) % 2 else "")
            self.tree.insert("", tk.END, values=(idx, path, name, size_str), tags=tags)
        
        self._update_pagination()  # 更新分页标签和按钮状态
    
    def _update_pagination_buttons(self):
        """更新分页按钮状态"""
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
        self._display_page(page_num)
    
    def _on_tree_click(self, event):
        """处理表格点击事件"""
        region = self.tree.identify_region(event.x, event.y)
        if region == "cell":
            column = int(self.tree.identify_column(event.x).replace('#', ''))
            if column == 2:  # 路径列
                item_id = self.tree.identify_row(event.y)
                path = self.tree.item(item_id, "values")[1]
                try:
                    if platform.system() == "Windows":
                        os.startfile(os.path.dirname(path))
                    elif platform.system() == "Darwin":
                        os.system(f'open "{os.path.dirname(path)}"')
                    else:
                        os.system(f'xdg-open "{os.path.dirname(path)}"')
                except Exception as e:
                    messagebox.showerror("错误", f"无法打开目录: {str(e)}")
    
    def _init_excel(self):
        """初始化Excel工作簿"""
        self.excel_workbook = Workbook()
        self.excel_sheet = self.excel_workbook.active
        self.excel_sheet.title = "图片扫描结果"
        
        # 设置标题行
        headers = ["序号", "图片完整路径", "文件名称", "文件大小"]
        for col_idx, header in enumerate(headers, 1):
            cell = self.excel_sheet.cell(row=1, column=col_idx)
            cell.value = header
            cell.font = styles.Font(bold=True)
        
        # 调整列宽
        self.excel_sheet.column_dimensions['A'].width = 8
        self.excel_sheet.column_dimensions['B'].width = 80
        self.excel_sheet.column_dimensions['C'].width = 30
        self.excel_sheet.column_dimensions['D'].width = 15
        
        self.excel_row = 2
    
    def _write_to_excel(self, path, name, size_str):
        """将图片信息写入Excel"""
        if not self.excel_workbook:
            return
            
        self.excel_sheet.cell(row=self.excel_row, column=1, value=self.excel_row - 1)
        self.excel_sheet.cell(row=self.excel_row, column=2, value=path)
        self.excel_sheet.cell(row=self.excel_row, column=3, value=name)
        self.excel_sheet.cell(row=self.excel_row, column=4, value=size_str)
        
        self.excel_row += 1
    
    def _save_excel(self):
        """保存Excel文件"""
        if not self.excel_workbook or len(self.all_images) == 0:
            messagebox.showinfo("提示", "没有数据可保存")
            return
            
        try:
            default_filename = f"图片扫描结果_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            file_path = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")],
                initialfile=default_filename
            )
            
            if file_path:
                self.excel_workbook.save(file_path)
                messagebox.showinfo("成功", f"Excel文件已保存到: {file_path}")
        except Exception as e:
            messagebox.showerror("错误", f"保存Excel文件时发生错误: {str(e)}")
    
    def _show_logs(self):
        """显示日志窗口"""
        log_window = tk.Toplevel(self.root)
        log_window.title("扫描日志")
        log_window.geometry("800x600")
        
        log_text = scrolledtext.ScrolledText(log_window, wrap=tk.WORD, font=(self.font_family, 10))
        log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        try:
            with open('image_scan.log', 'r', encoding='utf-8') as f:
                logs = f.read()
                log_text.insert(tk.END, logs)
        except Exception as e:
            log_text.insert(tk.END, f"无法读取日志文件: {str(e)}")
        
        log_text.config(state=tk.DISABLED)
        
        close_btn = ttk.Button(log_window, text="关闭", command=log_window.destroy)
        close_btn.pack(pady=10)
    
    def _scan_complete(self):
        """扫描完成处理"""
        self.is_scanning = False
        self.scan_btn.configure(text="开始扫描")
        
        if len(self.all_images) > 0:
            self.save_excel_btn.configure(state=tk.NORMAL)
            messagebox.showinfo("完成", f"扫描完成，共找到 {len(self.all_images)} 个图片文件")
        else:
            messagebox.showinfo("完成", "扫描完成，但未找到任何图片文件")
    
    def _format_size(self, size_bytes):
        """格式化文件大小"""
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