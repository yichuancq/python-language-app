import sys
import time
import logging
import configparser
import os
import threading
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QPushButton, QTextEdit, QLineEdit, 
                            QGroupBox, QMenuBar, QMenu, QAction, QMessageBox, QGridLayout,
                            QSplitter)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QColor, QPalette

import cx_Oracle
import pymysql
from pymysql import OperationalError

# 确保日志目录存在
if not os.path.exists('logs'):
    os.makedirs('logs')

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("logs/data_sync.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger('data_sync_tool')

class SyncWorker(QThread):
    """数据同步工作线程，增强版带批次时间统计"""
    status_updated = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    stats_updated = pyqtSignal(int, int, int)
    sync_finished = pyqtSignal(dict)
    time_updated = pyqtSignal(float)  # 总耗时更新
    batch_time_updated = pyqtSignal(float)  # 批次耗时更新

    def __init__(self, oracle_conn, mysql_conn, query, target_table, batch_size=1000):
        super().__init__()
        self.oracle_conn = oracle_conn
        self.mysql_conn = mysql_conn
        self.query = query
        self.target_table = target_table
        self.batch_size = batch_size
        self.is_running = True
        self.start_time = 0
        self.ui_update_interval = 100  # 100ms更新一次时间，更流畅
        self.batch_start_time = 0  # 批次开始时间

    def run(self):
        """线程运行函数"""
        try:
            # 验证连接有效性
            if not self._check_connections():
                return

            self.start_time = time.time()
            total_count = 0
            success_count = 0
            fail_count = 0
            error_messages = []
            batch_number = 0  # 批次计数器

            self.status_updated.emit("开始同步数据...")
            logger.info("开始同步数据...")

            # 启动定时器更新耗时
            timer = QTimer()
            timer.timeout.connect(self.update_elapsed_time)
            timer.start(self.ui_update_interval)

            oracle_cursor = None
            try:
                oracle_cursor = self.oracle_conn.cursor()
                oracle_cursor.execute(self.query)
                columns = [col[0].lower() for col in oracle_cursor.description]

                # 生成插入SQL
                insert_sql = f"INSERT INTO {self.target_table} ({', '.join(columns)}) VALUES ({', '.join(['%s'] * len(columns))})"
                self.status_updated.emit(f"开始读取数据，将插入到表 {self.target_table}")

                # 循环读取所有批次数据
                while self.is_running:
                    batch_number += 1
                    self.batch_start_time = time.time()  # 记录批次开始时间
                    
                    batch_rows = oracle_cursor.fetchmany(self.batch_size)
                    if not batch_rows:
                        break

                    batch_count = len(batch_rows)
                    total_count += batch_count
                    
                    # 实时更新统计信息
                    self.stats_updated.emit(total_count, success_count, fail_count)
                    self.status_updated.emit(f"正在处理第 {batch_number} 批数据，累计读取 {total_count} 条...")
                    logger.info(f"读取完成：累计 {total_count} 条（当前批次 {batch_count} 条）")

                    # 处理当前批次数据
                    processed_batch = [self._process_row(row) for row in batch_rows]

                    # 执行批量插入
                    mysql_cursor = None
                    try:
                        mysql_cursor = self.mysql_conn.cursor()
                        mysql_cursor.executemany(insert_sql, processed_batch)
                        self.mysql_conn.commit()

                        success_count += batch_count
                        
                        # 计算并发送批次耗时
                        batch_time = time.time() - self.batch_start_time
                        self.batch_time_updated.emit(round(batch_time, 3))
                        
                        # 更新统计信息
                        self.stats_updated.emit(total_count, success_count, fail_count)
                        self.status_updated.emit(
                            f"第 {batch_number} 批处理完成，成功插入 {batch_count} 条数据，耗时 {batch_time:.3f} 秒，累计成功 {success_count} 条"
                        )
                        logger.info(f"插入成功：累计 {success_count} 条（批次 {batch_number} 耗时 {batch_time:.3f} 秒）")

                    except Exception as e:
                        self.mysql_conn.rollback()
                        fail_count += batch_count
                        batch_time = time.time() - self.batch_start_time
                        self.batch_time_updated.emit(round(batch_time, 3))
                        
                        error_msg = f"第 {batch_number} 批插入失败（累计失败 {fail_count} 条）：{str(e)}，耗时 {batch_time:.3f} 秒"
                        error_messages.append(error_msg)
                        logger.error(error_msg, exc_info=True)
                        self.status_updated.emit(error_msg)
                        self.error_occurred.emit(error_msg)
                        # 更新统计信息
                        self.stats_updated.emit(total_count, success_count, fail_count)
                    finally:
                        if mysql_cursor:
                            try:
                                mysql_cursor.close()
                            except Exception as e:
                                logger.warning(f"关闭MySQL游标失败：{str(e)}")

                # 处理同步结果
                if total_count == 0:
                    self.status_updated.emit("Oracle查询结果为空，无需同步")
                    logger.info("Oracle查询结果为空，无需同步")
                    self.sync_finished.emit({
                        'success': True,
                        'total': 0,
                        'success': 0,
                        'fail': 0,
                        'time': 0,
                        'errors': [],
                        'batches': 0
                    })
                    timer.stop()
                    return

                # 计算总耗时并发送最终结果
                elapsed_time = round(time.time() - self.start_time, 3)
                logger.info(
                    f"同步完成！总记录：{total_count} 条，成功：{success_count} 条，失败：{fail_count} 条，"
                    f"共 {batch_number} 批，总耗时：{elapsed_time} 秒"
                )

                self.sync_finished.emit({
                    'success': len(error_messages) == 0,
                    'total': total_count,
                    'success': success_count,
                    'fail': fail_count,
                    'time': elapsed_time,
                    'errors': error_messages,
                    'batches': batch_number
                })

            except Exception as e:
                error_msg = f"Oracle数据读取错误：{str(e)}"
                logger.error(error_msg, exc_info=True)
                error_messages.append(error_msg)
                self.error_occurred.emit(error_msg)
            finally:
                timer.stop()
                if oracle_cursor:
                    try:
                        oracle_cursor.close()
                    except Exception as e:
                        logger.warning(f"关闭Oracle游标失败：{str(e)}")

        except Exception as e:
            error_msg = f"同步线程异常：{str(e)}"
            logger.error(error_msg, exc_info=True)
            self.sync_finished.emit({
                'success': False,
                'error': error_msg,
                'total': 0,
                'success': 0,
                'fail': 0,
                'time': 0,
                'errors': [error_msg],
                'batches': 0
            })

    def _check_connections(self):
        """验证连接是否有效"""
        try:
            self.oracle_conn.ping()
            self.mysql_conn.ping(reconnect=False)
            return True
        except Exception as e:
            error_msg = f"数据库连接无效：{str(e)}"
            self.error_occurred.emit(error_msg)
            return False

    def _process_row(self, row):
        """处理单条数据"""
        processed_row = []
        for value in row:
            if isinstance(value, cx_Oracle.Date):
                processed_row.append(value.strftime('%Y-%m-%d %H:%M:%S'))
            elif isinstance(value, cx_Oracle.LOB):
                try:
                    if value is not None:
                        lob_value = value.read()
                        if isinstance(lob_value, bytes):
                            try:
                                processed_row.append(lob_value.decode('utf-8', errors='replace'))
                            except:
                                processed_row.append(f"[BINARY_DATA_LENGTH: {len(lob_value)}]")
                        else:
                            processed_row.append(str(lob_value))
                    else:
                        processed_row.append(None)
                except Exception as e:
                    logger.warning(f"处理LOB字段失败: {str(e)}")
                    processed_row.append(None)
            elif isinstance(value, bytes):
                try:
                    processed_row.append(value.decode('utf-8', errors='ignore'))
                except:
                    processed_row.append(f"[BINARY_DATA_LENGTH: {len(value)}]")
            else:
                processed_row.append(value if value is not None else None)
        return processed_row

    def stop(self):
        """停止同步线程"""
        self.is_running = False

    def update_elapsed_time(self):
        """更新已用时间，更频繁地更新以确保流畅显示"""
        if self.start_time > 0:
            elapsed = time.time() - self.start_time
            self.time_updated.emit(round(elapsed, 3))

class DatabaseConfigDialog(QWidget):
    """数据库配置对话框"""
    def __init__(self, parent=None, db_config=None):
        super().__init__(parent)
        self.setWindowTitle("数据库配置")
        self.resize(600, 400)
        self.db_config = db_config if db_config else {
            'oracle': {
                'host': '',
                'port': 1521,
                'sid': '',
                'user': '',
                'password': ''
            },
            'mysql': {
                'host': '',
                'port': 3306,
                'db': '',
                'user': '',
                'password': '',
                'target_table': 'flt_all_data_sync'
            }
        }
        
        self.init_ui()
        
    def init_ui(self):
        """初始化UI"""
        main_layout = QVBoxLayout()
        
        # 创建标签页
        self.tabs = QTabWidget()
        
        # Oracle配置页
        oracle_widget = QWidget()
        oracle_layout = QVBoxLayout()
        
        oracle_form_layout = QGridLayout()
        oracle_form_layout.setSpacing(10)
        
        # Oracle配置项
        self.oracle_host = QLineEdit(self.db_config['oracle']['host'])
        self.oracle_port = QLineEdit(str(self.db_config['oracle']['port']))
        self.oracle_sid = QLineEdit(self.db_config['oracle']['sid'])
        self.oracle_user = QLineEdit(self.db_config['oracle']['user'])
        self.oracle_password = QLineEdit(self.db_config['oracle']['password'])
        self.oracle_password.setEchoMode(QLineEdit.Password)
        
        oracle_form_layout.addWidget(QLabel("主机地址:"), 0, 0)
        oracle_form_layout.addWidget(self.oracle_host, 0, 1)
        oracle_form_layout.addWidget(QLabel("端口:"), 1, 0)
        oracle_form_layout.addWidget(self.oracle_port, 1, 1)
        oracle_form_layout.addWidget(QLabel("SID:"), 2, 0)
        oracle_form_layout.addWidget(self.oracle_sid, 2, 1)
        oracle_form_layout.addWidget(QLabel("用户名:"), 3, 0)
        oracle_form_layout.addWidget(self.oracle_user, 3, 1)
        oracle_form_layout.addWidget(QLabel("密码:"), 4, 0)
        oracle_form_layout.addWidget(self.oracle_password, 4, 1)
        
        # 设置列拉伸
        oracle_form_layout.setColumnStretch(1, 1)
        
        oracle_widget.setLayout(oracle_form_layout)
        self.tabs.addTab(oracle_widget, "Oracle")
        
        # MySQL配置页
        mysql_widget = QWidget()
        mysql_layout = QGridLayout()
        mysql_layout.setSpacing(10)
        
        # MySQL配置项
        self.mysql_host = QLineEdit(self.db_config['mysql']['host'])
        self.mysql_port = QLineEdit(str(self.db_config['mysql']['port']))
        self.mysql_db = QLineEdit(self.db_config['mysql']['db'])
        self.mysql_user = QLineEdit(self.db_config['mysql']['user'])
        self.mysql_password = QLineEdit(self.db_config['mysql']['password'])
        self.mysql_password.setEchoMode(QLineEdit.Password)
        self.mysql_target_table = QLineEdit(self.db_config['mysql']['target_table'])
        
        mysql_layout.addWidget(QLabel("主机地址:"), 0, 0)
        mysql_layout.addWidget(self.mysql_host, 0, 1)
        mysql_layout.addWidget(QLabel("端口:"), 1, 0)
        mysql_layout.addWidget(self.mysql_port, 1, 1)
        mysql_layout.addWidget(QLabel("数据库名:"), 2, 0)
        mysql_layout.addWidget(self.mysql_db, 2, 1)
        mysql_layout.addWidget(QLabel("用户名:"), 3, 0)
        mysql_layout.addWidget(self.mysql_user, 3, 1)
        mysql_layout.addWidget(QLabel("密码:"), 4, 0)
        mysql_layout.addWidget(self.mysql_password, 4, 1)
        mysql_layout.addWidget(QLabel("目标表名:"), 5, 0)
        mysql_layout.addWidget(self.mysql_target_table, 5, 1)
        
        # 设置列拉伸
        mysql_layout.setColumnStretch(1, 1)
        
        mysql_widget.setLayout(mysql_layout)
        self.tabs.addTab(mysql_widget, "MySQL")
        
        main_layout.addWidget(self.tabs)
        
        # 按钮区域
        btn_layout = QHBoxLayout()
        self.save_btn = QPushButton("保存")
        self.cancel_btn = QPushButton("取消")
        
        self.save_btn.clicked.connect(self.accept)
        self.cancel_btn.clicked.connect(self.reject)
        
        btn_layout.addStretch()
        btn_layout.addWidget(self.cancel_btn)
        btn_layout.addWidget(self.save_btn)
        
        main_layout.addLayout(btn_layout)
        
        self.setLayout(main_layout)
        
    def accept(self):
        """保存配置"""
        try:
            # 保存Oracle配置
            self.db_config['oracle'] = {
                'host': self.oracle_host.text().strip(),
                'port': int(self.oracle_port.text().strip()) if self.oracle_port.text().strip() else 1521,
                'sid': self.oracle_sid.text().strip(),
                'user': self.oracle_user.text().strip(),
                'password': self.oracle_password.text().strip()
            }
            
            # 保存MySQL配置
            self.db_config['mysql'] = {
                'host': self.mysql_host.text().strip(),
                'port': int(self.mysql_port.text().strip()) if self.mysql_port.text().strip() else 3306,
                'db': self.mysql_db.text().strip(),
                'user': self.mysql_user.text().strip(),
                'password': self.mysql_password.text().strip(),
                'target_table': self.mysql_target_table.text().strip()
            }
            
            self.hide()
        except ValueError as e:
            QMessageBox.showerror("输入错误", f"端口必须是整数：{str(e)}")
            
    def reject(self):
        """取消配置"""
        self.hide()
        
    def get_config(self):
        """获取配置"""
        return self.db_config

class DatabaseConnection:
    """数据库连接管理类"""
    
    @staticmethod
    def create_oracle_connection(host, port, sid, user, password):
        """创建Oracle数据库连接"""
        try:
            dsn = cx_Oracle.makedsn(host, port, sid=sid)
            conn = cx_Oracle.connect(
                user=user,
                password=password,
                dsn=dsn,
                encoding="UTF-8",
                nencoding="UTF-8"
            )
            logger.info("成功创建Oracle连接")
            return conn
        except Exception as e:
            logger.error(f"创建Oracle连接失败: {str(e)}", exc_info=True)
            raise
    
    @staticmethod
    def create_mysql_connection(host, port, db, user, password):
        """创建MySQL数据库连接"""
        try:
            conn = pymysql.connect(
                host=host,
                port=port,
                database=db,
                user=user,
                password=password,
                charset='utf8mb4',
                cursorclass=pymysql.cursors.DictCursor,
                connect_timeout=10,
                autocommit=False
            )
            logger.info("成功创建MySQL连接")
            return conn
        except OperationalError as e:
            logger.error(f"MySQL连接失败: {str(e)}", exc_info=True)
            raise Exception(f"连接数据库失败: {str(e)}")
        except Exception as e:
            logger.error(f"创建MySQL连接时发生错误: {str(e)}", exc_info=True)
            raise

class DataSyncTool(QMainWindow):
    """数据同步工具主窗口，增强版带详细时间统计"""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Oracle到MySQL数据同步工具")
        self.resize(1000, 700)
        
        self.oracle_conn = None
        self.mysql_conn = None
        self.sync_worker = None
        self.config_path = os.path.join(os.path.dirname(__file__), "dbCfg.ini")
        
        # 数据库配置参数
        self.db_config = {
            'oracle': {
                'host': '',
                'port': 1521,
                'sid': '',
                'user': '',
                'password': ''
            },
            'mysql': {
                'host': '',
                'port': 3306,
                'db': '',
                'user': '',
                'password': '',
                'target_table': 'flt_all_data_sync'
            }
        }
        
        # 创建UI组件
        self.init_ui()
        self.load_config()
        
        # 设置样式
        self.set_style()

    def init_ui(self):
        """初始化UI"""
        # 创建菜单栏
        self.create_menu()
        
        # 创建中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # 创建标签页
        self.tabs = QTabWidget()
        
        # 创建同步标签页
        self.create_sync_tab()
        
        # 创建结果标签页
        self.create_result_tab()
        
        main_layout.addWidget(self.tabs)
        
        # 状态栏
        self.statusBar().showMessage("未连接到数据库")

    def create_menu(self):
        """创建菜单栏"""
        menubar = self.menuBar()
        
        # 数据库菜单
        db_menu = menubar.addMenu("数据库")
        
        # 配置数据库连接
        config_action = QAction("配置数据库连接", self)
        config_action.triggered.connect(self.show_db_config_dialog)
        db_menu.addAction(config_action)
        
        # 测试连接
        test_action = QAction("测试连接", self)
        test_action.triggered.connect(self.test_connections)
        db_menu.addAction(test_action)
        
        # 连接数据库
        connect_action = QAction("连接数据库", self)
        connect_action.triggered.connect(self.connect_databases)
        db_menu.addAction(connect_action)
        
        db_menu.addSeparator()
        
        # 断开连接
        disconnect_action = QAction("断开连接", self)
        disconnect_action.triggered.connect(self.close_connections)
        db_menu.addAction(disconnect_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu("帮助")
        
        # 关于
        about_action = QAction("关于", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
        
        # 使用帮助
        help_action = QAction("使用帮助", self)
        help_action.triggered.connect(self.show_help)
        help_menu.addAction(help_action)

    def create_sync_tab(self):
        """创建同步标签页，增加批次时间显示"""
        sync_widget = QWidget()
        sync_layout = QVBoxLayout(sync_widget)
        
        # 查询语句区域
        query_group = QGroupBox("Oracle查询语句")
        query_layout = QVBoxLayout()
        
        self.query_text = QTextEdit()
        self.query_text.setPlainText("SELECT * FROM flt_all_data_sync WHERE 1=1 and fexd>='20251001' ")
        query_layout.addWidget(self.query_text)
        query_group.setLayout(query_layout)
        
        # 目标表名输入
        table_layout = QHBoxLayout()
        table_layout.addWidget(QLabel("目标表名:"))
        
        self.target_table_edit = QLineEdit(self.db_config['mysql']['target_table'])
        table_layout.addWidget(self.target_table_edit)
        
        # 状态信息区域
        status_group = QGroupBox("同步状态")
        status_layout = QVBoxLayout()
        
        self.status_text = QTextEdit()
        self.status_text.setReadOnly(True)
        status_layout.addWidget(self.status_text)
        status_group.setLayout(status_layout)
        
        # 时间统计区域 - 增加批次时间显示
        time_group = QGroupBox("时间统计")
        time_layout = QGridLayout()
        
        # 总耗时
        time_layout.addWidget(QLabel("总同步耗时:"), 0, 0)
        self.elapsed_time_label = QLabel("0.000 秒")
        time_layout.addWidget(self.elapsed_time_label, 0, 1)
        
        # 当前批次耗时
        time_layout.addWidget(QLabel("当前批次耗时:"), 0, 2)
        self.batch_time_label = QLabel("0.000 秒")
        time_layout.addWidget(self.batch_time_label, 0, 3)
        
        # 设置列拉伸
        time_layout.setColumnStretch(1, 1)
        time_layout.setColumnStretch(3, 1)
        time_group.setLayout(time_layout)
        
        # 按钮区域
        btn_layout = QHBoxLayout()
        
        self.connect_btn = QPushButton("连接数据库")
        self.connect_btn.clicked.connect(self.connect_databases)
        
        self.start_sync_btn = QPushButton("开始同步")
        self.start_sync_btn.clicked.connect(self.start_sync)
        self.start_sync_btn.setEnabled(False)
        
        self.stop_sync_btn = QPushButton("停止同步")
        self.stop_sync_btn.clicked.connect(self.stop_sync)
        self.stop_sync_btn.setEnabled(False)
        
        btn_layout.addWidget(self.connect_btn)
        btn_layout.addWidget(self.start_sync_btn)
        btn_layout.addWidget(self.stop_sync_btn)
        
        # 状态提示
        self.status_label = QLabel("请先配置并连接数据库")
        
        # 添加到布局
        sync_layout.addWidget(query_group)
        sync_layout.addLayout(table_layout)
        sync_layout.addWidget(status_group)
        sync_layout.addWidget(time_group)  # 添加时间统计组
        sync_layout.addLayout(btn_layout)
        sync_layout.addWidget(self.status_label)
        
        self.tabs.addTab(sync_widget, "数据同步")

    def create_result_tab(self):
        """创建结果标签页，增加批次统计"""
        result_widget = QWidget()
        result_layout = QVBoxLayout(result_widget)
        
        # 统计信息区域
        stats_group = QGroupBox("同步统计")
        stats_layout = QGridLayout()
        
        # 统计标签 - 增加批次统计
        self.total_label = QLabel("<b>总记录数：</b>0")
        self.success_label = QLabel("<b>成功插入：</b>0")
        self.fail_label = QLabel("<b>插入失败：</b>0")
        self.batch_label = QLabel("<b>总批次数：</b>0")
        self.time_label = QLabel("<b>总耗时：</b>0.000 秒")
        
        stats_layout.addWidget(self.total_label, 0, 0)
        stats_layout.addWidget(self.success_label, 0, 1)
        stats_layout.addWidget(self.fail_label, 0, 2)
        stats_layout.addWidget(self.batch_label, 0, 3)
        stats_layout.addWidget(self.time_label, 0, 4)
        
        # 设置列拉伸
        for i in range(5):
            stats_layout.setColumnStretch(i, 1)
            
        stats_group.setLayout(stats_layout)
        
        # 错误信息区域
        error_group = QGroupBox("错误信息")
        error_layout = QVBoxLayout()
        
        self.error_text = QTextEdit()
        self.error_text.setReadOnly(True)
        self.error_text.setMinimumHeight(100)
        error_layout.addWidget(self.error_text)
        error_group.setLayout(error_layout)
        
        # 添加到布局
        result_layout.addWidget(stats_group)
        result_layout.addWidget(error_group)
        
        self.tabs.addTab(result_widget, "同步结果")

    def set_style(self):
        """设置界面样式"""
        # 设置字体
        font = QFont("SimHei", 10)
        self.setFont(font)
        
        # 设置按钮样式
        self.connect_btn.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                padding: 6px;
                border-radius: 3px;
                border: none;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        
        self.start_sync_btn.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                padding: 6px;
                border-radius: 3px;
                border: none;
            }
            QPushButton:hover {
                background-color: #219653;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        
        self.stop_sync_btn.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                padding: 6px;
                border-radius: 3px;
                border: none;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        
        # 设置文本编辑区样式
        self.status_text.setStyleSheet("""
            QTextEdit {
                background-color: #f9f9f9;
                border: 1px solid #ddd;
                border-radius: 3px;
            }
        """)
        
        self.error_text.setStyleSheet("""
            QTextEdit {
                background-color: #f9f9f9;
                border: 1px solid #ddd;
                border-radius: 3px;
                color: #e74c3c;
            }
        """)
        
        # 设置时间标签样式
        self.elapsed_time_label.setStyleSheet("color: #2c3e50; font-weight: bold;")
        self.batch_time_label.setStyleSheet("color: #e67e22; font-weight: bold;")

    def show_db_config_dialog(self):
        """显示数据库配置对话框"""
        self.config_dialog = DatabaseConfigDialog(self, self.db_config)
        self.config_dialog.show()
        # 等待对话框关闭后更新配置
        self.config_dialog.hideEvent = self.on_config_dialog_closed

    def on_config_dialog_closed(self, event):
        """配置对话框关闭事件"""
        if hasattr(self, 'config_dialog'):
            self.db_config = self.config_dialog.get_config()
            self.target_table_edit.setText(self.db_config['mysql']['target_table'])
            self.save_config_to_file()
            event.accept()

    def load_config(self):
        """加载配置文件"""
        config = configparser.ConfigParser()
        try:
            if os.path.exists(self.config_path):
                config.read(self.config_path, encoding='utf-8')
                # 加载Oracle配置
                if 'ORACLE' in config:
                    self.db_config['oracle'] = {
                        'host': config['ORACLE'].get('host', ''),
                        'port': int(config['ORACLE'].get('port', '1521')),
                        'sid': config['ORACLE'].get('sid', ''),
                        'user': config['ORACLE'].get('user', ''),
                        'password': config['ORACLE'].get('password', '')
                    }
                # 加载MySQL配置
                if 'MYSQL' in config:
                    self.db_config['mysql'] = {
                        'host': config['MYSQL'].get('host', ''),
                        'port': int(config['MYSQL'].get('port', '3306')),
                        'db': config['MYSQL'].get('db', ''),
                        'user': config['MYSQL'].get('user', ''),
                        'password': config['MYSQL'].get('password', ''),
                        'target_table': config['SYNC'].get('target_table', 'flt_all_data_sync')
                    }
                    # 更新目标表名输入框
                    self.target_table_edit.setText(self.db_config['mysql']['target_table'])
                    
                logger.info(f"成功加载配置文件：{self.config_path}")
        except Exception as e:
            logger.error(f"加载配置文件失败：{str(e)}")
            QMessageBox.warning(self, "配置加载失败", f"加载配置时出错：{str(e)}")

    def save_config_to_file(self):
        """保存配置到文件"""
        config = configparser.ConfigParser()
        # 写入Oracle配置
        config['ORACLE'] = {
            'host': self.db_config['oracle']['host'],
            'port': str(self.db_config['oracle']['port']),
            'sid': self.db_config['oracle']['sid'],
            'user': self.db_config['oracle']['user'],
            'password': self.db_config['oracle']['password']
        }
        # 写入MySQL配置
        config['MYSQL'] = {
            'host': self.db_config['mysql']['host'],
            'port': str(self.db_config['mysql']['port']),
            'db': self.db_config['mysql']['db'],
            'user': self.db_config['mysql']['user'],
            'password': self.db_config['mysql']['password']
        }
        # 写入同步配置
        config['SYNC'] = {
            'target_table': self.db_config['mysql']['target_table']
        }

        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                config.write(f)
            logger.info(f"配置已保存到：{self.config_path}")
        except Exception as e:
            logger.error(f"保存配置失败：{str(e)}")
            raise

    def test_connections(self):
        """测试数据库连接"""
        try:
            # 获取Oracle配置
            oracle_config = self.db_config['oracle']
            if not (oracle_config['host'] and oracle_config['sid'] and oracle_config['user']):
                QMessageBox.warning(self, "输入不完整", "请填写完整的Oracle配置")
                return

            # 获取MySQL配置
            mysql_config = self.db_config['mysql']
            if not (mysql_config['host'] and mysql_config['db'] and mysql_config['user']):
                QMessageBox.warning(self, "输入不完整", "请填写完整的MySQL配置")
                return

            # 测试连接
            oracle_conn = None
            mysql_conn = None
            try:
                oracle_conn = DatabaseConnection.create_oracle_connection(
                    oracle_config['host'], oracle_config['port'], oracle_config['sid'], 
                    oracle_config['user'], oracle_config['password']
                )
                mysql_conn = DatabaseConnection.create_mysql_connection(
                    mysql_config['host'], mysql_config['port'], mysql_config['db'], 
                    mysql_config['user'], mysql_config['password']
                )
                QMessageBox.information(self, "测试成功", "所有数据库连接正常！")
                logger.info("数据库连接测试成功")
            finally:
                if oracle_conn:
                    oracle_conn.close()
                if mysql_conn:
                    mysql_conn.close()
                    
        except Exception as e:
            error_msg = f"连接测试失败：{str(e)}"
            logger.error(error_msg)
            QMessageBox.critical(self, "测试失败", error_msg)

    def connect_databases(self):
        """建立数据库连接"""
        try:
            self.statusBar().showMessage("正在连接数据库...")
            self.status_label.setText("正在连接数据库...")
            self.connect_btn.setEnabled(False)
            self.start_sync_btn.setEnabled(False)

            # 先关闭现有连接
            self.close_connections()

            # 获取配置
            oracle_config = self.db_config['oracle']
            mysql_config = self.db_config['mysql']

            # 验证配置完整性
            if not (oracle_config['host'] and oracle_config['sid'] and oracle_config['user']):
                QMessageBox.warning(self, "配置不完整", "请填写完整的Oracle配置")
                self.connect_btn.setEnabled(True)
                return

            if not (mysql_config['host'] and mysql_config['db'] and mysql_config['user']):
                QMessageBox.warning(self, "配置不完整", "请填写完整的MySQL配置")
                self.connect_btn.setEnabled(True)
                return

            # 建立Oracle连接
            oracle_conn = None
            mysql_conn = None
            try:
                oracle_conn = DatabaseConnection.create_oracle_connection(
                    oracle_config['host'], oracle_config['port'], oracle_config['sid'],
                    oracle_config['user'], oracle_config['password']
                )
                logger.info("Oracle连接建立成功")
            except Exception as e:
                raise Exception(f"Oracle连接失败：{str(e)}")

            # 建立MySQL连接
            try:
                mysql_conn = DatabaseConnection.create_mysql_connection(
                    mysql_config['host'], mysql_config['port'], mysql_config['db'],
                    mysql_config['user'], mysql_config['password']
                )
                logger.info("MySQL连接建立成功")
            except Exception as e:
                if oracle_conn:
                    oracle_conn.close()
                raise Exception(f"MySQL连接失败：{str(e)}")

            # 连接成功
            self.oracle_conn = oracle_conn
            self.mysql_conn = mysql_conn

            self.statusBar().showMessage("已连接到数据库")
            self.status_label.setText("数据库连接正常，可以开始同步")
            self.connect_btn.setText("重新连接")
            self.connect_btn.setEnabled(True)
            self.start_sync_btn.setEnabled(True)
            QMessageBox.information(self, "连接成功", "已成功连接到数据库！")

        except Exception as e:
            error_msg = f"数据库连接失败：{str(e)}"
            self.statusBar().showMessage("数据库连接失败")
            self.status_label.setText("连接失败，请检查配置")
            QMessageBox.critical(self, "连接失败", error_msg)
        finally:
            self.connect_btn.setEnabled(True)

    def start_sync(self):
        """启动数据同步"""
        try:
            if not (self.oracle_conn and self.mysql_conn):
                QMessageBox.warning(self, "连接缺失", "请先建立数据库连接")
                return

            target_table = self.target_table_edit.text().strip()
            if not target_table:
                QMessageBox.warning(self, "表名为空", "请填写目标表名")
                return

            query = self.query_text.toPlainText().strip()
            if not query:
                QMessageBox.warning(self, "查询为空", "请输入查询语句")
                return

            # 重置同步状态
            self.reset_sync_state()

            # 验证连接有效性
            try:
                self.oracle_conn.ping()
                self.mysql_conn.ping(reconnect=False)
            except Exception as e:
                QMessageBox.warning(self, "连接失效", f"数据库连接已失效：{str(e)}\n请重新连接")
                self.start_sync_btn.setEnabled(False)
                return

            # 更新UI状态
            self.statusBar().showMessage("正在同步数据...")
            self.status_label.setText("正在同步数据...")
            self.clear_status_text()
            self.start_sync_btn.setEnabled(False)
            self.stop_sync_btn.setEnabled(True)
            self.connect_btn.setEnabled(False)

            # 创建并启动同步线程
            self.sync_worker = SyncWorker(
                self.oracle_conn, self.mysql_conn, query, target_table
            )
            
            # 连接信号 - 增加批次时间信号
            self.sync_worker.status_updated.connect(self.update_sync_status)
            self.sync_worker.error_occurred.connect(self.handle_thread_error)
            self.sync_worker.stats_updated.connect(self.update_stats)
            self.sync_worker.sync_finished.connect(self.handle_sync_finished)
            self.sync_worker.time_updated.connect(self.update_elapsed_time)
            self.sync_worker.batch_time_updated.connect(self.update_batch_time)  # 批次时间更新
            
            self.sync_worker.start()

            logger.info("数据同步线程已启动")
        except Exception as e:
            error_msg = f"启动同步失败：{str(e)}"
            logger.error(error_msg)
            self.status_label.setText("启动同步失败")
            self.start_sync_btn.setEnabled(True)
            self.stop_sync_btn.setEnabled(False)
            self.connect_btn.setEnabled(True)
            QMessageBox.critical(self, "启动失败", error_msg)

    def reset_sync_state(self):
        """重置同步状态（准备新的同步）"""
        # 重置统计标签
        self.total_label.setText("<b>总记录数：</b>0")
        self.success_label.setText("<b>成功插入：</b>0")
        self.fail_label.setText("<b>插入失败：</b>0")
        self.batch_label.setText("<b>总批次数：</b>0")
        self.time_label.setText("<b>总耗时：</b>0.000 秒")
        
        # 重置时间显示
        self.elapsed_time_label.setText("0.000 秒")
        self.batch_time_label.setText("0.000 秒")
        
        # 清空错误信息
        self.error_text.clear()

    def stop_sync(self):
        """停止数据同步"""
        if self.sync_worker and self.sync_worker.isRunning():
            self.status_label.setText("正在停止同步...")
            self.stop_sync_btn.setEnabled(False)
            self.sync_worker.stop()
            logger.info("已请求停止同步线程")

    def update_sync_status(self, message):
        """更新同步状态信息"""
        self.status_text.append(f"{time.strftime('%H:%M:%S')} - {message}")
        self.status_label.setText(message)
        # 滚动到底部
        self.status_text.moveCursor(self.status_text.textCursor().End)

    def clear_status_text(self):
        """清空状态文本"""
        self.status_text.clear()

    def update_stats(self, total, success, fail):
        """实时更新统计信息"""
        self.total_label.setText(f"<b>总记录数：</b>{total}")
        self.success_label.setText(f"<b>成功插入：</b>{success}")
        self.fail_label.setText(f"<b>插入失败：</b>{fail}")

    def update_elapsed_time(self, elapsed):
        """更新总耗时显示，精确到毫秒"""
        self.elapsed_time_label.setText(f"{elapsed:.3f} 秒")

    def update_batch_time(self, batch_time):
        """更新当前批次耗时显示，精确到毫秒"""
        self.batch_time_label.setText(f"{batch_time:.3f} 秒")

    def handle_sync_finished(self, result):
        """处理同步完成事件，显示总批次信息"""
        try:
            is_success = result['success']
            total = result['total']
            success = result['success']
            fail = result['fail']
            elapsed_time = result['time']
            errors = result['errors']
            batches = result['batches']  # 总批次数

            # 更新最终统计信息
            self.total_label.setText(f"<b>总记录数：</b>{total}")
            self.success_label.setText(f"<b>成功插入：</b>{success}")
            self.fail_label.setText(f"<b>插入失败：</b>{fail}")
            self.batch_label.setText(f"<b>总批次数：</b>{batches}")
            self.time_label.setText(f"<b>总耗时：</b>{elapsed_time:.3f} 秒")
            
            # 更新时间显示
            self.elapsed_time_label.setText(f"{elapsed_time:.3f} 秒")
            # 最后批次时间保持不变

            # 显示错误信息
            self.error_text.clear()
            if errors:
                for i, error in enumerate(errors, 1):
                    self.error_text.append(f"错误 {i}：{error}\n")

            # 更新UI状态
            self.start_sync_btn.setEnabled(True)
            self.stop_sync_btn.setEnabled(False)
            self.connect_btn.setEnabled(True)

            # 显示结果提示
            if is_success:
                self.statusBar().showMessage(f"同步完成：成功 {success} 条，失败 {fail} 条，共 {batches} 批")
                self.status_label.setText(f"同步完成：成功 {success} 条，失败 {fail} 条，共 {batches} 批")
                QMessageBox.information(
                    self,
                    "同步成功",
                    f"数据同步完成！\n总记录数：{total} 条\n成功插入：{success} 条\n失败：{fail} 条\n"
                    f"总批次数：{batches}\n总耗时：{elapsed_time:.3f} 秒"
                )
            else:
                error_msg = "\n".join(errors[:5])
                if len(errors) > 5:
                    error_msg += f"\n...（共 {len(errors)} 个错误）"

                self.statusBar().showMessage("同步失败")
                self.status_label.setText("同步失败")
                QMessageBox.critical(
                    self,
                    "同步失败",
                    f"同步过程中发生错误：\n{error_msg}"
                )

            # 切换到结果标签页
            self.tabs.setCurrentIndex(1)

        except Exception as e:
            error_msg = f"处理同步结果失败：{str(e)}"
            logger.error(error_msg)
            QMessageBox.critical(self, "结果处理错误", error_msg)

    def handle_thread_error(self, error_msg):
        """处理线程错误"""
        logger.error(f"同步线程错误：{error_msg}")
        self.statusBar().showMessage("同步错误")
        self.status_label.setText("同步错误")
        self.update_sync_status(f"错误：{error_msg}")
        
        # 在错误信息区域显示
        self.error_text.append(f"{error_msg}\n")
        
        self.start_sync_btn.setEnabled(True)
        self.stop_sync_btn.setEnabled(False)
        self.connect_btn.setEnabled(True)
        QMessageBox.critical(self, "同步错误", f"同步过程中发生错误：{error_msg}")

    def close_connections(self):
        """关闭数据库连接"""
        try:
            if self.oracle_conn:
                try:
                    self.oracle_conn.close()
                    logger.info("Oracle连接已关闭")
                except Exception as e:
                    logger.warning(f"关闭Oracle连接失败：{str(e)}")
                self.oracle_conn = None

            if self.mysql_conn:
                try:
                    self.mysql_conn.close()
                    logger.info("MySQL连接已关闭")
                except Exception as e:
                    logger.warning(f"关闭MySQL连接失败：{str(e)}")
                self.mysql_conn = None
                
            self.statusBar().showMessage("未连接到数据库")
            self.status_label.setText("已断开数据库连接")
            self.start_sync_btn.setEnabled(False)
            self.connect_btn.setText("连接数据库")
            
        except Exception as e:
            logger.error(f"关闭数据库连接时发生错误：{str(e)}")

    def show_about(self):
        """显示关于对话框"""
        QMessageBox.about(
            self, 
            "关于", 
            "Oracle到MySQL数据同步工具\n版本：1.1\n带批次时间统计功能的增强版"
        )

    def show_help(self):
        """显示帮助信息"""
        QMessageBox.information(
            self, 
            "使用帮助", 
            "1. 首先在菜单栏的'数据库'中配置连接信息\n"
            "2. 测试连接确保配置正确\n"
            "3. 连接数据库\n"
            "4. 在'数据同步'标签页中输入查询语句和目标表名\n"
            "5. 点击'开始同步'按钮进行数据同步\n"
            "6. 同步过程中可查看总耗时和当前批次耗时\n"
            "7. 在'同步结果'标签页查看详细统计信息"
        )

    def closeEvent(self, event):
        """窗口关闭事件处理"""
        try:
            if self.sync_worker and self.sync_worker.isRunning():
                self.sync_worker.stop()
                self.sync_worker.wait(5000)
                logger.info("同步线程已停止")

            self.close_connections()
            logger.info("程序已正常关闭")
            event.accept()
        except Exception as e:
            logger.error(f"关闭窗口时发生错误：{str(e)}")
            event.accept()

if __name__ == "__main__":
    try:
        app = QApplication(sys.argv)
        # 确保中文显示正常
        font = QFont("SimHei")
        app.setFont(font)
        
        window = DataSyncTool()
        window.show()
        
        sys.exit(app.exec_())
    except Exception as e:
        error_msg = f"程序启动失败：{str(e)}"
        logging.critical(error_msg, exc_info=True)
        print(error_msg)
        sys.exit(1)
    