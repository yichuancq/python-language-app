# import tkinter as tk
# from tkinter import filedialog, messagebox, ttk
# import re
# import os
# import json
# import logging
# from datetime import datetime
# from pathlib import Path
# import threading
# import queue
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import re
import os
import json
import logging
from datetime import datetime
from pathlib import Path
import threading
import queue

class RegexSearchTool:
    def __init__(self, root):
        self.root = root
        self.root.title("正则表达式搜索工具")
        self.root.geometry("900x600")
        self.root.minsize(800, 500)
        
        # 设置中文字体
        self.font = ("SimHei", 10)
        
        # 获取当前程序目录
        self.app_dir = Path(__file__).parent if "__file__" in locals() else Path.cwd()
        
        # 创建配置文件路径（用户主目录）
        self.config_path = Path.home() / ".regex_search_config.json"
        
        # 日志目录（当前程序目录）
        self.log_dir = self.app_dir / "regex_search_logs"
        self.log_dir.mkdir(exist_ok=True)
        
        # 加载配置
        self.config = self.load_config()
        
        # 创建线程安全的队列用于日志
        self.log_queue = queue.Queue()
        
        # 设置日志
        self.setup_logging()
        
        # 创建UI
        self.create_widgets()
        
        # 启动日志处理线程
        self.stop_event = threading.Event()
        self.log_thread = threading.Thread(target=self.process_log_queue)
        self.log_thread.daemon = True
        self.log_thread.start()
    
    def load_config(self):
        """加载配置文件"""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logging.error(f"加载配置文件失败: {e}")
        return {"directories": [], "last_directory": ""}
    
    def save_config(self):
        """保存配置文件"""
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logging.error(f"保存配置文件失败: {e}")
    
    def setup_logging(self):
        """设置日志记录"""
        log_file = self.log_dir / f"search_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
        # 创建主日志器
        logger = logging.getLogger()
        logger.setLevel(logging.INFO)
        logger.handlers = []  # 清除所有已存在的处理器
        
        # 创建文件处理器
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        
        # 创建控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # 创建格式化器并添加到处理器
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # 添加处理器到日志器
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        
        # 添加自定义日志处理器将日志输出到UI
        self.ui_log_handler = QueueHandler(self.log_queue)
        self.ui_log_handler.setLevel(logging.INFO)
        logger.addHandler(self.ui_log_handler)
    
    def create_widgets(self):
        """创建UI组件"""
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建顶部框架 - 搜索设置
        top_frame = ttk.LabelFrame(main_frame, text="搜索设置", padding="10")
        top_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 正则表达式输入
        ttk.Label(top_frame, text="正则表达式:", font=self.font).grid(row=0, column=0, sticky=tk.W, pady=5)
        self.regex_var = tk.StringVar(value="AQ1524.*B221M")
        regex_entry = ttk.Entry(top_frame, textvariable=self.regex_var, width=50, font=self.font)
        regex_entry.grid(row=0, column=1, sticky=tk.W, pady=5, padx=5)
        
        # 文件目录选择
        ttk.Label(top_frame, text="报文目录:", font=self.font).grid(row=1, column=0, sticky=tk.W, pady=5)
        
        # 目录选择框架
        dir_frame = ttk.Frame(top_frame)
        dir_frame.grid(row=1, column=1, sticky=tk.W, pady=5, padx=5)
        
        self.dir_var = tk.StringVar(value=self.config.get("last_directory", ""))
        dir_entry = ttk.Entry(dir_frame, textvariable=self.dir_var, width=40, font=self.font)
        dir_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        browse_btn = ttk.Button(dir_frame, text="浏览...", command=self.browse_directory)
        browse_btn.pack(side=tk.LEFT, padx=(5, 0))
        
        # 最近使用的目录下拉菜单
        ttk.Label(top_frame, text="最近目录:", font=self.font).grid(row=2, column=0, sticky=tk.W, pady=5)
        
        recent_dir_frame = ttk.Frame(top_frame)
        recent_dir_frame.grid(row=2, column=1, sticky=tk.W, pady=5, padx=5)
        
        self.recent_dir_var = tk.StringVar()
        recent_dir_combo = ttk.Combobox(recent_dir_frame, textvariable=self.recent_dir_var, width=40, font=self.font)
        recent_dir_combo['values'] = self.config.get("directories", [])
        recent_dir_combo.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        load_btn = ttk.Button(recent_dir_frame, text="加载", command=self.load_recent_directory)
        load_btn.pack(side=tk.LEFT, padx=(5, 0))
        
        # 搜索按钮
        search_btn = ttk.Button(top_frame, text="开始搜索", command=self.start_search)
        search_btn.grid(row=0, column=2, rowspan=3, padx=10, pady=5)
        
        # 创建中间框架 - 进度条
        progress_frame = ttk.Frame(main_frame)
        progress_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.progress_var = tk.DoubleVar()
        progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, maximum=100)
        progress_bar.pack(fill=tk.X)
        
        self.status_var = tk.StringVar(value="就绪")
        status_label = ttk.Label(progress_frame, textvariable=self.status_var, font=self.font)
        status_label.pack(anchor=tk.W)
        
        # 创建底部框架 - 搜索结果
        bottom_frame = ttk.LabelFrame(main_frame, text="搜索结果", padding="10")
        bottom_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建结果表格
        columns = ("文件路径", "行号", "匹配内容")
        self.result_tree = ttk.Treeview(bottom_frame, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.result_tree.heading(col, text=col)
            self.result_tree.column(col, width=200, anchor=tk.W)
        
        # 调整列宽
        self.result_tree.column("文件路径", width=400)
        self.result_tree.column("行号", width=80)
        self.result_tree.column("匹配内容", width=300)
        
        # 添加滚动条
        scrollbar_y = ttk.Scrollbar(bottom_frame, orient=tk.VERTICAL, command=self.result_tree.yview)
        scrollbar_x = ttk.Scrollbar(bottom_frame, orient=tk.HORIZONTAL, command=self.result_tree.xview)
        self.result_tree.configure(yscroll=scrollbar_y.set, xscroll=scrollbar_x.set)
        
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.result_tree.pack(fill=tk.BOTH, expand=True)
        
        # 统计信息
        stats_frame = ttk.Frame(bottom_frame)
        stats_frame.pack(fill=tk.X, pady=5)
        
        self.stats_var = tk.StringVar(value="匹配数: 0 | 处理文件数: 0 | 耗时: 0秒")
        stats_label = ttk.Label(stats_frame, textvariable=self.stats_var, font=self.font)
        stats_label.pack(anchor=tk.W)
        
        # 日志目录信息
        log_dir_frame = ttk.Frame(bottom_frame)
        log_dir_frame.pack(fill=tk.X, pady=5)
        
        self.log_dir_var = tk.StringVar(value=f"日志目录: {self.log_dir}")
        log_dir_label = ttk.Label(log_dir_frame, textvariable=self.log_dir_var, font=self.font)
        log_dir_label.pack(anchor=tk.W)
        
        # 打开日志目录按钮
        open_log_btn = ttk.Button(log_dir_frame, text="打开日志目录", command=self.open_log_directory)
        open_log_btn.pack(anchor=tk.E, pady=2)
        
        # 配置样式
        style = ttk.Style()
        style.configure('Accent.TButton', font=self.font, foreground='white', background='#3B82F6')
        style.configure('TLabel', font=self.font)
        style.configure('TButton', font=self.font)
        style.configure('TEntry', font=self.font)
        style.configure('TCombobox', font=self.font)
        style.configure('Treeview', font=self.font)
        style.configure('Treeview.Heading', font=self.font)
    
    def browse_directory(self):
        """浏览并选择目录"""
        directory = filedialog.askdirectory()
        if directory:
            self.dir_var.set(directory)
            
            # 更新最近使用的目录
            directories = self.config.get("directories", [])
            if directory in directories:
                directories.remove(directory)
            directories.insert(0, directory)
            
            # 限制最多保存10个目录
            if len(directories) > 10:
                directories = directories[:10]
                
            self.config["directories"] = directories
            self.config["last_directory"] = directory
            self.save_config()
    
    def load_recent_directory(self):
        """加载最近使用的目录"""
        directory = self.recent_dir_var.get()
        if directory and os.path.isdir(directory):
            self.dir_var.set(directory)
    
    def start_search(self):
        """开始搜索"""
        regex_pattern = self.regex_var.get()
        directory = self.dir_var.get()
        
        # 验证输入
        if not regex_pattern:
            messagebox.showerror("错误", "请输入正则表达式")
            return
            
        if not directory or not os.path.isdir(directory):
            messagebox.showerror("错误", "请选择有效的目录")
            return
            
        # 清空结果
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)
            
        # 更新配置
        self.config["last_directory"] = directory
        self.save_config()
        
        # 在新线程中执行搜索
        self.search_thread = threading.Thread(target=self.perform_search, args=(regex_pattern, directory))
        self.search_thread.daemon = True
        self.search_thread.start()
    
    def perform_search(self, regex_pattern, directory):
        """执行搜索操作"""
        try:
            # 编译正则表达式
            regex = re.compile(regex_pattern)
            
            # 获取所有文件
            file_paths = []
            for root, _, files in os.walk(directory):
                for file in files:
                    file_paths.append(os.path.join(root, file))
            
            total_files = len(file_paths)
            if total_files == 0:
                logging.info(f"在目录 {directory} 中未找到文件")
                self.update_status("搜索完成，未找到文件", 100)
                self.update_stats(0, total_files, 0)
                return
            
            # 开始搜索
            start_time = datetime.now()
            match_count = 0
            
            logging.info(f"开始搜索: 正则表达式='{regex_pattern}', 目录='{directory}'")
            self.update_status(f"开始搜索... 找到 {total_files} 个文件", 0)
            
            # 处理每个文件
            for i, file_path in enumerate(file_paths):
                try:
                    # 更新进度
                    progress = (i / total_files) * 100
                    self.update_status(f"正在处理文件 {i+1}/{total_files}: {os.path.basename(file_path)}", progress)
                    
                    # 读取文件内容
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        lines = f.readlines()
                    
                    # 搜索匹配项
                    for line_num, line in enumerate(lines, 1):
                        if regex.search(line):
                            match_count += 1
                            self.add_result(file_path, line_num, line.strip())
                            logging.info(f"找到匹配项 - 文件: {file_path}, 行号: {line_num}, 内容: {line.strip()}")
                except Exception as e:
                    logging.error(f"处理文件 {file_path} 时出错: {e}")
            
            # 计算耗时
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            # 更新状态
            if match_count > 0:
                logging.info(f"搜索完成 - 找到 {match_count} 个匹配项，处理了 {total_files} 个文件，耗时 {duration:.2f} 秒")
                self.update_status(f"搜索完成 - 找到 {match_count} 个匹配项", 100)
            else:
                logging.info(f"搜索完成 - 未找到匹配项，处理了 {total_files} 个文件，耗时 {duration:.2f} 秒")
                self.update_status("搜索完成 - 未找到匹配项", 100)
            
            # 更新统计信息
            self.update_stats(match_count, total_files, duration)
        except Exception as e:
            logging.error(f"搜索过程中发生错误: {e}")
            self.update_status("搜索过程中发生错误", 100)
    
    def add_result(self, file_path, line_num, content):
        """添加搜索结果到表格"""
        self.root.after(0, lambda: self.result_tree.insert("", tk.END, values=(file_path, line_num, content)))
    
    def update_status(self, message, progress):
        """更新状态信息和进度条"""
        self.root.after(0, lambda: self.status_var.set(message))
        self.root.after(0, lambda: self.progress_var.set(progress))
    
    def update_stats(self, match_count, file_count, duration):
        """更新统计信息"""
        self.root.after(0, lambda: self.stats_var.set(f"匹配数: {match_count} | 处理文件数: {file_count} | 耗时: {duration:.2f}秒"))
    
    def process_log_queue(self):
        """处理日志队列"""
        while not self.stop_event.is_set():
            try:
                record = self.log_queue.get(block=True, timeout=0.1)
                # 这里可以添加将日志显示到UI的代码
                self.log_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Error in log thread: {e}")
    
    def open_log_directory(self):
        """打开日志目录"""
        try:
            if os.name == 'nt':  # Windows
                os.startfile(self.log_dir)
            elif os.name == 'posix':  # macOS/Linux
                os.system(f'open "{self.log_dir}"')
            else:
                messagebox.showinfo("信息", f"日志目录: {self.log_dir}")
        except Exception as e:
            messagebox.showerror("错误", f"无法打开日志目录: {e}")

