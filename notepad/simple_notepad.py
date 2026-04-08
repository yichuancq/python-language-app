import tkinter as tk
from tkinter import ttk, filedialog


def save_file():
    file_path = filedialog.asksaveasfilename(defaultextension=".txt",
                                             filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
    if file_path:
        try:
            with open(file_path, "w") as file:
                text = text_area.get("1.0", tk.END)
                file.write(text)
        except Exception as e:
            print(f"保存文件时出错: {e}")


def open_file():
    file_path = filedialog.askopenfilename(filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
    if file_path:
        try:
            with open(file_path, "r") as file:
                text = file.read()
                text_area.delete("1.0", tk.END)
                text_area.insert(tk.END, text)
        except Exception as e:
            print(f"打开文件时出错: {e}")


def update_line_numbers(event=None):
    line_numbers = ""
    num_lines = text_area.index('end - 1 line').split('.')[0]
    for i in range(1, int(num_lines) + 1):
        line_numbers += str(i) + '\n'
    line_number_area.delete('1.0', tk.END)
    line_number_area.insert('1.0', line_numbers)


root = tk.Tk()
root.title("简单记事本")
root.geometry("800x600")

# 创建菜单栏
menu_bar = tk.Menu(root)
file_menu = tk.Menu(menu_bar, tearoff=0)
file_menu.add_command(label="打开", command=open_file)
file_menu.add_command(label="保存", command=save_file)
file_menu.add_separator()
file_menu.add_command(label="退出", command=root.quit)
menu_bar.add_cascade(label="文件", menu=file_menu)
root.config(menu=menu_bar)

# 创建主框架
main_frame = ttk.Frame(root, padding="10")
main_frame.pack(fill=tk.BOTH, expand=True)

# 创建行号显示区域
line_number_area = tk.Text(main_frame, width=4, padx=4, pady=4, takefocus=0, border=0,
                           background='#f0f0f0', state='disabled', wrap='none')
line_number_area.pack(side=tk.LEFT, fill=tk.Y)

# 创建文本编辑区域和滚动条
text_area = tk.Text(main_frame)
text_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
text_area.bind('<KeyRelease>', update_line_numbers)
text_area.bind('<MouseWheel>', update_line_numbers)

scrollbar = ttk.Scrollbar(main_frame, command=text_area.yview)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
text_area.config(yscrollcommand=scrollbar.set)

# 初始化行号
update_line_numbers()

root.mainloop()
    