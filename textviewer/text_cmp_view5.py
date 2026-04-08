import tkinter as tk
from tkinter import filedialog, ttk
import re
import configparser

# Java 关键字列表
JAVA_KEYWORDS = [
    "abstract", "assert", "boolean", "break", "byte", "case", "catch", "char", "class", "const",
    "continue", "default", "do", "double", "else", "enum", "extends", "final", "finally",
    "float", "for", "goto", "if", "implements", "import", "instanceof", "int", "interface",
    "long", "native", "new", "package", "private", "protected", "public", "return", "short",
    "static", "strictfp", "super", "switch", "synchronized", "this", "throw", "throws",
    "transient", "try", "void", "volatile", "while"
]

# 配置文件路径
CONFIG_FILE = "config.ini"


def update_line_numbers(text_widget, line_number_widget, event=None):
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


def open_file(text_widget):
    file_path = filedialog.askopenfilename(filetypes=[("Java files", "*.java"), ("C# files", "*.cs"),
                                                      ("Text files", "*.txt")])
    if file_path:
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
                text_widget.delete('1.0', tk.END)
                text_widget.insert('1.0', content)
            highlight_java_keywords(text_widget)
            compare_text()
        except Exception as e:
            print(f"Error opening file: {e}")


def highlight_java_keywords(text_widget):
    text_widget.tag_configure("java_keyword", foreground="red")
    content = text_widget.get("1.0", tk.END)
    for keyword in JAVA_KEYWORDS:
        pattern = r'\b{}\b'.format(re.escape(keyword))
        for match in re.finditer(pattern, content):
            start_index = text_widget.index(f"1.0 + {match.start()}c")
            end_index = text_widget.index(f"1.0 + {match.end()}c")
            text_widget.tag_add("java_keyword", start_index, end_index)


def on_text_scroll(text_widget1, line_number_widget1, text_widget2, line_number_widget2, *args):
    text_widget1.yview(*args)
    text_widget2.yview(*args)
    update_line_numbers(text_widget1, line_number_widget1)
    update_line_numbers(text_widget2, line_number_widget2)


def disable_mouse_wheel(event):
    return "break"


def compare_text():
    text1 = text_widget1.get("1.0", tk.END).splitlines()
    text2 = text_widget2.get("1.0", tk.END).splitlines()

    # 清除之前的高亮
    text_widget1.tag_remove("diff", "1.0", tk.END)
    text_widget2.tag_remove("diff", "1.0", tk.END)

    max_lines = max(len(text1), len(text2))
    for i in range(max_lines):
        line1 = text1[i] if i < len(text1) else ""
        line2 = text2[i] if i < len(text2) else ""

        if line1 != line2:
            start_index1 = f"{i + 1}.0"
            end_index1 = f"{i + 1}.end"
            start_index2 = f"{i + 1}.0"
            end_index2 = f"{i + 1}.end"

            text_widget1.tag_add("diff", start_index1, end_index1)
            text_widget2.tag_add("diff", start_index2, end_index2)


def switch_theme(theme):
    if theme == "black":
        bg_color = "black"
        fg_color = "white"
    elif theme == "gray":
        bg_color = "gray"
        fg_color = "white"
    else:  # white
        bg_color = "white"
        fg_color = "black"

    text_widget1.config(bg=bg_color, fg=fg_color)
    text_widget2.config(bg=bg_color, fg=fg_color)
    line_number_widget1.config(bg=bg_color, fg=fg_color)
    line_number_widget2.config(bg=bg_color, fg=fg_color)
    open_button1.config(style=f"{theme}.TButton")
    open_button2.config(style=f"{theme}.TButton")
    export_button.config(style=f"{theme}.TButton")

    # 保存主题到配置文件
    config = configparser.ConfigParser()
    config['Settings'] = {'theme': theme}
    with open(CONFIG_FILE, 'w') as configfile:
        config.write(configfile)


def load_theme():
    config = configparser.ConfigParser()
    try:
        config.read(CONFIG_FILE)
        theme = config.get('Settings', 'theme', fallback='white')
        switch_theme(theme)
    except (configparser.NoSectionError, configparser.NoOptionError):
        switch_theme('white')