class QueueHandler(logging.Handler):
    """日志处理器，将日志记录发送到队列"""
    def __init__(self, log_queue):
        super().__init__()
        self.log_queue = log_queue
    
    def emit(self, record):
        self.log_queue.put(record)

if __name__ == "__main__":
    root = tk.Tk()
    app = RegexSearchTool(root)
    root.mainloop()        
# class RegexSearchTool:
#     def __init__(self, root):
#         self.root = root
#         self.root.title("正则表达式搜索工具")
#         self.root.geometry("900x600")
#         self.root.minsize(800, 500)
        
#         # 设置中文字体
#         self.font = ("SimHei", 10)
        
#         # 创建配置文件路径
#         self.config_path = Path.home() / ".regex_search_config.json"
#         self.log_dir = Path.home() / "regex_search_logs"
#         self.log_dir.mkdir(exist_ok=True)
        
#         # 加载配置
#         self.config = self.load_config()
        
#         # 创建线程安全的队列用于日志
#         self.log_queue = queue.Queue()
        
#         # 设置日志
#         self.setup_logging()
        
#         # 创建UI
#         self.create_widgets()
        
#         # 启动日志处理线程
#         self.stop_event = threading.Event()
#         self.log_thread = threading.Thread(target=self.process_log_queue)
#         self.log_thread.daemon = True
#         self.log_thread.start()
    
