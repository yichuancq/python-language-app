import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import configparser
import pymysql
import os

class MySQLConnectionTester:
    def __init__(self, root):
        self.root = root
        self.root.title("MySQL连接测试工具")
        self.root.geometry("500x400")
        self.root.resizable(False, False)
        
        # 设置中文字体支持
        self.style = ttk.Style()
        self.style.configure("TLabel", font=("SimHei", 10))
        self.style.configure("TButton", font=("SimHei", 10))
        self.style.configure("TEntry", font=("SimHei", 10))
        self.style.configure("Header.TLabel", font=("SimHei", 12, "bold"))
        
        self.config_file = "D:\IdeaProjects\python-language-app\my_sql_test\dbCfg.ini"
        
        # 创建UI组件
        self.create_widgets()
        
        # 尝试加载配置文件
        self.load_config()
    
    def create_widgets(self):
        # 标题
        header = ttk.Label(self.root, text="MySQL数据库连接测试", style="Header.TLabel")
        header.pack(pady=10)
        
        # 配置文件路径框架
        file_frame = ttk.Frame(self.root)
        file_frame.pack(fill=tk.X, padx=20, pady=5)
        
        ttk.Label(file_frame, text="配置文件:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        
        self.file_path_var = tk.StringVar(value=self.config_file)
        file_entry = ttk.Entry(file_frame, textvariable=self.file_path_var, width=40)
        file_entry.grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        
        browse_btn = ttk.Button(file_frame, text="浏览...", command=self.browse_file)
        browse_btn.grid(row=0, column=2, padx=5, pady=5)
        
        # 数据库配置框架
        config_frame = ttk.LabelFrame(self.root, text="数据库配置")
        config_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=5)
        
        # 主机
        ttk.Label(config_frame, text="主机:").grid(row=0, column=0, sticky=tk.W, padx=10, pady=5)
        self.host_var = tk.StringVar()
        ttk.Entry(config_frame, textvariable=self.host_var, width=30).grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        
        # 端口
        ttk.Label(config_frame, text="端口:").grid(row=1, column=0, sticky=tk.W, padx=10, pady=5)
        self.port_var = tk.StringVar(value="3306")
        ttk.Entry(config_frame, textvariable=self.port_var, width=30).grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)
        
        # 用户名
        ttk.Label(config_frame, text="用户名:").grid(row=2, column=0, sticky=tk.W, padx=10, pady=5)
        self.user_var = tk.StringVar()
        ttk.Entry(config_frame, textvariable=self.user_var, width=30).grid(row=2, column=1, sticky=tk.W, padx=5, pady=5)
        
        # 密码
        ttk.Label(config_frame, text="密码:").grid(row=3, column=0, sticky=tk.W, padx=10, pady=5)
        self.password_var = tk.StringVar()
        ttk.Entry(config_frame, textvariable=self.password_var, show="*", width=30).grid(row=3, column=1, sticky=tk.W, padx=5, pady=5)
        
        # 数据库名
        ttk.Label(config_frame, text="数据库名:").grid(row=4, column=0, sticky=tk.W, padx=10, pady=5)
        self.dbname_var = tk.StringVar()
        ttk.Entry(config_frame, textvariable=self.dbname_var, width=30).grid(row=4, column=1, sticky=tk.W, padx=5, pady=5)
        
        # 按钮框架
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(fill=tk.X, padx=20, pady=10)
        
        save_btn = ttk.Button(btn_frame, text="保存配置", command=self.save_config)
        save_btn.pack(side=tk.LEFT, padx=10)
        
        load_btn = ttk.Button(btn_frame, text="加载配置", command=self.load_config)
        load_btn.pack(side=tk.LEFT, padx=10)
        
        test_btn = ttk.Button(btn_frame, text="测试连接", command=self.test_connection)
        test_btn.pack(side=tk.RIGHT, padx=10)
    
    def browse_file(self):
        filename = filedialog.askopenfilename(
            title="选择配置文件",
            filetypes=[("INI文件", "*.ini"), ("所有文件", "*.*")]
        )
        if filename:
            self.file_path_var.set(filename)
            self.config_file = filename
            self.load_config()
    
    def load_config(self):
        """从INI文件加载数据库配置"""
        try:
            if not os.path.exists(self.config_file):
                messagebox.showinfo("提示", f"配置文件 {self.config_file} 不存在，将使用默认值")
                return
            
            config = configparser.ConfigParser()
            config.read(self.config_file, encoding="utf-8")
            
            if "MySQL" in config.sections():
                self.host_var.set(config.get("MySQL", "host", fallback="localhost"))
                self.port_var.set(config.get("MySQL", "port", fallback="3306"))
                self.user_var.set(config.get("MySQL", "user", fallback=""))
                self.password_var.set(config.get("MySQL", "password", fallback=""))
                self.dbname_var.set(config.get("MySQL", "dbname", fallback=""))
            
            messagebox.showinfo("成功", "配置文件加载成功")
            
        except Exception as e:
            messagebox.showerror("错误", f"加载配置文件失败: {str(e)}")
    
    def save_config(self):
        """保存数据库配置到INI文件"""
        try:
            config = configparser.ConfigParser()
            config.add_section("MySQL")
            
            config.set("MySQL", "host", self.host_var.get())
            config.set("MySQL", "port", self.port_var.get())
            config.set("MySQL", "user", self.user_var.get())
            config.set("MySQL", "password", self.password_var.get())
            config.set("MySQL", "dbname", self.dbname_var.get())
            
            with open(self.config_file, "w", encoding="utf-8") as f:
                config.write(f)
            
            messagebox.showinfo("成功", f"配置已保存到 {self.config_file}")
            
        except Exception as e:
            messagebox.showerror("错误", f"保存配置文件失败: {str(e)}")
    
    def test_connection(self):
        """测试数据库连接"""
        try:
            # 获取连接参数
            host = self.host_var.get()
            port = int(self.port_var.get())
            user = self.user_var.get()
            password = self.password_var.get()
            dbname = self.dbname_var.get()
            
            # 检查必要参数
            if not all([host, user]):
                messagebox.showwarning("警告", "主机和用户名不能为空")
                return
            
            # 尝试连接数据库
            connection = pymysql.connect(
                host=host,
                port=port,
                user=user,
                password=password,
                database=dbname if dbname else None,
                charset='utf8mb4',
                connect_timeout=5  # 5秒超时
            )
            
            # 如果连接成功，关闭连接并显示成功消息
            connection.close()
            messagebox.showinfo("成功", "数据库连接成功！")
            
        except pymysql.MySQLError as e:
            messagebox.showerror("连接失败", f"MySQL错误: {str(e)}")
        except ValueError:
            messagebox.showerror("错误", "端口必须是数字")
        except Exception as e:
            messagebox.showerror("错误", f"连接失败: {str(e)}")

if __name__ == "__main__":
    root = tk.Tk()
    app = MySQLConnectionTester(root)
    root.mainloop()
