import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import socket
import threading
import sqlite3
import logging
import os
import datetime
import shutil
from PIL import Image, ImageTk
import io

# 配置日志
logging.basicConfig(
    filename='wechat.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

class WeChatClient:
    def __init__(self, root):
        self.root = root
        self.root.title("仿微信")
        self.root.geometry("900x600")
        self.username = None
        self.socket = None
        self.connected = False
        self.current_chat = None
        self.setup_login_frame()
        
        # 创建下载目录
        self.download_dir = os.path.join(os.path.expanduser("~"), "Downloads", "WeChatFiles")
        if not os.path.exists(self.download_dir):
            os.makedirs(self.download_dir)

    def setup_login_frame(self):
        """设置登录界面"""
        self.login_frame = tk.Frame(self.root)
        self.login_frame.pack(fill=tk.BOTH, expand=True)
        
        # Logo
        logo_frame = tk.Frame(self.login_frame)
        logo_frame.pack(pady=20)
        
        try:
            logo = tk.Label(logo_frame, text="仿微信", font=("Arial", 24, "bold"))
            logo.pack()
        except:
            pass
        
        # 用户名输入
        input_frame = tk.Frame(self.login_frame)
        input_frame.pack(pady=20)
        
        tk.Label(input_frame, text="用户名:").grid(row=0, column=0, padx=5, pady=5)
        self.username_entry = tk.Entry(input_frame, width=20)
        self.username_entry.grid(row=0, column=1, padx=5, pady=5)
        self.username_entry.insert(0, f"user{datetime.datetime.now().second}")
        
        # 登录按钮
        login_btn = tk.Button(input_frame, text="登录", command=self.login, width=10)
        login_btn.grid(row=1, column=0, columnspan=2, pady=10)

    def setup_main_frame(self):
        """设置主界面"""
        self.main_frame = tk.Frame(self.root)
        
        # 左侧好友列表
        self.sidebar_frame = tk.Frame(self.main_frame, width=250, bg='#f0f0f0', bd=1, relief=tk.RIDGE)
        self.sidebar_frame.pack(side=tk.LEFT, fill=tk.Y)
        self.sidebar_frame.pack_propagate(False)
        
        # 好友列表标题
        tk.Label(self.sidebar_frame, text="通讯录", font=("Arial", 12, "bold"), bg='#f0f0f0').pack(pady=5)
        
        # 添加好友按钮
        add_friend_btn = tk.Button(self.sidebar_frame, text="添加好友", command=self.add_friend_dialog)
        add_friend_btn.pack(fill=tk.X, padx=5, pady=5)
        
        # 好友列表
        self.friends_frame = tk.Frame(self.sidebar_frame, bg='#ffffff')
        self.friends_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.friends_listbox = tk.Listbox(self.friends_frame, bg='#ffffff', selectbackground='#d0d0d0')
        self.friends_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.friends_listbox.bind('<<ListboxSelect>>', self.on_friend_select)
        
        # 滚动条
        scrollbar = tk.Scrollbar(self.friends_frame, orient="vertical", command=self.friends_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.friends_listbox.config(yscrollcommand=scrollbar.set)
        
        # 右侧聊天区域
        self.chat_frame = tk.Frame(self.main_frame)
        self.chat_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # 聊天头部
        self.chat_header = tk.Frame(self.chat_frame, height=50, bg='#f0f0f0', bd=1, relief=tk.RIDGE)
        self.chat_header.pack(fill=tk.X)
        
        self.chat_header_label = tk.Label(self.chat_header, text="", font=("Arial", 12, "bold"), bg='#f0f0f0')
        self.chat_header_label.pack(side=tk.LEFT, padx=10, pady=10)
        
        # 返回按钮
        back_btn = tk.Button(self.chat_header, text="返回", command=self.back_to_contacts)
        back_btn.pack(side=tk.LEFT, padx=5, pady=5)
        
        # 聊天消息区域
        self.chat_messages = tk.Frame(self.chat_frame, bg='#ffffff')
        self.chat_messages.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.message_canvas = tk.Canvas(self.chat_messages, bg='#ffffff')
        self.message_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 滚动条
        self.scrollbar = tk.Scrollbar(self.chat_messages, orient="vertical", command=self.message_canvas.yview)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.message_canvas.config(yscrollcommand=self.scrollbar.set)
        
        self.message_frame = tk.Frame(self.message_canvas, bg='#ffffff')
        self.canvas_window = self.message_canvas.create_window((0, 0), window=self.message_frame, anchor="nw", tags="message_frame")
        
        self.message_frame.bind("<Configure>", self.on_frame_configure)
        self.message_canvas.bind("<Configure>", self.on_canvas_configure)
        
        # 聊天输入区域
        self.chat_input_frame = tk.Frame(self.chat_frame, height=100, bg='#f0f0f0', bd=1, relief=tk.RIDGE)
        self.chat_input_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # 文本输入
        self.text_entry = tk.Text(self.chat_input_frame, height=3)
        self.text_entry.pack(fill=tk.X, padx=5, pady=5)
        
        # 按钮区域
        button_frame = tk.Frame(self.chat_input_frame)
        button_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # 图片按钮
        self.img_btn = tk.Button(button_frame, text="图片", command=self.send_image)
        self.img_btn.pack(side=tk.LEFT, padx=5)
        
        # 文件按钮
        self.file_btn = tk.Button(button_frame, text="文件", command=self.send_file)
        self.file_btn.pack(side=tk.LEFT, padx=5)
        
        # 发送按钮
        self.send_btn = tk.Button(button_frame, text="发送", command=self.send_text)
        self.send_btn.pack(side=tk.RIGHT, padx=5)
        
        # 绑定事件
        self.text_entry.bind('<Return>', lambda e: self.send_text())

    def login(self):
        """登录服务器"""
        username = self.username_entry.get().strip()
        if not username:
            messagebox.showerror("错误", "请输入用户名")
            return
        
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect(('localhost', 9999))
            
            # 发送用户名
            self.socket.sendall(username.encode('utf-8'))
            
            # 等待响应
            response = self.socket.recv(1024).decode('utf-8', errors='ignore')
            
            if response == 'CONNECT_SUCCESS':
                self.username = username
                self.connected = True
                
                # 保存登录信息
                with open('login.txt', 'w', encoding='utf-8') as f:
                    f.write(username)
                
                # 切换到主界面
                self.login_frame.pack_forget()
                self.setup_main_frame()
                self.fetch_friends()
                
                # 启动消息接收线程
                threading.Thread(target=self.receive_messages, daemon=True).start()
                
            elif response == 'USERNAME_EXISTS':
                messagebox.showerror("错误", "用户名已存在")
            else:
                messagebox.showerror("错误", "连接服务器失败")
                
        except Exception as e:
            logging.error(f"登录错误: {e}")
            messagebox.showerror("连接错误", "无法连接到服务器，请检查服务器是否运行")

    def fetch_friends(self):
        """获取好友列表"""
        try:
            # 发送获取好友请求
            self.socket.sendall('GET_FRIENDS'.encode('utf-8'))
            
            # 接收好友列表
            data = self.socket.recv(4096).decode('utf-8', errors='ignore')
            friends = data.split(',')
            
            # 清空列表
            self.friends_listbox.delete(0, tk.END)
            
            # 添加好友
            for friend in friends:
                if friend:
                    self.friends_listbox.insert(tk.END, friend)
                    
            logging.info(f"获取好友列表成功: {friends}")
            
        except Exception as e:
            logging.error(f"获取好友列表错误: {e}")
            messagebox.showerror("错误", "获取好友列表失败")

    def on_friend_select(self, event):
        """选择好友"""
        if not self.friends_listbox.curselection():
            return
            
        index = self.friends_listbox.curselection()[0]
        friend = self.friends_listbox.get(index)
        
        self.current_chat = friend
        self.chat_header_label.config(text=f"与 {friend} 聊天中")
        
        # 清空消息区域
        for widget in self.message_frame.winfo_children():
            widget.destroy()
            
        # 加载历史消息
        self.load_history_messages()

    def load_history_messages(self):
        """加载历史消息"""
        if not self.current_chat:
            return
            
        try:
            conn = sqlite3.connect('wechat.db')
            c = conn.cursor()
            c.execute('''
                SELECT sender, content, timestamp, type 
                FROM messages 
                WHERE (sender = ? AND receiver = ?) OR (sender = ? AND receiver = ?)
                ORDER BY timestamp ASC
            ''', (self.username, self.current_chat, self.current_chat, self.username))
            
            messages = c.fetchall()
            conn.close()
            
            # 显示消息
            for sender, content, timestamp, msg_type in messages:
                self.display_message(sender, content, timestamp, msg_type)
                
            # 滚动到底部
            self.message_canvas.update_idletasks()
            self.message_canvas.yview_moveto(1.0)
            
        except Exception as e:
            logging.error(f"加载历史消息错误: {e}")
            messagebox.showerror("错误", "加载历史消息失败")

    def display_message(self, sender, content, timestamp, msg_type):
        """显示消息"""
        is_self = (sender == self.username)
        
        # 创建消息框架
        msg_frame = tk.Frame(self.message_frame, bg='#ffffff', padx=10, pady=5)
        msg_frame.pack(fill=tk.X, pady=5)
        
        # 时间标签
        time_label = tk.Label(msg_frame, text=timestamp, font=("Arial", 8), bg='#ffffff', fg='#888888')
        time_label.pack(anchor=tk.W, pady=2)
        
        # 文本消息
        if msg_type == 'TEXT':
            msg_label = tk.Label(msg_frame, text=content, font=("Arial", 10), bg='#ffffff', wraplength=400, justify=tk.LEFT)
            msg_label.pack(anchor=tk.W, pady=5)
            
        # 图片消息
        elif msg_type == 'IMAGE':
            try:
                # 从base64解码图片
                img_data = content
                img = Image.open(io.BytesIO(img_data))
                
                # 调整图片大小
                img.thumbnail((200, 200))
                photo = ImageTk.PhotoImage(img)
                
                # 保存引用，防止垃圾回收
                label = tk.Label(msg_frame, image=photo, bg='#ffffff')
                label.image = photo
                label.pack(anchor=tk.W, pady=5)
                
                # 添加图片保存按钮
                save_btn = tk.Button(msg_frame, text="保存图片", 
                                   command=lambda p=img, n=f"{timestamp}_{sender}_image.png": self.save_file(p, n))
                save_btn.pack(anchor=tk.W)
                
            except Exception as e:
                logging.error(f"显示图片错误: {e}")
                error_label = tk.Label(msg_frame, text="图片加载失败", font=("Arial", 10), bg='#ffffff', fg='#ff0000')
                error_label.pack(anchor=tk.W, pady=5)
                
        # 文件消息
        elif msg_type == 'FILE':
            try:
                # 假设content是文件路径
                file_path = content
                
                # 创建文件消息框架
                file_frame = tk.Frame(msg_frame, bg='#ffffff')
                file_frame.pack(fill=tk.X, pady=5)
                
                # 文件名标签
                filename = os.path.basename(file_path)
                file_label = tk.Label(file_frame, text=f"文件: {filename}", font=("Arial", 10), bg='#ffffff', fg='#0000ff', cursor='hand2')
                file_label.pack(anchor=tk.W)
                file_label.bind('<Button-1>', lambda e, path=file_path: self.open_file(path))
                
                # 文件大小
                file_size = os.path.getsize(file_path)
                size_label = tk.Label(file_frame, text=f"大小: {self.format_size(file_size)}", font=("Arial", 8), bg='#ffffff', fg='#888888')
                size_label.pack(anchor=tk.W)
                
                # 保存文件按钮
                save_btn = tk.Button(file_frame, text="保存文件", 
                                   command=lambda p=file_path, n=f"{timestamp}_{sender}_file": self.save_file(p, n))
                save_btn.pack(anchor=tk.W)
                
            except Exception as e:
                logging.error(f"显示文件错误: {e}")
                error_label = tk.Label(msg_frame, text="文件加载失败", font=("Arial", 10), bg='#ffffff', fg='#ff0000')
                error_label.pack(anchor=tk.W, pady=5)
        
        # 设置消息背景色
        if is_self:
            msg_frame.config(bg='#dcf8c6')
            time_label.config(fg='#000000')
        else:
            msg_frame.config(bg='#ffffff')

    def format_size(self, size):
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.2f} {unit}"
            size /= 1024.0
        return f"{size:.2f} TB"

    def on_frame_configure(self, event):
        """调整消息画布滚动区域"""
        self.message_canvas.configure(scrollregion=self.message_canvas.bbox("all"))

    def on_canvas_configure(self, event):
        """调整消息框架宽度"""
        self.message_canvas.itemconfig(self.canvas_window, width=event.width)

    def send_text(self):
        """发送文本消息"""
        if not self.connected or not self.current_chat:
            messagebox.showerror("错误", "未连接到服务器或未选择聊天对象")
            return
            
        message = self.text_entry.get("1.0", tk.END).strip()
        if not message:
            return
            
        try:
            # 发送消息头
            header = f"TEXT|{self.current_chat}|{len(message)}".encode('utf-8')
            self.socket.sendall(header)
            
            # 发送消息内容
            self.socket.sendall(message.encode('utf-8'))
            
            # 显示消息
            timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            self.display_message(self.username, message, timestamp, 'TEXT')
            
            # 清空输入框
            self.text_entry.delete("1.0", tk.END)
            
            # 保存消息到数据库
            self.save_message_to_db(self.username, self.current_chat, message, 'TEXT')
            
        except Exception as e:
            logging.error(f"发送文本消息错误: {e}")
            messagebox.showerror("发送错误", "文本消息发送失败")

    def send_image(self):
        """发送图片"""
        if not self.connected or not self.current_chat:
            messagebox.showerror("错误", "未连接到服务器或未选择聊天对象")
            return
            
        filepath = filedialog.askopenfilename(
            title="选择图片",
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.gif *.bmp")]
        )
        
        if not filepath:
            return
            
        try:
            # 读取图片
            with open(filepath, 'rb') as f:
                img_data = f.read()
                
            # 发送消息头
            header = f"IMAGE|{self.current_chat}|{len(img_data)}".encode('utf-8')
            self.socket.sendall(header)
            
            # 发送文件名
            filename = os.path.basename(filepath)
            self.socket.sendall(filename.encode('utf-8'))
            
            # 发送图片数据
            self.socket.sendall(img_data)
            
            # 显示消息
            timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            self.display_message(self.username, img_data, timestamp, 'IMAGE')
            
            # 保存消息到数据库
            self.save_message_to_db(self.username, self.current_chat, img_data, 'IMAGE', filename)
            
        except Exception as e:
            logging.error(f"发送图片错误: {e}")
            messagebox.showerror("发送错误", "图片发送失败")

    def send_file(self):
        """发送文件"""
        if not self.connected or not self.current_chat:
            messagebox.showerror("错误", "未连接到服务器或未选择聊天对象")
            return
            
        filepath = filedialog.askopenfilename(title="选择文件")
        
        if not filepath:
            return
            
        try:
            # 读取文件
            with open(filepath, 'rb') as f:
                file_data = f.read()
                
            # 发送消息头
            header = f"FILE|{self.current_chat}|{len(file_data)}".encode('utf-8')
            self.socket.sendall(header)
            
            # 发送文件名
            filename = os.path.basename(filepath)
            self.socket.sendall(filename.encode('utf-8'))
            
            # 发送文件数据
            self.socket.sendall(file_data)
            
            # 显示消息
            timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            self.display_message(self.username, file_data, timestamp, 'FILE')
            
            # 保存消息到数据库
            self.save_message_to_db(self.username, self.current_chat, file_data, 'FILE', filename)
            
        except Exception as e:
            logging.error(f"发送文件错误: {e}")
            messagebox.showerror("发送错误", "文件发送失败")

    def save_message_to_db(self, sender, receiver, content, msg_type, filename=None):
        """保存消息到数据库"""
        try:
            conn = sqlite3.connect('wechat.db')
            c = conn.cursor()
            c.execute('''
                INSERT INTO messages (sender, receiver, content, timestamp, type)
                VALUES (?, ?, ?, ?, ?)
            ''', (sender, receiver, content, datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), msg_type))
            conn.commit()
            conn.close()
        except Exception as e:
            logging.error(f"保存消息到数据库错误: {e}")

    def receive_messages(self):
        """接收消息"""
        try:
            while self.connected:
                # 接收消息头
                header = self.socket.recv(1024).decode('utf-8', errors='ignore')
                if not header:
                    break
                    
                parts = header.strip().split('|', 2)
                if len(parts) < 3:
                    continue
                    
                msg_type, sender, remaining = parts[0], parts[1], parts[2]
                
                # 解析内容长度
                if '|' in remaining:
                    content_len_part, _ = remaining.split('|', 1)
                    content_length = int(content_len_part)
                else:
                    content_length = int(remaining)
                    
                # 根据消息类型处理
                if msg_type == 'TEXT':
                    # 接收文本消息
                    content = self.socket.recv(content_length).decode('utf-8', errors='ignore')
                    
                    # 显示消息
                    if sender:
                        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        self.display_message(sender, content, timestamp, 'TEXT')
                        
                        # 保存消息到数据库
                        self.save_message_to_db(sender, self.username, content, 'TEXT')
                        
                elif msg_type == 'IMAGE' or msg_type == 'FILE':
                    # 接收文件名
                    filename = self.socket.recv(1024).decode('utf-8', errors='ignore')
                    
                    # 接收内容
                    content = b''
                    remaining = content_length
                    while remaining > 0:
                        chunk = self.socket.recv(min(4096, remaining))
                        if not chunk:
                            break
                        content += chunk
                        remaining -= len(chunk)
                    
                    # 显示消息
                    if sender:
                        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        
                        if msg_type == 'IMAGE':
                            self.display_message(sender, content, timestamp, 'IMAGE')
                        else:  # FILE
                            self.display_message(sender, content, timestamp, 'FILE')
                            
                        # 保存消息到数据库
                        self.save_message_to_db(sender, self.username, content, msg_type, filename)
                        
        except Exception as e:
            if self.connected:  # 只有在仍然连接状态时才记录错误和尝试重连
                logging.error(f"接收消息错误: {e}")
                messagebox.showerror("连接错误", "与服务器的连接已断开")
                self.connected = False
                
                # 尝试重新连接
                try:
                    self.reconnect()
                except:
                    pass
        finally:
            # 关闭套接字
            if self.socket:
                self.socket.close()
                self.socket = None

    def reconnect(self):
        """重新连接服务器"""
        try:
            username = self.username_entry.get().strip()
            if not username:
                return
                
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect(('localhost', 9999))
            
            # 发送用户名
            self.socket.sendall(username.encode('utf-8'))
            
            # 等待响应
            response = self.socket.recv(1024).decode('utf-8', errors='ignore')
            
            if response == 'CONNECT_SUCCESS':
                self.username = username
                self.connected = True
                
                # 切换到主界面
                if hasattr(self, 'login_frame') and self.login_frame.winfo_exists():
                    self.login_frame.pack_forget()
                    self.setup_main_frame()
                    self.fetch_friends()
                
                # 启动消息接收线程
                threading.Thread(target=self.receive_messages, daemon=True).start()
                
            else:
                messagebox.showerror("错误", "重新连接失败")
                
        except Exception as e:
            logging.error(f"重新连接错误: {e}")

    def back_to_contacts(self):
        """返回联系人列表"""
        if self.current_chat:
            self.current_chat = None
            
            # 清空消息区域
            for widget in self.message_frame.winfo_children():
                widget.destroy()
                
            # 更新界面
            if hasattr(self, 'chat_header_label'):
                self.chat_header_label.config(text="")
                
            if hasattr(self, 'friends_listbox'):
                selection = self.friends_listbox.curselection()
                if selection:
                    self.friends_listbox.selection_clear(0, tk.END)
                    self.friends_listbox.selection_set(selection[0])
                    self.friends_listbox.see(selection[0])

    def add_friend_dialog(self):
        """添加好友对话框"""
        dialog = tk.Toplevel(self.root)
        dialog.title("添加好友")
        dialog.geometry("300x150")
        dialog.resizable(False, False)
        
        # 居中显示
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 用户名输入
        tk.Label(dialog, text="好友用户名:").pack(pady=(20, 5))
        friend_entry = tk.Entry(dialog, width=20)
        friend_entry.pack(pady=5)
        
        # 添加按钮
        def add_friend():
            friend = friend_entry.get().strip()
            if not friend:
                messagebox.showerror("错误", "请输入好友用户名", parent=dialog)
                return
                
            try:
                # 发送添加好友请求
                self.socket.sendall(f'ADD_FRIEND|{friend}'.encode('utf-8'))
                
                # 等待响应
                response = self.socket.recv(1024).decode('utf-8', errors='ignore')
                
                if response == 'FRIEND_ADDED':
                    messagebox.showinfo("成功", f"已添加好友: {friend}", parent=dialog)
                    dialog.destroy()
                    
                    # 刷新好友列表
                    self.fetch_friends()
                else:
                    messagebox.showerror("错误", f"添加好友失败: {response}", parent=dialog)
                    
            except Exception as e:
                logging.error(f"添加好友错误: {e}")
                messagebox.showerror("错误", "添加好友失败", parent=dialog)
                
        tk.Button(dialog, text="添加", command=add_friend).pack(pady=10)

    def save_file(self, file_data, filename):
        """保存文件到下载目录"""
        try:
            # 确保下载目录存在
            if not os.path.exists(self.download_dir):
                os.makedirs(self.download_dir)
                
            # 保存文件
            filepath = os.path.join(self.download_dir, filename)
            with open(filepath, 'wb') as f:
                f.write(file_data)
                
            messagebox.showinfo("保存成功", f"文件已保存到: {filepath}")
        except Exception as e:
            logging.error(f"保存文件错误: {e}")
            messagebox.showerror("保存错误", f"文件保存失败: {e}")

    def open_file(self, filepath):
        """打开文件"""
        try:
            # 打开文件
            if os.name == 'nt':  # Windows
                os.startfile(filepath)
            elif os.name == 'posix':  # macOS, Linux
                import subprocess
                subprocess.call(('open', filepath) if 'darwin' in os.uname().sysname.lower() else ('xdg-open', filepath))
        except Exception as e:
            logging.error(f"打开文件错误: {e}")
            messagebox.showerror("打开错误", f"无法打开文件: {e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = WeChatClient(root)
    
    # 检查是否有保存的登录信息
    try:
        if os.path.exists('login.txt'):
            with open('login.txt', 'r', encoding='utf-8') as f:
                username = f.read().strip()
                if username:
                    app.username = username
    except:
        pass
    
    root.mainloop()