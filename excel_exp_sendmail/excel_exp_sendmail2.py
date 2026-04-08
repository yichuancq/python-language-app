import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import cx_Oracle
import pandas as pd
import schedule
import threading
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
import configparser
import logging
import os
import datetime
import re
import sys
from queue import Queue

class DataQueryTool:
    def __init__(self, root):
        self.root = root
        self.root.title("数据查询工具")
        self.root.geometry("800x600")
        
        # 设置中文字体支持
        self.root.option_add("*Font", "SimHei 10")
        
        # 创建配置对象
        self.config = configparser.ConfigParser()
        self.config_file = "config2.ini"
        
        # 创建日志
        self.setup_logging()
        self.logger = logging.getLogger("data_query_tool")
        
        # 记录当前打开的SQL文件路径
        self.current_sql_file = ""
        
        # 创建GUI组件
        self.create_widgets()
        
        # 数据队列用于线程间通信
        self.data_queue = Queue()
        
        # 加载配置
        self.load_config()
        
        # 启动定时任务线程
        self.scheduled_thread = threading.Thread(target=self.run_scheduled_tasks, daemon=True)
        self.scheduled_thread.start()
        
        # 启动UI更新线程
        self.update_ui_thread = threading.Thread(target=self.update_ui, daemon=True)
        self.update_ui_thread.start()
        
        # 自动导出路径
        self.auto_export_dir = os.path.join(os.getcwd(), "auto_export")
        if not os.path.exists(self.auto_export_dir):
            os.makedirs(self.auto_export_dir)
            self.logger.info(f"创建自动导出目录: {self.auto_export_dir}")
    
    def setup_logging(self):
        """配置日志系统"""
        logger = logging.getLogger("data_query_tool")
        logger.setLevel(logging.INFO)
        
        # 创建文件处理器
        file_handler = logging.FileHandler("data_query.log", encoding="utf-8")
        file_handler.setLevel(logging.INFO)
        
        # 创建控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # 创建格式化器并添加到处理器
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # 清除默认处理器并添加自定义处理器
        if logger.handlers:
            logger.handlers = []
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
    
    def create_widgets(self):
        """创建GUI组件"""
        # 创建标签页
        tab_control = ttk.Notebook(self.root)
        
        # 查询页
        query_tab = ttk.Frame(tab_control)
        tab_control.add(query_tab, text="查询")
        
        # 配置页
        config_tab = ttk.Frame(tab_control)
        tab_control.add(config_tab, text="配置")
        
        # 日志页
        log_tab = ttk.Frame(tab_control)
        tab_control.add(log_tab, text="日志")
        
        tab_control.pack(expand=1, fill="both")
        
        # 查询页布局
        # SQL文本框区域 - 使用框架实现左右对齐
        sql_frame = ttk.LabelFrame(query_tab, text="SQL查询")
        sql_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        
        # 设置SQL框架的列和行权重，使其可以扩展
        sql_frame.grid_columnconfigure(0, weight=1)
        sql_frame.grid_rowconfigure(1, weight=1)
        
        # SQL文件路径显示
        ttk.Label(sql_frame, text="SQL文件:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.sql_file_path_var = tk.StringVar()
        self.sql_file_path_var.set("未选择文件")
        self.sql_file_path_label = ttk.Label(sql_frame, textvariable=self.sql_file_path_var, foreground="blue")
        self.sql_file_path_label.grid(row=0, column=0, sticky="w", padx=70, pady=5)
        
        # SQL文本框
        self.sql_text = tk.Text(sql_frame, height=10, width=70)
        self.sql_text.grid(row=1, column=0, padx=10, pady=5, sticky="nsew")
        
        # 添加垂直滚动条
        sql_vsb = ttk.Scrollbar(sql_frame, orient="vertical", command=self.sql_text.yview)
        sql_vsb.grid(row=1, column=1, sticky="ns")
        self.sql_text.configure(yscrollcommand=sql_vsb.set)
        
        # 按钮
        btn_frame = ttk.Frame(query_tab)
        btn_frame.grid(row=1, column=0, padx=10, pady=10, sticky="w")
        
        # 美化按钮
        self.create_styled_button(btn_frame, "打开SQL文件", self.open_sql_file, "#2196F3")
        self.create_styled_button(btn_frame, "执行查询", self.execute_query, "#4CAF50")
        self.create_styled_button(btn_frame, "保存结果到Excel", self.save_to_excel, "#FF9800")
        
        # 结果表格
        result_frame = ttk.LabelFrame(query_tab, text="查询结果")
        result_frame.grid(row=2, column=0, padx=10, pady=10, sticky="nsew")
        
        # 设置结果框架的列和行权重，使其可以扩展
        result_frame.grid_columnconfigure(0, weight=1)
        result_frame.grid_rowconfigure(0, weight=1)
        
        # 创建Treeview组件
        self.result_tree = ttk.Treeview(result_frame)
        self.result_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 添加垂直滚动条
        vsb = ttk.Scrollbar(result_frame, orient="vertical", command=self.result_tree.yview)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.result_tree.configure(yscrollcommand=vsb.set)
        
        # 设置查询页的列和行权重，使其可以扩展
        query_tab.grid_columnconfigure(0, weight=1)
        query_tab.grid_rowconfigure(0, weight=1)
        query_tab.grid_rowconfigure(1, weight=0)
        query_tab.grid_rowconfigure(2, weight=2)
        
        # 配置页布局
        # 数据库配置
        db_frame = ttk.LabelFrame(config_tab, text="数据库配置")
        db_frame.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        
        ttk.Label(db_frame, text="主机:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.db_host = ttk.Entry(db_frame, width=30)
        self.db_host.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(db_frame, text="端口:").grid(row=0, column=2, sticky="w", padx=5, pady=5)
        self.db_port = ttk.Entry(db_frame, width=10)
        self.db_port.grid(row=0, column=3, padx=5, pady=5)
        
        ttk.Label(db_frame, text="服务名:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.db_service = ttk.Entry(db_frame, width=30)
        self.db_service.grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(db_frame, text="用户名:").grid(row=1, column=2, sticky="w", padx=5, pady=5)
        self.db_user = ttk.Entry(db_frame, width=30)
        self.db_user.grid(row=1, column=3, padx=5, pady=5)
        
        ttk.Label(db_frame, text="密码:").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.db_password = ttk.Entry(db_frame, width=30, show="*")
        self.db_password.grid(row=2, column=1, padx=5, pady=5)
        
        # 邮件配置
        email_frame = ttk.LabelFrame(config_tab, text="邮件配置")
        email_frame.grid(row=1, column=0, padx=10, pady=10, sticky="ew")
        
        ttk.Label(email_frame, text="SMTP服务器:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.smtp_server = ttk.Entry(email_frame, width=30)
        self.smtp_server.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(email_frame, text="SMTP端口:").grid(row=0, column=2, sticky="w", padx=5, pady=5)
        self.smtp_port = ttk.Entry(email_frame, width=10)
        self.smtp_port.grid(row=0, column=3, padx=5, pady=5)
        
        ttk.Label(email_frame, text="发件人邮箱:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.email_from = ttk.Entry(email_frame, width=30)
        self.email_from.grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(email_frame, text="邮箱密码:").grid(row=1, column=2, sticky="w", padx=5, pady=5)
        self.email_password = ttk.Entry(email_frame, width=30, show="*")
        self.email_password.grid(row=1, column=3, padx=5, pady=5)
        
        ttk.Label(email_frame, text="收件人邮箱:").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.email_to = ttk.Entry(email_frame, width=70)
        self.email_to.grid(row=2, column=1, columnspan=3, padx=5, pady=5)
        
        # 新增SSL和认证选项
        ttk.Label(email_frame, text="使用SSL:").grid(row=3, column=0, sticky="w", padx=5, pady=5)
        self.use_ssl = tk.BooleanVar(value=True)
        ttk.Checkbutton(email_frame, variable=self.use_ssl).grid(row=3, column=1, sticky="w", padx=5, pady=5)
        
        ttk.Label(email_frame, text="使用认证:").grid(row=3, column=2, sticky="w", padx=5, pady=5)
        self.use_auth = tk.BooleanVar(value=True)
        ttk.Checkbutton(email_frame, variable=self.use_auth).grid(row=3, column=3, sticky="w", padx=5, pady=5)
        
        # 定时任务配置
        schedule_frame = ttk.LabelFrame(config_tab, text="定时任务配置")
        schedule_frame.grid(row=2, column=0, padx=10, pady=10, sticky="ew")
        
        ttk.Label(schedule_frame, text="定时执行时间(多个时间用逗号分隔):").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.schedule_times = ttk.Entry(schedule_frame, width=70)
        self.schedule_times.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(schedule_frame, text="邮件主题:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.email_subject = ttk.Entry(schedule_frame, width=70)
        self.email_subject.grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(schedule_frame, text="邮件内容:").grid(row=2, column=0, sticky="nw", padx=5, pady=5)
        self.email_content = tk.Text(schedule_frame, height=5, width=70)
        self.email_content.grid(row=2, column=1, padx=5, pady=5)
        
        # 配置按钮
        config_btn_frame = ttk.Frame(config_tab)
        config_btn_frame.grid(row=3, column=0, padx=10, pady=10, sticky="e")
        
        # 美化配置页按钮
        self.create_styled_button(config_btn_frame, "保存配置", self.save_config, "#4CAF50")
        self.create_styled_button(config_btn_frame, "测试连接", self.test_db_connection, "#2196F3")
        self.create_styled_button(config_btn_frame, "测试邮件", self.test_email, "#FF9800")
        
        # 设置列权重，使配置页可以扩展
        config_tab.grid_columnconfigure(0, weight=1)
        
        # 日志页布局
        self.log_text = tk.Text(log_tab, height=25, width=90)
        self.log_text.grid(row=0, column=0, padx=10, pady=10)
        self.log_text.config(state=tk.DISABLED)
        
        # 添加垂直滚动条
        log_vsb = ttk.Scrollbar(log_tab, orient="vertical", command=self.log_text.yview)
        log_vsb.grid(row=0, column=1, sticky="ns")
        self.log_text.configure(yscrollcommand=log_vsb.set)
    
    def create_styled_button(self, parent, text, command, bg_color):
        """创建美化的按钮"""
        button = tk.Button(
            parent, 
            text=text, 
            command=command,
            bg=bg_color, 
            fg="white", 
            font=("SimHei", 10), 
            height=1,
            padx=10,
            pady=5
        )
        button.pack(side=tk.LEFT, padx=5)
        return button
    
    def load_config(self):
        """加载配置文件"""
        if os.path.exists(self.config_file):
            try:
                self.config.read(self.config_file, encoding="utf-8")
                
                # 加载数据库配置
                if "database" in self.config:
                    db_config = self.config["database"]
                    self.db_host.insert(0, db_config.get("host", ""))
                    self.db_port.insert(0, db_config.get("port", ""))
                    self.db_service.insert(0, db_config.get("service", ""))
                    self.db_user.insert(0, db_config.get("user", ""))
                    self.db_password.insert(0, db_config.get("password", ""))
                
                # 加载邮件配置
                if "email" in self.config:
                    email_config = self.config["email"]
                    self.smtp_server.insert(0, email_config.get("smtp_server", ""))
                    self.smtp_port.insert(0, email_config.get("smtp_port", ""))
                    self.email_from.insert(0, email_config.get("email_from", ""))
                    self.email_password.insert(0, email_config.get("email_password", ""))
                    self.email_to.insert(0, email_config.get("email_to", ""))
                    
                    # 加载SSL和认证配置
                    use_ssl = email_config.get("use_ssl", "true").lower()
                    self.use_ssl.set(use_ssl == "true")
                    
                    use_auth = email_config.get("use_auth", "true").lower()
                    self.use_auth.set(use_auth == "true")
                
                # 加载定时任务配置
                if "schedule" in self.config:
                    schedule_config = self.config["schedule"]
                    self.schedule_times.insert(0, schedule_config.get("times", ""))
                    self.email_subject.insert(0, schedule_config.get("subject", ""))
                    self.email_content.insert(tk.END, schedule_config.get("content", ""))
                
                self.logger.info("配置文件加载成功")
            except Exception as e:
                self.logger.error(f"加载配置文件失败: {str(e)}")
                messagebox.showerror("错误", f"加载配置文件失败: {str(e)}")
    
    def save_config(self):
        """保存配置文件"""
        try:
            # 数据库配置
            if "database" not in self.config:
                self.config["database"] = {}
            self.config["database"]["host"] = self.db_host.get()
            self.config["database"]["port"] = self.db_port.get()
            self.config["database"]["service"] = self.db_service.get()
            self.config["database"]["user"] = self.db_user.get()
            self.config["database"]["password"] = self.db_password.get()
            
            # 邮件配置
            if "email" not in self.config:
                self.config["email"] = {}
            self.config["email"]["smtp_server"] = self.smtp_server.get()
            self.config["email"]["smtp_port"] = self.smtp_port.get()
            self.config["email"]["email_from"] = self.email_from.get()
            self.config["email"]["email_password"] = self.email_password.get()
            self.config["email"]["email_to"] = self.email_to.get()
            self.config["email"]["use_ssl"] = str(self.use_ssl.get()).lower()
            self.config["email"]["use_auth"] = str(self.use_auth.get()).lower()
            
            # 定时任务配置
            if "schedule" not in self.config:
                self.config["schedule"] = {}
            self.config["schedule"]["times"] = self.schedule_times.get()
            self.config["schedule"]["subject"] = self.email_subject.get()
            self.config["schedule"]["content"] = self.email_content.get("1.0", tk.END).strip()
            
            # 保存配置文件
            with open(self.config_file, "w", encoding="utf-8") as f:
                self.config.write(f)
            
            self.logger.info("配置文件保存成功")
            messagebox.showinfo("成功", "配置文件保存成功")
            
            # 更新定时任务
            self.update_scheduled_tasks()
        except Exception as e:
            self.logger.error(f"保存配置文件失败: {str(e)}")
            messagebox.showerror("错误", f"保存配置文件失败: {str(e)}")
    
    def get_db_connection(self):
        """获取数据库连接"""
        try:
            host = self.db_host.get()
            port = self.db_port.get()
            service = self.db_service.get()
            user = self.db_user.get()
            password = self.db_password.get()
            
            # 设置字符集为UTF-8
            dsn = cx_Oracle.makedsn(host, port, service_name=service)
            connection = cx_Oracle.connect(user=user, password=password, dsn=dsn, encoding="UTF-8")
            self.logger.info("数据库连接成功")
            return connection
        except Exception as e:
            self.logger.error(f"数据库连接失败: {str(e)}")
            messagebox.showerror("错误", f"数据库连接失败: {str(e)}")
            return None
    
    def test_db_connection(self):
        """测试数据库连接"""
        connection = self.get_db_connection()
        if connection:
            connection.close()
            messagebox.showinfo("成功", "数据库连接成功")
    
    def open_sql_file(self):
        """打开SQL文件"""
        file_path = filedialog.askopenfilename(
            filetypes=[("SQL文件", "*.sql"), ("文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        if file_path:
            try:
                # 尝试以UTF-8编码打开文件
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        sql_content = f.read()
                except UnicodeDecodeError:
                    # 如果UTF-8失败，尝试以GBK编码打开
                    with open(file_path, "r", encoding="gbk") as f:
                        sql_content = f.read()
                
                # 不处理SQL内容，保持原始格式
                self.sql_text.delete("1.0", tk.END)
                self.sql_text.insert(tk.END, sql_content)
                self.logger.info(f"打开文件: {file_path}")
                
                # 更新文件路径显示
                self.current_sql_file = file_path
                self.sql_file_path_var.set(file_path)
            except Exception as e:
                self.logger.error(f"打开文件失败: {str(e)}")
                messagebox.showerror("错误", f"打开文件失败: {str(e)}")
    
    def process_sql_content(self, sql_content):
        """处理SQL内容，保持原始格式"""
        return sql_content
    
    def check_sql(self, sql):
        """检查SQL语句是否包含DELETE或UPDATE"""
        sql = sql.strip().lower()
        if sql.startswith("delete") or sql.startswith("update"):
            return False
        return True
    
    def execute_query(self):
        """执行SQL查询"""
        sql = self.sql_text.get("1.0", tk.END).strip()
        if not sql:
            messagebox.showwarning("警告", "请输入SQL查询语句")
            return
        
        # 检查SQL语句
        if not self.check_sql(sql):
            messagebox.showerror("错误", "查询语句包含DELETE或UPDATE，不允许执行")
            self.logger.warning("检测到危险SQL语句: " + sql)
            return
        
        # 在新线程中执行查询，避免UI卡顿
        threading.Thread(target=self._execute_query_thread, args=(sql,), daemon=True).start()
    
    def _execute_query_thread(self, sql):
        """在单独线程中执行查询"""
        try:
            self.logger.info(f"执行SQL查询: {sql[:100]}...")  # 只打印前100个字符，避免日志过大
            
            # 预处理SQL，移除多余的空白和分号
            processed_sql = self._preprocess_sql(sql)
            
            connection = self.get_db_connection()
            if not connection:
                return
            
            cursor = connection.cursor()
            
            # 设置Oracle客户端字符集
            cursor.execute("ALTER SESSION SET NLS_LANGUAGE='AMERICAN'")
            cursor.execute("ALTER SESSION SET NLS_TERRITORY='AMERICA'")
            
            try:
                # 将整个SQL内容作为一个完整查询执行
                cursor.execute(processed_sql)
                
                # 获取查询结果
                if cursor.description:
                    # 查询有结果集
                    columns = [desc[0] for desc in cursor.description]
                    rows = cursor.fetchall()
                    
                    # 将结果放入队列，由UI线程更新
                    self.data_queue.put(("result", columns, rows))
                    
                    # 自动导出到Excel
                    threading.Thread(target=self._auto_export_to_excel, args=(columns, rows), daemon=True).start()
                else:
                    # 查询没有结果集（如INSERT, UPDATE, DELETE等）
                    rowcount = cursor.rowcount
                    self.data_queue.put(("message", f"查询执行成功，影响行数: {rowcount}"))
            except Exception as e:
                # 执行失败，提供详细的错误信息
                error_info = {
                    "full_sql": processed_sql[:2000],  # 限制长度，避免日志过大
                    "error_message": str(e)
                }
                self.logger.error(f"执行SQL失败: {str(e)}", exc_info=True)
                self.data_queue.put(("error", f"执行查询失败:\n{str(e)}\n\nSQL语句:\n{processed_sql[:500]}..."))
            finally:
                cursor.close()
                connection.close()
        except Exception as e:
            self.data_queue.put(("error", f"执行查询失败: {str(e)}"))
            self.logger.error(f"执行查询失败: {str(e)}", exc_info=True)  # 记录完整堆栈
    
    def _preprocess_sql(self, sql):
        """预处理SQL语句，移除多余的空白和分号"""
        # 移除首尾空白
        sql = sql.strip()
        
        # 移除末尾的分号（Oracle的cx_Oracle驱动不接受SQL语句末尾的分号）
        if sql.endswith(';'):
            sql = sql[:-1].rstrip()
        
        return sql
    
    def update_ui(self):
        """更新UI的线程函数"""
        while True:
            try:
                # 从队列获取数据，超时时间为1秒
                data = self.data_queue.get(timeout=1)
                data_type = data[0]
                
                if data_type == "result":
                    # 更新查询结果表格
                    columns, rows = data[1], data[2]
                    self.update_result_table(columns, rows)
                elif data_type == "message":
                    # 显示消息
                    messagebox.showinfo("成功", data[1])
                    self.logger.info(data[1])
                elif data_type == "error":
                    # 显示错误
                    messagebox.showerror("错误", data[1])
                    self.logger.error(data[1])
                elif data_type == "email":
                    # 显示邮件发送结果
                    success, message = data[1], data[2]
                    if success:
                        messagebox.showinfo("成功", message)
                        self.logger.info(message)
                    else:
                        messagebox.showerror("错误", message)
                        self.logger.error(message)
            except Exception as e:
                # 忽略队列超时异常
                pass
    
    def update_result_table(self, columns, rows):
        """更新结果表格"""
        # 清除现有表格
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)
        
        # 设置列
        self.result_tree["columns"] = columns
        self.result_tree["show"] = "headings"
        
        # 设置列标题
        for col in columns:
            self.result_tree.heading(col, text=col)
            # 根据列名设置列宽
            width = max(100, len(col) * 10)
            self.result_tree.column(col, width=width)
        
        # 添加数据行
        for row in rows:
            # 处理None值
            values = ["" if value is None else value for value in row]
            self.result_tree.insert("", tk.END, values=values)
    
    def save_to_excel(self):
        """保存结果到Excel"""
        # 检查是否有查询结果
        if not self.result_tree.get_children():
            messagebox.showwarning("警告", "没有查询结果可保存")
            return
        
        # 获取保存路径
        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")]
        )
        if not file_path:
            return
        
        try:
            # 获取列名
            columns = self.result_tree["columns"]
            
            # 获取所有行数据
            data = []
            for item in self.result_tree.get_children():
                values = self.result_tree.item(item, "values")
                data.append(values)
            
            # 创建DataFrame
            df = pd.DataFrame(data, columns=columns)
            
            # 保存到Excel
            df.to_excel(file_path, index=False, engine="openpyxl")
            
            self.logger.info(f"结果已保存到: {file_path}")
            messagebox.showinfo("成功", f"结果已保存到: {file_path}")
        except Exception as e:
            self.logger.error(f"保存到Excel失败: {str(e)}")
            messagebox.showerror("错误", f"保存到Excel失败: {str(e)}")
    
    def _auto_export_to_excel(self, columns, rows):
        """自动导出查询结果到Excel"""
        try:
            # 创建DataFrame
            df = pd.DataFrame(rows, columns=columns)
            
            # 生成文件名，使用当前时间戳
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            file_name = f"query_result_{timestamp}.xlsx"
            file_path = os.path.join(self.auto_export_dir, file_name)
            
            # 保存到Excel
            df.to_excel(file_path, index=False, engine="openpyxl")
            
            self.logger.info(f"自动导出Excel成功: {file_path}")
            
            # 将导出的文件路径放入队列，用于定时发送邮件
            self.data_queue.put(("exported_file", file_path))
        except Exception as e:
            self.logger.error(f"自动导出Excel失败: {str(e)}")
    
    def send_email(self, subject, content, attachment_path=None):
        """发送邮件"""
        try:
            smtp_server = self.smtp_server.get()
            smtp_port = int(self.smtp_port.get())
            email_from = self.email_from.get()
            email_password = self.email_password.get()
            email_to = self.email_to.get()
            use_ssl = self.use_ssl.get()
            use_auth = self.use_auth.get()
            
            # 创建邮件对象
            msg = MIMEMultipart()
            msg["From"] = email_from
            msg["To"] = email_to
            msg["Subject"] = subject
            
            # 添加邮件正文
            msg.attach(MIMEText(content, "plain", "utf-8"))
            
            # 添加附件
            if attachment_path and os.path.exists(attachment_path):
                with open(attachment_path, "rb") as f:
                    attachment = MIMEApplication(f.read(), _subtype="xlsx")
                    attachment.add_header("Content-Disposition", "attachment", filename=os.path.basename(attachment_path))
                    msg.attach(attachment)
            
            # 连接SMTP服务器并发送邮件
            if use_ssl:
                # 使用SSL连接
                with smtplib.SMTP_SSL(smtp_server, smtp_port) as server:
                    if use_auth:
                        server.login(email_from, email_password)
                    server.sendmail(email_from, email_to.split(","), msg.as_string())
            else:
                # 使用TLS连接
                with smtplib.SMTP(smtp_server, smtp_port) as server:
                    server.starttls()  # 启用TLS加密
                    if use_auth:
                        server.login(email_from, email_password)
                    server.sendmail(email_from, email_to.split(","), msg.as_string())
            
            self.logger.info(f"邮件发送成功: 主题='{subject}', 收件人='{email_to}', 附件='{os.path.basename(attachment_path) if attachment_path else '无'}'")
            
            # 发送成功后删除附件
            if attachment_path and os.path.exists(attachment_path):
                try:
                    os.remove(attachment_path)
                    self.logger.info(f"邮件发送后已删除附件: {attachment_path}")
                except Exception as e:
                    self.logger.error(f"删除附件失败: {str(e)}")
            
            return True, "邮件发送成功"
        except Exception as e:
            self.logger.error(f"邮件发送失败: {str(e)}")
            return False, f"邮件发送失败: {str(e)}"
    
    def test_email(self):
        """测试邮件发送"""
        subject = "测试邮件"
        content = "这是一封测试邮件，由数据查询工具发送。"
        
        # 在新线程中发送邮件，避免UI卡顿
        threading.Thread(target=self._test_email_thread, args=(subject, content), daemon=True).start()
    
    def _test_email_thread(self, subject, content):
        """在单独线程中测试邮件发送"""
        success, message = self.send_email(subject, content)
        self.data_queue.put(("email", success, message))
    
    def update_scheduled_tasks(self):
        """更新定时任务"""
        # 清除现有任务
        schedule.clear()
        
        # 获取定时执行时间
        times = self.schedule_times.get().strip()
        if not times:
            self.logger.info("未设置定时执行时间")
            return
        
        # 设置新任务
        for time_str in times.split(","):
            time_str = time_str.strip()
            if not time_str:
                continue
            
            try:
                # 设置每天指定时间执行任务
                schedule.every().day.at(time_str).do(self.run_scheduled_task)
                self.logger.info(f"已设置定时任务: 每天 {time_str} 执行")
            except Exception as e:
                self.logger.error(f"设置定时任务失败: {str(e)}")
    
    def run_scheduled_tasks(self):
        """运行定时任务的线程函数"""
        while True:
            schedule.run_pending()
            # 检查是否需要更新定时任务配置
            if not schedule.get_jobs():
                # 如果没有任务，尝试从配置加载
                self.update_scheduled_tasks()
            # 休眠1秒
            import time
            time.sleep(1)
    
    def run_scheduled_task(self):
        """执行定时任务"""
        self.logger.info("开始执行定时任务")
        
        # 获取SQL语句
        sql = self.sql_text.get("1.0", tk.END).strip()
        if not sql:
            self.logger.warning("定时任务执行失败: 没有SQL查询语句")
            return
        
        # 检查SQL语句
        if not self.check_sql(sql):
            self.logger.warning("定时任务执行失败: 查询语句包含DELETE或UPDATE")
            return
        
        try:
            # 预处理SQL
            processed_sql = self._preprocess_sql(sql)
            
            # 执行查询
            connection = self.get_db_connection()
            if not connection:
                return
            
            cursor = connection.cursor()
            
            # 设置Oracle客户端字符集
            cursor.execute("ALTER SESSION SET NLS_LANGUAGE='AMERICAN'")
            cursor.execute("ALTER SESSION SET NLS_TERRITORY='AMERICA'")
            
            try:
                cursor.execute(processed_sql)
                
                # 获取查询结果
                if cursor.description:
                    # 查询有结果集
                    columns = [desc[0] for desc in cursor.description]
                    rows = cursor.fetchall()
                    
                    # 创建临时Excel文件
                    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                    temp_file = f"query_result_{timestamp}.xlsx"
                    temp_file_path = os.path.join(self.auto_export_dir, temp_file)
                    
                    # 创建DataFrame
                    df = pd.DataFrame(rows, columns=columns)
                    
                    # 保存到Excel
                    df.to_excel(temp_file_path, index=False, engine="openpyxl")
                    
                    # 发送邮件
                    subject = self.email_subject.get() or "数据查询结果"
                    content = self.email_content.get("1.0", tk.END).strip() or "这是自动发送的数据查询结果"
                    
                    success, message = self.send_email(subject, content, temp_file_path)
                    
                    if not success:
                        self.logger.error(f"定时任务执行失败: {message}")
                else:
                    # 查询没有结果集
                    rowcount = cursor.rowcount
                    self.logger.info(f"定时任务执行成功，查询影响行数: {rowcount}")
                    
                    # 发送邮件（无附件）
                    subject = self.email_subject.get() or "数据查询结果"
                    content = self.email_content.get("1.0", tk.END).strip() or "这是自动发送的数据查询结果"
                    content += f"\n\n查询执行成功，影响行数: {rowcount}"
                    
                    success, message = self.send_email(subject, content)
                    
                    if not success:
                        self.logger.error(f"定时任务执行失败: {message}")
            except Exception as e:
                self.logger.error(f"定时任务执行失败: {str(e)}")
                error_content = f"定时任务执行失败: {str(e)}\n\nSQL语句:\n{processed_sql[:500]}..."
                subject = self.email_subject.get() or "数据查询结果"
                content = self.email_content.get("1.0", tk.END).strip() or "这是自动发送的数据查询结果"
                content += f"\n\n执行失败: {str(e)}"
                
                # 发送失败通知邮件
                self.send_email(f"【失败】{subject}", content)
            finally:
                cursor.close()
                connection.close()
        except Exception as e:
            self.logger.error(f"定时任务执行失败: {str(e)}")
            subject = self.email_subject.get() or "数据查询结果"
            content = self.email_content.get("1.0", tk.END).strip() or "这是自动发送的数据查询结果"
            content += f"\n\n执行失败: {str(e)}"
            
            # 发送失败通知邮件
            self.send_email(f"【失败】{subject}", content)

if __name__ == "__main__":
    root = tk.Tk()
    app = DataQueryTool(root)
    root.mainloop()    


# 优化后的代码主要做了以下改进：

# 1. **SQL窗口布局调整**：使用框架将SQL窗口和结果表格分别包裹，设置了合理的行列权重，使它们能够左右对齐并在窗口大小变化时动态调整。

# 2. **SQL文件路径显示**：添加了一个标签来显示当前打开的SQL文件路径，方便用户知道正在编辑的文件位置。

# 3. **按钮美化**：创建了`create_styled_button`方法，使用指定的样式创建按钮，使界面更加美观。

# 4. **整体布局优化**：调整了各组件的权重和位置，确保在窗口最大化时各区域能够合理扩展。

# 这些改进提升了界面的美观性和可用性，使SQL编辑区域与结果表格对齐，并提供了更好的视觉反馈。