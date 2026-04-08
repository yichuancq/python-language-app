import sys
import sqlite3
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTableWidget, QTableWidgetItem, 
                             QPushButton, QVBoxLayout, QHBoxLayout, QWidget, QMessageBox,
                             QInputDialog, QHeaderView, QLabel, QGridLayout, QDialog)
from PyQt5.QtCore import Qt, pyqtSignal, QUrl
from PyQt5.QtGui import QIcon, QColor, QFont, QCursor, QDesktopServices

class BookManager:
    def __init__(self, db_path="books.db"):
        """初始化数据库连接"""
        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()
        self._create_table()

    def _create_table(self):
        """创建图书表"""
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            publication_year INTEGER,
            isbn TEXT UNIQUE
        )
        ''')
        self.conn.commit()

    def insert_books(self, books):
        """批量插入图书数据"""
        for book in books:
            try:
                self.cursor.execute(
                    '''INSERT INTO books (title, author, publication_year, isbn)
                       VALUES (?, ?, ?, ?)''',
                    (book['title'], book['author'], book.get('publication_year'), book['isbn'])
                )
            except sqlite3.IntegrityError:
                print(f"ISBN {book['isbn']} 已存在，跳过插入")
        self.conn.commit()

    def get_all_books(self):
        """获取所有图书信息"""
        self.cursor.execute("SELECT * FROM books")
        columns = [column[0] for column in self.cursor.description]
        return [dict(zip(columns, row)) for row in self.cursor.fetchall()]

    def get_book_by_isbn(self, isbn):
        """根据ISBN获取图书信息"""
        self.cursor.execute("SELECT * FROM books WHERE isbn = ?", (isbn,))
        row = self.cursor.fetchone()
        if row:
            columns = [column[0] for column in self.cursor.description]
            return dict(zip(columns, row))
        return None

    def delete_books_by_isbn(self, isbns):
        """根据ISBN批量删除图书"""
        if not isbns:
            return 0
        
        placeholders = ', '.join(['?'] * len(isbns))
        query = f"DELETE FROM books WHERE isbn IN ({placeholders})"
        self.cursor.execute(query, isbns)
        self.conn.commit()
        return self.cursor.rowcount

    def close(self):
        """关闭数据库连接"""
        self.cursor.close()
        self.conn.close()

def generate_sample_books(count=10):
    """生成模拟图书数据"""
    import random
    import string
    books = []
    for i in range(count):
        title = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        author = ''.join(random.choices(string.ascii_uppercase + string.digits, k=5))
        year = random.randint(1900, 2023)
        isbn = f"ISBN-{random.randint(1000000000, 9999999999)}"
        
        books.append({
            'title': title,
            'author': author,
            'publication_year': year,
            'isbn': isbn
        })
    
    return books

class BookInfoDialog(QDialog):
    """图书信息详情对话框"""
    def __init__(self, book_data, parent=None):
        super().__init__(parent)
        self.setWindowTitle("图书详情")
        self.setMinimumWidth(400)
        
        layout = QGridLayout(self)
        
        # 添加图书信息
        layout.addWidget(QLabel("ID:"), 0, 0)
        layout.addWidget(QLabel(str(book_data['id'])), 0, 1)
        
        layout.addWidget(QLabel("书名:"), 1, 0)
        # layout.addWidget(QLabel(book_data['title'])), 1, 1)
        layout.addWidget(QLabel(book_data['title']), 1, 1)

        layout.addWidget(QLabel("作者:"), 2, 0)
        layout.addWidget(QLabel(book_data['author']), 2, 1)
        
        layout.addWidget(QLabel("出版年份:"), 3, 0)
        layout.addWidget(QLabel(str(book_data['publication_year'])), 3, 1)
        
        layout.addWidget(QLabel("ISBN:"), 4, 0)
        layout.addWidget(QLabel(book_data['isbn']), 4, 1)
        
        # 添加确认按钮
        ok_button = QPushButton("确定")
        ok_button.clicked.connect(self.accept)
        layout.addWidget(ok_button, 5, 0, 1, 2, Qt.AlignCenter)

class BookManagerUI(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self.manager = BookManager()
        self.selected_isbns = set()
        
        self.init_ui()
        self.refresh_book_table()
    
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle("图书管理系统")
        self.setGeometry(100, 100, 800, 600)
        
        # 创建中心部件和布局
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        
        # 创建顶部按钮布局
        button_layout = QHBoxLayout()
        
        self.generate_btn = QPushButton("生成模拟数据")
        self.generate_btn.clicked.connect(self.generate_data)
        
        self.refresh_btn = QPushButton("刷新列表")
        self.refresh_btn.clicked.connect(self.refresh_book_table)
        
        self.delete_btn = QPushButton("删除选中图书")
        self.delete_btn.clicked.connect(self.delete_selected_books)
        self.delete_btn.setEnabled(False)  # 初始禁用，直到有选中项
        
        self.select_all_btn = QPushButton("全选")
        self.select_all_btn.clicked.connect(self.select_all)
        
        self.deselect_all_btn = QPushButton("取消全选")
        self.deselect_all_btn.clicked.connect(self.deselect_all)
        
        # 将按钮添加到布局
        button_layout.addWidget(self.generate_btn)
        button_layout.addWidget(self.refresh_btn)
        button_layout.addWidget(self.delete_btn)
        button_layout.addWidget(self.select_all_btn)
        button_layout.addWidget(self.deselect_all_btn)
        
        # 创建表格
        self.book_table = QTableWidget()
        self.book_table.setColumnCount(6)  # 选择列 + 5个数据列
        self.book_table.setHorizontalHeaderLabels(["选择", "ID", "书名", "作者", "出版年份", "ISBN"])
        
        # 设置列宽
        self.book_table.setColumnWidth(0, 60)  # 选择列
        self.book_table.setColumnWidth(1, 50)  # ID列
        self.book_table.setColumnWidth(2, 200)  # 书名列
        self.book_table.setColumnWidth(3, 150)  # 作者列
        self.book_table.setColumnWidth(4, 100)  # 出版年份列
        self.book_table.setColumnWidth(5, 180)  # ISBN列
        
        # 设置表头样式
        header = self.book_table.horizontalHeader()
        header.setSectionResizeMode(2, QHeaderView.Interactive)  # 书名列可调整大小
        
        # 连接信号
        self.book_table.cellChanged.connect(self.on_cell_changed)
        self.book_table.cellClicked.connect(self.on_cell_clicked)
        
        # 将布局添加到主布局
        main_layout.addLayout(button_layout)
        main_layout.addWidget(self.book_table)
    
    def refresh_book_table(self):
        """刷新图书表格"""
        # 清空表格
        self.book_table.setRowCount(0)
        self.selected_isbns.clear()
        self.update_delete_button_state()
        
        # 获取所有图书
        books = self.manager.get_all_books()
        
        # 填充表格
        for row, book in enumerate(books):
            self.book_table.insertRow(row)
            
            # 添加复选框
            checkbox_item = QTableWidgetItem()
            checkbox_item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            checkbox_item.setCheckState(Qt.Unchecked)
            self.book_table.setItem(row, 0, checkbox_item)
            
            # 添加其他数据
            self.book_table.setItem(row, 1, QTableWidgetItem(str(book['id'])))
            self.book_table.setItem(row, 2, QTableWidgetItem(book['title']))
            self.book_table.setItem(row, 3, QTableWidgetItem(book['author']))
            self.book_table.setItem(row, 4, QTableWidgetItem(str(book['publication_year'])))
            
            # 创建带下划线的ISBN项
            isbn_item = QTableWidgetItem(book['isbn'])
            font = QFont()
            font.setUnderline(True)
            isbn_item.setFont(font)
            isbn_item.setForeground(QColor(0, 0, 255))  # 蓝色文本
            self.book_table.setItem(row, 5, isbn_item)
            
            # 初始化行背景色为默认
            self.update_row_color(row, Qt.Unchecked)
    
    def on_cell_changed(self, row, column):
        """处理单元格变化事件"""
        if column == 0:  # 选择列
            item = self.book_table.item(row, column)
            isbn_item = self.book_table.item(row, 5)
            
            if item and isbn_item:
                isbn = isbn_item.text()
                if item.checkState() == Qt.Checked:
                    self.selected_isbns.add(isbn)
                else:
                    self.selected_isbns.discard(isbn)
                
                # 更新行背景色
                self.update_row_color(row, item.checkState())
                
                # 更新删除按钮状态
                self.update_delete_button_state()
    
    def update_row_color(self, row, check_state):
        """更新行的背景色"""
        color = QColor(144, 238, 144) if check_state == Qt.Checked else QColor()  # 浅绿色或默认
        
        # 为每一列设置背景色
        for col in range(self.book_table.columnCount()):
            item = self.book_table.item(row, col)
            if item:
                item.setBackground(color)
            else:
                # 如果项目不存在，创建一个新的
                new_item = QTableWidgetItem()
                new_item.setBackground(color)
                self.book_table.setItem(row, col, new_item)
    
    def on_cell_clicked(self, row, column):
        """处理单元格点击事件"""
        if column == 5:  # ISBN列
            isbn_item = self.book_table.item(row, column)
            if isbn_item:
                isbn = isbn_item.text()
                book = self.manager.get_book_by_isbn(isbn)
                
                if book:
                    dialog = BookInfoDialog(book, self)
                    dialog.exec_()
    
    def update_delete_button_state(self):
        """更新删除按钮状态"""
        self.delete_btn.setEnabled(len(self.selected_isbns) > 0)
    
    def generate_data(self):
        """生成模拟数据"""
        count, ok = QInputDialog.getInt(self, "输入数量", "请输入要生成的模拟图书数量:", 
                                       10, 1, 100, 1)
        
        if ok:
            books = generate_sample_books(count)
            self.manager.insert_books(books)
            self.refresh_book_table()
            QMessageBox.information(self, "成功", f"已成功生成 {count} 本模拟图书")
    
    def select_all(self):
        """全选所有图书"""
        row_count = self.book_table.rowCount()
        for row in range(row_count):
            item = self.book_table.item(row, 0)
            isbn_item = self.book_table.item(row, 5)
            
            if item and isbn_item:
                item.setCheckState(Qt.Checked)
                self.selected_isbns.add(isbn_item.text())
                self.update_row_color(row, Qt.Checked)
        
        self.update_delete_button_state()
    
    def deselect_all(self):
        """取消全选"""
        row_count = self.book_table.rowCount()
        for row in range(row_count):
            item = self.book_table.item(row, 0)
            
            if item:
                item.setCheckState(Qt.Unchecked)
                self.update_row_color(row, Qt.Unchecked)
        
        self.selected_isbns.clear()
        self.update_delete_button_state()
    
    def delete_selected_books(self):
        """删除选中的图书"""
        if not self.selected_isbns:
            QMessageBox.information(self, "提示", "请先选择要删除的图书")
            return
        
        reply = QMessageBox.question(self, "确认删除", 
                                     f"确定要删除选中的 {len(self.selected_isbns)} 本图书吗?",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            try:
                deleted_count = self.manager.delete_books_by_isbn(list(self.selected_isbns))
                self.refresh_book_table()
                QMessageBox.information(self, "成功", f"已成功删除 {deleted_count} 本图书")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"删除图书时出错: {str(e)}")

def main():
    app = QApplication(sys.argv)
    window = BookManagerUI()
    window.show()
    
    # 确保程序结束时关闭数据库连接
    return_code = app.exec_()
    window.manager.close()
    sys.exit(return_code)

if __name__ == "__main__":
    main()