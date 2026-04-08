import tkinter as tk
from tkinter import ttk, scrolledtext, filedialog, messagebox
from datetime import datetime, timedelta
import random
import os
from PIL import Image, ImageTk
import logging

class ChatWindow:
    def __init__(self, root, db_manager):
        self.root = root
        self.db_manager = db_manager
        self.logger = logging.getLogger(__name__)
        
        # 设置字体，确保中文正常显示
        self.font_family = ("SimHei", "WenQuanYi Micro Hei", "Heiti TC")
        
        # 颜色方案
        self.colors = {
            "primary": "#3498db",      # 主色调 - 蓝色
            "secondary": "#2ecc71",    # 辅助色 - 绿色
            "accent": "#e74c3c",       # 强调色 - 红色
            "light": "#f5f5f5",        # 浅色背景
            "medium": "#bdc3c7",       # 中性色
            "dark": "#34495e",         # 深色文本
            "chat_bg": "#f8f9fa",      # 聊天背景色
            "chat_receive": "#ffffff", # 接收消息背景
            "chat_send": "#dcf8c6"     # 发送消息背景
        }
        
        # 当前选中的好友
        self.current_friend = None
        
        # 表情符号列表
        self.emojis = [
            "😀", "😃", "😄", "😁", "😆", "😅", "😂", "🤣", "😊", "😇", 
            "🙂", "🙃", "😉", "😌", "😍", "🥰", "😘", "😗", "😙", "😚", 
            "😋", "😛", "😝", "😜", "🤪", "🤨", "🧐", "🤓", "😎", "🤩", 
            "🥳", "😏", "😒", "😞", "😔", "😟", "😕", "🙁", "☹️", "😣", 
            "😖", "😫", "😩", "🥺", "😢", "😭", "😤", "😠", "😡", "🤯", 
            "😳", "🥵", "🥶", "😱", "😨", "😰", "😥", "😓", "🤗", "🤔", 
            "🤭", "🤫", "🤥", "😶", "😐", "😑", "😒", "🙄", "😮", "😲", 
            "😴", "🤤", "😪", "😵", "🤐", "🥴", "🤢", "🤮", "🤧", "😷", 
            "🤒", "🤕", "🤑", "🤠", "😈", "👿", "👹", "👺", "💀", "☠️", 
            "👻", "👽", "👾", "🤖", "🎃", "😺", "😸", "😹", "😻", "😼", 
            "😽", "🙀", "😿", "😾", "👐", "👏", "🤝", "👍", "👎", "✊", 
            "👊", "🤛", "🤜", "🤞", "✌️", "🤟", "👌", "👈", "👉", "👆", 
            "👇", "☝️", "✋", "🤚", "🖐️", "🖖", "👋", "🤙", "💪", "🦾", 
            "🦵", "🦶", "👂", "👃", "👣", "👁️", "👀", "👅", "👄", "🧠", 
            "🫀", "💔", "❤️", "🧡", "💛", "💚", "💙", "💜", "🖤", "🤍", 
            "💯", "💢", "💥", "💫", "💦", "💨", "🕳️", "💣", "💬", "👁️‍🗨️", 
            "💭", "💤", "👻", "🎃", "👾", "🤖", "👽", "💀", "☠️", "👹", 
            "👺", "👑", "👒", "🎩", "🧢", "👔", "👕", "👖", "🧣", "🧥", 
            "👗", "👘", "🥻", "👚", "👛", "👜", "👝", "🎒", "👞", "👟", 
            "🥾", "👠", "👡", "🩰", "👢", "💍", "💄", "💋", "👓", "🕶️", 
            "🥽", "🥼", "🦺", "👔", "🎽", "🩳", "🩱", "👚", "👕", "👖", 
            "🧣", "🧥", "👗", "👘", "🥻", "👚", "👛", "👜", "👝", "🎒", 
            "👞", "👟", "🥾", "👠", "👡", "🩰", "👢", "💍", "💄", "💋", 
            "👓", "🕶️", "🥽", "🥼", "🦺", "👔", "🎽", "🩳", "🩱", "👚"
        ]
        
        # 表情面板状态
        self.emoji_panel_open = False
        
        # 创建主框架 - 采用左右分割布局
        self.create_main_layout()
        
        # 创建左侧好友列表
        self.create_friends_list_panel()
        
        # 创建右侧聊天面板
        self.create_chat_panel()
        
        # 初始化好友数据
        self.initialize_friends_data()
    
    def create_main_layout(self):
        """创建主框架布局"""
        # 左侧好友列表框架
        self.friends_frame = tk.Frame(self.root, width=300, bg="white")
        self.friends_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False)
        self.friends_frame.pack_propagate(False)
        
        # 分隔线
        separator = tk.Frame(self.root, width=1, bg=self.colors["medium"])
        separator.pack(side=tk.LEFT, fill=tk.Y)
        
        # 右侧聊天框架
        self.chat_frame = tk.Frame(self.root, bg=self.colors["chat_bg"])
        self.chat_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
    
    def create_friends_list_panel(self):
        """创建左侧好友列表面板"""
        # 顶部搜索框
        self.create_search_bar()
        
        # 好友列表区域
        self.friends_canvas = tk.Canvas(self.friends_frame, bg="white")
        scrollbar = ttk.Scrollbar(self.friends_frame, orient="vertical", command=self.friends_canvas.yview)
        self.friends_canvas.configure(yscrollcommand=scrollbar.set)
        
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.friends_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 绑定鼠标滚轮事件
        self.friends_canvas.bind_all("<MouseWheel>", lambda e: self.friends_canvas.yview_scroll(int(-1*(e.delta/120)), "units"))
        
        # 创建好友列表内容框架
        self.friends_content_frame = tk.Frame(self.friends_canvas, bg="white")
        self.friends_canvas_frame_id = self.friends_canvas.create_window((0, 0), window=self.friends_content_frame, anchor="nw")
        
        # 绑定事件，使画布能够自适应内容大小
        self.friends_content_frame.bind("<Configure>", lambda e: self.friends_canvas.configure(scrollregion=self.friends_canvas.bbox("all")))
        self.friends_canvas.bind("<Configure>", lambda e: self.friends_canvas.itemconfig(self.friends_canvas_frame_id, width=e.width))
    
    def create_search_bar(self):
        """创建搜索框"""
        search_frame = tk.Frame(self.friends_frame, bg=self.colors["light"], height=40)
        search_frame.pack(fill=tk.X, padx=10, pady=10)
        search_frame.pack_propagate(False)
        
        # 搜索框样式改进
        search_entry = ttk.Entry(search_frame, width=30, font=(self.font_family[0], 10))
        search_entry.insert(0, "搜索")
        search_entry.pack(side=tk.LEFT, padx=10, pady=5, fill=tk.X, expand=True)
        
        # 搜索按钮样式改进
        search_button = ttk.Button(search_frame, text="🔍", width=5, style="Accent.TButton")
        search_button.pack(side=tk.RIGHT, padx=5, pady=5)
    
    def create_chat_panel(self):
        """创建右侧聊天面板"""
        # 聊天头部（显示当前聊天对象）
        self.chat_header = tk.Frame(self.chat_frame, bg="white", height=50)
        self.chat_header.pack(fill=tk.X)
        self.chat_header.pack_propagate(False)
        
        # 默认显示提示文字
        self.chat_header_label = tk.Label(self.chat_header, text="请选择一位好友开始聊天", 
                                        font=(self.font_family[0], 12, "bold"), bg="white", fg=self.colors["dark"])
        self.chat_header_label.pack(pady=15)
        
        # 聊天消息显示区域
        self.chat_messages_frame = tk.Frame(self.chat_frame, bg=self.colors["chat_bg"])
        self.chat_messages_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 创建消息显示画布和滚动条
        self.messages_canvas = tk.Canvas(self.chat_messages_frame, bg=self.colors["chat_bg"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.chat_messages_frame, orient="vertical", command=self.messages_canvas.yview)
        self.messages_canvas.configure(yscrollcommand=scrollbar.set)
        
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.messages_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 绑定鼠标滚轮事件
        self.messages_canvas.bind_all("<MouseWheel>", lambda e: self.messages_canvas.yview_scroll(int(-1*(e.delta/120)), "units"))
        
        # 聊天消息内容框架
        self.chat_messages_content_frame = tk.Frame(self.messages_canvas, bg=self.colors["chat_bg"])
        self.messages_canvas_frame_id = self.messages_canvas.create_window((0, 0), window=self.chat_messages_content_frame, anchor="nw")
        
        # 绑定事件，使画布能够自适应内容大小
        self.chat_messages_content_frame.bind("<Configure>", self._on_chat_frame_configure)
        self.messages_canvas.bind("<Configure>", self._on_chat_canvas_configure)
        
        # 分隔线
        separator = tk.Frame(self.chat_frame, height=1, bg=self.colors["medium"])
        separator.pack(fill=tk.X, padx=10)
        
        # 新增：聊天窗口和输入框中间的工具栏区域
        self.middle_toolbar = tk.Frame(self.chat_frame, bg="white", height=40)
        self.middle_toolbar.pack(fill=tk.X, padx=10, pady=5)
        
        # 表情按钮
        self.emoji_button = ttk.Button(self.middle_toolbar, text="😀", width=3, command=self.toggle_emoji_panel)
        self.emoji_button.pack(side=tk.LEFT, padx=(0, 5), pady=5)
        
        # 文件按钮
        self.file_button = ttk.Button(self.middle_toolbar, text="📎", width=3, command=self.send_file)
        self.file_button.pack(side=tk.LEFT, padx=(0, 5), pady=5)
        
        # 图片按钮
        self.image_button = ttk.Button(self.middle_toolbar, text="🖼️", width=3, command=self.send_image)
        self.image_button.pack(side=tk.LEFT, padx=(0, 5), pady=5)
        
        # 底部输入区域框架
        self.bottom_frame = tk.Frame(self.chat_frame, bg="white")
        self.bottom_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # 输入区域
        self.input_frame = tk.Frame(self.bottom_frame, bg="white", height=80)
        self.input_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.input_frame.pack_propagate(False)
        
        # 消息输入框
        self.message_entry = scrolledtext.ScrolledText(self.input_frame, font=(self.font_family[0], 10), wrap=tk.WORD, height=4)
        self.message_entry.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 发送按钮
        self.send_button = ttk.Button(self.bottom_frame, text="发送", width=10, style="Accent.TButton", command=self.send_message)
        self.send_button.pack(side=tk.RIGHT, padx=5, pady=5)
        
        # 创建表情面板
        self.create_emoji_panel()
    
    def create_emoji_panel(self):
        """创建表情选择面板"""
        self.emoji_panel = tk.Frame(self.chat_frame, bg="white", height=180)
        
        # 创建表情面板的画布和滚动条
        emoji_canvas = tk.Canvas(self.emoji_panel, bg="white", highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.emoji_panel, orient="horizontal", command=emoji_canvas.xview)
        emoji_canvas.configure(xscrollcommand=scrollbar.set)
        
        scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        emoji_canvas.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        
        # 表情内容框架
        self.emoji_content_frame = tk.Frame(emoji_canvas, bg="white")
        emoji_canvas_frame_id = emoji_canvas.create_window((0, 0), window=self.emoji_content_frame, anchor="nw")
        
        # 绑定事件
        self.emoji_content_frame.bind("<Configure>", lambda e: emoji_canvas.configure(scrollregion=emoji_canvas.bbox("all")))
        emoji_canvas.bind("<Configure>", lambda e: emoji_canvas.itemconfig(emoji_canvas_frame_id, height=e.height))
        
        # 生成表情按钮
        self.generate_emoji_buttons()
    
    def generate_emoji_buttons(self):
        """生成表情按钮"""
        # 每行显示15个表情
        cols = 15
        row = 0
        col = 0
        
        for emoji in self.emojis:
            # 使用普通tk.Button替代ttk.Button，以支持彩色表情
            btn = tk.Button(
                self.emoji_content_frame, 
                text=emoji, 
                font=("Arial", 14),
                bg="white",
                relief=tk.FLAT,
                bd=0,
                padx=5,
                pady=5,
                command=lambda e=emoji: self.insert_emoji(e)
            )
            btn.grid(row=row, column=col, padx=1, pady=1)
            
            # 添加悬停效果
            btn.bind("<Enter>", lambda e, b=btn: b.config(bg=self.colors["light"]))
            btn.bind("<Leave>", lambda e, b=btn: b.config(bg="white"))
            
            col += 1
            if col >= cols:
                col = 0
                row += 1
    
    def toggle_emoji_panel(self):
        """切换表情面板显示/隐藏"""
        if self.emoji_panel_open:
            self.emoji_panel.pack_forget()
            self.emoji_panel_open = False
            self.logger.info("关闭表情面板")
        else:
            # 显示在输入框上方
            self.emoji_panel.pack(fill=tk.X, padx=10, pady=(0, 5))
            self.emoji_panel_open = True
            self.logger.info("打开表情面板")
    
    def insert_emoji(self, emoji):
        """在输入框中插入表情"""
        # 获取当前光标位置
        current_pos = self.message_entry.index(tk.INSERT)
        
        # 插入表情
        self.message_entry.insert(current_pos, emoji)
        
        # 将光标移动到插入后的位置
        self.message_entry.mark_set(tk.INSERT, current_pos + f"+{len(emoji)}c")
        
        # 聚焦到输入框
        self.message_entry.focus()
        self.logger.info(f"插入表情: {emoji}")
    
    def _on_chat_frame_configure(self, event):
        """当聊天内容框架大小变化时，更新画布滚动区域"""
        self.messages_canvas.configure(scrollregion=self.messages_canvas.bbox("all"))
        # 自动滚动到底部
        self.messages_canvas.yview_moveto(1.0)
    
    def _on_chat_canvas_configure(self, event):
        """当聊天画布大小变化时，调整内容框架的宽度"""
        self.messages_canvas.itemconfig(self.messages_canvas_frame_id, width=event.width)
    
    def initialize_friends_data(self):
        """初始化好友数据"""
        try:
            # 从数据库加载好友数据
            friends_data = self.db_manager.get_all_friends()
            
            if not friends_data:
                # 如果数据库中没有好友数据，创建一些示例好友
                friend_names = ["张三", "李四", "王五", "赵六", "钱七", "孙八", "周九", "吴十", "郑十一", "王十二"]
                
                for i, name in enumerate(friend_names):
                    # 随机生成在线状态
                    is_online = random.choice([True, False])
                    
                    # 将好友信息保存到数据库
                    friend_id = self.db_manager.add_friend(name, is_online)
                    
                    # 随机生成一些历史消息
                    self.generate_sample_messages(friend_id)
                
                # 重新从数据库加载好友数据
                friends_data = self.db_manager.get_all_friends()
            
            # 创建好友项UI
            for friend in friends_data:
                self.create_friend_item(friend)
            
            self.logger.info(f"成功加载{len(friends_data)}个好友")
        except Exception as e:
            self.logger.error(f"初始化好友数据失败: {str(e)}")
            messagebox.showerror("错误", f"加载好友数据失败: {str(e)}")
    
    def generate_sample_messages(self, friend_id):
        """为指定好友生成一些示例消息"""
        # 随机决定是否生成示例消息
        if random.random() > 0.5:
            messages = [
                {"sender": "friend", "content": "你好！", "type": "text"},
                {"sender": "self", "content": "你好，最近怎么样？", "type": "text"},
                {"sender": "friend", "content": "我很好，谢谢。你呢？", "type": "text"},
                {"sender": "self", "content": "我也很好，正在学习Python。", "type": "text"},
                {"sender": "friend", "content": "Python很有用，我也在学习。", "type": "text"},
                {"sender": "self", "content": "太好了，我们可以互相交流学习经验。", "type": "text"},
            ]
            
            # 为每条消息生成随机时间（过去7天内）
            for i, msg in enumerate(messages):
                random_days = random.randint(0, 6)
                random_hours = random.randint(0, 23)
                random_minutes = random.randint(0, 59)
                msg_time = datetime.now() - timedelta(days=random_days, hours=random_hours, minutes=random_minutes)
                msg["time"] = msg_time.strftime("%H:%M")
                
                # 将消息保存到数据库
                self.db_manager.add_message(friend_id, msg["sender"], msg["content"], msg["type"], msg["time"])


    # 创建单个好友项         
    def create_friend_item(self, friend):
        """创建单个好友项"""
        # 创建主框架
        friend_frame = tk.Frame(self.friends_content_frame, bg="white", height=75)
        friend_frame.pack(fill=tk.X, padx=10, pady=2)
        friend_frame.pack_propagate(False)
        
        # 添加分隔线
        separator = tk.Frame(friend_frame, height=1, bg=self.colors["light"])
        separator.pack(fill=tk.X, padx=(75, 0))
        
        # 点击事件处理
        def on_click(event):
            # 取消之前选中的好友的高亮状态
            if self.current_friend and hasattr(self.current_friend, 'frame'):
                self.current_friend['frame'].configure(bg="white")
            
            # 设置当前选中的好友
            self.current_friend = friend
            friend['frame'] = friend_frame
            
            # 高亮显示当前选中的好友
            friend_frame.configure(bg=self.colors["light"])
            
            # 更新聊天面板
            self.update_chat_panel(friend)
            self.logger.info(f"切换到与 {friend['name']} 的聊天")
            
        # 鼠标悬停效果
        def on_enter(e):
            if friend != self.current_friend:
                friend_frame.configure(bg=self.colors["light"])
                
        def on_leave(e):
            if friend != self.current_friend:
                friend_frame.configure(bg="white")
                
        friend_frame.bind("<Button-1>", on_click)
        friend_frame.bind("<Enter>", on_enter)
        friend_frame.bind("<Leave>", on_leave)
        
        # 头像区域 - 修改部分
        avatar_frame = tk.Frame(friend_frame, bg=self.colors["primary"], width=50, height=50)
        avatar_frame.pack(side=tk.LEFT, padx=10, pady=10)
        avatar_frame.pack_propagate(False)
        
        # 移除圆形绘制，改为直接显示首字母
        avatar_label = tk.Label(avatar_frame, text=friend["name"][0], font=(self.font_family[0], 16), 
                            bg=self.colors["primary"], fg="white")
        avatar_label.place(relx=0.5, rely=0.5, anchor="center")
        
        # 在线状态指示
        if friend["is_online"]:
            status_canvas = tk.Canvas(avatar_frame, width=16, height=16, bg=self.colors["primary"], highlightthickness=0)
            status_canvas.place(x=34, y=34)
            status_canvas.create_oval(2, 2, 14, 14, fill=self.colors["secondary"], outline="")
        
        # 好友信息框架
        info_frame = tk.Frame(friend_frame, bg="white")
        info_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, pady=10, padx=(5, 0))
        
        # 名字和时间框架
        name_time_frame = tk.Frame(info_frame, bg="white")
        name_time_frame.pack(fill=tk.X)
        
        # 好友名字
        name_label = tk.Label(name_time_frame, text=friend["name"], font=(self.font_family[0], 12, "bold"), 
                            fg=self.colors["dark"], bg="white", anchor="w")
        name_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # 最后聊天时间
        time_label = tk.Label(name_time_frame, text=friend["last_time"], font=(self.font_family[0], 10), 
                            fg=self.colors["medium"], bg="white", anchor="e")
        time_label.pack(side=tk.RIGHT)
        
        # 最后一条消息
        message_label = tk.Label(info_frame, text=friend["last_message"], font=(self.font_family[0], 10), 
                            fg=self.colors["medium"], bg="white", anchor="w", wraplength=200)
        message_label.pack(fill=tk.X, pady=(2, 0))

    def update_chat_panel(self, friend):
        """更新聊天面板显示"""
        try:
            # 清空当前聊天内容
            for widget in self.chat_messages_content_frame.winfo_children():
                widget.destroy()
            
            # 更新聊天头部
            self.chat_header_label.config(text=friend["name"])
            
            # 从数据库加载与该好友的聊天记录
            messages = self.db_manager.get_messages_by_friend_id(friend["id"])
            
            # 显示历史消息
            for message in messages:
                if message["type"] == "text":
                    self.display_text_message(message["sender"], message["content"], message["time"])
                elif message["type"] == "image":
                    self.display_image_message(message["sender"], message["content"], message["time"], message["path"])
                elif message["type"] == "file":
                    self.display_file_message(message["sender"], message["content"], message["time"], message["path"], message["size"])
            
            self.logger.info(f"加载了与 {friend['name']} 的 {len(messages)} 条历史消息")
        except Exception as e:
            self.logger.error(f"更新聊天面板失败: {str(e)}")
            messagebox.showerror("错误", f"加载聊天记录失败: {str(e)}")
    
    def display_text_message(self, sender, content, time):
        """在聊天面板中显示文本消息"""
        # 创建消息框架
        message_frame = tk.Frame(self.chat_messages_content_frame, bg=self.colors["chat_bg"])
        message_frame.pack(fill=tk.X, pady=5)
        
        # 获取当前聊天面板宽度
        chat_width = self.messages_canvas.winfo_width() - 40  # 留出边距
        
        if sender == "self":
            # 自己发送的消息 - 靠右显示
            # 时间标签
            time_label = tk.Label(message_frame, text=time, font=(self.font_family[0], 9), 
                                 fg=self.colors["medium"], bg=self.colors["chat_bg"])
            time_label.pack(side=tk.RIGHT, padx=10)
            
            # 消息内容框架
            bubble_frame = tk.Frame(message_frame, bg=self.colors["chat_send"], bd=0, highlightthickness=0)
            bubble_frame.pack(side=tk.RIGHT, padx=10, pady=2)
            
            # 消息内容标签
            message_label = tk.Label(bubble_frame, text=content, font=(self.font_family[0], 10), 
                                   fg=self.colors["dark"], bg=self.colors["chat_send"], wraplength=chat_width*0.6, justify=tk.LEFT)
            message_label.pack(padx=10, pady=8)
            
            # 创建气泡角（使用Canvas绘制三角形）
            bubble_corner = tk.Canvas(message_frame, width=10, height=20, bg=self.colors["chat_bg"], highlightthickness=0)
            bubble_corner.pack(side=tk.RIGHT)
            bubble_corner.create_polygon(0, 10, 10, 5, 10, 15, fill=self.colors["chat_send"])
        else:
            # 对方发送的消息 - 靠左显示
            # 时间标签
            time_label = tk.Label(message_frame, text=time, font=(self.font_family[0], 9), 
                                 fg=self.colors["medium"], bg=self.colors["chat_bg"])
            time_label.pack(side=tk.LEFT, padx=10)
            
            # 消息内容框架
            bubble_frame = tk.Frame(message_frame, bg=self.colors["chat_receive"], bd=0, highlightthickness=0)
            bubble_frame.pack(side=tk.LEFT, padx=10, pady=2)
            
            # 消息内容标签
            message_label = tk.Label(bubble_frame, text=content, font=(self.font_family[0], 10), 
                                   fg=self.colors["dark"], bg=self.colors["chat_receive"], wraplength=chat_width*0.6, justify=tk.LEFT)
            message_label.pack(padx=10, pady=8)
            
            # 创建气泡角（使用Canvas绘制三角形）
            bubble_corner = tk.Canvas(message_frame, width=10, height=20, bg=self.colors["chat_bg"], highlightthickness=0)
            bubble_corner.pack(side=tk.LEFT)
            bubble_corner.create_polygon(10, 10, 0, 5, 0, 15, fill=self.colors["chat_receive"])
        
        # 更新画布滚动区域并滚动到底部
        self.messages_canvas.configure(scrollregion=self.messages_canvas.bbox("all"))
        self.messages_canvas.yview_moveto(1.0)
    
    def display_image_message(self, sender, content, time, image_path):
        """在聊天面板中显示图片消息"""
        # 创建消息框架
        message_frame = tk.Frame(self.chat_messages_content_frame, bg=self.colors["chat_bg"])
        message_frame.pack(fill=tk.X, pady=5)
        
        # 获取当前聊天面板宽度
        chat_width = self.messages_canvas.winfo_width() - 40  # 留出边距
        
        if sender == "self":
            # 自己发送的消息 - 靠右显示
            # 时间标签
            time_label = tk.Label(message_frame, text=time, font=(self.font_family[0], 9), 
                                 fg=self.colors["medium"], bg=self.colors["chat_bg"])
            time_label.pack(side=tk.RIGHT, padx=10)
            
            # 消息内容框架
            bubble_frame = tk.Frame(message_frame, bg=self.colors["chat_send"], bd=0, highlightthickness=0)
            bubble_frame.pack(side=tk.RIGHT, padx=10, pady=2)
            
            # 打开并调整图片大小
            try:
                img = Image.open(image_path)
                # 限制图片最大宽度
                max_width = min(chat_width*0.6, 400)
                # 计算调整后的高度，保持宽高比
                width, height = img.size
                ratio = max_width / width
                new_height = int(height * ratio)
                img = img.resize((int(width*ratio), new_height), Image.LANCZOS)
                photo = ImageTk.PhotoImage(img)
                
                # 创建图片标签
                image_label = tk.Label(bubble_frame, image=photo, bg=self.colors["chat_send"])
                image_label.image = photo  # 保持引用，防止被垃圾回收
                image_label.pack(padx=10, pady=8)
                
                # 图片点击事件 - 打开图片
                image_label.bind("<Button-1>", lambda e, path=image_path: self.open_file(path))
            except Exception as e:
                error_label = tk.Label(bubble_frame, text=f"图片加载失败: {str(e)}", 
                                     font=(self.font_family[0], 10), fg=self.colors["accent"], 
                                     bg=self.colors["chat_send"])
                error_label.pack(padx=10, pady=8)
            
            # 创建气泡角（使用Canvas绘制三角形）
            bubble_corner = tk.Canvas(message_frame, width=10, height=20, bg=self.colors["chat_bg"], highlightthickness=0)
            bubble_corner.pack(side=tk.RIGHT)
            bubble_corner.create_polygon(0, 10, 10, 5, 10, 15, fill=self.colors["chat_send"])
        else:
            # 对方发送的消息 - 靠左显示
            # 时间标签
            time_label = tk.Label(message_frame, text=time, font=(self.font_family[0], 9), 
                                 fg=self.colors["medium"], bg=self.colors["chat_bg"])
            time_label.pack(side=tk.LEFT, padx=10)
            
            # 消息内容框架
            bubble_frame = tk.Frame(message_frame, bg=self.colors["chat_receive"], bd=0, highlightthickness=0)
            bubble_frame.pack(side=tk.LEFT, padx=10, pady=2)
            
            # 打开并调整图片大小
            try:
                img = Image.open(image_path)
                # 限制图片最大宽度
                max_width = min(chat_width*0.6, 400)
                # 计算调整后的高度，保持宽高比
                width, height = img.size
                ratio = max_width / width
                new_height = int(height * ratio)
                img = img.resize((int(width*ratio), new_height), Image.LANCZOS)
                photo = ImageTk.PhotoImage(img)
                
                # 创建图片标签
                image_label = tk.Label(bubble_frame, image=photo, bg=self.colors["chat_receive"])
                image_label.image = photo  # 保持引用，防止被垃圾回收
                image_label.pack(padx=10, pady=8)
                
                # 图片点击事件 - 打开图片
                image_label.bind("<Button-1>", lambda e, path=image_path: self.open_file(path))
            except Exception as e:
                error_label = tk.Label(bubble_frame, text=f"图片加载失败: {str(e)}", 
                                     font=(self.font_family[0], 10), fg=self.colors["accent"], 
                                     bg=self.colors["chat_receive"])
                error_label.pack(padx=10, pady=8)
            
            # 创建气泡角（使用Canvas绘制三角形）
            bubble_corner = tk.Canvas(message_frame, width=10, height=20, bg=self.colors["chat_bg"], highlightthickness=0)
            bubble_corner.pack(side=tk.LEFT)
            bubble_corner.create_polygon(10, 10, 0, 5, 0, 15, fill=self.colors["chat_receive"])
        
        # 更新画布滚动区域并滚动到底部
        self.messages_canvas.configure(scrollregion=self.messages_canvas.bbox("all"))
        self.messages_canvas.yview_moveto(1.0)
    
    def display_file_message(self, sender, content, time, file_path, file_size):
        """在聊天面板中显示文件消息"""
        # 创建消息框架
        message_frame = tk.Frame(self.chat_messages_content_frame, bg=self.colors["chat_bg"])
        message_frame.pack(fill=tk.X, pady=5)
        
        # 获取当前聊天面板宽度
        chat_width = self.messages_canvas.winfo_width() - 40  # 留出边距
        
        # 获取文件名和扩展名
        file_name = os.path.basename(file_path)
        file_ext = os.path.splitext(file_name)[1].lower()
        
        # 根据文件类型设置图标
        if file_ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp']:
            file_icon = "🖼️"
        elif file_ext in ['.pdf']:
            file_icon = "📄"
        elif file_ext in ['.doc', '.docx']:
            file_icon = "📝"
        elif file_ext in ['.xls', '.xlsx']:
            file_icon = "📊"
        elif file_ext in ['.txt']:
            file_icon = "📃"
        elif file_ext in ['.zip', '.rar', '.7z']:
            file_icon = "🗜️"
        else:
            file_icon = "📁"
        
        if sender == "self":
            # 自己发送的消息 - 靠右显示
            # 时间标签
            time_label = tk.Label(message_frame, text=time, font=(self.font_family[0], 9), 
                                 fg=self.colors["medium"], bg=self.colors["chat_bg"])
            time_label.pack(side=tk.RIGHT, padx=10)
            
            # 消息内容框架
            bubble_frame = tk.Frame(message_frame, bg=self.colors["chat_send"], bd=0, highlightthickness=0)
            bubble_frame.pack(side=tk.RIGHT, padx=10, pady=2)
            
            # 文件信息框架
            file_info_frame = tk.Frame(bubble_frame, bg=self.colors["chat_send"])
            file_info_frame.pack(padx=10, pady=8)
            
            # 文件图标
            icon_label = tk.Label(file_info_frame, text=file_icon, font=("Arial", 24), 
                                 bg=self.colors["chat_send"])
            icon_label.pack(side=tk.LEFT, padx=(0, 10))
            
            # 文件详情框架
            details_frame = tk.Frame(file_info_frame, bg=self.colors["chat_send"])
            details_frame.pack(side=tk.LEFT, fill=tk.Y)
            
            # 文件名
            name_label = tk.Label(details_frame, text=file_name, font=(self.font_family[0], 10, "bold"), 
                                 fg=self.colors["dark"], bg=self.colors["chat_send"], wraplength=chat_width*0.5, anchor="w")
            name_label.pack(fill=tk.X, anchor="w")
            
            # 文件大小
            size_label = tk.Label(details_frame, text=f"{file_size}", font=(self.font_family[0], 9), 
                                 fg=self.colors["medium"], bg=self.colors["chat_send"], anchor="w")
            size_label.pack(fill=tk.X, anchor="w", pady=(2, 0))
            
            # 下载按钮
            download_frame = tk.Frame(bubble_frame, bg=self.colors["chat_send"])
            download_frame.pack(padx=10, pady=(0, 8))
            
            download_button = ttk.Button(download_frame, text="下载", width=8, style="Accent.TButton",
                                       command=lambda path=file_path: self.open_file(path))
            download_button.pack()
            
            # 创建气泡角（使用Canvas绘制三角形）
            bubble_corner = tk.Canvas(message_frame, width=10, height=20, bg=self.colors["chat_bg"], highlightthickness=0)
            bubble_corner.pack(side=tk.RIGHT)
            bubble_corner.create_polygon(0, 10, 10, 5, 10, 15, fill=self.colors["chat_send"])
        else:
            # 对方发送的消息 - 靠左显示
            # 时间标签
            time_label = tk.Label(message_frame, text=time, font=(self.font_family[0], 9), 
                                 fg=self.colors["medium"], bg=self.colors["chat_bg"])
            time_label.pack(side=tk.LEFT, padx=10)
            
            # 消息内容框架
            bubble_frame = tk.Frame(message_frame, bg=self.colors["chat_receive"], bd=0, highlightthickness=0)
            bubble_frame.pack(side=tk.LEFT, padx=10, pady=2)
            
            # 文件信息框架
            file_info_frame = tk.Frame(bubble_frame, bg=self.colors["chat_receive"])
            file_info_frame.pack(padx=10, pady=8)
            
            # 文件图标
            icon_label = tk.Label(file_info_frame, text=file_icon, font=("Arial", 24), 
                                 bg=self.colors["chat_receive"])
            icon_label.pack(side=tk.LEFT, padx=(0, 10))
            
            # 文件详情框架
            details_frame = tk.Frame(file_info_frame, bg=self.colors["chat_receive"])
            details_frame.pack(side=tk.LEFT, fill=tk.Y)
            
            # 文件名
            name_label = tk.Label(details_frame, text=file_name, font=(self.font_family[0], 10, "bold"), 
                                 fg=self.colors["dark"], bg=self.colors["chat_receive"], wraplength=chat_width*0.5, anchor="w")
            name_label.pack(fill=tk.X, anchor="w")
            
            # 文件大小
            size_label = tk.Label(details_frame, text=f"{file_size}", font=(self.font_family[0], 9), 
                                 fg=self.colors["medium"], bg=self.colors["chat_receive"], anchor="w")
            size_label.pack(fill=tk.X, anchor="w", pady=(2, 0))
            
            # 下载按钮
            download_frame = tk.Frame(bubble_frame, bg=self.colors["chat_receive"])
            download_frame.pack(padx=10, pady=(0, 8))
            
            download_button = ttk.Button(download_frame, text="下载", width=8, style="Accent.TButton",
                                       command=lambda path=file_path: self.open_file(path))
            download_button.pack()
            
            # 创建气泡角（使用Canvas绘制三角形）
            bubble_corner = tk.Canvas(message_frame, width=10, height=20, bg=self.colors["chat_bg"], highlightthickness=0)
            bubble_corner.pack(side=tk.LEFT)
            bubble_corner.create_polygon(10, 10, 0, 5, 0, 15, fill=self.colors["chat_receive"])
        
        # 更新画布滚动区域并滚动到底部
        self.messages_canvas.configure(scrollregion=self.messages_canvas.bbox("all"))
        self.messages_canvas.yview_moveto(1.0)
    
    def send_message(self):
        """发送文本消息"""
        if not self.current_friend:
            messagebox.showinfo("提示", "请先选择一位好友")
            return
        
        # 获取输入的消息内容
        message_content = self.message_entry.get("1.0", tk.END).strip()
        
        if message_content:
            # 获取当前时间
            current_time = datetime.now().strftime("%H:%M")
            
            # 显示自己发送的消息
            self.display_text_message("self", message_content, current_time)
            
            # 保存消息到数据库
            self.db_manager.add_message(
                self.current_friend["id"], 
                "self", 
                message_content, 
                "text", 
                current_time
            )
            
            # 更新好友列表中的最后一条消息
            self.current_friend["last_message"] = message_content
            self.current_friend["last_time"] = current_time
            
            # 清空输入框
            self.message_entry.delete("1.0", tk.END)
            
            # 如果表情面板是打开的，关闭它
            if self.emoji_panel_open:
                self.toggle_emoji_panel()
            
            # 记录日志
            self.logger.info(f"向 {self.current_friend['name']} 发送消息: {message_content}")
            
            # 模拟对方回复（随机）
            if random.random() > 0.5:
                replies = [
                    "好的，我知道了", "明白了，稍后回复你", "嗯嗯", "是的", "没问题", 
                    "哈哈，有意思", "我正在忙，稍后联系", "好的，谢谢", "不客气", "下次再说吧",
                    "😊", "👍", "😄", "好的👌", "知道了🤗"
                ]
                reply_content = random.choice(replies)
                
                # 延迟回复
                self.root.after(1000, lambda: self.receive_text_message(reply_content, current_time))
    
    def send_image(self):
        """发送图片"""
        if not self.current_friend:
            messagebox.showinfo("提示", "请先选择一位好友")
            return
            
        # 打开文件选择对话框
        file_path = filedialog.askopenfilename(
            title="选择图片",
            filetypes=[("图片文件", "*.jpg;*.jpeg;*.png;*.gif;*.bmp")]
        )
        
        if file_path:
            # 获取当前时间
            current_time = datetime.now().strftime("%H:%M")
            
            # 获取文件名
            file_name = os.path.basename(file_path)
            
            # 显示自己发送的图片
            self.display_image_message("self", file_name, current_time, file_path)
            
            # 保存消息到数据库
            self.db_manager.add_message(
                self.current_friend["id"], 
                "self", 
                file_name, 
                "image", 
                current_time,
                path=file_path
            )
            
            # 更新好友列表中的最后一条消息
            self.current_friend["last_message"] = f"[图片]"
            self.current_friend["last_time"] = current_time
            
            # 如果表情面板是打开的，关闭它
            if self.emoji_panel_open:
                self.toggle_emoji_panel()
            
            # 记录日志
            self.logger.info(f"向 {self.current_friend['name']} 发送图片: {file_name}")
            
            # 模拟对方回复（随机）
            if random.random() > 0.5:
                replies = [
                    "图片收到了", "挺好看的", "这张照片不错", "很有感觉", "👍"
                ]
                reply_content = random.choice(replies)
                
                # 延迟回复
                self.root.after(1000, lambda: self.receive_text_message(reply_content, current_time))
    
    def send_file(self):
        """发送文件"""
        if not self.current_friend:
            messagebox.showinfo("提示", "请先选择一位好友")
            return
            
        # 打开文件选择对话框
        file_path = filedialog.askopenfilename(
            title="选择文件",
            filetypes=[
                ("所有文件", "*.*"),
                ("Excel文件", "*.xls;*.xlsx"),
                ("文本文件", "*.txt"),
                ("Word文件", "*.doc;*.docx"),
                ("PDF文件", "*.pdf"),
                ("图片文件", "*.jpg;*.jpeg;*.png;*.gif;*.bmp")
            ]
        )
        
        if file_path:
            # 获取当前时间
            current_time = datetime.now().strftime("%H:%M")
            
            # 获取文件名和文件大小
            file_name = os.path.basename(file_path)
            file_size = self.format_file_size(os.path.getsize(file_path))
            
            # 显示自己发送的文件
            self.display_file_message("self", file_name, current_time, file_path, file_size)
            
            # 保存消息到数据库
            self.db_manager.add_message(
                self.current_friend["id"], 
                "self", 
                file_name, 
                "file", 
                current_time,
                path=file_path,
                size=file_size
            )
            
            # 更新好友列表中的最后一条消息
            self.current_friend["last_message"] = f"[文件] {file_name}"
            self.current_friend["last_time"] = current_time
            
            # 如果表情面板是打开的，关闭它
            if self.emoji_panel_open:
                self.toggle_emoji_panel()
            
            # 记录日志
            self.logger.info(f"向 {self.current_friend['name']} 发送文件: {file_name}")
            
            # 模拟对方回复（随机）
            if random.random() > 0.5:
                replies = [
                    "文件收到了", "我稍后查看", "好的，谢谢", "收到，辛苦了", "👍"
                ]
                reply_content = random.choice(replies)
                
                # 延迟回复
                self.root.after(1000, lambda: self.receive_text_message(reply_content, current_time))
    
    def receive_text_message(self, content, time):
        """接收文本消息"""
        if not self.current_friend:
            return
            
        # 显示对方发送的消息
        self.display_text_message("friend", content, time)
        
        # 保存消息到数据库
        self.db_manager.add_message(
            self.current_friend["id"], 
            "friend", 
            content, 
            "text", 
            time
        )
        
        # 更新好友列表中的最后一条消息
        self.current_friend["last_message"] = content
        self.current_friend["last_time"] = time
        
        # 记录日志
        self.logger.info(f"收到来自 {self.current_friend['name']} 的消息: {content}")
    
    def format_file_size(self, size_bytes):
        """格式化文件大小显示"""
        units = ["B", "KB", "MB", "GB", "TB"]
        unit_index = 0
        while size_bytes >= 1024 and unit_index < len(units) - 1:
            size_bytes /= 1024
            unit_index += 1
        return f"{size_bytes:.2f} {units[unit_index]}"
    
    def open_file(self, file_path):
        """打开文件"""
        try:
            import os
            if os.name == 'nt':  # Windows
                os.startfile(file_path)
            else:  # macOS/Linux
                import subprocess
                if os.name == 'posix':  # macOS/Linux
                    subprocess.run(['open', file_path])  # macOS
                else:
                    subprocess.run(['xdg-open', file_path])  # Linux
            
            self.logger.info(f"打开文件: {file_path}")
        except Exception as e:
            messagebox.showerror("错误", f"无法打开文件: {str(e)}")
            self.logger.error(f"打开文件失败: {str(e)}")    