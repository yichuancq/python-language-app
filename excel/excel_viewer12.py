import sys
import os
import json
import pandas as pd
import logging
import re
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTableView, QVBoxLayout, 
                            QWidget, QAction, QFileDialog, QLabel, QToolBar, 
                            QMenu, QMenuBar, QDialog, QVBoxLayout, QCheckBox, 
                            QPushButton, QListWidget, QListWidgetItem, QProgressBar,
                            QMessageBox, QTextEdit, QDialogButtonBox, QSplitter, QLineEdit)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QStandardItemModel, QStandardItem, QFont
import math
# zhx1和zhx2新增

# 配置日志
def setup_logger():
    logger = logging.getLogger('excel_viewer')
    logger.setLevel(logging.INFO)
    
    # 创建文件处理器
    file_handler = logging.FileHandler('excel_viewer.log', encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    
    # 创建控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    
    # 创建格式化器并添加到处理器
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # 添加处理器到logger
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger

class ColumnSelectorDialog(QDialog):
    def __init__(self, columns, selected_columns, parent=None):
        super().__init__(parent)
        self.setWindowTitle("选择显示列")
        self.resize(300, 400)
        
        self.columns = columns
        self.selected_columns = selected_columns
        
        self.layout = QVBoxLayout(self)
        
        self.list_widget = QListWidget()
        for col in columns:
            item = QListWidgetItem(col)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if col in selected_columns else Qt.Unchecked)
            self.list_widget.addItem(item)
            
        self.layout.addWidget(self.list_widget)
        
        self.button_layout = QVBoxLayout()
        
        self.select_all_button = QPushButton("全选")
        self.select_all_button.clicked.connect(self.select_all)
        self.button_layout.addWidget(self.select_all_button)
        
        self.deselect_all_button = QPushButton("取消全选")
        self.deselect_all_button.clicked.connect(self.deselect_all)
        self.button_layout.addWidget(self.deselect_all_button)
        
        self.apply_button = QPushButton("应用")
        self.apply_button.clicked.connect(self.accept)
        self.button_layout.addWidget(self.apply_button)
        
        self.layout.addLayout(self.button_layout)
        
    def select_all(self):
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            item.setCheckState(Qt.Checked)
            
    def deselect_all(self):
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            item.setCheckState(Qt.Unchecked)
            
    def get_selected_columns(self):
        selected = []
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.checkState() == Qt.Checked:
                selected.append(item.text())
        return selected

class ExcelLoaderThread(QThread):
    progress_updated = pyqtSignal(int)
    loading_finished = pyqtSignal(pd.DataFrame, str)
    loading_failed = pyqtSignal(str)
    
    def __init__(self, file_path, logger):
        super().__init__()
        self.file_path = file_path
        self.logger = logger
        
    def run(self):
        try:
            self.logger.info(f"开始加载Excel文件: {self.file_path}")
            # 模拟进度更新
            self.progress_updated.emit(10)
            
            # 读取Excel文件
            df = pd.read_excel(self.file_path)
            
            self.progress_updated.emit(90)
            
            # 获取文件名
            file_name = os.path.basename(self.file_path)
            
            self.progress_updated.emit(100)
            self.loading_finished.emit(df, file_name)
            self.logger.info(f"成功加载Excel文件: {file_name}")
            
        except Exception as e:
            error_msg = f"加载Excel文件失败: {str(e)}"
            self.loading_failed.emit(error_msg)
            self.logger.error(error_msg)

class SitaMatcherThread(QThread):
    progress_updated = pyqtSignal(int, int)  # 线程ID, 进度
    row_matched = pyqtSignal(int, str, str)  # 行索引, 是否有报文, 报文内容
    thread_finished = pyqtSignal(int)  # 线程ID
    
    def __init__(self, thread_id, excel_data, start_row, end_row, regex_column, sita_text, logger):
        super().__init__()
        self.thread_id = thread_id
        self.excel_data = excel_data
        self.start_row = start_row
        self.end_row = end_row
        self.regex_column = regex_column
        self.sita_text = sita_text
        self.total_rows = end_row - start_row + 1
        self.logger = logger
        
    def run(self):
        try:
            self.logger.info(f"线程 {self.thread_id} 开始匹配SITA报文，处理行 {self.start_row}-{self.end_row}")
            sita_lines = self.sita_text.splitlines()
            
            for i in range(self.start_row, self.end_row + 1):
                if i >= len(self.excel_data):
                    break
                    
                # 获取正则表达式
                row = self.excel_data.iloc[i]
                regex_pattern = str(row[self.regex_column])
                matched_lines = []
                
                # 在SITA报文中查找所有匹配
                for line in sita_lines:
                    if re.search(regex_pattern, line):
                        matched_lines.append(line)
                
                # 设置结果
                if matched_lines:
                    status = "有匹配报文"
                    content = "; ".join(matched_lines)
                else:
                    status = "无sita报文"
                    content = ""
                
                # 发送信号更新UI
                self.row_matched.emit(i, status, content)
                
                # 更新进度
                progress = int((i - self.start_row + 1) / self.total_rows * 100)
                self.progress_updated.emit(self.thread_id, progress)
            
            # 发送线程完成信号
            self.thread_finished.emit(self.thread_id)
            self.logger.info(f"线程 {self.thread_id} 完成匹配SITA报文")
            
        except Exception as e:
            error_msg = f"线程 {self.thread_id} 匹配SITA报文错误: {str(e)}"
            print(error_msg)
            self.logger.error(error_msg)

class ZHX1MatcherThread(QThread):
    progress_updated = pyqtSignal(int, int)  # 线程ID, 进度
    row_matched = pyqtSignal(int, str, str)  # 行索引, 是否有报文, 报文内容
    thread_finished = pyqtSignal(int)  # 线程ID
    
    def __init__(self, thread_id, excel_data, start_row, end_row, regex_column, zhx1_text, logger):
        super().__init__()
        self.thread_id = thread_id
        self.excel_data = excel_data
        self.start_row = start_row
        self.end_row = end_row
        self.regex_column = regex_column
        self.zhx1_text = zhx1_text
        self.total_rows = end_row - start_row + 1
        self.logger = logger
        
    def run(self):
        try:
            self.logger.info(f"线程 {self.thread_id} 开始匹配ZHX1报文，处理行 {self.start_row}-{self.end_row}")
            zhx1_lines = self.zhx1_text.splitlines()
            
            for i in range(self.start_row, self.end_row + 1):
                if i >= len(self.excel_data):
                    break
                    
                # 获取正则表达式
                row = self.excel_data.iloc[i]
                regex_pattern = str(row[self.regex_column])
                matched_lines = []
                
                # 在ZHX1报文中查找所有匹配
                for line in zhx1_lines:
                    if re.search(regex_pattern, line):
                        matched_lines.append(line)
                
                # 设置结果
                if matched_lines:
                    status = "有匹配ZHX1报文"
                    content = "; ".join(matched_lines)
                else:
                    status = "无ZHX1报文"
                    content = ""
                
                # 发送信号更新UI
                self.row_matched.emit(i, status, content)
                
                # 更新进度
                progress = int((i - self.start_row + 1) / self.total_rows * 100)
                self.progress_updated.emit(self.thread_id, progress)
            
            # 发送线程完成信号
            self.thread_finished.emit(self.thread_id)
            self.logger.info(f"线程 {self.thread_id} 完成匹配ZHX1报文")
            
        except Exception as e:
            error_msg = f"线程 {self.thread_id} 匹配ZHX1报文错误: {str(e)}"
            print(error_msg)
            self.logger.error(error_msg)

