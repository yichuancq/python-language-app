#    host="localhost",
#    user="root",
#    password="123456",
#    database="dbtest"
import tkinter as tk
from tkinter import messagebox, ttk
import mysql.connector
import threading


class BookManagementApp:
    def __init__(self, root):
        self.root = root
        self.root.title("图书管理系统")
        self.root.geometry("800x600")

        # 创建主界面容器
        self.main_frame = tk.Frame(self.root)
        self.main_frame.pack(fill=tk.BOTH, expand=True)

        # 创建菜单栏
        menubar = tk.Menu(self.root)
        book_menu = tk.Menu(menubar, tearoff=0)
        book_menu.add_command(label="添加", command=lambda: self.open_subwindow("添加"))
        book_menu.add_command(label="删除", command=lambda: self.open_subwindow("删除"))
        book_menu.add_command(label="修改", command=lambda: self.open_subwindow("修改"))
        book_menu.add_command(label="查询列表", command=lambda: self.open_subwindow("查询列表"))
        menubar.add_cascade(label="图书管理", menu=book_menu)
        self.root.config(menu=menubar)

        # 连接数据库
        try:
            self.conn = mysql.connector.connect(
                host="localhost",
                user="root",
                password="123456",
                database="dbtest"
            )
            self.cursor = self.conn.cursor()
            # 创建图书表（如果不存在）
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS books (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    title VARCHAR(255) NOT NULL,
                    author VARCHAR(255) NOT NULL
                )
            ''')
            self.conn.commit()
        except mysql.connector.Error as err:
            messagebox.showerror("数据库连接错误", f"错误信息: {err}")

    def open_subwindow(self, action):
        # 创建子窗口
        subwindow = tk.Toplevel(self.root)
        subwindow.title(f"{action} 操作子窗口")
        subwindow.geometry("800x600")
        # 允许子窗口最大化、最小化和关闭
        subwindow.resizable(True, True)
        # 绑定子窗口最大化事件
        subwindow.bind("<Configure>", self.on_subwindow_resize)

        if action == "添加":
            self.create_add_widgets(subwindow)
        elif action == "删除":
            self.create_delete_widgets(subwindow)
        elif action == "修改":
            self.create_update_widgets(subwindow)
        elif action == "查询列表":
            self.create_query_widgets(subwindow)

    def on_subwindow_resize(self, event):
        # 子窗口大小改变时的处理，最大化时填充到父窗口
        subwindow = event.widget
        if subwindow.state() == 'zoomed':
            width = self.root.winfo_width()
            height = self.root.winfo_height()
            subwindow.geometry(f"{width}x{height}+0+0")

    def create_add_widgets(self, subwindow):
        tk.Label(subwindow, text="书名:").grid(row=0, column=0)
        title_entry = tk.Entry(subwindow)
        title_entry.grid(row=0, column=1)

        tk.Label(subwindow, text="作者:").grid(row=1, column=0)
        author_entry = tk.Entry(subwindow)
        author_entry.grid(row=1, column=1)

        def add_book():
            title = title_entry.get()
            author = author_entry.get()
            if title and author:
                try:
                    self.cursor.execute("INSERT INTO books (title, author) VALUES (%s, %s)", (title, author))
                    self.conn.commit()
                    messagebox.showinfo("成功", "图书添加成功")
                except mysql.connector.Error as err:
                    messagebox.showerror("错误", f"添加图书时出错: {err}")
            else:
                messagebox.showerror("错误", "请输入书名和作者")

        tk.Button(subwindow, text="添加", command=add_book).grid(row=2, column=0, columnspan=2)

    def create_delete_widgets(self, subwindow):
        tk.Label(subwindow, text="图书 ID:").grid(row=0, column=0)
        id_entry = tk.Entry(subwindow)
        id_entry.grid(row=0, column=1)

        def delete_book():
            book_id = id_entry.get()
            if book_id:
                try:
                    self.cursor.execute("DELETE FROM books WHERE id = %s", (book_id,))
                    if self.cursor.rowcount > 0:
                        self.conn.commit()
                        messagebox.showinfo("成功", "图书删除成功")
                    else:
                        messagebox.showinfo("提示", "未找到该 ID 的图书")
                except mysql.connector.Error as err:
                    messagebox.showerror("错误", f"删除图书时出错: {err}")
            else:
                messagebox.showerror("错误", "请输入图书 ID")

        tk.Button(subwindow, text="删除", command=delete_book).grid(row=1, column=0, columnspan=2)

    def create_update_widgets(self, subwindow):
        tk.Label(subwindow, text="图书 ID:").grid(row=0, column=0)
        id_entry = tk.Entry(subwindow)
        id_entry.grid(row=0, column=1)

        tk.Label(subwindow, text="新书名:").grid(row=1, column=0)
        title_entry = tk.Entry(subwindow)
        title_entry.grid(row=1, column=1)

        tk.Label(subwindow, text="新作者:").grid(row=2, column=0)
        author_entry = tk.Entry(subwindow)
        author_entry.grid(row=2, column=1)

        def update_book():
            book_id = id_entry.get()
            title = title_entry.get()
            author = author_entry.get()
            if book_id and (title or author):
                try:
                    update_query = "UPDATE books SET "
                    values = []
                    if title:
                        update_query += "title = %s"
                        values.append(title)
                        if author:
                            update_query += ", author = %s"
                            values.append(author)
                    elif author:
                        update_query += "author = %s"
                        values.append(author)
                    update_query += " WHERE id = %s"
                    values.append(book_id)

                    self.cursor.execute(update_query, tuple(values))
                    if self.cursor.rowcount > 0:
                        self.conn.commit()
                        messagebox.showinfo("成功", "图书信息更新成功")
                    else:
                        messagebox.showinfo("提示", "未找到该 ID 的图书")
                except mysql.connector.Error as err:
                    messagebox.showerror("错误", f"更新图书信息时出错: {err}")
            else:
                messagebox.showerror("错误", "请输入图书 ID 和要更新的信息")

        tk.Button(subwindow, text="修改", command=update_book).grid(row=3, column=0, columnspan=2)

    def create_query_widgets(self, subwindow):
        tk.Label(subwindow, text="查询条件（书名或作者）:").pack()
        query_entry = tk.Entry(subwindow)
        query_entry.pack()

        # 创建表格
        columns = ('ID', '书名', '作者')
        tree = ttk.Treeview(subwindow, columns=columns, show='headings')
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=100)
        tree.pack(fill=tk.BOTH, expand=True)

        page = 1
        page_size = 10

        def query_books():
            nonlocal page
            query = query_entry.get()
            try:
                if query:
                    sql = "SELECT * FROM books WHERE title LIKE %s OR author LIKE %s LIMIT %s OFFSET %s"
                    params = (f"%{query}%", f"%{query}%", page_size, (page - 1) * page_size)
                else:
                    sql = "SELECT * FROM books LIMIT %s OFFSET %s"
                    params = (page_size, (page - 1) * page_size)
                self.cursor.execute(sql, params)
                rows = self.cursor.fetchall()

                # 清空表格
                for item in tree.get_children():
                    tree.delete(item)

                if rows:
                    for row in rows:
                        tree.insert('', 'end', values=row)
                else:
                    messagebox.showinfo("提示", "未找到符合条件的图书。")
            except mysql.connector.Error as err:
                messagebox.showerror("错误", f"查询图书时出错: {err}")

        def prev_page():
            nonlocal page
            if page > 1:
                page -= 1
                query_books()

        def next_page():
            nonlocal page
            query = query_entry.get()
            if query:
                count_sql = "SELECT COUNT(*) FROM books WHERE title LIKE %s OR author LIKE %s"
                count_params = (f"%{query}%", f"%{query}%")
            else:
                count_sql = "SELECT COUNT(*) FROM books"
                count_params = ()
            self.cursor.execute(count_sql, count_params)
            total_count = self.cursor.fetchone()[0]
            total_pages = (total_count + page_size - 1) // page_size
            if page < total_pages:
                page += 1
                query_books()

        def run_query_in_thread():
            thread = threading.Thread(target=query_books)
            thread.start()

        def on_double_click(event):
            item = tree.selection()[0]
            values = tree.item(item, "values")
            book_id = values[0]
            title = values[1]
            author = values[2]

            # 创建编辑窗口
            edit_window = tk.Toplevel(subwindow)
            edit_window.title("编辑图书信息")

            tk.Label(edit_window, text="图书 ID:").grid(row=0, column=0)
            id_label = tk.Label(edit_window, text=book_id)
            id_label.grid(row=0, column=1)

            tk.Label(edit_window, text="书名:").grid(row=1, column=0)
            title_entry = tk.Entry(edit_window)
            title_entry.insert(0, title)
            title_entry.grid(row=1, column=1)

            tk.Label(edit_window, text="作者:").grid(row=2, column=0)
            author_entry = tk.Entry(edit_window)
            author_entry.insert(0, author)
            author_entry.grid(row=2, column=1)

            def save_changes():
                new_title = title_entry.get()
                new_author = author_entry.get()
                if new_title or new_author:
                    try:
                        update_query = "UPDATE books SET "
                        values = []
                        if new_title:
                            update_query += "title = %s"
                            values.append(new_title)
                            if new_author:
                                update_query += ", author = %s"
                                values.append(new_author)
                        elif new_author:
                            update_query += "author = %s"
                            values.append(new_author)
                        update_query += " WHERE id = %s"
                        values.append(book_id)

                        self.cursor.execute(update_query, tuple(values))
                        if self.cursor.rowcount > 0:
                            self.conn.commit()
                            messagebox.showinfo("成功", "图书信息更新成功")
                            edit_window.destroy()
                            query_books()
                        else:
                            messagebox.showinfo("提示", "未找到该 ID 的图书")
                    except mysql.connector.Error as err:
                        messagebox.showerror("错误", f"更新图书信息时出错: {err}")
                else:
                    messagebox.showerror("错误", "请输入要更新的信息")

            tk.Button(edit_window, text="保存修改", command=save_changes).grid(row=3, column=0, columnspan=2)

        tree.bind("<Double-1>", on_double_click)

        button_frame = tk.Frame(subwindow)
        button_frame.pack()
        tk.Button(button_frame, text="查询", command=run_query_in_thread).pack(side=tk.LEFT)
        tk.Button(button_frame, text="上一页", command=prev_page).pack(side=tk.LEFT)
        tk.Button(button_frame, text="下一页", command=next_page).pack(side=tk.LEFT)

        # 初始加载所有图书
        run_query_in_thread()


if __name__ == "__main__":
    root = tk.Tk()
    app = BookManagementApp(root)
    root.mainloop()
    