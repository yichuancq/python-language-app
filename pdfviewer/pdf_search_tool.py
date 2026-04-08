import os
from whoosh.index import create_in, open_dir
from whoosh.fields import Schema, TEXT, NUMERIC
from whoosh.qparser import QueryParser, MultifieldParser
from whoosh.analysis import RegexTokenizer, LowercaseFilter, StopFilter, StemFilter
from PyPDF2 import PdfReader
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter import ttk
import threading

# 定义停用词列表
STOP_WORDS = set([
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "has", "he", "in", "is", "it", "its", "of", "on", "that", "the",
    "to", "was", "were", "will", "with"
])

# 定义分析器，包含分词、小写转换、停用词过滤和词干提取
analyzer = RegexTokenizer() | LowercaseFilter() | StopFilter(stoplist=STOP_WORDS) | StemFilter()


def create_index(pdf_folder, index_folder, root):
    if not os.path.exists(index_folder):
        os.mkdir(index_folder)

    schema = Schema(
        title=TEXT(stored=True, analyzer=analyzer, field_boost=2.0),
        content=TEXT(stored=True, analyzer=analyzer),
        page_num=NUMERIC(stored=True)
    )
    ix = create_in(index_folder, schema)
    writer = ix.writer()

    pdf_files = []
    for root_path, _, files in os.walk(pdf_folder):
        for file in files:
            if file.endswith('.pdf'):
                pdf_files.append(os.path.join(root_path, file))

    total_files = len(pdf_files)
    for i, pdf_path in enumerate(pdf_files, start=1):
        try:
            with open(pdf_path, 'rb') as pdf_file:
                pdf_reader = PdfReader(pdf_file)
                for page_num, page in enumerate(pdf_reader.pages, start=1):
                    text = page.extract_text()
                    writer.add_document(
                        title=os.path.basename(pdf_path),
                        content=text,
                        page_num=page_num
                    )
        except Exception as e:
            print(f"Error reading {pdf_path}: {e}")
        progress = f"Creating index: {i}/{total_files}"
        root.title(f"PDF Search Tool - {progress}")

    writer.commit()
    root.title("PDF Search Tool - Index created successfully!")
    messagebox.showinfo("Info", "Index created successfully!")


def search_index(query_string, index_folder):
    ix = open_dir(index_folder)
    with ix.searcher() as searcher:
        # 使用多字段解析器，对标题和内容字段进行搜索
        parser = MultifieldParser(["title", "content"], ix.schema)
        query = parser.parse(query_string)
        results = searcher.search(query)
        result_list = []
        for result in results:
            title = result['title']
            page_num = result['page_num']
            content = result['content']
            start_index = content.find(query_string)
            if start_index != -1:
                # 计算关键字前 15 个汉字的起始位置
                start = max(0, start_index - 15)
                # 计算关键字后 15 个汉字的结束位置
                end = min(len(content), start_index + len(query_string) + 15)
                context = content[start:end]
                result_list.append((title, page_num, context))
        return result_list


def open_folder():
    global pdf_folder
    pdf_folder = filedialog.askdirectory()
    if pdf_folder:
        threading.Thread(target=create_index, args=(pdf_folder, index_folder, root)).start()


def perform_search():
    query = entry.get()
    if query:
        results = search_index(query, index_folder)
        # 清空表格
        for item in tree.get_children():
            tree.delete(item)
        for title, page_num, context in results:
            tree.insert("", "end", values=(title, page_num, context))


def on_window_resize(event):
    # 获取窗口当前宽度
    window_width = event.width
    # 平均分配列宽
    column_width = window_width // len(columns)
    for col in columns:
        tree.column(col, width=column_width)


if __name__ == "__main__":
    pdf_folder = 'your_pdf_folder'
    index_folder = 'index'

    root = tk.Tk()
    root.title("PDF Search Tool")
    # 设置窗口布局为 grid
    root.grid_rowconfigure(3, weight=1)
    root.grid_columnconfigure(0, weight=1)

    # 定义按钮样式
    button_style = {
        "font": ("Arial", 12),
        "bg": "#4CAF50",  # 背景色
        "fg": "white",  # 前景色
        "bd": 0,  # 边框宽度
        "relief": tk.RAISED,  # 边框样式
        "padx": 20,  # 水平内边距
        "pady": 10  # 垂直内边距
    }

    # 打开按钮
    open_button = tk.Button(root, text="Open Folder", command=open_folder, **button_style)
    open_button.grid(row=0, column=0, pady=20, sticky="ew")

    # 搜索框
    entry = tk.Entry(root, width=50, font=("Arial", 12))
    entry.grid(row=1, column=0, pady=20, sticky="ew")

    # 搜索按钮
    search_button = tk.Button(root, text="Search", command=perform_search, **button_style)
    search_button.grid(row=2, column=0, pady=20, sticky="ew")

    # 结果显示表格
    columns = ('Title', 'Page Number', 'Context')
    tree = ttk.Treeview(root, columns=columns, show='headings')
    for col in columns:
        tree.heading(col, text=col)
    tree.grid(row=3, column=0, sticky="nsew")

    # 绑定窗口大小变化事件
    root.bind("<Configure>", on_window_resize)

    root.mainloop()

    