import sys
import os
import json
import pandas as pd
import logging
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTableView, QVBoxLayout, 
                            QWidget, QAction, QFileDialog, QLabel, QToolBar, 
                            QMenu, QMenuBar, QDialog, QVBoxLayout, QCheckBox, 
                            QPushButton, QListWidget, QListWidgetItem, QProgressBar,
                            QMessageBox, QTextEdit, QDialogButtonBox, QSplitter, QLineEdit, QComboBox)
from PyQt5.QtCore import Qt, QThread
from PyQt5.QtGui import QStandardItemModel, QStandardItem, QFont
import re
# 导入其他模块
from data_processing import DataProcessor
from message_matching import MessageMatcher
from data_source_matching import DataSourceMatcher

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

class DataSourceMatchDialog(QDialog):
    def __init__(self, columns, parent=None):
        super().__init__(parent)
        self.setWindowTitle("选择匹配列")
        self.resize(400, 200)
        
        self.layout = QVBoxLayout(self)
        
        self.fexd_label = QLabel("选择FEXD列:")
        self.layout.addWidget(self.fexd_label)
        
        self.fexd_combo = QComboBox()
        self.fexd_combo.addItems(columns)
        if "FEXD" in columns:
            self.fexd_combo.setCurrentText("FEXD")
        self.layout.addWidget(self.fexd_combo)
        
        self.flno_label = QLabel("选择FLNO列:")
        self.layout.addWidget(self.flno_label)
        
        self.flno_combo = QComboBox()
        self.flno_combo.addItems(columns)
        if "FLNO" in columns:
            self.flno_combo.setCurrentText("FLNO")
        self.layout.addWidget(self.flno_combo)
        
        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        self.layout.addWidget(self.button_box)
        
    def get_selected_columns(self):
        return self.fexd_combo.currentText(), self.flno_combo.currentText()

