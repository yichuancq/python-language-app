import sys
import os
import json
import re
import pandas as pd
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTableView, QVBoxLayout, 
                            QWidget, QAction, QFileDialog, QLabel, QToolBar, 
                            QMenu, QMenuBar, QDialog, QVBoxLayout, QCheckBox, 
                            QPushButton, QListWidget, QListWidgetItem, QProgressBar,
                            QMessageBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QStandardItemModel, QStandardItem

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
    
    def __init__(self, file_path):
        super().__init__()
        self.file_path = file_path
        
    def run(self):
        try:
            # 模拟进度更新
            self.progress_updated.emit(10)
            
            # 读取Excel文件
            df = pd.read_excel(self.file_path)
            
            self.progress_updated.emit(90)
            
            # 获取文件名
            file_name = os.path.basename(self.file_path)
            
            self.progress_updated.emit(100)
            self.loading_finished.emit(df, file_name)
            
        except Exception as e:
            self.loading_failed.emit(str(e))

class SitaMatcherThread(QThread):
    progress_updated = pyqtSignal(int)
    matching_finished = pyqtSignal()
    matching_failed = pyqtSignal(str)
    
    def __init__(self, excel_data, regex_column, sita_text):
        super().__init__()
        self.excel_data = excel_data
        self.regex_column = regex_column
        self.sita_text = sita_text
        self.result_column = []
        
    def run(self):
        try:
            total_rows = len(self.excel_data)
            
            for i, row in self.excel_data.iterrows():
                # 获取正则表达式
                regex_pattern = str(row[self.regex_column])
                
                # 在SITA报文中查找匹配
                if re.search(regex_pattern, self.sita_text, re.MULTILINE):
                    self.result_column.append("有匹配报文")
                else:
                    self.result_column.append("无sita报文")
                
                # 更新进度
                progress = int((i + 1) / total_rows * 100)
                self.progress_updated.emit(progress)
            
            # 添加结果列到数据
            self.excel_data["是否有报文"] = self.result_column
            self.matching_finished.emit()
            
        except Exception as e:
            self.matching_failed.emit(str(e))

