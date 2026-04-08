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
        
        self.font = ("SimHei", 10)
        self.app_dir = Path(__file__).parent if "__file__" in locals() else Path.cwd()
        self.log_dir = self.app_dir / "regex_search_logs"
        self.log_dir.mkdir(exist_ok=True)
        
        self.log_queue = queue.Queue()
        self.setup_logging()
        
        # 添加正则配置文件路径显示
        self.reg_config_path = self.app_dir / "regCfg.txt"
        self.reg_config_var = tk.StringVar(value=f"正则配置文件: {self.reg_config_path}")
        
        self.create_widgets()
        self.stop_event = threading.Event()
        self.log_thread = threading.Thread(target=self.process_log_queue)
        self.log_thread.daemon = True
        self.log_thread.start()
    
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
        
        # 正则配置文件路径显示
        reg_config_label = ttk.Label(top_frame, textvariable=self.reg_config_var, font=self.font)
        reg_config_label.grid(row=0, column=0, sticky=tk.W, pady=5, columnspan=4)

        # 打开正则配置文件按钮
        open_reg_btn = ttk.Button(top_frame, text="打开配置文件", command=self.open_reg_config)
        open_reg_btn.grid(row=0, column=4, sticky=tk.E, padx=5)

        # 文件目录选择
        ttk.Label(top_frame, text="报文目录:", font=self.font).grid(row=1, column=0, sticky=tk.W, pady=5)
        
        # 目录选择框架
        dir_frame = ttk.Frame(top_frame)
        dir_frame.grid(row=1, column=1, sticky=tk.W, pady=5, padx=5)
        
        self.dir_var = tk.StringVar()  # 不再从配置文件加载
        dir_entry = ttk.Entry(dir_frame, textvariable=self.dir_var, width=40, font=self.font)
        dir_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        browse_btn = ttk.Button(dir_frame, text="浏览...", command=self.browse_directory)
        browse_btn.pack(side=tk.LEFT, padx=(5, 0))
        
        # 搜索按钮
        search_btn = ttk.Button(top_frame, text="开始搜索", command=self.start_search)
        search_btn.grid(row=0, column=2, rowspan=3, padx=10, pady=5)
        
        # 导出按钮
        export_btn = ttk.Button(top_frame, text="导出匹配报文", command=self.export_matched_messages)
        export_btn.grid(row=0, column=3, rowspan=3, padx=10, pady=5)
        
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
        
        # 创建表格和信息面板的分割器
        paned_window = ttk.PanedWindow(bottom_frame, orient=tk.VERTICAL)
        paned_window.pack(fill=tk.BOTH, expand=True)
        
        # 创建结果表格
        columns = ("文件路径", "行号", "匹配内容")
        self.result_tree = ttk.Treeview(paned_window, columns=columns, show="headings", height=10)
        
        for col in columns:
            self.result_tree.heading(col, text=col)
            self.result_tree.column(col, width=200, anchor=tk.W)
        
        # 调整列宽
        self.result_tree.column("文件路径", width=400)
        self.result_tree.column("行号", width=80)
        self.result_tree.column("匹配内容", width=300)
        
        # 添加滚动条
        scrollbar_y = ttk.Scrollbar(self.result_tree, orient=tk.VERTICAL, command=self.result_tree.yview)
        scrollbar_x = ttk.Scrollbar(self.result_tree, orient=tk.HORIZONTAL, command=self.result_tree.xview)
        self.result_tree.configure(yscroll=scrollbar_y.set, xscroll=scrollbar_x.set)
        
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.result_tree.pack(fill=tk.BOTH, expand=True)
        
        # 创建信息面板
        info_frame = ttk.Frame(paned_window)
        info_frame.pack(fill=tk.BOTH, expand=True)
        
        # 统计信息
        stats_frame = ttk.Frame(info_frame)
        stats_frame.pack(fill=tk.X, pady=(5, 0))
        
        self.stats_var = tk.StringVar(value="匹配数: 0 | 处理文件数: 0 | 耗时: 0秒")
        stats_label = ttk.Label(stats_frame, textvariable=self.stats_var, font=self.font)
        stats_label.pack(anchor=tk.W)
        
        # 日志目录信息
        log_dir_frame = ttk.Frame(info_frame)
        log_dir_frame.pack(fill=tk.X, pady=(2, 0))
        
        # 使用grid布局让日志目录信息和按钮在同一行
        log_dir_frame.columnconfigure(0, weight=1)
        
        self.log_dir_var = tk.StringVar(value=f"日志目录: {self.log_dir}")
        log_dir_label = ttk.Label(log_dir_frame, textvariable=self.log_dir_var, font=self.font)
        log_dir_label.grid(row=0, column=0, sticky=tk.W)
        
        # 打开日志目录按钮
        open_log_btn = ttk.Button(log_dir_frame, text="打开日志目录", command=self.open_log_directory)
        open_log_btn.grid(row=0, column=1, sticky=tk.E, padx=(5, 0))
        
        # 将表格和信息面板添加到分割器
        paned_window.add(self.result_tree, weight=4)  # 表格占4份空间
        paned_window.add(info_frame, weight=1)       # 信息面板占1份空间
        
        # 设置分割器的初始位置
        paned_window.sashpos(0, int(bottom_frame.winfo_height() * 0.8))
        
        # 配置样式
        style = ttk.Style()
        style.configure('Accent.TButton', font=self.font, foreground='white', background='#3B82F6')
        style.configure('Success.TButton', font=self.font, foreground='white', background='#10B981')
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
    
    def start_search(self):
        """开始搜索"""
        directory = self.dir_var.get()
        
        # 验证输入
        if not directory or not os.path.isdir(directory):
            messagebox.showerror("错误", "请选择有效的目录")
            return
            
        # 读取正则配置文件
        regex_patterns = self.read_reg_config()
        if not regex_patterns:
            messagebox.showerror("错误", "正则配置文件为空或读取失败")
            return
            
        # 确保 regex_patterns 是一个列表
        if regex_patterns is None:
            regex_patterns = []
            
        # 清空结果
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)
            
        # 在新线程中执行搜索
        self.search_thread = threading.Thread(target=self.perform_multi_search, args=(regex_patterns, directory))
        self.search_thread.daemon = True
        self.search_thread.start()
    
    def read_reg_config(self):
        """读取正则配置文件"""
        try:
            with open(self.reg_config_path, 'r', encoding='utf-8') as f:
                return [line.strip() for line in f if line.strip()]
        except Exception as e:
            logging.error(f"读取正则配置文件失败: {e}")
            return []
    
    def perform_multi_search(self, regex_patterns, directory):
        """执行多正则表达式搜索"""
        if not regex_patterns:
            logging.info("没有提供正则表达式模式")
            self.update_status("没有提供正则表达式", 100)
            return
            
        self.matched_lines = []
        total_patterns = len(regex_patterns)
        no_match_patterns = []
        
        for idx, pattern in enumerate(regex_patterns, 1):
            try:
                self.current_pattern = pattern
                self.perform_single_search(pattern, directory)
                
                # 处理无匹配情况
                if not self.temp_matches:
                    logging.info(f"正则表达式 '{pattern}' 未找到匹配项")
                    no_match_patterns.append(pattern)
                
                self.matched_lines.extend(self.temp_matches)
                self.temp_matches = []  # 重置临时匹配列表
                
                # 更新进度（按正则数量平均分配）
                progress = (idx / total_patterns) * 100
                self.update_status(f"完成第 {idx}/{total_patterns} 个正则搜索", progress)
                
            except Exception as e:
                logging.error(f"处理正则表达式 '{pattern}' 时出错: {e}")
                self.update_status(f"正则 '{pattern}' 搜索失败", 100)
        
        # 搜索完成后显示无匹配的正则表达式
        if no_match_patterns:
            self.update_status(f"搜索完成，但 {len(no_match_patterns)} 个正则表达式未找到匹配项", 100)
            logging.info(f"以下正则表达式未找到匹配项: {', '.join(no_match_patterns)}")
        else:
            self.update_status("搜索完成，所有正则表达式都找到匹配项", 100)
    
    def perform_single_search(self, regex_pattern, directory):
        """执行单个正则表达式搜索"""
        try:
            regex = re.compile(regex_pattern)
            file_paths = [os.path.join(root, f) for root, _, files in os.walk(directory) for f in files]
            total_files = len(file_paths)
            self.temp_matches = []  # 临时存储当前正则匹配项
            
            if total_files == 0:
                logging.info(f"目录 {directory} 中无文件")
                self.update_status("目录中无文件", 100)
                return
                
            start_time = datetime.now()
            match_count = 0
            
            logging.info(f"开始搜索正则: '{regex_pattern}'")
            self.update_status(f"开始搜索正则 {regex_pattern}...", 0)
            
            for i, file_path in enumerate(file_paths):
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        lines = f.readlines()
                    
                    for line_num, line in enumerate(lines, 1):
                        if regex.search(line):
                            match_count += 1
                            self.add_result(file_path, line_num, line.strip())
                            self.temp_matches.append((file_path, line_num))
                            logging.info(f"匹配: {file_path} 行{line_num}")
                    
                    progress = ((i+1)/total_files) * (100/len(regex_patterns))  # 按文件进度计算
                    self.update_status(f"处理文件 {i+1}/{total_files}: {os.path.basename(file_path)}", progress)
                    
                except Exception as e:
                    logging.error(f"文件 {file_path} 处理失败: {e}")
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            self.update_stats(match_count, total_files, duration, regex_pattern)
            
        except re.error as e:
            logging.error(f"正则表达式 '{regex_pattern}' 格式错误: {e}")
            messagebox.showerror("正则错误", f"正则格式错误: {e}")
        except Exception as e:
            logging.error(f"搜索出错: {e}")
            self.update_status("搜索失败", 100)
    
    def add_result(self, file_path, line_num, content):
        """添加搜索结果到表格"""
        self.root.after(0, lambda: self.result_tree.insert("", tk.END, values=(file_path, line_num, content)))
    
    def update_status(self, message, progress):
        """更新状态信息和进度条"""
        self.root.after(0, lambda: self.status_var.set(message))
        self.root.after(0, lambda: self.progress_var.set(progress))
    
    def update_stats(self, match_count, file_count, duration, pattern):
        """更新统计信息（包含当前正则）"""
        self.root.after(0, lambda: self.stats_var.set(
            f"当前正则: '{pattern}' | 匹配数: {match_count} | 处理文件数: {file_count} | 耗时: {duration:.2f}秒"
        ))
    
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
    
    def export_matched_messages(self):
        """导出匹配的报文内容"""
        if not hasattr(self, 'matched_lines') or len(self.matched_lines) == 0:
            messagebox.showinfo("提示", "没有匹配的内容可供导出")
            return
        
        # 让用户选择保存位置
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")],
            title="保存导出的报文"
        )
        
        if not file_path:
            return
        
        # 分隔符正则表达式
        separator_pattern = re.compile(r'-{70,}')
        standard_separator = "-------------------------------------------------------------------------------\n"
        
        try:
            with open(file_path, 'w', encoding='utf-8') as out_file:
                # 按文件分组匹配行
                file_matches = {}
                for file, line_num in self.matched_lines:
                    if file not in file_matches:
                        file_matches[file] = []
                    file_matches[file].append(line_num)
                
                # 处理每个文件
                first_message = True
                for file, line_nums in file_matches.items():
                    try:
                        with open(file, 'r', encoding='utf-8', errors='ignore') as in_file:
                            lines = in_file.readlines()
                            
                            # 对行号进行排序
                            line_nums.sort()
                            
                            # 记录已导出的报文，避免重复
                            exported_messages = set()
                            
                            for line_num in line_nums:
                                if line_num > len(lines):
                                    continue
                                
                                # 查找当前行所在的报文
                                message_start = line_num
                                message_end = line_num
                                
                                # 向上查找分隔符
                                for i in range(line_num-1, 0, -1):
                                    if separator_pattern.match(lines[i-1]):
                                        message_start = i
                                        break
                                
                                # 向下查找分隔符
                                for i in range(line_num, len(lines)):
                                    if separator_pattern.match(lines[i]):
                                        message_end = i
                                        break
                                
                                # 如果没有找到分隔符，设置默认范围
                                if message_start == line_num:
                                    message_start = max(1, line_num - 10)  # 假设前面10行
                                if message_end == line_num:
                                    message_end = min(len(lines), line_num + 10)  # 假设后面10行
                                
                                # 生成报文的唯一标识
                                message_id = f"{file}_{message_start}_{message_end}"
                                
                                # 如果报文未导出过，则导出
                                if message_id not in exported_messages:
                                    exported_messages.add(message_id)
                                    
                                    # 每个报文前都添加分隔符
                                    if not first_message:
                                        out_file.write(standard_separator)
                                    first_message = False
                                    
                                    # 写入报文内容，严格保持原始格式
                                    for i in range(message_start, message_end):
                                        out_file.write(lines[i])
                    
                    except Exception as e:
                        logging.error(f"读取文件时出错: {str(e)}")
            
            messagebox.showinfo("成功", f"已成功导出 {len(self.matched_lines)} 个匹配项到 {file_path}")
            logging.info(f"导出成功: {file_path}")
            
        except Exception as e:
            messagebox.showerror("错误", f"导出失败: {str(e)}")
            logging.error(f"导出失败: {str(e)}")
    
    def open_reg_config(self):
        """打开正则配置文件所在目录"""
        try:
            if os.name == 'nt':
                os.startfile(self.reg_config_path.parent)
            elif os.name == 'posix':
                os.system(f'open "{self.reg_config_path.parent}"')
        except Exception as e:
            messagebox.showerror("错误", f"无法打开配置文件目录: {e}")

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
        