#     def load_config(self):
#         """加载配置文件"""
#         if self.config_path.exists():
#             try:
#                 with open(self.config_path, 'r', encoding='utf-8') as f:
#                     return json.load(f)
#             except Exception as e:
#                 logging.error(f"加载配置文件失败: {e}")
#         return {"directories": [], "last_directory": ""}
    
#     def save_config(self):
#         """保存配置文件"""
#         try:
#             with open(self.config_path, 'w', encoding='utf-8') as f:
#                 json.dump(self.config, f, ensure_ascii=False, indent=2)
#         except Exception as e:
#             logging.error(f"保存配置文件失败: {e}")
    
#     def setup_logging(self):
#         """设置日志记录"""
#         log_file = self.log_dir / f"search_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
#         # 创建主日志器
#         logger = logging.getLogger()
#         logger.setLevel(logging.INFO)
#         logger.handlers = []  # 清除所有已存在的处理器
        
#         # 创建文件处理器
#         file_handler = logging.FileHandler(log_file, encoding='utf-8')
#         file_handler.setLevel(logging.INFO)
        
#         # 创建控制台处理器
#         console_handler = logging.StreamHandler()
#         console_handler.setLevel(logging.INFO)
        
#         # 创建格式化器并添加到处理器
#         formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
#         file_handler.setFormatter(formatter)
#         console_handler.setFormatter(formatter)
        
