import tkinter as tk
from tkinter import ttk
from datetime import datetime, timedelta
import random

class SocialApp:
    def __init__(self, root):
        self.root = root
        self.root.title("社交好友列表")
        self.root.geometry("300x600")
        self.root.resizable(False, True)
        
        # 设置字体，确保中文正常显示
        self.font_family = ("SimHei", "WenQuanYi Micro Hei", "Heiti TC")
        
        # 颜色方案
        self.colors = {
            "primary": "#3498db",      # 主色调 - 蓝色
            "secondary": "#2ecc71",    # 辅助色 - 绿色
            "accent": "#e74c3c",       # 强调色 - 红色
            "light": "#f5f5f5",        # 浅色背景
            "medium": "#bdc3c7",       # 中性色
            "dark": "#34495e"          # 深色文本
        }
        
        # 创建主框架
        self.main_frame = tk.Frame(root)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建搜索框
        self.create_search_bar()
        
        # 创建好友列表框架和滚动条
        self.create_friends_list()
        
        # 模拟添加10个好友
        self.populate_friends()
        
    def create_search_bar(self):
        """创建搜索框"""
        search_frame = tk.Frame(self.main_frame, bg=self.colors["light"], height=40)
        search_frame.pack(fill=tk.X, padx=10, pady=10)
        search_frame.pack_propagate(False)
        
        # 搜索框样式改进
        search_entry = ttk.Entry(search_frame, width=30, font=(self.font_family[0], 10))
        search_entry.insert(0, "搜索")
        search_entry.pack(side=tk.LEFT, padx=10, pady=5, fill=tk.X, expand=True)
        
        # 搜索按钮样式改进
        search_button = ttk.Button(search_frame, text="🔍", width=5, style="Accent.TButton")
        search_button.pack(side=tk.RIGHT, padx=5, pady=5)
        
    def create_friends_list(self):
        """创建好友列表框架和滚动条"""
        # 创建画布和滚动条
        self.canvas = tk.Canvas(self.main_frame, bg="white")
        scrollbar = ttk.Scrollbar(self.main_frame, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 绑定鼠标滚轮事件
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        
        # 创建好友列表框架
        self.friends_frame = tk.Frame(self.canvas, bg="white")
        self.friends_frame_id = self.canvas.create_window((0, 0), window=self.friends_frame, anchor="nw")
        
        # 绑定事件，使画布能够自适应内容大小
        self.friends_frame.bind("<Configure>", self._on_frame_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
    
    def _on_mousewheel(self, event):
        """鼠标滚轮事件处理"""
        self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    def _on_frame_configure(self, event):
        """当好友列表框架大小变化时，更新画布滚动区域"""
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def _on_canvas_configure(self, event):
        """当画布大小变化时，调整好友列表框架的宽度"""
        self.canvas.itemconfig(self.friends_frame_id, width=event.width)
    
    def populate_friends(self):
        """模拟添加10个好友"""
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
            
            # 创建好友项
            self.create_friend_item(
                name=friend_names[i], 
                last_message=last_messages[i], 
                last_time=time_str,
                is_online=random.choice([True, False])
            )
    
    def create_friend_item(self, name, last_message, last_time, is_online=True):
        """创建单个好友项"""
        # 创建主框架
        friend_frame = tk.Frame(self.friends_frame, bg="white", height=75)
        friend_frame.pack(fill=tk.X, padx=10, pady=2)
        friend_frame.pack_propagate(False)
        
        # 添加分隔线
        separator = tk.Frame(friend_frame, height=1, bg=self.colors["light"])
        separator.pack(fill=tk.X, padx=(75, 0))
        
        # 鼠标悬停效果 - 添加平滑过渡
        def on_enter(e):
            friend_frame.configure(bg=self.colors["light"])
            # 可以在这里添加更多动画效果
            
        def on_leave(e):
            friend_frame.configure(bg="white")
            # 可以在这里添加更多动画效果
            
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
        avatar_canvas.create_text(25, 25, text=name[0], font=(self.font_family[0], 16), fill="white")
        
        # 在线状态指示 - 使用圆形和阴影效果
        if is_online:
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
        name_label = tk.Label(name_time_frame, text=name, font=(self.font_family[0], 12, "bold"), 
                             fg=self.colors["dark"], bg="white", anchor="w")
        name_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # 最后聊天时间
        time_label = tk.Label(name_time_frame, text=last_time, font=(self.font_family[0], 10), 
                            fg=self.colors["medium"], bg="white", anchor="e")
        time_label.pack(side=tk.RIGHT)
        
        # 最后一条消息
        message_label = tk.Label(info_frame, text=last_message, font=(self.font_family[0], 10), 
                               fg=self.colors["medium"], bg="white", anchor="w", wraplength=200)
        message_label.pack(fill=tk.X, pady=(2, 0))

if __name__ == "__main__":
    root = tk.Tk()
    
    # 设置ttk样式
    style = ttk.Style()
    style.configure("Accent.TButton", font=(None, 10))
    
    app = SocialApp(root)
    root.mainloop()    