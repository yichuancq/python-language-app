import tkinter as tk
from tkinter import ttk, scrolledtext
from datetime import datetime, timedelta
import random

class SocialApp:
    def __init__(self, root):
        self.root = root
        self.root.title("社交聊天应用")
        self.root.geometry("800x600")
        self.root.resizable(True, True)
        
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
        
        # 模拟好友数据
        self.friends = []
        self.friend_messages = {}
        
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
        
        # 表情按钮和输入区域框架
        self.bottom_frame = tk.Frame(self.chat_frame, bg="white")
        self.bottom_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # 表情按钮
        self.emoji_button = ttk.Button(self.bottom_frame, text="😀", width=3, command=self.toggle_emoji_panel)
        self.emoji_button.pack(side=tk.LEFT, padx=(0, 5), pady=5)
        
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
        else:
            # 显示在输入框上方
            self.emoji_panel.pack(fill=tk.X, padx=10, pady=(0, 5))
            self.emoji_panel_open = True
    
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
        # 模拟好友数据
        friend_names = ["张三", "李四", "王五", "赵六", "钱七", "孙八", "周九", "吴十", "郑十一", "王十二"]
        last_messages = [
            "最近怎么样？", "我明天要出差", "一起吃个饭吧", "这个电影好看吗？", "工作忙吗？",
            "周末有什么计划？", "你在哪里？", "收到我的消息了吗？", "我想买个新手机", "今天天气不错"
        ]
        
        # 创建10个好友项
        for i in range(10):
            # 随机生成最后聊天时间（过去24小时内）
            random_hours = random.randint(0, 23)
            random_minutes = random.randint(0, 59)
            last_time = datetime.now() - timedelta(hours=random_hours, minutes=random_minutes)
            time_str = last_time.strftime("%H:%M") if last_time.date() == datetime.now().date() else last_time.strftime("%m-%d")
            
            friend = {
                "id": i,
                "name": friend_names[i],
                "last_message": last_messages[i],
                "last_time": time_str,
                "is_online": random.choice([True, False]),
                "messages": []  # 存储与该好友的聊天记录
            }
            
            self.friends.append(friend)
            self.friend_messages[i] = []
            
            # 创建好友项UI
            self.create_friend_item(friend)
    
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
        
        # 头像区域
        avatar_frame = tk.Frame(friend_frame, bg=self.colors["primary"], width=50, height=50)
        avatar_frame.pack(side=tk.LEFT, padx=10, pady=10)
        avatar_frame.pack_propagate(False)
        
        # 圆角效果 - 使用Canvas绘制圆形头像
        avatar_canvas = tk.Canvas(avatar_frame, width=50, height=50, bg=self.colors["primary"], highlightthickness=0)
        avatar_canvas.pack()
        avatar_canvas.create_oval(2, 2, 48, 48, fill=self.colors["primary"])
        
        # 头像中的文字（使用名字首字母）
        avatar_canvas.create_text(25, 25, text=friend["name"][0], font=(self.font_family[0], 16), fill="white")
        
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
        # 清空当前聊天内容
        for widget in self.chat_messages_content_frame.winfo_children():
            widget.destroy()
        
        # 更新聊天头部
        self.chat_header_label.config(text=friend["name"])
        
        # 显示历史消息
        for message in friend["messages"]:
            self.display_message(message["sender"], message["content"], message["time"])
    
    def display_message(self, sender, content, time):
        """在聊天面板中显示消息"""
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
    
    def send_message(self):
        """发送消息"""
        if not self.current_friend:
            return
        
        # 获取输入的消息内容
        message_content = self.message_entry.get("1.0", tk.END).strip()
        
        if message_content:
            # 获取当前时间
            current_time = datetime.now().strftime("%H:%M")
            
            # 显示自己发送的消息
            self.display_message("self", message_content, current_time)
            
            # 保存消息到聊天记录
            self.current_friend["messages"].append({
                "sender": "self",
                "content": message_content,
                "time": current_time
            })
            
            # 更新好友列表中的最后一条消息
            self.current_friend["last_message"] = message_content
            self.current_friend["last_time"] = current_time
            
            # 清空输入框
            self.message_entry.delete("1.0", tk.END)
            
            # 如果表情面板是打开的，关闭它
            if self.emoji_panel_open:
                self.toggle_emoji_panel()
            
            # 模拟对方回复（随机）
            if random.random() > 0.5:
                replies = [
                    "好的，我知道了", "明白了，稍后回复你", "嗯嗯", "是的", "没问题", 
                    "哈哈，有意思", "我正在忙，稍后联系", "好的，谢谢", "不客气", "下次再说吧",
                    "😊", "👍", "😄", "好的👌", "知道了🤗"
                ]
                reply_content = random.choice(replies)
                
                # 延迟回复
                self.root.after(1000, lambda: self.receive_message(reply_content, current_time))
    
    def receive_message(self, content, time):
        """接收消息"""
        if not self.current_friend:
            return
            
        # 显示对方发送的消息
        self.display_message("friend", content, time)
        
        # 保存消息到聊天记录
        self.current_friend["messages"].append({
            "sender": "friend",
            "content": content,
            "time": time
        })
        
        # 更新好友列表中的最后一条消息
        self.current_friend["last_message"] = content
        self.current_friend["last_time"] = time

if __name__ == "__main__":
    root = tk.Tk()
    
    # 设置ttk样式
    style = ttk.Style()
    style.configure("Accent.TButton", font=(None, 10), background="#3498db", foreground="white")
    style.map("Accent.TButton", background=[('active', '#2980b9')])
    
    app = SocialApp(root)
    root.mainloop()    