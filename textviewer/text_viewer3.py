import tkinter as tk
from tkinter import filedialog
import re

# Java 关键字列表
JAVA_KEYWORDS = [
    "abstract", "assert", "boolean", "break", "byte", "case", "catch", "char", "class", "const",
    "continue", "default", "do", "double", "else", "enum", "extends", "final", "finally",
    "float", "for", "goto", "if", "implements", "import", "instanceof", "int", "interface",
    "long", "native", "new", "package", "private", "protected", "public", "return", "short",
    "static", "strictfp", "super", "switch", "synchronized", "this", "throw", "throws",
    "transient", "try", "void", "volatile", "while"
]


def update_line_numbers(event=None):
    num_lines = text_widget.index('end - 1 line').split('.')[0]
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
            highlight_java_keywords()
            update_line_numbers()
        except Exception as e:
            print(f"Error opening file: {e}")


def highlight_java_keywords():
    text_widget.tag_configure("java_keyword", foreground="red")
    content = text_widget.get("1.0", tk.END)
    for keyword in JAVA_KEYWORDS:
        pattern = r'\b{}\b'.format(re.escape(keyword))
        for match in re.finditer(pattern, content):
            start_index = text_widget.index(f"1.0 + {match.start()}c")
            end_index = text_widget.index(f"1.0 + {match.end()}c")
            text_widget.tag_add("java_keyword", start_index, end_index)


def on_text_scroll(*args):
    text_widget.yview(*args)
    update_line_numbers()


root = tk.Tk()
root.title("文本查看器")

line_number_widget = tk.Text(root, width=4, padx=4, takefocus=0, border=0,
                             background='lightgray', state=tk.DISABLED)
line_number_widget.pack(side=tk.LEFT, fill=tk.Y)


def disable_mouse_wheel(event):
    return "break"


line_number_widget.bind("<MouseWheel>", disable_mouse_wheel)

text_widget = tk.Text(root)
text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

scrollbar = tk.Scrollbar(root, command=on_text_scroll)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
text_widget['yscrollcommand'] = scrollbar.set

text_widget.bind('<KeyRelease>', update_line_numbers)
text_widget.bind('<MouseWheel>', update_line_numbers)

open_button = tk.Button(root, text="打开文件", command=open_file)
open_button.pack(side=tk.TOP, fill=tk.X)

root.mainloop()
    