#         self.font = ("SimHei", 10)
#         self.app_dir = Path(__file__).parent if "__file__" in locals() else Path.cwd()
#         self.config_path = Path.home() / ".regex_search_config.json"
#         self.log_dir = self.app_dir / "regex_search_logs"
#         self.log_dir.mkdir(exist_ok=True)
        
#         self.config = self.load_config()
#         self.log_queue = queue.Queue()
#         self.setup_logging()
        
#         # 添加正则配置文件路径显示
#         self.reg_config_path = self.app_dir / "regCfg.txt"
#         self.reg_config_var = tk.StringVar(value=f"正则配置文件: {self.reg_config_path}")
        
#         self.create_widgets()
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
#         return {"last_directory": ""}
    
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
        
#         # 正则配置文件路径显示
#         reg_config_label = ttk.Label(top_frame, textvariable=self.reg_config_var, font=self.font)
#         reg_config_label.grid(row=0, column=0, sticky=tk.W, pady=5, columnspan=4)

#         # 打开正则配置文件按钮
#         open_reg_btn = ttk.Button(top_frame, text="打开配置文件", command=self.open_reg_config)
#         open_reg_btn.grid(row=0, column=4, sticky=tk.E, padx=5)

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
        
#         # 搜索按钮
#         search_btn = ttk.Button(top_frame, text="开始搜索", command=self.start_search)
#         search_btn.grid(row=0, column=2, rowspan=3, padx=10, pady=5)
        
