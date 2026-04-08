import sys
import os
import re
import pandas as pd
import logging
import configparser
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTableWidget, QTableWidgetItem, 
                            QPushButton, QVBoxLayout, QHBoxLayout, QFileDialog, 
                            QWidget, QCheckBox, QHeaderView, QLabel,
                            QMessageBox, QScrollBar, QLineEdit, QDialog, QMenuBar,
                            QAction, QTabWidget, QTableView)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QAbstractTableModel, QSortFilterProxyModel
from PyQt5.QtGui import QFont, QBrush, QColor

# 配置日志记录
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("excel_processor.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class LoadExcelThread(QThread):
    """Excel加载线程，用于在后台加载数据，避免UI卡顿"""
    progress_update = pyqtSignal(int, str)
    data_loaded = pyqtSignal(pd.DataFrame)
    
    def __init__(self, file_path):
        super().__init__()
        self.file_path = file_path
        
    def run(self):
        try:
            # 读取Excel文件
            df = pd.read_excel(self.file_path)
            logger.info(f"成功加载Excel文件: {self.file_path}")
            self.progress_update.emit(len(df), "导入完成")
            self.data_loaded.emit(df)
        except Exception as e:
            logger.error(f"加载Excel文件失败: {str(e)}")
            self.progress_update.emit(0, f"导入失败: {str(e)}")
            self.data_loaded.emit(None)

class PandasModel(QAbstractTableModel):
    """用于在QTableView中显示pandas DataFrame的模型"""
    def __init__(self, data):
        super().__init__()
        self._data = data

    def rowCount(self, parent=None):
        return len(self._data)

    def columnCount(self, parent=None):
        return len(self._data.columns)

    def data(self, index, role=Qt.DisplayRole):
        if role == Qt.DisplayRole:
            return str(self._data.iloc[index.row(), index.column()])
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return str(self._data.columns[section])
        if orientation == Qt.Vertical and role == Qt.DisplayRole:
            return str(self._data.index[section])
        return None

class CheckableTableWidget(QTableWidget):
    """自定义表格控件，支持首列复选框和排序功能"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.checkboxes = []  # 存储所有复选框
        self.check_all_state = False  # 全选状态
        self.current_selected_row = -1  # 当前选中的行索引
        self.flno_column_index = -1  # FLNO列的索引
        
    def populate_data(self, df):
        """填充数据到表格"""
        self.clear()
        self.checkboxes = []
        self.current_selected_row = -1
        
        # 记录FLNO列的索引
        self.flno_column_index = df.columns.get_loc('FLNO') if 'FLNO' in df.columns else -1
        
        # 设置列数和表头
        self.setColumnCount(len(df.columns) + 1)  # +1 为首列复选框
        headers = ['选择'] + list(df.columns)
        self.setHorizontalHeaderLabels(headers)
        
        # 设置行数
        self.setRowCount(len(df))
        
        # 填充数据
        for row in range(len(df)):
            # 添加复选框
            checkbox = QCheckBox()
            self.setCellWidget(row, 0, checkbox)
            self.checkboxes.append(checkbox)
            
            # 添加数据
            for col in range(len(df.columns)):
                item = QTableWidgetItem(str(df.iloc[row, col]))
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)  # 设置为不可编辑
                self.setItem(row, col + 1, item)
        
        # 调整列宽
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.horizontalHeader().setStretchLastSection(True)
        
        logger.info(f"成功填充数据到表格，共 {len(df)} 行，{len(df.columns)} 列")
        
    def select_all(self, checked):
        """全选/取消全选"""
        for checkbox in self.checkboxes:
            checkbox.setChecked(checked)
        self.check_all_state = checked
        logger.info(f"{'全选' if checked else '取消全选'}表格数据")
        
    def toggle_selection(self):
        """切换选择状态"""
        for checkbox in self.checkboxes:
            checkbox.setChecked(not checkbox.isChecked())
        self.check_all_state = all(checkbox.isChecked() for checkbox in self.checkboxes)
        logger.info("切换表格选择状态")
        
    def get_selected_rows(self):
        """获取选中的行索引"""
        return [i for i, checkbox in enumerate(self.checkboxes) if checkbox.isChecked()]
    
    def add_expression_column(self, df):
        """添加表达式列"""
        if 'FLNO' in df.columns and 'CFNO' in df.columns:
            # 生成表达式
            df['表达式'] = df['FLNO'].astype(str).str.strip() + '.* ' + df['CFNO'].astype(str).str.strip()
            
            # 更新表格
            self.setColumnCount(len(df.columns) + 1)  # +1 为首列复选框
            headers = ['选择'] + list(df.columns)
            self.setHorizontalHeaderLabels(headers)
            
            # 更新数据
            for row in range(len(df)):
                item = QTableWidgetItem(str(df.iloc[row, -1]))  # 最后一列是表达式
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)  # 设置为不可编辑
                self.setItem(row, len(df.columns), item)
                
            logger.info("成功添加表达式列")
            return True
        else:
            logger.error("添加表达式列失败：找不到FLNO或CFNO列")
            return False

class SitaInfoDialog(QDialog):
    """SITA信息弹窗"""
    def __init__(self, parent=None, sita_data=None, awcd=None, flno=None):
        super().__init__(parent)
        self.setWindowTitle(f"SITA信息 - AWCD: {awcd}, FLNO: {flno}")
        self.setMinimumSize(800, 600)
        
        # 设置布局
        layout = QVBoxLayout(self)
        
        # 筛选匹配的数据
        if sita_data is not None and awcd is not None and flno is not None:
            try:
                # 统一数据类型并去除前后空格
                awcd = str(awcd).strip()
                flno = str(flno).strip()
                
                # 转换SITA数据中的AWCD和FLNO为字符串并去除空格
                sita_data['AWCD'] = sita_data['AWCD'].astype(str).str.strip()
                sita_data['FLNO'] = sita_data['FLNO'].astype(str).str.strip()
                
                # 筛选条件（使用case-insensitive匹配）
                mask = (sita_data['AWCD'] == awcd) & (sita_data['FLNO'] == flno)
                filtered_data = sita_data[mask]
                
                if not filtered_data.empty:
                    # 创建表格视图
                    table_view = QTableView()
                    model = PandasModel(filtered_data)
                    table_view.setModel(model)
                    
                    # 调整列宽
                    table_view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
                    table_view.horizontalHeader().setStretchLastSection(True)
                    
                    # 添加到布局
                    layout.addWidget(QLabel(f"找到 {len(filtered_data)} 条匹配的SITA记录:"))
                    layout.addWidget(table_view)
                    
                    # 添加ADNO信息
                    adno_values = filtered_data['ADNO'].astype(str).unique()
                    adno_label = QLabel(f"ADNO值: {', '.join(adno_values) if adno_values.size > 0 else '无'}")
                    adno_label.setStyleSheet("font-weight: bold;")
                    layout.addWidget(adno_label)
                else:
                    layout.addWidget(QLabel("未找到匹配的SITA记录"))
            except Exception as e:
                layout.addWidget(QLabel(f"查询SITA记录时出错: {str(e)}"))
                logger.error(f"SITA查询错误: {str(e)}")
        else:
            layout.addWidget(QLabel("未加载SITA数据或缺少匹配条件"))
        
        # 添加关闭按钮
        close_button = QPushButton("关闭")
        close_button.clicked.connect(self.accept)
        layout.addWidget(close_button)

class ExcelProcessorApp(QMainWindow):
    """Excel表格处理工具主应用"""
    def __init__(self):
        super().__init__()
        self.df = None
        self.message_file_path = ""
        self.messages = []
        self.sita_data = None
        self.config = configparser.ConfigParser()
        self.last_excel_path = ""
        self.last_sita_path = ""
        self.init_ui()
        self.load_config()
        
    def init_ui(self):
        """初始化UI界面"""
        self.setWindowTitle('Excel表格处理工具')
        self.setGeometry(100, 100, 1000, 600)
        
        # 创建菜单栏
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu('文件')
        
        # 加载Excel文件
        load_excel_action = QAction('加载Excel文件', self)
        load_excel_action.triggered.connect(self.load_excel)
        file_menu.addAction(load_excel_action)
        
        # 加载SITA数据
        load_sita_action = QAction('加载SITA数据', self)
        load_sita_action.triggered.connect(self.load_sita_data)
        file_menu.addAction(load_sita_action)
        
        # 退出
        exit_action = QAction('退出', self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 导出菜单
        export_menu = menubar.addMenu('导出')
        
        # 导出表达式
        export_expr_action = QAction('导出表达式', self)
        export_expr_action.triggered.connect(self.export_expression)
        export_menu.addAction(export_expr_action)
        
        # 导出报文
        export_message_action = QAction('导出报文', self)
        export_message_action.triggered.connect(self.export_message)
        export_menu.addAction(export_message_action)
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QVBoxLayout(central_widget)
        
        # 创建按钮布局
        button_layout = QHBoxLayout()
        
        # 加载按钮
        self.load_button = QPushButton('加载Excel文件')
        self.load_button.clicked.connect(self.load_excel)
        button_layout.addWidget(self.load_button)
        
        # 全选按钮
        self.select_all_button = QPushButton('全选')
        self.select_all_button.clicked.connect(self.select_all)
        button_layout.addWidget(self.select_all_button)
        
        # 反选按钮
        self.invert_select_button = QPushButton('反选')
        self.invert_select_button.clicked.connect(self.invert_selection)
        button_layout.addWidget(self.invert_select_button)
        
        # 导出表达式按钮
        self.export_expr_button = QPushButton('导出表达式')
        self.export_expr_button.clicked.connect(self.export_expression)
        self.export_expr_button.setEnabled(False)
        button_layout.addWidget(self.export_expr_button)
        
        # 打开报文按钮
        self.open_message_button = QPushButton('打开报文')
        self.open_message_button.clicked.connect(self.open_message_file)
        button_layout.addWidget(self.open_message_button)
        
        # 导出报文按钮
        self.export_message_button = QPushButton('导出报文')
        self.export_message_button.clicked.connect(self.export_message)
        self.export_message_button.setEnabled(False)
        button_layout.addWidget(self.export_message_button)
        
        # 添加按钮布局到主布局
        main_layout.addLayout(button_layout)
        
        # 报文文件路径显示
        path_layout = QHBoxLayout()
        self.message_path_label = QLabel('报文文件:')
        self.message_path_edit = QLineEdit()
        self.message_path_edit.setReadOnly(True)
        path_layout.addWidget(self.message_path_label)
        path_layout.addWidget(self.message_path_edit)
        main_layout.addLayout(path_layout)
        
        # SITA数据状态显示
        self.sita_status_label = QLabel('SITA数据: 未加载')
        self.sita_status_label.setAlignment(Qt.AlignCenter)
        self.sita_status_label.setStyleSheet("color: #888;")
        main_layout.addWidget(self.sita_status_label)
        
        # 导入统计显示
        self.import_stats_label = QLabel('导入: 0/0')
        self.import_stats_label.setAlignment(Qt.AlignCenter)
        self.import_stats_label.setStyleSheet("font-weight: bold; color: #333;")
        main_layout.addWidget(self.import_stats_label)
        
        # 创建表格
        self.table = CheckableTableWidget()
        self.table.itemClicked.connect(self.on_table_item_clicked)
        
        # 启用排序功能
        self.table.setSortingEnabled(True)
        
        main_layout.addWidget(self.table)
        
        # 状态栏
        self.statusBar().showMessage('就绪')
        
        logger.info("应用初始化完成")
        
    def load_config(self):
        """加载配置文件"""
        config_file = "app_config.ini"
        if os.path.exists(config_file):
            try:
                self.config.read(config_file)
                if 'Paths' in self.config:
                    self.last_excel_path = self.config['Paths'].get('last_excel_path', '')
                    self.last_sita_path = self.config['Paths'].get('last_sita_path', '')
                logger.info("配置文件加载成功")
            except Exception as e:
                logger.error(f"加载配置文件失败: {str(e)}")
    
    def save_config(self):
        """保存配置文件"""
        config_file = "app_config.ini"
        if not self.config.has_section('Paths'):
            self.config.add_section('Paths')
        self.config['Paths']['last_excel_path'] = self.last_excel_path
        self.config['Paths']['last_sita_path'] = self.last_sita_path
        
        try:
            with open(config_file, 'w') as f:
                self.config.write(f)
            logger.info("配置文件保存成功")
        except Exception as e:
            logger.error(f"保存配置文件失败: {str(e)}")
    
    def load_excel(self):
        """加载Excel文件"""
        # 使用上次打开的路径作为默认路径
        dir_path = os.path.dirname(self.last_excel_path) if self.last_excel_path else ""
        file_path, _ = QFileDialog.getOpenFileName(
            self, '选择Excel文件', dir_path, 'Excel Files (*.xlsx *.xls)'
        )
        
        if file_path:
            self.last_excel_path = file_path
            self.save_config()  # 保存当前路径
            
            self.statusBar().showMessage(f'正在加载: {os.path.basename(file_path)}')
            self.import_stats_label.setText('导入中...')
            self.load_button.setEnabled(False)
            self.export_expr_button.setEnabled(False)
            self.export_message_button.setEnabled(False)
            
            # 创建并启动加载线程
            self.load_thread = LoadExcelThread(file_path)
            self.load_thread.progress_update.connect(self.update_progress)
            self.load_thread.data_loaded.connect(self.on_data_loaded)
            self.load_thread.start()
            
            logger.info(f"开始加载Excel文件: {file_path}")
            
    def load_sita_data(self):
        """加载SITA数据"""
        # 使用上次打开的路径作为默认路径
        dir_path = os.path.dirname(self.last_sita_path) if self.last_sita_path else ""
        file_path, _ = QFileDialog.getOpenFileName(
            self, '选择SITA数据文件', dir_path, 'Excel Files (*.xlsx *.xls)'
        )
        
        if file_path:
            self.last_sita_path = file_path
            self.save_config()  # 保存当前路径
            
            self.statusBar().showMessage(f'正在加载SITA数据: {os.path.basename(file_path)}')
            
            try:
                # 读取SITA数据
                self.sita_data = pd.read_excel(file_path)
                
                # 验证必要的列
                required_columns = ['AWCD', 'FLNO', 'ADNO']
                missing_columns = [col for col in required_columns if col not in self.sita_data.columns]
                
                if missing_columns:
                    QMessageBox.warning(self, "警告", f"SITA数据缺少必要的列: {', '.join(missing_columns)}")
                    self.sita_data = None
                    self.sita_status_label.setText('SITA数据: 加载失败')
                    return
                
                # 提前处理数据：转换为字符串并去除空格
                self.sita_data['AWCD'] = self.sita_data['AWCD'].astype(str).str.strip()
                self.sita_data['FLNO'] = self.sita_data['FLNO'].astype(str).str.strip()
                
                # 更新状态
                self.sita_status_label.setText(f'SITA数据: 已加载 {len(self.sita_data)} 条记录')
                self.statusBar().showMessage(f'成功加载SITA数据: {len(self.sita_data)} 条记录')
                logger.info(f"成功加载SITA数据: {file_path}, 共 {len(self.sita_data)} 条记录")
                
            except Exception as e:
                QMessageBox.critical(self, "错误", f"加载SITA数据失败: {str(e)}")
                logger.error(f"加载SITA数据失败: {str(e)}")
                self.sita_data = None
                self.sita_status_label.setText('SITA数据: 加载失败')
    
    def update_progress(self, count, message):
        """更新导入统计"""
        if count > 0:
            self.import_stats_label.setText(f'导入: {count}/{count} - {message}')
        else:
            self.import_stats_label.setText(f'导入失败: {message}')
        
    def on_data_loaded(self, df):
        """数据加载完成回调"""
        self.load_button.setEnabled(True)
        
        if df is not None:
            self.df = df
            
            # 自动添加表达式列
            if 'FLNO' in df.columns and 'CFNO' in df.columns:
                # 提前处理数据：转换为字符串并去除空格
                df['FLNO'] = df['FLNO'].astype(str).str.strip()
                df['CFNO'] = df['CFNO'].astype(str).str.strip()
                df['表达式'] = df['FLNO'] + '.* ' + df['CFNO']
                self.table.populate_data(df)
                self.export_expr_button.setEnabled(True)
                self.statusBar().showMessage(f'加载完成: {len(df)} 行数据，已自动添加表达式列')
                logger.info("数据加载完成并自动添加了表达式列")
            else:
                self.table.populate_data(df)
                QMessageBox.warning(self, "警告", "Excel文件中没有找到FLNO和CFNO列，无法添加表达式")
                logger.warning("Excel文件中没有找到FLNO和CFNO列")
                self.statusBar().showMessage(f'加载完成: {len(df)} 行数据')
                
            self.import_stats_label.setText(f'导入: {len(df)}/{len(df)} - 完成')
        else:
            self.import_stats_label.setText('导入: 0/0 - 失败')
            self.statusBar().showMessage('加载失败，请查看日志')
            
    def select_all(self):
        """全选或取消全选"""
        checked = not self.table.check_all_state
        self.table.select_all(checked)
        self.select_all_button.setText('取消全选' if checked else '全选')
        
    def invert_selection(self):
        """反选"""
        self.table.toggle_selection()
        checked = self.table.check_all_state
        self.select_all_button.setText('取消全选' if checked else '全选')
    
    def export_expression(self):
        """导出表达式列"""
        if self.df is None or '表达式' not in self.df.columns:
            QMessageBox.warning(self, "警告", "没有可导出的表达式数据")
            return
            
        # 获取选中的行
        selected_rows = self.table.get_selected_rows()
        
        if not selected_rows:
            QMessageBox.warning(self, "警告", "请先选择要导出的行")
            return
            
        # 保存文件对话框
        file_path, _ = QFileDialog.getSaveFileName(
            self, '导出表达式', '', '文本文件 (*.txt);;所有文件 (*)'
        )
        
        if file_path:
            try:
                # 提取选中行的表达式
                expressions = [self.df.iloc[row, self.df.columns.get_loc('表达式')] for row in selected_rows]
                
                # 写入文件
                with open(file_path, 'w', encoding='utf-8') as f:
                    for expr in expressions:
                        f.write(str(expr) + '\n')
                
                self.statusBar().showMessage(f'成功导出 {len(expressions)} 条表达式')
                logger.info(f"成功导出表达式到: {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导出失败: {str(e)}")
                logger.error(f"导出表达式失败: {str(e)}")
    
    def open_message_file(self):
        """打开报文文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, '选择报文文件', '', '文本文件 (*.txt);;所有文件 (*)'
        )
        
        if file_path:
            self.message_file_path = file_path
            self.message_path_edit.setText(file_path)
            
            try:
                # 读取报文文件
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # 按分隔符分割报文
                self.messages = re.split(r'-{80,}', content)
                self.messages = [msg.strip() for msg in self.messages if msg.strip()]
                
                self.statusBar().showMessage(f'成功加载报文文件: {len(self.messages)} 条报文')
                logger.info(f"成功加载报文文件: {file_path}, 共 {len(self.messages)} 条报文")
                
                # 启用导出报文按钮
                self.export_message_button.setEnabled(True)
                
            except Exception as e:
                QMessageBox.critical(self, "错误", f"读取报文文件失败: {str(e)}")
                logger.error(f"读取报文文件失败: {str(e)}")
                self.message_file_path = ""
                self.message_path_edit.clear()
    
    def export_message(self):
        """导出选中的报文"""
        if not self.messages:
            QMessageBox.warning(self, "警告", "没有加载报文文件")
            return
            
        # 获取选中的行
        selected_rows = self.table.get_selected_rows()
        
        if not selected_rows:
            QMessageBox.warning(self, "警告", "请先选择要导出的行")
            return
            
        # 提取选中行的表达式
        expressions = [self.df.iloc[row, self.df.columns.get_loc('表达式')] for row in selected_rows]
        
        # 创建默认文件名
        default_name = f"报文导出_{len(expressions)}条_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.txt"
        
        # 保存文件对话框
        file_path, _ = QFileDialog.getSaveFileName(
            self, '导出报文', default_name, '文本文件 (*.txt);;所有文件 (*)'
        )
        
        if file_path:
            try:
                # 查找并导出匹配的报文
                matched_messages = []
                for expr in expressions:
                    # 转义表达式中的特殊字符
                    pattern = re.escape(expr)
                    pattern = pattern.replace(r'\.\*', '.*')  # 恢复通配符
                    
                    for msg in self.messages:
                        if re.search(pattern, msg):
                            matched_messages.append(msg)
                            break  # 每条表达式只匹配一条报文
                
                # 写入文件
                with open(file_path, 'w', encoding='utf-8') as f:
                    for i, msg in enumerate(matched_messages):
                        if i > 0:
                            f.write('-' * 80 + '\n\n')
                        f.write(msg + '\n\n')
                
                self.statusBar().showMessage(f'成功导出 {len(matched_messages)} 条匹配的报文')
                logger.info(f"成功导出报文到: {file_path}, 共 {len(matched_messages)} 条")
                
                # 显示成功提示
                QMessageBox.information(self, "成功", f"已成功导出 {len(matched_messages)} 条匹配的报文到:\n{file_path}")
                
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导出报文失败: {str(e)}")
                logger.error(f"导出报文失败: {str(e)}")
    
    def on_table_item_clicked(self, item):
        """表格项点击事件处理"""
        # 检查是否是FLNO列被点击
        if self.df is not None and self.sita_data is not None:
            column_index = item.column() - 1  # 减去复选框列
            
            # 获取列名
            if 0 <= column_index < len(self.df.columns):
                column_name = self.df.columns[column_index]
                
                # 如果点击的是FLNO列
                if column_name == 'FLNO':
                    row_index = item.row()
                    
                    # 恢复之前选中行的默认颜色
                    if self.table.current_selected_row >= 0:
                        for col in range(self.table.columnCount()):
                            if self.table.item(self.table.current_selected_row, col):
                                self.table.item(self.table.current_selected_row, col).setBackground(QBrush())
                    
                    # 设置当前行的背景颜色为绿色
                    for col in range(self.table.columnCount()):
                        if self.table.item(row_index, col):
                            self.table.item(row_index, col).setBackground(QBrush(QColor(200, 255, 200)))  # 浅绿色
                    
                    # 记录当前选中的行
                    self.table.current_selected_row = row_index
                    
                    # 获取当前行的FLNO值
                    flno = str(self.df.iloc[row_index, column_index]).strip()
                    
                    # 查找AWCD列
                    awcd_column_index = -1
                    for i, col in enumerate(self.df.columns):
                        if col == 'AWCD':
                            awcd_column_index = i
                            break
                    
                    if awcd_column_index >= 0:
                        awcd = str(self.df.iloc[row_index, awcd_column_index]).strip()
                    else:
                        QMessageBox.warning(self, "警告", "找不到AWCD列，无法查询SITA信息")
                        return
                    
                    # 打开SITA信息弹窗
                    dialog = SitaInfoDialog(self, self.sita_data, awcd, flno)
                    dialog.exec_()

    def closeEvent(self, event):
        """窗口关闭事件"""
        self.save_config()  # 保存配置
        event.accept()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setFont(QFont('SimHei', 10))  # 设置中文字体
    window = ExcelProcessorApp()
    window.show()
    logger.info("应用启动")
    sys.exit(app.exec_())
