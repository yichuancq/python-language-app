import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox, ttk
import sqlite3
import threading
import time
import os
import logging
from datetime import datetime

# 配置日志
logging.basicConfig(
    filename='wechat.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

class WeChatClone:
    def __init__(self, root):
        self.root = root
        self.root.title("仿微信聊天")
        self.root.geometry("900x600")
        self.root.minsize(800, 500)
        
        # 当前选中的好友
        self.current_friend = None
        
        # 创建数据库
        self.create_database()
        
        # 模拟好友数据
        self.friends = [
            {"id": 1, "name": "张三", "avatar": "avatar1.png", "last_msg": "在吗？", "last_time": "10:23"},
            {"id": 2, "name": "李四", "avatar": "avatar2.png", "last_msg": "吃了吗？", "last_time": "昨天"},
            {"id": 3, "name": "王五", "avatar": "avatar3.png", "last_msg": "好的，明天见", "last_time": "周一"},
            {"id": 4, "name": "赵六", "avatar": "avatar4.png", "last_msg": "项目进展如何？", "last_time": "上周"},
            {"id": 5, "name": "孙七", "avatar": "avatar5.png", "last_msg": "图片", "last_time": "上上周"},
            {"id": 6, "name": "周八", "avatar": "avatar6.png", "last_msg": "文件", "last_time": "上月"}
        ]
        
        # 创建UI
        self.create_ui()
        
        # 加载好友列表
        self.load_friends()
        
        logging.info("应用启动成功")
    
    def create_database(self):
        """创建SQLite数据库和消息表"""
        try:
            conn = sqlite3.connect('wechat_messages.db')
            c = conn.cursor()
            c.execute('''CREATE TABLE IF NOT EXISTS messages
                         (id INTEGER PRIMARY KEY AUTOINCREMENT,
                         sender_id INTEGER,
                         receiver_id INTEGER,
                         message_type TEXT,
                         content TEXT,
                         timestamp TEXT)''')
            conn.commit()
            conn.close()
            logging.info("数据库初始化成功")
        except Exception as e:
            logging.error(f"数据库初始化失败: {str(e)}")
            messagebox.showerror("错误", "数据库初始化失败")
    
    def save_message(self, sender_id, receiver_id, message_type, content):
        """保存消息到数据库"""
        try:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            conn = sqlite3.connect('wechat_messages.db')
            c = conn.cursor()
            c.execute("INSERT INTO messages (sender_id, receiver_id, message_type, content, timestamp) VALUES (?, ?, ?, ?, ?)",
                     (sender_id, receiver_id, message_type, content, timestamp))
            conn.commit()
            conn.close()
            logging.info(f"消息保存成功: {sender_id} -> {receiver_id}, 类型: {message_type}")
        except Exception as e:
            logging.error(f"消息保存失败: {str(e)}")
    
    def load_messages(self, sender_id, receiver_id):
        """从数据库加载消息"""
        try:
            conn = sqlite3.connect('wechat_messages.db')
            c = conn.cursor()
            c.execute("SELECT sender_id, message_type, content, timestamp FROM messages "
                     "WHERE (sender_id = ? AND receiver_id = ?) OR (sender_id = ? AND receiver_id = ?) "
                     "ORDER BY timestamp ASC",
                     (sender_id, receiver_id, receiver_id, sender_id))
            messages = c.fetchall()
            conn.close()
            return messages
        except Exception as e:
            logging.error(f"消息加载失败: {str(e)}")
            return []
    
    def create_ui(self):
        """创建用户界面"""
        # 左侧好友列表框架
        self.friends_frame = tk.Frame(self.root, width=250, bg="#f0f0f0")
        self.friends_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False)
        
        # 搜索框
        search_frame = tk.Frame(self.friends_frame, bg="#f0f0f0", height=50)
        search_frame.pack(fill=tk.X, padx=10, pady=10)
        search_entry = tk.Entry(search_frame, bg="#e0e0e0", relief=tk.FLAT)
        search_entry.pack(fill=tk.X, ipady=5, padx=5)
        search_entry.insert(0, "搜索")
        
        # 好友列表容器
        self.friends_list_frame = tk.Frame(self.friends_frame, bg="#f0f0f0")
        self.friends_list_frame.pack(fill=tk.BOTH, expand=True)
        
        # 右侧聊天框架
        self.chat_frame = tk.Frame(self.root, bg="white")
        self.chat_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # 聊天头部（显示当前好友信息）
        self.chat_header = tk.Frame(self.chat_frame, bg="#f8f8f8", height=50)
        self.chat_header.pack(fill=tk.X)
        self.chat_header_label = tk.Label(self.chat_header, text="选择一个好友开始聊天", bg="#f8f8f8", font=("微软雅黑", 12))
        self.chat_header_label.pack(pady=15)
        
        # 聊天消息显示区域
        self.message_area = scrolledtext.ScrolledText(self.chat_frame, wrap=tk.WORD, bg="white", font=("微软雅黑", 10))
        self.message_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.message_area.config(state=tk.DISABLED)
        
        # 分隔线
        separator = ttk.Separator(self.chat_frame, orient="horizontal")
        separator.pack(fill=tk.X, padx=10)
        
        # 工具栏
        toolbar = tk.Frame(self.chat_frame, bg="white", height=30)
        toolbar.pack(fill=tk.X, padx=10)
        
        # 发送图片按钮
        img_btn = tk.Button(toolbar, text="📷 图片", command=self.send_image, relief=tk.FLAT, bg="white")
        img_btn.pack(side=tk.LEFT, padx=5)
        
        # 发送文件按钮
        file_btn = tk.Button(toolbar, text="📎 文件", command=self.send_file, relief=tk.FLAT, bg="white")
        file_btn.pack(side=tk.LEFT, padx=5)
        
        # 输入区域和发送按钮
        input_frame = tk.Frame(self.chat_frame, bg="white")
        input_frame.pack(fill=tk.BOTH, expand=False, padx=10, pady=10)
        
        self.message_entry = scrolledtext.ScrolledText(input_frame, wrap=tk.WORD, height=3, font=("微软雅黑", 10))
        self.message_entry.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        self.message_entry.focus_set()
        
        send_btn = tk.Button(input_frame, text="发送", command=self.send_text, bg="#4CAF50", fg="white", font=("微软雅黑", 10), width=8, height=2)
        send_btn.pack(side=tk.RIGHT)
        
        # 绑定回车键发送消息
        self.message_entry.bind("<Return>", lambda event: self.send_text() or "break")
    
    def load_friends(self):
        """加载好友列表"""
        for friend in self.friends:
            friend_frame = tk.Frame(self.friends_list_frame, bg="#f0f0f0", height=60)
            friend_frame.pack(fill=tk.X, padx=5, pady=2)
            friend_frame.bind("<Button-1>", lambda event, f=friend: self.select_friend(f))
            
            # 头像（用标签模拟）
            avatar_label = tk.Label(friend_frame, text="头像", bg="#d0d0d0", width=5, height=2)
            avatar_label.pack(side=tk.LEFT, padx=10, pady=10)
            
            # 好友信息
            info_frame = tk.Frame(friend_frame, bg="#f0f0f0")
            info_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            
            name_label = tk.Label(info_frame, text=friend["name"], bg="#f0f0f0", font=("微软雅黑", 10, "bold"), anchor=tk.W)
            name_label.pack(fill=tk.X, padx=5, pady=(5, 0))
            
            last_msg_label = tk.Label(info_frame, text=friend["last_msg"], bg="#f0f0f0", fg="#666666", font=("微软雅黑", 9), anchor=tk.W)
            last_msg_label.pack(fill=tk.X, padx=5, pady=(0, 5))
            
            # 时间
            time_label = tk.Label(friend_frame, text=friend["last_time"], bg="#f0f0f0", fg="#999999", font=("微软雅黑", 8))
            time_label.pack(side=tk.RIGHT, padx=10, pady=10)
    
    def select_friend(self, friend):
        """选择好友并加载聊天记录"""
        self.current_friend = friend
        self.chat_header_label.config(text=friend["name"])
        
        # 清空消息区域并加载新的消息
        self.message_area.config(state=tk.NORMAL)
        self.message_area.delete(1.0, tk.END)
        
        # 模拟加载消息的延迟，增加真实感
        threading.Thread(target=self._load_messages_thread, args=(friend,)).start()
    
    def _load_messages_thread(self, friend):
        """在线程中加载消息，避免阻塞UI"""
        # 显示加载中
        self.message_area.insert(tk.END, "加载聊天记录中...\n")
        self.message_area.config(state=tk.DISABLED)
        time.sleep(0.5)  # 模拟网络延迟
        
        # 加载消息
        self.message_area.config(state=tk.NORMAL)
        self.message_area.delete(1.0, tk.END)
        
        # 这里使用固定的用户ID 0表示当前用户
        messages = self.load_messages(0, friend["id"])
        
        for msg in messages:
            sender_id, msg_type, content, timestamp = msg
            time_obj = datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S")
            time_str = time_obj.strftime("%H:%M")
            
            if sender_id == 0:  # 自己发送的消息
                self._display_message("你", content, msg_type, time_str, True)
            else:  # 好友发送的消息
                self._display_message(self.current_friend["name"], content, msg_type, time_str, False)
        
        self.message_area.config(state=tk.DISABLED)
        self.message_area.see(tk.END)
        logging.info(f"加载与 {friend['name']} 的聊天记录，共 {len(messages)} 条")
    
    def _display_message(self, sender, content, msg_type, time_str, is_self):
        """在消息区域显示消息"""
        # 添加时间戳
        self.message_area.insert(tk.END, f"\n{time_str}\n", "timestamp")
        
        if msg_type == "text":
            # 文本消息
            if is_self:
                self.message_area.insert(tk.END, f"{sender}: {content}\n", "self_text")
            else:
                self.message_area.insert(tk.END, f"{sender}: {content}\n", "friend_text")
        elif msg_type == "image":
            # 图片消息
            if is_self:
                self.message_area.insert(tk.END, f"{sender}: [图片]\n", "self_image")
            else:
                self.message_area.insert(tk.END, f"{sender}: [图片]\n", "friend_image")
        elif msg_type == "file":
            # 文件消息
            filename = os.path.basename(content)
            if is_self:
                self.message_area.insert(tk.END, f"{sender}: [文件] {filename}\n", "self_file")
            else:
                self.message_area.insert(tk.END, f"{sender}: [文件] {filename}\n", "friend_file")
        
        # 设置标签样式
        self.message_area.tag_config("timestamp", foreground="#999999", justify=tk.CENTER)
        self.message_area.tag_config("self_text", foreground="#000000", justify=tk.RIGHT)
        self.message_area.tag_config("friend_text", foreground="#000000", justify=tk.LEFT)
        self.message_area.tag_config("self_image", foreground="#008000", justify=tk.RIGHT)
        self.message_area.tag_config("friend_image", foreground="#008000", justify=tk.LEFT)
        self.message_area.tag_config("self_file", foreground="#0000FF", justify=tk.RIGHT)
        self.message_area.tag_config("friend_file", foreground="#0000FF", justify=tk.LEFT)
    
    def send_text(self):
        """发送文本消息"""
        if not self.current_friend:
            messagebox.showinfo("提示", "请先选择一个好友")
            return
        
        text = self.message_entry.get(1.0, tk.END).strip()
        if not text:
            return
        
        # 显示自己发送的消息
        self.message_area.config(state=tk.NORMAL)
        time_str = datetime.now().strftime("%H:%M")
        self._display_message("你", text, "text", time_str, True)
        self.message_area.config(state=tk.DISABLED)
        self.message_area.see(tk.END)
        
        # 保存消息到数据库
        self.save_message(0, self.current_friend["id"], "text", text)
        
        # 清空输入框
        self.message_entry.delete(1.0, tk.END)
        
        # 模拟对方回复
        threading.Thread(target=self._simulate_reply).start()
        
        logging.info(f"发送文本消息给 {self.current_friend['name']}: {text}")
    
    def send_image(self):
        """发送图片消息"""
        if not self.current_friend:
            messagebox.showinfo("提示", "请先选择一个好友")
            return
        
        file_path = filedialog.askopenfilename(
            title="选择图片",
            filetypes=[("图片文件", "*.png;*.jpg;*.jpeg;*.gif;*.bmp")]
        )
        
        if file_path:
            # 显示自己发送的图片
            self.message_area.config(state=tk.NORMAL)
            time_str = datetime.now().strftime("%H:%M")
            self._display_message("你", file_path, "image", time_str, True)
            self.message_area.config(state=tk.DISABLED)
            self.message_area.see(tk.END)
            
            # 保存消息到数据库
            self.save_message(0, self.current_friend["id"], "image", file_path)
            
            logging.info(f"发送图片给 {self.current_friend['name']}: {file_path}")
    
    def send_file(self):
        """发送文件消息"""
        if not self.current_friend:
            messagebox.showinfo("提示", "请先选择一个好友")
            return
        
        file_path = filedialog.askopenfilename(title="选择文件")
        
        if file_path:
            # 显示自己发送的文件
            self.message_area.config(state=tk.NORMAL)
            time_str = datetime.now().strftime("%H:%M")
            self._display_message("你", file_path, "file", time_str, True)
            self.message_area.config(state=tk.DISABLED)
            self.message_area.see(tk.END)
            
            # 保存消息到数据库
            self.save_message(0, self.current_friend["id"], "file", file_path)
            
            logging.info(f"发送文件给 {self.current_friend['name']}: {file_path}")
    
    def _simulate_reply(self):
        """模拟好友回复消息"""
        # 只有部分好友会回复
        if self.current_friend["id"] in [1, 3, 5]:
            time.sleep(2)  # 2秒后回复
            
            replies = {
                1: ["在的", "有什么事吗？", "我等下要出门", "好的，明白了"],
                3: ["好的", "收到", "没问题", "明天见"],
                5: ["图片收到", "不错", "很喜欢", "谢谢分享"]
            }
            
            import random
            reply = random.choice(replies[self.current_friend["id"]])
            
            # 在主线程中更新UI
            self.root.after(0, lambda: self._display_received_message(reply))
    
    def _display_received_message(self, reply):
        """显示收到的消息"""
        self.message_area.config(state=tk.NORMAL)
        time_str = datetime.now().strftime("%H:%M")
        self._display_message(self.current_friend["name"], reply, "text", time_str, False)
        self.message_area.config(state=tk.DISABLED)
        self.message_area.see(tk.END)
        
        # 保存消息到数据库
        self.save_message(self.current_friend["id"], 0, "text", reply)
        
        logging.info(f"收到 {self.current_friend['name']} 的消息: {reply}")

if __name__ == "__main__":
    root = tk.Tk()
    app = WeChatClone(root)
    root.mainloop()    