#         # 导出按钮
#         export_btn = ttk.Button(top_frame, text="导出匹配报文", command=self.export_matched_messages)
#         export_btn.grid(row=0, column=3, rowspan=3, padx=10, pady=5)
        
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
        
#         # 创建表格和信息面板的分割器
#         paned_window = ttk.PanedWindow(bottom_frame, orient=tk.VERTICAL)
#         paned_window.pack(fill=tk.BOTH, expand=True)
        
#         # 创建结果表格
#         columns = ("文件路径", "行号", "匹配内容")
#         self.result_tree = ttk.Treeview(paned_window, columns=columns, show="headings", height=10)
        
#         for col in columns:
#             self.result_tree.heading(col, text=col)
#             self.result_tree.column(col, width=200, anchor=tk.W)
        
#         # 调整列宽
#         self.result_tree.column("文件路径", width=400)
#         self.result_tree.column("行号", width=80)
#         self.result_tree.column("匹配内容", width=300)
        
#         # 添加滚动条
#         scrollbar_y = ttk.Scrollbar(self.result_tree, orient=tk.VERTICAL, command=self.result_tree.yview)
#         scrollbar_x = ttk.Scrollbar(self.result_tree, orient=tk.HORIZONTAL, command=self.result_tree.xview)
#         self.result_tree.configure(yscroll=scrollbar_y.set, xscroll=scrollbar_x.set)
        
