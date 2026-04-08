import tkinter as tk
from tkinter import ttk, font
from tkinter import messagebox
import random

class QQFriendListApp:
    def __init__(self, root):
        self.root = root
        self.root.title("QQ好友列表")
        self.root.geometry("300x600")
        self.root.resizable(False, False)
        
        # 设置中文字体
        self.font_family = "SimHei"  # 中文字体
        self.normal_font = font.Font(family=self.font_family, size=10)
        self.group_font = font.Font(family=self.font_family, size=11, weight="bold")
        
        # 创建主框架
        self.main_frame = tk.Frame(self.root, bg="#f0f0f0")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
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
        
        # 创建好友列表容器
        self.friends_frame = tk.Frame(self.main_frame, bg="#f0f0f0")
        self.friends_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 创建滚动条
        self.scrollbar = ttk.Scrollbar(self.friends_frame)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 创建好友列表画布
        self.canvas = tk.Canvas(self.friends_frame, bg="#f0f0f0", yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scrollbar.config(command=self.canvas.yview)
        
        # 创建一个框架用于放置所有内容
        self.content_frame = tk.Frame(self.canvas, bg="#f0f0f0")
        self.canvas_frame = self.canvas.create_window((0, 0), window=self.content_frame, anchor="nw")
        
        # 绑定事件处理滚动
        self.content_frame.bind("<Configure>", self.on_frame_configure)
        self.canvas.bind("<Configure>", self.on_canvas_configure)
        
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
        for widget in self.content_frame.winfo_children():
            widget.destroy()
        
        # 为每个分组创建UI元素
        for group_name, friends in self.friend_data.items():
            # 计算在线人数
            online_count = sum(1 for friend in friends if friend["online"])
            total_count = len(friends)
            
            # 创建分组标题
            group_frame = tk.Frame(self.content_frame, bg="#e8e8e8", height=30)
            group_frame.pack(fill=tk.X, pady=(5, 0))
            group_frame.pack_propagate(0)
            
            # 分组展开/折叠状态
            group_expanded = tk.BooleanVar(value=True)
            
            # 箭头图标
            arrow_label = tk.Label(group_frame, text="▼", bg="#e8e8e8", font=self.normal_font, width=2)
            arrow_label.pack(side=tk.LEFT, padx=5)
            
            # 分组名称和在线人数
            group_info = f"{group_name} ({online_count}/{total_count})"
            group_label = tk.Label(group_frame, text=group_info, bg="#e8e8e8", font=self.group_font, anchor=tk.W)
            group_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
            
            # 创建好友列表框架
            friends_list_frame = tk.Frame(self.content_frame, bg="#f8f8f8")
            friends_list_frame.pack(fill=tk.X)
            
            # 为该分组的每个好友创建UI元素
            for friend in friends:
                friend_frame = tk.Frame(friends_list_frame, bg="#f8f8f8", height=40)
                friend_frame.pack(fill=tk.X, padx=5, pady=1)
                friend_frame.pack_propagate(0)
                
                # 头像
                avatar_label = tk.Label(friend_frame, text="头像", bg="#d0d0d0", width=4, height=2)
                avatar_label.pack(side=tk.LEFT, padx=5, pady=2)
                
                # 名称和状态
                name_status_frame = tk.Frame(friend_frame, bg="#f8f8f8")
                name_status_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, pady=2)
                
                # 名称
                name_label = tk.Label(name_status_frame, text=friend["name"], bg="#f8f8f8", font=self.normal_font, anchor=tk.W)
                name_label.pack(side=tk.TOP, fill=tk.X, padx=5)
                
                # 状态
                status_text = "在线" if friend["online"] else "离线"
                status_color = "#00aa00" if friend["online"] else "#999999"
                status_label = tk.Label(name_status_frame, text=status_text, bg="#f8f8f8", fg=status_color, font=("SimHei", 8), anchor=tk.W)
                status_label.pack(side=tk.BOTTOM, fill=tk.X, padx=5)
                
                # 绑定点击事件
                def open_chat(event, name=friend["name"]):
                    self.open_chat_window(name)
                
                friend_frame.bind("<Button-1>", open_chat)
                avatar_label.bind("<Button-1>", open_chat)
                name_label.bind("<Button-1>", open_chat)
                status_label.bind("<Button-1>", open_chat)
            
            # 计算好友列表的自然高度
            friends_list_frame.update_idletasks()
            natural_height = friends_list_frame.winfo_reqheight()
            
            # 隐藏好友列表（初始状态）
            friends_list_frame.pack_forget()
            
            # 绑定点击事件 - 添加动画效果
            def toggle_group(event, frame=group_frame, var=group_expanded, arrow=arrow_label, friends_frame=friends_list_frame, height=natural_height):
                var.set(not var.get())
                if var.get():
                    arrow.config(text="▼")
                    self.animate_expand(friends_frame, height)
                else:
                    arrow.config(text="▶")
                    self.animate_collapse(friends_frame, height)
            
            group_frame.bind("<Button-1>", toggle_group)
            arrow_label.bind("<Button-1>", toggle_group)
            group_label.bind("<Button-1>", toggle_group)
            
            # 根据展开状态显示或隐藏好友列表
            if group_expanded.get():
                friends_list_frame.pack(fill=tk.X)
    
    def animate_expand(self, frame, target_height, current_height=0, step=5):
        """展开动画"""
        if current_height < target_height:
            current_height += step
            if current_height > target_height:
                current_height = target_height
            
            frame.config(height=current_height)
            frame.pack(fill=tk.X)
            self.root.update_idletasks()
            
            # 继续动画
            self.root.after(10, lambda: self.animate_expand(frame, target_height, current_height, step))
        else:
            # 动画完成后恢复正常
            frame.config(height=tk.NONE)
    
    def animate_collapse(self, frame, start_height, current_height=None, step=5):
        """收起动画"""
        if current_height is None:
            current_height = start_height
        
        if current_height > 0:
            current_height -= step
            if current_height < 0:
                current_height = 0
            
            frame.config(height=current_height)
            self.root.update_idletasks()
            
            # 继续动画
            self.root.after(10, lambda: self.animate_collapse(frame, start_height, current_height, step))
        else:
            # 动画完成后隐藏框架
            frame.pack_forget()
    
    def on_frame_configure(self, event):
        """当内容框架大小改变时，更新画布滚动区域"""
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def on_canvas_configure(self, event):
        """当画布大小改变时，调整内容框架的宽度"""
        self.canvas.itemconfig(self.canvas_frame, width=event.width)
    
    def search_friend(self, event=None):
        """搜索好友功能"""
        search_text = self.search_var.get().strip().lower()
        if not search_text:
            self.build_friend_list()  # 如果搜索框为空，显示完整好友列表
            return
        
        # 创建搜索结果
        search_results = {"搜索结果": []}
        
        # 遍历所有好友查找匹配项
        for group_name, friends in self.friend_data.items():
            for friend in friends:
                if search_text in friend["name"].lower():
                    search_results["搜索结果"].append(friend)
        
        # 清空现有内容
        for widget in self.content_frame.winfo_children():
            widget.destroy()
        
        # 显示搜索结果
        if search_results["搜索结果"]:
            # 计算在线人数
            online_count = sum(1 for friend in search_results["搜索结果"] if friend["online"])
            total_count = len(search_results["搜索结果"])
            
            # 创建搜索结果标题
            group_frame = tk.Frame(self.content_frame, bg="#e8e8e8", height=30)
            group_frame.pack(fill=tk.X, pady=(5, 0))
            group_frame.pack_propagate(0)
            
            # 搜索结果始终展开
            arrow_label = tk.Label(group_frame, text="▼", bg="#e8e8e8", font=self.normal_font, width=2)
            arrow_label.pack(side=tk.LEFT, padx=5)
            
            
            # 分组名称和在线人数
            group_info = f"搜索结果 ({online_count}/{total_count})"
            group_label = tk.Label(group_frame, text=group_info, bg="#e8e8e8", font=self.group_font, anchor=tk.W)
            group_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
            
            # 创建好友列表框架
            friends_list_frame = tk.Frame(self.content_frame, bg="#f8f8f8")
            friends_list_frame.pack(fill=tk.X)
            
            # 为搜索结果中的每个好友创建UI元素
            for friend in search_results["搜索结果"]:
                friend_frame = tk.Frame(friends_list_frame, bg="#f8f8f8", height=40)
                friend_frame.pack(fill=tk.X, padx=5, pady=1)
                friend_frame.pack_propagate(0)
                
                # 头像
                avatar_label = tk.Label(friend_frame, text="头像", bg="#d0d0d0", width=4, height=2)
                avatar_label.pack(side=tk.LEFT, padx=5, pady=2)
                
                # 名称和状态
                name_status_frame = tk.Frame(friend_frame, bg="#f8f8f8")
                name_status_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, pady=2)
                
                # 名称
                name_label = tk.Label(name_status_frame, text=friend["name"], bg="#f8f8f8", font=self.normal_font, anchor=tk.W)
                name_label.pack(side=tk.TOP, fill=tk.X, padx=5)
                
                # 状态
                status_text = "在线" if friend["online"] else "离线"
                status_color = "#00aa00" if friend["online"] else "#999999"
                status_label = tk.Label(name_status_frame, text=status_text, bg="#f8f8f8", fg=status_color, font=("SimHei", 8), anchor=tk.W)
                status_label.pack(side=tk.BOTTOM, fill=tk.X, padx=5)
                
                # 绑定点击事件
                def open_chat(event, name=friend["name"]):
                    self.open_chat_window(name)
                
                friend_frame.bind("<Button-1>", open_chat)
                avatar_label.bind("<Button-1>", open_chat)
                name_label.bind("<Button-1>", open_chat)
                status_label.bind("<Button-1>", open_chat)
        else:
            # 没有搜索结果
            no_result_label = tk.Label(self.content_frame, text="没有找到匹配的好友", bg="#f0f0f0", font=self.normal_font, pady=20)
            no_result_label.pack(fill=tk.BOTH, expand=True)
    
    def open_chat_window(self, friend_name):
        """打开聊天窗口"""
        messagebox.showinfo("聊天窗口", f"与 {friend_name} 的聊天窗口已打开")

if __name__ == "__main__":
    root = tk.Tk()
    app = QQFriendListApp(root)
    root.mainloop()    