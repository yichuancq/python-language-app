import tkinter as tk
from tkinter import filedialog


def update_line_numbers(event=None):
    # 获取文本内容的总行数
    num_lines = text_widget.index('end - 1 line').split('.')[0]
    # 获取当前可见的第一行和最后一行
    first_visible = text_widget.index("@0,0").split('.')[0]
    last_visible = text_widget.index("@0,%d" % text_widget.winfo_height()).split('.')[0]

    line_numbers = ''
    for i in range(int(first_visible), int(last_visible) + 1):
        line_numbers += f'{i}\n'

    line_number_widget.config(state=tk.NORMAL)
    line_number_widget.delete('1.0', tk.END)
    line_number_widget.insert('1.0', line_numbers)
    line_number_widget.config(state=tk.DISABLED)


def open_file():
    file_path = filedialog.askopenfilename(filetypes=[("Java files", "*.java"), ("C# files", "*.cs"),
                                                      ("Text files", "*.txt")])
    if file_path:
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
                text_widget.delete('1.0', tk.END)
                text_widget.insert('1.0', content)
            update_line_numbers()
        except Exception as e:
            print(f"Error opening file: {e}")


def on_text_scroll(*args):
    text_widget.yview(*args)
    update_line_numbers()


root = tk.Tk()
root.title("文本查看器")

# 创建行号显示区域
line_number_widget = tk.Text(root, width=4, padx=4, takefocus=0, border=0,
                             background='lightgray', state=tk.DISABLED)
line_number_widget.pack(side=tk.LEFT, fill=tk.Y)

# 取消行号文本框的鼠标滚轮事件绑定
def disable_mouse_wheel(event):
    return "break"
line_number_widget.bind("<MouseWheel>", disable_mouse_wheel)

# 创建文本显示区域
text_widget = tk.Text(root)
text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

# 创建垂直滚动条
scrollbar = tk.Scrollbar(root, command=on_text_scroll)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
text_widget['yscrollcommand'] = scrollbar.set

# 绑定事件以更新行号
text_widget.bind('<KeyRelease>', update_line_numbers)
text_widget.bind('<MouseWheel>', update_line_numbers)

# 创建打开文件按钮
open_button = tk.Button(root, text="打开文件", command=open_file)
open_button.pack(side=tk.TOP, fill=tk.X)

root.mainloop()
    