#         scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
#         scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
#         self.result_tree.pack(fill=tk.BOTH, expand=True)
        
#         # 创建信息面板
#         info_frame = ttk.Frame(paned_window)
#         info_frame.pack(fill=tk.BOTH, expand=True)
        
#         # 统计信息
#         stats_frame = ttk.Frame(info_frame)
#         stats_frame.pack(fill=tk.X, pady=(5, 0))
        
#         self.stats_var = tk.StringVar(value="匹配数: 0 | 处理文件数: 0 | 耗时: 0秒")
#         stats_label = ttk.Label(stats_frame, textvariable=self.stats_var, font=self.font)
#         stats_label.pack(anchor=tk.W)
        
#         # 日志目录信息
#         log_dir_frame = ttk.Frame(info_frame)
#         log_dir_frame.pack(fill=tk.X, pady=(2, 0))
        
#         # 使用grid布局让日志目录信息和按钮在同一行
#         log_dir_frame.columnconfigure(0, weight=1)
        
#         self.log_dir_var = tk.StringVar(value=f"日志目录: {self.log_dir}")
#         log_dir_label = ttk.Label(log_dir_frame, textvariable=self.log_dir_var, font=self.font)
#         log_dir_label.grid(row=0, column=0, sticky=tk.W)
        
