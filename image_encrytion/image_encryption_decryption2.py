import tkinter as tk
from tkinter import ttk, filedialog
from PIL import Image, ImageTk
from cryptography.fernet import Fernet
import os
import threading


class ImageEncryptDecrypt:
    def __init__(self, root):
        self.root = root
        self.root.title("图片批量加密和解密")
        self.root.geometry("800x600")

        # 创建表格框架
        self.tree_frame = tk.Frame(root)
        self.tree_frame.pack(pady=20, fill=tk.BOTH, expand=True)

        # 创建表格
        self.tree = ttk.Treeview(self.tree_frame, columns=('文件名', '状态'), show='headings')
        self.tree.heading('文件名', text='文件名')
        self.tree.heading('状态', text='状态')
        self.tree.pack(fill=tk.BOTH, expand=True)

        # 创建垂直滚动条
        vsb = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        vsb.pack(side='right', fill='y')
        self.tree.configure(yscrollcommand=vsb.set)

        # 创建水平滚动条
        hsb = ttk.Scrollbar(self.tree_frame, orient="horizontal", command=self.tree.xview)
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

        # 创建操作按钮框架
        button_frame = tk.Frame(root)
        button_frame.pack(side=tk.BOTTOM, pady=10)

        # 创建打开按钮
        self.open_button = tk.Button(button_frame, text="打开文件夹", command=self.open_folder)
        self.open_button.pack(side=tk.LEFT, padx=10)

        # 创建解密按钮
        self.decrypt_button = tk.Button(button_frame, text="解密", command=self.start_decryption, state=tk.DISABLED)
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
        self.encrypted_files = []

    def open_folder(self):
        folder_path = filedialog.askdirectory()
        if folder_path:
            self.decrypt_button.config(state=tk.NORMAL)
            threading.Thread(target=self.process_images, args=(folder_path,)).start()

    def process_images(self, folder_path):
        image_files = [f for f in os.listdir(folder_path) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
        total_images = len(image_files)
        self.encrypted_files = []

        for index, image_file in enumerate(image_files, start=1):
            file_path = os.path.join(folder_path, image_file)
            self.tree.insert('', 'end', values=(image_file, '待处理'))
            self.encrypt_image(file_path)
            self.encrypted_files.append(file_path)
            progress_percentage = (index / total_images) * 100
            self.update_progress(progress_percentage)

    def encrypt_image(self, file_path):
        try:
            with open(file_path, 'rb') as file:
                image_data = file.read()
            encrypted_data = self.cipher_suite.encrypt(image_data)
            with open(file_path, 'wb') as file:
                file.write(encrypted_data)
            item = self.tree.get_children()[-1]
            self.tree.item(item, values=(os.path.basename(file_path), '已加密'))
        except Exception as e:
            print(f"加密 {file_path} 时出错: {e}")

    def start_decryption(self):
        threading.Thread(target=self.decrypt_images).start()

    def decrypt_images(self):
        total_images = len(self.encrypted_files)
        for index, file_path in enumerate(self.encrypted_files, start=1):
            self.decrypt_image(file_path)
            progress_percentage = (index / total_images) * 100
            self.update_progress(progress_percentage)

    def decrypt_image(self, file_path):
        try:
            with open(file_path, 'rb') as file:
                encrypted_data = file.read()
            decrypted_data = self.cipher_suite.decrypt(encrypted_data)
            with open(file_path, 'wb') as file:
                file.write(decrypted_data)
            # 查找对应的表格项并更新状态
            for item in self.tree.get_children():
                if self.tree.item(item)['values'][0] == os.path.basename(file_path):
                    self.tree.item(item, values=(os.path.basename(file_path), '已解密'))
                    break
        except Exception as e:
            print(f"解密 {file_path} 时出错: {e}")

    def update_progress(self, percentage):
        self.progress['value'] = percentage
        self.progress_label.config(text=f"{percentage:.2f}%")


if __name__ == "__main__":
    root = tk.Tk()
    app = ImageEncryptDecrypt(root)
    root.mainloop()

    