def export_differences():
    text1 = text_widget1.get("1.0", tk.END).splitlines()
    text2 = text_widget2.get("1.0", tk.END).splitlines()
    max_lines = max(len(text1), len(text2))
    differences = []

    for i in range(max_lines):
        line1 = text1[i] if i < len(text1) else ""
        line2 = text2[i] if i < len(text2) else ""
        if line1 != line2:
            differences.append(f"行号: {i + 1}\n左边文件内容: {line1}\n右边文件内容: {line2}\n\n")

    if differences:
        file_path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt")])
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as file:
                    file.writelines(differences)
                print("差异文本已成功导出。")
            except Exception as e:
                print(f"导出文件时出错: {e}")
    else:
        print("未发现差异内容。")


root = tk.Tk()
root.title("文本查看器")

# 菜单栏
menubar = tk.Menu(root)
theme_menu = tk.Menu(menubar, tearoff=0)
theme_menu.add_command(label="黑色主题", command=lambda: switch_theme("black"))
theme_menu.add_command(label="灰色主题", command=lambda: switch_theme("gray"))
theme_menu.add_command(label="白色主题", command=lambda: switch_theme("white"))
menubar.add_cascade(label="主题切换", menu=theme_menu)
root.config(menu=menubar)

# 样式设置
style = ttk.Style()
style.theme_use('default')
style.configure('black.TButton', foreground='white', background='black', font=('Arial', 10))
style.configure('gray.TButton', foreground='white', background='gray', font=('Arial', 10))
style.configure('white.TButton', foreground='black', background='white', font=('Arial', 10))

# 左边的行号和文本框
line_number_widget1 = tk.Text(root, width=4, padx=4, takefocus=0, border=0,
                              background='lightgray', state=tk.DISABLED,
                              font=('Arial', 10))
line_number_widget1.pack(side=tk.LEFT, fill=tk.Y)
line_number_widget1.bind("<MouseWheel>", disable_mouse_wheel)

text_widget1 = tk.Text(root, font=('Arial', 10), bd=0, relief=tk.FLAT,
                       highlightthickness=1, highlightbackground='gray')
text_widget1.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

# 右边的行号和文本框
line_number_widget2 = tk.Text(root, width=4, padx=4, takefocus=0, border=0,
                              background='lightgray', state=tk.DISABLED,
                              font=('Arial', 10))
line_number_widget2.pack(side=tk.LEFT, fill=tk.Y)
line_number_widget2.bind("<MouseWheel>", disable_mouse_wheel)

text_widget2 = tk.Text(root, font=('Arial', 10), bd=0, relief=tk.FLAT,
                       highlightthickness=1, highlightbackground='gray')
text_widget2.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

# 滚动条
scrollbar = tk.Scrollbar(root, command=lambda *args: on_text_scroll(text_widget1, line_number_widget1, text_widget2, line_number_widget2, *args))
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
text_widget1['yscrollcommand'] = scrollbar.set
text_widget2['yscrollcommand'] = scrollbar.set

# 绑定事件
text_widget1.bind('<KeyRelease>', lambda event: update_line_numbers(text_widget1, line_number_widget1))
text_widget1.bind('<MouseWheel>', lambda event: update_line_numbers(text_widget1, line_number_widget1))
text_widget2.bind('<KeyRelease>', lambda event: update_line_numbers(text_widget2, line_number_widget2))
text_widget2.bind('<MouseWheel>', lambda event: update_line_numbers(text_widget2, line_number_widget2))

# 打开文件按钮
open_button1 = ttk.Button(root, text="打开左边文件", command=lambda: open_file(text_widget1), style='white.TButton')
open_button1.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)

open_button2 = ttk.Button(root, text="打开右边文件", command=lambda: open_file(text_widget2), style='white.TButton')
open_button2.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)

# 导出差异按钮
export_button = ttk.Button(root, text="导出差异", command=export_differences, style='white.TButton')
export_button.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)

# 配置高亮标签
text_widget1.tag_configure("diff", background="yellow")
text_widget2.tag_configure("diff", background="yellow")

# 加载主题
load_theme()

root.mainloop()
    