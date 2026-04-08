import sys
import time
import logging
import configparser
import pandas as pd
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QPushButton, QTextEdit, QTableWidget, 
                            QTableWidgetItem, QMessageBox, QGroupBox, 
                            QFormLayout, QLineEdit, QTextBrowser)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont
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

class SyncThread(QThread):
    """数据同步线程"""
    sync_finished = pyqtSignal(dict)      # 同步完成信号
    data_chunk_ready = pyqtSignal(object, int, int, int)  # 数据块准备好信号（使用object避免大数据传输）
    error_occurred = pyqtSignal(str)      # 错误信号
    status_updated = pyqtSignal(str)      # 状态更新信号
    stats_updated = pyqtSignal(int, int, int)  # 统计信息更新信号

    def __init__(self, oracle_conn, mysql_conn, query, target_table, batch_size=1000):
        super().__init__()
        self.oracle_conn = oracle_conn
        self.mysql_conn = mysql_conn
        self.query = query
        self.target_table = target_table
        self.is_running = True
        self.batch_size = batch_size  # 数据库操作批次大小
        self.ui_update_chunk = 500    # UI更新块大小（累积多少条记录更新一次UI）
        self.columns = None  # 存储列名信息
        self.temp_data = []  # 临时存储数据，用于批量更新UI

    def run(self):
        """线程核心逻辑"""
        try:
            # 验证连接有效性
            if not self._check_connections():
                return

            start_time = time.time()
            total_count = 0
            success_count = 0
            fail_count = 0
            error_messages = []

            self.status_updated.emit("开始同步数据...")
            logger.info("开始同步数据...")

            oracle_cursor = None
            try:
                oracle_cursor = self.oracle_conn.cursor()
                oracle_cursor.execute(self.query)
                self.columns = [col[0].lower() for col in oracle_cursor.description]

                # 生成插入SQL
                insert_sql = f"INSERT INTO {self.target_table} ({', '.join(self.columns)}) VALUES ({', '.join(['%s'] * len(self.columns))})"
                self.status_updated.emit(f"开始读取数据，将插入到表 {self.target_table}")

                # 循环读取所有批次数据
                while self.is_running:
                    batch_rows = oracle_cursor.fetchmany(self.batch_size)
                    if not batch_rows:
                        break

                    batch_count = len(batch_rows)
                    total_count += batch_count
                    
                    # 实时更新统计信息（仅数值，轻量操作）
                    self.stats_updated.emit(total_count, success_count, fail_count)
                    self.status_updated.emit(f"已读取 {total_count} 条数据...")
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
                        
                        # 累积数据，达到一定数量再通知UI更新
                        self.temp_data.extend(batch_rows)
                        if len(self.temp_data) >= self.ui_update_chunk:
                            # 发送数据块到UI（只发送引用和元数据，避免大数据拷贝）
                            self.data_chunk_ready.emit(
                                (self.columns, self.temp_data.copy()), 
                                total_count, success_count, fail_count
                            )
                            self.temp_data.clear()  # 清空临时数据
                        
                        # 更新统计信息
                        self.stats_updated.emit(total_count, success_count, fail_count)
                        self.status_updated.emit(f"已成功插入 {success_count} 条数据...")
                        logger.info(f"插入成功：累计 {success_count} 条")

                    except Exception as e:
                        self.mysql_conn.rollback()
                        fail_count += batch_count
                        error_msg = f"批次插入失败（累计失败 {fail_count} 条）：{str(e)}"
                        error_messages.append(error_msg)
                        logger.error(error_msg, exc_info=True)
                        self.status_updated.emit(error_msg)
                        # 更新统计信息（包含失败计数）
                        self.stats_updated.emit(total_count, success_count, fail_count)
                    finally:
                        if mysql_cursor:
                            try:
                                mysql_cursor.close()
                            except Exception as e:
                                logger.warning(f"关闭MySQL游标失败：{str(e)}")

                # 处理剩余的临时数据
                if self.temp_data:
                    self.data_chunk_ready.emit(
                        (self.columns, self.temp_data), 
                        total_count, success_count, fail_count
                    )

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
                        'errors': []
                    })
                    return

                # 计算耗时并发送最终结果
                elapsed_time = round(time.time() - start_time, 2)
                logger.info(f"同步完成！总记录：{total_count} 条，成功：{success_count} 条，失败：{fail_count} 条，耗时：{elapsed_time} 秒")

                self.sync_finished.emit({
                    'success': len(error_messages) == 0,
                    'total': total_count,
                    'success': success_count,
                    'fail': fail_count,
                    'time': elapsed_time,
                    'errors': error_messages
                })

            except Exception as e:
                error_msg = f"Oracle数据读取错误：{str(e)}"
                logger.error(error_msg, exc_info=True)
                error_messages.append(error_msg)
                self.error_occurred.emit(error_msg)
            finally:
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
                'errors': [error_msg]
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
        if not self.wait(5000):
            logger.warning("同步线程未能正常终止，已强制结束")

