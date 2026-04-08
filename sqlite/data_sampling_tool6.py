import sys
import os
import sqlite3
import configparser
import cx_Oracle
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QComboBox, QPushButton, 
                            QTableWidget, QTableWidgetItem, QMessageBox, QTabWidget,
                            QFileDialog)
from PyQt5.QtCore import QTimer, Qt, QDate
from datetime import datetime, timedelta
import logging
from logging.handlers import TimedRotatingFileHandler

class DataSamplingTool(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("数据抽样查询工具")
        self.setGeometry(100, 100, 1200, 800)
        
        # 设置中文字体
        plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
        plt.rcParams["axes.unicode_minus"] = False  # 解决负号显示问题
        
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
        self.timer = QTimer()
        self.timer.timeout.connect(self.sample_data)
        
        # 连接SQLite数据库并加载数据
        self.connect_sqlite()
        self.load_sqlite_data()
    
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
        # 创建主窗口部件和布局
        main_widget = QWidget()
        main_layout = QVBoxLayout(main_widget)
        
        # 创建控制面板
        control_panel = QWidget()
        control_layout = QHBoxLayout(control_panel)
        
        # 添加采样时间下拉框
        control_layout.addWidget(QLabel("采样间隔:"))
        self.sample_interval = QComboBox()
        self.sample_interval.addItems(["5分钟", "10分钟", "20分钟", "30分钟", "40分钟", "60分钟"])
        self.sample_interval.currentIndexChanged.connect(self.update_timer)
        control_layout.addWidget(self.sample_interval)
        
        # 添加开始/停止按钮
        self.start_stop_btn = QPushButton("开始采样")
        self.start_stop_btn.clicked.connect(self.toggle_sampling)
        control_layout.addWidget(self.start_stop_btn)
        
        # 添加手动查询按钮
        self.query_btn = QPushButton("手动查询")
        self.query_btn.clicked.connect(self.manual_query)
        control_layout.addWidget(self.query_btn)
        
        # 添加清空按钮
        self.clear_btn = QPushButton("清空采样数据")
        self.clear_btn.clicked.connect(self.clear_data)
        control_layout.addWidget(self.clear_btn)
        
        # 添加配置按钮
        self.config_btn = QPushButton("数据库配置")
        self.config_btn.clicked.connect(self.configure_database)
        control_layout.addWidget(self.config_btn)
        
        # 添加日期选择器
        control_layout.addWidget(QLabel("查询日期:"))
        self.date_selector = QDate.currentDate()
        self.date_label = QLabel(self.date_selector.toString("yyyyMMdd"))
        control_layout.addWidget(self.date_label)
        
        # 将控制面板添加到主布局
        main_layout.addWidget(control_panel)
        
        # 创建选项卡
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)
        
        # 创建数据表格选项卡
        self.table_tab = QWidget()
        table_layout = QVBoxLayout(self.table_tab)
        self.data_table = QTableWidget()
        self.data_table.setColumnCount(4)
        self.data_table.setHorizontalHeaderLabels(["ID", "人数", "查询时间", "fexd"])
        table_layout.addWidget(self.data_table)
        self.tabs.addTab(self.table_tab, "数据表格")
        
        # 创建图表选项卡
        self.chart_tab = QWidget()
        chart_layout = QVBoxLayout(self.chart_tab)
        self.figure = Figure(figsize=(10, 8))
        self.canvas = FigureCanvas(self.figure)
        chart_layout.addWidget(self.canvas)
        self.tabs.addTab(self.chart_tab, "数据图表")
        
        # 创建日志选项卡
        self.log_tab = QWidget()
        log_layout = QVBoxLayout(self.log_tab)
        self.log_table = QTableWidget()
        self.log_table.setColumnCount(4)
        self.log_table.setHorizontalHeaderLabels(["时间", "级别", "模块", "消息"])
        log_layout.addWidget(self.log_table)
        self.tabs.addTab(self.log_tab, "日志")
        
        self.setCentralWidget(main_widget)
    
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
            QMessageBox.critical(self, "数据库连接错误", error_msg)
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
                QMessageBox.information(self, "提示", f"SQLite数据库文件不存在，已创建新数据库: {db_file}")
            
            self.create_sqlite_tables()
            self.logger.info("SQLite数据库连接成功")
            return True
        except Exception as e:
            error_msg = f"无法连接到SQLite数据库: {str(e)}"
            self.logger.error(error_msg)
            QMessageBox.critical(self, "数据库连接错误", error_msg)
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
                count INTEGER,
                query_time TEXT,
                fexd TEXT
            )
            ''')
            self.sqlite_conn.commit()
            self.logger.info("SQLite表创建成功")
        except Exception as e:
            self.logger.error(f"SQLite表创建失败: {str(e)}")
    
    def manual_query(self):
        # 更新日期选择器为当前日期
        self.date_selector = QDate.currentDate()
        self.date_label.setText(self.date_selector.toString("yyyyMMdd"))
        
        # 执行查询
        self.query_data()
        self.logger.info("执行手动查询")
    
    def query_data(self):
        # 查询数据
        if not self.connect_oracle():
            return
        
        try:
            # 获取当前日期
            current_date = self.date_selector.toString("yyyyMMdd")
            self.logger.info(f"开始查询数据，日期: {current_date}")
            
            # 执行查询
            cursor = self.oracle_conn.cursor()
            query = f'''
            SELECT sum(a.adno) AS cr FROM FLT_ALL_DATA a
            WHERE state = 0 and to_char(decode(flio, 'I', frlt, 'O', frtt), 'yyyymmdd') = '{current_date}'
            
            UNION all
            
            SELECT sum(a.adno) AS c FROM FLT_ALL_DATA a
            WHERE state = 0 and to_char(decode(flio, 'I', frlt, 'O', frtt), 'yyyymmdd') = '{current_date}'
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
            self.save_to_sqlite(results, current_date)
            
            # 更新表格
            self.update_table()
            
            # 更新图表
            self.update_charts()
            
            self.logger.info(f"已查询{len(results)}条数据")
            # QMessageBox.information(self, "查询成功", f"已查询{len(results)}条数据")
        except Exception as e:
            error_msg = f"查询过程中发生错误: {str(e)}"
            self.logger.error(error_msg)
            QMessageBox.critical(self, "查询错误", error_msg)
            if self.oracle_conn:
                self.oracle_conn.close()
                self.oracle_conn = None
                self.logger.info("Oracle数据库连接已关闭")
    
    def save_to_sqlite(self, results, fexd):
        # 保存查询结果到SQLite
        if not self.sqlite_conn:
            return
        
        try:
            cursor = self.sqlite_conn.cursor()
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            for result in results:
                count = result[0] if result[0] else 0
                cursor.execute('''
                INSERT INTO sample_data (count, query_time, fexd)
                VALUES (?, ?, ?)
                ''', (count, current_time, fexd))
                self.logger.info(f"保存数据到SQLite: 人数={count}, 查询时间={current_time}, fexd={fexd}")
            
            self.sqlite_conn.commit()
            self.logger.info("数据保存到SQLite成功")
        except Exception as e:
            self.logger.error(f"数据保存到SQLite失败: {str(e)}")
    
    def update_table(self):
        # 更新数据表格
        if not self.sqlite_conn:
            return
        
        try:
            cursor = self.sqlite_conn.cursor()
            cursor.execute('SELECT id, count, query_time, fexd FROM sample_data ORDER BY id DESC')
            results = cursor.fetchall()
            
            self.data_table.setRowCount(len(results))
            
            for row, result in enumerate(results):
                self.data_table.setItem(row, 0, QTableWidgetItem(str(result[0])))
                self.data_table.setItem(row, 1, QTableWidgetItem(str(result[1])))
                self.data_table.setItem(row, 2, QTableWidgetItem(str(result[2])))
                self.data_table.setItem(row, 3, QTableWidgetItem(str(result[3])))
            
            self.logger.info(f"更新数据表格，显示 {len(results)} 条记录")
        except Exception as e:
            self.logger.error(f"更新数据表格失败: {str(e)}")
    
    def update_charts(self):
        # 更新图表
        if not self.sqlite_conn:
            return
        
        try:
            # 获取数据
            df = pd.read_sql_query('SELECT query_time, count, fexd FROM sample_data ORDER BY query_time', self.sqlite_conn)
            
            if df.empty:
                self.logger.info("没有数据可用于图表更新")
                # 清空图表
                self.figure.clear()
                self.canvas.draw()
                return
            
            # 清空图表
            self.figure.clear()
            
            # 创建折线图
            ax1 = self.figure.add_subplot(211)
            ax1.plot(df['query_time'], df['count'], marker='o')
            ax1.set_title('人数变化趋势', fontproperties='SimHei')
            ax1.set_xlabel('查询时间', fontproperties='SimHei')
            ax1.set_ylabel('人数', fontproperties='SimHei')
            ax1.tick_params(axis='x', rotation=45)
            
            # 创建柱状图
            ax2 = self.figure.add_subplot(212)
            ax2.bar(df['query_time'], df['count'])
            ax2.set_title('人数统计', fontproperties='SimHei')
            ax2.set_xlabel('查询时间', fontproperties='SimHei')
            ax2.set_ylabel('人数', fontproperties='SimHei')
            ax2.tick_params(axis='x', rotation=45)
            
            # 调整布局
            self.figure.tight_layout()
            self.canvas.draw()
            
            self.logger.info("图表更新成功")
        except Exception as e:
            self.logger.error(f"图表更新失败: {str(e)}")
    
    def update_timer(self):
        # 更新计时器间隔
        if self.timer.isActive():
            self.timer.stop()
            self.start_stop_btn.setText("开始采样")
        
        intervals = {"5分钟": 5*60*1000, "10分钟": 10*60*1000, 
                     "20分钟": 20*60*1000, "30分钟": 30*60*1000, 
                     "40分钟": 40*60*1000, "60分钟": 60*60*1000}
        
        interval = self.sample_interval.currentText()
        self.timer.setInterval(intervals[interval])
        self.logger.info(f"采样间隔更新为: {interval}")
    
    def toggle_sampling(self):
        # 切换采样状态
        if self.timer.isActive():
            self.timer.stop()
            self.start_stop_btn.setText("开始采样")
            self.logger.info("停止自动采样")
        else:
            self.update_timer()
            self.timer.start()
            self.start_stop_btn.setText("停止采样")
            self.logger.info(f"开始自动采样，间隔: {self.sample_interval.currentText()}")
    
    def sample_data(self):
        # 定时采样数据
        self.logger.info("执行定时采样")
        self.query_data()
    
    def configure_database(self):
        # 数据库配置对话框
        file_path, _ = QFileDialog.getOpenFileName(
            self, 
            "选择数据库配置文件", 
            "", 
            "配置文件 (*.ini);;所有文件 (*)"
        )
        
        if file_path:
            self.config_file = file_path
            self.load_config()
            self.logger.info(f"已切换到新的配置文件: {file_path}")
            QMessageBox.information(self, "配置更新", f"已加载配置文件: {file_path}")
        else:
            self.logger.info("用户取消了配置文件选择")
    
    def clear_data(self):
        # 清空SQLite数据
        reply = QMessageBox.question(
            self, 
            "确认清空", 
            "确定要清空所有数据吗？此操作不可恢复！",
            QMessageBox.Yes | QMessageBox.No, 
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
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
                
                QMessageBox.information(self, "操作成功", "已成功清空所有数据")
            except Exception as e:
                error_msg = f"清空数据失败: {str(e)}"
                self.logger.error(error_msg)
                QMessageBox.critical(self, "操作失败", error_msg)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = DataSamplingTool()
    window.show()
    sys.exit(app.exec_())
