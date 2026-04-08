import os
import time
import configparser
import logging
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from threading import Thread, Event

class DirectoryMonitorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("目录文件监控工具")
        self.root.geometry("800x600")
        
        # 设置日志
        self.setup_logging()
        self.logger.info("应用程序启动")
        
        # 默认配置
        self.default_config = {
            "directory": r"D:\guanhua\sita\tempDir",
            "interval": 30
        }
        self.config_file = "config.ini"
        self.config = self.load_config()
        
        # 线程控制
        self.stop_event = Event()
        self.monitor_thread = None
        
        # 创建UI
        self.create_widgets()
        
        # 初始扫描
        self.scan_directory()
    
    def setup_logging(self):
        """配置日志系统"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            filename='directory_monitor.log'
        )
        self.logger = logging.getLogger(__name__)
        
        # 添加控制台输出
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)
    
    def load_config(self):
        """加载配置文件"""
        try:
            config = configparser.ConfigParser()
            if os.path.exists(self.config_file):
                config.read(self.config_file)
                if 'settings' in config:
                    settings = config['settings']
                    directory = settings.get('directory', self.default_config['directory'])
                    interval = settings.getint('interval', self.default_config['interval'])
                    self.logger.info(f"配置文件加载成功: {self.config_file}")
                    return {'directory': directory, 'interval': interval}
            self.logger.info(f"配置文件不存在或格式错误，使用默认配置")
            return self.default_config
        except Exception as e:
            self.logger.error(f"加载配置文件失败: {str(e)}")
            return self.default_config
    
    def save_config(self):
        """保存配置文件"""
        try:
            config = configparser.ConfigParser()
            config['settings'] = {
                'directory': self.config['directory'],
                'interval': self.config['interval']
            }
            with open(self.config_file, 'w') as f:
                config.write(f)
            self.logger.info(f"配置文件保存成功: {self.config_file}")
        except Exception as e:
            self.logger.error(f"保存配置文件失败: {str(e)}")
    
    def create_widgets(self):
        """创建UI组件"""
        # 配置框架
        config_frame = ttk.LabelFrame(self.root, text="配置")
        config_frame.pack(fill="x", padx=10, pady=5)
        
        # 目录选择
        ttk.Label(config_frame, text="监控目录:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        
        self.dir_entry = ttk.Entry(config_frame, width=50)
        self.dir_entry.grid(row=0, column=1, padx=5, pady=5)
        self.dir_entry.insert(0, self.config["directory"])
        
        ttk.Button(config_frame, text="浏览...", command=self.browse_directory).grid(row=0, column=2, padx=5, pady=5)
        
        # 配置文件路径
        ttk.Label(config_frame, text="配置文件:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        
        self.config_path_var = tk.StringVar()
        self.config_path_var.set(os.path.abspath(self.config_file))
        ttk.Label(config_frame, textvariable=self.config_path_var).grid(row=1, column=1, padx=5, pady=5, sticky="w")
        
        # 扫描间隔
        ttk.Label(config_frame, text="扫描间隔(秒):").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        
        self.interval_var = tk.StringVar()
        self.interval_var.set(str(self.config["interval"]))
        ttk.Entry(config_frame, textvariable=self.interval_var, width=10).grid(row=2, column=1, padx=5, pady=5, sticky="w")
        
        # 控制按钮
        button_frame = ttk.Frame(self.root)
        button_frame.pack(fill="x", padx=10, pady=5)
        
        self.start_button = ttk.Button(button_frame, text="开始监控", command=self.start_monitoring)
        self.start_button.pack(side="left", padx=5)
        
        self.stop_button = ttk.Button(button_frame, text="停止监控", command=self.stop_monitoring, state=tk.DISABLED)
        self.stop_button.pack(side="left", padx=5)
        
        self.scan_button = ttk.Button(button_frame, text="立即扫描", command=self.scan_directory)
        self.scan_button.pack(side="left", padx=5)
        
        # 状态框架
        status_frame = ttk.LabelFrame(self.root, text="状态")
        status_frame.pack(fill="x", padx=10, pady=5)
        
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        ttk.Label(status_frame, textvariable=self.status_var).pack(side="left", padx=5)
        
        self.last_updated_var = tk.StringVar()
        self.last_updated_var.set("最后更新: 从未")
        ttk.Label(status_frame, textvariable=self.last_updated_var).pack(side="right", padx=5)
        
        # 文件列表
        file_frame = ttk.LabelFrame(self.root, text="文件列表")
        file_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # 创建表格
        columns = ("name", "size", "modified", "type")
        self.file_tree = ttk.Treeview(file_frame, columns=columns, show="headings")
        
        # 设置列标题
        self.file_tree.heading("name", text="文件名")
        self.file_tree.heading("size", text="大小")
        self.file_tree.heading("modified", text="修改时间")
        self.file_tree.heading("type", text="类型")
        
        # 设置列宽
        self.file_tree.column("name", width=300)
        self.file_tree.column("size", width=100, anchor="e")
        self.file_tree.column("modified", width=180)
        self.file_tree.column("type", width=100)
        
        self.file_tree.pack(fill="both", expand=True)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(file_frame, orient="vertical", command=self.file_tree.yview)
        self.file_tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        
        # 绑定双击事件
        self.file_tree.bind("<Double-1>", self.on_double_click)
    
    def browse_directory(self):
        """浏览并选择目录"""
        directory = filedialog.askdirectory(initialdir=self.dir_entry.get())
        if directory:
            self.dir_entry.delete(0, tk.END)
            self.dir_entry.insert(0, directory)
    
    def scan_directory(self):
        """扫描目录并更新文件列表"""
        directory = self.dir_entry.get()
        interval = self.get_interval()
        
        # 更新配置
        self.config["directory"] = directory
        self.config["interval"] = interval
        self.save_config()
        
        # 清空表格
        for item in self.file_tree.get_children():
            self.file_tree.delete(item)
        
        try:
            # 检查目录是否存在
            if not os.path.exists(directory):
                self.status_var.set(f"错误: 目录不存在 - {directory}")
                self.logger.error(f"目录不存在: {directory}")
                return
            
            # 获取文件列表
            files = os.listdir(directory)
            
            # 更新表格
            for file in files:
                file_path = os.path.join(directory, file)
                try:
                    # 获取文件信息
                    stats = os.stat(file_path)
                    size = self.format_size(stats.st_size)
                    modified = datetime.fromtimestamp(stats.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                    file_type = "目录" if os.path.isdir(file_path) else "文件"
                    
                    # 添加到表格
                    self.file_tree.insert("", "end", values=(file, size, modified, file_type))
                except Exception as e:
                    self.logger.error(f"获取文件信息失败: {file_path}, 错误: {str(e)}")
            
            self.status_var.set(f"扫描完成，共找到 {len(files)} 个项目")
            self.last_updated_var.set(f"最后更新: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            self.logger.info(f"目录扫描完成: {directory}, 文件数: {len(files)}")
        except Exception as e:
            self.status_var.set(f"扫描失败: {str(e)}")
            self.logger.error(f"目录扫描失败: {str(e)}")
    
    def get_interval(self):
        """获取并验证扫描间隔"""
        try:
            interval = int(self.interval_var.get())
            if interval <= 0:
                interval = 30
                self.interval_var.set(str(interval))
            return interval
        except ValueError:
            interval = 30
            self.interval_var.set(str(interval))
            return interval
    
    def format_size(self, size_bytes):
        """格式化文件大小显示"""
        units = ["B", "KB", "MB", "GB", "TB"]
        unit_index = 0
        while size_bytes >= 1024 and unit_index < len(units) - 1:
            size_bytes /= 1024
            unit_index += 1
        return f"{size_bytes:.2f} {units[unit_index]}"
    
    def on_double_click(self, event):
        """双击文件时打开"""
        item = self.file_tree.selection()[0]
        file_name = self.file_tree.item(item, "values")[0]
        directory = self.dir_entry.get()
        file_path = os.path.join(directory, file_name)
        
        try:
            if os.path.isdir(file_path):
                self.dir_entry.delete(0, tk.END)
                self.dir_entry.insert(0, file_path)
                self.scan_directory()
            else:
                os.startfile(file_path)  # Windows系统
                self.logger.info(f"打开文件: {file_path}")
        except Exception as e:
            messagebox.showerror("错误", f"无法打开文件: {str(e)}")
            self.logger.error(f"打开文件失败: {file_path}, 错误: {str(e)}")
    
    def start_monitoring(self):
        """开始定时监控"""
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.status_var.set("监控已在运行")
            return
        
        self.stop_event.clear()
        interval = self.get_interval()
        
        self.monitor_thread = Thread(target=self.monitor_loop, args=(interval,), daemon=True)
        self.monitor_thread.start()
        
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.status_var.set(f"监控已启动，间隔: {interval} 秒")
        self.logger.info(f"开始监控目录: {self.dir_entry.get()}, 间隔: {interval} 秒")
    
    def stop_monitoring(self):
        """停止定时监控"""
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.stop_event.set()
            self.monitor_thread.join(timeout=1.0)
        
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.status_var.set("监控已停止")
        self.logger.info("停止监控")
    
    def monitor_loop(self, interval):
        """监控循环"""
        while not self.stop_event.is_set():
            self.scan_directory()
            for _ in range(interval):
                if self.stop_event.is_set():
                    break
                time.sleep(1)

def main():
    """程序入口点"""
    root = tk.Tk()
    app = DirectoryMonitorApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()    