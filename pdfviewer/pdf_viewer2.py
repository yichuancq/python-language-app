import tkinter as tk
from tkinter import filedialog, Scrollbar
import fitz  # PyMuPDF


def open_pdf():
    file_path = filedialog.askopenfilename(filetypes=[("PDF files", "*.pdf")])
    if file_path:
        global doc
        doc = fitz.open(file_path)
        global current_page
        current_page = 0
        show_page(current_page)
        populate_preview()


def show_page(page_num):
    if 0 <= page_num < doc.page_count:
        canvas.delete("all")
        page = doc.load_page(page_num)
        pix = page.get_pixmap()
        img = tk.PhotoImage(data=pix.tobytes())
        canvas.create_image(0, 0, anchor=tk.NW, image=img)
        canvas.image = img
        # 显示页号
        canvas.create_text(10, 10, text=f"第 {page_num + 1} 页 / 共 {doc.page_count} 页", fill="white", anchor=tk.NW)
        canvas.yview_moveto(0)
        global current_page
        current_page = page_num


def on_scroll(event):
    canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")


def next_page():
    global current_page
    if current_page < doc.page_count - 1:
        current_page += 1
        show_page(current_page)


def prev_page():
    global current_page
    if current_page > 0:
        current_page -= 1
        show_page(current_page)


def populate_preview():
    preview_canvas.delete("all")
    y_offset = 0

    def create_navigation_callback(page_num):
        return lambda event: navigate_to_page(page_num)

    for i in range(doc.page_count):
        page = doc.load_page(i)
        # 生成微缩图
        mat = fitz.Matrix(0.2, 0.2)
        pix = page.get_pixmap(matrix=mat)
        img = tk.PhotoImage(data=pix.tobytes())
        preview_canvas.create_image(10, y_offset, anchor=tk.NW, image=img, tags=(f"page_{i}",))
        preview_canvas.image = img
        preview_canvas.create_text(10, y_offset + pix.height + 5, text=f"第 {i + 1} 页", anchor=tk.NW)
        y_offset += pix.height + 20
    preview_canvas.config(scrollregion=preview_canvas.bbox(tk.ALL))
    for i in range(doc.page_count):
        preview_canvas.tag_bind(f"page_{i}", "<Button-1>", create_navigation_callback(i))


def navigate_to_page(page_num):
    show_page(page_num)


root = tk.Tk()
root.title("PDF 文件查看器")
root.geometry("1000x600")

# 打开文件按钮
button = tk.Button(root, text="打开 PDF 文件", command=open_pdf)
button.pack(pady=10)

# 导航按钮框架
navigation_frame = tk.Frame(root)
navigation_frame.pack(pady=5)

prev_button = tk.Button(navigation_frame, text="上一页", command=prev_page)
prev_button.pack(side=tk.LEFT, padx=5)

next_button = tk.Button(navigation_frame, text="下一页", command=next_page)
next_button.pack(side=tk.LEFT, padx=5)

# 主窗口分割为左右两部分
main_frame = tk.Frame(root)
main_frame.pack(fill=tk.BOTH, expand=True)

# 左边的微缩预览窗口
preview_canvas = tk.Canvas(main_frame, width=200)
preview_canvas.pack(side=tk.LEFT, fill=tk.Y)
preview_scrollbar = Scrollbar(main_frame, command=preview_canvas.yview)
preview_scrollbar.pack(side=tk.LEFT, fill=tk.Y)
preview_canvas.config(yscrollcommand=preview_scrollbar.set)

# 右边的主显示窗口
canvas = tk.Canvas(main_frame)
canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
scrollbar = Scrollbar(main_frame, command=canvas.yview)
scrollbar.pack(side=tk.LEFT, fill=tk.Y)
canvas.config(yscrollcommand=scrollbar.set)
canvas.bind_all("<MouseWheel>", on_scroll)

doc = None
current_page = 0

root.mainloop()
    