#         # 打开日志目录按钮
#         open_log_btn = ttk.Button(log_dir_frame, text="打开日志目录", command=self.open_log_directory)
#         open_log_btn.grid(row=0, column=1, sticky=tk.E, padx=(5, 0))
        
#         # 将表格和信息面板添加到分割器
#         paned_window.add(self.result_tree, weight=4)  # 表格占4份空间
#         paned_window.add(info_frame, weight=1)       # 信息面板占1份空间
        
#         # 设置分割器的初始位置
#         paned_window.sashpos(0, int(bottom_frame.winfo_height() * 0.8))
        
#         # 配置样式
#         style = ttk.Style()
#         style.configure('Accent.TButton', font=self.font, foreground='white', background='#3B82F6')
#         style.configure('Success.TButton', font=self.font, foreground='white', background='#10B981')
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
#             self.config["last_directory"] = directory
#             self.save_config()
    
#     def start_search(self):
#         """开始搜索"""
#         directory = self.dir_var.get()
        
#         # 验证输入
#         if not directory or not os.path.isdir(directory):
#             messagebox.showerror("错误", "请选择有效的目录")
#             return
            
#         # 读取正则配置文件
#         regex_patterns = self.read_reg_config()
#         if not regex_patterns:
#             messagebox.showerror("错误", "正则配置文件为空或读取失败")
#             return
            
#         # 确保 regex_patterns 是一个列表
#         if regex_patterns is None:
#             regex_patterns = []
            
#         # 清空结果
#         for item in self.result_tree.get_children():
#             self.result_tree.delete(item)
            
#         # 更新配置
#         self.config["last_directory"] = directory
#         self.save_config()
        
#         # 在新线程中执行搜索
#         self.search_thread = threading.Thread(target=self.perform_multi_search, args=(regex_patterns, directory))
#         self.search_thread.daemon = True
#         self.search_thread.start()
    
#     def read_reg_config(self):
#         """读取正则配置文件"""
#         try:
#             with open(self.reg_config_path, 'r', encoding='utf-8') as f:
#                 return [line.strip() for line in f if line.strip()]
#         except Exception as e:
#             logging.error(f"读取正则配置文件失败: {e}")
#             return []
    
#     def perform_multi_search(self, regex_patterns, directory):
#         """执行多正则表达式搜索"""
#         if not regex_patterns:
#             logging.info("没有提供正则表达式模式")
#             self.update_status("没有提供正则表达式", 100)
#             return
            
#         self.matched_lines = []
#         total_patterns = len(regex_patterns)
#         no_match_patterns = []
        
#         for idx, pattern in enumerate(regex_patterns, 1):
#             try:
#                 self.current_pattern = pattern
#                 self.perform_single_search(pattern, directory)
                
#                 # 处理无匹配情况
#                 if not self.temp_matches:
#                     logging.info(f"正则表达式 '{pattern}' 未找到匹配项")
#                     no_match_patterns.append(pattern)
                
