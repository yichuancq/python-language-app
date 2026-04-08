# import tkinter as tk
# from tkinter import filedialog, ttk, messagebox
# import os
# import logging
# from datetime import datetime
# import threading
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import os
import logging
from datetime import datetime
import threading
import re
# 文件合并
class FileMerger:
    def __init__(self, root):
        self.root = root
        self.root.title("文件合并工具")
        self.root.geometry("600x400")
        self.root.minsize(500, 300)
        
        # 设置中文字体
        self.font = ("SimHei", 10)
        
        # 日志配置
        self.setup_logging()
        
        # 创建UI
        self.create_widgets()
    
    def setup_logging(self):
        """设置日志记录"""
        # 创建日志目录
        log_dir = os.path.join(os.getcwd(), "logs")
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        # 创建日志文件
        log_file = os.path.join(log_dir, f"file_merger_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
        
        # 配置日志
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
    
    def create_widgets(self):
        """创建UI组件"""
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建选择目录框架
        dir_frame = ttk.LabelFrame(main_frame, text="选择文件目录", padding="10")
        dir_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.dir_var = tk.StringVar()
        dir_entry = ttk.Entry(dir_frame, textvariable=self.dir_var, width=40, font=self.font)
        dir_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        browse_btn = ttk.Button(dir_frame, text="浏览...", command=self.browse_directory)
        browse_btn.pack(side=tk.LEFT, padx=(5, 0))
        
        # 创建分隔符设置框架
        separator_frame = ttk.LabelFrame(main_frame, text="分隔符设置", padding="10")
        separator_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(separator_frame, text="分隔符:", font=self.font).pack(side=tk.LEFT)
        
        self.separator_var = tk.StringVar(value="-------------------------------------------------------------------------------")
        separator_entry = ttk.Entry(separator_frame, textvariable=self.separator_var, width=60, font=self.font)
        separator_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))
        
        # 创建进度条框架
        progress_frame = ttk.Frame(main_frame)
        progress_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.progress_var = tk.DoubleVar()
        progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, maximum=100)
        progress_bar.pack(fill=tk.X)
        
        self.status_var = tk.StringVar(value="就绪")
        status_label = ttk.Label(progress_frame, textvariable=self.status_var, font=self.font)
        status_label.pack(anchor=tk.W)
        
        # 创建统计信息框架
        stats_frame = ttk.LabelFrame(main_frame, text="统计信息", padding="10")
        stats_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.stats_var = tk.StringVar(value="合并文件数: 0 | 总大小: 0 MB | 耗时: 0秒")
        stats_label = ttk.Label(stats_frame, textvariable=self.stats_var, font=self.font)
        stats_label.pack(anchor=tk.W)
        
        # 创建日志显示框架
        log_frame = ttk.LabelFrame(main_frame, text="日志", padding="10")
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        self.log_text = tk.Text(log_frame, wrap=tk.WORD, font=self.font)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(self.log_text, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=scrollbar.set)
        
        # 创建合并按钮
        merge_btn = ttk.Button(main_frame, text="开始合并", command=self.start_merge, style='Accent.TButton')
        merge_btn.pack(pady=10)
        
        # 配置样式
        style = ttk.Style()
        style.configure('Accent.TButton', font=self.font, foreground='white', background='#3B82F6')
        style.configure('TLabel', font=self.font)
        style.configure('TButton', font=self.font)
        style.configure('TEntry', font=self.font)
        style.configure('Text', font=self.font)
    
    def browse_directory(self):
        """浏览并选择目录"""
        directory = filedialog.askdirectory()
        if directory:
            self.dir_var.set(directory)
            self.log(f"已选择目录: {directory}")
    
    def log(self, message):
        """记录日志并显示在UI上"""
        logging.info(message)
        self.root.after(0, lambda: self.log_text.insert(tk.END, f"{message}\n"))
        self.root.after(0, lambda: self.log_text.see(tk.END))
    
    def update_status(self, message, progress=None):
        """更新状态信息和进度条"""
        self.root.after(0, lambda: self.status_var.set(message))
        if progress is not None:
            self.root.after(0, lambda: self.progress_var.set(progress))
    
    def update_stats(self, file_count, total_size, duration):
        """更新统计信息"""
        total_size_mb = total_size / (1024 * 1024)
        self.root.after(0, lambda: self.stats_var.set(f"合并文件数: {file_count} | 总大小: {total_size_mb:.2f} MB | 耗时: {duration:.2f}秒"))
    
    def start_merge(self):
        """开始合并文件"""
        directory = self.dir_var.get()
        
        # 验证输入
        if not directory or not os.path.isdir(directory):
            messagebox.showerror("错误", "请选择有效的目录")
            return
            
        # 清空日志和统计信息
        self.log_text.delete(1.0, tk.END)
        self.update_stats(0, 0, 0)
        
        # 在新线程中执行合并操作
        self.merge_thread = threading.Thread(target=self.perform_merge, args=(directory,))
        self.merge_thread.daemon = True
        self.merge_thread.start()
    
    def perform_merge(self, directory):
        """执行文件合并操作"""
        try:
            self.log(f"开始合并目录: {directory} 下的文件")
            
            # 获取所有文件
            files = []
            for root, _, filenames in os.walk(directory):
                for filename in filenames:
                    # 排除目标文件本身
                    if filename != "SITA_FEIFEN.txt":
                        files.append(os.path.join(root, filename))
            
            total_files = len(files)
            if total_files == 0:
                self.log("未找到需要合并的文件")
                self.update_status("合并完成，未找到文件", 100)
                return
            
            # 目标文件路径
            output_file = os.path.join(directory, "SITA_FEIFEN.txt")
            
            # 获取分隔符
            separator = self.separator_var.get() + "\n"
            
            # 记录开始时间
            start_time = datetime.now()
            
            # 合并文件
            total_size = 0
            self.log(f"开始合并 {total_files} 个文件到 {output_file}")
            self.update_status("正在合并文件...", 0)
            
            with open(output_file, 'w', encoding='utf-8') as out_file:
                first_file = True
                
                for i, file_path in enumerate(files):
                    try:
                        # 更新进度
                        progress = (i / total_files) * 100
                        self.update_status(f"正在合并文件 {i+1}/{total_files}: {os.path.basename(file_path)}", progress)
                        
                        # 获取文件大小
                        file_size = os.path.getsize(file_path)
                        total_size += file_size
                        
                        # 记录文件信息
                        self.log(f"合并文件: {file_path} - 大小: {file_size/(1024*1024):.2f} MB")
                        
                        # 读取文件内容
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as in_file:
                            content = in_file.read()
                            
                            # 检查文件是否为空
                            if not content.strip():
                                self.log(f"跳过空文件: {file_path}")
                                continue
                            
                            # 检查文件中是否有分隔符
                            has_separator = re.search(r'-{70,}', content) is not None
                            
                            # 非第一个文件添加分隔符
                            if not first_file:
                                out_file.write(separator)
                            
                            # 如果文件中没有分隔符，添加一个
                            if not has_separator:
                                out_file.write(separator)
                                out_file.write(content)
                                out_file.write(separator)
                            else:
                                out_file.write(content)
                            
                            first_file = False
                    
                    except Exception as e:
                        self.log(f"合并文件 {file_path} 时出错: {str(e)}")
            
            # 计算耗时
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            # 更新状态和统计信息
            self.log(f"合并完成! 共处理 {total_files} 个文件，总大小 {total_size/(1024*1024):.2f} MB，耗时 {duration:.2f} 秒")
            self.update_status("合并完成", 100)
            self.update_stats(total_files, total_size, duration)
            
            # 显示成功消息
            self.root.after(0, lambda: messagebox.showinfo("成功", f"文件合并完成!\n共合并 {total_files} 个文件\n输出文件: {output_file}"))
            
        except Exception as e:
            self.log(f"合并过程中发生错误: {str(e)}")
            self.update_status("合并过程中发生错误", 100)
            self.root.after(0, lambda: messagebox.showerror("错误", f"合并失败: {str(e)}"))

if __name__ == "__main__":
    root = tk.Tk()
    app = FileMerger(root)
    root.mainloop()        
