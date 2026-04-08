import os
import sys
import logging
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                             QFileDialog, QTableWidget, QTableWidgetItem, QCheckBox, QHeaderView, QLabel, QMessageBox,
                             QScrollArea, QLabel) 
from PyQt5.QtCore import Qt, QSize, QUrl, pyqtSignal
from PyQt5.QtGui import QDesktopServices, QFont, QCursor

class LinkLabel(QLabel):
    """自定义带点击事件的标签，模仿超链接效果"""
    clicked = pyqtSignal()
    
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setCursor(QCursor(Qt.PointingHandCursor))
        self.setStyleSheet("""
            QLabel {
                color: #1E88E5;
                text-decoration: underline;
                font-size: 14px;
            }
            QLabel:hover {
                color: #0D47A1;
            }
        """)
    
    def mousePressEvent(self, event):
        self.clicked.emit()
        event.accept()

class ImageEncryptionTool(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('图片加密工具')
        self.setGeometry(100, 100, 800, 600)
        self.images = []
        self.encrypted_files = set()  # 记录已加密的文件路径
        self.selected_folder_label = None
        self.init_logger()  # 初始化日志
        self.init_ui()

    def init_logger(self):
        # 配置日志
        logger = logging.getLogger('image_encryption')
        logger.setLevel(logging.INFO)
        
        # 创建文件处理器
        file_handler = logging.FileHandler('Image_encryption.log', encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        
        # 创建格式化器并添加到处理器
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        
        # 添加处理器到logger
        if not logger.handlers:
            logger.addHandler(file_handler)
        
        self.logger = logger

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # 顶部按钮布局
        button_layout = QHBoxLayout()
        self.select_folder_btn = QPushButton('选择文件夹')
        self.select_folder_btn.clicked.connect(self.select_folder)
        self.encrypt_btn = QPushButton('加密选中图片')
        self.encrypt_btn.clicked.connect(self.encrypt_selected)
        self.decrypt_btn = QPushButton('解密选中图片')
        self.decrypt_btn.clicked.connect(self.decrypt_selected)
        self.select_all_btn = QPushButton('全选')
        self.select_all_btn.clicked.connect(self.select_all)
        self.invert_selection_btn = QPushButton('反选')
        self.invert_selection_btn.clicked.connect(self.invert_selection)

        # 设置微信风格按钮样式
        wechat_button_style = """
        QPushButton {
            background-color: #07C160;
            color: white;
            border: none;
            border-radius: 4px;
            padding: 8px 16px;
            font-size: 14px;
        }
        QPushButton:hover {
            background-color: #06b058;
        }
        QPushButton:pressed {
            background-color: #059f50;
        }
        """
        self.select_folder_btn.setStyleSheet(wechat_button_style)
        self.encrypt_btn.setStyleSheet(wechat_button_style)
        self.decrypt_btn.setStyleSheet(wechat_button_style)
        self.select_all_btn.setStyleSheet(wechat_button_style)
        self.invert_selection_btn.setStyleSheet(wechat_button_style)

        button_layout.addWidget(self.select_folder_btn)
        button_layout.addWidget(self.encrypt_btn)
        button_layout.addWidget(self.decrypt_btn)
        button_layout.addWidget(self.select_all_btn)
        button_layout.addWidget(self.invert_selection_btn)

        # 显示选择的文件夹路径
        self.selected_folder_label = QLabel('当前选择路径: 未选择')

        # 表格布局 - 添加滚动区域
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        
        # 创建表格
        self.table = QTableWidget()
        self.table.setColumnCount(5)  # 增加一列
        self.table.setHorizontalHeaderLabels(['选择', '文件名', '绝对路径', '文件大小', '打开文件夹'])
        
        # 配置表格样式
        self.configure_table_style()
        
        # 连接表格单元格点击事件
        self.table.cellClicked.connect(self.on_cell_clicked)
        
        scroll_layout.addWidget(self.table)
        scroll_area.setWidget(scroll_content)
        
        main_layout.addLayout(button_layout)
        main_layout.addWidget(self.selected_folder_label)
        main_layout.addWidget(scroll_area)

    def configure_table_style(self):
        # 设置表格样式
        table_style = """
        QTableWidget {
            gridline-color: #e0e0e0;
            selection-background-color: #d0e9c6;
            selection-color: #000000;
            row-height: 40px; /* 增加行高 */
        }
        QHeaderView::section {
            background-color: #f5f5f5;
            padding: 4px;
            border: 1px solid #cccccc;
            font-weight: bold;
        }
        """
        self.table.setStyleSheet(table_style)
        
        # 设置水平表头
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)  # 允许用户调整列宽
        header.setSortIndicatorShown(True)  # 显示排序指示器
        header.sectionClicked.connect(self.sort_table)  # 点击表头排序
        
        # 设置列宽度
        self.table.setColumnWidth(0, 80)  # 选择列
        self.table.setColumnWidth(1, 150)  # 文件名列
        self.table.setColumnWidth(2, 300)  # 绝对路径列
        self.table.setColumnWidth(3, 100)  # 文件大小列
        self.table.setColumnWidth(4, 100)  # 打开文件夹列
        
        # 启用表格排序
        self.table.setSortingEnabled(True)
        
        # 设置交替行颜色
        self.table.setAlternatingRowColors(True)
        
        # 设置行高
        self.table.verticalHeader().setDefaultSectionSize(40)  # 增加行高

    def sort_table(self, logicalIndex):
        # 获取当前排序状态
        current_order = self.table.horizontalHeader().sortIndicatorOrder()
        
        # 切换排序方向
        if current_order == Qt.AscendingOrder:
            self.table.sortItems(logicalIndex, Qt.DescendingOrder)
        else:
            self.table.sortItems(logicalIndex, Qt.AscendingOrder)

    def select_folder(self):
        folder_path = QFileDialog.getExistingDirectory(self, '选择文件夹')
        if folder_path:
            # 记录打开的文件夹到日志
            self.logger.info(f"打开文件夹: {folder_path}")
            
            self.images = []
            for filename in os.listdir(folder_path):
                file_path = os.path.join(folder_path, filename)
                if os.path.isfile(file_path) and filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                    file_size = os.path.getsize(file_path)
                    self.images.append((filename, file_path, file_size))
            self.populate_table()
            self.selected_folder_label.setText(f'当前选择路径: {folder_path}')

    def populate_table(self):
        self.table.setRowCount(len(self.images))
        for row, (name, path, size) in enumerate(self.images):
            # 添加复选框
            checkbox = QCheckBox()
            # 根据文件名判断是否已加密
            is_encrypted = '[加密]' in name
            checkbox.setCheckState(Qt.Unchecked)
            checkbox.setEnabled(True)
            
            self.table.setCellWidget(row, 0, checkbox)
            
            # 设置文件名单元格
            name_item = QTableWidgetItem(name)
            name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(row, 1, name_item)
            
            # 设置路径单元格，添加链接样式
            path_item = QTableWidgetItem(path)
            path_item.setFlags(path_item.flags() & ~Qt.ItemIsEditable)
            # 为非加密文件添加链接样式
            if not is_encrypted:
                path_item.setForeground(Qt.blue)
                path_item.setToolTip("点击打开图片")
            self.table.setItem(row, 2, path_item)
            
            # 设置文件大小单元格
            size_item = QTableWidgetItem(f'{size} 字节')
            size_item.setFlags(size_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(row, 3, size_item)
            
            # 添加打开目录链接 - 修复信号连接
            open_dir_link = LinkLabel("打开目录")
            open_dir_link.setObjectName(f"open_dir_{row}")
            open_dir_link.clicked.connect(lambda r=row: self.open_directory(r))  # 修复此处
            self.table.setCellWidget(row, 4, open_dir_link)
        
        # 重新应用列宽设置
        self.table.setColumnWidth(0, 80)
        self.table.setColumnWidth(1, 150)
        self.table.setColumnWidth(2, 300)
        self.table.setColumnWidth(3, 100)
        self.table.setColumnWidth(4, 100)  # 调整链接列宽度

    def on_cell_clicked(self, row, column):
        # 只处理路径列(索引2)的点击事件
        if column == 2:
            name, file_path, _ = self.images[row]
            # 检查是否是未加密的图片
            if '[加密]' not in name:
                try:
                    # 使用系统默认应用打开文件
                    QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))
                    self.logger.info(f"打开图片: {file_path}")
                except Exception as e:
                    self.logger.error(f"无法打开图片 {file_path}: {str(e)}")
                    QMessageBox.warning(self, "打开失败", f"无法打开图片: {str(e)}")

    def open_directory(self, row):
        """打开图片所在的目录"""
        _, file_path, _ = self.images[row]
        directory = os.path.dirname(file_path)
        
        try:
            # 使用系统默认文件管理器打开目录
            QDesktopServices.openUrl(QUrl.fromLocalFile(directory))
            self.logger.info(f"打开目录: {directory}")
        except Exception as e:
            self.logger.error(f"无法打开目录 {directory}: {str(e)}")
            QMessageBox.warning(self, "打开失败", f"无法打开目录: {str(e)}")

    def encrypt_selected(self):
        selected_files = []
        for row in range(self.table.rowCount()):
            checkbox = self.table.cellWidget(row, 0)
            if checkbox and checkbox.isChecked() and checkbox.isEnabled():
                _, file_path, _ = self.images[row]
                selected_files.append((row, file_path))

        if not selected_files:
            QMessageBox.warning(self, '提示', '请选择要加密的图片')
            return

        success_count = 0
        fail_count = 0

        for row, file_path in selected_files:
            try:
                dirname = os.path.dirname(file_path)
                filename = os.path.basename(file_path)
                encrypted_name = f'[加密]{filename}'
                encrypted_path = os.path.join(dirname, encrypted_name)
                
                # 记录加密操作到日志
                self.logger.info(f"加密操作 - 原始文件: {filename} ({file_path})")
                
                # 执行加密操作
                self.encrypt_image(file_path, encrypted_path)
                
                # 删除原文件
                if os.path.exists(file_path):
                    os.remove(file_path)
                
                # 记录加密后文件到日志
                self.logger.info(f"加密操作 - 加密后文件: {encrypted_name} ({encrypted_path})")
                
                # 更新加密文件集合和 images 列表
                self.encrypted_files.add(encrypted_path)
                file_size = os.path.getsize(encrypted_path)
                self.images[row] = (encrypted_name, encrypted_path, file_size)
                success_count += 1
            except Exception as e:
                self.logger.error(f"加密文件 {file_path} 时出错: {str(e)}")
                print(f"加密文件 {file_path} 时出错: {str(e)}")
                fail_count += 1

        self.populate_table()
        if success_count > 0 or fail_count > 0:
            msg = QMessageBox()
            msg.setWindowTitle('加密结果')
            message_parts = []
            if success_count > 0:
                message_parts.append(f'成功加密 {success_count} 张图片。')
            if fail_count > 0:
                message_parts.append(f'{fail_count} 张图片加密失败。')
            msg.setText('\n'.join(message_parts))
            msg.exec_()

    def encrypt_image(self, input_path, output_path):
        try:
            key = 0x5A
            with open(input_path, 'rb') as f_in, open(output_path, 'wb') as f_out:
                while True:
                    byte = f_in.read(1)
                    if not byte:
                        break
                    f_out.write(bytes([ord(byte) ^ key]))
        except Exception as e:
            raise RuntimeError(f"加密失败: {str(e)}")

    def decrypt_selected(self):
        selected_files = []
        for row in range(self.table.rowCount()):
            checkbox = self.table.cellWidget(row, 0)
            if checkbox and checkbox.isChecked() and checkbox.isEnabled():
                name, file_path, _ = self.images[row]
                # 检查是否包含[加密]标签
                if '[加密]' in name:
                    selected_files.append((row, name, file_path))

        if not selected_files:
            QMessageBox.warning(self, '提示', '请选择要解密的图片')
            return

        success_count = 0
        fail_count = 0

        for row, name, file_path in selected_files:
            try:
                dirname = os.path.dirname(file_path)
                original_name = name.replace('[加密]', '')
                original_path = os.path.join(dirname, original_name)
                
                # 记录解密操作到日志
                self.logger.info(f"解密操作 - 加密文件: {name} ({file_path})")
                
                # 执行解密操作
                self.decrypt_image(file_path, original_path)
                
                # 删除加密文件
                if os.path.exists(file_path):
                    os.remove(file_path)
                
                # 记录解密后文件到日志
                self.logger.info(f"解密操作 - 解密后文件: {original_name} ({original_path})")
                
                # 更新加密文件集合和 images 列表
                self.encrypted_files.discard(file_path)
                file_size = os.path.getsize(original_path)
                self.images[row] = (original_name, original_path, file_size)
                success_count += 1
            except Exception as e:
                self.logger.error(f"解密文件 {file_path} 时出错: {str(e)}")
                print(f'{file_path} 解密失败: {str(e)}')
                fail_count += 1

        self.populate_table()
        if success_count > 0 or fail_count > 0:
            msg = QMessageBox()
            msg.setWindowTitle('解密结果')
            message_parts = []
            if success_count > 0:
                message_parts.append(f'成功解密 {success_count} 张图片。')
            if fail_count > 0:
                message_parts.append(f'{fail_count} 张图片解密失败。')
            msg.setText('\n'.join(message_parts))
            msg.exec_()

    def decrypt_image(self, input_path, output_path):
        # 异或加密解密操作相同
        return self.encrypt_image(input_path, output_path)

    def select_all(self):
        for row in range(self.table.rowCount()):
            checkbox = self.table.cellWidget(row, 0)
            if checkbox and checkbox.isEnabled():
                checkbox.setCheckState(Qt.Checked)

    def invert_selection(self):
        for row in range(self.table.rowCount()):
            checkbox = self.table.cellWidget(row, 0)
            if checkbox and checkbox.isEnabled():
                new_state = Qt.Unchecked if checkbox.checkState() == Qt.Checked else Qt.Checked
                checkbox.setCheckState(new_state)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = ImageEncryptionTool()
    window.show()
    sys.exit(app.exec_())