#         # 添加处理器到日志器
#         logger.addHandler(file_handler)
#         logger.addHandler(console_handler)
        
#         # 添加自定义日志处理器将日志输出到UI
#         self.ui_log_handler = QueueHandler(self.log_queue)
#         self.ui_log_handler.setLevel(logging.INFO)
#         logger.addHandler(self.ui_log_handler)
    
#     def create_widgets(self):
#         """创建UI组件"""
#         # 创建主框架
#         main_frame = ttk.Frame(self.root, padding="10")
#         main_frame.pack(fill=tk.BOTH, expand=True)
        
#         # 创建顶部框架 - 搜索设置
#         top_frame = ttk.LabelFrame(main_frame, text="搜索设置", padding="10")
#         top_frame.pack(fill=tk.X, pady=(0, 10))
        
#         # 正则表达式输入
#         ttk.Label(top_frame, text="正则表达式:", font=self.font).grid(row=0, column=0, sticky=tk.W, pady=5)
#         self.regex_var = tk.StringVar(value="AQ1524.*B221M")
#         regex_entry = ttk.Entry(top_frame, textvariable=self.regex_var, width=50, font=self.font)
#         regex_entry.grid(row=0, column=1, sticky=tk.W, pady=5, padx=5)
        
#         # 文件目录选择
#         ttk.Label(top_frame, text="报文目录:", font=self.font).grid(row=1, column=0, sticky=tk.W, pady=5)
        
#         # 目录选择框架
#         dir_frame = ttk.Frame(top_frame)
#         dir_frame.grid(row=1, column=1, sticky=tk.W, pady=5, padx=5)
        
#         self.dir_var = tk.StringVar(value=self.config.get("last_directory", ""))
#         dir_entry = ttk.Entry(dir_frame, textvariable=self.dir_var, width=40, font=self.font)
#         dir_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
#         browse_btn = ttk.Button(dir_frame, text="浏览...", command=self.browse_directory)
#         browse_btn.pack(side=tk.LEFT, padx=(5, 0))
        
#         # 最近使用的目录下拉菜单
#         ttk.Label(top_frame, text="最近目录:", font=self.font).grid(row=2, column=0, sticky=tk.W, pady=5)
        
#         recent_dir_frame = ttk.Frame(top_frame)
#         recent_dir_frame.grid(row=2, column=1, sticky=tk.W, pady=5, padx=5)
        
