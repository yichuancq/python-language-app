import sys
import os
import re
import pandas as pd
import logging
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTableWidget, QTableWidgetItem, 
                            QPushButton, QVBoxLayout, QHBoxLayout, QFileDialog, 
                            QWidget, QCheckBox, QHeaderView, QLabel,
                            QMessageBox, QScrollBar, QLineEdit)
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
        
        # 添加水平滚动条
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        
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
            df['表达式'] = df['FLNO'].astype(str) + '.* ' + df['CFNO'].astype(str)
            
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

class ExcelProcessorApp(QMainWindow):
    """Excel表格处理工具主应用"""
    def __init__(self):
        super().__init__()
        self.df = None
        self.message_file_path = ""
        self.messages = []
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
        
        # 导入统计显示
        self.import_stats_label = QLabel('导入: 0/0')
        self.import_stats_label.setAlignment(Qt.AlignCenter)
        self.import_stats_label.setStyleSheet("font-weight: bold; color: #333;")
        main_layout.addWidget(self.import_stats_label)
        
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
                df['表达式'] = df['FLNO'].astype(str) + '.* ' + df['CFNO'].astype(str)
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

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setFont(QFont('SimHei', 10))  # 设置中文字体
    window = ExcelProcessorApp()
    window.show()
    logger.info("应用启动")
    sys.exit(app.exec_())
