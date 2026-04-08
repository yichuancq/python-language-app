import sys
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

# 设置中文字体
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
plt.rcParams["axes.unicode_minus"] = False  # 解决负号显示问题

class DataSamplingTool:
    def __init__(self, root):
        self.root = root
        self.root.title("数据采样查询工具")
        self.root.geometry("1200x800")
        
        # 初始化日志系统
        self.init_logging()
        self.logger.info("程序启动")
        
        # 初始化数据库连接
        self.oracle_conn = None
        self.sqlite_conn = None
        
        # 图表配置
        self.chart_config = {
            'time_range': '3h',  # 默认显示最近3小时数据
            'show_test_record': True,
            'show_formal_adult': True,
            'show_test_adult': True
        }
        
        # 初始化配置文件
        self.config_file = "dbCfg.ini"
        self.load_config()
        
        # 创建UI
        self.init_ui()
        
        # 初始化计时器
        self.sample_interval = 300000  # 默认5分钟(毫秒)
        self.timer_id = None
        self.is_sampling = True  # 默认开启自动采样
        
        # 连接SQLite数据库并加载数据
        self.connect_sqlite()
        self.load_sqlite_data()
        
        # 启动自动采样
        self.start_auto_sampling()
    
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
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=5)
        
        # 添加采样时间下拉框
        ttk.Label(control_frame, text="采样间隔:").pack(side=tk.LEFT, padx=5)
        self.sample_interval_var = tk.StringVar()
        self.sample_interval_combo = ttk.Combobox(
            control_frame, 
            textvariable=self.sample_interval_var,
            values=["5分钟", "10分钟", "20分钟", "30分钟", "40分钟", "60分钟"],
            width=10
        )
        self.sample_interval_combo.current(0)  # 默认选择5分钟
        self.sample_interval_combo.pack(side=tk.LEFT, padx=5)
        self.sample_interval_combo.bind("<<ComboboxSelected>>", self.update_timer)
        
        # 添加开始/停止按钮
        self.start_stop_btn = ttk.Button(control_frame, text="停止采样", command=self.toggle_sampling)
        self.start_stop_btn.pack(side=tk.LEFT, padx=5)
        
        # 添加手动查询按钮
        self.query_btn = ttk.Button(control_frame, text="手动查询", command=self.manual_query)
        self.query_btn.pack(side=tk.LEFT, padx=5)
        
        # 添加清空按钮
        self.clear_btn = ttk.Button(control_frame, text="清空采样数据", command=self.clear_data)
        self.clear_btn.pack(side=tk.LEFT, padx=5)
        
        # 添加配置按钮
        self.config_btn = ttk.Button(control_frame, text="数据库配置", command=self.configure_database)
        self.config_btn.pack(side=tk.LEFT, padx=5)
        
        # 添加日期选择器
        ttk.Label(control_frame, text="查询日期:").pack(side=tk.LEFT, padx=5)
        self.date_var = tk.StringVar()
        self.date_var.set(datetime.now().strftime("%Y%m%d"))
        self.date_label = ttk.Label(control_frame, textvariable=self.date_var)
        self.date_label.pack(side=tk.LEFT, padx=5)
        
        # 创建选项卡
        self.tab_control = ttk.Notebook(main_frame)
        self.tab_control.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 创建数据表格选项卡
        self.table_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.table_tab, text="数据表格")
        
        # 创建表格
        columns = ["ID", "日期", "测试库记录数", "正式库成人", "测试库成人", "查询时间"]
        self.data_table = ttk.Treeview(self.table_tab, columns=columns, show="headings")
        for col in columns:
            self.data_table.heading(col, text=col)
            self.data_table.column(col, width=100)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(self.table_tab, orient=tk.VERTICAL, command=self.data_table.yview)
        self.data_table.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.data_table.pack(fill=tk.BOTH, expand=True)
        
        # 创建图表选项卡
        self.chart_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.chart_tab, text="数据图表")
        
        # 创建图表配置框架
        self.chart_config_frame = ttk.LabelFrame(self.chart_tab, text="图表配置")
        self.chart_config_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # 添加时间范围选择
        ttk.Label(self.chart_config_frame, text="显示时间范围:").pack(side=tk.LEFT, padx=5)
        self.time_range_var = tk.StringVar(value=self.chart_config['time_range'])
        time_range_combo = ttk.Combobox(
            self.chart_config_frame,
            textvariable=self.time_range_var,
            values=["全部", "1h", "3h", "6h", "12h", "24h"],
            width=10
        )
        time_range_combo.pack(side=tk.LEFT, padx=5)
        time_range_combo.bind("<<ComboboxSelected>>", self.update_chart_config)
        
        # 添加数据系列选择
        ttk.Label(self.chart_config_frame, text="显示数据系列:").pack(side=tk.LEFT, padx=5)
        
        self.show_test_record_var = tk.BooleanVar(value=self.chart_config['show_test_record'])
        test_record_check = ttk.Checkbutton(
            self.chart_config_frame,
            text="测试库记录数",
            variable=self.show_test_record_var,
            command=self.update_chart_config
        )
        test_record_check.pack(side=tk.LEFT, padx=5)
        
        self.show_formal_adult_var = tk.BooleanVar(value=self.chart_config['show_formal_adult'])
        formal_adult_check = ttk.Checkbutton(
            self.chart_config_frame,
            text="正式库成人",
            variable=self.show_formal_adult_var,
            command=self.update_chart_config
        )
        formal_adult_check.pack(side=tk.LEFT, padx=5)
        
        self.show_test_adult_var = tk.BooleanVar(value=self.chart_config['show_test_adult'])
        test_adult_check = ttk.Checkbutton(
            self.chart_config_frame,
            text="测试库成人",
            variable=self.show_test_adult_var,
            command=self.update_chart_config
        )
        test_adult_check.pack(side=tk.LEFT, padx=5)
        
        # 添加刷新按钮
        refresh_btn = ttk.Button(
            self.chart_config_frame,
            text="刷新图表",
            command=self.update_charts
        )
        refresh_btn.pack(side=tk.LEFT, padx=5)
        
        # 创建图表
        self.figure = Figure(figsize=(10, 8))
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.chart_tab)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # 创建日志选项卡
        self.log_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.log_tab, text="日志")
        
        # 创建日志表格
        log_columns = ["时间", "级别", "模块", "消息"]
        self.log_table = ttk.Treeview(self.log_tab, columns=log_columns, show="headings")
        for col in log_columns:
            self.log_table.heading(col, text=col)
            self.log_table.column(col, width=200)
        
        # 添加滚动条
        log_scrollbar = ttk.Scrollbar(self.log_tab, orient=tk.VERTICAL, command=self.log_table.yview)
        self.log_table.configure(yscroll=log_scrollbar.set)
        log_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_table.pack(fill=tk.BOTH, expand=True)
    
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
                test_record_count INTEGER,
                formal_adult_count INTEGER,
                test_adult_count INTEGER,
                query_time TEXT
            )
            ''')
            self.sqlite_conn.commit()
            self.logger.info("SQLite表创建成功")
        except Exception as e:
            self.logger.error(f"SQLite表创建失败: {str(e)}")
    
    def manual_query(self):
        # 更新日期选择器为当前日期
        self.date_var.set(datetime.now().strftime("%Y%m%d"))
        
        # 执行查询
        self.query_data()
        self.logger.info("执行手动查询")
    
    def query_data(self):
        # 查询数据
        if not self.connect_oracle():
            return
        
        try:
            # 获取当前日期
            current_date = self.date_var.get()
            self.logger.info(f"开始查询数据，日期: {current_date}")
            
            # 执行查询
            cursor = self.oracle_conn.cursor()
            query = f'''
            SELECT fexd, COUNT(*) AS 测试库记录数,
            (SELECT sum(a.adno) AS ADNOPro FROM FLT_ALL_DATA@from159To88Link a
            WHERE state = 0 AND to_char(decode(flio, 'I', frlt, 'O', frtt), 'yyyymmdd') = '{current_date}') AS 正式库成人,
            (SELECT sum(a.adno) AS ADNOTest FROM FLT_ALL_DATA a
            WHERE state = 0 AND to_char(decode(flio, 'I', frlt, 'O', frtt), 'yyyymmdd') = '{current_date}') AS 测试库成人
            FROM FLT_ALL_DATA WHERE state = 0  
            GROUP BY FEXD HAVING FEXD = '{current_date}'
            '''
            
            self.logger.info(f"执行SQL查询: {query}")
            cursor.execute(query)
            results = cursor.fetchall()
            self.logger.info(f"查询完成，获取到 {len(results)} 条数据")
            
            # 关闭Oracle连接
            self.oracle_conn.close()
            self.oracle_conn = None
            self.logger.info("Oracle数据库连接已关闭")
            
            # 保存到SQLite
            self.save_to_sqlite(results)
            
            # 更新表格
            self.update_table()
            
            # 更新图表
            self.update_charts()
            
            self.logger.info(f"已查询{len(results)}条数据")
            # messagebox.showinfo("查询成功", f"已查询{len(results)}条数据")
        except Exception as e:
            error_msg = f"查询过程中发生错误: {str(e)}"
            self.logger.error(error_msg)
            messagebox.showerror("查询错误", error_msg)
            if self.oracle_conn:
                self.oracle_conn.close()
                self.oracle_conn = None
                self.logger.info("Oracle数据库连接已关闭")
    
    def save_to_sqlite(self, results):
        # 保存查询结果到SQLite
        if not self.sqlite_conn:
            return
        
        try:
            cursor = self.sqlite_conn.cursor()
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            for result in results:
                fexd = result[0] if result[0] else ""
                test_record_count = result[1] if result[1] else 0
                formal_adult_count = result[2] if result[2] else 0
                test_adult_count = result[3] if result[3] else 0
                
                cursor.execute('''
                INSERT INTO sample_data (fexd, test_record_count, formal_adult_count, test_adult_count, query_time)
                VALUES (?, ?, ?, ?, ?)
                ''', (fexd, test_record_count, formal_adult_count, test_adult_count, current_time))
                
                self.logger.info(f"保存数据到SQLite: 日期={fexd}, 测试库记录数={test_record_count}, 正式库成人={formal_adult_count}, 测试库成人={test_adult_count}, 查询时间={current_time}")
            
            self.sqlite_conn.commit()
            self.logger.info("数据保存到SQLite成功")
        except Exception as e:
            self.logger.error(f"数据保存到SQLite失败: {str(e)}")
    
    def update_table(self):
        # 更新数据表格
        if not self.sqlite_conn:
            return
        
        # 清空表格
        for item in self.data_table.get_children():
            self.data_table.delete(item)
        
        try:
            cursor = self.sqlite_conn.cursor()
            cursor.execute('SELECT id, fexd, test_record_count, formal_adult_count, test_adult_count, query_time FROM sample_data ORDER BY id DESC')
            results = cursor.fetchall()
            
            for result in results:
                self.data_table.insert('', tk.END, values=result)
            
            self.logger.info(f"更新数据表格，显示 {len(results)} 条记录")
        except Exception as e:
            self.logger.error(f"更新数据表格失败: {str(e)}")
    
    def update_chart_config(self, event=None):
        # 更新图表配置
        self.chart_config['time_range'] = self.time_range_var.get()
        self.chart_config['show_test_record'] = self.show_test_record_var.get()
        self.chart_config['show_formal_adult'] = self.show_formal_adult_var.get()
        self.chart_config['show_test_adult'] = self.show_test_adult_var.get()
        
        self.logger.info(f"图表配置更新: {self.chart_config}")
        self.update_charts()
    
    def update_charts(self):
        # 更新图表
        if not self.sqlite_conn:
            return
        
        try:
            # 获取数据
            df = pd.read_sql_query('SELECT query_time, test_record_count, formal_adult_count, test_adult_count FROM sample_data ORDER BY query_time', self.sqlite_conn)
            
            if df.empty:
                self.logger.info("没有数据可用于图表更新")
                # 清空图表
                self.figure.clear()
                self.canvas.draw()
                return
            
            # 转换时间格式
            df['query_time'] = pd.to_datetime(df['query_time'])
            
            # 根据时间范围筛选数据
            time_range = self.chart_config['time_range']
            if time_range != '全部':
                # 解析时间范围
                if time_range.endswith('h'):
                    hours = int(time_range[:-1])
                    cutoff_time = datetime.now() - timedelta(hours=hours)
                    df = df[df['query_time'] >= cutoff_time]
            
            if df.empty:
                self.logger.info(f"筛选后没有数据可用于图表更新，时间范围: {time_range}")
                # 清空图表
                self.figure.clear()
                self.canvas.draw()
                return
            
            # 清空图表
            self.figure.clear()
            
            # 创建图表
            ax = self.figure.add_subplot(111)
            
            # 设置x轴标签旋转角度
            plt.setp(ax.get_xticklabels(), rotation=45)
            
            # 计算每个数据点的位置和宽度
            x = range(len(df))
            width = 0.25
            
            # 绘制数据系列
            series_count = 0
            if self.chart_config['show_test_record']:
                ax.bar([pos - width for pos in x], df['test_record_count'], width=width, label='测试库记录数', color='blue')
                series_count += 1
            
            if self.chart_config['show_formal_adult']:
                ax.bar(x, df['formal_adult_count'], width=width, label='正式库成人', color='green')
                series_count += 1
            
            if self.chart_config['show_test_adult']:
                ax.bar([pos + width for pos in x], df['test_adult_count'], width=width, label='测试库成人', color='red')
                series_count += 1
            
            # 如果没有数据系列被选中，显示提示
            if series_count == 0:
                ax.text(0.5, 0.5, '请在图表配置中选择要显示的数据系列', 
                        horizontalalignment='center',
                        verticalalignment='center',
                        transform=ax.transAxes,
                        fontsize=12)
            else:
                # 设置图表标题和标签
                ax.set_title(f'数据采样趋势图 ({time_range})')
                ax.set_xlabel('查询时间')
                ax.set_ylabel('数量')
                
                # 设置x轴刻度和标签
                ax.set_xticks(x)
                ax.set_xticklabels(df['query_time'].dt.strftime('%H:%M:%S'))
                
                # 添加图例
                ax.legend()
            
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
        
        interval_text = self.sample_interval_var.get()
        self.sample_interval = intervals.get(interval_text, 300000)
        self.logger.info(f"采样间隔更新为: {interval_text}")
        
        # 如果处于采样状态，重新启动计时器
        if self.is_sampling:
            if self.timer_id is not None:
                self.root.after_cancel(self.timer_id)
            self.timer_id = self.root.after(self.sample_interval, self.sample_data)
    
    def toggle_sampling(self):
        # 切换采样状态
        if self.is_sampling:
            # 停止采样
            if self.timer_id is not None:
                self.root.after_cancel(self.timer_id)
                self.timer_id = None
            self.is_sampling = False
            self.start_stop_btn.config(text="开始采样")
            self.logger.info("停止自动采样")
        else:
            # 开始采样
            self.is_sampling = True
            self.start_stop_btn.config(text="停止采样")
            self.update_timer()  # 设置计时器
            self.sample_data()  # 立即执行一次采样
            self.logger.info(f"开始自动采样，间隔: {self.sample_interval_var.get()}")
    
    def start_auto_sampling(self):
        # 启动自动采样
        self.update_timer()  # 设置计时器
        self.sample_data()  # 立即执行一次采样
        self.logger.info(f"程序启动，开始自动采样，间隔: {self.sample_interval_var.get()}")
    
    def sample_data(self):
        # 定时采样数据
        if self.is_sampling:  # 只在采样状态下执行
            self.logger.info("执行定时采样")
            self.query_data()
            self.timer_id = self.root.after(self.sample_interval, self.sample_data)
    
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
        reply = messagebox.askquestion(
            "确认清空", 
            "确定要清空所有数据吗？此操作不可恢复！"
        )
        
        if reply == 'yes':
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
            except Exception as e:
                error_msg = f"清空数据失败: {str(e)}"
                self.logger.error(error_msg)
                messagebox.showerror("操作失败", error_msg)

if __name__ == "__main__":
    root = tk.Tk()
    app = DataSamplingTool(root)
    root.mainloop()