import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import random
import string
from faker import Faker
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
import os

class Book:
    """图书数据模型类"""
    def __init__(self, id, title, author, publisher, year, price):
        self.id = id
        self.title = title
        self.author = author
        self.publisher = publisher
        self.year = year
        self.price = price
        
    def to_tuple(self):
        """将图书对象转换为元组"""
        return (self.id, self.title, self.author, self.publisher, self.year, self.price)

class BookManager:
    def __init__(self, db_name="books.db"):
        self.db_name = db_name
        self.conn = sqlite3.connect(self.db_name)
        self.cursor = self.conn.cursor()
        self.create_table()
        self.current_page = 1
        self.page_size = 50
        self.total_pages = self.get_total_pages()
        self.faker = Faker('zh_CN')
        
    def create_table(self):
        """创建图书表"""
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY,
            title TEXT,
            author TEXT,
            publisher TEXT,
            year INTEGER,
            price REAL
        )
        ''')
        self.conn.commit()
        
    def generate_random_data(self, count=1000):
        """生成随机图书数据"""
        # 检查是否已有数据
        self.cursor.execute("SELECT COUNT(*) FROM books")
        if self.cursor.fetchone()[0] >= count:
            return
            
        publishers = ["机械工业出版社", "电子工业出版社", "人民教育出版社", "清华大学出版社", "北京大学出版社"]
        for i in range(1, count + 1):
            title = self.faker.catch_phrase()
            author = self.faker.name()
            publisher = random.choice(publishers)
            year = random.randint(2000, 2023)
            price = round(random.uniform(20, 200), 2)
            
            self.cursor.execute(
                "INSERT INTO books (id, title, author, publisher, year, price) VALUES (?, ?, ?, ?, ?, ?)",
                (i, title, author, publisher, year, price)
            )
            
        self.conn.commit()
        
    def get_total_pages(self, title="", author="", publisher=""):
        """获取总页数，支持查询条件"""
        query = "SELECT COUNT(*) FROM books WHERE 1=1"
        params = []
        
        if title:
            query += " AND title LIKE ?"
            params.append(f"%{title}%")
            
        if author:
            query += " AND author LIKE ?"
            params.append(f"%{author}%")
            
        if publisher:
            query += " AND publisher LIKE ?"
            params.append(f"%{publisher}%")
            
        self.cursor.execute(query, params)
        total_records = self.cursor.fetchone()[0]
        return (total_records + self.page_size - 1) // self.page_size
        
    def get_books(self, page=1, title="", author="", publisher=""):
        """获取指定页的数据，支持查询条件"""
        offset = (page - 1) * self.page_size
        query = "SELECT * FROM books WHERE 1=1"
        params = []
        
        if title:
            query += " AND title LIKE ?"
            params.append(f"%{title}%")
            
        if author:
            query += " AND author LIKE ?"
            params.append(f"%{author}%")
            
        if publisher:
            query += " AND publisher LIKE ?"
            params.append(f"%{publisher}%")
            
        query += " LIMIT ? OFFSET ?"
        params.extend([self.page_size, offset])
        
        self.cursor.execute(query, params)
        return [Book(*row) for row in self.cursor.fetchall()]
        
    def get_all_books(self, title="", author="", publisher=""):
        """获取所有符合条件的数据（用于导出）"""
        query = "SELECT * FROM books WHERE 1=1"
        params = []
        
        if title:
            query += " AND title LIKE ?"
            params.append(f"%{title}%")
            
        if author:
            query += " AND author LIKE ?"
            params.append(f"%{author}%")
            
        if publisher:
            query += " AND publisher LIKE ?"
            params.append(f"%{publisher}%")
            
        self.cursor.execute(query, params)
        return [Book(*row) for row in self.cursor.fetchall()]
        
    def close(self):
        """关闭数据库连接"""
        self.conn.close()


class BookManagerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("图书管理系统")
        self.root.geometry("1000x600")
        self.root.resizable(True, True)
        
        self.manager = BookManager()
        self.manager.generate_random_data()
        
        self.create_widgets()
        self.load_books()
        
    def create_widgets(self):
        """创建界面组件"""
        # 创建查询框架
        query_frame = ttk.LabelFrame(self.root, text="查询条件")
        query_frame.pack(fill="x", padx=10, pady=5)
        
        # 标题查询
        ttk.Label(query_frame, text="书名:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.title_entry = ttk.Entry(query_frame, width=20)
        self.title_entry.grid(row=0, column=1, padx=5, pady=5, sticky="w")
        
        # 作者查询
        ttk.Label(query_frame, text="作者:").grid(row=0, column=2, padx=5, pady=5, sticky="w")
        self.author_entry = ttk.Entry(query_frame, width=20)
        self.author_entry.grid(row=0, column=3, padx=5, pady=5, sticky="w")
        
        # 出版社查询
        ttk.Label(query_frame, text="出版社:").grid(row=0, column=4, padx=5, pady=5, sticky="w")
        self.publisher_entry = ttk.Entry(query_frame, width=20)
        self.publisher_entry.grid(row=0, column=5, padx=5, pady=5, sticky="w")
        
        # 查询按钮
        self.search_button = ttk.Button(query_frame, text="查询", command=self.search_books)
        self.search_button.grid(row=0, column=6, padx=5, pady=5)
        
        # 导出按钮
        self.export_button = ttk.Button(query_frame, text="导出Excel", command=self.export_to_excel)
        self.export_button.grid(row=0, column=7, padx=5, pady=5)
        
        # 创建表格框架
        table_frame = ttk.Frame(self.root)
        table_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # 创建表格
        columns = ("id", "title", "author", "publisher", "year", "price")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings")
        
        # 设置列标题
        self.tree.heading("id", text="ID")
        self.tree.heading("title", text="书名")
        self.tree.heading("author", text="作者")
        self.tree.heading("publisher", text="出版社")
        self.tree.heading("year", text="出版年份")
        self.tree.heading("price", text="价格")
        
        # 设置列宽
        self.tree.column("id", width=50, anchor="center")
        self.tree.column("title", width=200)
        self.tree.column("author", width=150)
        self.tree.column("publisher", width=150)
        self.tree.column("year", width=80, anchor="center")
        self.tree.column("price", width=80, anchor="center")
        
        self.tree.pack(side="left", fill="both", expand=True)
        
        # 添加垂直滚动条
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        
        # 创建分页框架
        pagination_frame = ttk.Frame(self.root)
        pagination_frame.pack(fill="x", padx=10, pady=5)
        
        # 上一页按钮
        self.prev_button = ttk.Button(pagination_frame, text="上一页", command=self.prev_page)
        self.prev_button.pack(side="left", padx=5)
        
        # 页码标签
        self.page_label = ttk.Label(pagination_frame, text=f"第 {self.manager.current_page} 页，共 {self.manager.total_pages} 页")
        self.page_label.pack(side="left", padx=10)
        
        # 下一页按钮
        self.next_button = ttk.Button(pagination_frame, text="下一页", command=self.next_page)
        self.next_button.pack(side="left", padx=5)
        
        # 刷新按钮
        self.refresh_button = ttk.Button(pagination_frame, text="刷新", command=self.refresh)
        self.refresh_button.pack(side="left", padx=5)
        
        # 状态标签
        self.status_label = ttk.Label(self.root, text="就绪")
        self.status_label.pack(side="bottom", fill="x", padx=10, pady=5)
        
    def load_books(self):
        """加载当前页的图书数据"""
        # 清空表格
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        # 获取当前页数据
        title = self.title_entry.get()
        author = self.author_entry.get()
        publisher = self.publisher_entry.get()
        
        books = self.manager.get_books(
            page=self.manager.current_page,
            title=title,
            author=author,
            publisher=publisher
        )
        
        # 更新表格数据
        for book in books:
            self.tree.insert("", "end", values=book.to_tuple())
            
        # 更新页码标签
        self.page_label.config(text=f"第 {self.manager.current_page} 页，共 {self.manager.total_pages} 页")
        
        # 更新按钮状态
        self.prev_button.config(state="normal" if self.manager.current_page > 1 else "disabled")
        self.next_button.config(state="normal" if self.manager.current_page < self.manager.total_pages else "disabled")
        
        # 更新状态
        total_records = self.manager.get_total_pages(title, author, publisher) * self.manager.page_size
        self.status_label.config(text=f"已加载 {len(books)} 条记录，共 {total_records} 条")
        
    def prev_page(self):
        """上一页"""
        if self.manager.current_page > 1:
            self.manager.current_page -= 1
            self.load_books()
            
    def next_page(self):
        """下一页"""
        if self.manager.current_page < self.manager.total_pages:
            self.manager.current_page += 1
            self.load_books()
            
    def search_books(self):
        """执行查询"""
        title = self.title_entry.get()
        author = self.author_entry.get()
        publisher = self.publisher_entry.get()
        
        # 计算过滤后的总页数
        self.manager.total_pages = self.manager.get_total_pages(title, author, publisher)
        
        # 如果当前页大于过滤后的总页数，调整到最后一页
        if self.manager.current_page > self.manager.total_pages:
            self.manager.current_page = max(1, self.manager.total_pages)
            
        self.load_books()
        
    def refresh(self):
        """刷新当前页"""
        self.title_entry.delete(0, "end")
        self.author_entry.delete(0, "end")
        self.publisher_entry.delete(0, "end")
        self.manager.current_page = 1
        self.manager.total_pages = self.manager.get_total_pages()
        self.load_books()
        
    def export_to_excel(self):
        """导出数据到Excel文件"""
        # 获取当前查询条件下的所有数据
        title = self.title_entry.get()
        author = self.author_entry.get()
        publisher = self.publisher_entry.get()
        
        books = self.manager.get_all_books(
            title=title,
            author=author,
            publisher=publisher
        )
        
        if not books:
            messagebox.showinfo("导出提示", "没有符合条件的数据可导出")
            return
            
        # 打开文件保存对话框
        filename = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx"), ("All files", "*.*")],
            title="保存Excel文件"
        )
        
        if not filename:
            return
            
        try:
            # 创建工作簿和工作表
            wb = Workbook()
            ws = wb.active
            ws.title = "图书数据"
            
            # 添加表头
            headers = ["ID", "书名", "作者", "出版社", "出版年份", "价格"]
            ws.append(headers)
            
            # 设置表头样式
            header_font = Font(bold=True)
            for cell in ws[1]:
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center")
                
            # 添加数据
            for book in books:
                ws.append(book.to_tuple())
                
            # 调整列宽
            for column_cells in ws.columns:
                length = max(len(str(cell.value)) for cell in column_cells)
                ws.column_dimensions[column_cells[0].column_letter].width = length * 1.2
                
            # 保存文件
            wb.save(filename)
            
            # 显示成功消息
            messagebox.showinfo("导出成功", f"已成功导出 {len(books)} 条记录到 {filename}")
            self.status_label.config(text=f"已导出 {len(books)} 条记录")
            
            # 询问是否打开文件
            if messagebox.askyesno("打开文件", "是否打开导出的文件？"):
                os.startfile(filename)
                
        except Exception as e:
            messagebox.showerror("导出失败", f"导出过程中发生错误: {str(e)}")
            self.status_label.config(text="导出失败")


if __name__ == "__main__":
    root = tk.Tk()
    app = BookManagerApp(root)
    root.mainloop()    