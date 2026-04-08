import tkinter as tk
from tkinter import ttk, filedialog
import pandas as pd
import threading


class ExcelImporter:
    def __init__(self, root):
        self.root = root
        self.root.title("Excel 文件导入器 - 进度: 0%")
        self.root.geometry("800x600")

        # 创建导入按钮
        self.import_button = tk.Button(root, text="导入 Excel 文件", command=self.start_import)
        self.import_button.pack(pady=20)

        # 创建表格框架
        self.tree_frame = tk.Frame(root)
        self.tree_frame.pack(pady=20, fill=tk.BOTH, expand=True)

        # 创建表格
        self.tree = ttk.Treeview(self.tree_frame)
        self.tree.pack(fill=tk.BOTH, expand=True)

        # 创建样式对象以设置滚动条样式
        style = ttk.Style()
        style.theme_use('default')
        style.configure("Vertical.TScrollbar", gripcount=0,
                        background="#ccc", darkcolor="#ccc", lightcolor="#ccc",
                        troughcolor="#eee", bordercolor="#ccc", arrowcolor="#000")
        style.configure("Horizontal.TScrollbar", gripcount=0,
                        background="#ccc", darkcolor="#ccc", lightcolor="#ccc",
                        troughcolor="#eee", bordercolor="#ccc", arrowcolor="#000")

        # 创建垂直滚动条
        vsb = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview, style="Vertical.TScrollbar")
        vsb.pack(side='right', fill='y')
        self.tree.configure(yscrollcommand=vsb.set)

        # 创建水平滚动条
        hsb = ttk.Scrollbar(self.tree_frame, orient="horizontal", command=self.tree.xview, style="Horizontal.TScrollbar")
        hsb.pack(side='bottom', fill='x')
        self.tree.configure(xscrollcommand=hsb.set)

        # 创建进度条框架
        self.progress_frame = tk.Frame(root)
        self.progress_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=10)

        # 创建进度条
        self.progress = ttk.Progressbar(self.progress_frame, orient="horizontal", length=780, mode="determinate")
        self.progress.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # 创建进度标签
        self.progress_label = tk.Label(self.progress_frame, text="0%")
        self.progress_label.pack(side=tk.RIGHT, padx=10)

    def start_import(self):
        # 选择 Excel 文件
        file_path = filedialog.askopenfilename(filetypes=[("Excel files", "*.xlsx;*.xls")])
        if file_path:
            # 在新线程中执行导入操作
            threading.Thread(target=self.import_excel, args=(file_path,)).start()

    def import_excel(self, file_path):
        try:
            # 读取 Excel 文件
            df = pd.read_excel(file_path)
            total_rows = len(df)

            # 配置表格列
            self.tree["columns"] = tuple(df.columns)
            for col in df.columns:
                self.tree.heading(col, text=col)
                self.tree.column(col, width=100)

            # 插入数据到表格并更新进度
            for index, row in df.iterrows():
                values = tuple(row)
                self.tree.insert('', 'end', values=values)
                progress_percentage = (index + 1) / total_rows * 100
                self.update_progress(progress_percentage)

        except Exception as e:
            print(f"导入文件时出错: {e}")

    def update_progress(self, percentage):
        self.progress['value'] = percentage
        self.progress_label.config(text=f"{percentage:.2f}%")
        self.root.title(f"Excel 文件导入器 - 进度: {percentage:.2f}%")


if __name__ == "__main__":
    root = tk.Tk()
    app = ExcelImporter(root)
    root.mainloop()
    