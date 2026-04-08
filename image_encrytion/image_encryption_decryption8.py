import tkinter as tk
from tkinter import ttk, filedialog
from PIL import Image, ImageTk
from cryptography.fernet import Fernet
import os
import threading
import logging
import time
import subprocess

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


class ImageEncryptDecrypt:
    def __init__(self, root):
        self.root = root
        self.root.title("图片批量加密和解密")
        self.root.geometry("800x600")
        self.root.configure(bg="#f0f0f0")

        style = ttk.Style()
        style.theme_use('clam')
        # 美化表格
        style.configure("Treeview", background="#ffffff", foreground="black", fieldbackground="#ffffff",
                        rowheight=25, font=('Arial', 10), borderwidth=0, relief='flat')
        style.map("Treeview", background=[('selected', '#99c9ff')])
        style.configure("Treeview.Heading", background="#e0e0e0", foreground="black", font=('Arial', 10, 'bold'))
        style.map("Treeview.Heading", background=[('active', '#d0d0d0')])
        style.configure("TButton", padding=6, relief="flat", background="#e0e0e0")
        style.map("TButton", background=[('active', '#d0d0d0')])
        # 修改进度条样式为纯色绿色
        style.configure("Green.Horizontal.TProgressbar", background="green", troughcolor="#e0e0e0", borderwidth=0)
        # 定义隔行背景色
        style.configure("Treeview.Row1", background="#ffffff")
        style.configure("Treeview.Row2", background="#f0f0f0")

        # 创建表格框架
        self.tree_frame = tk.Frame(root, bg="#f0f0f0")
        self.tree_frame.pack(pady=20, fill=tk.BOTH, expand=True)

        # 创建表格，添加图片文件路径列
        self.tree = ttk.Treeview(self.tree_frame, columns=('序号', '文件名', '状态', '图片文件路径'), show='headings')
        self.tree.heading('序号', text='序号')
        self.tree.heading('文件名', text='文件名')
        self.tree.heading('状态', text='状态')
        self.tree.heading('图片文件路径', text='图片文件路径')
        self.tree.column('序号', width=50, anchor='center')
        self.tree.column('文件名', width=300, anchor='w')
        self.tree.column('状态', width=100, anchor='center')
        self.tree.column('图片文件路径', width=300, anchor='w')  # 设置新列的宽度和对齐方式

        # 创建垂直滚动条
        vsb = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        vsb.pack(side='right', fill='y')
        self.tree.configure(yscrollcommand=vsb.set)

        # 创建水平滚动条
        hsb = ttk.Scrollbar(self.tree_frame, orient="horizontal", command=self.tree.xview)
        hsb.pack(side='bottom', fill='x')
        self.tree.configure(xscrollcommand=hsb.set)

        # 将表格放置到框架中，使用 fill 和 expand 让表格填充框架并可扩展
        self.tree.pack(fill=tk.BOTH, expand=True)

        # 绑定点击事件
        self.tree.bind("<ButtonRelease-1>", self.on_tree_click)

        # 创建进度条框架
        self.progress_frame = tk.Frame(root, bg="#f0f0f0")
        self.progress_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=10)

        # 创建进度条，修改为确定模式并应用新样式
        self.progress = ttk.Progressbar(self.progress_frame, orient="horizontal", length=780, mode="determinate", style="Green.Horizontal.TProgressbar")
        self.progress.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # 创建进度标签
        self.progress_label = tk.Label(self.progress_frame, text="0%", bg="#f0f0f0")
        self.progress_label.pack(side=tk.RIGHT, padx=10)

        # 创建操作按钮框架
        button_frame = tk.Frame(root, bg="#f0f0f0")
        button_frame.pack(side=tk.BOTTOM, pady=10)

        # 创建打开按钮
        self.open_button = ttk.Button(button_frame, text="打开文件夹", command=self.open_folder)
        self.open_button.pack(side=tk.LEFT, padx=10)

        # 创建加密按钮
        self.encrypt_button = ttk.Button(button_frame, text="加密", command=self.start_encryption, state=tk.DISABLED)
        self.encrypt_button.pack(side=tk.LEFT, padx=10)

        # 创建解密按钮
        self.decrypt_button = ttk.Button(button_frame, text="解密", command=self.start_decryption, state=tk.DISABLED)
        self.decrypt_button.pack(side=tk.LEFT, padx=10)

        # 加载或生成密钥
        self.key_file = 'encryption_key.key'
        if os.path.exists(self.key_file):
            with open(self.key_file, 'rb') as f:
                self.key = f.read()
        else:
            self.key = Fernet.generate_key()
            with open(self.key_file, 'wb') as f:
                f.write(self.key)
        self.cipher_suite = Fernet(self.key)
        self.image_files = []
        self.ENCRYPTED_SUFFIX = ".encrypted"
        self.SUPPORTED_EXTENSIONS = ('.png', '.jpg', '.jpeg')

    def is_supported_image(self, file_name):
        """检查文件是否为支持的图片类型（包括加密后的）"""
        for ext in self.SUPPORTED_EXTENSIONS:
            if file_name.lower().endswith(ext) or file_name.lower().endswith(ext + self.ENCRYPTED_SUFFIX):
                return True
        return False

    def open_folder(self):
        folder_path = filedialog.askdirectory()
        if folder_path:
            # 清空表格数据
            for item in self.tree.get_children():
                self.tree.delete(item)
            logging.info(f"选择的文件夹路径: {folder_path}")

            self.image_files = []
            try:
                files = os.listdir(folder_path)
                logging.info(f"文件夹中的文件列表: {files}")
                for i, f in enumerate(files, start=1):
                    if self.is_supported_image(f):
                        file_path = os.path.join(folder_path, f)
                        self.image_files.append(file_path)
                        if f.endswith(self.ENCRYPTED_SUFFIX):
                            status = "已加密"
                        else:
                            status = "未加密"
                        # 根据行号奇偶性设置不同的背景色
                        tag = "Treeview.Row1" if i % 2 == 1 else "Treeview.Row2"
                        # 插入数据时添加图片文件路径
                        self.tree.insert('', 'end', values=(i, os.path.basename(file_path), status, file_path), tags=(tag,))
                        logging.info(f"插入文件: {os.path.basename(file_path)}, 状态: {status}")
            except Exception as e:
                logging.error(f"遍历文件夹时出错: {e}")

            # 检查是否有未加密的文件
            has_unencrypted = any(not f.endswith(self.ENCRYPTED_SUFFIX) for f in self.image_files)
            self.encrypt_button.config(state=tk.NORMAL if has_unencrypted else tk.DISABLED)
            self.decrypt_button.config(state=tk.NORMAL if any(f.endswith(self.ENCRYPTED_SUFFIX) for f in self.image_files) else tk.DISABLED)

    def start_encryption(self):
        self.encrypt_button.config(state=tk.DISABLED)
        self.decrypt_button.config(state=tk.NORMAL)
        self.progress['value'] = 0
        threading.Thread(target=self.encrypt_images).start()

    def encrypt_images(self):
        total_images = len(self.image_files)
        for index, file_path in enumerate(self.image_files, start=1):
            if not file_path.endswith(self.ENCRYPTED_SUFFIX):
                self.encrypt_image(file_path)
            progress_percentage = (index / total_images) * 100
            self.update_progress(progress_percentage)
            time.sleep(0.1)  # 模拟耗时操作

        # 加密完成后再次检查是否还有未加密的文件
        has_unencrypted = any(not f.endswith(self.ENCRYPTED_SUFFIX) for f in self.image_files)
        self.encrypt_button.config(state=tk.NORMAL if has_unencrypted else tk.DISABLED)

    def encrypt_image(self, file_path):
        try:
            with open(file_path, 'rb') as file:
                image_data = file.read()
            encrypted_data = self.cipher_suite.encrypt(image_data)
            new_file_path = file_path + self.ENCRYPTED_SUFFIX
            with open(new_file_path, 'wb') as file:
                file.write(encrypted_data)
            os.remove(file_path)
            for item in self.tree.get_children():
                if self.tree.item(item)['values'][1] == os.path.basename(file_path):
                    tag = self.tree.item(item, 'tags')[0]
                    self.tree.item(item, values=(self.tree.item(item)['values'][0], os.path.basename(new_file_path), '已加密', new_file_path), tags=(tag,))
                    break
            self.image_files = [new_file_path if f == file_path else f for f in self.image_files]
        except Exception as e:
            print(f"加密 {file_path} 时出错: {e}")

    def start_decryption(self):
        self.encrypt_button.config(state=tk.DISABLED)
        self.decrypt_button.config(state=tk.DISABLED)
        self.progress['value'] = 0
        threading.Thread(target=self.decrypt_images).start()

    def decrypt_images(self):
        total_images = len(self.image_files)
        for index, file_path in enumerate(self.image_files, start=1):
            if file_path.endswith(self.ENCRYPTED_SUFFIX):
                self.decrypt_image(file_path)
            progress_percentage = (index / total_images) * 100
            self.update_progress(progress_percentage)
            time.sleep(0.1)  # 模拟耗时操作

        # 解密完成后检查是否还有未加密的文件，以启用加密按钮
        has_unencrypted = any(not f.endswith(self.ENCRYPTED_SUFFIX) for f in self.image_files)
        self.encrypt_button.config(state=tk.NORMAL if has_unencrypted else tk.DISABLED)

    def decrypt_image(self, file_path):
        try:
            with open(file_path, 'rb') as file:
                encrypted_data = file.read()
            decrypted_data = self.cipher_suite.decrypt(encrypted_data)
            new_file_path = file_path.replace(self.ENCRYPTED_SUFFIX, "")
            with open(new_file_path, 'wb') as file:
                file.write(decrypted_data)
            os.remove(file_path)
            for item in self.tree.get_children():
                if self.tree.item(item)['values'][1] == os.path.basename(file_path):
                    tag = self.tree.item(item, 'tags')[0]
                    self.tree.item(item, values=(self.tree.item(item)['values'][0], os.path.basename(new_file_path), '已解密', new_file_path), tags=(tag,))
                    break
            self.image_files = [new_file_path if f == file_path else f for f in self.image_files]
        except Exception as e:
            print(f"解密 {file_path} 时出错: {e}")

    def update_progress(self, percentage):
        self.progress['value'] = percentage
        self.progress_label.config(text=f"{percentage:.2f}%")

    def on_tree_click(self, event):
        """处理表格点击事件"""
        # 获取点击的列索引
        col = self.tree.identify_column(event.x)
        if col == '#4':  # 检查是否点击的是图片文件路径列
            # 获取点击的行 ID
            item = self.tree.identify_row(event.y)
            if item:
                # 获取点击行的图片文件路径
                path = self.tree.item(item, 'values')[3]
                try:
                    if os.path.exists(path):
                        if os.name == 'nt':  # Windows 系统
                            os.startfile(path)
                        else:  # Linux 或 macOS 系统
                            subprocess.run(['open', path])
                    else:
                        print(f"文件 {path} 不存在。")
                except Exception as e:
                    print(f"打开文件 {path} 时出错: {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = ImageEncryptDecrypt(root)
    root.mainloop()

    