#         self.recent_dir_var = tk.StringVar()
#         recent_dir_combo = ttk.Combobox(recent_dir_frame, textvariable=self.recent_dir_var, width=40, font=self.font)
#         recent_dir_combo['values'] = self.config.get("directories", [])
#         recent_dir_combo.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
#         load_btn = ttk.Button(recent_dir_frame, text="加载", command=self.load_recent_directory)
#         load_btn.pack(side=tk.LEFT, padx=(5, 0))
        
#         # 搜索按钮
#         search_btn = ttk.Button(top_frame, text="开始搜索", command=self.start_search, style='Accent.TButton')
#         search_btn.grid(row=0, column=2, rowspan=3, padx=10, pady=5)
        
#         # 创建中间框架 - 进度条
#         progress_frame = ttk.Frame(main_frame)
#         progress_frame.pack(fill=tk.X, pady=(0, 10))
        
#         self.progress_var = tk.DoubleVar()
#         progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, maximum=100)
#         progress_bar.pack(fill=tk.X)
        
#         self.status_var = tk.StringVar(value="就绪")
#         status_label = ttk.Label(progress_frame, textvariable=self.status_var, font=self.font)
#         status_label.pack(anchor=tk.W)
        
#         # 创建底部框架 - 搜索结果
#         bottom_frame = ttk.LabelFrame(main_frame, text="搜索结果", padding="10")
#         bottom_frame.pack(fill=tk.BOTH, expand=True)
        
#         # 创建结果表格
#         columns = ("文件路径", "行号", "匹配内容")
#         self.result_tree = ttk.Treeview(bottom_frame, columns=columns, show="headings", height=15)
        
#         for col in columns:
#             self.result_tree.heading(col, text=col)
#             self.result_tree.column(col, width=200, anchor=tk.W)
        
#         # 调整列宽
#         self.result_tree.column("文件路径", width=400)
#         self.result_tree.column("行号", width=80)
#         self.result_tree.column("匹配内容", width=300)
        
#         # 添加滚动条
#         scrollbar_y = ttk.Scrollbar(bottom_frame, orient=tk.VERTICAL, command=self.result_tree.yview)
#         scrollbar_x = ttk.Scrollbar(bottom_frame, orient=tk.HORIZONTAL, command=self.result_tree.xview)
#         self.result_tree.configure(yscroll=scrollbar_y.set, xscroll=scrollbar_x.set)
        
#         scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
#         scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
#         self.result_tree.pack(fill=tk.BOTH, expand=True)
        
#         # 统计信息
#         stats_frame = ttk.Frame(bottom_frame)
#         stats_frame.pack(fill=tk.X, pady=5)
        
#         self.stats_var = tk.StringVar(value="匹配数: 0 | 处理文件数: 0 | 耗时: 0秒")
#         stats_label = ttk.Label(stats_frame, textvariable=self.stats_var, font=self.font)
#         stats_label.pack(anchor=tk.W)
        
#         # 配置样式
#         style = ttk.Style()
#         style.configure('Accent.TButton', font=self.font, foreground='white', background='#3B82F6')
#         style.configure('TLabel', font=self.font)
#         style.configure('TButton', font=self.font)
#         style.configure('TEntry', font=self.font)
#         style.configure('TCombobox', font=self.font)
#         style.configure('Treeview', font=self.font)
#         style.configure('Treeview.Heading', font=self.font)
    
#     def browse_directory(self):
#         """浏览并选择目录"""
#         directory = filedialog.askdirectory()
#         if directory:
#             self.dir_var.set(directory)
            
#             # 更新最近使用的目录
#             directories = self.config.get("directories", [])
#             if directory in directories:
#                 directories.remove(directory)
#             directories.insert(0, directory)
            
#             # 限制最多保存10个目录
#             if len(directories) > 10:
#                 directories = directories[:10]
                
#             self.config["directories"] = directories
#             self.config["last_directory"] = directory
#             self.save_config()
    
#     def load_recent_directory(self):
#         """加载最近使用的目录"""
#         directory = self.recent_dir_var.get()
#         if directory and os.path.isdir(directory):
#             self.dir_var.set(directory)
    
#     def start_search(self):
#         """开始搜索"""
#         regex_pattern = self.regex_var.get()
#         directory = self.dir_var.get()
        
#         # 验证输入
#         if not regex_pattern:
#             messagebox.showerror("错误", "请输入正则表达式")
#             return
            
#         if not directory or not os.path.isdir(directory):
#             messagebox.showerror("错误", "请选择有效的目录")
#             return
            