class ZHX2MatcherThread(QThread):
    progress_updated = pyqtSignal(int, int)  # 线程ID, 进度
    row_matched = pyqtSignal(int, str, str)  # 行索引, 是否有报文, 报文内容
    thread_finished = pyqtSignal(int)  # 线程ID
    
    def __init__(self, thread_id, excel_data, start_row, end_row, regex_column, zhx2_text, logger):
        super().__init__()
        self.thread_id = thread_id
        self.excel_data = excel_data
        self.start_row = start_row
        self.end_row = end_row
        self.regex_column = regex_column
        self.zhx2_text = zhx2_text
        self.total_rows = end_row - start_row + 1
        self.logger = logger
        
    def run(self):
        try:
            self.logger.info(f"线程 {self.thread_id} 开始匹配ZHX2报文，处理行 {self.start_row}-{self.end_row}")
            zhx2_lines = self.zhx2_text.splitlines()
            
            for i in range(self.start_row, self.end_row + 1):
                if i >= len(self.excel_data):
                    break
                    
                # 获取正则表达式
                row = self.excel_data.iloc[i]
                regex_pattern = str(row[self.regex_column])
                matched_lines = []
                
                # 在ZHX2报文中查找所有匹配
                for line in zhx2_lines:
                    if re.search(regex_pattern, line):
                        matched_lines.append(line)
                
                # 设置结果
                if matched_lines:
                    status = "有匹配ZHX2报文"
                    content = "; ".join(matched_lines)
                else:
                    status = "无ZHX2报文"
                    content = ""
                
                # 发送信号更新UI
                self.row_matched.emit(i, status, content)
                
                # 更新进度
                progress = int((i - self.start_row + 1) / self.total_rows * 100)
                self.progress_updated.emit(self.thread_id, progress)
            
            # 发送线程完成信号
            self.thread_finished.emit(self.thread_id)
            self.logger.info(f"线程 {self.thread_id} 完成匹配ZHX2报文")
            
        except Exception as e:
            error_msg = f"线程 {self.thread_id} 匹配ZHX2报文错误: {str(e)}"
            print(error_msg)
            self.logger.error(error_msg)

class SitaDataSourceMatcherThread(QThread):
    progress_updated = pyqtSignal(int)
    matching_finished = pyqtSignal()
    matching_failed = pyqtSignal(str)
    
    def __init__(self, main_data, sita_data, main_fexd_col, main_flno_col, logger):
        super().__init__()
        self.main_data = main_data
        self.sita_data = sita_data
        self.main_fexd_col = main_fexd_col
        self.main_flno_col = main_flno_col
        self.logger = logger
        
    def run(self):
        try:
            self.logger.info("开始匹配SITA数据源")
            total_rows = len(self.main_data)
            
            # 创建新列
            self.main_data["sita数据源明细"] = ""
            # 确保SITA数据有必要的列
            required_columns = [self.main_fexd_col, self.main_flno_col, 'ADNO', 'HD']
            for col in required_columns:
                if col not in self.sita_data.columns:
                    self.matching_failed.emit(f"SITA数据源缺少必要的列: {col}")
                    return
            
            # 对每一行进行匹配
            for i in range(total_rows):
                # 更新进度
                if i % 10 == 0:  # 每10行更新一次进度，避免过于频繁
                    progress = int((i + 1) / total_rows * 100)
                    self.progress_updated.emit(progress)
                
                # 获取主表中的FEXD和FLNO
                main_fexd = str(self.main_data.at[i, self.main_fexd_col])
                main_flno = str(self.main_data.at[i, self.main_flno_col])
                
                # 查找匹配的SITA数据源记录
                matches = self.sita_data[
                    (self.sita_data[self.main_fexd_col].astype(str) == main_fexd) & 
                    (self.sita_data[self.main_flno_col].astype(str) == main_flno)
                ]
                
                # 如果找到匹配，将明细连接成字符串
                if not matches.empty:
                    # 获取除FEXD和FLNO之外的所有列
                    detail_columns = [col for col in matches.columns if col not in [self.main_fexd_col, self.main_flno_col]]
                    details = []
                    adno_air_line_list = []
                    
                    # 对每个匹配的行，创建一个明细字符串
                    for _, match_row in matches.iterrows():
                        detail_parts = []
                        for col in detail_columns:
                            detail_parts.append(f"{col}: {match_row[col]}")
                        details.append("; ".join(detail_parts))
                        
                        # 提取ADNO和AIR_LINE信息，格式化为"ADNO（AIR_LINE）"
                        adno = str(match_row['ADNO'])
                        air_line = str(match_row['HD']) #获取HD 字段
                        if adno and air_line:
                            adno_air_line_list.append(f"{adno}（{air_line}）")
                    
                    # 将所有匹配的明细用分号连接
                    # self.main_data.at[i, "sita数据源明细"] = "; ".join(details)
                    
                    # 将ADNO和AIR_LINE信息用分号连接
                    if adno_air_line_list:
                        self.main_data.at[i, "sita数据源明细"] = "; ".join(adno_air_line_list)
            
            # 完成进度
            self.progress_updated.emit(100)
            self.matching_finished.emit()
            self.logger.info("完成SITA数据源匹配")
            
        except Exception as e:
            error_msg = f"匹配SITA数据源错误: {str(e)}"
            print(error_msg)
            self.matching_failed.emit(error_msg)
            self.logger.error(error_msg)

