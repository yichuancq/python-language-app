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


root = tk.Tk()
root.title("PDF 文件查看器")
root.geometry("800x600")

button = tk.Button(root, text="打开 PDF 文件", command=open_pdf)
button.pack(pady=10)

navigation_frame = tk.Frame(root)
navigation_frame.pack(pady=5)

prev_button = tk.Button(navigation_frame, text="上一页", command=prev_page)
prev_button.pack(side=tk.LEFT, padx=5)

next_button = tk.Button(navigation_frame, text="下一页", command=next_page)
next_button.pack(side=tk.LEFT, padx=5)

canvas = tk.Canvas(root)
canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

scrollbar = Scrollbar(root, command=canvas.yview)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

canvas.config(yscrollcommand=scrollbar.set)
canvas.bind_all("<MouseWheel>", on_scroll)

doc = None
current_page = 0

root.mainloop()
    