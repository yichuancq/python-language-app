import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import logging
import platform
from datetime import datetime
from pathlib import Path
import webbrowser
from tkinter import font
# 这个版本运行正常，且无bug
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
        scan_btn = ttk.Button(
            top_frame, 
            text="开始扫描", 
            command=self._start_scan
        )
        scan_btn.pack(side=tk.LEFT, padx=(0, 10))
        scan_btn.configure(style='Primary.TButton')
        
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
        self.tree.column("大小", width=100, anchor=tk.E)  # 修改为tk.E表示右对齐
        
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
        
    def _update_drive_list(self, combobox):
        """更新可用磁盘列表"""
        if platform.system() == "Windows":
            # 获取所有逻辑驱动器
            import win32api
            drives = win32api.GetLogicalDriveStrings()
            drives = drives.split('\000')[:-1]
            # 过滤掉系统盘
            system_drive = os.environ['SYSTEMDRIVE'] + '\\'
            drives = [d for d in drives if d != system_drive]
            combobox['values'] = drives
            if drives:
                combobox.current(0)
        else:
            # Linux 或 macOS
            combobox['values'] = ["/"]
            combobox.current(0)
    
    def _start_scan(self):
        """开始扫描磁盘"""
        drive = self.drive_var.get()
        if not drive:
            messagebox.showwarning("警告", "请选择要扫描的磁盘")
            return
        
        # 清空表格和数据
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.all_images = []
        self.current_page = 1
        
        # 显示扫描中
        self.stats_var.set(f"正在扫描 {drive}...")
        self.root.update()
        
        # 记录日志
        logging.info(f"开始扫描磁盘: {drive}")
        
        try:
            # 扫描磁盘
            self._scan_directory(drive)
            
            # 更新统计信息
            total_files = len(self.all_images)
            self.stats_var.set(f"共扫描到 {total_files} 个图片文件")
            
            # 更新分页信息
            self.total_pages = max(1, (total_files + self.items_per_page - 1) // self.items_per_page)
            self._update_pagination_buttons()
            
            # 显示第一页
            if total_files > 0:
                self._display_page(1)
                logging.info(f"扫描完成，共找到 {total_files} 个图片文件")
            else:
                logging.info("扫描完成，未找到图片文件")
                messagebox.showinfo("提示", "未找到图片文件")
                
        except Exception as e:
            logging.error(f"扫描过程中发生错误: {str(e)}")
            messagebox.showerror("错误", f"扫描过程中发生错误: {str(e)}")
    
    def _scan_directory(self, directory):
        """递归扫描目录中的图片文件"""
        try:
            for entry in os.scandir(directory):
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
                            self.all_images.append((entry.path, entry.name, size_str, size))
                        except Exception as e:
                            logging.warning(f"无法获取文件 {entry.path} 的信息: {str(e)}")
                elif entry.is_dir():
                    # 递归扫描子目录
                    self._scan_directory(entry.path)
        except Exception as e:
            logging.warning(f"无法访问目录 {directory}: {str(e)}")
    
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

if __name__ == "__main__":
    try:
        import win32api
    except ImportError:
        print("警告: 缺少win32api模块，Windows系统功能可能受限。请安装pywin32库: pip install pywin32")
    
    root = tk.Tk()
    app = ImageScannerApp(root)
    root.mainloop()        