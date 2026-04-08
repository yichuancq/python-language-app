import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import configparser
import cx_Oracle
import threading
import time
import logging
from datetime import datetime, timedelta
from queue import Queue

# 配置日志
logging.basicConfig(
    filename='db_sync.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

class DBSyncTool:
    def __init__(self, root):
        self.root = root
        self.root.title("Oracle数据库同步工具")
        self.root.geometry("1000x600")
        
        # 同步状态控制
        self.is_syncing = False
        self.sync_thread = None
        self.next_sync_time = None  # 下次同步时间
        self.last_sync_end = None  # 上次同步结束时间
        self.log_queue = Queue()
        
        # 创建UI
        self.create_widgets()
        
        # 启动日志处理线程
        self.start_log_handler()
        
        # 加载配置
        self.load_config()
    
    def create_widgets(self):
        # 创建标签页控件
        tab_control = ttk.Notebook(self.root)
        
        # 同步配置标签页
        config_tab = ttk.Frame(tab_control)
        tab_control.add(config_tab, text="同步配置")
        
        # 日志标签页
        log_tab = ttk.Frame(tab_control)
        tab_control.add(log_tab, text="同步日志")
        
        tab_control.pack(expand=1, fill="both")
        
        # 配置标签页内容
        # 数据库连接信息框架
        conn_frame = ttk.LabelFrame(config_tab, text="数据库连接信息")
        conn_frame.pack(fill="x", padx=10, pady=5)
        
        # 源数据库信息
        ttk.Label(conn_frame, text="源数据库:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.src_db_info = ttk.Label(conn_frame, text="未加载配置")
        self.src_db_info.grid(row=0, column=1, sticky="w", padx=5, pady=5)
        
        # 目标数据库信息
        ttk.Label(conn_frame, text="目标数据库:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.dst_db_info = ttk.Label(conn_frame, text="未加载配置")
        self.dst_db_info.grid(row=1, column=1, sticky="w", padx=5, pady=5)
        
        # 同步频率设置 - 改为只读
        ttk.Label(conn_frame, text="同步频率(分钟):").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.freq_var = tk.StringVar()
        self.freq_entry = ttk.Entry(conn_frame, textvariable=self.freq_var, state="readonly", width=10)
        self.freq_entry.grid(row=2, column=1, sticky="w", padx=5, pady=5)
        
        # 下次同步时间
        ttk.Label(conn_frame, text="下次同步时间:").grid(row=3, column=0, sticky="w", padx=5, pady=5)
        self.next_sync_var = tk.StringVar()
        self.next_sync_var.set("未开始同步")
        self.next_sync_label = ttk.Label(conn_frame, textvariable=self.next_sync_var)
        self.next_sync_label.grid(row=3, column=1, sticky="w", padx=5, pady=5)
        
        # 同步按钮
        self.sync_button = ttk.Button(conn_frame, text="开始同步", command=self.toggle_sync)
        self.sync_button.grid(row=2, column=2, padx=5, pady=5)
        
        # 表格同步状态框架
        table_frame = ttk.LabelFrame(config_tab, text="表格同步状态")
        table_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # 创建表格
        columns = ("序号", "来源表名称", "目标表名称", "同步开始时间", "同步结束时间", "耗时(分钟)", "同步状态")
        self.table = ttk.Treeview(table_frame, columns=columns, show="headings")
        
        # 设置列宽和标题
        for col in columns:
            self.table.heading(col, text=col)
            width = 120 if col != "序号" else 50
            self.table.column(col, width=width, anchor="center")
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscroll=scrollbar.set)
        
        scrollbar.pack(side="right", fill="y")
        self.table.pack(fill="both", expand=True)
        
        # 日志标签页内容
        self.log_text = scrolledtext.ScrolledText(log_tab, wrap=tk.WORD)
        self.log_text.pack(fill="both", expand=True, padx=10, pady=5)
    
    def start_log_handler(self):
        def handle_logs():
            while True:
                try:
                    record = self.log_queue.get(block=False)
                    msg = logging.getLogger().handlers[0].formatter.format(record)
                    self.log_text.configure(state="normal")
                    self.log_text.insert(tk.END, msg + "\n")
                    self.log_text.configure(state="disabled")
                    self.log_text.yview(tk.END)
                except Exception:
                    time.sleep(0.1)
        
        # 添加日志处理程序
        class QueueHandler(logging.Handler):
            def __init__(self, log_queue):
                super().__init__()
                self.log_queue = log_queue
            
            def emit(self, record):
                self.log_queue.put(record)
        
        queue_handler = QueueHandler(self.log_queue)
        logging.getLogger('').addHandler(queue_handler)
        
        # 启动日志处理线程
        log_thread = threading.Thread(target=handle_logs, daemon=True)
        log_thread.start()
    
    def load_config(self):
        try:
            config = configparser.ConfigParser()
            # config.read('dbCfg.ini', encoding='utf-8')
            # config.read('dbCfg.ini', encoding='utf-8')
            config.read('D:\IdeaProjects\python-language-app\sync_dbase\dbCfg.ini',encoding='utf-8')  # 指定编码
            
            # 读取源数据库配置
            src_config = config['SOURCE_DB']
            self.src_username = src_config['username']
            self.src_password = src_config['password']
            self.src_host = src_config['host']
            self.src_port = src_config['port']
            self.src_sid = src_config['sid']
            
            # 读取目标数据库配置
            dst_config = config['TARGET_DB']
            self.dst_username = dst_config['username']
            self.dst_password = dst_config['password']
            self.dst_host = dst_config['host']
            self.dst_port = dst_config['port']
            self.dst_sid = dst_config['sid']
            
            # 读取同步频率 - 改进错误处理
            self.sync_frequency = 10  # 默认值
            if 'SETTINGS' in config and 'syncFrequency' in config['SETTINGS']:
                try:
                    freq = int(config['SETTINGS']['syncFrequency'])
                    self.sync_frequency = freq if freq > 0 else 10  # 如果配置为0或负数，使用默认值
                except ValueError:
                    logging.warning(f"无效的同步频率配置: {config['SETTINGS']['syncFrequency']}，使用默认值")
            
            # 更新UI显示
            self.src_db_info.config(text=f"{self.src_username}@{self.src_host}:{self.src_port}/{self.src_sid}")
            self.dst_db_info.config(text=f"{self.dst_username}@{self.dst_host}:{self.dst_port}/{self.dst_sid}")
            self.freq_var.set(str(self.sync_frequency))
            
            # 读取要同步的表配置
            tables_config = config['TABLES']
            self.tables_to_sync = []
            for key, value in tables_config.items():
                src_table, dst_table = value.split(',')
                self.tables_to_sync.append((src_table.strip(), dst_table.strip()))
            
            # 清空并填充表格
            for item in self.table.get_children():
                self.table.delete(item)
                
            for i, (src, dst) in enumerate(self.tables_to_sync, 1):
                self.table.insert("", "end", values=(i, src, dst, "", "", "", "未开始"))
            
            logging.info(f"成功加载配置，将同步{len(self.tables_to_sync)}个表，同步频率: {self.sync_frequency}分钟")
            
        except Exception as e:
            logging.error(f"加载配置文件失败: {str(e)}")
            messagebox.showerror("错误", f"加载配置文件失败: {str(e)}")
    
    def get_src_connection(self):
        try:
            src_dsn = cx_Oracle.makedsn(self.src_host, self.src_port, sid=self.src_sid)
            return cx_Oracle.connect(
                user=self.src_username,
                password=self.src_password,
                dsn=src_dsn,
                encoding="UTF-8",
                nencoding="UTF-8"
            )
        except Exception as e:
            logging.error(f"创建源数据库连接失败: {str(e)}")
            raise

    def get_dst_connection(self):
        try:
            dst_dsn = cx_Oracle.makedsn(self.dst_host, self.dst_port, sid=self.dst_sid)
            return cx_Oracle.connect(
                user=self.dst_username,
                password=self.dst_password,
                dsn=dst_dsn,
                encoding="UTF-8",
                nencoding="UTF-8"
            )
        except Exception as e:
            logging.error(f"创建目标数据库连接失败: {str(e)}")
            raise
    
    def check_db_connections(self):
        try:
            # 尝试创建并测试连接
            with self.get_src_connection() as src_conn:
                with src_conn.cursor() as cursor:
                    cursor.execute("SELECT 1 FROM DUAL")
                    cursor.fetchone()
                    
            with self.get_dst_connection() as dst_conn:
                with dst_conn.cursor() as cursor:
                    cursor.execute("SELECT 1 FROM DUAL")
                    cursor.fetchone()
                    
            return True
        except Exception as e:
            logging.error(f"数据库连接检查失败: {str(e)}")
            return False
    
    def toggle_sync(self):
        if not self.is_syncing:
            # 开始同步
            # 检查数据库连接
            if not self.check_db_connections():
                messagebox.showerror("错误", "无法建立数据库连接，请检查配置")
                return
                
            self.is_syncing = True
            self.sync_button.config(text="暂停同步")
            self.last_sync_end = datetime.now()
            self.next_sync_time = self.last_sync_end + timedelta(minutes=self.sync_frequency)
            self.next_sync_var.set(self.next_sync_time.strftime("%Y-%m-%d %H:%M:%S"))
            logging.info(f"开始同步，同步频率: {self.sync_frequency}分钟，下次同步时间: {self.next_sync_time.strftime('%Y-%m-%d %H:%M:%S')}")
            
            # 启动同步线程
            self.sync_thread = threading.Thread(target=self.sync_loop, daemon=True)
            self.sync_thread.start()
        else:
            # 暂停同步
            self.is_syncing = False
            self.sync_button.config(text="开始同步")
            self.next_sync_var.set("已暂停")
            logging.info("已暂停同步")
    
    def sync_loop(self):
        while self.is_syncing:
            # 计算距离下次同步的时间
            now = datetime.now()
            if self.next_sync_time and now < self.next_sync_time:
                wait_seconds = (self.next_sync_time - now).total_seconds()
                logging.info(f"等待 {wait_seconds:.2f} 秒进行下次同步")
                if wait_seconds > 0:
                    time.sleep(wait_seconds)
            
            if not self.is_syncing:  # 等待期间可能被暂停
                break
                
            # 执行同步
            sync_start = datetime.now()
            self.last_sync_end = sync_start  # 记录开始时间，用于计算下次同步
            
            # 在同步前检查数据库连接
            if not self.check_db_connections():
                logging.error("数据库连接检查失败，跳过本次同步")
                # 计算下次同步时间
                self.last_sync_end = datetime.now()
                self.next_sync_time = self.last_sync_end + timedelta(minutes=self.sync_frequency)
                self.root.after(0, lambda: self.next_sync_var.set(self.next_sync_time.strftime("%Y-%m-%d %H:%M:%S")))
                continue
                
            self.sync_all_tables()
            sync_end = datetime.now()
            
            # 计算下次同步时间（从上一次结束时间开始计算）
            self.last_sync_end = sync_end
            self.next_sync_time = self.last_sync_end + timedelta(minutes=self.sync_frequency)
            
            # 更新UI显示
            self.root.after(0, lambda: self.next_sync_var.set(self.next_sync_time.strftime("%Y-%m-%d %H:%M:%S")))
            
            logging.info(f"本次同步完成，耗时: {(sync_end - sync_start).total_seconds():.2f}秒，下次同步时间: {self.next_sync_time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    def sync_all_tables(self):
        logging.info("开始全量同步所有表")
        
        for i, (src_table, dst_table) in enumerate(self.tables_to_sync, 1):
            item_id = list(self.table.get_children())[i-1]
            
            # 更新状态为同步中
            start_time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.table.set(item_id, "同步开始时间", start_time_str)
            self.table.set(item_id, "同步状态", "同步中")
            
            # 同步单个表
            sync_start = time.time()
            try:
                self.sync_table(src_table, dst_table)
                sync_end = time.time()
                duration = (sync_end - sync_start) / 60  # 转换为分钟
                
                # 更新状态为已完成
                end_time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                self.table.set(item_id, "同步结束时间", end_time_str)
                self.table.set(item_id, "耗时(分钟)", f"{duration:.2f}")
                self.table.set(item_id, "同步状态", "已完成")
                
                logging.info(f"表 {src_table} -> {dst_table} 同步完成，耗时: {duration:.2f}分钟")
                
            except Exception as e:
                sync_end = time.time()
                duration = (sync_end - sync_start) / 60
                
                # 更新状态为失败
                end_time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                self.table.set(item_id, "同步结束时间", end_time_str)
                self.table.set(item_id, "耗时(分钟)", f"{duration:.2f}")
                self.table.set(item_id, "同步状态", "失败")
                
                logging.error(f"表 {src_table} -> {dst_table} 同步失败: {str(e)}")
    
    def sync_table(self, src_table, dst_table):
        src_conn = None
        dst_conn = None
        try:
            # 获取新连接
            src_conn = self.get_src_connection()
            dst_conn = self.get_dst_connection()
            
            # 获取源表的列信息
            columns = self.get_table_columns(src_table, src_conn)
            if not columns:
                raise ValueError(f"无法获取表 {src_table} 的列信息")
                
            column_names = ", ".join(columns)
            placeholders = ", ".join([":" + str(i+1) for i in range(len(columns))])
            
            # 清空目标表
            with dst_conn.cursor() as dst_cursor:
                dst_cursor.execute(f"DELETE FROM {dst_table}")
            
            # 从源表查询所有数据并批量插入到目标表
            with src_conn.cursor() as src_cursor:
                src_cursor.execute(f"SELECT {column_names} FROM {src_table}")
                
                # 分批次插入，每批1000条记录
                batch_size = 1000
                while True:
                    rows = src_cursor.fetchmany(batch_size)
                    if not rows:
                        break
                    
                    with dst_conn.cursor() as dst_cursor:
                        dst_cursor.executemany(
                            f"INSERT INTO {dst_table} ({column_names}) VALUES ({placeholders})",
                            rows
                        )
                
                # 提交事务
                dst_conn.commit()
                
        except Exception as e:
            # 发生错误时回滚事务
            if dst_conn:
                dst_conn.rollback()
            logging.error(f"同步表 {src_table} 时发生错误: {str(e)}")
            raise
        finally:
            # 确保关闭连接
            if src_conn:
                src_conn.close()
            if dst_conn:
                dst_conn.close()
    
    def get_table_columns(self, table_name, conn):
        try:
            columns = []
            with conn.cursor() as cursor:
                cursor.execute(f"SELECT COLUMN_NAME FROM USER_TAB_COLUMNS WHERE TABLE_NAME = UPPER('{table_name}') ORDER BY COLUMN_ID")
                for row in cursor:
                    columns.append(row[0])
            return columns
        except Exception as e:
            logging.error(f"获取表 {table_name} 列信息失败: {str(e)}")
            return []

if __name__ == "__main__":
    root = tk.Tk()
    app = DBSyncTool(root)
    root.mainloop()