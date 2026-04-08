import tkinter as tk
from tkinter import messagebox
import mysql.connector
from datetime import datetime, timedelta
import logging


# 配置日志记录
logging.basicConfig(filename='library.log', level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')


class LibraryManagementSystem:
    def __init__(self, root):
        self.root = root
        self.root.title("图书借阅管理系统")

        # 连接到 MySQL 数据库
        self.conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="123456",
            database="dbtest"
        )
        self.cursor = self.conn.cursor()

        # 创建必要的表
        self.create_tables()

        # 主菜单按钮
        self.add_book_button = tk.Button(root, text="添加图书", command=self.show_add_book_window)
        self.add_book_button.pack(pady=10)

        self.modify_book_button = tk.Button(root, text="修改图书信息", command=self.show_modify_book_window)
        self.modify_book_button.pack(pady=10)

        self.query_delete_button = tk.Button(root, text="查询/删除图书", command=self.show_query_delete_window)
        self.query_delete_button.pack(pady=10)

        self.add_user_button = tk.Button(root, text="添加借阅用户", command=self.show_add_user_window)
        self.add_user_button.pack(pady=10)

        self.add_category_button = tk.Button(root, text="添加书目类别", command=self.show_add_category_window)
        self.add_category_button.pack(pady=10)

        self.borrow_book_button = tk.Button(root, text="借阅图书", command=self.show_borrow_book_window)
        self.borrow_book_button.pack(pady=10)

        self.return_book_button = tk.Button(root, text="归还图书", command=self.show_return_book_window)
        self.return_book_button.pack(pady=10)

        self.admin_login_button = tk.Button(root, text="管理员登录", command=self.show_admin_login_window)
        self.admin_login_button.pack(pady=10)

        self.query_overdue_button = tk.Button(root, text="查询借阅超期和罚款记录", command=self.show_query_overdue_window)
        self.query_overdue_button.pack(pady=10)

        self.admin = False

    def create_tables(self):
        # 创建图书表
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS books (
                id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                author VARCHAR(255) NOT NULL,
                category VARCHAR(255) NOT NULL,
                is_borrowed BOOLEAN DEFAULT FALSE
            )
        """)
        # 创建用户表
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(255) NOT NULL
            )
        """)
        # 创建类别表
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                id INT AUTO_INCREMENT PRIMARY KEY,
                category_name VARCHAR(255) NOT NULL
            )
        """)
        # 创建借阅记录表
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS borrow_records (
                id INT AUTO_INCREMENT PRIMARY KEY,
                book_id INT NOT NULL,
                user_id INT NOT NULL,
                borrow_date DATE NOT NULL,
                return_date DATE,
                fee DECIMAL(10, 2) DEFAULT 0,
                FOREIGN KEY (book_id) REFERENCES books(id),
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        # 创建系统日志表
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS system_logs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                action VARCHAR(255) NOT NULL,
                timestamp DATETIME NOT NULL
            )
        """)
        self.conn.commit()

    def log_action(self, action):
        timestamp = datetime.now()
        sql = "INSERT INTO system_logs (action, timestamp) VALUES (%s, %s)"
        val = (action, timestamp)
        try:
            self.cursor.execute(sql, val)
            self.conn.commit()
            logging.info(action)
        except mysql.connector.Error as err:
            logging.error(f"记录日志到数据库时出错: {err}")

    def show_add_book_window(self):
        add_book_window = tk.Toplevel(self.root)
        add_book_window.title("添加图书")

        tk.Label(add_book_window, text="书名:").grid(row=0, column=0, padx=10, pady=5)
        title_entry = tk.Entry(add_book_window)
        title_entry.grid(row=0, column=1, padx=10, pady=5)

        tk.Label(add_book_window, text="作者:").grid(row=1, column=0, padx=10, pady=5)
        author_entry = tk.Entry(add_book_window)
        author_entry.grid(row=1, column=1, padx=10, pady=5)

        tk.Label(add_book_window, text="类别:").grid(row=2, column=0, padx=10, pady=5)
        category_entry = tk.Entry(add_book_window)
        category_entry.grid(row=2, column=1, padx=10, pady=5)

        def add_book():
            title = title_entry.get()
            author = author_entry.get()
            category = category_entry.get()
            if title and author and category:
                try:
                    sql = "INSERT INTO books (title, author, category) VALUES (%s, %s, %s)"
                    val = (title, author, category)
                    self.cursor.execute(sql, val)
                    self.conn.commit()
                    self.log_action(f"添加图书: {title}")
                    messagebox.showinfo("成功", "图书添加成功！")
                    add_book_window.destroy()
                except mysql.connector.Error as err:
                    messagebox.showerror("错误", f"添加图书时出错: {err}")
                    logging.error(f"添加图书时出错: {err}")
            else:
                messagebox.showerror("错误", "请填写完整信息！")

        add_button = tk.Button(add_book_window, text="添加", command=add_book)
        add_button.grid(row=3, column=0, columnspan=2, pady=10)

    def show_modify_book_window(self):
        modify_book_window = tk.Toplevel(self.root)
        modify_book_window.title("修改图书信息")

        tk.Label(modify_book_window, text="请输入要修改的图书书名:").grid(row=0, column=0, padx=10, pady=5)
        title_entry = tk.Entry(modify_book_window)
        title_entry.grid(row=0, column=1, padx=10, pady=5)

        def search_book():
            title = title_entry.get()
            sql = "SELECT * FROM books WHERE title = %s"
            self.cursor.execute(sql, (title,))
            book = self.cursor.fetchone()
            if book:
                # 显示修改界面
                modify_info_window = tk.Toplevel(modify_book_window)
                modify_info_window.title("修改图书信息")

                tk.Label(modify_info_window, text="书名:").grid(row=0, column=0, padx=10, pady=5)
                new_title_entry = tk.Entry(modify_info_window)
                new_title_entry.insert(0, book[1])
                new_title_entry.grid(row=0, column=1, padx=10, pady=5)

                tk.Label(modify_info_window, text="作者:").grid(row=1, column=0, padx=10, pady=5)
                new_author_entry = tk.Entry(modify_info_window)
                new_author_entry.insert(0, book[2])
                new_author_entry.grid(row=1, column=1, padx=10, pady=5)

                tk.Label(modify_info_window, text="类别:").grid(row=2, column=0, padx=10, pady=5)
                new_category_entry = tk.Entry(modify_info_window)
                new_category_entry.insert(0, book[3])
                new_category_entry.grid(row=2, column=1, padx=10, pady=5)

                def save_changes():
                    new_title = new_title_entry.get()
                    new_author = new_author_entry.get()
                    new_category = new_category_entry.get()
                    if new_title and new_author and new_category:
                        try:
                            sql = "UPDATE books SET title = %s, author = %s, category = %s WHERE id = %s"
                            val = (new_title, new_author, new_category, book[0])
                            self.cursor.execute(sql, val)
                            self.conn.commit()
                            self.log_action(f"修改图书信息: 原书名 {book[1]} -> 新书名 {new_title}")
                            messagebox.showinfo("成功", "图书信息修改成功！")
                            modify_info_window.destroy()
                        except mysql.connector.Error as err:
                            messagebox.showerror("错误", f"修改图书信息时出错: {err}")
                            logging.error(f"修改图书信息时出错: {err}")
                    else:
                        messagebox.showerror("错误", "请填写完整信息！")

                save_button = tk.Button(modify_info_window, text="保存修改", command=save_changes)
                save_button.grid(row=3, column=0, columnspan=2, pady=10)
            else:
                messagebox.showerror("错误", "未找到该图书！")

        search_button = tk.Button(modify_book_window, text="搜索", command=search_book)
        search_button.grid(row=1, column=0, columnspan=2, pady=10)

    def show_query_delete_window(self):
        query_delete_window = tk.Toplevel(self.root)
        query_delete_window.title("查询/删除图书")

        tk.Label(query_delete_window, text="请输入要查询/删除的图书书名:").grid(row=0, column=0, padx=10, pady=5)
        title_entry = tk.Entry(query_delete_window)
        title_entry.grid(row=0, column=1, padx=10, pady=5)

        def search_book():
            title = title_entry.get()
            sql = "SELECT * FROM books WHERE title = %s"
            self.cursor.execute(sql, (title,))
            book = self.cursor.fetchone()
            if book:
                result_text = f"书名: {book[1]}, 作者: {book[2]}, 类别: {book[3]}"
                messagebox.showinfo("查询结果", result_text)

                def delete_book():
                    if self.admin:
                        try:
                            sql = "DELETE FROM books WHERE id = %s"
                            self.cursor.execute(sql, (book[0],))
                            self.conn.commit()
                            self.log_action(f"删除图书: {book[1]}")
                            messagebox.showinfo("成功", "图书删除成功！")
                            query_delete_window.destroy()
                        except mysql.connector.Error as err:
                            messagebox.showerror("错误", f"删除图书时出错: {err}")
                            logging.error(f"删除图书时出错: {err}")
                    else:
                        messagebox.showerror("错误", "只有管理员才能删除图书！")

                delete_button = tk.Button(query_delete_window, text="删除该图书", command=delete_book)
                delete_button.grid(row=2, column=0, columnspan=2, pady=10)
            else:
                messagebox.showerror("错误", "未找到该图书！")

        search_button = tk.Button(query_delete_window, text="搜索", command=search_book)
        search_button.grid(row=1, column=0, columnspan=2, pady=10)

    def show_add_user_window(self):
        add_user_window = tk.Toplevel(self.root)
        add_user_window.title("添加借阅用户")

        tk.Label(add_user_window, text="用户名:").grid(row=0, column=0, padx=10, pady=5)
        username_entry = tk.Entry(add_user_window)
        username_entry.grid(row=0, column=1, padx=10, pady=5)

        def add_user():
            username = username_entry.get()
            if username:
                try:
                    sql = "INSERT INTO users (username) VALUES (%s)"
                    self.cursor.execute(sql, (username,))
                    self.conn.commit()
                    self.log_action(f"添加借阅用户: {username}")
                    messagebox.showinfo("成功", "借阅用户添加成功！")
                    add_user_window.destroy()
                except mysql.connector.Error as err:
                    messagebox.showerror("错误", f"添加用户时出错: {err}")
                    logging.error(f"添加用户时出错: {err}")
            else:
                messagebox.showerror("错误", "请输入用户名！")

        add_button = tk.Button(add_user_window, text="添加", command=add_user)
        add_button.grid(row=1, column=0, columnspan=2, pady=10)

    def show_add_category_window(self):
        add_category_window = tk.Toplevel(self.root)
        add_category_window.title("添加书目类别")

        tk.Label(add_category_window, text="类别名称:").grid(row=0, column=0, padx=10, pady=5)
        category_name_entry = tk.Entry(add_category_window)
        category_name_entry.grid(row=0, column=1, padx=10, pady=5)

        def add_category():
            category_name = category_name_entry.get()
            if category_name:
                try:
                    sql = "INSERT INTO categories (category_name) VALUES (%s)"
                    self.cursor.execute(sql, (category_name,))
                    self.conn.commit()
                    self.log_action(f"添加书目类别: {category_name}")
                    messagebox.showinfo("成功", "书目类别添加成功！")
                    add_category_window.destroy()
                except mysql.connector.Error as err:
                    messagebox.showerror("错误", f"添加类别时出错: {err}")
                    logging.error(f"添加类别时出错: {err}")
            else:
                messagebox.showerror("错误", "请输入类别名称！")

        add_button = tk.Button(add_category_window, text="添加", command=add_category)
        add_button.grid(row=1, column=0, columnspan=2, pady=10)

    def show_borrow_book_window(self):
        borrow_book_window = tk.Toplevel(self.root)
        borrow_book_window.title("借阅图书")

        tk.Label(borrow_book_window, text="请输入借阅用户 ID:").grid(row=0, column=0, padx=10, pady=5)
        user_id_entry = tk.Entry(borrow_book_window)
        user_id_entry.grid(row=0, column=1, padx=10, pady=5)

        tk.Label(borrow_book_window, text="请输入图书 ID:").grid(row=1, column=0, padx=10, pady=5)
        book_id_entry = tk.Entry(borrow_book_window)
        book_id_entry.grid(row=1, column=1, padx=10, pady=5)

        def borrow_book():
            user_id = user_id_entry.get()
            book_id = book_id_entry.get()
            if user_id and book_id:
                try:
                    # 检查图书是否可借
                    sql = "SELECT is_borrowed FROM books WHERE id = %s"
                    self.cursor.execute(sql, (book_id,))
                    result = self.cursor.fetchone()
                    if result and not result[0]:
                        borrow_date = datetime.now().date()
                        sql = "INSERT INTO borrow_records (book_id, user_id, borrow_date) VALUES (%s, %s, %s)"
                        val = (book_id, user_id, borrow_date)
                        self.cursor.execute(sql, val)

                        sql = "UPDATE books SET is_borrowed = TRUE WHERE id = %s"
                        self.cursor.execute(sql, (book_id,))
                        self.conn.commit()
                        self.log_action(f"用户 {user_id} 借阅图书 {book_id}")
                        messagebox.showinfo("成功", "图书借阅成功！")
                        borrow_book_window.destroy()
                    else:
                        messagebox.showerror("错误", "该图书已被借出！")
                except mysql.connector.Error as err:
                    messagebox.showerror("错误", f"借阅图书时出错: {err}")
                    logging.error(f"借阅图书时出错: {err}")
            else:
                messagebox.showerror("错误", "请输入完整信息！")

        borrow_button = tk.Button(borrow_book_window, text="借阅", command=borrow_book)
        borrow_button.grid(row=2, column=0, columnspan=2, pady=10)

    def show_return_book_window(self):
        return_book_window = tk.Toplevel(self.root)
        return_book_window.title("归还图书")

        tk.Label(return_book_window, text="请输入借阅记录 ID:").grid(row=0, column=0, padx=10, pady=5)
        record_id_entry = tk.Entry(return_book_window)
        record_id_entry.grid(row=0, column=1, padx=10, pady=5)

        def return_book():
            record_id = record_id_entry.get()
            if record_id:
                try:
                    # 获取借阅记录
                    sql = "SELECT book_id, borrow_date FROM borrow_records WHERE id = %s"
                    self.cursor.execute(sql, (record_id,))
                    record = self.cursor.fetchone()
                    if record:
                        book_id = record[0]
                        borrow_date = record[1]
                        return_date = datetime.now().date()
                        due_date = borrow_date + timedelta(days=14)  # 假设借阅期限为 14 天
                        if return_date > due_date:
                            days_overdue = (return_date - due_date).days
                            fee = days_overdue * 2
                            sql = "UPDATE borrow_records SET return_date = %s, fee = %s WHERE id = %s"
                            val = (return_date, fee, record_id)
                            self.cursor.execute(sql, val)
                            messagebox.showinfo("提示", f"图书归还成功，但已超期 {days_overdue} 天，需支付费用 {fee} 元。")
                        else:
                            sql = "UPDATE borrow_records SET return_date = %s WHERE id = %s"
                            val = (return_date, record_id)
                            self.cursor.execute(sql, val)
                            messagebox.showinfo("成功", "图书归还成功！")

                        sql = "UPDATE books SET is_borrowed = FALSE WHERE id = %s"
                        self.cursor.execute(sql, (book_id,))
                        self.conn.commit()
                        self.log_action(f"用户归还图书，记录 ID: {record_id}")
                        return_book_window.destroy()
                    else:
                        messagebox.showerror("错误", "未找到该借阅记录！")
                except mysql.connector.Error as err:
                    messagebox.showerror("错误", f"归还图书时出错: {err}")
                    logging.error(f"归还图书时出错: {err}")
            else:
                messagebox.showerror("错误", "请输入借阅记录 ID！")

        return_button = tk.Button(return_book_window, text="归还", command=return_book)
        return_button.grid(row=1, column=0, columnspan=2, pady=10)

    def show_admin_login_window(self):
        admin_login_window = tk.Toplevel(self.root)
        admin_login_window.title("管理员登录")

        tk.Label(admin_login_window, text="用户名:").grid(row=0, column=0, padx=10, pady=5)
        username_entry = tk.Entry(admin_login_window)
        username_entry.grid(row=0, column=1, padx=10, pady=5)

        tk.Label(admin_login_window, text="密码:").grid(row=1, column=0, padx=10, pady=5)
        password_entry = tk.Entry(admin_login_window, show="*")
        password_entry.grid(row=1, column=1, padx=10, pady=5)

        def login():
            username = username_entry.get()
            password = password_entry.get()
            # 这里简单假设管理员用户名和密码
            if username == "admin" and password == "admin123":
                self.admin = True
                messagebox.showinfo("成功", "管理员登录成功！")
                admin_login_window.destroy()
            else:
                messagebox.showerror("错误", "用户名或密码错误！")

        login_button = tk.Button(admin_login_window, text="登录", command=login)
        login_button.grid(row=2, column=0, columnspan=2, pady=10)

    def show_query_overdue_window(self):
        query_overdue_window = tk.Toplevel(self.root)
        query_overdue_window.title("查询借阅超期和罚款记录")

        tk.Label(query_overdue_window, text="请输入用户 ID:").grid(row=0, column=0, padx=10, pady=5)
        user_id_entry = tk.Entry(query_overdue_window)
        user_id_entry.grid(row=0, column=1, padx=10, pady=5)

        def query_overdue():
            user_id = user_id_entry.get()
            if user_id:
                try:
                    sql = """
                        SELECT books.title, borrow_records.borrow_date, borrow_records.return_date, borrow_records.fee
                        FROM borrow_records
                        JOIN books ON borrow_records.book_id = books.id
                        WHERE borrow_records.user_id = %s AND borrow_records.fee > 0
                    """
                    self.cursor.execute(sql, (user_id,))
                    records = self.cursor.fetchall()
                    if records:
                        result_text = "查询结果如下：\n"
                        for record in records:
                            title, borrow_date, return_date, fee = record
                            result_text += f"书名: {title}, 借阅日期: {borrow_date}, 归还日期: {return_date}, 罚款金额: {fee} 元\n"
                        messagebox.showinfo("查询结果", result_text)
                    else:
                        messagebox.showinfo("提示", "未找到该用户的超期和罚款记录。")
                except mysql.connector.Error as err:
                    messagebox.showerror("错误", f"查询超期和罚款记录时出错: {err}")
                    logging.error(f"查询超期和罚款记录时出错: {err}")
            else:
                messagebox.showerror("错误", "请输入用户 ID！")

        query_button = tk.Button(query_overdue_window, text="查询", command=query_overdue)
        query_button.grid(row=1, column=0, columnspan=2, pady=10)


if __name__ == "__main__":
    root = tk.Tk()
    app = LibraryManagementSystem(root)
    root.mainloop()
    