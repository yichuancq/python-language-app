import sys
import os
import json
import pandas as pd
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTableView, QVBoxLayout, 
                            QWidget, QAction, QFileDialog, QLabel, QToolBar, 
                            QMenu, QMenuBar, QDialog, QVBoxLayout, QCheckBox, 
                            QPushButton, QListWidget, QListWidgetItem)
from PyQt5.QtCore import Qt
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

class ExcelViewer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config_file = os.path.join(os.path.expanduser("~"), ".excel_viewer_config.json")
        self.config = self.load_config()
        self.last_dir = self.config.get('last_dir', '')
        self.selected_columns = self.config.get('selected_columns', [])
        self.current_data = None
        self.current_columns = []
        
        self.initUI()
        
    def initUI(self):
        # 设置窗口标题和大小
        self.setWindowTitle('Excel Viewer')
        self.setGeometry(100, 100, 800, 600)
        
        # 创建中心部件
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)
        
        # 创建菜单栏
        self.create_menu_bar()
        
        # 创建工具栏
        self.create_toolbar()
        
        # 创建表格视图
        self.table_view = QTableView()
        self.model = QStandardItemModel()
        self.table_view.setModel(self.model)
        self.layout.addWidget(self.table_view)
        
        # 状态栏显示
        self.statusBar().showMessage('就绪')
        
    def create_menu_bar(self):
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu('文件')
        
        open_action = QAction('打开', self)
        open_action.triggered.connect(self.open_file)
        file_menu.addAction(open_action)
        
        exit_action = QAction('退出', self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 视图菜单
        view_menu = menubar.addMenu('视图')
        
        columns_action = QAction('选择列', self)
        columns_action.triggered.connect(self.select_columns)
        view_menu.addAction(columns_action)
        
    def create_toolbar(self):
        # 创建工具栏
        self.toolbar = QToolBar("文件")
        self.addToolBar(self.toolbar)
        
        # 添加打开文件动作
        open_action = QAction("打开", self)
        open_action.triggered.connect(self.open_file)
        self.toolbar.addAction(open_action)
        
        # 添加路径标签
        self.path_label = QLabel("未选择文件")
        self.toolbar.addWidget(self.path_label)
        
    def open_file(self):
        # 打开文件对话框
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(
            self, "打开Excel文件", self.last_dir if self.last_dir else "", 
            "Excel Files (*.xlsx *.xls);;All Files (*)", options=options
        )
        
        if file_path:
            self.last_dir = os.path.dirname(file_path)
            self.load_excel(file_path)
            self.path_label.setText(file_path)
            self.statusBar().showMessage(f"已加载: {file_path}")
            self.save_config()
            
    def load_excel(self, file_path):
        try:
            # 读取Excel文件
            self.current_data = pd.read_excel(file_path)
            self.current_columns = self.current_data.columns.tolist()
            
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
            
        except Exception as e:
            self.statusBar().showMessage(f"加载失败: {str(e)}")
    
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