#                 self.matched_lines.extend(self.temp_matches)
#                 self.temp_matches = []  # 重置临时匹配列表
                
#                 # 更新进度（按正则数量平均分配）
#                 progress = (idx / total_patterns) * 100
#                 self.update_status(f"完成第 {idx}/{total_patterns} 个正则搜索", progress)
                
#             except Exception as e:
#                 logging.error(f"处理正则表达式 '{pattern}' 时出错: {e}")
#                 self.update_status(f"正则 '{pattern}' 搜索失败", 100)
        
#         # 搜索完成后显示无匹配的正则表达式
#         if no_match_patterns:
#             self.update_status(f"搜索完成，但 {len(no_match_patterns)} 个正则表达式未找到匹配项", 100)
#             logging.info(f"以下正则表达式未找到匹配项: {', '.join(no_match_patterns)}")
#         else:
#             self.update_status("搜索完成，所有正则表达式都找到匹配项", 100)
    
#     def perform_single_search(self, regex_pattern, directory):
#         """执行单个正则表达式搜索"""
#         try:
#             regex = re.compile(regex_pattern)
#             file_paths = [os.path.join(root, f) for root, _, files in os.walk(directory) for f in files]
#             total_files = len(file_paths)
#             self.temp_matches = []  # 临时存储当前正则匹配项
            
#             if total_files == 0:
#                 logging.info(f"目录 {directory} 中无文件")
#                 self.update_status("目录中无文件", 100)
#                 return
                
#             start_time = datetime.now()
#             match_count = 0
            
#             logging.info(f"开始搜索正则: '{regex_pattern}'")
#             self.update_status(f"开始搜索正则 {regex_pattern}...", 0)
            
#             for i, file_path in enumerate(file_paths):
#                 try:
#                     with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
#                         lines = f.readlines()
                    
#                     for line_num, line in enumerate(lines, 1):
#                         if regex.search(line):
#                             match_count += 1
#                             self.add_result(file_path, line_num, line.strip())
#                             self.temp_matches.append((file_path, line_num))
#                             logging.info(f"匹配: {file_path} 行{line_num}")
                    
#                     progress = ((i+1)/total_files) * (100/len(regex_patterns))  # 按文件进度计算
#                     self.update_status(f"处理文件 {i+1}/{total_files}: {os.path.basename(file_path)}", progress)
                    
#                 except Exception as e:
#                     logging.error(f"文件 {file_path} 处理失败: {e}")
            
#             end_time = datetime.now()
#             duration = (end_time - start_time).total_seconds()
#             self.update_stats(match_count, total_files, duration, regex_pattern)
            
#         except re.error as e:
#             logging.error(f"正则表达式 '{regex_pattern}' 格式错误: {e}")
#             messagebox.showerror("正则错误", f"正则格式错误: {e}")
#         except Exception as e:
#             logging.error(f"搜索出错: {e}")
#             self.update_status("搜索失败", 100)
    
#     def add_result(self, file_path, line_num, content):
#         """添加搜索结果到表格"""
#         self.root.after(0, lambda: self.result_tree.insert("", tk.END, values=(file_path, line_num, content)))
    
#     def update_status(self, message, progress):
#         """更新状态信息和进度条"""
#         self.root.after(0, lambda: self.status_var.set(message))
#         self.root.after(0, lambda: self.progress_var.set(progress))
    
#     def update_stats(self, match_count, file_count, duration, pattern):
#         """更新统计信息（包含当前正则）"""
#         self.root.after(0, lambda: self.stats_var.set(
#             f"当前正则: '{pattern}' | 匹配数: {match_count} | 处理文件数: {file_count} | 耗时: {duration:.2f}秒"
#         ))
    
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
    
#     def open_log_directory(self):
#         """打开日志目录"""
#         try:
#             if os.name == 'nt':  # Windows
#                 os.startfile(self.log_dir)
#             elif os.name == 'posix':  # macOS/Linux
#                 os.system(f'open "{self.log_dir}"')
#             else:
#                 messagebox.showinfo("信息", f"日志目录: {self.log_dir}")
#         except Exception as e:
#             messagebox.showerror("错误", f"无法打开日志目录: {e}")
    
