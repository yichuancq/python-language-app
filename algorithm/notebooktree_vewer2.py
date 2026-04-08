import tkinter as tk
from tkinter import ttk, colorchooser, messagebox
import random
from datetime import datetime, timedelta
import math

class NotebookTreeViewer:
    def __init__(self, root):
        self.root = root
        self.root.title("笔记本树状结构可视化")
        self.root.geometry("1200x700")
        self.root.minsize(1000, 600)
        
        # 设置字体，确保中文正常显示
        self.default_font = ('SimHei', 10)
        self.header_font = ('SimHei', 12, 'bold')
        self.node_font = ('SimHei', 9)
        
        # 树布局参数
        self.node_width = 120
        self.node_height = 50
        self.horizontal_padding = 50
        self.vertical_padding = 80
        
        # 贝塞尔曲线参数
        self.bezier_offset = 50  # 控制点偏移量
        
        # 节点样式参数
        self.node_border_color = "#3b82f6"
        self.node_border_style = "solid"  # solid 或 dashed
        self.node_fill_color = "white"
        self.node_hover_color = "#e0f2fe"
        self.node_hover_border_color = "#0369a1"
        self.node_opacity = 1.0  # 透明度，0.0-1.0
        
        # 连接线样式参数
        self.link_color = "#9ca3af"
        self.link_style = "dashed"  # solid 或 dashed
        self.link_width = 2
        
        # 模拟数据（在布局参数定义后调用）
        self.notebooks = self.generate_mock_data()
        
        # 节点拖动相关变量
        self.dragging_node = None
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.drag_offset_x = 0
        self.drag_offset_y = 0
        self.drag_temp_lines = []
        
        # 创建UI
        self.create_control_panel()
        self.create_canvas_frame()
        
        # 初始化树
        self.initialize_tree()
    
    def generate_mock_data(self):
        """生成模拟数据"""
        titles = [
            "个人知识库", "技术学习", "前端开发", "后端开发", 
            "React框架", "Vue框架", "Node.js", "Django", 
            "生活记录", "旅行日志", "阅读笔记", "工作项目",
            "产品设计", "开发文档", "团队管理"
        ]
        
        # 确保有一个根节点
        notebooks = [
            {
                'id': 1, 
                'title': "个人知识库", 
                'content': "个人知识管理中心", 
                'created_at': (datetime.now() - timedelta(days=150)).strftime("%Y-%m-%d %H:%M:%S"),
                'updated_at': (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S"),
                'parent_id': None,
                'status': 1,
                'x': 450,  # 初始X坐标
                'y': 100   # 初始Y坐标
            }
        ]
        
        # 随机生成剩余数据
        for i in range(2, 11):
            parent_id = random.choice([None] + [n['id'] for n in notebooks if n['id'] < i]) if i > 2 else 1
            
            # 确保只有一个根节点
            if parent_id is None and any(n['parent_id'] is None for n in notebooks):
                parent_id = random.choice([n['id'] for n in notebooks])
            
            title = random.choice(titles)
            titles.remove(title) if title in titles else None
            
            # 计算初始位置（基于父节点）
            parent_node = next((n for n in notebooks if n['id'] == parent_id), None)
            if parent_node:
                x = parent_node['x'] + random.randint(-100, 100)
                y = parent_node['y'] + self.node_height + self.vertical_padding
            else:
                x = random.randint(100, 800)
                y = random.randint(100, 300)
            
            notebooks.append({
                'id': i,
                'title': title,
                'content': f"{title}的相关内容",
                'created_at': (datetime.now() - timedelta(days=random.randint(30, 150))).strftime("%Y-%m-%d %H:%M:%S"),
                'updated_at': (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d %H:%M:%S"),
                'parent_id': parent_id,
                'status': random.choice([0, 1]),
                'x': x,
                'y': y
            })
        
        return notebooks
    
    def create_control_panel(self):
        """创建控制面板"""
        control_frame = ttk.LabelFrame(self.root, text="样式设置", padding="10")
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(10, 5), pady=10)
        
        # 节点样式设置
        node_frame = ttk.LabelFrame(control_frame, text="节点样式", padding="5")
        node_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 节点边框颜色
        ttk.Label(node_frame, text="边框颜色:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.node_border_color_var = tk.StringVar(value=self.node_border_color)
        border_color_btn = ttk.Button(
            node_frame, 
            text="选择颜色", 
            command=lambda: self.choose_color(self.node_border_color_var, "node_border")
        )
        border_color_btn.grid(row=0, column=1, sticky=tk.W, pady=2)
        
        # 节点边框样式
        ttk.Label(node_frame, text="边框样式:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.node_border_style_var = tk.StringVar(value=self.node_border_style)
        border_style_combo = ttk.Combobox(
            node_frame, 
            textvariable=self.node_border_style_var,
            values=["solid", "dashed"],
            state="readonly",
            width=10
        )
        border_style_combo.grid(row=1, column=1, sticky=tk.W, pady=2)
        border_style_combo.bind("<<ComboboxSelected>>", lambda e: self.update_style())
        
        # 节点填充颜色
        ttk.Label(node_frame, text="填充颜色:").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.node_fill_color_var = tk.StringVar(value=self.node_fill_color)
        fill_color_btn = ttk.Button(
            node_frame, 
            text="选择颜色", 
            command=lambda: self.choose_color(self.node_fill_color_var, "node_fill")
        )
        fill_color_btn.grid(row=2, column=1, sticky=tk.W, pady=2)
        
        # 节点透明度
        ttk.Label(node_frame, text="透明度:").grid(row=3, column=0, sticky=tk.W, pady=2)
        self.node_opacity_var = tk.DoubleVar(value=self.node_opacity)
        opacity_scale = ttk.Scale(
            node_frame,
            variable=self.node_opacity_var,
            from_=0.1,
            to=1.0,
            orient=tk.HORIZONTAL,
            length=150,
            command=lambda e: self.update_style()
        )
        opacity_scale.grid(row=3, column=1, sticky=tk.W, pady=2)
        
        # 连接线样式设置
        link_frame = ttk.LabelFrame(control_frame, text="连接线样式", padding="5")
        link_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 连接线颜色
        ttk.Label(link_frame, text="线条颜色:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.link_color_var = tk.StringVar(value=self.link_color)
        link_color_btn = ttk.Button(
            link_frame, 
            text="选择颜色", 
            command=lambda: self.choose_color(self.link_color_var, "link")
        )
        link_color_btn.grid(row=0, column=1, sticky=tk.W, pady=2)
        
        # 连接线样式
        ttk.Label(link_frame, text="线条样式:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.link_style_var = tk.StringVar(value=self.link_style)
        link_style_combo = ttk.Combobox(
            link_frame, 
            textvariable=self.link_style_var,
            values=["solid", "dashed"],
            state="readonly",
            width=10
        )
        link_style_combo.grid(row=1, column=1, sticky=tk.W, pady=2)
        link_style_combo.bind("<<ComboboxSelected>>", lambda e: self.update_style())
        
        # 连接线宽度
        ttk.Label(link_frame, text="线条宽度:").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.link_width_var = tk.IntVar(value=self.link_width)
        width_scale = ttk.Scale(
            link_frame,
            variable=self.link_width_var,
            from_=1,
            to=5,
            orient=tk.HORIZONTAL,
            length=150,
            command=lambda e: self.update_style()
        )
        width_scale.grid(row=2, column=1, sticky=tk.W, pady=2)
        
        # 贝塞尔曲线偏移量
        ttk.Label(link_frame, text="曲线弯曲度:").grid(row=3, column=0, sticky=tk.W, pady=2)
        self.bezier_offset_var = tk.IntVar(value=self.bezier_offset)
        bezier_scale = ttk.Scale(
            link_frame,
            variable=self.bezier_offset_var,
            from_=20,
            to=100,
            orient=tk.HORIZONTAL,
            length=150,
            command=lambda e: self.update_style()
        )
        bezier_scale.grid(row=3, column=1, sticky=tk.W, pady=2)
        
        # 应用按钮
        apply_btn = ttk.Button(
            control_frame,
            text="应用样式",
            command=self.update_style
        )
        apply_btn.pack(fill=tk.X, pady=10)
        
        # 重置按钮
        reset_btn = ttk.Button(
            control_frame,
            text="重置默认值",
            command=self.reset_defaults
        )
        reset_btn.pack(fill=tk.X)
    
    def create_canvas_frame(self):
        """创建Canvas框架"""
        main_frame = ttk.Frame(self.root)
        main_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 10), pady=10)
        
        # 顶部标题
        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 10))
        
        title_label = ttk.Label(title_frame, text="笔记本树状结构", font=self.header_font)
        title_label.pack(side=tk.LEFT)
        
        # 搜索框
        search_frame = ttk.Frame(main_frame)
        search_frame.pack(fill=tk.X, pady=(0, 10))
        
        search_label = ttk.Label(search_frame, text="搜索:", font=self.default_font)
        search_label.pack(side=tk.LEFT, padx=(0, 5))
        
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side=tk.LEFT, padx=(0, 10))
        
        search_button = ttk.Button(search_frame, text="搜索", command=self.search_notebooks)
        search_button.pack(side=tk.LEFT)
        
        reset_button = ttk.Button(search_frame, text="重置", command=self.reset_search)
        reset_button.pack(side=tk.LEFT, padx=(5, 0))
        
        # 树状图Canvas
        self.canvas_frame = ttk.Frame(main_frame)
        self.canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建滚动条
        h_scrollbar = ttk.Scrollbar(self.canvas_frame, orient=tk.HORIZONTAL)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        
        v_scrollbar = ttk.Scrollbar(self.canvas_frame, orient=tk.VERTICAL)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 创建Canvas
        self.canvas = tk.Canvas(
            self.canvas_frame,
            xscrollcommand=h_scrollbar.set,
            yscrollcommand=v_scrollbar.set,
            bg="white"
        )
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 配置滚动条
        h_scrollbar.config(command=self.canvas.xview)
        v_scrollbar.config(command=self.canvas.yview)
        
        # 绑定鼠标事件
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind("<Button-1>", self._on_canvas_click)
        
        # 状态栏
        status_frame = ttk.Frame(main_frame)
        status_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.status_var = tk.StringVar()
        self.status_var.set(f"总笔记本数: {len(self.notebooks)}")
        status_label = ttk.Label(status_frame, textvariable=self.status_var, font=self.default_font)
        status_label.pack(side=tk.LEFT)
        
        # 节点信息
        self.node_items = {}  # 存储Canvas上的节点项
        self.node_data = {}   # 存储节点ID到数据的映射
    
    def choose_color(self, color_var, color_type):
        """颜色选择对话框"""
        color = colorchooser.askcolor(title="选择颜色")
        if color[1]:  # 如果用户选择了颜色
            color_var.set(color[1])
            if color_type == "node_border":
                self.node_border_color = color[1]
            elif color_type == "node_fill":
                self.node_fill_color = color[1]
            elif color_type == "link":
                self.link_color = color[1]
            self.update_style()
    
    def update_style(self):
        """更新样式设置"""
        # 更新节点样式参数
        self.node_border_color = self.node_border_color_var.get()
        self.node_border_style = self.node_border_style_var.get()
        self.node_fill_color = self.node_fill_color_var.get()
        self.node_opacity = self.node_opacity_var.get()
        
        # 更新连接线样式参数
        self.link_color = self.link_color_var.get()
        self.link_style = self.link_style_var.get()
        self.link_width = self.link_width_var.get()
        self.bezier_offset = self.bezier_offset_var.get()
        
        # 重绘树以应用新样式
        self.initialize_tree()
    
    def reset_defaults(self):
        """重置为默认值"""
        # 重置节点样式参数
        self.node_border_color = "#3b82f6"
        self.node_border_style = "solid"
        self.node_fill_color = "white"
        self.node_hover_color = "#e0f2fe"
        self.node_hover_border_color = "#0369a1"
        self.node_opacity = 1.0
        
        # 重置连接线样式参数
        self.link_color = "#9ca3af"
        self.link_style = "dashed"
        self.link_width = 2
        self.bezier_offset = 50
        
        # 更新UI控件
        self.node_border_color_var.set(self.node_border_color)
        self.node_border_style_var.set(self.node_border_style)
        self.node_fill_color_var.set(self.node_fill_color)
        self.node_opacity_var.set(self.node_opacity)
        self.link_color_var.set(self.link_color)
        self.link_style_var.set(self.link_style)
        self.link_width_var.set(self.link_width)
        self.bezier_offset_var.set(self.bezier_offset)
        
        # 重绘树以应用默认样式
        self.initialize_tree()
    
    def initialize_tree(self):
        """初始化树状图"""
        # 清空Canvas
        self.canvas.delete("all")
        
        # 获取根节点
        root_nodes = [nb for nb in self.notebooks if nb['parent_id'] is None]
        
        if not root_nodes:
            messagebox.showinfo("提示", "没有找到根节点")
            return
        
        # 绘制树
        self.draw_tree(root_nodes)
        
        # 设置Canvas滚动区域
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def draw_tree(self, nodes):
        """绘制树状图"""
        for node in nodes:
            # 绘制节点
            x, y = node['x'], node['y']
            x1, y1 = x - self.node_width / 2, y - self.node_height / 2
            x2, y2 = x + self.node_width / 2, y + self.node_height / 2
            
            # 设置边框样式
            dash = None
            if self.node_border_style == "dashed":
                dash = (4, 2)
            
            # 创建节点矩形
            rect_id = self.canvas.create_rectangle(
                x1, y1, x2, y2,
                fill=self.node_fill_color, 
                outline=self.node_border_color, 
                width=2,
                dash=dash,
                tags=("node", f"node_{node['id']}")
            )
            
            # 创建节点文本
            text_id = self.canvas.create_text(
                x, y - 10,
                text=f"ID: {node['id']}",
                font=self.node_font,
                tags=("node_text", f"node_{node['id']}")
            )
            
            title_id = self.canvas.create_text(
                x, y + 10,
                text=node['title'],
                font=self.node_font,
                tags=("node_text", f"node_{node['id']}")
            )
            
            # 存储节点信息
            self.node_items[node['id']] = {
                'rect': rect_id,
                'text': text_id,
                'title': title_id,
                'x': x,
                'y': y
            }
            self.node_data[rect_id] = node
            self.node_data[text_id] = node
            self.node_data[title_id] = node
            
            # 绑定节点拖动事件
            self.canvas.tag_bind(f"node_{node['id']}", "<Button-1>", lambda event, n=node: self.on_node_drag_start(event, n))
            self.canvas.tag_bind(f"node_{node['id']}", "<B1-Motion>", self.on_node_drag)
            self.canvas.tag_bind(f"node_{node['id']}", "<ButtonRelease-1>", self.on_node_drag_end)
            
            # 绑定鼠标悬停事件
            self.canvas.tag_bind(f"node_{node['id']}", "<Enter>", lambda event, rid=rect_id: self.on_node_enter(rid))
            self.canvas.tag_bind(f"node_{node['id']}", "<Leave>", lambda event, rid=rect_id: self.on_node_leave(rid))
            
            # 绘制子节点的连接线（使用贝塞尔曲线）
            children = [nb for nb in self.notebooks if nb['parent_id'] == node['id']]
            for child in children:
                child_x, child_y = child['x'], child['y']
                
                # 绘制贝塞尔曲线
                self.draw_bezier_curve(
                    x, y + self.node_height / 2,
                    child_x, child_y - self.node_height / 2,
                    node['id'], child['id']
                )
            
            # 递归绘制子节点
            self.draw_tree(children)
    
    def draw_bezier_curve(self, x1, y1, x2, y2, parent_id, child_id):
        """绘制贝塞尔曲线"""
        # 计算控制点
        control1_x = x1 + self.bezier_offset
        control1_y = y1
        control2_x = x2 - self.bezier_offset
        control2_y = y2
        
        # 设置线条样式
        dash = None
        if self.link_style == "dashed":
            dash = (4, 2)
        
        # 创建贝塞尔曲线
        curve_id = self.canvas.create_line(
            x1, y1, control1_x, control1_y, control2_x, control2_y, x2, y2,
            fill=self.link_color, 
            width=self.link_width, 
            smooth=True, 
            splinesteps=36,
            dash=dash,
            tags=("link", f"link_{parent_id}_{child_id}")
        )
        
        return curve_id
    
    def search_notebooks(self):
        """搜索笔记本"""
        search_text = self.search_var.get().strip().lower()
        
        if not search_text:
            messagebox.showinfo("提示", "请输入搜索内容")
            return
        
        # 查找匹配的笔记本
        matched_notebooks = []
        for nb in self.notebooks:
            if search_text in str(nb['id']).lower() or search_text in nb['title'].lower():
                matched_notebooks.append(nb)
        
        if not matched_notebooks:
            messagebox.showinfo("提示", "未找到匹配的笔记本")
            self.reset_search()
            return
        
        # 高亮显示匹配的节点
        self.highlight_matched_nodes(matched_notebooks)
    
    def highlight_matched_nodes(self, matched_notebooks):
        """高亮显示匹配的节点"""
        # 重置所有节点样式
        for node_id in self.node_items:
            self.canvas.itemconfig(self.node_items[node_id]['rect'], fill=self.node_fill_color, outline=self.node_border_color)
        
        # 高亮匹配的节点
        for nb in matched_notebooks:
            if nb['id'] in self.node_items:
                self.canvas.itemconfig(self.node_items[nb['id']]['rect'], fill="#e0f2fe", outline="#0369a1")
        
        # 确保第一个匹配的节点可见
        if matched_notebooks:
            first_node = matched_notebooks[0]
            if first_node['id'] in self.node_items:
                x, y = first_node['x'], first_node['y']
                self.canvas.xview_moveto((x - self.canvas.winfo_width() / 2) / self.canvas.bbox("all")[2])
                self.canvas.yview_moveto((y - self.canvas.winfo_height() / 2) / self.canvas.bbox("all")[3])
    
    def reset_search(self):
        """重置搜索"""
        self.search_var.set("")
        
        # 重置所有节点样式
        for node_id in self.node_items:
            self.canvas.itemconfig(self.node_items[node_id]['rect'], fill=self.node_fill_color, outline=self.node_border_color)
    
    def on_node_enter(self, rect_id):
        """鼠标进入节点事件处理"""
        self.canvas.itemconfig(rect_id, outline=self.node_hover_border_color, width=3)
    
    def on_node_leave(self, rect_id):
        """鼠标离开节点事件处理"""
        self.canvas.itemconfig(rect_id, outline=self.node_border_color, width=2)
    
    def on_node_drag_start(self, event, node):
        """开始拖动节点"""
        # 记录拖动的节点
        self.dragging_node = node
        
        # 记录拖动起始位置和偏移量
        self.drag_start_x = event.x
        self.drag_start_y = event.y
        
        # 计算鼠标在节点内的偏移量
        self.drag_offset_x = event.x - node['x']
        self.drag_offset_y = event.y - node['y']
        
        # 高亮显示正在拖动的节点
        self.canvas.itemconfig(self.node_items[node['id']]['rect'], fill=self.node_hover_color, outline=self.node_hover_border_color)
        
        # 阻止事件传播到Canvas
        event.stopPropagation()
    
    def on_node_drag(self, event):
        """拖动节点过程中"""
        if self.dragging_node:
            # 清除之前的临时连接线
            for line in self.drag_temp_lines:
                self.canvas.delete(line)
            self.drag_temp_lines = []
            
            # 计算新位置
            new_x = event.x - self.drag_offset_x
            new_y = event.y - self.drag_offset_y
            
            # 更新节点位置
            self.dragging_node['x'] = new_x
            self.dragging_node['y'] = new_y
            
            # 获取节点的Canvas项
            node_item = self.node_items[self.dragging_node['id']]
            
            # 移动节点矩形和文本
            dx = new_x - node_item['x']
            dy = new_y - node_item['y']
            
            self.canvas.move(node_item['rect'], dx, dy)
            self.canvas.move(node_item['text'], dx, dy)
            self.canvas.move(node_item['title'], dx, dy)
            
            # 更新存储的位置
            node_item['x'] = new_x
            node_item['y'] = new_y
            
            # 绘制与子节点的临时连接线（贝塞尔曲线）
            children = [nb for nb in self.notebooks if nb['parent_id'] == self.dragging_node['id']]
            for child in children:
                child_x, child_y = child['x'], child['y']
                
                # 绘制临时贝塞尔曲线
                line_id = self.draw_bezier_curve(
                    new_x, new_y + self.node_height / 2,
                    child_x, child_y - self.node_height / 2,
                    self.dragging_node['id'], child['id']
                )
                self.canvas.itemconfig(line_id, dash=(4, 2))
                self.drag_temp_lines.append(line_id)
            
            # 绘制与父节点的临时连接线（贝塞尔曲线）
            parent_id = self.dragging_node['parent_id']
            if parent_id is not None:
                parent = next((nb for nb in self.notebooks if nb['id'] == parent_id), None)
                if parent:
                    parent_x, parent_y = parent['x'], parent['y']
                    
                    # 绘制临时贝塞尔曲线
                    line_id = self.draw_bezier_curve(
                        parent_x, parent_y + self.node_height / 2,
                        new_x, new_y - self.node_height / 2,
                        parent_id, self.dragging_node['id']
                    )
                    self.canvas.itemconfig(line_id, dash=(4, 2))
                    self.drag_temp_lines.append(line_id)
    
    def on_node_drag_end(self, event):
        """结束拖动节点"""
        if self.dragging_node:
            # 清除临时连接线
            for line in self.drag_temp_lines:
                self.canvas.delete(line)
            self.drag_temp_lines = []
            
            # 重置节点样式
            self.canvas.itemconfig(self.node_items[self.dragging_node['id']]['rect'], fill=self.node_fill_color, outline=self.node_border_color)
            
            # 重绘树以更新连接线
            self.initialize_tree()
            
            # 重置拖动状态
            self.dragging_node = None
    
    def _on_mousewheel(self, event):
        """鼠标滚轮事件处理"""
        if event.state & 0x1:  # Shift键被按下
            self.canvas.xview_scroll(-1 * (event.delta // 120), "units")
        else:
            self.canvas.yview_scroll(-1 * (event.delta // 120), "units")
    
    def _on_canvas_click(self, event):
        """Canvas点击事件处理"""
        # 如果没有拖动节点，则处理Canvas点击
        if not self.dragging_node:
            # 获取点击位置的项
            item = self.canvas.find_closest(event.x, event.y)[0]
            
            # 如果点击的是背景，则不做任何处理
            if item == 1:  # 通常Canvas的背景项ID为1
                return

if __name__ == "__main__":
    root = tk.Tk()
    app = NotebookTreeViewer(root)
    root.mainloop()