import sqlite3
import threading
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import random
import os
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.serving import make_server
from flask import Flask, render_template, request

app = Flask(__name__, template_folder='templates')
DB_PATH = 'books.db'

# 初始化数据库（包含用户表和图书表）
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # 创建用户表
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 username TEXT UNIQUE NOT NULL,
                 password_hash TEXT NOT NULL,
                 role TEXT DEFAULT 'user'
                 )''')
    
    # 创建图书表
    c.execute('''CREATE TABLE IF NOT EXISTS books (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 title TEXT NOT NULL,
                 author TEXT NOT NULL,
                 publisher TEXT,
                 year INTEGER,
                 isbn TEXT UNIQUE
                 )''')
    
    # 检查是否有管理员账户，没有则创建默认管理员
    c.execute('SELECT COUNT(*) FROM users WHERE role = "admin"')
    count = c.fetchone()[0]
    if count == 0:
        admin_password = generate_password_hash('admin123')
        c.execute('INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)', 
                 ('admin', admin_password, 'admin'))
    
    conn.commit()
    conn.close()

# 生成测试数据
def generate_test_data(count=50):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # 清空现有数据
    c.execute('DELETE FROM books')
    
    test_books = [
        ('Python编程从入门到实践', 'Eric Matthes', '人民邮电出版社', 2016, '9787115428028'),
        ('Flask Web开发实战', '李辉', '机械工业出版社', 2018, '9787111604612'),
    ]
    for book in test_books:
        try:
            c.execute('INSERT INTO books VALUES (NULL, ?, ?, ?, ?, ?)', book)
        except sqlite3.IntegrityError:
            pass
    
    titles = ['数据结构与算法', '计算机网络', '操作系统', '编译原理', '人工智能']
    authors = ['张三', '李四', '王五', '赵六', '孙七']
    publishers = ['电子工业出版社', '清华大学出版社', '机械工业出版社', '人民邮电出版社', '科学出版社']
    
    for i in range(len(test_books), count):
        title = f'{random.choice(titles)}第{i%5+1}版'
        author = random.choice(authors)
        publisher = random.choice(publishers)
        year = random.randint(2000, 2023)
        isbn = f'9787{"".join([str(random.randint(0,9)) for _ in range(9)])}{random.randint(0,9)}'
        
        try:
            c.execute('INSERT INTO books (title, author, publisher, year, isbn) VALUES (?, ?, ?, ?, ?)', 
                     (title, author, publisher, year, isbn))
        except sqlite3.IntegrityError:
            pass
    conn.commit()
    conn.close()

# 用户认证相关函数
def authenticate_user(username, password):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT id, password_hash, role FROM users WHERE username = ?', (username,))
    user = c.fetchone()
    conn.close()
    
    if user and check_password_hash(user[1], password):
        return {'id': user[0], 'username': username, 'role': user[2]}
    return None

def register_user(username, password, role='user'):
    try:
        password_hash = generate_password_hash(password)
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)', 
                 (username, password_hash, role))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False

# 获取图书列表
@app.route('/')
def get_books():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        offset = (page - 1) * per_page
        c.execute('SELECT * FROM books ORDER BY id LIMIT ? OFFSET ?', (per_page, offset))
        books = c.fetchall()
        
        c.execute('SELECT COUNT(*) FROM books')
        total = c.fetchone()[0]
        
        conn.close()
        
        total_pages = (total + per_page - 1) // per_page if total else 1
        
        return render_template('index.html', 
                              books=books, 
                              current_page=page,
                              total_pages=total_pages)
    
    except Exception as e:
        return f"Error loading books: {str(e)}", 500

# Flask服务器线程
class ServerThread(threading.Thread):
    def __init__(self, app, host='localhost', port=5000):
        super().__init__()
        self.server = make_server(host, port, app)
        self.ctx = app.app_context()
        self.ctx.push()
    
    def run(self):
        self.server.serve_forever()
    
    def shutdown(self):
        self.server.shutdown()

# 登录窗口类
class LoginWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("用户登录")
        self.root.geometry("400x300")
        self.root.resizable(False, False)
        self.root.configure(bg="#f0f0f0")
        
        self.current_user = None
        
        self.create_ui()
    
    def create_ui(self):
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding=(20, 20))
        main_frame.place(relx=0.5, rely=0.5, anchor="center")
        
        # 标题
        ttk.Label(main_frame, text="图书管理系统", font=('Segoe UI', 16, 'bold')).grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        # 用户名
        ttk.Label(main_frame, text="用户名:").grid(row=1, column=0, sticky="w", pady=5)
        self.username_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.username_var, width=30).grid(row=1, column=1, pady=5)
        
        # 密码
        ttk.Label(main_frame, text="密码:").grid(row=2, column=0, sticky="w", pady=5)
        self.password_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.password_var, show="*", width=30).grid(row=2, column=1, pady=5)
        
        # 登录按钮
        ttk.Button(main_frame, text="登录", command=self.login, width=20).grid(row=3, column=0, columnspan=2, pady=15)
        
        # 注册按钮
        ttk.Button(main_frame, text="注册", command=self.register, width=20).grid(row=4, column=0, columnspan=2, pady=5)
        
        # 状态标签
        self.status_var = tk.StringVar()
        ttk.Label(main_frame, textvariable=self.status_var, foreground="red").grid(row=5, column=0, columnspan=2, pady=5)
    
    def login(self):
        username = self.username_var.get().strip()
        password = self.password_var.get()
        
        if not username or not password:
            self.status_var.set("请输入用户名和密码")
            return
        
        user = authenticate_user(username, password)
        if user:
            self.current_user = user
            self.root.destroy()
        else:
            self.status_var.set("用户名或密码错误")
    
    def register(self):
        username = simpledialog.askstring("注册", "请输入用户名:", parent=self.root)
        if not username or not username.strip():
            return
        
        password = simpledialog.askstring("注册", "请输入密码:", show='*', parent=self.root)
        if not password:
            return
        
        if register_user(username, password):
            messagebox.showinfo("成功", "注册成功，请登录")
        else:
            messagebox.showerror("失败", "用户名已存在")

# 主窗口类
class BookManagerWindow:
    def __init__(self, root, user):
        self.root = root
        self.root.title("图书管理系统")
        self.root.geometry("900x650")
        self.root.config(bg="#f0f0f0")
        
        self.user = user
        
        init_db()
        
        # 检查并生成测试数据
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('SELECT COUNT(*) FROM books')
        count = c.fetchone()[0]
        conn.close()
        if count == 0:
            generate_test_data()
        
        self.server = ServerThread(app)
        self.server.start()
        
        self.create_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def create_ui(self):
        # 配置样式
        style = ttk.Style()
        style.theme_use('clam')
        
        # 配置Treeview样式
        style.configure("Treeview",
                        background="#fff",
                        fieldbackground="#fff",
                        bordercolor="#ddd",
                        rowheight=28,
                        font=('Segoe UI', 10))
        style.configure("Treeview.Heading",
                        background="#f5f5f5",
                        foreground="#333",
                        relief="flat",
                        font=('Segoe UI', 10, 'bold'))
        style.map("Treeview",
                  background=[('selected', '#e0f3ff')])
        
        # 配置Entry样式
        style.configure("TEntry",
                        foreground="#333",
                        background="white",
                        fieldbackground="white",
                        bordercolor="#ccc",
                        focuscolor="#4a86e8",
                        lightcolor="#fff",
                        darkcolor="#ddd")
        
        # 配置Button样式
        style.configure("TButton",
                        font=('Segoe UI', 10),
                        padding=5)
        
        # 顶部状态栏
        status_frame = ttk.Frame(self.root, padding=(10, 5))
        status_frame.pack(fill='x')
        
        ttk.Label(status_frame, text=f"欢迎，{self.user['username']} ({self.user['role']})", font=('Segoe UI', 10)).pack(side='left')
        
        # 登出按钮
        ttk.Button(status_frame, text="登出", command=self.logout).pack(side='right', padx=5)
        
        # 顶部导航栏
        nav_frame = ttk.Frame(self.root, padding=(10, 5))
        nav_frame.pack(fill='x')
        
        ttk.Label(nav_frame, text="当前页面:").pack(side='left', padx=5)
        self.page_var = tk.StringVar(value='1')
        
        entry = ttk.Entry(nav_frame, textvariable=self.page_var, width=5)
        entry.pack(side='left', padx=2)
        
        self.prev_btn = ttk.Button(nav_frame, text="上一页", command=self.prev_page, width=8)
        self.prev_btn.pack(side='left', padx=5)
        self.next_btn = ttk.Button(nav_frame, text="下一页", command=self.next_page, width=8)
        self.next_btn.pack(side='left', padx=5)
        
        # 添加刷新按钮
        self.refresh_btn = ttk.Button(nav_frame, text="刷新", command=lambda: self.load_page(int(self.page_var.get())), width=6)
        self.refresh_btn.pack(side='left', padx=5)
        
        # 只有管理员可以添加图书
        if self.user['role'] == 'admin':
            self.add_btn = ttk.Button(nav_frame, text="添加图书", command=self.add_book, width=8)
            self.add_btn.pack(side='left', padx=5)
        
        # 图书列表区域
        list_frame = ttk.Frame(self.root, padding=(10, 10))
        list_frame.pack(fill='both', expand=True, pady=5, padx=5)
        
        columns = ("ID", "书名", "作者", "出版社", "出版年份", "ISBN")
        self.tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=18)
        
        for col in columns:
            self.tree.heading(col, text=col)
            if col == "ID":
                self.tree.column(col, width=60, anchor='center')
            elif col == "书名":
                self.tree.column(col, width=220, anchor='w', stretch=True)
            elif col == "作者":
                self.tree.column(col, width=140, anchor='w')
            elif col == "出版社":
                self.tree.column(col, width=180, anchor='w')
            elif col == "出版年份":
                self.tree.column(col, width=100, anchor='center')
            else:
                self.tree.column(col, width=160, anchor='w')
        
        self.tree.pack(side='left', fill='both', expand=True)
        scrollbar = ttk.Scrollbar(list_frame, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right', fill='y')
        
        # 分页信息
        pagination_frame = ttk.Frame(self.root, padding=(10, 5))
        pagination_frame.pack(fill='x', pady=10)
        
        self.page_info_var = tk.StringVar()
        ttk.Label(pagination_frame, textvariable=self.page_info_var).pack()
        
        self.load_page(1)
    
    def load_page(self, page_num):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        per_page = 10
        offset = (page_num - 1) * per_page
        
        c.execute('SELECT * FROM books ORDER BY id LIMIT ? OFFSET ?', (per_page, offset))
        books = c.fetchall()
        
        c.execute('SELECT COUNT(*) FROM books')
        total = c.fetchone()[0]
        conn.close()
        
        total_pages = (total + per_page - 1) // per_page if total else 1
        
        # 更新表格
        for item in self.tree.get_children():
            self.tree.delete(item)
        for book in books:
            self.tree.insert('', 'end', values=book)
        
        # 更新分页信息
        self.page_var.set(str(page_num))
        self.page_info_var.set(f"第 {page_num} 页，共 {total_pages} 页")
        self.update_button_states(page_num)
    
    def update_button_states(self, page_num):
        total_pages = self.get_total_pages()
        self.prev_btn['state'] = 'normal' if page_num > 1 else 'disabled'
        self.next_btn['state'] = 'normal' if page_num < total_pages else 'disabled'
    
    def get_total_pages(self):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('SELECT COUNT(*) FROM books')
        total = c.fetchone()[0]
        conn.close()
        return (total + 10 - 1) // 10 if total else 1
    
    def prev_page(self):
        current = int(self.page_var.get())
        if current > 1:
            self.load_page(current - 1)
    
    def next_page(self):
        current = int(self.page_var.get())
        total_pages = self.get_total_pages()
        if current < total_pages:
            self.load_page(current + 1)
    
    def add_book(self):
        # 创建添加图书对话框
        add_window = tk.Toplevel(self.root)
        add_window.title("添加图书")
        add_window.geometry("400x300")
        add_window.resizable(False, False)
        add_window.transient(self.root)
        add_window.grab_set()
        
        ttk.Label(add_window, text="添加新书", font=('Segoe UI', 12, 'bold')).pack(pady=10)
        
        # 书名
        ttk.Label(add_window, text="书名:").pack(anchor="w", padx=20, pady=2)
        title_var = tk.StringVar()
        ttk.Entry(add_window, textvariable=title_var, width=35).pack(pady=2)
        
        # 作者
        ttk.Label(add_window, text="作者:").pack(anchor="w", padx=20, pady=2)
        author_var = tk.StringVar()
        ttk.Entry(add_window, textvariable=author_var, width=35).pack(pady=2)
        
        # 出版社
        ttk.Label(add_window, text="出版社:").pack(anchor="w", padx=20, pady=2)
        publisher_var = tk.StringVar()
        ttk.Entry(add_window, textvariable=publisher_var, width=35).pack(pady=2)
        
        # 出版年份
        ttk.Label(add_window, text="出版年份:").pack(anchor="w", padx=20, pady=2)
        year_var = tk.StringVar()
        ttk.Entry(add_window, textvariable=year_var, width=35).pack(pady=2)
        
        # ISBN
        ttk.Label(add_window, text="ISBN:").pack(anchor="w", padx=20, pady=2)
        isbn_var = tk.StringVar()
        ttk.Entry(add_window, textvariable=isbn_var, width=35).pack(pady=2)
        
        def save_book():
            title = title_var.get().strip()
            author = author_var.get().strip()
            publisher = publisher_var.get().strip()
            year = year_var.get().strip()
            isbn = isbn_var.get().strip()
            
            if not title or not author:
                messagebox.showerror("错误", "书名和作者不能为空")
                return
            
            try:
                year = int(year) if year else None
            except ValueError:
                messagebox.showerror("错误", "出版年份必须是数字")
                return
            
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            try:
                c.execute('INSERT INTO books (title, author, publisher, year, isbn) VALUES (?, ?, ?, ?, ?)',
                         (title, author, publisher, year, isbn))
                conn.commit()
                messagebox.showinfo("成功", "图书添加成功")
                self.load_page(int(self.page_var.get()))  # 刷新当前页
                add_window.destroy()
            except sqlite3.IntegrityError:
                messagebox.showerror("错误", "ISBN已存在")
            finally:
                conn.close()
        
        ttk.Button(add_window, text="保存", command=save_book).pack(pady=15)
    
    def logout(self):
        self.server.shutdown()
        self.root.destroy()
        main()
    
    def on_closing(self):
        self.server.shutdown()
        self.root.destroy()

def main():
    init_db()
    
    # 先显示登录窗口
    login_root = tk.Tk()
    login_window = LoginWindow(login_root)
    login_root.mainloop()
    
    # 登录成功后显示主窗口
    if login_window.current_user:
        root = tk.Tk()
        main_window = BookManagerWindow(root, login_window.current_user)
        root.mainloop()

if __name__ == "__main__":
    main()