class ExcelViewer(QMainWindow):
    def __init__(self, logger):
        super().__init__()
        self.logger = logger
        self.logger.info("应用程序启动")
        
        # 配置文件路径
        self.config_file = os.path.join(os.getcwd(), "excel_viewer_config.json")
        self.logger.info(f"配置文件路径: {self.config_file}")
        
        self.config = self.load_config()
        self.last_dir = self.config.get('last_dir', '')
        self.selected_columns = self.config.get('selected_columns', [])
        self.current_data = None
        self.current_columns = []
        self.data_processor = DataProcessor(self.logger)
        self.message_matcher = MessageMatcher(self.logger)
        self.data_source_matcher = DataSourceMatcher(self.logger)
        self.sita_text = None
        self.zhx1_text = None
        self.zhx2_text = None
        self.sita_data = None
        self.zhx1_data = None
        self.zhx2_data = None
        
        # 线程管理
        self.running_threads = []
        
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
        
        import_zhx1_data_action = QAction('导入ZHX1数据源', self)
        import_zhx1_data_action.triggered.connect(self.import_zhx1_data_source)
        file_menu.addAction(import_zhx1_data_action)
        
        import_zhx2_data_action = QAction('导入ZHX2数据源', self)
        import_zhx2_data_action.triggered.connect(self.import_zhx2_data_source)
        file_menu.addAction(import_zhx2_data_action)
        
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
        
        match_all_data_sources_action = QAction('匹配所有数据源', self)
        match_all_data_sources_action.triggered.connect(self.match_all_data_sources)
        process_menu.addAction(match_all_data_sources_action)
        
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
        
        # 添加导入ZHX1数据源动作
        import_zhx1_data_action = QAction("导入ZHX1数据源", self)
        import_zhx1_data_action.triggered.connect(self.import_zhx1_data_source)
        self.toolbar.addAction(import_zhx1_data_action)
        
        # 添加导入ZHX2数据源动作
        import_zhx2_data_action = QAction("导入ZHX2数据源", self)
        import_zhx2_data_action.triggered.connect(self.import_zhx2_data_source)
        self.toolbar.addAction(import_zhx2_data_action)
        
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
        # 取消所有正在运行的线程
        self.cancel_running_threads()
        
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
            self.load_excel(file_path)
            
    def load_excel(self, file_path):
        try:
            # 显示进度条
            self.progress_bar.show()
            self.progress_bar.setValue(0)
            self.statusBar().showMessage(f"正在加载: {os.path.basename(file_path)}")
            
            # 使用数据处理器加载Excel
            df = self.data_processor.load_excel(file_path, self.progress_bar)
            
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
            self.statusBar().showMessage(f"已加载: {os.path.basename(file_path)}")
            self.save_config()
            self.logger.info(f"成功加载并显示Excel文件: {os.path.basename(file_path)}")
            
        except Exception as e:
            self.statusBar().showMessage(f"加载失败: {str(e)}")
            self.logger.error(f"Excel加载失败: {str(e)}")
        finally:
            # 隐藏进度条
            self.progress_bar.hide()
    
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
            zhx1_detail_col_idx = -1
            zhx2_detail_col_idx = -1
            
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
            if "sita数据源明细" in self.selected_columns:
                sita_detail_col_idx = self.selected_columns.index("sita数据源明细")
            if "zhx1数据源明细" in self.selected_columns:
                zhx1_detail_col_idx = self.selected_columns.index("zhx1数据源明细")
            if "zhx2数据源明细" in self.selected_columns:
                zhx2_detail_col_idx = self.selected_columns.index("zhx2数据源明细")
            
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
    
    def combine_flno_cfno(self):
        # 取消所有正在运行的线程
        self.cancel_running_threads()
        
        if self.current_data is None:
            self.statusBar().showMessage("请先打开一个Excel文件")
            self.logger.warning("用户尝试组合FLNO和CFNO列，但没有打开Excel文件")
            return
            
        if 'FLNO' not in self.current_columns or 'CFNO' not in self.current_columns:
            self.statusBar().showMessage("Excel文件中缺少FLNO或CFNO列")
            self.logger.warning("用户尝试组合FLNO和CFNO列，但Excel文件中缺少这些列")
            return
            
        # 使用数据处理器组合FLNO和CFNO列
        self.current_data = self.data_processor.combine_flno_cfno(self.current_data)
        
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
        # 取消所有正在运行的线程
        self.cancel_running_threads()
        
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
                    
                # 执行匹配
                self.match_sita_message(sita_text)
                
            except Exception as e:
                self.statusBar().showMessage(f"读取SITA报文失败: {str(e)}")
                self.logger.error(f"读取SITA报文失败: {str(e)}")
    
    def import_zhx1_message(self):
        # 取消所有正在运行的线程
        self.cancel_running_threads()
        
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
                    
                # 执行匹配
                self.match_zhx1_message(zhx1_text)
                
            except Exception as e:
                self.statusBar().showMessage(f"读取ZHX1报文失败: {str(e)}")
                self.logger.error(f"读取ZHX1报文失败: {str(e)}")
    
    def import_zhx2_message(self):
        # 取消所有正在运行的线程
        self.cancel_running_threads()
        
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
                    
                # 执行匹配
                self.match_zhx2_message(zhx2_text)
                
            except Exception as e:
                self.statusBar().showMessage(f"读取ZHX2报文失败: {str(e)}")
                self.logger.error(f"读取ZHX2报文失败: {str(e)}")
    
    def match_sita_message(self, sita_text):
        # 显示进度条
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        self.statusBar().showMessage("正在匹配SITA报文...")
        self.logger.info("开始匹配SITA报文")
        
        # 获取"是否有报文"和"报文内容"列的索引
        status_col_idx = self.selected_columns.index("是否有报文") if "是否有报文" in self.selected_columns else -1
        content_col_idx = self.selected_columns.index("报文内容") if "报文内容" in self.selected_columns else -1
        
        # 创建并启动匹配线程
        thread = self.message_matcher.create_sita_matcher_thread(self.current_data, '正则表达式', sita_text)
        thread.progress_updated.connect(self.update_progress)
        thread.row_matched.connect(lambda row_idx, status, content: self.update_match_result(
            row_idx, status, content, status_col_idx, content_col_idx, Qt.green))
        thread.finished.connect(self.on_match_finished)
        thread.finished.connect(lambda: self.remove_running_thread(thread))  # 线程完成后从列表中移除
        self.running_threads.append(thread)  # 添加到运行线程列表
        thread.start()
    
    def match_zhx1_message(self, zhx1_text):
        # 显示进度条
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        self.statusBar().showMessage("正在匹配ZHX1报文...")
        self.logger.info("开始匹配ZHX1报文")
        
        # 获取"是否有ZHX1报文"和"ZHX1报文内容"列的索引
        status_col_idx = self.selected_columns.index("是否有ZHX1报文") if "是否有ZHX1报文" in self.selected_columns else -1
        content_col_idx = self.selected_columns.index("ZHX1报文内容") if "ZHX1报文内容" in self.selected_columns else -1
        
        # 创建并启动匹配线程
        thread = self.message_matcher.create_zhx1_matcher_thread(self.current_data, '正则表达式', zhx1_text)
        thread.progress_updated.connect(self.update_progress)
        thread.row_matched.connect(lambda row_idx, status, content: self.update_match_result(
            row_idx, status, content, status_col_idx, content_col_idx, Qt.blue))
        thread.finished.connect(self.on_match_finished)
        thread.finished.connect(lambda: self.remove_running_thread(thread))  # 线程完成后从列表中移除
        self.running_threads.append(thread)  # 添加到运行线程列表
        thread.start()
    
    def match_zhx2_message(self, zhx2_text):
        # 显示进度条
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        self.statusBar().showMessage("正在匹配ZHX2报文...")
        self.logger.info("开始匹配ZHX2报文")
        
        # 获取"是否有ZHX2报文"和"ZHX2报文内容"列的索引
        status_col_idx = self.selected_columns.index("是否有ZHX2报文") if "是否有ZHX2报文" in self.selected_columns else -1
        content_col_idx = self.selected_columns.index("ZHX2报文内容") if "ZHX2报文内容" in self.selected_columns else -1
        
        # 创建并启动匹配线程
        thread = self.message_matcher.create_zhx2_matcher_thread(self.current_data, '正则表达式', zhx2_text)
        thread.progress_updated.connect(self.update_progress)
        thread.row_matched.connect(lambda row_idx, status, content: self.update_match_result(
            row_idx, status, content, status_col_idx, content_col_idx, Qt.magenta))
        thread.finished.connect(self.on_match_finished)
        thread.finished.connect(lambda: self.remove_running_thread(thread))  # 线程完成后从列表中移除
        self.running_threads.append(thread)  # 添加到运行线程列表
        thread.start()
    
    def update_progress(self, progress):
        """更新进度条的值"""
        self.progress_bar.setValue(progress)
    
    def update_match_result(self, row_idx, status, content, status_col_idx, content_col_idx, color):
        # 更新状态列
        if status_col_idx >= 0:
            self.current_data.at[row_idx, self.selected_columns[status_col_idx]] = status
            # 更新表格显示
            if 0 <= row_idx < self.model.rowCount():
                item = QStandardItem(status)
                item.setTextAlignment(Qt.AlignCenter)
                item.setBackground(color)
                self.model.setItem(row_idx, status_col_idx, item)
        
        # 更新内容列
        if content_col_idx >= 0:
            self.current_data.at[row_idx, self.selected_columns[content_col_idx]] = content
            # 更新表格显示
            if 0 <= row_idx < self.model.rowCount():
                item = QStandardItem(content)
                item.setTextAlignment(Qt.AlignCenter)
                self.model.setItem(row_idx, content_col_idx, item)
    
    def on_match_finished(self):
        if not self.running_threads:
            self.progress_bar.hide()
            self.statusBar().showMessage("匹配完成")
            self.logger.info("报文匹配完成")
    
    def on_row_selected(self, selected, deselected):
        if selected.indexes():
            # 获取选中的行
            indexes = selected.indexes()
            if indexes:
                row = indexes[0].row()
                
                # 获取报文内容
                content = ""
                if "报文内容" in self.current_columns:
                    content += f"SITA报文内容:\n{self.current_data.at[row, '报文内容']}\n\n"
                if "ZHX1报文内容" in self.current_columns:
                    content += f"ZHX1报文内容:\n{self.current_data.at[row, 'ZHX1报文内容']}\n\n"
                if "ZHX2报文内容" in self.current_columns:
                    content += f"ZHX2报文内容:\n{self.current_data.at[row, 'ZHX2报文内容']}\n\n"
                
                # 更新详情面板
                self.detail_text.setText(content)
    
    def match_all_messages(self):
        # 取消所有正在运行的线程
        self.cancel_running_threads()
        
        if self.current_data is None:
            self.statusBar().showMessage("请先打开一个Excel文件")
            self.logger.warning("用户尝试匹配所有报文，但没有打开Excel文件")
            return
            
        if '正则表达式' not in self.current_columns:
            self.statusBar().showMessage("请先组合FLNO和CFNO列生成正则表达式")
            self.logger.warning("用户尝试匹配所有报文，但Excel文件中没有正则表达式列")
            return
            
        if self.sita_text is None and self.zhx1_text is None and self.zhx2_text is None:
            self.statusBar().showMessage("请先导入至少一种报文")
            self.logger.warning("用户尝试匹配所有报文，但没有导入任何报文")
            return
            
        # 重置所有报文匹配状态
        if "是否有报文" in self.current_columns:
            self.current_data["是否有报文"] = ""
        if "报文内容" in self.current_columns:
            self.current_data["报文内容"] = ""
        if "是否有ZHX1报文" in self.current_columns:
            self.current_data["是否有ZHX1报文"] = ""
        if "ZHX1报文内容" in self.current_columns:
            self.current_data["ZHX1报文内容"] = ""
        if "是否有ZHX2报文" in self.current_columns:
            self.current_data["是否有ZHX2报文"] = ""
        if "ZHX2报文内容" in self.current_columns:
            self.current_data["ZHX2报文内容"] = ""
            
        # 更新表格显示
        self.display_selected_columns()
            
        # 依次匹配各种报文
        if self.sita_text is not None:
            self.match_sita_message(self.sita_text)
        if self.zhx1_text is not None:
            self.match_zhx1_message(self.zhx1_text)
        if self.zhx2_text is not None:
            self.match_zhx2_message(self.zhx2_text)
            
        self.statusBar().showMessage("开始匹配所有报文...")
        self.logger.info("开始匹配所有报文")
    
    def import_sita_data_source(self):
        # 取消所有正在运行的线程
        self.cancel_running_threads()
        
        if self.current_data is None:
            self.statusBar().showMessage("请先打开一个Excel文件")
            self.logger.warning("用户尝试导入SITA数据源，但没有打开Excel文件")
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
                # 读取SITA数据源
                sita_df = pd.read_excel(file_path)
                
                # 保存SITA数据源
                self.sita_data = sita_df
                
                # 显示数据源列
                self.logger.info(f"SITA数据源列: {', '.join(sita_df.columns.tolist())}")
                
                # 打开匹配列选择对话框
                dialog = DataSourceMatchDialog(sita_df.columns.tolist(), self)
                if dialog.exec_():
                    fexd_col, flno_col = dialog.get_selected_columns()
                    self.logger.info(f"用户选择SITA数据源匹配列: FEXD={fexd_col}, FLNO={flno_col}")
                    
                    # 确保主数据中存在FEXD和FLNO列
                    if fexd_col not in self.current_columns or flno_col not in self.current_columns:
                        self.statusBar().showMessage(f"主数据中缺少必要的列: {fexd_col}或{flno_col}")
                        self.logger.error(f"主数据中缺少必要的列: {fexd_col}或{flno_col}")
                        return
                        
                    # 确保数据中存在"sita数据源明细"列
                    if "sita数据源明细" not in self.current_columns:
                        self.current_data["sita数据源明细"] = ""
                        self.current_columns.append("sita数据源明细")
                        if "sita数据源明细" not in self.selected_columns:
                            self.selected_columns.append("sita数据源明细")
                            
                    # 更新表格显示新列
                    self.display_selected_columns()
                    
                    # 执行匹配
                    self.match_sita_data_source(fexd_col, flno_col)
                
            except Exception as e:
                self.statusBar().showMessage(f"读取SITA数据源失败: {str(e)}")
                self.logger.error(f"读取SITA数据源失败: {str(e)}")
    
    def import_zhx1_data_source(self):
        # 取消所有正在运行的线程
        self.cancel_running_threads()
        
        if self.current_data is None:
            self.statusBar().showMessage("请先打开一个Excel文件")
            self.logger.warning("用户尝试导入ZHX1数据源，但没有打开Excel文件")
            return
            
        # 打开文件对话框
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(
            self, "打开ZHX1数据源文件", self.last_dir if self.last_dir else "", 
            "Excel Files (*.xlsx *.xls);;All Files (*)", options=options
        )
        
        if file_path:
            try:
                self.logger.info(f"用户选择导入ZHX1数据源文件: {file_path}")
                # 读取ZHX1数据源
                zhx1_df = pd.read_excel(file_path)
                
                # 保存ZHX1数据源
                self.zhx1_data = zhx1_df
                
                # 显示数据源列
                self.logger.info(f"ZHX1数据源列: {', '.join(zhx1_df.columns.tolist())}")
                
                # 打开匹配列选择对话框
                dialog = DataSourceMatchDialog(zhx1_df.columns.tolist(), self)
                if dialog.exec_():
                    fexd_col, flno_col = dialog.get_selected_columns()
                    self.logger.info(f"用户选择ZHX1数据源匹配列: FEXD={fexd_col}, FLNO={flno_col}")
                    
                    # 确保主数据中存在FEXD和FLNO列
                    if fexd_col not in self.current_columns or flno_col not in self.current_columns:
                        self.statusBar().showMessage(f"主数据中缺少必要的列: {fexd_col}或{flno_col}")
                        self.logger.error(f"主数据中缺少必要的列: {fexd_col}或{flno_col}")
                        return
                        
                    # 确保数据中存在"zhx1数据源明细"列
                    if "zhx1数据源明细" not in self.current_columns:
                        self.current_data["zhx1数据源明细"] = ""
                        self.current_columns.append("zhx1数据源明细")
                        if "zhx1数据源明细" not in self.selected_columns:
                            self.selected_columns.append("zhx1数据源明细")
                            
                    # 更新表格显示新列
                    self.display_selected_columns()
                    
                    # 执行匹配
                    self.match_zhx1_data_source(fexd_col, flno_col)
                
            except Exception as e:
                self.statusBar().showMessage(f"读取ZHX1数据源失败: {str(e)}")
                self.logger.error(f"读取ZHX1数据源失败: {str(e)}")
    
    def import_zhx2_data_source(self):
        # 取消所有正在运行的线程
        self.cancel_running_threads()
        
        if self.current_data is None:
            self.statusBar().showMessage("请先打开一个Excel文件")
            self.logger.warning("用户尝试导入ZHX2数据源，但没有打开Excel文件")
            return
            
        # 打开文件对话框
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(
            self, "打开ZHX2数据源文件", self.last_dir if self.last_dir else "", 
            "Excel Files (*.xlsx *.xls);;All Files (*)", options=options
        )
        
        if file_path:
            try:
                self.logger.info(f"用户选择导入ZHX2数据源文件: {file_path}")
                # 读取ZHX2数据源
                zhx2_df = pd.read_excel(file_path)
                
                # 保存ZHX2数据源
                self.zhx2_data = zhx2_df
                
                # 显示数据源列
                self.logger.info(f"ZHX2数据源列: {', '.join(zhx2_df.columns.tolist())}")
                
                # 打开匹配列选择对话框
                dialog = DataSourceMatchDialog(zhx2_df.columns.tolist(), self)
                if dialog.exec_():
                    fexd_col, flno_col = dialog.get_selected_columns()
                    self.logger.info(f"用户选择ZHX2数据源匹配列: FEXD={fexd_col}, FLNO={flno_col}")
                    
                    # 确保主数据中存在FEXD和FLNO列
                    if fexd_col not in self.current_columns or flno_col not in self.current_columns:
                        self.statusBar().showMessage(f"主数据中缺少必要的列: {fexd_col}或{flno_col}")
                        self.logger.error(f"主数据中缺少必要的列: {fexd_col}或{flno_col}")
                        return
                        
                    # 确保数据中存在"zhx2数据源明细"列
                    if "zhx2数据源明细" not in self.current_columns:
                        self.current_data["zhx2数据源明细"] = ""
                        self.current_columns.append("zhx2数据源明细")
                        if "zhx2数据源明细" not in self.selected_columns:
                            self.selected_columns.append("zhx2数据源明细")
                            
                    # 更新表格显示新列
                    self.display_selected_columns()
                    
                    # 执行匹配
                    self.match_zhx2_data_source(fexd_col, flno_col)
                
            except Exception as e:
                self.statusBar().showMessage(f"读取ZHX2数据源失败: {str(e)}")
                self.logger.error(f"读取ZHX2数据源失败: {str(e)}")
    
    def match_sita_data_source(self, main_fexd_col, main_flno_col):
        if self.current_data is None or self.sita_data is None:
            return
            
        # 显示进度条
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        self.statusBar().showMessage("正在匹配SITA数据源...")
        self.logger.info("开始匹配SITA数据源")
        
        # 获取"sita数据源明细"列的索引
        detail_col_idx = self.selected_columns.index("sita数据源明细") if "sita数据源明细" in self.selected_columns else -1
        
        # 创建并启动匹配线程
        thread = self.data_source_matcher.create_sita_matcher_thread(
            self.current_data, self.sita_data, main_fexd_col, main_flno_col)
        thread.progress_updated.connect(self.update_progress)
        thread.finished.connect(lambda: self.on_data_source_match_finished("SITA"))
        thread.matching_finished.connect(lambda: self.on_data_source_match_finished("SITA"))
        thread.matching_failed.connect(lambda msg: self.on_data_source_match_failed("SITA", msg))
        thread.finished.connect(lambda: self.remove_running_thread(thread))  # 线程完成后从列表中移除
        self.running_threads.append(thread)  # 添加到运行线程列表
        thread.start()
    
    def match_zhx1_data_source(self, main_fexd_col, main_flno_col):
        if self.current_data is None or self.zhx1_data is None:
            return
            
        # 显示进度条
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        self.statusBar().showMessage("正在匹配ZHX1数据源...")
        self.logger.info("开始匹配ZHX1数据源")
        
        # 获取"zhx1数据源明细"列的索引
        detail_col_idx = self.selected_columns.index("zhx1数据源明细") if "zhx1数据源明细" in self.selected_columns else -1
        
        # 创建并启动匹配线程
        thread = self.data_source_matcher.create_zhx1_matcher_thread(
            self.current_data, self.zhx1_data, main_fexd_col, main_flno_col)
        thread.progress_updated.connect(self.update_progress)
        thread.finished.connect(lambda: self.on_data_source_match_finished("ZHX1"))
        thread.matching_finished.connect(lambda: self.on_data_source_match_finished("ZHX1"))
        thread.matching_failed.connect(lambda msg: self.on_data_source_match_failed("ZHX1", msg))
        thread.finished.connect(lambda: self.remove_running_thread(thread))  # 线程完成后从列表中移除
        self.running_threads.append(thread)  # 添加到运行线程列表
        thread.start()
    
    def match_zhx2_data_source(self, main_fexd_col, main_flno_col):
        if self.current_data is None or self.zhx2_data is None:
            return
            
        # 显示进度条
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        self.statusBar().showMessage("正在匹配ZHX2数据源...")
        self.logger.info("开始匹配ZHX2数据源")
        
        # 获取"zhx2数据源明细"列的索引
        detail_col_idx = self.selected_columns.index("zhx2数据源明细") if "zhx2数据源明细" in self.selected_columns else -1
        
        # 创建并启动匹配线程
        thread = self.data_source_matcher.create_zhx2_matcher_thread(
            self.current_data, self.zhx2_data, main_fexd_col, main_flno_col)
        thread.progress_updated.connect(self.update_progress)
        thread.finished.connect(lambda: self.on_data_source_match_finished("ZHX2"))
        thread.matching_finished.connect(lambda: self.on_data_source_match_finished("ZHX2"))
        thread.matching_failed.connect(lambda msg: self.on_data_source_match_failed("ZHX2", msg))
        thread.finished.connect(lambda: self.remove_running_thread(thread))  # 线程完成后从列表中移除
        self.running_threads.append(thread)  # 添加到运行线程列表
        thread.start()
    
    def on_data_source_match_finished(self, source_name):
        if not self.running_threads:
            self.progress_bar.hide()
            self.statusBar().showMessage(f"{source_name}数据源匹配完成")
            self.logger.info(f"{source_name}数据源匹配完成")
            
            # 更新表格显示
            self.display_selected_columns()
    
    def on_data_source_match_failed(self, source_name, error_msg):
        self.progress_bar.hide()
        self.statusBar().showMessage(f"{source_name}数据源匹配失败: {error_msg}")
        self.logger.error(f"{source_name}数据源匹配失败: {error_msg}")
    
    def match_all_data_sources(self):
        # 取消所有正在运行的线程
        self.cancel_running_threads()
        
        if self.current_data is None:
            self.statusBar().showMessage("请先打开一个Excel文件")
            self.logger.warning("用户尝试匹配所有数据源，但没有打开Excel文件")
            return
            
        if self.sita_data is None and self.zhx1_data is None and self.zhx2_data is None:
            self.statusBar().showMessage("请先导入至少一种数据源")
            self.logger.warning("用户尝试匹配所有数据源，但没有导入任何数据源")
            return
            
        # 默认使用FEXD和FLNO列作为匹配列
        main_fexd_col = "FEXD" if "FEXD" in self.current_columns else None
        main_flno_col = "FLNO" if "FLNO" in self.current_columns else None
        
        if main_fexd_col is None or main_flno_col is None:
            self.statusBar().showMessage("主数据中缺少FEXD或FLNO列")
            self.logger.error("主数据中缺少FEXD或FLNO列")
            return
            
        # 依次匹配各种数据源
        if self.sita_data is not None:
            self.match_sita_data_source(main_fexd_col, main_flno_col)
        if self.zhx1_data is not None:
            self.match_zhx1_data_source(main_fexd_col, main_flno_col)
        if self.zhx2_data is not None:
            self.match_zhx2_data_source(main_fexd_col, main_flno_col)
            
        self.statusBar().showMessage("开始匹配所有数据源...")
        self.logger.info("开始匹配所有数据源")
    
    def export_excel(self):
        # 取消所有正在运行的线程
        self.cancel_running_threads()
        
        if self.current_data is None:
            self.statusBar().showMessage("没有数据可导出")
            self.logger.warning("用户尝试导出Excel，但没有数据")
            return
            
        # 打开文件对话框
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存Excel文件", self.last_dir if self.last_dir else "", 
            "Excel Files (*.xlsx);;All Files (*)", options=options
        )
        
        if file_path:
            try:
                self.statusBar().showMessage("正在导出Excel...")
                self.logger.info(f"用户选择导出Excel文件: {file_path}")
                
                # 导出Excel
                self.current_data.to_excel(file_path, index=False)
                
                self.statusBar().showMessage(f"成功导出Excel: {os.path.basename(file_path)}")
                self.logger.info(f"成功导出Excel文件: {file_path}")
                
            except Exception as e:
                self.statusBar().showMessage(f"导出Excel失败: {str(e)}")
                self.logger.error(f"导出Excel失败: {str(e)}")
    
    def save_config(self):
        try:
            config = {
                'last_dir': self.last_dir,
                'selected_columns': self.selected_columns
            }
            
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=4)
                
            self.logger.info("配置已保存")
        except Exception as e:
            self.logger.error(f"保存配置失败: {str(e)}")
    
    def load_config(self):
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.logger.info("配置已加载")
                    return config
        except Exception as e:
            self.logger.error(f"加载配置失败: {str(e)}")
            
        return {}
    
    def cancel_running_threads(self):
        """取消所有正在运行的线程"""
        for thread in self.running_threads:
            if thread.isRunning():
                thread.terminate()
                thread.wait()  # 等待线程结束
        self.running_threads = []
    
    def remove_running_thread(self, thread):
        """从运行线程列表中移除指定线程"""
        if thread in self.running_threads:
            self.running_threads.remove(thread)
    
    def closeEvent(self, event):
        """重写关闭事件，确保所有线程结束"""
        self.logger.info("应用程序正在关闭，取消所有运行中的线程...")
        self.cancel_running_threads()
        
        # 保存配置
        self.save_config()
        self.logger.info("应用程序关闭")
        event.accept()

if __name__ == '__main__':
    logger = setup_logger()
    app = QApplication(sys.argv)
    
    # 设置全局字体，确保中文正常显示
    font = QFont("SimHei")  # 使用黑体字体
    app.setFont(font)
    
    viewer = ExcelViewer(logger)
    viewer.show()
    sys.exit(app.exec_())