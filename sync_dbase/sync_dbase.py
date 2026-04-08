import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import configparser
import sqlalchemy
from sqlalchemy import create_engine, MetaData, Table, select, insert, delete
from sqlalchemy.exc import SQLAlchemyError
import threading
import time
import logging
from datetime import datetime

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
        self.sync_frequency = 60  # 默认60秒
        
        # 创建UI
        self.create_widgets()
        
        # 加载配置
        self.load_config()
        
        # 初始化数据库连接
        self.src_engine = None
        self.dst_engine = None
        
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
        
        # 同步频率设置
        ttk.Label(conn_frame, text="同步频率(秒):").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.freq_entry = ttk.Entry(conn_frame, width=10)
        self.freq_entry.insert(0, "60")
        self.freq_entry.grid(row=2, column=1, sticky="w", padx=5, pady=5)
        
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
        
        # 添加日志处理程序，将日志输出到界面
        class TextHandler(logging.Handler):
            def __init__(self, text_widget):
                logging.Handler.__init__(self)
                self.text_widget = text_widget
                
            def emit(self, record):
                msg = self.format(record)
                def append():
                    self.text_widget.configure(state="normal")
                    self.text_widget.insert(tk.END, msg + "\n")
                    self.text_widget.configure(state="disabled")
                    self.text_widget.yview(tk.END)
                self.text_widget.after(0, append)
        
        text_handler = TextHandler(self.log_text)
        text_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        logging.getLogger('').addHandler(text_handler)
    
    def load_config(self):
        try:
            config = configparser.ConfigParser()
            # D:\IdeaProjects\python-language-app\sync_dbase\dbCfg.ini
            config.read('D:\IdeaProjects\python-language-app\sync_dbase\dbCfg.ini',encoding='utf-8')  # 指定编码
            # config.read('dbCfg.ini')
            # config.read('dbCfg.ini', encoding='utf-8')  # 指定编码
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
            
            # 更新UI显示
            self.src_db_info.config(text=f"{self.src_username}@{self.src_host}:{self.src_port}/{self.src_sid}")
            self.dst_db_info.config(text=f"{self.dst_username}@{self.dst_host}:{self.dst_port}/{self.dst_sid}")
            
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
            
            logging.info(f"成功加载配置，将同步{len(self.tables_to_sync)}个表")
            
        except Exception as e:
            logging.error(f"加载配置文件失败: {str(e)}")
            messagebox.showerror("错误", f"加载配置文件失败: {str(e)}")
    
    def init_db_connections(self):
        try:
            # 创建源数据库引擎
            src_conn_str = f"oracle+cx_oracle://{self.src_username}:{self.src_password}@{self.src_host}:{self.src_port}/{self.src_sid}"
            self.src_engine = create_engine(src_conn_str)
            
            # 创建目标数据库引擎
            dst_conn_str = f"oracle+cx_oracle://{self.dst_username}:{self.dst_password}@{self.dst_host}:{self.dst_port}/{self.dst_sid}"
            self.dst_engine = create_engine(dst_conn_str)
            
            # 测试连接
            with self.src_engine.connect() as conn:
                conn.execute("SELECT 1 FROM DUAL")
            
            with self.dst_engine.connect() as conn:
                conn.execute("SELECT 1 FROM DUAL")
                
            logging.info("数据库连接初始化成功")
            return True
            
        except Exception as e:
            logging.error(f"数据库连接初始化失败: {str(e)}")
            messagebox.showerror("错误", f"数据库连接失败: {str(e)}")
            return False
    
    def toggle_sync(self):
        if not self.is_syncing:
            # 开始同步
            try:
                self.sync_frequency = int(self.freq_entry.get())
                if self.sync_frequency <= 0:
                    raise ValueError("同步频率必须大于0")
            except ValueError as e:
                messagebox.showerror("输入错误", str(e))
                return
                
            # 初始化数据库连接
            if not self.init_db_connections():
                return
                
            self.is_syncing = True
            self.sync_button.config(text="暂停同步")
            logging.info(f"开始同步，同步频率: {self.sync_frequency}秒")
            
            # 启动同步线程
            self.sync_thread = threading.Thread(target=self.sync_loop, daemon=True)
            self.sync_thread.start()
        else:
            # 暂停同步
            self.is_syncing = False
            self.sync_button.config(text="开始同步")
            logging.info("已暂停同步")
    
    def sync_loop(self):
        while self.is_syncing:
            start_time = time.time()
            self.sync_all_tables()
            end_time = time.time()
            
            # 计算下次同步前的等待时间
            elapsed = end_time - start_time
            wait_time = max(0, self.sync_frequency - elapsed)
            
            if self.is_syncing and wait_time > 0:
                time.sleep(wait_time)
    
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
        try:
            # 获取源表的元数据
            src_metadata = MetaData()
            src_metadata.reflect(bind=self.src_engine, only=[src_table])
            src_tbl = src_metadata.tables[src_table]
            
            # 获取目标表的元数据
            dst_metadata = MetaData()
            dst_metadata.reflect(bind=self.dst_engine, only=[dst_table])
            dst_tbl = dst_metadata.tables[dst_table]
            
            # 清空目标表
            with self.dst_engine.connect() as conn:
                conn.execute(delete(dst_tbl))
            
            # 从源表查询所有数据
            with self.src_engine.connect() as src_conn:
                result = src_conn.execute(select(src_tbl))
                
                # 批量插入数据到目标表
                with self.dst_engine.connect() as dst_conn:
                    # 分批次插入，每批1000条记录
                    batch_size = 1000
                    batch = []
                    
                    for row in result:
                        batch.append(dict(row._mapping))
                        
                        if len(batch) >= batch_size:
                            dst_conn.execute(insert(dst_tbl), batch)
                            batch = []
                    
                    # 插入剩余记录
                    if batch:
                        dst_conn.execute(insert(dst_tbl), batch)
            
        except SQLAlchemyError as e:
            logging.error(f"SQL执行错误: {str(e)}")
            raise
        except Exception as e:
            logging.error(f"同步过程中发生未知错误: {str(e)}")
            raise

if __name__ == "__main__":
    root = tk.Tk()
    app = DBSyncTool(root)
    root.mainloop()    