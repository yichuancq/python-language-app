import socket
import threading
import tkinter as tk
from tkinter import filedialog
import os


class ChatClient:
    def __init__(self, root, host='127.0.0.1', port=8888):
        self.root = root
        self.root.title("一对一聊天客户端")
        self.root.geometry("400x600")
        self.root.configure(bg="#f0f0f0")

        self.host = host
        self.port = port
        self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.is_connected = False

        input_frame = tk.Frame(self.root, bg="#f0f0f0")
        input_frame.pack(pady=10)

        tk.Label(input_frame, text="你的名字:", bg="#f0f0f0").grid(row=0, column=0)
        self.name_entry = tk.Entry(input_frame, width=30)
        self.name_entry.grid(row=0, column=1)

        tk.Label(input_frame, text="对方名字:", bg="#f0f0f0").grid(row=1, column=0)
        self.target_entry = tk.Entry(input_frame, width=30)
        self.target_entry.grid(row=1, column=1)

        tk.Label(input_frame, text="消息内容:", bg="#f0f0f0").grid(row=2, column=0)
        self.message_entry = tk.Entry(input_frame, width=30)
        self.message_entry.grid(row=2, column=1)

        button_frame = tk.Frame(self.root, bg="#f0f0f0")
        button_frame.pack(pady=10)

        self.connect_button = tk.Button(button_frame, text="连接服务器", command=self.connect_to_server, bg="#4CAF50", fg="white")
        self.connect_button.pack(side=tk.LEFT, padx=5)

        self.send_button = tk.Button(button_frame, text="发送文字", command=self.send_text, bg="#2196F3", fg="white", state=tk.DISABLED)
        self.send_button.pack(side=tk.LEFT, padx=5)

        self.send_file_button = tk.Button(button_frame, text="发送文件", command=self.send_file, bg="#FF9800", fg="white", state=tk.DISABLED)
        self.send_file_button.pack(side=tk.LEFT, padx=5)

        self.chat_text = tk.Text(self.root, height=20, width=40)
        self.chat_text.pack(pady=10)
        self.chat_text.configure(state=tk.DISABLED)

        self.client_name = ""

    def connect_to_server(self):
        self.client_name = self.name_entry.get()
        if not self.client_name:
            tk.messagebox.showerror("错误", "请输入你的名字")
            return
        try:
            self.client_socket.connect((self.host, self.port))
            self.client_socket.send(self.client_name.encode('utf-8'))
            self.is_connected = True

            receive_thread = threading.Thread(target=self.receive_messages)
            receive_thread.start()

            self.connect_button.config(state=tk.DISABLED)
            self.send_button.config(state=tk.NORMAL)
            self.send_file_button.config(state=tk.NORMAL)
        except Exception as e:
            tk.messagebox.showerror("连接错误", f"无法连接到服务器: {str(e)}")

    def send_text(self):
        if not self.is_connected:
            tk.messagebox.showerror("错误", "未连接到服务器，请先连接")
            return
        message = self.message_entry.get()
        if message:
            target_name = self.target_entry.get()
            if not target_name:
                tk.messagebox.showerror("错误", "请输入对方的名字")
                return
            full_message = f"{target_name}:{message}"
            try:
                self.client_socket.send(full_message.encode('utf-8'))
                self._append_message(f"你: {message}")
                self.message_entry.delete(0, tk.END)
            except ConnectionResetError:
                self.handle_connection_reset()

    def send_file(self):
        if not self.is_connected:
            tk.messagebox.showerror("错误", "未连接到服务器，请先连接")
            return
        file_path = filedialog.askopenfilename()
        if file_path:
            file_name = os.path.basename(file_path)
            target_name = self.target_entry.get()
            if not target_name:
                tk.messagebox.showerror("错误", "请输入对方的名字")
                return
            file_size = os.path.getsize(file_path)
            header = f"FILE:{target_name}:{file_name}:{file_size}"
            try:
                self.client_socket.send(header.encode('utf-8'))
                with open(file_path, 'rb') as file:
                    while True:
                        data = file.read(1024)
                        if not data:
                            break
                        self.client_socket.send(data)
                self._append_message(f"你发送了文件: {file_name}")
            except ConnectionResetError:
                self.handle_connection_reset()

    def receive_messages(self):
        try:
            while self.is_connected:
                data = self.client_socket.recv(1024)
                if not data:
                    break
                message = data.decode('utf-8')
                if message.startswith("FILE:"):
                    parts = message.split(':', 3)
                    sender_name = parts[0].split('FILE:')[1]
                    file_name = parts[2]
                    file_size = int(parts[3])
                    file_data = bytearray()
                    received_size = 0
                    while received_size < file_size:
                        chunk = self.client_socket.recv(min(1024, file_size - received_size))
                        if not chunk:
                            break
                        file_data.extend(chunk)
                        received_size += len(chunk)

                    self.root.after(0, lambda: self.show_file_download_dialog(sender_name, file_name, bytes(file_data)))
                else:
                    self.root.after(0, lambda: self._append_message(message))
        except ConnectionResetError:
            self.handle_connection_reset()
        except Exception:
            pass

    def show_file_download_dialog(self, sender_name, file_name, file_data):
        if self.is_image_file(file_name):
            if tk.messagebox.askyesno("图片接收", f"收到来自 {sender_name} 的图片 {file_name}，是否下载？"):
                file_path = filedialog.asksaveasfilename(defaultextension=self.get_file_extension(file_name))
                if file_path:
                    try:
                        with open(file_path, 'wb') as file:
                            file.write(file_data)
                        tk.messagebox.showinfo("提示", f"已保存图片: {file_name}")
                    except Exception as e:
                        tk.messagebox.showerror("保存错误", f"保存图片时出错: {str(e)}")
        else:
            if tk.messagebox.askyesno("文件接收", f"收到来自 {sender_name} 的文件 {file_name}，是否下载？"):
                file_path = filedialog.asksaveasfilename()
                if file_path:
                    try:
                        with open(file_path, 'wb') as file:
                            file.write(file_data)
                        tk.messagebox.showinfo("提示", f"已保存文件: {file_name}")
                    except Exception as e:
                        tk.messagebox.showerror("保存错误", f"保存文件时出错: {str(e)}")

    def is_image_file(self, file_name):
        image_extensions = [".jpg", ".jpeg", ".png", ".gif", ".bmp"]
        file_extension = os.path.splitext(file_name)[1].lower()
        return file_extension in image_extensions

    def get_file_extension(self, file_name):
        return os.path.splitext(file_name)[1]

    def _append_message(self, message):
        self.chat_text.configure(state=tk.NORMAL)
        self.chat_text.insert(tk.END, f"{message}\n")
        self.chat_text.configure(state=tk.DISABLED)
        self.chat_text.see(tk.END)

    def handle_connection_reset(self):
        self.is_connected = False
        tk.messagebox.showerror("连接错误", "与服务器的连接已断开，请重新连接")
        self.connect_button.config(state=tk.NORMAL)
        self.send_button.config(state=tk.DISABLED)
        self.send_file_button.config(state=tk.DISABLED)


if __name__ == "__main__":
    root = tk.Tk()
    client = ChatClient(root)
    root.mainloop()
    