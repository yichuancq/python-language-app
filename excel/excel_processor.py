import sys
import os
import pandas as pd
import logging
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTableWidget, QTableWidgetItem, 
                            QPushButton, QVBoxLayout, QHBoxLayout, QFileDialog, 
                            QWidget, QProgressBar, QCheckBox, QHeaderView, QLabel)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont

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
    progress_update = pyqtSignal(int)
    data_loaded = pyqtSignal(pd.DataFrame)
    
    def __init__(self, file_path):
        super().__init__()
        self.file_path = file_path
        
    def run(self):
        try:
            # 读取Excel文件
            df = pd.read_excel(self.file_path)
            logger.info(f"成功加载Excel文件: {self.file_path}")
            self.data_loaded.emit(df)
        except Exception as e:
            logger.error(f"加载Excel文件失败: {str(e)}")
            self.data_loaded.emit(None)

class CheckableTableWidget(QTableWidget):
    """自定义表格控件，支持首列复选框和排序功能"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.checkboxes = []  # 存储所有复选框
        self.check_all_state = False  # 全选状态
        
        # 设置表头可点击排序
        self.horizontalHeader().setSortIndicatorShown(True)
        self.horizontalHeader().setSectionsClickable(True)
        self.horizontalHeader().sectionClicked.connect(self.sortByColumn)
        
    def populate_data(self, df):
        """填充数据到表格"""
        self.clear()
        self.checkboxes = []
        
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
        self.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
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

class ExcelProcessorApp(QMainWindow):
    """Excel表格处理工具主应用"""
    def __init__(self):
        super().__init__()
        self.df = None
        self.init_ui()
        
    def init_ui(self):
        """初始化UI界面"""
        self.setWindowTitle('Excel表格处理工具')
        self.setGeometry(100, 100, 1000, 600)
        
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
        
        # 添加按钮布局到主布局
        main_layout.addLayout(button_layout)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_label = QLabel('就绪')
        progress_layout = QHBoxLayout()
        progress_layout.addWidget(self.progress_bar)
        progress_layout.addWidget(self.progress_label)
        main_layout.addLayout(progress_layout)
        
        # 创建表格
        self.table = CheckableTableWidget()
        main_layout.addWidget(self.table)
        
        # 状态栏
        self.statusBar().showMessage('就绪')
        
        logger.info("应用初始化完成")
        
    def load_excel(self):
        """加载Excel文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, '选择Excel文件', '', 'Excel Files (*.xlsx *.xls)'
        )
        
        if file_path:
            self.statusBar().showMessage(f'正在加载: {os.path.basename(file_path)}')
            self.progress_label.setText('正在加载...')
            self.load_button.setEnabled(False)
            
            # 创建并启动加载线程
            self.load_thread = LoadExcelThread(file_path)
            self.load_thread.progress_update.connect(self.update_progress)
            self.load_thread.data_loaded.connect(self.on_data_loaded)
            self.load_thread.start()
            
            logger.info(f"开始加载Excel文件: {file_path}")
            
    def update_progress(self, value):
        """更新进度条"""
        self.progress_bar.setValue(value)
        
    def on_data_loaded(self, df):
        """数据加载完成回调"""
        self.load_button.setEnabled(True)
        
        if df is not None:
            self.df = df
            self.table.populate_data(df)
            self.progress_label.setText(f'已加载 {len(df)} 行数据')
            self.statusBar().showMessage(f'加载完成: {len(df)} 行数据')
        else:
            self.progress_label.setText('加载失败')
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

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setFont(QFont('SimHei', 10))  # 设置中文字体
    window = ExcelProcessorApp()
    window.show()
    logger.info("应用启动")
    sys.exit(app.exec_())