#         # 清空结果
#         for item in self.result_tree.get_children():
#             self.result_tree.delete(item)
            
#         # 更新配置
#         self.config["last_directory"] = directory
#         self.save_config()
        
#         # 在新线程中执行搜索
#         self.search_thread = threading.Thread(target=self.perform_search, args=(regex_pattern, directory))
#         self.search_thread.daemon = True
#         self.search_thread.start()
    
#     def perform_search(self, regex_pattern, directory):
#         """执行搜索操作"""
#         try:
#             # 编译正则表达式
#             regex = re.compile(regex_pattern)
            
#             # 获取所有文件
#             file_paths = []
#             for root, _, files in os.walk(directory):
#                 for file in files:
#                     file_paths.append(os.path.join(root, file))
            
#             total_files = len(file_paths)
#             if total_files == 0:
#                 logging.info(f"在目录 {directory} 中未找到文件")
#                 self.update_status("搜索完成，未找到文件", 100)
#                 self.update_stats(0, total_files, 0)
#                 return
            
#             # 开始搜索
#             start_time = datetime.now()
#             match_count = 0
            
#             logging.info(f"开始搜索: 正则表达式='{regex_pattern}', 目录='{directory}'")
#             self.update_status(f"开始搜索... 找到 {total_files} 个文件", 0)
            
#             # 处理每个文件
#             for i, file_path in enumerate(file_paths):
#                 try:
#                     # 更新进度
#                     progress = (i / total_files) * 100
#                     self.update_status(f"正在处理文件 {i+1}/{total_files}: {os.path.basename(file_path)}", progress)
                    
#                     # 读取文件内容
#                     with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
#                         lines = f.readlines()
                    
#                     # 搜索匹配项
#                     for line_num, line in enumerate(lines, 1):
#                         if regex.search(line):
#                             match_count += 1
#                             self.add_result(file_path, line_num, line.strip())
#                             logging.info(f"找到匹配项 - 文件: {file_path}, 行号: {line_num}, 内容: {line.strip()}")
#                 except Exception as e:
#                     logging.error(f"处理文件 {file_path} 时出错: {e}")
            
#             # 计算耗时
#             end_time = datetime.now()
#             duration = (end_time - start_time).total_seconds()
            
#             # 更新状态
#             if match_count > 0:
#                 logging.info(f"搜索完成 - 找到 {match_count} 个匹配项，处理了 {total_files} 个文件，耗时 {duration:.2f} 秒")
#                 self.update_status(f"搜索完成 - 找到 {match_count} 个匹配项", 100)
#             else:
#                 logging.info(f"搜索完成 - 未找到匹配项，处理了 {total_files} 个文件，耗时 {duration:.2f} 秒")
#                 self.update_status("搜索完成 - 未找到匹配项", 100)
            
#             # 更新统计信息
#             self.update_stats(match_count, total_files, duration)
#         except Exception as e:
#             logging.error(f"搜索过程中发生错误: {e}")
#             self.update_status("搜索过程中发生错误", 100)
    
#     def add_result(self, file_path, line_num, content):
#         """添加搜索结果到表格"""
#         self.root.after(0, lambda: self.result_tree.insert("", tk.END, values=(file_path, line_num, content)))
    
#     def update_status(self, message, progress):
#         """更新状态信息和进度条"""
#         self.root.after(0, lambda: self.status_var.set(message))
#         self.root.after(0, lambda: self.progress_var.set(progress))
    
#     def update_stats(self, match_count, file_count, duration):
#         """更新统计信息"""
#         self.root.after(0, lambda: self.stats_var.set(f"匹配数: {match_count} | 处理文件数: {file_count} | 耗时: {duration:.2f}秒"))
    
#     def process_log_queue(self):
#         """处理日志队列"""
#         while not self.stop_event.is_set():
#             try:
#                 record = self.log_queue.get(block=True, timeout=0.1)
#                 # 这里可以添加将日志显示到UI的代码
#                 self.log_queue.task_done()
#             except queue.Empty:
#                 continue
#             except Exception as e:
#                 print(f"Error in log thread: {e}")

# class QueueHandler(logging.Handler):
#     """日志处理器，将日志记录发送到队列"""
#     def __init__(self, log_queue):
#         super().__init__()
#         self.log_queue = log_queue
    
#     def emit(self, record):
#         self.log_queue.put(record)

# if __name__ == "__main__":
#     root = tk.Tk()
#     app = RegexSearchTool(root)
#     root.mainloop()        