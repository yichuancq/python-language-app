import os
import sqlite3
import configparser
import cx_Oracle
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime, timedelta
import logging
from logging.handlers import TimedRotatingFileHandler
from matplotlib.dates import DateFormatter
import threading
import queue
from tkinter.scrolledtext import ScrolledText

# 设置中文字体
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
plt.rcParams["axes.unicode_minus"] = False  # 解决负号显示问题

class DatabaseThread(threading.Thread):
    """数据库操作线程，用于在后台执行耗时的数据库查询任务"""
    def __init__(self, config, date_str, result_queue):
        super().__init__()
        self.config = config
        self.date_str = date_str
        self.result_queue = result_queue
        self.is_running = True
        
    def run(self):
        try:
            if not self.is_running:
                return
                
            # 连接Oracle数据库
            host = self.config['ORACLE']['host']
            port = self.config['ORACLE']['port']
            sid = self.config['ORACLE']['sid']
            username = self.config['ORACLE']['username']
            password = self.config['ORACLE']['password']
            
            dsn = cx_Oracle.makedsn(host, port, sid=sid)
            oracle_conn = cx_Oracle.connect(username, password, dsn)
            
            # 执行SQL查询
            cursor = oracle_conn.cursor()
            query = f'''
            SELECT fexd, COUNT(*) AS 测试库记录数,
            (SELECT sum(a.adno) AS ADNOPro FROM FLT_ALL_DATA@from159To88Link a
            WHERE state = 0 AND to_char(decode(flio, 'I', frlt, 'O', frtt), 'yyyymmdd') = '{self.date_str}') AS 正式库成人,
            (SELECT sum(a.adno) AS ADNOTest FROM FLT_ALL_DATA a
            WHERE state = 0 AND to_char(decode(flio, 'I', frlt, 'O', frtt), 'yyyymmdd') = '{self.date_str}') AS 测试库成人
            
            FROM FLT_ALL_DATA WHERE state = 0  
            GROUP BY FEXD HAVING FEXD = '{self.date_str}'
            '''
            
            cursor.execute(query)
            results = cursor.fetchall()
            
            # 关闭连接
            oracle_conn.close()
            
            # 发送结果到队列
            if self.is_running:
                self.result_queue.put(('success', results))
            
        except Exception as e:
            # 发送错误到队列
            if self.is_running:
                self.result_queue.put(('error', str(e)))
    
    def stop(self):
        self.is_running = False