#     def export_matched_messages(self):
#         """导出匹配的报文内容"""
#         if not hasattr(self, 'matched_lines') or len(self.matched_lines) == 0:
#             messagebox.showinfo("提示", "没有匹配的内容可供导出")
#             return
        
#         # 让用户选择保存位置
#         file_path = filedialog.asksaveasfilename(
#             defaultextension=".txt",
#             filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")],
#             title="保存导出的报文"
#         )
        
#         if not file_path:
#             return
        
#         # 分隔符正则表达式
#         separator_pattern = re.compile(r'-{70,}')
#         standard_separator = "-------------------------------------------------------------------------------\n"
        
#         try:
#             with open(file_path, 'w', encoding='utf-8') as out_file:
#                 # 按文件分组匹配行
#                 file_matches = {}
#                 for file, line_num in self.matched_lines:
#                     if file not in file_matches:
#                         file_matches[file] = []
#                     file_matches[file].append(line_num)
                
#                 # 处理每个文件
#                 first_message = True
#                 for file, line_nums in file_matches.items():
#                     try:
#                         with open(file, 'r', encoding='utf-8', errors='ignore') as in_file:
#                             lines = in_file.readlines()
                            
#                             # 对行号进行排序
#                             line_nums.sort()
                            
#                             # 记录已导出的报文，避免重复
#                             exported_messages = set()
                            
#                             for line_num in line_nums:
#                                 if line_num > len(lines):
#                                     continue
                                
#                                 # 查找当前行所在的报文
#                                 message_start = line_num
#                                 message_end = line_num
                                
#                                 # 向上查找分隔符
#                                 for i in range(line_num-1, 0, -1):
#                                     if separator_pattern.match(lines[i-1]):
#                                         message_start = i
#                                         break
                                
#                                 # 向下查找分隔符
#                                 for i in range(line_num, len(lines)):
#                                     if separator_pattern.match(lines[i]):
#                                         message_end = i
#                                         break
                                
#                                 # 如果没有找到分隔符，设置默认范围
#                                 if message_start == line_num:
#                                     message_start = max(1, line_num - 10)  # 假设前面10行
#                                 if message_end == line_num:
#                                     message_end = min(len(lines), line_num + 10)  # 假设后面10行
                                
#                                 # 生成报文的唯一标识
#                                 message_id = f"{file}_{message_start}_{message_end}"
                                
#                                 # 如果报文未导出过，则导出
#                                 if message_id not in exported_messages:
#                                     exported_messages.add(message_id)
                                    
#                                     # 每个报文前都添加分隔符
#                                     if not first_message:
#                                         out_file.write(standard_separator)
#                                     first_message = False
                                    
#                                     # 写入报文内容，严格保持原始格式
#                                     for i in range(message_start, message_end):
#                                         out_file.write(lines[i])
                    
#                     except Exception as e:
#                         logging.error(f"读取文件时出错: {str(e)}")
            
#             messagebox.showinfo("成功", f"已成功导出 {len(self.matched_lines)} 个匹配项到 {file_path}")
#             logging.info(f"导出成功: {file_path}")
            
#         except Exception as e:
#             messagebox.showerror("错误", f"导出失败: {str(e)}")
#             logging.error(f"导出失败: {str(e)}")
    
#     def open_reg_config(self):
#         """打开正则配置文件所在目录"""
#         try:
#             if os.name == 'nt':
#                 os.startfile(self.reg_config_path.parent)
#             elif os.name == 'posix':
#                 os.system(f'open "{self.reg_config_path.parent}"')
#         except Exception as e:
#             messagebox.showerror("错误", f"无法打开配置文件目录: {e}")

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
    

#主要修改点：
# 使用ttk.PanedWindow创建了一个可调整大小的分割窗口，将表格和信息面板分开
# 设置表格占 3/4 空间，信息面板占 1/4 空间，确保两者都可见
# 用户可以通过拖动分割线来调整表格和信息面板的大小比例
# 调整了表格的height参数，从 15 减少到 10，为信息面板留出更多空间
# 优化了布局管理器的使用，确保界面元素能够正确填充和扩展
# 这些修改解决了表格遮挡信息面板的问题，用户现在可以同时看到搜索结果和统计信息，并且可以根据需要调整它们的显示比例。