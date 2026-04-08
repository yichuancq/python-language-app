import tkinter as tk
from tkinter import ttk, font, filedialog, messagebox
import random
import os
from datetime import datetime

class ChatWindow(tk.Toplevel):
    def __init__(self, parent, friend_name, app):
        super().__init__(parent)
        self.parent = parent
        self.friend_name = friend_name
        self.app = app
        self.title(f"与 {friend_name} 聊天")
        self.geometry("500x600")
        self.resizable(True, True)
        
        # 设置中文字体
        self.font_family = "SimHei"
        self.normal_font = font.Font(family=self.font_family, size=10)
        self.title_font = font.Font(family=self.font_family, size=12, weight="bold")
        
        # 聊天消息历史
        self.messages = []
        
        # 构建UI
        self.build_ui()
        
        # 窗口关闭时通知主应用
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        
        # 模拟接收一条消息
        self.receive_message(f"你好！我是{friend_name}，有什么事吗？")
    
    def build_ui(self):
        """构建聊天窗口UI"""
        # 创建主框架
        self.main_frame = tk.Frame(self, bg="#f0f0f0")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 顶部标题栏
        self.title_bar = tk.Frame(self.main_frame, bg="#2b78e4", height=30)
        self.title_bar.pack(fill=tk.X)
        self.title_bar.pack_propagate(0)
        
        self.title_label = tk.Label(self.title_bar, text=f"与 {self.friend_name} 聊天", 
                                   bg="#2b78e4", fg="white", font=self.title_font)
        self.title_label.pack(side=tk.LEFT, padx=10, pady=5)
        
        # 聊天消息显示区域
        self.message_frame = tk.Frame(self.main_frame, bg="#f0f0f0")
        self.message_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 创建Canvas和Scrollbar
        self.canvas = tk.Canvas(self.message_frame, bg="#f0f0f0", highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self.message_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg="#f0f0f0")
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            )
        )
        
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 底部工具栏
        self.toolbar = tk.Frame(self.main_frame, bg="#e0e0e0", height=30)
        self.toolbar.pack(fill=tk.X, padx=5)
        self.toolbar.pack_propagate(0)
        
        # 表情按钮
        self.emoji_btn = ttk.Button(self.toolbar, text="😊", width=3, command=self.insert_emoji)
        self.emoji_btn.pack(side=tk.LEFT, padx=5, pady=2)
        
        # 图片按钮
        self.image_btn = ttk.Button(self.toolbar, text="📷", width=3, command=self.send_image)
        self.image_btn.pack(side=tk.LEFT, padx=2, pady=2)
        
        # 文件按钮
        self.file_btn = ttk.Button(self.toolbar, text="📎", width=3, command=self.send_file)
        self.file_btn.pack(side=tk.LEFT, padx=2, pady=2)
        
        # 输入框和发送按钮
        self.input_frame = tk.Frame(self.main_frame, bg="#f0f0f0", height=100)
        self.input_frame.pack(fill=tk.X, padx=5, pady=5)
        self.input_frame.pack_propagate(0)
        
        self.message_var = tk.StringVar()
        self.message_entry = tk.Text(self.input_frame, wrap=tk.WORD, font=self.normal_font)
        self.message_entry.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.send_btn = ttk.Button(self.input_frame, text="发送", width=8, command=self.send_message)
        self.send_btn.pack(side=tk.RIGHT, padx=5, pady=5)
        
        # 绑定Enter键发送消息
        self.message_entry.bind("<Return>", lambda event: self.send_message())
    
    def insert_emoji(self):
        """插入表情"""
        emojis = ["😊", "😃", "😄", "😍", "🤔", "😎", "👍", "👋", "🎉", "❤️"]
        emoji = random.choice(emojis)
        self.message_entry.insert(tk.END, emoji)
    
    def send_image(self):
        """发送图片"""
        file_path = filedialog.askopenfilename(
            title="选择图片",
            filetypes=[("图片文件", "*.png;*.jpg;*.jpeg;*.gif;*.bmp")]
        )
        
        if file_path:
            file_name = os.path.basename(file_path)
            self.send_message(f"[图片] {file_name}")
    
    def send_file(self):
        """发送文件"""
        file_path = filedialog.askopenfilename(
            title="选择文件"
        )
        
        if file_path:
            file_name = os.path.basename(file_path)
            file_size = self.format_file_size(os.path.getsize(file_path))
            self.send_message(f"[文件] {file_name} ({file_size})")
    
    def format_file_size(self, size_bytes):
        """格式化文件大小显示"""
        units = ["B", "KB", "MB", "GB"]
        unit_index = 0
        
        while size_bytes >= 1024 and unit_index < len(units) - 1:
            size_bytes /= 1024
            unit_index += 1
        
        return f"{size_bytes:.2f} {units[unit_index]}"
    
    def send_message(self, message=None):
        """发送消息"""
        if message is None:
            message = self.message_entry.get("1.0", tk.END).strip()
            if not message:
                return
            
            # 清空输入框
            self.message_entry.delete("1.0", tk.END)
        
        # 获取当前时间
        current_time = datetime.now().strftime("%H:%M:%S")
        
        # 添加到消息历史
        self.messages.append(("self", message, current_time))
        
        # 显示消息
        self.display_message("self", message, current_time)
        
        # 模拟对方回复
        if "[图片]" in message:
            self.after(1000, lambda: self.receive_message(f"收到一张图片"))
        elif "[文件]" in message:
            self.after(1000, lambda: self.receive_message(f"收到一个文件"))
        else:
            replies = [
                "好的，我明白了",
                "谢谢你的信息",
                "我稍后回复你",
                "这很有趣",
                "我同意你的看法"
            ]
            self.after(1000, lambda: self.receive_message(random.choice(replies)))
    
    def receive_message(self, message):
        """接收消息"""
        # 获取当前时间
        current_time = datetime.now().strftime("%H:%M:%S")
        
        # 添加到消息历史
        self.messages.append(("friend", message, current_time))
        
        # 显示消息
        self.display_message("friend", message, current_time)
    
    def display_message(self, sender, message, time):
        """显示消息"""
        # 创建消息容器
        message_container = tk.Frame(self.scrollable_frame, bg="#f0f0f0", pady=5)
        message_container.pack(fill=tk.X, expand=True)
        
        if sender == "self":
            # 自己发送的消息靠右显示
            # 时间标签
            time_label = tk.Label(message_container, text=time, bg="#f0f0f0", fg="#999999", font=self.normal_font)
            time_label.pack(side=tk.RIGHT, padx=10)
            
            # 消息内容
            if "[图片]" in message:
                msg_label = tk.Label(message_container, text=message, bg="#95ec69", fg="black", 
                                    font=self.normal_font, wraplength=300, justify=tk.LEFT, padx=10, pady=5)
                msg_label.pack(side=tk.RIGHT, padx=10, pady=2)
            elif "[文件]" in message:
                msg_label = tk.Label(message_container, text=message, bg="#95ec69", fg="black", 
                                    font=self.normal_font, wraplength=300, justify=tk.LEFT, padx=10, pady=5)
                msg_label.pack(side=tk.RIGHT, padx=10, pady=2)
            else:
                msg_label = tk.Label(message_container, text=message, bg="#95ec69", fg="black", 
                                    font=self.normal_font, wraplength=300, justify=tk.LEFT, padx=10, pady=5)
                msg_label.pack(side=tk.RIGHT, padx=10, pady=2)
        else:
            # 好友发送的消息靠左显示
            # 时间标签
            time_label = tk.Label(message_container, text=time, bg="#f0f0f0", fg="#999999", font=self.normal_font)
            time_label.pack(side=tk.LEFT, padx=10)
            
            # 消息内容
            if "[图片]" in message:
                msg_label = tk.Label(message_container, text=message, bg="white", fg="black", 
                                    font=self.normal_font, wraplength=300, justify=tk.LEFT, padx=10, pady=5)
                msg_label.pack(side=tk.LEFT, padx=10, pady=2)
            elif "[文件]" in message:
                msg_label = tk.Label(message_container, text=message, bg="white", fg="black", 
                                    font=self.normal_font, wraplength=300, justify=tk.LEFT, padx=10, pady=5)
                msg_label.pack(side=tk.LEFT, padx=10, pady=2)
            else:
                msg_label = tk.Label(message_container, text=message, bg="white", fg="black", 
                                    font=self.normal_font, wraplength=300, justify=tk.LEFT, padx=10, pady=5)
                msg_label.pack(side=tk.LEFT, padx=10, pady=2)
        
        # 更新滚动区域
        self.canvas.update_idletasks()
        self.canvas.yview_moveto(1.0)  # 滚动到底部
    
    def on_close(self):
        """窗口关闭时调用"""
        self.app.close_chat_window(self.friend_name)
        self.destroy()

if __name__ == "__main__":
    # 仅用于测试聊天窗口
    root = tk.Tk()
    root.withdraw()  # 隐藏主窗口
    chat_window = ChatWindow(root, "测试好友", None)
    root.mainloop()    