class ExcelViewer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config_file = os.path.join(os.path.expanduser("~"), ".excel_viewer_config.json")
        self.config = self.load_config()
        self.last_dir = self.config.get('last_dir', '')
        self.selected_columns = self.config.get('selected_columns', [])
        self.current_data = None
        self.current_columns = []
        self.excel_loader = None
        self.sita_matcher = None
        
        self.initUI()
        
    def initUI(self):
        # 设置窗口标题和大小
        self.setWindowTitle('Excel Viewer')
        self.setGeometry(100, 100, 800, 600)
        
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
        self.main_layout.addWidget(self.table_view)
        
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
        
        # 添加导出Excel动作
        export_action = QAction("导出Excel", self)
        export_action.triggered.connect(self.export_excel)
        self.toolbar.addAction(export_action)
        
        # 添加路径标签
        self.path_label = QLabel("未选择文件")
        self.toolbar.addWidget(self.path_label)
        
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
            self.load_excel_async(file_path)
            
    def load_excel_async(self, file_path):
        # 显示进度条
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        self.statusBar().showMessage(f"正在加载: {os.path.basename(file_path)}")
        
        # 创建并启动加载线程
        self.excel_loader = ExcelLoaderThread(file_path)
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
        if not self.selected_columns or set(self.selected_columns).issubset(set(self.current_columns)):
            self.selected_columns = self.current_columns
        else:
            # 过滤掉不存在的列
            self.selected_columns = [col for col in self.selected_columns if col in self.current_columns]
            # 如果过滤后没有列，则使用所有列
            if not self.selected_columns:
                self.selected_columns = self.current_columns
        
        # 显示选定的列
        self.display_selected_columns()
        
        # 更新UI状态
        self.path_label.setText(self.original_file_path)
        self.statusBar().showMessage(f"已加载: {file_name}")
        self.save_config()
        
    def on_excel_load_failed(self, error_msg):
        # 隐藏进度条
        self.progress_bar.hide()
        
        # 显示错误信息
        self.statusBar().showMessage(f"加载失败: {error_msg}")
        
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
            
            # 填充表格数据
            for row_idx, row_data in df_display.iterrows():
                items = []
                for col_idx, value in enumerate(row_data):
                    item = QStandardItem(str(value))
                    item.setTextAlignment(Qt.AlignCenter)
                    items.append(item)
                self.model.appendRow(items)
                
            # 调整列宽以适应内容
            self.table_view.resizeColumnsToContents()
    
    def select_columns(self):
        if self.current_columns:
            dialog = ColumnSelectorDialog(self.current_columns, self.selected_columns, self)
            if dialog.exec_():
                self.selected_columns = dialog.get_selected_columns()
                self.display_selected_columns()
                self.save_config()
    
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
    
    def combine_flno_cfno(self):
        if self.current_data is None:
            self.statusBar().showMessage("请先打开一个Excel文件")
            return
            
        if 'FLNO' not in self.current_columns or 'CFNO' not in self.current_columns:
            self.statusBar().showMessage("Excel文件中缺少FLNO或CFNO列")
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
    
    def import_sita_message(self):
        if self.current_data is None:
            self.statusBar().showMessage("请先打开一个Excel文件")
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
                # 读取SITA报文内容
                with open(file_path, 'r', encoding='utf-8') as f:
                    sita_text = f.read()
                    
                # 执行匹配
                self.match_sita_message(sita_text)
                
            except Exception as e:
                self.statusBar().showMessage(f"读取SITA报文失败: {str(e)}")
    
    def match_sita_message(self, sita_text):
        # 显示进度条
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        self.statusBar().showMessage("正在匹配SITA报文...")
        
        # 创建并启动匹配线程
        self.sita_matcher = SitaMatcherThread(self.current_data, '正则表达式', sita_text)
        self.sita_matcher.progress_updated.connect(self.update_progress)
        self.sita_matcher.matching_finished.connect(self.on_sita_matching_finished)
        self.sita_matcher.matching_failed.connect(self.on_sita_matching_failed)
        self.sita_matcher.start()
    
    def on_sita_matching_finished(self):
        # 隐藏进度条
        self.progress_bar.hide()
        
        # 更新列列表
        self.current_columns = self.current_data.columns.tolist()
        
        # 如果之前没有选择"是否有报文"列，则添加它
        if '是否有报文' not in self.selected_columns:
            self.selected_columns.append('是否有报文')
            
        # 显示更新后的数据
        self.display_selected_columns()
        
        self.statusBar().showMessage("已完成SITA报文匹配")
    
    def on_sita_matching_failed(self, error_msg):
        # 隐藏进度条
        self.progress_bar.hide()
        
        # 显示错误信息
        self.statusBar().showMessage(f"SITA报文匹配失败: {error_msg}")
    
    def export_excel(self):
        if self.current_data is None:
            self.statusBar().showMessage("请先打开并处理一个Excel文件")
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
                
        except Exception as e:
            self.statusBar().showMessage(f"导出失败: {str(e)}")
    
    def load_config(self):
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    return json.load(f)
            return {}
        except Exception as e:
            print(f"读取配置文件失败: {e}")
            return {}
            
    def save_config(self):
        try:
            config = {
                'last_dir': self.last_dir,
                'selected_columns': self.selected_columns
            }
            with open(self.config_file, 'w') as f:
                json.dump(config, f)
        except Exception as e:
            print(f"保存配置文件失败: {e}")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = ExcelViewer()
    window.show()
    sys.exit(app.exec_())

#  打开包含 FLNO 和 CFNO 列的 Excel 文件
# 点击 "处理"->"组合 FLNO 和 CFNO 列" 生成正则表达式列
# 点击 "导入 SITA 报文" 按钮，选择 SITA 报文文本文件
# 程序会自动用正则表达式匹配报文中的行
# 匹配完成后，Excel 中会添加 "是否有报文" 列，显示匹配结果
# 可以导出处理后的 Excel 文件保存结果