class DataSamplingTool:
    def __init__(self, root):
        self.root = root
        self.root.title("数据抽样查询工具")
        self.root.geometry("1200x800")
        
        # 初始化日志系统
        self.init_logging()
        self.logger.info("程序启动")
        
        # 初始化数据库连接
        self.oracle_conn = None
        self.sqlite_conn = None
        
        # 初始化配置文件
        self.config_file = "dbCfg.ini"
        self.load_config()
        
        # 创建UI
        self.init_ui()
        
        # 初始化计时器
        self.timer_running = False
        self.sample_interval = 5 * 60 * 1000  # 默认5分钟
        
        # 数据库线程
        self.db_thread = None
        self.result_queue = queue.Queue()
        
        # 连接SQLite数据库并加载数据
        self.connect_sqlite()
        self.load_sqlite_data()
        
        # 启动队列处理
        self.process_queue()
    
    def init_logging(self):
        # 创建logs目录
        if not os.path.exists("logs"):
            os.makedirs("logs")
        
        # 配置日志系统
        self.logger = logging.getLogger("DataSamplingTool")
        self.logger.setLevel(logging.INFO)
        
        # 创建文件处理器，每天生成一个新的日志文件
        log_file = os.path.join("logs", f"sampling_{datetime.now().strftime('%Y%m%d')}.log")
        file_handler = TimedRotatingFileHandler(log_file, when="midnight", backupCount=7, encoding="utf-8")
        
        # 创建控制台处理器
        console_handler = logging.StreamHandler()
        
        # 创建格式化器
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # 添加处理器
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def init_ui(self):
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建控制面板
        control_frame = ttk.LabelFrame(main_frame, text="控制区", padding="10")
        control_frame.pack(fill=tk.X, pady=5)
        
        # 添加采样时间下拉框
        ttk.Label(control_frame, text="采样间隔:").grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)
        self.sample_interval_var = tk.StringVar(value="5分钟")
        interval_combo = ttk.Combobox(control_frame, textvariable=self.sample_interval_var, 
                                      values=["5分钟", "10分钟", "20分钟", "30分钟", "40分钟", "60分钟"],
                                      width=10)
        interval_combo.grid(row=0, column=1, padx=5, pady=5, sticky=tk.W)
        interval_combo.bind("<<ComboboxSelected>>", self.update_timer)
        
        # 添加开始/停止按钮
        self.start_stop_btn = ttk.Button(control_frame, text="开始采样", command=self.toggle_sampling)
        self.start_stop_btn.grid(row=0, column=2, padx=5, pady=5, sticky=tk.W)
        
        # 添加手动查询按钮
        self.query_btn = ttk.Button(control_frame, text="手动查询", command=self.manual_query)
        self.query_btn.grid(row=0, column=3, padx=5, pady=5, sticky=tk.W)
        
        # 添加清空按钮
        self.clear_btn = ttk.Button(control_frame, text="清空数据", command=self.clear_data)
        self.clear_btn.grid(row=0, column=4, padx=5, pady=5, sticky=tk.W)
        
        # 添加配置按钮
        self.config_btn = ttk.Button(control_frame, text="数据库配置", command=self.configure_database)
        self.config_btn.grid(row=0, column=5, padx=5, pady=5, sticky=tk.W)
        
        # 添加日期选择器
        ttk.Label(control_frame, text="查询日期:").grid(row=0, column=6, padx=5, pady=5, sticky=tk.W)
        self.date_var = tk.StringVar(value=datetime.now().strftime("%Y%m%d"))
        self.date_entry = ttk.Entry(control_frame, textvariable=self.date_var, width=10)
        self.date_entry.grid(row=0, column=7, padx=5, pady=5, sticky=tk.W)
        
        # 添加日期选择按钮
        ttk.Button(control_frame, text="选择日期", command=self.select_date).grid(row=0, column=8, padx=5, pady=5, sticky=tk.W)
        
        # 添加图表类型选择
        ttk.Label(control_frame, text="图表类型:").grid(row=0, column=9, padx=5, pady=5, sticky=tk.W)
        self.chart_type_var = tk.StringVar(value="bar")
        
        ttk.Radiobutton(control_frame, text="柱状图", variable=self.chart_type_var, value="bar").grid(row=0, column=10, padx=5, pady=5, sticky=tk.W)
        ttk.Radiobutton(control_frame, text="折线图", variable=self.chart_type_var, value="line").grid(row=0, column=11, padx=5, pady=5, sticky=tk.W)
        
        # 创建选项卡
        self.tab_control = ttk.Notebook(main_frame)
        self.tab_control.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 创建数据表格选项卡
        self.table_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.table_tab, text="数据表格")
        
        # 创建表格框架
        table_frame = ttk.Frame(self.table_tab)
        table_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建滚动条
        scrollbar = ttk.Scrollbar(table_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 创建数据表格
        columns = ["ID", "fexd", "测试库记录数", "正式库成人", "测试库成人"]
        self.data_table = ttk.Treeview(table_frame, columns=columns, show="headings", yscrollcommand=scrollbar.set)
        
        for col in columns:
            self.data_table.heading(col, text=col)
            self.data_table.column(col, width=100, anchor=tk.CENTER)
        
        self.data_table.pack(fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.data_table.yview)
        
        # 创建图表选项卡
        self.chart_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.chart_tab, text="数据图表")
        
        # 创建图表框架
        chart_frame = ttk.Frame(self.chart_tab)
        chart_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建图表
        self.figure = Figure(figsize=(10, 8))
        self.canvas = FigureCanvasTkAgg(self.figure, master=chart_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # 创建日志选项卡
        self.log_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.log_tab, text="日志")
        
        # 创建日志文本框
        self.log_text = ScrolledText(self.log_tab, wrap=tk.WORD, width=80, height=20)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_text.config(state=tk.DISABLED)
        
        # 设置状态栏
        self.status_var = tk.StringVar(value="就绪")
        self.status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def load_config(self):
        # 加载或创建配置文件
        self.config = configparser.ConfigParser()
        
        if os.path.exists(self.config_file):
            self.config.read(self.config_file)
            self.logger.info(f"成功加载配置文件: {self.config_file}")
        else:
            # 创建默认配置
            self.config['ORACLE'] = {
                'host': 'test',
                'port': '1521',
                'sid': 'orcl',
                'username': 'test',
                'password': 'test'
            }
            self.config['SQLITE'] = {
                'database': 'sample_data.db'
            }
            with open(self.config_file, 'w') as f:
                self.config.write(f)
            self.logger.info(f"创建新的配置文件: {self.config_file}")
    
    def connect_oracle(self):
        # 连接Oracle数据库
        try:
            host = self.config['ORACLE']['host']
            port = self.config['ORACLE']['port']
            sid = self.config['ORACLE']['sid']
            username = self.config['ORACLE']['username']
            password = self.config['ORACLE']['password']
            
            self.logger.info(f"尝试连接Oracle数据库: {host}:{port}/{sid}")
            dsn = cx_Oracle.makedsn(host, port, sid=sid)
            self.oracle_conn = cx_Oracle.connect(username, password, dsn)
            self.logger.info("Oracle数据库连接成功")
            return True
        except Exception as e:
            error_msg = f"无法连接到Oracle数据库: {str(e)}"
            self.logger.error(error_msg)
            messagebox.showerror("数据库连接错误", error_msg)
            return False
    
    def connect_sqlite(self):
        # 连接SQLite数据库
        try:
            db_file = self.config['SQLITE']['database']
            
            # 检查数据库文件是否存在
            db_exists = os.path.exists(db_file)
            self.logger.info(f"SQLite数据库文件存在: {db_exists}")
            
            self.logger.info(f"尝试连接SQLite数据库: {db_file}")
            self.sqlite_conn = sqlite3.connect(db_file)
            
            # 如果数据库不存在，会创建一个新的
            if not db_exists:
                messagebox.showinfo("提示", f"SQLite数据库文件不存在，已创建新数据库: {db_file}")
            
            self.create_sqlite_tables()
            self.logger.info("SQLite数据库连接成功")
            return True
        except Exception as e:
            error_msg = f"无法连接到SQLite数据库: {str(e)}"
            self.logger.error(error_msg)
            messagebox.showerror("数据库连接错误", error_msg)
            return False
    
    def load_sqlite_data(self):
        # 加载SQLite数据并显示
        if not self.sqlite_conn:
            return
        
        try:
            # 检查数据表是否存在
            cursor = self.sqlite_conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sample_data'")
            table_exists = cursor.fetchone()
            
            if not table_exists:
                self.logger.info("数据表不存在，无法加载数据")
                return
            
            # 检查数据表中是否有数据
            cursor.execute("SELECT COUNT(*) FROM sample_data")
            count = cursor.fetchone()[0]
            
            if count > 0:
                self.logger.info(f"SQLite数据库中有 {count} 条数据，开始加载")
                self.update_table()
                self.update_charts()
                self.logger.info("SQLite数据加载完成")
            else:
                self.logger.info("SQLite数据库中没有数据")
                # 清空图表
                self.figure.clear()
                self.canvas.draw()
        except Exception as e:
            error_msg = f"加载SQLite数据失败: {str(e)}"
            self.logger.error(error_msg)
    
    def create_sqlite_tables(self):
        # 创建SQLite表
        try:
            cursor = self.sqlite_conn.cursor()
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS sample_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fexd TEXT,
                test_records INTEGER,
                formal_adults INTEGER,
                test_adults INTEGER,
                query_time TEXT
            )
            ''')
            self.sqlite_conn.commit()
            self.logger.info("SQLite表创建成功")
        except Exception as e:
            self.logger.error(f"SQLite表创建失败: {str(e)}")
    
    def manual_query(self):
        # 执行手动查询
        self.query_data()
        self.logger.info("执行手动查询")
    
    def query_data(self):
        """执行数据库查询，使用单独线程处理"""
        # 如果已有线程在运行，不重复启动
        if self.db_thread and self.db_thread.is_alive():
            messagebox.showinfo("提示", "正在进行查询，请等待...")
            return
        
        # 获取当前选择的日期
        current_date = self.date_var.get()
        self.logger.info(f"开始查询数据，日期: {current_date}")
        
        # 更新状态栏
        self.status_var.set(f"正在查询 {current_date} 的数据...")
        
        # 创建并启动数据库线程
        self.db_thread = DatabaseThread(self.config, current_date, self.result_queue)
        self.db_thread.start()
    
    def process_queue(self):
        """处理线程队列中的消息"""
        try:
            while not self.result_queue.empty():
                result_type, data = self.result_queue.get()
                
                if result_type == 'success':
                    self.on_query_finished(data)
                elif result_type == 'error':
                    self.on_query_error(data)
        except Exception as e:
            self.logger.error(f"处理队列消息失败: {str(e)}")
        
        # 每100ms检查一次队列
        self.root.after(100, self.process_queue)
    
    def on_query_finished(self, results):
        """处理查询完成的结果"""
        current_date = self.date_var.get()
        
        # 保存到SQLite，即使结果为空也保存
        self.save_to_sqlite(results, current_date)
        
        # 更新表格
        self.update_table()
        
        # 更新图表
        self.update_charts()
        
        # 更新状态栏
        if len(results) == 0:
            self.status_var.set(f"查询完成，{current_date} 的结果为空")
        else:
            self.status_var.set(f"查询完成，已获取 {len(results)} 条数据")
        
        self.logger.info(f"查询处理完成，获取到 {len(results)} 条数据")
        
        # 如果是自动采样模式，查询完成后重新启动计时器
        if self.timer_running:
            self.update_timer()
            self.root.after(self.sample_interval, self.sample_data)
    
    def on_query_error(self, error_msg):
        """处理查询过程中的错误"""
        self.logger.error(f"查询过程中发生错误: {error_msg}")
        messagebox.showerror("查询错误", f"查询失败: {error_msg}")
        self.status_var.set("查询失败")
        
        # 如果是自动采样模式，错误发生后重新启动计时器
        if self.timer_running:
            self.update_timer()
            self.root.after(self.sample_interval, self.sample_data)
    
    def save_to_sqlite(self, results, fexd):
        # 保存查询结果到SQLite，即使结果为空也保存
        if not self.sqlite_conn:
            return
        
        try:
            cursor = self.sqlite_conn.cursor()
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # 如果结果为空，创建一条全为0的数据记录
            if not results:
                cursor.execute('''
                INSERT INTO sample_data (fexd, test_records, formal_adults, test_adults, query_time)
                VALUES (?, ?, ?, ?, ?)
                ''', (fexd, 0, 0, 0, current_time))
                self.logger.info(f"保存零值数据到SQLite: fexd={fexd}, 测试库记录数=0, 正式库成人=0, 测试库成人=0")
            else:
                # 保存实际查询结果
                for result in results:
                    fexd_val = result[0] if result[0] else fexd
                    test_records = result[1] if result[1] else 0
                    formal_adults = result[2] if result[2] else 0
                    test_adults = result[3] if result[3] else 0
                    
                    cursor.execute('''
                    INSERT INTO sample_data (fexd, test_records, formal_adults, test_adults, query_time)
                    VALUES (?, ?, ?, ?, ?)
                    ''', (fexd_val, test_records, formal_adults, test_adults, current_time))
                    self.logger.info(f"保存数据到SQLite: fexd={fexd_val}, 测试库记录数={test_records}, 正式库成人={formal_adults}, 测试库成人={test_adults}")
            
            self.sqlite_conn.commit()
            self.logger.info("数据保存到SQLite成功")
        except Exception as e:
            self.logger.error(f"数据保存到SQLite失败: {str(e)}")
    
    def update_table(self):
        # 更新数据表格
        if not self.sqlite_conn:
            return
        
        try:
            # 清空表格
            for item in self.data_table.get_children():
                self.data_table.delete(item)
            
            cursor = self.sqlite_conn.cursor()
            cursor.execute('''
            SELECT id, fexd, test_records, formal_adults, test_adults 
            FROM sample_data ORDER BY id DESC
            ''')
            results = cursor.fetchall()
            
            for result in results:
                self.data_table.insert("", tk.END, values=result)
            
            self.logger.info(f"更新数据表格，显示 {len(results)} 条记录")
        except Exception as e:
            self.logger.error(f"更新数据表格失败: {str(e)}")
    
    def update_charts(self):
        # 更新图表
        if not self.sqlite_conn:
            return
        
        try:
            # 获取数据
            df = pd.read_sql_query('''
            SELECT query_time, formal_adults, test_adults 
            FROM sample_data ORDER BY query_time
            ''', self.sqlite_conn)
            
            if df.empty:
                self.logger.info("没有数据可用于图表更新")
                # 清空图表
                self.figure.clear()
                self.canvas.draw()
                return
            
            # 清空图表
            self.figure.clear()
            
            # 创建子图
            ax = self.figure.add_subplot(111)
            
            # 确保数据类型正确
            df['formal_adults'] = df['formal_adults'].astype(int)
            df['test_adults'] = df['test_adults'].astype(int)
            
            # 根据选择的图表类型绘制
            if self.chart_type_var.get() == "bar":
                # 绘制柱状图
                x = range(len(df))
                width = 0.35
                
                # 绘制正式库成人柱状图
                formal_bars = ax.bar([i - width/2 for i in x], df['formal_adults'], width, label='正式库成人', alpha=0.7)
                
                # 绘制测试库成人柱状图
                test_bars = ax.bar([i + width/2 for i in x], df['test_adults'], width, label='测试库成人', alpha=0.7)
                
                # 为柱状图添加数值标签
                for bar in formal_bars:
                    height = bar.get_height()
                    ax.text(bar.get_x() + bar.get_width()/2., height + 0.1,
                            f'{height}', ha='center', va='bottom')
                
                for bar in test_bars:
                    height = bar.get_height()
                    ax.text(bar.get_x() + bar.get_width()/2., height + 0.1,
                            f'{height}', ha='center', va='bottom')
                
                # 设置x轴刻度
                ax.set_xticks(x)
                ax.set_xticklabels(df['query_time'], rotation=45)
                
            else:
                # 绘制折线图
                # 将query_time转换为datetime对象
                df['query_time'] = pd.to_datetime(df['query_time'])
                
                # 绘制正式库成人折线图
                ax.plot(df['query_time'], df['formal_adults'], 'o-', label='正式库成人', linewidth=2)
                
                # 绘制测试库成人折线图
                ax.plot(df['query_time'], df['test_adults'], 's-', label='测试库成人', linewidth=2)
                
                # 为折线图添加数据点标签
                for i, row in df.iterrows():
                    ax.annotate(f"{row['formal_adults']}", 
                                (row['query_time'], row['formal_adults']),
                                textcoords="offset points", 
                                xytext=(0,10), 
                                ha='center')
                    
                    ax.annotate(f"{row['test_adults']}", 
                                (row['query_time'], row['test_adults']),
                                textcoords="offset points", 
                                xytext=(0,10), 
                                ha='center')
                
                # 设置x轴刻度和旋转
                ax.xaxis.set_major_formatter(DateFormatter('%Y-%m-%d %H:%M'))
                plt.xticks(rotation=45)
            
            # 设置图表标题和轴标签
            ax.set_title('正式库与测试库成人数量对比')
            ax.set_xlabel('查询时间')
            ax.set_ylabel('人数')
            
            # 添加图例
            ax.legend()
            
            # 确保零值数据在图表中显示
            y_min = min(df['formal_adults'].min(), df['test_adults'].min())
            y_max = max(df['formal_adults'].max(), df['test_adults'].max())
            ax.set_ylim(y_min - 0.5, y_max + max(1, y_max * 0.1))  # 确保有足够空间显示标签
            
            # 调整布局
            self.figure.tight_layout()
            self.canvas.draw()
            
            self.logger.info("图表更新成功")
        except Exception as e:
            self.logger.error(f"图表更新失败: {str(e)}")
    
    def update_timer(self, event=None):
        # 更新计时器间隔
        intervals = {"5分钟": 5*60*1000, "10分钟": 10*60*1000, 
                     "20分钟": 20*60*1000, "30分钟": 30*60*1000, 
                     "40分钟": 40*60*1000, "60分钟": 60*60*1000}
        
        interval = self.sample_interval_var.get()
        self.sample_interval = intervals[interval]
        self.logger.info(f"采样间隔更新为: {interval}")
    
    def toggle_sampling(self):
        # 切换采样状态
        if self.timer_running:
            # 停止采样
            self.timer_running = False
            if self.db_thread and self.db_thread.is_alive():
                self.db_thread.stop()
            self.start_stop_btn.config(text="开始采样")
            self.logger.info("停止自动采样")
            self.status_var.set("自动采样已停止")
        else:
            # 开始采样
            self.timer_running = True
            self.update_timer()
            self.sample_data()  # 立即执行一次采样
            self.start_stop_btn.config(text="停止采样")
            self.logger.info(f"开始自动采样，间隔: {self.sample_interval_var.get()}")
            self.status_var.set(f"自动采样已启动，间隔: {self.sample_interval_var.get()}")
    
    def sample_data(self):
        # 定时采样数据
        if self.timer_running:
            self.logger.info("执行定时采样")
            self.query_data()
    
    def select_date(self):
        # 日期选择对话框
        from tkinter import simpledialog
        
        date_str = simpledialog.askstring("选择日期", "请输入日期 (格式: YYYYMMDD):", 
                                        initialvalue=datetime.now().strftime("%Y%m%d"),
                                        parent=self.root)
        
        if date_str:
            self.date_var.set(date_str)
    
    def configure_database(self):
        # 数据库配置对话框
        file_path = filedialog.askopenfilename(
            title="选择数据库配置文件",
            filetypes=[("配置文件", "*.ini"), ("所有文件", "*.*")]
        )
        
        if file_path:
            self.config_file = file_path
            self.load_config()
            self.logger.info(f"已切换到新的配置文件: {file_path}")
            messagebox.showinfo("配置更新", f"已加载配置文件: {file_path}")
        else:
            self.logger.info("用户取消了配置文件选择")
    
    def clear_data(self):
        # 清空SQLite数据
        reply = messagebox.askyesno("确认清空", "确定要清空所有数据吗？此操作不可恢复！")
        
        if reply:
            try:
                if not self.sqlite_conn:
                    if not self.connect_sqlite():
                        return
                
                cursor = self.sqlite_conn.cursor()
                cursor.execute('DELETE FROM sample_data')
                self.sqlite_conn.commit()
                
                # 重置自增ID
                cursor.execute('DELETE FROM sqlite_sequence WHERE name="sample_data"')
                self.sqlite_conn.commit()
                
                self.logger.info("已清空SQLite数据库中的所有数据")
                
                # 更新UI
                self.update_table()
                self.update_charts()
                
                messagebox.showinfo("操作成功", "已成功清空所有数据")
                self.status_var.set("数据已清空")
            except Exception as e:
                error_msg = f"清空数据失败: {str(e)}"
                self.logger.error(error_msg)
                messagebox.showerror("操作失败", error_msg)
                self.status_var.set("清空数据失败")

if __name__ == "__main__":
    root = tk.Tk()
    app = DataSamplingTool(root)
    root.mainloop()