class ExcelViewer(QMainWindow):
    def __init__(self, logger):
        super().__init__()
        self.logger = logger
        self.logger.info("应用程序启动")
        
        # 配置文件路径（修改为当前工作目录）
        self.config_file = os.path.join(os.getcwd(), "excel_viewer_config.json")
        self.logger.info(f"配置文件路径: {self.config_file}")
        
        self.config = self.load_config()
        self.last_dir = self.config.get('last_dir', '')
        self.selected_columns = self.config.get('selected_columns', [])
        self.current_data = None
        self.current_columns = []
        self.excel_loader = None
        self.sita_matcher_threads = []
        self.zhx1_matcher_threads = []
        self.zhx2_matcher_threads = []
        self.active_threads = 0
        self.thread_progress = {}
        self.sita_data = None
        self.zhx1_text = None
        self.zhx2_text = None
        
        self.initUI()
        
    def initUI(self):
        # 设置窗口标题和大小
        self.setWindowTitle('Excel查看器')
        self.setGeometry(100, 100, 1000, 800)
        
        # 创建中心部件
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout(self.central_widget)
        
        # 创建菜单栏
        self.create_menu_bar()
        
        # 创建工具栏
        self.create_toolbar()
        
        # 创建进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.hide()
        self.main_layout.addWidget(self.progress_bar)
        
        # 创建表格视图
        self.table_view = QTableView()
        self.model = QStandardItemModel()
        self.table_view.setModel(self.model)
        self.table_view.setAlternatingRowColors(True)
        self.table_view.setSelectionBehavior(QTableView.SelectRows)
        self.table_view.setSelectionMode(QTableView.SingleSelection)
        self.main_layout.addWidget(self.table_view)
        
        # 创建报文内容详情面板
        self.create_detail_panel()
        
        # 状态栏显示
        self.statusBar().showMessage('就绪')
        
    def create_menu_bar(self):
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu('文件')
        
        open_action = QAction('打开', self)
        open_action.triggered.connect(self.open_file)
        file_menu.addAction(open_action)
        
        import_sita_action = QAction('导入SITA报文', self)
        import_sita_action.triggered.connect(self.import_sita_message)
        file_menu.addAction(import_sita_action)
        
        import_zhx1_action = QAction('导入ZHX1报文', self)
        import_zhx1_action.triggered.connect(self.import_zhx1_message)
        file_menu.addAction(import_zhx1_action)
        
        import_zhx2_action = QAction('导入ZHX2报文', self)
        import_zhx2_action.triggered.connect(self.import_zhx2_message)
        file_menu.addAction(import_zhx2_action)
        
        import_sita_data_action = QAction('导入SITA数据源', self)
        import_sita_data_action.triggered.connect(self.import_sita_data_source)
        file_menu.addAction(import_sita_data_action)
        
        export_action = QAction('导出Excel', self)
        export_action.triggered.connect(self.export_excel)
        file_menu.addAction(export_action)
        
        exit_action = QAction('退出', self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 视图菜单
        view_menu = menubar.addMenu('视图')
        
        columns_action = QAction('选择列', self)
        columns_action.triggered.connect(self.select_columns)
        view_menu.addAction(columns_action)
        
        # 处理菜单
        process_menu = menubar.addMenu('处理')
        
        combine_action = QAction('组合FLNO和CFNO列', self)
        combine_action.triggered.connect(self.combine_flno_cfno)
        process_menu.addAction(combine_action)
        
        match_all_action = QAction('匹配所有报文', self)
        match_all_action.triggered.connect(self.match_all_messages)
        process_menu.addAction(match_all_action)
        
    def create_toolbar(self):
        # 创建工具栏
        self.toolbar = QToolBar("文件")
        self.addToolBar(self.toolbar)
        
        # 添加打开文件动作
        open_action = QAction("打开", self)
        open_action.triggered.connect(self.open_file)
        self.toolbar.addAction(open_action)
        
        # 添加导入SITA报文动作
        import_sita_action = QAction("导入SITA报文", self)
        import_sita_action.triggered.connect(self.import_sita_message)
        self.toolbar.addAction(import_sita_action)
        
        # 添加导入ZHX1报文动作
        import_zhx1_action = QAction("导入ZHX1报文", self)
        import_zhx1_action.triggered.connect(self.import_zhx1_message)
        self.toolbar.addAction(import_zhx1_action)
        
        # 添加导入ZHX2报文动作
        import_zhx2_action = QAction("导入ZHX2报文", self)
        import_zhx2_action.triggered.connect(self.import_zhx2_message)
        self.toolbar.addAction(import_zhx2_action)
        
        # 添加导入SITA数据源动作
        import_sita_data_action = QAction("导入SITA数据源", self)
        import_sita_data_action.triggered.connect(self.import_sita_data_source)
        self.toolbar.addAction(import_sita_data_action)
        
        # 添加导出Excel动作
        export_action = QAction("导出Excel", self)
        export_action.triggered.connect(self.export_excel)
        self.toolbar.addAction(export_action)
        
        # 添加路径标签
        self.path_label = QLabel("未选择文件")
        self.toolbar.addWidget(self.path_label)
        
    def create_detail_panel(self):
        # 创建报文内容详情面板
        self.detail_splitter = QSplitter(Qt.Vertical)
        self.detail_splitter.setSizes([600, 200])  # 初始大小比例
        
        # 将表格视图添加到分割器
        self.detail_splitter.addWidget(self.table_view)
        
        # 创建详情面板
        self.detail_widget = QWidget()
        self.detail_layout = QVBoxLayout(self.detail_widget)
        
        # 创建详情标签
        self.detail_label = QLabel("报文内容详情:")
        self.detail_label.setFont(QFont("SimHei", 10, QFont.Bold))  # 设置中文字体
        self.detail_layout.addWidget(self.detail_label)
        
        # 创建详情文本编辑框
        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)
        self.detail_text.setMinimumHeight(150)
        self.detail_layout.addWidget(self.detail_text)
        
        # 添加到分割器
        self.detail_splitter.addWidget(self.detail_widget)
        
        # 替换主布局中的表格视图
        layout_index = self.main_layout.indexOf(self.table_view)
        self.main_layout.removeWidget(self.table_view)
        self.main_layout.insertWidget(layout_index, self.detail_splitter)
        
        # 连接表格选择变化信号
        self.table_view.selectionModel().selectionChanged.connect(self.on_row_selected)
        
    def open_file(self):
        # 如果已有加载线程在运行，直接返回
        if self.excel_loader and self.excel_loader.isRunning():
            return
            
        # 打开文件对话框
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(
            self, "打开Excel文件", self.last_dir if self.last_dir else "", 
            "Excel Files (*.xlsx *.xls);;All Files (*)", options=options
        )
        
        if file_path:
            self.last_dir = os.path.dirname(file_path)
            self.original_file_path = file_path
            self.logger.info(f"用户选择打开文件: {file_path}")
            self.load_excel_async(file_path)
            
    def load_excel_async(self, file_path):
        # 显示进度条
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        self.statusBar().showMessage(f"正在加载: {os.path.basename(file_path)}")
        
        # 创建并启动加载线程
        self.excel_loader = ExcelLoaderThread(file_path, self.logger)
        self.excel_loader.progress_updated.connect(self.update_progress)
        self.excel_loader.loading_finished.connect(self.on_excel_loaded)
        self.excel_loader.loading_failed.connect(self.on_excel_load_failed)
        self.excel_loader.start()
        
    def update_progress(self, value):
        self.progress_bar.setValue(value)
        
    def on_excel_loaded(self, df, file_name):
        # 隐藏进度条
        self.progress_bar.hide()
        
        # 更新数据
        self.current_data = df
        self.current_columns = df.columns.tolist()
        
        # 如果是首次加载或没有保存的列配置，则使用所有列
        if not self.selected_columns or not set(self.selected_columns).issubset(set(self.current_columns)):
            self.selected_columns = self.current_columns
            self.logger.info("使用所有列作为默认显示列")
        else:
            # 过滤掉不存在的列
            self.selected_columns = [col for col in self.selected_columns if col in self.current_columns]
            # 如果过滤后没有列，则使用所有列
            if not self.selected_columns:
                self.selected_columns = self.current_columns
                self.logger.info("保存的列配置不包含当前Excel中的任何列，使用所有列")
        
        # 显示选定的列
        self.display_selected_columns()
        
        # 更新UI状态
        self.path_label.setText(self.original_file_path)
        self.statusBar().showMessage(f"已加载: {file_name}")
        self.save_config()
        self.logger.info(f"成功加载并显示Excel文件: {file_name}")
        
    def on_excel_load_failed(self, error_msg):
        # 隐藏进度条
        self.progress_bar.hide()
        
        # 显示错误信息
        self.statusBar().showMessage(f"加载失败: {error_msg}")
        self.logger.error(f"Excel加载失败: {error_msg}")
        
    def load_excel(self, file_path):
        # 此方法不再直接使用，保留用于兼容性
        pass
    
    def display_selected_columns(self):
        if self.current_data is not None:
            # 清除现有模型数据
            self.model.clear()
            
            # 获取选定列的数据
            df_display = self.current_data[self.selected_columns]
            
            # 设置表头
            self.model.setHorizontalHeaderLabels(df_display.columns.tolist())
            
            # 获取是否有报文和报文内容列的索引
            status_col_idx = -1
            content_col_idx = -1
            zhx1_status_col_idx = -1
            zhx1_content_col_idx = -1
            zhx2_status_col_idx = -1
            zhx2_content_col_idx = -1
            sita_detail_col_idx = -1
            adno_air_line_col_idx = -1
            
            if "是否有报文" in self.selected_columns:
                status_col_idx = self.selected_columns.index("是否有报文")
            if "报文内容" in self.selected_columns:
                content_col_idx = self.selected_columns.index("报文内容")
            if "是否有ZHX1报文" in self.selected_columns:
                zhx1_status_col_idx = self.selected_columns.index("是否有ZHX1报文")
            if "ZHX1报文内容" in self.selected_columns:
                zhx1_content_col_idx = self.selected_columns.index("ZHX1报文内容")
            if "是否有ZHX2报文" in self.selected_columns:
                zhx2_status_col_idx = self.selected_columns.index("是否有ZHX2报文")
            if "ZHX2报文内容" in self.selected_columns:
                zhx2_content_col_idx = self.selected_columns.index("ZHX2报文内容")
            # if "sita数据源明细" in self.selected_columns:
            #     sita_detail_col_idx = self.selected_columns.index("sita数据源明细")
            if "sita数据源明细" in self.selected_columns:
                adno_air_line_col_idx = self.selected_columns.index("sita数据源明细")
            
            # 填充表格数据
            for row_idx, row_data in df_display.iterrows():
                items = []
                for col_idx, value in enumerate(row_data):
                    item = QStandardItem(str(value))
                    item.setTextAlignment(Qt.AlignCenter)
                    
                    # 为"是否有报文"列设置颜色
                    if col_idx == status_col_idx and str(value) == "有匹配报文":
                        item.setBackground(Qt.green)
                    elif col_idx == status_col_idx and str(value) == "无sita报文备注":
                        item.setBackground(Qt.yellow)
                    elif col_idx == zhx1_status_col_idx and str(value) == "有匹配ZHX1报文":
                        item.setBackground(Qt.blue)
                    elif col_idx == zhx2_status_col_idx and str(value) == "有匹配ZHX2报文":
                        item.setBackground(Qt.magenta)
                        
                    items.append(item)
                self.model.appendRow(items)
                
            # 调整列宽以适应内容
            self.table_view.resizeColumnsToContents()
            self.logger.info(f"显示选定的列: {', '.join(self.selected_columns)}")
    
    def select_columns(self):
        if self.current_columns:
            self.logger.info("打开列选择对话框")
            dialog = ColumnSelectorDialog(self.current_columns, self.selected_columns, self)
            if dialog.exec_():
                self.selected_columns = dialog.get_selected_columns()
                self.display_selected_columns()
                self.save_config()
                self.logger.info(f"用户选择了列: {', '.join(self.selected_columns)}")
    
    def remove_leading_zeros(self, text):
        # 分割FLNO和CFNO部分
        parts = text.split('.*', 1)
        if len(parts) != 2:
            return text  # 如果格式不对，返回原文本
        
        flno, cfno = parts
        
        # 移除FLNO部分的前导零
        flno = flno.lstrip('0')
        if not flno:  # 如果移除后为空字符串，说明原字符串全是0
            flno = '0'
            
        return f"{flno}.*{cfno}"
    
    # 组合航班号和机号生成正则表达式
    def combine_flno_cfno(self):
        if self.current_data is None:
            self.statusBar().showMessage("请先打开一个Excel文件")
            self.logger.warning("用户尝试组合FLNO和CFNO列，但没有打开Excel文件")
            return
            
        if 'FLNO' not in self.current_columns or 'CFNO' not in self.current_columns:
            self.statusBar().showMessage("Excel文件中缺少FLNO或CFNO列")
            self.logger.warning("用户尝试组合FLNO和CFNO列，但Excel文件中缺少这些列")
            return
            
        # 组合FLNO和CFNO列
        self.current_data['正则表达式'] = self.current_data['FLNO'].astype(str) + '.*' + self.current_data['CFNO'].astype(str)
        
        # 移除前导零
        self.current_data['正则表达式'] = self.current_data['正则表达式'].apply(self.remove_leading_zeros)
        
        # 更新列列表
        self.current_columns = self.current_data.columns.tolist()
        
        # 如果之前没有选择正则表达式列，则添加它
        if '正则表达式' not in self.selected_columns:
            self.selected_columns.append('正则表达式')
            
        # 显示更新后的数据
        self.display_selected_columns()
        
        self.statusBar().showMessage("已成功组合FLNO和CFNO列为正则表达式列")
        self.logger.info("成功组合FLNO和CFNO列为正则表达式列")
    
    def import_sita_message(self):
        if self.current_data is None:
            self.statusBar().showMessage("请先打开一个Excel文件")
            self.logger.warning("用户尝试导入SITA报文，但没有打开Excel文件")
            return
            
        if '正则表达式' not in self.current_columns:
            reply = QMessageBox.question(
                self, '提示', 
                'Excel中没有"正则表达式"列，是否先组合FLNO和CFNO列？',
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
            )
            if reply == QMessageBox.Yes:
                self.combine_flno_cfno()
            else:
                return
                
        # 打开文件对话框
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(
            self, "打开SITA报文文件", self.last_dir if self.last_dir else "", 
            "文本文件 (*.txt);;所有文件 (*)", options=options
        )
        
        if file_path:
            try:
                self.logger.info(f"用户选择导入SITA报文文件: {file_path}")
                # 读取SITA报文内容
                with open(file_path, 'r', encoding='utf-8') as f:
                    sita_text = f.read()
                    
                # 保存SITA报文内容
                self.sita_text = sita_text
                
                # 确保数据中存在"是否有报文"和"报文内容"列
                if "是否有报文" not in self.current_columns:
                    self.current_data["是否有报文"] = ""
                    self.current_columns.append("是否有报文")
                    if "是否有报文" not in self.selected_columns:
                        self.selected_columns.append("是否有报文")
                        
                if "报文内容" not in self.current_columns:
                    self.current_data["报文内容"] = ""
                    self.current_columns.append("报文内容")
                    if "报文内容" not in self.selected_columns:
                        self.selected_columns.append("报文内容")
                        
                # 更新表格显示新列
                self.display_selected_columns()
                    
                # 执行匹配（多线程）
                self.match_sita_message_multi_thread(sita_text)
                
            except Exception as e:
                self.statusBar().showMessage(f"读取SITA报文失败: {str(e)}")
                self.logger.error(f"读取SITA报文失败: {str(e)}")
    
    def import_zhx1_message(self):
        if self.current_data is None:
            self.statusBar().showMessage("请先打开一个Excel文件")
            self.logger.warning("用户尝试导入ZHX1报文，但没有打开Excel文件")
            return
            
        if '正则表达式' not in self.current_columns:
            reply = QMessageBox.question(
                self, '提示', 
                'Excel中没有"正则表达式"列，是否先组合FLNO和CFNO列？',
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
            )
            if reply == QMessageBox.Yes:
                self.combine_flno_cfno()
            else:
                return
                
        # 打开文件对话框
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(
            self, "打开ZHX1报文文件", self.last_dir if self.last_dir else "", 
            "文本文件 (*.txt);;所有文件 (*)", options=options
        )
        
        if file_path:
            try:
                self.logger.info(f"用户选择导入ZHX1报文文件: {file_path}")
                # 读取ZHX1报文内容
                with open(file_path, 'r', encoding='utf-8') as f:
                    zhx1_text = f.read()
                    
                # 保存ZHX1报文内容
                self.zhx1_text = zhx1_text
                
                # 确保数据中存在"是否有ZHX1报文"和"ZHX1报文内容"列
                if "是否有ZHX1报文" not in self.current_columns:
                    self.current_data["是否有ZHX1报文"] = ""
                    self.current_columns.append("是否有ZHX1报文")
                    if "是否有ZHX1报文" not in self.selected_columns:
                        self.selected_columns.append("是否有ZHX1报文")
                        
                if "ZHX1报文内容" not in self.current_columns:
                    self.current_data["ZHX1报文内容"] = ""
                    self.current_columns.append("ZHX1报文内容")
                    if "ZHX1报文内容" not in self.selected_columns:
                        self.selected_columns.append("ZHX1报文内容")
                        
                # 更新表格显示新列
                self.display_selected_columns()
                    
                # 执行匹配（多线程）
                self.match_zhx1_message_multi_thread(zhx1_text)
                
            except Exception as e:
                self.statusBar().showMessage(f"读取ZHX1报文失败: {str(e)}")
                self.logger.error(f"读取ZHX1报文失败: {str(e)}")
    
    def import_zhx2_message(self):
        if self.current_data is None:
            self.statusBar().showMessage("请先打开一个Excel文件")
            self.logger.warning("用户尝试导入ZHX2报文，但没有打开Excel文件")
            return
            
        if '正则表达式' not in self.current_columns:
            reply = QMessageBox.question(
                self, '提示', 
                'Excel中没有"正则表达式"列，是否先组合FLNO和CFNO列？',
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
            )
            if reply == QMessageBox.Yes:
                self.combine_flno_cfno()
            else:
                return
                
        # 打开文件对话框
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(
            self, "打开ZHX2报文文件", self.last_dir if self.last_dir else "", 
            "文本文件 (*.txt);;所有文件 (*)", options=options
        )
        
        if file_path:
            try:
                self.logger.info(f"用户选择导入ZHX2报文文件: {file_path}")
                # 读取ZHX2报文内容
                with open(file_path, 'r', encoding='utf-8') as f:
                    zhx2_text = f.read()
                    
                # 保存ZHX2报文内容
                self.zhx2_text = zhx2_text
                
                # 确保数据中存在"是否有ZHX2报文"和"ZHX2报文内容"列
                if "是否有ZHX2报文" not in self.current_columns:
                    self.current_data["是否有ZHX2报文"] = ""
                    self.current_columns.append("是否有ZHX2报文")
                    if "是否有ZHX2报文" not in self.selected_columns:
                        self.selected_columns.append("是否有ZHX2报文")
                        
                if "ZHX2报文内容" not in self.current_columns:
                    self.current_data["ZHX2报文内容"] = ""
                    self.current_columns.append("ZHX2报文内容")
                    if "ZHX2报文内容" not in self.selected_columns:
                        self.selected_columns.append("ZHX2报文内容")
                        
                # 更新表格显示新列
                self.display_selected_columns()
                    
                # 执行匹配（多线程）
                self.match_zhx2_message_multi_thread(zhx2_text)
                
            except Exception as e:
                self.statusBar().showMessage(f"读取ZHX2报文失败: {str(e)}")
                self.logger.error(f"读取ZHX2报文失败: {str(e)}")
    
    def match_sita_message_multi_thread(self, sita_text):
        # 显示进度条
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        self.statusBar().showMessage("正在匹配SITA报文...")
        self.logger.info("开始多线程匹配SITA报文")
        
        # 获取"是否有报文"和"报文内容"列的索引
        self.status_col_idx = self.selected_columns.index("是否有报文") if "是否有报文" in self.selected_columns else -1
        self.content_col_idx = self.selected_columns.index("报文内容") if "报文内容" in self.selected_columns else -1
        
        # 计算线程数和每个线程处理的行数
        total_rows = len(self.current_data)
        if total_rows == 0:
            self.statusBar().showMessage("Excel文件中没有数据")
            self.logger.warning("尝试匹配SITA报文，但Excel文件中没有数据")
            return
            
        # 确定线程数量（根据行数自动调整）
        if total_rows <= 100:
            num_threads = 1
        elif total_rows <= 1000:
            num_threads = 4
        else:
            num_threads = min(16, os.cpu_count() or 4)  # 最多16个线程，默认使用CPU核心数
            
        rows_per_thread = math.ceil(total_rows / num_threads)
        
        # 清除之前的线程
        self.sita_matcher_threads = []
        self.active_threads = num_threads
        self.thread_progress = {i: 0 for i in range(num_threads)}
        
        # 创建并启动多个匹配线程
        self.logger.info(f"创建{num_threads}个线程进行SITA报文匹配")
        for i in range(num_threads):
            start_row = i * rows_per_thread
            end_row = min((i + 1) * rows_per_thread - 1, total_rows - 1)
            
            thread = SitaMatcherThread(i, self.current_data, start_row, end_row, '正则表达式', sita_text, self.logger)
            thread.progress_updated.connect(self.on_thread_progress_updated)
            thread.row_matched.connect(self.on_row_matched)
            thread.thread_finished.connect(self.on_thread_finished)
            self.sita_matcher_threads.append(thread)
            thread.start()
    
    def match_zhx1_message_multi_thread(self, zhx1_text):
        # 显示进度条
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        self.statusBar().showMessage("正在匹配ZHX1报文...")
        self.logger.info("开始多线程匹配ZHX1报文")
        
        # 获取"是否有ZHX1报文"和"ZHX1报文内容"列的索引
        self.zhx1_status_col_idx = self.selected_columns.index("是否有ZHX1报文") if "是否有ZHX1报文" in self.selected_columns else -1
        self.zhx1_content_col_idx = self.selected_columns.index("ZHX1报文内容") if "ZHX1报文内容" in self.selected_columns else -1
        
        # 计算线程数和每个线程处理的行数
        total_rows = len(self.current_data)
        if total_rows == 0:
            self.statusBar().showMessage("Excel文件中没有数据")
            self.logger.warning("尝试匹配ZHX1报文，但Excel文件中没有数据")
            return
            
        # 确定线程数量（根据行数自动调整）
        if total_rows <= 100:
            num_threads = 1
        elif total_rows <= 1000:
            num_threads = 4
        else:
            num_threads = min(16, os.cpu_count() or 4)  # 最多16个线程，默认使用CPU核心数
            
        rows_per_thread = math.ceil(total_rows / num_threads)
        
        # 清除之前的线程
        self.zhx1_matcher_threads = []
        self.active_threads = num_threads
        self.thread_progress = {i: 0 for i in range(num_threads)}
        
        # 创建并启动多个匹配线程
        self.logger.info(f"创建{num_threads}个线程进行ZHX1报文匹配")
        for i in range(num_threads):
            start_row = i * rows_per_thread
            end_row = min((i + 1) * rows_per_thread - 1, total_rows - 1)
            
            thread = ZHX1MatcherThread(i, self.current_data, start_row, end_row, '正则表达式', zhx1_text, self.logger)
            thread.progress_updated.connect(self.on_thread_progress_updated)
            thread.row_matched.connect(self.on_zhx1_row_matched)
            thread.thread_finished.connect(self.on_thread_finished)
            self.zhx1_matcher_threads.append(thread)
            thread.start()
    
    def match_zhx2_message_multi_thread(self, zhx2_text):
        # 显示进度条
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        self.statusBar().showMessage("正在匹配ZHX2报文...")
        self.logger.info("开始多线程匹配ZHX2报文")
        
        # 获取"是否有ZHX2报文"和"ZHX2报文内容"列的索引
        self.zhx2_status_col_idx = self.selected_columns.index("是否有ZHX2报文") if "是否有ZHX2报文" in self.selected_columns else -1
        self.zhx2_content_col_idx = self.selected_columns.index("ZHX2报文内容") if "ZHX2报文内容" in self.selected_columns else -1
        
        # 计算线程数和每个线程处理的行数
        total_rows = len(self.current_data)
        if total_rows == 0:
            self.statusBar().showMessage("Excel文件中没有数据")
            self.logger.warning("尝试匹配ZHX2报文，但Excel文件中没有数据")
            return
            
        # 确定线程数量（根据行数自动调整）
        if total_rows <= 100:
            num_threads = 1
        elif total_rows <= 1000:
            num_threads = 4
        else:
            num_threads = min(16, os.cpu_count() or 4)  # 最多16个线程，默认使用CPU核心数
            
        rows_per_thread = math.ceil(total_rows / num_threads)
        
        # 清除之前的线程
        self.zhx2_matcher_threads = []
        self.active_threads = num_threads
        self.thread_progress = {i: 0 for i in range(num_threads)}
        
        # 创建并启动多个匹配线程
        self.logger.info(f"创建{num_threads}个线程进行ZHX2报文匹配")
        for i in range(num_threads):
            start_row = i * rows_per_thread
            end_row = min((i + 1) * rows_per_thread - 1, total_rows - 1)
            
            thread = ZHX2MatcherThread(i, self.current_data, start_row, end_row, '正则表达式', zhx2_text, self.logger)
            thread.progress_updated.connect(self.on_thread_progress_updated)
            thread.row_matched.connect(self.on_zhx2_row_matched)
            thread.thread_finished.connect(self.on_thread_finished)
            self.zhx2_matcher_threads.append(thread)
            thread.start()
    
    def match_all_messages(self):
        if self.current_data is None:
            self.statusBar().showMessage("请先打开一个Excel文件")
            self.logger.warning("用户尝试匹配所有报文，但没有打开Excel文件")
            return
            
        if '正则表达式' not in self.current_columns:
            reply = QMessageBox.question(
                self, '提示', 
                'Excel中没有"正则表达式"列，是否先组合FLNO和CFNO列？',
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
            )
            if reply == QMessageBox.Yes:
                self.combine_flno_cfno()
            else:
                return
                
        # 检查已导入的报文
        messages_to_match = []
        if hasattr(self, 'sita_text') and self.sita_text is not None:
            messages_to_match.append(('SITA', self.sita_text, self.match_sita_message_multi_thread))
        if hasattr(self, 'zhx1_text') and self.zhx1_text is not None:
            messages_to_match.append(('ZHX1', self.zhx1_text, self.match_zhx1_message_multi_thread))
        if hasattr(self, 'zhx2_text') and self.zhx2_text is not None:
            messages_to_match.append(('ZHX2', self.zhx2_text, self.match_zhx2_message_multi_thread))
            
        if not messages_to_match:
            self.statusBar().showMessage("请先导入至少一种报文")
            self.logger.warning("用户尝试匹配所有报文，但没有导入任何报文")
            return
            
        # 确认是否开始匹配
        message_list = ", ".join([msg[0] for msg in messages_to_match])
        reply = QMessageBox.question(
            self, '确认', 
            f'是否开始匹配以下报文: {message_list}?',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
        )
        
        if reply == QMessageBox.Yes:
            # 依次匹配每种报文
            for name, text, match_func in messages_to_match:
                match_func(text)
    
    def on_thread_progress_updated(self, thread_id, progress):
        self.thread_progress[thread_id] = progress
        
        # 计算总进度
        total_progress = sum(self.thread_progress.values()) / len(self.thread_progress)
        self.progress_bar.setValue(int(total_progress))
    
    def on_row_matched(self, row_idx, status, content):
        # 更新DataFrame中的数据
        self.current_data.at[row_idx, "是否有报文"] = status
        self.current_data.at[row_idx, "报文内容"] = content
        
        # 更新表格视图
        if self.model.rowCount() > row_idx:
            # 更新"是否有报文"列
            if self.status_col_idx >= 0:
                status_item = QStandardItem(status)
                status_item.setTextAlignment(Qt.AlignCenter)
                if status == "有匹配报文":
                    status_item.setBackground(Qt.green)
                else:
                    status_item.setBackground(Qt.yellow)
                self.model.setItem(row_idx, self.status_col_idx, status_item)
                
            # 更新"报文内容"列
            if self.content_col_idx >= 0:
                content_item = QStandardItem(content)
                content_item.setTextAlignment(Qt.AlignCenter)
                self.model.setItem(row_idx, self.content_col_idx, content_item)
                
                # 如果当前选中的是这一行，更新详情面板
                current_indexes = self.table_view.selectionModel().selectedRows()
                if current_indexes and current_indexes[0].row() == row_idx:
                    self.update_detail_panel(content)
    
    def on_zhx1_row_matched(self, row_idx, status, content):
        # 更新DataFrame中的数据
        self.current_data.at[row_idx, "是否有ZHX1报文"] = status
        self.current_data.at[row_idx, "ZHX1报文内容"] = content
        
        # 更新表格视图
        if self.model.rowCount() > row_idx:
            # 更新"是否有ZHX1报文"列
            if self.zhx1_status_col_idx >= 0:
                status_item = QStandardItem(status)
                status_item.setTextAlignment(Qt.AlignCenter)
                if status == "有匹配ZHX1报文":
                    status_item.setBackground(Qt.blue)
                self.model.setItem(row_idx, self.zhx1_status_col_idx, status_item)
                
            # 更新"ZHX1报文内容"列
            if self.zhx1_content_col_idx >= 0:
                content_item = QStandardItem(content)
                content_item.setTextAlignment(Qt.AlignCenter)
                self.model.setItem(row_idx, self.zhx1_content_col_idx, content_item)
                
                # 如果当前选中的是这一行，更新详情面板
                current_indexes = self.table_view.selectionModel().selectedRows()
                if current_indexes and current_indexes[0].row() == row_idx:
                    self.update_detail_panel(content)
    
    def on_zhx2_row_matched(self, row_idx, status, content):
        # 更新DataFrame中的数据
        self.current_data.at[row_idx, "是否有ZHX2报文"] = status
        self.current_data.at[row_idx, "ZHX2报文内容"] = content
        
        # 更新表格视图
        if self.model.rowCount() > row_idx:
            # 更新"是否有ZHX2报文"列
            if self.zhx2_status_col_idx >= 0:
                status_item = QStandardItem(status)
                status_item.setTextAlignment(Qt.AlignCenter)
                if status == "有匹配ZHX2报文":
                    status_item.setBackground(Qt.magenta)
                self.model.setItem(row_idx, self.zhx2_status_col_idx, status_item)
                
            # 更新"ZHX2报文内容"列
            if self.zhx2_content_col_idx >= 0:
                content_item = QStandardItem(content)
                content_item.setTextAlignment(Qt.AlignCenter)
                self.model.setItem(row_idx, self.zhx2_content_col_idx, content_item)
                
                # 如果当前选中的是这一行，更新详情面板
                current_indexes = self.table_view.selectionModel().selectedRows()
                if current_indexes and current_indexes[0].row() == row_idx:
                    self.update_detail_panel(content)
    
    def on_thread_finished(self, thread_id):
        self.active_threads -= 1
        
        if self.active_threads == 0:
            # 所有线程都完成了
            self.progress_bar.hide()
            self.table_view.resizeColumnsToContents()
            if hasattr(self, 'zhx1_status_col_idx') and self.zhx1_status_col_idx >= 0:
                self.statusBar().showMessage("已完成ZHX1报文匹配")
                self.logger.info("所有线程完成ZHX1报文匹配")
            elif hasattr(self, 'zhx2_status_col_idx') and self.zhx2_status_col_idx >= 0:
                self.statusBar().showMessage("已完成ZHX2报文匹配")
                self.logger.info("所有线程完成ZHX2报文匹配")
            else:
                self.statusBar().showMessage("已完成SITA报文匹配")
                self.logger.info("所有线程完成SITA报文匹配")
    
    def on_row_selected(self, selected, deselected):
        indexes = self.table_view.selectionModel().selectedRows()
        if indexes:
            row = indexes[0].row()
            
            # 构建详情面板内容
            detail_content = ""
            
            # 添加SITA报文内容
            if "报文内容" in self.selected_columns:
                content_idx = self.selected_columns.index("报文内容")
                content = self.model.item(row, content_idx).text()
                if content:
                    detail_content += "SITA报文内容:\n"
                    lines = content.split("; ")
                    for i, line in enumerate(lines):
                        detail_content += f"匹配 {i+1}: {line}\n"
                    detail_content += "\n"
            
            # 添加ZHX1报文内容
            if "ZHX1报文内容" in self.selected_columns:
                content_idx = self.selected_columns.index("ZHX1报文内容")
                content = self.model.item(row, content_idx).text()
                if content:
                    detail_content += "ZHX1报文内容:\n"
                    lines = content.split("; ")
                    for i, line in enumerate(lines):
                        detail_content += f"匹配 {i+1}: {line}\n"
                    detail_content += "\n"
            
            # 添加ZHX2报文内容
            if "ZHX2报文内容" in self.selected_columns:
                content_idx = self.selected_columns.index("ZHX2报文内容")
                content = self.model.item(row, content_idx).text()
                if content:
                    detail_content += "ZHX2报文内容:\n"
                    lines = content.split("; ")
                    for i, line in enumerate(lines):
                        detail_content += f"匹配 {i+1}: {line}\n"
            
            # 更新详情面板
            self.update_detail_panel(detail_content)
            self.logger.debug(f"用户选择了第{row}行，更新详情面板")
    
    def update_detail_panel(self, content):
        # 清空详情面板
        self.detail_text.clear()
        
        # 如果有内容，格式化显示
        if content:
            self.detail_text.append(content)
    
    def export_excel(self):
        if self.current_data is None:
            self.statusBar().showMessage("请先打开并处理一个Excel文件")
            self.logger.warning("用户尝试导出Excel文件，但没有打开或处理任何文件")
            return
            
        try:
            # 获取原始文件名
            if hasattr(self, 'original_file_path'):
                base_name = os.path.basename(self.original_file_path)
                file_name, ext = os.path.splitext(base_name)
                default_name = f"{file_name}_处理后{ext}"
            else:
                default_name = "处理后的Excel.xlsx"
                
            # 构建默认文件路径
            default_path = os.path.join(self.last_dir, default_name)
            
            # 打开保存文件对话框
            options = QFileDialog.Options()
            file_path, _ = QFileDialog.getSaveFileName(
                self, "保存Excel文件", default_path, 
                "Excel Files (*.xlsx *.xls);;All Files (*)", options=options
            )
            
            if file_path:
                # 保存文件
                self.current_data.to_excel(file_path, index=False)
                self.statusBar().showMessage(f"已成功导出到: {file_path}")
                self.logger.info(f"成功导出Excel文件到: {file_path}")
                
        except Exception as e:
            self.statusBar().showMessage(f"导出失败: {str(e)}")
            self.logger.error(f"导出Excel文件失败: {str(e)}")
    
    def load_config(self):
        try:
            if os.path.exists(self.config_file):
                self.logger.info(f"加载配置文件: {self.config_file}")
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            self.logger.info(f"配置文件不存在: {self.config_file}")
            return {}
        except Exception as e:
            error_msg = f"读取配置文件失败: {str(e)}"
            print(error_msg)
            self.logger.error(error_msg)
            return {}
            
    def save_config(self):
        try:
            config = {
                'last_dir': self.last_dir,
                'selected_columns': self.selected_columns
            }
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=4)
            self.logger.info(f"保存配置文件: {self.config_file}")
        except Exception as e:
            error_msg = f"保存配置文件失败: {str(e)}"
            print(error_msg)
            self.logger.error(error_msg)

    def import_sita_data_source(self):
        if self.current_data is None:
            self.statusBar().showMessage("请先打开一个Excel文件")
            self.logger.warning("用户尝试导入SITA数据源，但没有打开Excel文件")
            return
            
        # 检查主数据中是否有FEXD和FLNO列
        if 'FEXD' not in self.current_columns or 'FLNO' not in self.current_columns:
            self.statusBar().showMessage("Excel文件中缺少FEXD或FLNO列")
            self.logger.warning("用户尝试导入SITA数据源，但Excel文件中缺少FEXD或FLNO列")
            return
            
        # 打开文件对话框
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(
            self, "打开SITA数据源文件", self.last_dir if self.last_dir else "", 
            "Excel Files (*.xlsx *.xls);;All Files (*)", options=options
        )
        
        if file_path:
            try:
                self.logger.info(f"用户选择导入SITA数据源文件: {file_path}")
                
                # 读取SITA数据源Excel文件
                self.sita_data = pd.read_excel(file_path)
                
                # 确保SITA数据源中也有FEXD和FLNO列
                if 'FEXD' not in self.sita_data.columns or 'FLNO' not in self.sita_data.columns:
                    self.statusBar().showMessage("SITA数据源文件中缺少FEXD或FLNO列")
                    self.logger.error("SITA数据源文件中缺少FEXD或FLNO列")
                    return
                
                # 显示导入成功
                self.statusBar().showMessage(f"已成功导入SITA数据源: {os.path.basename(file_path)}")
                
                # 确认是否立即开始匹配
                reply = QMessageBox.question(
                    self, '确认', 
                    '是否立即开始使用SITA数据源匹配主表数据？',
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
                )
                
                if reply == QMessageBox.Yes:
                    self.match_sita_data_source()
                    
            except Exception as e:
                self.statusBar().showMessage(f"读取SITA数据源失败: {str(e)}")
                self.logger.error(f"读取SITA数据源失败: {str(e)}")
    
    def match_sita_data_source(self):
        if self.current_data is None or self.sita_data is None:
            self.statusBar().showMessage("请先打开Excel文件并导入SITA数据源")
            self.logger.warning("用户尝试匹配SITA数据源，但缺少必要的数据")
            return
            
        # 显示进度条
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        self.statusBar().showMessage("正在匹配SITA数据源...")
        self.logger.info("开始匹配SITA数据源")
        
        # 创建并启动匹配线程
        self.sita_data_matcher = SitaDataSourceMatcherThread(
            self.current_data, 
            self.sita_data,
            'FEXD',
            'FLNO',
            self.logger
        )
        self.sita_data_matcher.progress_updated.connect(self.update_progress)
        self.sita_data_matcher.matching_finished.connect(self.on_sita_data_matching_finished)
        self.sita_data_matcher.matching_failed.connect(self.on_sita_data_matching_failed)
        self.sita_data_matcher.start()
    
    def on_sita_data_matching_finished(self):
        # 隐藏进度条
        self.progress_bar.hide()
        
        # 更新列列表
        self.current_columns = self.current_data.columns.tolist()
        
        if "sita数据源明细" not in self.selected_columns:
            self.selected_columns.append("sita数据源明细")
            
        # 显示更新后的数据
        self.display_selected_columns()
        
        self.statusBar().showMessage("已完成SITA数据源匹配")
        self.logger.info("完成SITA数据源匹配")
    
    def on_sita_data_matching_failed(self, error_msg):
        # 隐藏进度条
        self.progress_bar.hide()
        
        # 显示错误信息
        self.statusBar().showMessage(f"SITA数据源匹配失败: {error_msg}")
        self.logger.error(f"SITA数据源匹配失败: {error_msg}")
    
    def closeEvent(self, event):
        self.logger.info("应用程序关闭")
        event.accept()

if __name__ == '__main__':
    # 设置中文字体
    font = QFont("SimHei")
    
    app = QApplication(sys.argv)
    app.setFont(font)  # 设置应用程序字体
    
    # 初始化日志
    logger = setup_logger()
    
    window = ExcelViewer(logger)
    window.show()
    sys.exit(app.exec_())