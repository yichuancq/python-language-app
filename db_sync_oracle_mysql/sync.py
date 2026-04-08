import sys
import time
import logging
import configparser
import pandas as pd
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QPushButton, QTextEdit, QTableWidget, 
                            QTableWidgetItem, QProgressBar, QMessageBox, QGroupBox, 
                            QFormLayout, QLineEdit)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont
import cx_Oracle
import mysql.connector
from mysql.connector import Error

# 确保日志目录存在
if not os.path.exists('logs'):
    os.makedirs('logs')

# 配置日志 - 更详细的日志设置
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("logs/data_sync.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('data_sync_tool')

class SyncThread(QThread):
    """数据同步线程，用于在后台执行同步操作，避免UI卡顿"""
    progress_updated = pyqtSignal(int)
    sync_finished = pyqtSignal(dict)
    data_fetched = pyqtSignal(pd.DataFrame)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, oracle_conn, mysql_conn, query):
        super().__init__()
        self.oracle_conn = oracle_conn
        self.mysql_conn = mysql_conn
        self.query = query
        self.is_running = True
        
    def run(self):
        try:
            # 验证连接是否有效
            if self.oracle_conn is None or self.oracle_conn.ping() is False:
                self.error_occurred.emit("Oracle连接无效或已关闭")
                return
                
            if self.mysql_conn is None or not self.mysql_conn.is_connected():
                self.error_occurred.emit("MySQL连接无效或已关闭")
                return

            start_time = time.time()
            total_count = 0
            success_count = 0
            fail_count = 0
            error_messages = []
            
            logger.info("开始同步数据...")
            logger.info(f"执行查询: {self.query}")
            
            # 从Oracle查询数据
            oracle_cursor = None
            try:
                oracle_cursor = self.oracle_conn.cursor()
                oracle_cursor.execute(self.query)
                
                # 获取列名
                columns = [i[0].lower() for i in oracle_cursor.description]
                
                # 一次获取1000行数据，避免内存占用过大
                batch_size = 1000
                rows = oracle_cursor.fetchmany(batch_size)
                total_count = len(rows)
                
                if total_count == 0:
                    logger.info("没有查询到数据")
                    self.sync_finished.emit({
                        'success': True,
                        'total': 0,
                        'success': 0,
                        'fail': 0,
                        'time': 0,
                        'errors': []
                    })
                    return
                
                # 将数据转换为DataFrame并发送到UI
                df = pd.DataFrame(rows, columns=columns)
                self.data_fetched.emit(df)
                
                # 准备MySQL插入语句
                placeholders = ', '.join(['%s'] * len(columns))
                table_name = "flt_all_data_sync"
                insert_sql = f"INSERT INTO {table_name} ({', '.join(columns)}) VALUES ({placeholders})"
                
                mysql_cursor = None
                try:
                    mysql_cursor = self.mysql_conn.cursor()
                    
                    # 批量插入数据
                    for i, row in enumerate(rows):
                        if not self.is_running:
                            break
                            
                        try:
                            # 处理空值和日期类型
                            processed_row = []
                            for value in row:
                                if isinstance(value, cx_Oracle.Date):
                                    processed_row.append(value.date())
                                else:
                                    processed_row.append(value if value is not None else None)
                                    
                            mysql_cursor.execute(insert_sql, processed_row)
                            success_count += 1
                        except Exception as e:
                            fail_count += 1
                            error_msg = f"插入失败 (行 {i+1}): {str(e)}"
                            error_messages.append(error_msg)
                            logger.error(error_msg)
                        
                        # 更新进度
                        progress = int(((i + 1) / total_count) * 100)
                        self.progress_updated.emit(progress)
                
                except Exception as e:
                    error_msg = f"MySQL操作错误: {str(e)}"
                    logger.error(error_msg, exc_info=True)
                    error_messages.append(error_msg)
                finally:
                    if mysql_cursor:
                        try:
                            mysql_cursor.close()
                        except Exception as e:
                            logger.warning(f"关闭MySQL游标失败: {str(e)}")
                
                if self.is_running:
                    self.mysql_conn.commit()
                    logger.info("数据提交成功")
            
            except Exception as e:
                error_msg = f"Oracle查询错误: {str(e)}"
                logger.error(error_msg, exc_info=True)
                error_messages.append(error_msg)
            finally:
                if oracle_cursor:
                    try:
                        oracle_cursor.close()
                    except Exception as e:
                        logger.warning(f"关闭Oracle游标失败: {str(e)}")
            
            end_time = time.time()
            elapsed_time = round(end_time - start_time, 2)
            
            logger.info(f"同步完成 - 总记录: {total_count}, 成功: {success_count}, 失败: {fail_count}, 耗时: {elapsed_time}秒")
            
            self.sync_finished.emit({
                'success': True,
                'total': total_count,
                'success': success_count,
                'fail': fail_count,
                'time': elapsed_time,
                'errors': error_messages
            })
            
        except Exception as e:
            error_msg = f"同步过程出错: {str(e)}"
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
    
    def stop(self):
        self.is_running = False
        # 等待线程结束，最多等待5秒
        if not self.wait(5000):
            logger.warning("同步线程未能正常终止，强制结束")