class DataSyncTool(QMainWindow):
    """数据同步工具主窗口"""
    def __init__(self):
        super().__init__()
        self.oracle_conn = None
        self.mysql_conn = None
        self.sync_thread = None
        self.columns = None   # 存储列信息
        self.total_rows = 0   # 总记录数计数器
        self.config_path = os.path.join(os.path.dirname(__file__), "dbCfg.ini")
        self.ui_update_timer = QTimer(self)  # UI更新定时器，控制刷新频率
        self.pending_data = []  # 待处理的UI更新数据
        self.is_updating_ui = False  # UI更新标志，防止重入
        self.init_ui()
        self.load_config()
        self.setup_ui_timer()

    def init_ui(self):
        """初始化UI布局"""
        self.setWindowTitle("Oracle到MySQL数据同步工具")
        self.setGeometry(100, 100, 1000, 700)
        self.setMinimumSize(900, 600)

        # 主布局
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # 标签页控件
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        # 1. 配置标签页
        self.config_tab = QWidget()
        self.tabs.addTab(self.config_tab, "数据库配置")
        self.init_config_tab()

        # 2. 同步标签页
        self.sync_tab = QWidget()
        self.tabs.addTab(self.sync_tab, "数据同步")
        self.init_sync_tab()

        # 3. 结果标签页
        self.result_tab = QWidget()
        self.tabs.addTab(self.result_tab, "同步结果")
        self.init_result_tab()

        # 状态栏
        self.statusBar().showMessage("未连接到数据库")

    def setup_ui_timer(self):
        """设置UI更新定时器，控制刷新频率"""
        self.ui_update_timer.timeout.connect(self.process_pending_data)
        self.ui_update_timer.setInterval(200)  # 每200ms处理一次待更新数据

    def init_config_tab(self):
        """初始化配置标签页"""
        layout = QVBoxLayout(self.config_tab)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(15)

        # 数据库配置分组
        db_group = QGroupBox("数据库连接配置")
        db_layout = QVBoxLayout()
        
        # Oracle配置
        oracle_layout = QFormLayout()
        oracle_layout.setRowWrapPolicy(QFormLayout.DontWrapRows)
        oracle_layout.setSpacing(8)
        
        self.oracle_host = QLineEdit(placeholderText="主机地址")
        self.oracle_port = QLineEdit("1521")
        self.oracle_sid = QLineEdit(placeholderText="SID")
        self.oracle_user = QLineEdit(placeholderText="用户名")
        self.oracle_password = QLineEdit(placeholderText="密码")
        self.oracle_password.setEchoMode(QLineEdit.Password)

        oracle_layout.addRow("Oracle主机：", self.oracle_host)
        oracle_layout.addRow("Oracle端口：", self.oracle_port)
        oracle_layout.addRow("Oracle SID：", self.oracle_sid)
        oracle_layout.addRow("Oracle用户名：", self.oracle_user)
        oracle_layout.addRow("Oracle密码：", self.oracle_password)

        # MySQL配置
        mysql_layout = QFormLayout()
        mysql_layout.setRowWrapPolicy(QFormLayout.DontWrapRows)
        mysql_layout.setSpacing(8)
        
        self.mysql_host = QLineEdit(placeholderText="主机地址")
        self.mysql_port = QLineEdit("3306")
        self.mysql_db = QLineEdit(placeholderText="数据库名")
        self.mysql_user = QLineEdit(placeholderText="用户名")
        self.mysql_password = QLineEdit(placeholderText="密码")
        self.mysql_password.setEchoMode(QLineEdit.Password)
        self.target_table = QLineEdit("flt_all_data_sync", placeholderText="目标表名")

        mysql_layout.addRow("MySQL主机：", self.mysql_host)
        mysql_layout.addRow("MySQL端口：", self.mysql_port)
        mysql_layout.addRow("MySQL数据库：", self.mysql_db)
        mysql_layout.addRow("MySQL用户名：", self.mysql_user)
        mysql_layout.addRow("MySQL密码：", self.mysql_password)
        mysql_layout.addRow("目标表名：", self.target_table)

        # 添加到数据库配置分组
        db_layout.addLayout(oracle_layout)
        db_layout.addSpacing(10)
        db_layout.addLayout(mysql_layout)
        db_group.setLayout(db_layout)
        layout.addWidget(db_group)

        # 按钮布局
        btn_layout = QHBoxLayout()
        self.test_conn_btn = QPushButton("测试连接")
        self.save_config_btn = QPushButton("保存配置")

        self.test_conn_btn.clicked.connect(self.test_connections)
        self.save_config_btn.clicked.connect(self.save_config)

        btn_layout.addWidget(self.test_conn_btn)
        btn_layout.addWidget(self.save_config_btn)
        layout.addLayout(btn_layout)

        layout.addStretch()

    def init_sync_tab(self):
        """初始化同步标签页"""
        layout = QVBoxLayout(self.sync_tab)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(15)

        # 查询语句输入框
        query_group = QGroupBox("Oracle查询语句")
        query_layout = QVBoxLayout()
        self.query_edit = QTextEdit()
        self.query_edit.setPlainText("SELECT * FROM flt_all_data_sync WHERE 1=1")
        query_layout.addWidget(self.query_edit)
        query_group.setLayout(query_layout)
        layout.addWidget(query_group)

        # 状态信息显示区域
        status_group = QGroupBox("同步状态")
        status_layout = QVBoxLayout()
        self.status_browser = QTextBrowser()
        self.status_browser.setReadOnly(True)
        status_layout.addWidget(self.status_browser)
        status_group.setLayout(status_layout)
        layout.addWidget(status_group)

        # 控制按钮布局
        control_layout = QHBoxLayout()
        self.connect_btn = QPushButton("连接数据库")
        self.start_sync_btn = QPushButton("开始同步")
        self.stop_sync_btn = QPushButton("停止同步")

        # 初始状态
        self.start_sync_btn.setEnabled(False)
        self.stop_sync_btn.setEnabled(False)

        # 绑定按钮事件
        self.connect_btn.clicked.connect(self.connect_databases)
        self.start_sync_btn.clicked.connect(self.start_sync)
        self.stop_sync_btn.clicked.connect(self.stop_sync)

        control_layout.addWidget(self.connect_btn)
        control_layout.addWidget(self.start_sync_btn)
        control_layout.addWidget(self.stop_sync_btn)
        layout.addLayout(control_layout)

        # 状态提示标签
        self.status_label = QLabel("请先配置数据库连接并测试连接")
        self.status_label.setStyleSheet("color: #666;")
        layout.addWidget(self.status_label)

    def init_result_tab(self):
        """初始化结果标签页"""
        layout = QVBoxLayout(self.result_tab)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(15)

        # 同步统计信息
        stats_group = QGroupBox("同步统计")
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(20)
        
        self.total_label = QLabel("<b>总记录数：</b>0")
        self.success_label = QLabel("<b>成功插入：</b>0")
        self.fail_label = QLabel("<b>插入失败：</b>0")
        self.time_label = QLabel("<b>耗时：</b>0 秒")

        for label in [self.total_label, self.success_label, self.fail_label, self.time_label]:
            label.setFont(QFont("SimHei", 10))
            stats_layout.addWidget(label)

        stats_group.setLayout(stats_layout)
        layout.addWidget(stats_group)

        # 错误信息显示
        error_group = QGroupBox("错误信息")
        error_layout = QVBoxLayout()
        self.error_browser = QTextBrowser()
        self.error_browser.setReadOnly(True)
        error_layout.addWidget(self.error_browser)
        error_group.setLayout(error_layout)
        layout.addWidget(error_group)

        # 数据表格
        self.result_table = QTableWidget()
        self.result_table.setAlternatingRowColors(True)
        self.result_table.setColumnCount(0)
        self.result_table.setRowCount(0)
        header = self.result_table.horizontalHeader()
        header.setStretchLastSection(True)
        layout.addWidget(self.result_table)

    def load_config(self):
        """加载配置文件"""
        config = configparser.ConfigParser()
        try:
            if os.path.exists(self.config_path):
                config.read(self.config_path, encoding='utf-8')
                # 加载Oracle配置
                if 'ORACLE' in config:
                    self.oracle_host.setText(config['ORACLE'].get('host', ''))
                    self.oracle_port.setText(config['ORACLE'].get('port', '1521'))
                    self.oracle_sid.setText(config['ORACLE'].get('sid', ''))
                    self.oracle_user.setText(config['ORACLE'].get('user', ''))
                    self.oracle_password.setText(config['ORACLE'].get('password', ''))
                # 加载MySQL配置
                if 'MYSQL' in config:
                    self.mysql_host.setText(config['MYSQL'].get('host', ''))
                    self.mysql_port.setText(config['MYSQL'].get('port', '3306'))
                    self.mysql_db.setText(config['MYSQL'].get('db', ''))
                    self.mysql_user.setText(config['MYSQL'].get('user', ''))
                    self.mysql_password.setText(config['MYSQL'].get('password', ''))
                # 加载目标表配置
                if 'SYNC' in config:
                    self.target_table.setText(config['SYNC'].get('target_table', 'flt_all_data_sync'))
                    
                logger.info(f"成功加载配置文件：{self.config_path}")
        except Exception as e:
            logger.error(f"加载配置文件失败：{str(e)}")
            QMessageBox.warning(self, "配置加载失败", f"加载配置时出错：{str(e)}")

    def save_config(self):
        """保存配置文件"""
        config = configparser.ConfigParser()
        # 写入Oracle配置
        config['ORACLE'] = {
            'host': self.oracle_host.text().strip(),
            'port': self.oracle_port.text().strip() or '1521',
            'sid': self.oracle_sid.text().strip(),
            'user': self.oracle_user.text().strip(),
            'password': self.oracle_password.text().strip()
        }
        # 写入MySQL配置
        config['MYSQL'] = {
            'host': self.mysql_host.text().strip(),
            'port': self.mysql_port.text().strip() or '3306',
            'db': self.mysql_db.text().strip(),
            'user': self.mysql_user.text().strip(),
            'password': self.mysql_password.text().strip()
        }
        # 写入同步配置
        config['SYNC'] = {
            'target_table': self.target_table.text().strip() or 'flt_all_data_sync'
        }

        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                config.write(f)
            logger.info(f"配置已保存到：{self.config_path}")
            QMessageBox.information(self, "保存成功", "配置已成功保存")
        except Exception as e:
            logger.error(f"保存配置失败：{str(e)}")
            QMessageBox.critical(self, "保存失败", f"保存配置时出错：{str(e)}")

    def test_connections(self):
        """测试数据库连接"""
        try:
            # 测试Oracle连接
            oracle_host = self.oracle_host.text().strip()
            oracle_port = self.oracle_port.text().strip()
            oracle_sid = self.oracle_sid.text().strip()
            oracle_user = self.oracle_user.text().strip()
            
            if not (oracle_host and oracle_port and oracle_sid and oracle_user):
                QMessageBox.warning(self, "输入不完整", "请填写完整的Oracle配置")
                return
                
            try:
                oracle_port = int(oracle_port)
            except ValueError:
                QMessageBox.warning(self, "端口错误", "Oracle端口必须是整数")
                return

            # 测试MySQL连接
            mysql_host = self.mysql_host.text().strip()
            mysql_port = self.mysql_port.text().strip()
            mysql_db = self.mysql_db.text().strip()
            mysql_user = self.mysql_user.text().strip()
            
            if not (mysql_host and mysql_port and mysql_db and mysql_user):
                QMessageBox.warning(self, "输入不完整", "请填写完整的MySQL配置")
                return
                
            try:
                mysql_port = int(mysql_port)
            except ValueError:
                QMessageBox.warning(self, "端口错误", "MySQL端口必须是整数")
                return

            # 测试连接
            oracle_conn = None
            mysql_conn = None
            try:
                oracle_conn = DatabaseConnection.create_oracle_connection(
                    oracle_host, oracle_port, oracle_sid, oracle_user, self.oracle_password.text().strip()
                )
                mysql_conn = DatabaseConnection.create_mysql_connection(
                    mysql_host, mysql_port, mysql_db, mysql_user, self.mysql_password.text().strip()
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

            # 先关闭现有连接
            self.close_connections()

            # 建立Oracle连接
            oracle_conn = None
            mysql_conn = None
            try:
                oracle_host = self.oracle_host.text().strip()
                oracle_port = int(self.oracle_port.text().strip() or '1521')
                oracle_sid = self.oracle_sid.text().strip()
                oracle_user = self.oracle_user.text().strip()
                oracle_pwd = self.oracle_password.text().strip()

                oracle_conn = DatabaseConnection.create_oracle_connection(
                    oracle_host, oracle_port, oracle_sid, oracle_user, oracle_pwd
                )
                logger.info("Oracle连接建立成功")
            except Exception as e:
                raise Exception(f"Oracle连接失败：{str(e)}")

            # 建立MySQL连接
            try:
                mysql_host = self.mysql_host.text().strip()
                mysql_port = int(self.mysql_port.text().strip() or '3306')
                mysql_db = self.mysql_db.text().strip()
                mysql_user = self.mysql_user.text().strip()
                mysql_pwd = self.mysql_password.text().strip()

                mysql_conn = DatabaseConnection.create_mysql_connection(
                    mysql_host, mysql_port, mysql_db, mysql_user, mysql_pwd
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

            target_table = self.target_table.text().strip()
            if not target_table:
                QMessageBox.warning(self, "表名为空", "请填写目标表名")
                return

            query = self.query_edit.toPlainText().strip()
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
            self.status_browser.clear()
            self.start_sync_btn.setEnabled(False)
            self.stop_sync_btn.setEnabled(True)
            self.connect_btn.setEnabled(False)

            # 启动UI更新定时器
            self.ui_update_timer.start()

            # 创建并启动同步线程
            self.sync_thread = SyncThread(self.oracle_conn, self.mysql_conn, query, target_table)
            self.sync_thread.sync_finished.connect(self.handle_sync_finished)
            self.sync_thread.data_chunk_ready.connect(self.queue_data_update)  # 队列化数据更新
            self.sync_thread.error_occurred.connect(self.handle_thread_error)
            self.sync_thread.status_updated.connect(self.update_sync_status)
            self.sync_thread.stats_updated.connect(self.update_stats)
            self.sync_thread.start()

            logger.info("数据同步线程已启动")
        except Exception as e:
            error_msg = f"启动同步失败：{str(e)}"
            logger.error(error_msg)
            self.status_label.setText("启动同步失败")
            self.start_sync_btn.setEnabled(True)
            self.stop_sync_btn.setEnabled(False)
            self.connect_btn.setEnabled(True)
            self.ui_update_timer.stop()
            QMessageBox.critical(self, "启动失败", error_msg)

    def reset_sync_state(self):
        """重置同步状态（准备新的同步）"""
        self.total_rows = 0
        self.columns = None
        self.pending_data = []
        self.result_table.setRowCount(0)
        self.result_table.setColumnCount(0)
        self.total_label.setText("<b>总记录数：</b>0")
        self.success_label.setText("<b>成功插入：</b>0")
        self.fail_label.setText("<b>插入失败：</b>0")
        self.time_label.setText("<b>耗时：</b>0 秒")
        self.error_browser.clear()

    def stop_sync(self):
        """停止数据同步"""
        if self.sync_thread and self.sync_thread.isRunning():
            self.status_label.setText("正在停止同步...")
            self.stop_sync_btn.setEnabled(False)
            self.sync_thread.stop()
            logger.info("已请求停止同步线程")

    def update_sync_status(self, message):
        """更新同步状态信息"""
        self.status_browser.append(f"{time.strftime('%H:%M:%S')} - {message}")
        self.status_browser.moveCursor(self.status_browser.textCursor().End)
        self.status_label.setText(message)

    def update_stats(self, total, success, fail):
        """实时更新统计信息"""
        # 轻量级UI操作，直接更新
        self.total_label.setText(f"<b>总记录数：</b>{total}")
        self.success_label.setText(f"<b>成功插入：</b>{success}")
        self.fail_label.setText(f"<b>插入失败：</b>{fail}")

    def queue_data_update(self, data_package, total, success, fail):
        """将数据更新请求加入队列，避免直接UI操作"""
        # 仅将必要数据加入队列，避免大数据块在信号中传递
        self.pending_data.append((data_package, total, success, fail))

    def process_pending_data(self):
        """处理待更新数据，批量更新UI"""
        if self.is_updating_ui or not self.pending_data:
            return
            
        try:
            self.is_updating_ui = True  # 防止重入
            
            # 一次性处理所有待更新数据
            while self.pending_data:
                data_package, total, success, fail = self.pending_data.pop(0)
                columns, rows = data_package
                
                # 设置列信息（首次处理时）
                if self.columns is None:
                    self.columns = columns
                    self.result_table.setColumnCount(len(self.columns))
                    self.result_table.setHorizontalHeaderLabels(self.columns)
                
                # 获取当前批次的记录数
                batch_rows = len(rows)
                current_row = self.total_rows  # 当前起始行
                
                # 预分配表格行数（减少UI重绘次数）
                self.total_rows += batch_rows
                self.result_table.setRowCount(self.total_rows)
                
                # 批量填充数据
                for row_idx in range(batch_rows):
                    for col_idx in range(len(self.columns)):
                        cell_value = rows[row_idx][col_idx]
                        item_text = str(cell_value) if cell_value is not None else ""
                        item = QTableWidgetItem(item_text)
                        item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                        self.result_table.setItem(current_row + row_idx, col_idx, item)
                
                # 只在首次加载时调整列宽，避免频繁调整
                if current_row == 0:
                    self.result_table.resizeColumnsToContents()
            
            # 滚动到最新行（仅在有数据时）
            if self.total_rows > 0:
                self.result_table.scrollToBottom()
                
            # 更新统计信息
            self.update_stats(total, success, fail)
                
        except Exception as e:
            error_msg = f"刷新数据时发生错误：{str(e)}"
            logger.error(error_msg, exc_info=True)
            self.status_browser.append(f"{time.strftime('%H:%M:%S')} - 错误：{error_msg}")
        finally:
            self.is_updating_ui = False

    def handle_sync_finished(self, result):
        """处理同步完成事件"""
        try:
            # 停止UI更新定时器
            self.ui_update_timer.stop()
            
            is_success = result['success']
            total = result['total']
            success = result['success']
            fail = result['fail']
            elapsed_time = result['time']
            errors = result['errors']

            # 处理可能剩余的待更新数据
            if self.pending_data:
                self.process_pending_data()

            # 更新最终统计信息
            self.total_label.setText(f"<b>总记录数：</b>{total}")
            self.success_label.setText(f"<b>成功插入：</b>{success}")
            self.fail_label.setText(f"<b>插入失败：</b>{fail}")
            self.time_label.setText(f"<b>耗时：</b>{elapsed_time} 秒")

            # 显示错误信息
            self.error_browser.clear()
            if errors:
                for i, error in enumerate(errors, 1):
                    self.error_browser.append(f"错误 {i}：{error}")

            # 更新UI状态
            self.start_sync_btn.setEnabled(True)
            self.stop_sync_btn.setEnabled(False)
            self.connect_btn.setEnabled(True)

            # 显示结果提示
            if is_success:
                self.statusBar().showMessage(f"同步完成：成功 {success} 条，失败 {fail} 条")
                self.status_label.setText(f"同步完成：成功 {success} 条，失败 {fail} 条")
                QMessageBox.information(
                    self, "同步成功",
                    f"数据同步完成！\n总记录数：{total} 条\n成功插入：{success} 条\n失败：{fail} 条\n耗时：{elapsed_time} 秒"
                )
            else:
                error_msg = "\n".join(errors[:5])
                if len(errors) > 5:
                    error_msg += f"\n...（共 {len(errors)} 个错误）"

                self.statusBar().showMessage("同步失败")
                self.status_label.setText("同步失败")
                QMessageBox.critical(
                    self, "同步失败",
                    f"同步过程中发生错误：\n{error_msg}"
                )

            # 切换到结果标签页
            self.tabs.setCurrentIndex(2)

        except Exception as e:
            error_msg = f"处理同步结果失败：{str(e)}"
            logger.error(error_msg)
            QMessageBox.critical(self, "结果处理错误", error_msg)

    def handle_thread_error(self, error_msg):
        """处理线程错误"""
        logger.error(f"同步线程错误：{error_msg}")
        self.statusBar().showMessage("同步错误")
        self.status_label.setText("同步错误")
        self.status_browser.append(f"{time.strftime('%H:%M:%S')} - 错误：{error_msg}")
        self.error_browser.append(error_msg)  # 在结果标签页也显示错误
        self.start_sync_btn.setEnabled(True)
        self.stop_sync_btn.setEnabled(False)
        self.connect_btn.setEnabled(True)
        self.ui_update_timer.stop()  # 发生错误时停止UI更新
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
        except Exception as e:
            logger.error(f"关闭数据库连接时发生错误：{str(e)}")

    def closeEvent(self, event):
        """窗口关闭事件"""
        try:
            # 停止UI更新定时器
            self.ui_update_timer.stop()
            
            if self.sync_thread and self.sync_thread.isRunning():
                self.sync_thread.stop()
                logger.info("同步线程已停止")

            self.close_connections()
            logger.info("程序已正常关闭")
            event.accept()
        except Exception as e:
            logger.error(f"关闭窗口时发生错误：{str(e)}")
            event.accept()

if __name__ == "__main__":
    try:
        # 解决中文显示问题
        QApplication.setStyle("Fusion")
        font = QFont("SimHei", 9)
        app = QApplication(sys.argv)
        app.setFont(font)

        # 捕获未处理异常
        def handle_uncaught_exception(exc_type, exc_value, exc_traceback):
            if issubclass(exc_type, KeyboardInterrupt):
                app.quit()
                return

            error_msg = f"未捕获异常：{exc_type.__name__}: {str(exc_value)}"
            logger.critical(error_msg, exc_info=(exc_type, exc_value, exc_traceback))
            QMessageBox.critical(
                None, "致命错误",
                f"程序发生错误，将退出：\n{error_msg}\n\n详情请查看日志"
            )
            app.quit()

        sys.excepthook = handle_uncaught_exception

        # 启动主窗口
        window = DataSyncTool()
        window.show()
        sys.exit(app.exec_())
    except Exception as e:
        error_msg = f"程序启动失败：{str(e)}"
        logging.critical(error_msg, exc_info=True)
        print(error_msg)
        sys.exit(1)
    