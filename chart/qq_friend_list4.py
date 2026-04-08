import tkinter as tk
from tkinter import ttk, font
from tkinter import messagebox
import random
from qq_chat_window import ChatWindow

class QQFriendListApp:
    def __init__(self, root):
        self.root = root
        self.root.title("QQ好友列表")
        self.root.geometry("300x600")
        self.root.resizable(False, False)
        
        # 打开的聊天窗口字典
        self.open_chats = {}
        
        # 设置中文字体
        self.font_family = "SimHei"  # 中文字体
        self.normal_font = font.Font(family=self.font_family, size=10)
        self.group_font = font.Font(family=self.font_family, size=11, weight="bold")
        
        # 创建主框架
        self.main_frame = tk.Frame(self.root, bg="#f0f0f0")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建顶部装饰条
        self.top_bar = tk.Frame(self.main_frame, bg="#2b78e4", height=30)
        self.top_bar.pack(fill=tk.X)
        self.top_bar.pack_propagate(0)
        
        # 顶部标题
        self.title_label = tk.Label(self.top_bar, text="QQ好友列表", bg="#2b78e4", fg="white", font=self.group_font)
        self.title_label.pack(side=tk.LEFT, padx=10, pady=5)
        
        # 创建搜索框
        self.search_frame = tk.Frame(self.main_frame, bg="#e0e0e0", height=40)
        self.search_frame.pack(fill=tk.X, padx=5, pady=5)
        self.search_frame.pack_propagate(0)
        
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(self.search_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side=tk.LEFT, padx=10, pady=5, fill=tk.X, expand=True)
        self.search_entry.bind("<Return>", self.search_friend)
        
        self.search_btn = ttk.Button(self.search_frame, text="搜索", width=8, command=self.search_friend)
        self.search_btn.pack(side=tk.RIGHT, padx=5, pady=5)
        
        # 创建自定义样式
        self.style = ttk.Style()
        
        # 配置Treeview样式
        self.style.configure("QQ.Treeview", 
                            background="#f0f0f0",
                            foreground="black",
                            rowheight=30,
                            fieldbackground="#f0f0f0",
                            font=self.normal_font)
        
        self.style.configure("QQ.Treeview.Heading", 
                            background="#e8e8e8",
                            foreground="black",
                            relief="flat",
                            font=self.group_font)
        
        # 配置Treeview项的样式
        self.style.map("QQ.Treeview",
                      background=[('selected', '#d9e8f7'), ('active', '#e6f2ff')],
                      foreground=[('selected', 'black')])
        
        # 创建Treeview控件
        self.tree = ttk.Treeview(self.main_frame, style="QQ.Treeview", show="tree", selectmode="browse")
        self.tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 添加滚动条
        self.scrollbar = ttk.Scrollbar(self.main_frame, orient="vertical", command=self.tree.yview)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.configure(yscrollcommand=self.scrollbar.set)
        
        # 绑定点击事件
        self.tree.bind("<Double-1>", self.on_item_double_click)
        self.tree.bind("<ButtonRelease-1>", self.on_item_click)
        
        # 模拟好友数据
        self.friend_data = self.generate_friend_data()
        
        # 构建好友列表
        self.build_friend_list()
        
        # 状态栏
        self.status_bar = tk.Label(self.root, text="在线: 100人", bd=1, relief=tk.SUNKEN, anchor=tk.W, font=self.normal_font)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def generate_friend_data(self):
        """生成模拟好友数据"""
        groups = {
            "我的好友": ["张三", "李四", "王五", "赵六", "孙七", "周八", "吴九", "郑十"],
            "家人": ["爸爸", "妈妈", "哥哥", "姐姐", "弟弟", "妹妹"],
            "同学": ["大学同学", "高中同学", "初中同学", "小学同学"],
            "同事": ["产品部", "开发部", "设计部", "测试部", "市场部"],
            "特别关心": ["特别好友1", "特别好友2", "特别好友3"]
        }
        
        # 为每个好友添加在线状态和头像
        for group, friends in groups.items():
            online_friends = random.sample(friends, random.randint(1, len(friends)))
            for i, friend in enumerate(friends):
                groups[group][i] = {
                    "name": friend,
                    "online": friend in online_friends,
                    "avatar": f"avatar_{i % 5}.png"  # 模拟5种不同头像
                }
        
        return groups
    
    def build_friend_list(self):
        """构建好友列表UI"""
        # 清空现有内容
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 为每个分组创建节点
        for group_name, friends in self.friend_data.items():
            # 计算在线人数
            online_count = sum(1 for friend in friends if friend["online"])
            total_count = len(friends)
            
            # 创建分组节点
            group_node = self.tree.insert("", "end", text=f"{group_name} ({online_count}/{total_count})", open=True)
            
            # 为该分组的每个好友创建子节点
            for friend in friends:
                status_text = "在线" if friend["online"] else "离线"
                status_color = "#00aa00" if friend["online"] else "#999999"
                
                # 创建好友节点，添加状态信息
                self.tree.insert(group_node, "end", text=friend["name"], values=(status_text,), tags=(status_text,))
        
        # 配置标签样式
        self.tree.tag_configure("在线", foreground="#00aa00")
        self.tree.tag_configure("离线", foreground="#999999")
    
    def on_item_click(self, event):
        """处理项目点击事件"""
        region = self.tree.identify_region(event.x, event.y)
        item = self.tree.identify_row(event.y)
        
        if region == "indicator":
            # 如果点击的是展开/折叠指示器，切换状态
            if self.tree.item(item, "open"):
                self.tree.item(item, open=False)
            else:
                self.tree.item(item, open=True)
    
    def on_item_double_click(self, event):
        """处理项目双击事件"""
        item = self.tree.identify_row(event.y)
        if item:
            # 获取节点文本
            node_text = self.tree.item(item, "text")
            
            # 如果点击的是好友（没有括号）
            if "(" not in node_text:
                self.open_chat_window(node_text)
    
    def open_chat_window(self, friend_name):
        """打开聊天窗口"""
        # 检查是否已打开该好友的聊天窗口
        if friend_name in self.open_chats:
            # 如果已打开，激活该窗口
            self.open_chats[friend_name].lift()
        else:
            # 如果未打开，创建新的聊天窗口
            chat_window = ChatWindow(self.root, friend_name, self)
            self.open_chats[friend_name] = chat_window
    
    def close_chat_window(self, friend_name):
        """关闭聊天窗口"""
        if friend_name in self.open_chats:
            del self.open_chats[friend_name]
    
    def search_friend(self, event=None):
        """搜索好友功能"""
        search_text = self.search_var.get().strip().lower()
        if not search_text:
            self.build_friend_list()  # 如果搜索框为空，显示完整好友列表
            return
        
        # 清空现有内容
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 创建搜索结果分组
        search_results_node = self.tree.insert("", "end", text="搜索结果", open=True)
        
        # 遍历所有好友查找匹配项
        found = False
        for group_name, friends in self.friend_data.items():
            for friend in friends:
                if search_text in friend["name"].lower():
                    status_text = "在线" if friend["online"] else "离线"
                    status_color = "#00aa00" if friend["online"] else "#999999"
                    
                    # 创建好友节点
                    self.tree.insert(search_results_node, "end", text=friend["name"], values=(status_text,), tags=(status_text,))
                    found = True
        
        # 配置标签样式
        self.tree.tag_configure("在线", foreground="#00aa00")
        self.tree.tag_configure("离线", foreground="#999999")
        
        # 如果没有找到结果
        if not found:
            self.tree.insert(search_results_node, "end", text="没有找到匹配的好友", tags=("no-result",))
            self.tree.tag_configure("no-result", foreground="#999999")

if __name__ == "__main__":
    root = tk.Tk()
    app = QQFriendListApp(root)
    root.mainloop()    