class DataSyncTool(QMainWindow):
    """数据同步工具主窗口"""
    def __init__(self):
        super().__init__()
        self.oracle_conn = None
        self.mysql_conn = None
        self.sync_thread = None
        self.df = None
        # 配置文件路径使用相对路径
        self.config_path = "D:\IdeaProjects\python-language-app\db_sync_oracle_mysql\dbCfg.ini"
        self.init_ui()
        self.load_config()
        
    def init_ui(self):
        """初始化UI界面"""
        self.setWindowTitle("Oracle到MySQL数据同步工具")
        self.setGeometry(100, 100, 1200, 800)
        
        # 创建主部件和布局
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # 创建标签页
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)
        
        # 1. 配置标签页
        self.config_tab = QWidget()
        self.tabs.addTab(self.config_tab, "配置")
        self.init_config_tab()
        
        # 2. 同步标签页
        self.sync_tab = QWidget()
        self.tabs.addTab(self.sync_tab, "数据同步")
        self.init_sync_tab()
        
        # 3. 结果标签页
        self.result_tab = QWidget()
        self.tabs.addTab(self.result_tab, "同步结果")
        self.init_result_tab()
        
        # 状态栏显示连接状态
        self.statusBar().showMessage("未连接到数据库")
        
    def init_config_tab(self):
        """初始化配置标签页"""
        layout = QVBoxLayout(self.config_tab)
        
        # 创建配置分组
        config_group = QGroupBox("数据库配置")
        form_layout = QFormLayout()
        
        # Oracle配置
        self.oracle_host = QLineEdit()
        self.oracle_port = QLineEdit("1521")  # 默认值
        self.oracle_sid = QLineEdit()
        self.oracle_user = QLineEdit()
        self.oracle_password = QLineEdit()
        self.oracle_password.setEchoMode(QLineEdit.Password)
        
        # MySQL配置
        self.mysql_host = QLineEdit()
        self.mysql_port = QLineEdit("3306")  # 默认值
        self.mysql_db = QLineEdit()
        self.mysql_user = QLineEdit()
        self.mysql_password = QLineEdit()
        self.mysql_password.setEchoMode(QLineEdit.Password)
        
        # 添加到表单
        form_layout.addRow("Oracle主机:", self.oracle_host)
        form_layout.addRow("Oracle端口:", self.oracle_port)
        form_layout.addRow("Oracle SID:", self.oracle_sid)
        form_layout.addRow("Oracle用户名:", self.oracle_user)
        form_layout.addRow("Oracle密码:", self.oracle_password)
        
        form_layout.addRow("MySQL主机:", self.mysql_host)
        form_layout.addRow("MySQL端口:", self.mysql_port)
        form_layout.addRow("MySQL数据库:", self.mysql_db)
        form_layout.addRow("MySQL用户名:", self.mysql_user)
        form_layout.addRow("MySQL密码:", self.mysql_password)
        
        config_group.setLayout(form_layout)
        layout.addWidget(config_group)
        
        # 按钮布局
        btn_layout = QHBoxLayout()
        self.test_oracle_btn = QPushButton("测试Oracle连接")
        self.test_mysql_btn = QPushButton("测试MySQL连接")
        self.save_config_btn = QPushButton("保存配置")
        
        self.test_oracle_btn.clicked.connect(self.test_oracle_connection)
        self.test_mysql_btn.clicked.connect(self.test_mysql_connection)
        self.save_config_btn.clicked.connect(self.save_config)
        
        btn_layout.addWidget(self.test_oracle_btn)
        btn_layout.addWidget(self.test_mysql_btn)
        btn_layout.addWidget(self.save_config_btn)
        
        layout.addLayout(btn_layout)
        layout.addStretch()
        
    def init_sync_tab(self):
        """初始化同步标签页"""
        layout = QVBoxLayout(self.sync_tab)
        
        # 查询语句输入
        query_group = QGroupBox("同步查询语句")
        query_layout = QVBoxLayout()
        self.query_edit = QTextEdit()
        self.query_edit.setPlainText("select * from flt_all_data_sync where 1=1")
        query_layout.addWidget(self.query_edit)
        query_group.setLayout(query_layout)
        layout.addWidget(query_group)
        
        # 按钮和进度条
        control_layout = QHBoxLayout()
        self.connect_btn = QPushButton("连接数据库")
        self.start_sync_btn = QPushButton("开始同步")
        self.stop_sync_btn = QPushButton("停止同步")
        self.start_sync_btn.setEnabled(False)
        self.stop_sync_btn.setEnabled(False)
        
        self.connect_btn.clicked.connect(self.connect_databases)
        self.start_sync_btn.clicked.connect(self.start_sync)
        self.stop_sync_btn.clicked.connect(self.stop_sync)
        
        control_layout.addWidget(self.connect_btn)
        control_layout.addWidget(self.start_sync_btn)
        control_layout.addWidget(self.stop_sync_btn)
        layout.addLayout(control_layout)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)
        
        # 状态信息
        self.status_label = QLabel("等待连接数据库...")
        layout.addWidget(self.status_label)
        
        layout.addStretch()
        
    def init_result_tab(self):
        """初始化结果标签页"""
        layout = QVBoxLayout(self.result_tab)
        
        # 统计信息
        stats_group = QGroupBox("同步统计")
        stats_layout = QHBoxLayout()
        
        self.total_label = QLabel("总记录数: --")
        self.success_label = QLabel("成功: --")
        self.fail_label = QLabel("失败: --")
        self.time_label = QLabel("耗时: -- 秒")
        
        stats_layout.addWidget(self.total_label)
        stats_layout.addWidget(self.success_label)
        stats_layout.addWidget(self.fail_label)
        stats_layout.addWidget(self.time_label)
        
        stats_group.setLayout(stats_layout)
        layout.addWidget(stats_group)
        
        # 数据表格
        self.result_table = QTableWidget()
        self.result_table.setAlternatingRowColors(True)
        self.result_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.result_table)
        
    def load_config(self):
        """从配置文件加载配置"""
        config = configparser.ConfigParser()
        try:
            # 使用相对路径读取配置文件
            if config.read(self.config_path):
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
                    
                logger.info("配置文件加载成功")
            else:
                logger.warning("配置文件不存在，使用默认值")
                QMessageBox.information(self, "配置文件", "首次使用，未找到配置文件，将使用默认设置")
                
        except Exception as e:
            logger.warning(f"加载配置文件失败: {str(e)}", exc_info=True)
            QMessageBox.warning(self, "配置加载失败", f"加载配置文件时出错: {str(e)}")
    
    def save_config(self):
        """保存配置到文件"""
        config = configparser.ConfigParser()
        
        # 保存Oracle配置
        config['ORACLE'] = {
            'host': self.oracle_host.text(),
            'port': self.oracle_port.text(),
            'sid': self.oracle_sid.text(),
            'user': self.oracle_user.text(),
            'password': self.oracle_password.text()
        }
        
        # 保存MySQL配置
        config['MYSQL'] = {
            'host': self.mysql_host.text(),
            'port': self.mysql_port.text(),
            'db': self.mysql_db.text(),
            'user': self.mysql_user.text(),
            'password': self.mysql_password.text()
        }
        
        try:
            # 使用相对路径保存配置文件
            with open(self.config_path, 'w') as f:
                config.write(f)
            logger.info("配置已保存")
            QMessageBox.information(self, "保存成功", "数据库配置已成功保存")
        except Exception as e:
            logger.error(f"保存配置失败: {str(e)}", exc_info=True)
            QMessageBox.critical(self, "保存失败", f"保存配置文件时出错: {str(e)}")
    
    def test_oracle_connection(self):
        """测试Oracle连接"""
        try:
            # 验证输入
            if not all([self.oracle_host.text(), self.oracle_port.text(), 
                       self.oracle_sid.text(), self.oracle_user.text()]):
                QMessageBox.warning(self, "输入不完整", "请填写完整的Oracle连接信息")
                return
                
            # 验证端口格式
            try:
                port = int(self.oracle_port.text())
            except ValueError:
                QMessageBox.warning(self, "端口错误", "Oracle端口必须是数字")
                return
                
            dsn = cx_Oracle.makedsn(
                self.oracle_host.text(),
                port,
                sid=self.oracle_sid.text()
            )
            conn = None
            try:
                conn = cx_Oracle.connect(
                    user=self.oracle_user.text(),
                    password=self.oracle_password.text(),
                    dsn=dsn,
                    encoding="UTF-8"
                )
                logger.info("Oracle连接测试成功")
                QMessageBox.information(self, "测试成功", "Oracle数据库连接成功")
            finally:
                if conn:
                    try:
                        conn.close()
                    except Exception as e:
                        logger.warning(f"关闭Oracle测试连接失败: {str(e)}")
                        
        except Exception as e:
            logger.error(f"Oracle连接测试失败: {str(e)}", exc_info=True)
            QMessageBox.critical(self, "连接失败", f"Oracle数据库连接失败: {str(e)}")
    
    def test_mysql_connection(self):
        """测试MySQL连接"""
        try:
            # 验证输入
            if not all([self.mysql_host.text(), self.mysql_port.text(), 
                       self.mysql_db.text(), self.mysql_user.text()]):
                QMessageBox.warning(self, "输入不完整", "请填写完整的MySQL连接信息")
                return
                
            # 确保端口是整数
            try:
                port = int(self.mysql_port.text())
            except ValueError:
                QMessageBox.warning(self, "端口错误", "MySQL端口必须是数字")
                return
                
            conn = None
            try:
                conn = mysql.connector.connect(
                    host=self.mysql_host.text(),
                    port=port,
                    database=self.mysql_db.text(),
                    user=self.mysql_user.text(),
                    password=self.mysql_password.text(),
                    charset='utf8mb4',
                    use_unicode=True,
                    connection_timeout=10  # 设置连接超时
                )
                
                if conn.is_connected():
                    logger.info("MySQL连接测试成功")
                    QMessageBox.information(self, "测试成功", "MySQL数据库连接成功")
            finally:
                if conn and conn.is_connected():
                    try:
                        conn.close()
                    except Exception as e:
                        logger.warning(f"关闭MySQL测试连接失败: {str(e)}")
                        
        except Error as e:
            logger.error(f"MySQL连接测试失败: {str(e)}", exc_info=True)
            # 提供更详细的错误信息
            error_msg = f"MySQL数据库连接失败: {str(e)}\n\n"
            error_msg += "可能的原因:\n"
            error_msg += "- 主机名或端口不正确\n"
            error_msg += "- 数据库不存在\n"
            error_msg += "- 用户名或密码错误\n"
            error_msg += "- MySQL服务未运行\n"
            error_msg += "- 防火墙阻止了连接"
            QMessageBox.critical(self, "连接失败", error_msg)
        except Exception as e:
            logger.error(f"MySQL连接测试失败: {str(e)}", exc_info=True)
            QMessageBox.critical(self, "连接失败", f"发生意外错误: {str(e)}")
    
    def connect_databases(self):
        """连接到Oracle和MySQL数据库"""
        try:
            # 重置连接状态
            self.statusBar().showMessage("正在连接数据库...")
            self.status_label.setText("正在连接数据库...")
            
            # 关闭现有连接
            self.close_connections()
            
            # 连接Oracle
            oracle_conn = None
            mysql_conn = None
            
            # 验证Oracle输入
            if not all([self.oracle_host.text(), self.oracle_port.text(), 
                       self.oracle_sid.text(), self.oracle_user.text()]):
                raise ValueError("请填写完整的Oracle连接信息")
                
            # 验证Oracle端口
            try:
                oracle_port = int(self.oracle_port.text())
            except ValueError:
                raise ValueError("Oracle端口必须是数字")
                
            # 连接Oracle
            dsn = cx_Oracle.makedsn(
                self.oracle_host.text(),
                oracle_port,
                sid=self.oracle_sid.text()
            )
            oracle_conn = cx_Oracle.connect(
                user=self.oracle_user.text(),
                password=self.oracle_password.text(),
                dsn=dsn,
                encoding="UTF-8"
            )
            
            # 验证MySQL输入
            if not all([self.mysql_host.text(), self.mysql_port.text(), 
                       self.mysql_db.text(), self.mysql_user.text()]):
                raise ValueError("请填写完整的MySQL连接信息")
                
            # 验证MySQL端口
            try:
                mysql_port = int(self.mysql_port.text())
            except ValueError:
                raise ValueError("MySQL端口必须是数字")
                
            # 连接MySQL
            mysql_conn = mysql.connector.connect(
                host=self.mysql_host.text(),
                port=mysql_port,
                database=self.mysql_db.text(),
                user=self.mysql_user.text(),
                password=self.mysql_password.text(),
                charset='utf8mb4',
                use_unicode=True,
                connection_timeout=10
            )
            
            # 连接成功，保存连接
            self.oracle_conn = oracle_conn
            self.mysql_conn = mysql_conn
            
            logger.info("成功连接到Oracle和MySQL数据库")
            self.statusBar().showMessage("已连接到数据库")
            self.status_label.setText("已成功连接到数据库，可以开始同步")
            self.start_sync_btn.setEnabled(True)
            self.connect_btn.setText("重新连接")
            QMessageBox.information(self, "连接成功", "已成功连接到Oracle和MySQL数据库")
            
        except Exception as e:
            # 确保异常情况下关闭已创建的连接
            if 'oracle_conn' in locals() and oracle_conn:
                try:
                    oracle_conn.close()
                except:
                    pass
            if 'mysql_conn' in locals() and mysql_conn:
                try:
                    mysql_conn.close()
                except:
                    pass
                    
            logger.error(f"数据库连接失败: {str(e)}", exc_info=True)
            self.statusBar().showMessage("数据库连接失败")
            self.status_label.setText(f"连接失败: {str(e)}")
            self.start_sync_btn.setEnabled(False)
            QMessageBox.critical(self, "连接失败", f"数据库连接失败: {str(e)}")
    
    def start_sync(self):
        """开始数据同步"""
        try:
            if not self.oracle_conn or not self.mysql_conn:
                QMessageBox.warning(self, "连接未建立", "请先连接到数据库")
                return
                
            # 检查连接状态
            try:
                self.oracle_conn.ping()
                if not self.mysql_conn.is_connected():
                    raise Exception("MySQL连接已断开")
            except Exception as e:
                QMessageBox.warning(self, "连接异常", f"数据库连接异常: {str(e)}\n请重新连接")
                self.start_sync_btn.setEnabled(False)
                return
                
            query = self.query_edit.toPlainText().strip()
            if not query:
                QMessageBox.warning(self, "查询为空", "请输入查询语句")
                return
                
            # 重置进度条和状态
            self.progress_bar.setValue(0)
            self.status_label.setText("正在同步数据...")
            self.start_sync_btn.setEnabled(False)
            self.stop_sync_btn.setEnabled(True)
            self.connect_btn.setEnabled(False)
            
            # 创建并启动同步线程
            self.sync_thread = SyncThread(self.oracle_conn, self.mysql_conn, query)
            self.sync_thread.progress_updated.connect(self.update_progress)
            self.sync_thread.sync_finished.connect(self.handle_sync_finished)
            self.sync_thread.data_fetched.connect(self.display_data)
            self.sync_thread.error_occurred.connect(self.handle_thread_error)
            self.sync_thread.start()
            
        except Exception as e:
            logger.error(f"启动同步失败: {str(e)}", exc_info=True)
            self.status_label.setText(f"启动同步失败: {str(e)}")
            self.start_sync_btn.setEnabled(True)
            self.stop_sync_btn.setEnabled(False)
            self.connect_btn.setEnabled(True)
            QMessageBox.critical(self, "启动失败", f"启动同步时出错: {str(e)}")
    
    def stop_sync(self):
        """停止数据同步"""
        if self.sync_thread and self.sync_thread.isRunning():
            self.status_label.setText("正在停止同步...")
            self.sync_thread.stop()
            self.stop_sync_btn.setEnabled(False)
            logger.info("用户请求停止同步")
    
    def update_progress(self, value):
        """更新进度条"""
        self.progress_bar.setValue(value)
        self.status_label.setText(f"正在同步数据... {value}%")
    
    def display_data(self, df):
        """在表格中显示数据"""
        try:
            self.df = df
            # 限制显示的行数，避免UI卡顿
            display_df = df.head(1000)
            
            self.result_table.setRowCount(display_df.shape[0])
            self.result_table.setColumnCount(display_df.shape[1])
            self.result_table.setHorizontalHeaderLabels(display_df.columns)
            
            for row in range(display_df.shape[0]):
                for col in range(display_df.shape[1]):
                    value = display_df.iloc[row, col]
                    item = QTableWidgetItem(str(value) if value is not None else "")
                    item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                    self.result_table.setItem(row, col, item)
            
            # 调整列宽
            self.result_table.resizeColumnsToContents()
        except Exception as e:
            logger.error(f"显示数据失败: {str(e)}", exc_info=True)
            QMessageBox.warning(self, "显示错误", f"显示同步数据时出错: {str(e)}")
    
    def handle_sync_finished(self, result):
        """处理同步完成事件"""
        try:
            self.start_sync_btn.setEnabled(True)
            self.stop_sync_btn.setEnabled(False)
            self.connect_btn.setEnabled(True)
            
            if result['success']:
                self.status_label.setText(f"同步完成 - 总记录: {result['total']}, 成功: {result['success']}, 失败: {result['fail']}, 耗时: {result['time']}秒")
                self.statusBar().showMessage(f"同步完成 - 成功: {result['success']}, 失败: {result['fail']}")
                
                # 更新统计信息
                self.total_label.setText(f"总记录数: {result['total']}")
                self.success_label.setText(f"成功: {result['success']}")
                self.fail_label.setText(f"失败: {result['fail']}")
                self.time_label.setText(f"耗时: {result['time']} 秒")
                
                # 如果有失败记录，显示错误信息
                if result['fail'] > 0:
                    QMessageBox.warning(self, "同步完成但有错误", 
                                       f"同步完成，但有 {result['fail']} 条记录失败。详情请查看日志。")
                else:
                    QMessageBox.information(self, "同步成功", 
                                          f"数据同步成功！共处理 {result['total']} 条记录，耗时 {result['time']} 秒。")
                    
                # 切换到结果标签页
                self.tabs.setCurrentIndex(2)
            else:
                self.status_label.setText(f"同步失败: {result['error']}")
                self.statusBar().showMessage("同步失败")
                QMessageBox.critical(self, "同步失败", result['error'])
            
            self.progress_bar.setValue(100)
        except Exception as e:
            logger.error(f"处理同步结果失败: {str(e)}", exc_info=True)
            QMessageBox.critical(self, "处理结果错误", f"处理同步结果时出错: {str(e)}")
    
    def handle_thread_error(self, error_msg):
        """处理线程中发生的错误"""
        logger.error(f"同步线程错误: {error_msg}")
        self.status_label.setText(f"同步错误: {error_msg}")
        self.statusBar().showMessage("同步错误")
        QMessageBox.critical(self, "同步线程错误", error_msg)
        self.start_sync_btn.setEnabled(True)
        self.stop_sync_btn.setEnabled(False)
        self.connect_btn.setEnabled(True)
    
    def close_connections(self):
        """关闭数据库连接"""
        try:
            if self.oracle_conn:
                try:
                    self.oracle_conn.close()
                    logger.info("Oracle连接已关闭")
                except Exception as e:
                    logger.warning(f"关闭Oracle连接失败: {str(e)}")
                self.oracle_conn = None
                
            if self.mysql_conn:
                try:
                    if self.mysql_conn.is_connected():
                        self.mysql_conn.close()
                        logger.info("MySQL连接已关闭")
                except Exception as e:
                    logger.warning(f"关闭MySQL连接失败: {str(e)}")
                self.mysql_conn = None
        except Exception as e:
            logger.error(f"关闭数据库连接时出错: {str(e)}", exc_info=True)
    
    def closeEvent(self, event):
        """关闭窗口时确保资源释放"""
        try:
            # 停止同步线程
            if self.sync_thread and self.sync_thread.isRunning():
                self.sync_thread.stop()
            
            # 关闭数据库连接
            self.close_connections()
            
            logger.info("应用程序已正常关闭")
            event.accept()
        except Exception as e:
            logger.error(f"关闭应用程序时出错: {str(e)}", exc_info=True)
            event.accept()

if __name__ == "__main__":
    try:
        # 确保中文显示正常
        font = QFont("SimHei")
        
        app = QApplication(sys.argv)
        app.setFont(font)
        
        # 捕获应用程序级别的异常
        def handle_exception(exc_type, exc_value, exc_traceback):
            if issubclass(exc_type, KeyboardInterrupt):
                app.quit()
                return
            
            logger.critical("未捕获的异常", exc_info=(exc_type, exc_value, exc_traceback))
            QMessageBox.critical(None, "致命错误", f"程序发生未预期错误:\n{str(exc_value)}")
            app.quit()
        
        sys.excepthook = handle_exception
        
        window = DataSyncTool()
        window.show()
        
        sys.exit(app.exec_())
    except Exception as e:
        logging.critical(f"程序启动失败: {str(e)}", exc_info=True)
        print(f"程序启动失败: {str(e)}")
        sys.exit(1)
