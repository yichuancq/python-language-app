import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import math
import random
from typing import List, Dict, Tuple, Optional, Union

class Node:
    """表示图中的节点"""
    def __init__(self, id: str, value: str, x: float = 0, y: float = 0):
        self.id = id
        self.value = value
        self.x = x
        self.y = y
        self.children: List[Node] = []
        self.parent = None
        self.radius = 20
        self.color = "#34D399"  # 绿色节点
        self.highlight_color = "#10B981"
        self.is_highlighted = False
        
    def add_child(self, child: 'Node'):
        self.children.append(child)
        child.parent = self
        
    def get_bounding_box(self) -> Tuple[float, float, float, float]:
        return (self.x - self.radius, self.y - self.radius,
                self.x + self.radius, self.y + self.radius)
    
    def is_point_inside(self, x: float, y: float) -> bool:
        return math.sqrt((x - self.x)**2 + (y - self.y)**2) <= self.radius
    
    def draw(self, canvas: tk.Canvas):
        color = self.highlight_color if self.is_highlighted else self.color
        canvas.create_oval(
            self.x - self.radius, self.y - self.radius,
            self.x + self.radius, self.y + self.radius,
            fill=color, outline="#1F2937", width=1.5
        )
        canvas.create_text(self.x, self.y, text=self.value, fill="#1F2937", font=("Segoe UI", 9, "bold"))


class GraphVisualizer:
    """图可视化器，负责绘制和管理节点与连接"""
    def __init__(self, canvas: tk.Canvas, width: int, height: int):
        self.canvas = canvas
        self.width = width
        self.height = height
        self.nodes: Dict[str, Node] = {}
        self.selected_node: Optional[Node] = None
        self.dragging_node: Optional[Node] = None
        self.drag_offset_x = 0
        self.drag_offset_y = 0
        self.pan_x = 0
        self.pan_y = 0
        self.zoom = 1.0
        self.connecting_node: Optional[Node] = None
        self.grid_spacing = 20
        
        # 绑定事件
        self.canvas.bind("<Button-1>", self.on_mouse_click)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_release)
        self.canvas.bind("<Button-2>", self.on_middle_click)  # 中键点击
        self.canvas.bind("<B2-Motion>", self.on_middle_drag)  # 中键拖动(平移)
        self.canvas.bind("<MouseWheel>", self.on_mouse_wheel)  # 鼠标滚轮(缩放)
        self.canvas.bind("<Button-3>", self.on_right_click)    # 右键点击(菜单)
        
        # 右键菜单
        self.context_menu = tk.Menu(self.canvas, tearoff=0)
        self.context_menu.add_command(label="添加节点", command=self.add_node_menu)
        self.context_menu.add_command(label="添加子节点", command=self.add_child_node_menu)
        self.context_menu.add_command(label="删除节点", command=self.delete_node_menu)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="开始连接", command=self.start_connection_menu)
        self.context_menu.add_command(label="取消连接", command=self.cancel_connection_menu)
    
    def add_node(self, id: str, value: str, x: float, y: float) -> Node:
        if id in self.nodes:
            raise ValueError(f"节点ID '{id}' 已存在")
        node = Node(id, value, x, y)
        self.nodes[id] = node
        self.update()
        return node
    
    def delete_node(self, node: Node):
        # 从父节点的子节点列表中移除
        if node.parent:
            node.parent.children.remove(node)
        
        # 移除所有子节点
        for child in list(node.children):
            self.delete_node(child)
        
        # 从节点字典中移除
        if node.id in self.nodes:
            del self.nodes[node.id]
        
        # 清除选中状态
        if self.selected_node == node:
            self.selected_node = None
        if self.connecting_node == node:
            self.connecting_node = None
            
        self.update()
    
    def add_connection(self, parent_id: str, child_id: str):
        if parent_id not in self.nodes or child_id not in self.nodes:
            raise ValueError("父节点或子节点ID不存在")
        
        parent = self.nodes[parent_id]
        child = self.nodes[child_id]
        
        # 检查是否已存在连接
        if child in parent.children:
            return
        
        # 防止循环连接
        if self._is_ancestor(child, parent):
            raise ValueError("不能创建循环连接")
        
        parent.add_child(child)
        self.update()
    
    def _is_ancestor(self, node: Node, potential_ancestor: Node) -> bool:
        """检查node是否是potential_ancestor的祖先节点"""
        current = node.parent
        while current:
            if current == potential_ancestor:
                return True
            current = current.parent
        return False
    
    def layout_tree(self, root: Node, x: float, y: float, level: int = 0):
        """简单的树状布局算法"""
        spacing_x = 150
        spacing_y = 120
        
        root.x = x
        root.y = y
        
        # 布局子节点
        children_count = len(root.children)
        if children_count == 0:
            return
        
        # 计算子节点的总宽度
        total_width = (children_count - 1) * spacing_x
        
        # 递归布局子节点
        start_x = x - total_width / 2
        for i, child in enumerate(root.children):
            child_x = start_x + i * spacing_x
            child_y = y + spacing_y
            self.layout_tree(child, child_x, child_y, level + 1)
    
    def update(self):
        """更新画布，重绘所有元素"""
        self.canvas.delete("all")
        
        # 绘制网格
        self._draw_grid()
        
        # 绘制所有连接线
        for node in self.nodes.values():
            for child in node.children:
                self._draw_connection(node, child)
        
        # 绘制所有节点
        for node in self.nodes.values():
            node.draw(self.canvas)
        
        # 如果正在连接，绘制临时连接线
        if self.connecting_node and self.dragging_node != self.connecting_node:
            mouse_x, mouse_y = self.canvas.canvasx(self.last_mouse_x), self.canvas.canvasy(self.last_mouse_y)
            self._draw_connection(self.connecting_node, None, end_x=mouse_x, end_y=mouse_y, dash=(4, 2))
    
    def _draw_grid(self):
        """绘制背景网格"""
        # 计算可见区域
        x_min = self.pan_x
        y_min = self.pan_y
        x_max = self.pan_x + self.width / self.zoom
        y_max = self.pan_y + self.height / self.zoom
        
        # 绘制网格线
        for x in range(int(x_min // self.grid_spacing) * self.grid_spacing, int(x_max), self.grid_spacing):
            self.canvas.create_line(x, y_min, x, y_max, fill="#F3F4F6", width=1)
            
        for y in range(int(y_min // self.grid_spacing) * self.grid_spacing, int(y_max), self.grid_spacing):
            self.canvas.create_line(x_min, y, x_max, y, fill="#F3F4F6", width=1)
    
    def _draw_connection(self, start_node: Node, end_node: Optional[Node] = None, 
                         end_x: Optional[float] = None, end_y: Optional[float] = None, 
                         dash: Optional[Tuple[int, int]] = None):
        """绘制从start_node到end_node的连接线，或到指定坐标的临时连接线"""
        start_x, start_y = start_node.x, start_node.y
        
        if end_node:
            end_x, end_y = end_node.x, end_node.y
        
        # 计算控制点位置，创建贝塞尔曲线
        control_offset = 40
        control1_x = start_x + control_offset
        control1_y = start_y
        control2_x = end_x - control_offset
        control2_y = end_y
        
        # 连接线颜色为灰色
        self.canvas.create_line(
            start_x, start_y, control1_x, control1_y, control2_x, control2_y, end_x, end_y,
            fill="#9CA3AF", width=1.5, smooth=True, dash=dash
        )
        
        # 绘制箭头
        self._draw_arrowhead(end_x, end_y, control2_x, control2_y)
    
    def _draw_arrowhead(self, x: float, y: float, from_x: float, from_y: float):
        """在指定位置绘制箭头"""
        arrow_size = 8
        angle = math.atan2(y - from_y, x - from_x)
        arrow1_x = x - arrow_size * math.cos(angle - math.pi/6)
        arrow1_y = y - arrow_size * math.sin(angle - math.pi/6)
        arrow2_x = x - arrow_size * math.cos(angle + math.pi/6)
        arrow2_y = y - arrow_size * math.sin(angle + math.pi/6)
        
        self.canvas.create_line(x, y, arrow1_x, arrow1_y, fill="#9CA3AF", width=1.5)
        self.canvas.create_line(x, y, arrow2_x, arrow2_y, fill="#9CA3AF", width=1.5)
    
    def on_mouse_click(self, event: tk.Event):
        """处理鼠标点击事件"""
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        
        self.last_mouse_x = event.x
        self.last_mouse_y = event.y
        
        # 检查是否点击了节点
        clicked_node = None
        for node in self.nodes.values():
            if node.is_point_inside(x, y):
                clicked_node = node
                break
        
        # 处理节点点击
        if clicked_node:
            self.selected_node = clicked_node
            
            # 如果正在连接，完成连接
            if self.connecting_node and self.connecting_node != clicked_node:
                try:
                    self.add_connection(self.connecting_node.id, clicked_node.id)
                    self.connecting_node = None
                except ValueError as e:
                    messagebox.showerror("错误", str(e))
            else:
                # 开始拖动节点
                self.dragging_node = clicked_node
                self.drag_offset_x = x - clicked_node.x
                self.drag_offset_y = y - clicked_node.y
        else:
            # 点击空白区域，取消选择和连接
            self.selected_node = None
            self.connecting_node = None
        
        self.update()
    
    def on_mouse_drag(self, event: tk.Event):
        """处理鼠标拖动事件"""
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        
        dx = event.x - self.last_mouse_x
        dy = event.y - self.last_mouse_y
        
        self.last_mouse_x = event.x
        self.last_mouse_y = event.y
        
        # 拖动节点
        if self.dragging_node:
            self.dragging_node.x = x - self.drag_offset_x
            self.dragging_node.y = y - self.drag_offset_y
            self.update()
    
    def on_mouse_release(self, event: tk.Event):
        """处理鼠标释放事件"""
        self.dragging_node = None
    
    def on_middle_click(self, event: tk.Event):
        """处理中键点击事件"""
        self.panning = True
        self.last_pan_x = event.x
        self.last_pan_y = event.y
    
    def on_middle_drag(self, event: tk.Event):
        """处理中键拖动事件(平移)"""
        dx = event.x - self.last_pan_x
        dy = event.y - self.last_pan_y
        
        self.pan_x += dx / self.zoom
        self.pan_y += dy / self.zoom
        
        self.last_pan_x = event.x
        self.last_pan_y = event.y
        
        self.update()
    
    def on_mouse_wheel(self, event: tk.Event):
        """处理鼠标滚轮事件(缩放)"""
        # Windows使用event.delta，Linux使用event.num
        delta = event.delta if hasattr(event, 'delta') else (120 if event.num == 4 else -120)
        
        # 获取鼠标在画布上的位置
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        
        # 缩放前的鼠标相对于画布原点的位置
        old_x = (x - self.pan_x) / self.zoom
        old_y = (y - self.pan_y) / self.zoom
        
        # 缩放
        if delta > 0:
            self.zoom *= 1.1
        else:
            self.zoom /= 1.1
        
        # 确保缩放比例在合理范围内
        self.zoom = max(0.5, min(5.0, self.zoom))
        
        # 调整平移量，使鼠标指向的点保持不变
        self.pan_x = x - old_x * self.zoom
        self.pan_y = y - old_y * self.zoom
        
        self.update()
    
    def on_right_click(self, event: tk.Event):
        """处理右键点击事件"""
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        
        # 检查是否右键点击了节点
        clicked_node = None
        for node in self.nodes.values():
            if node.is_point_inside(x, y):
                clicked_node = node
                break
        
        # 如果点击了节点，设置为选中状态并显示菜单
        if clicked_node:
            self.selected_node = clicked_node
            self.context_menu.post(event.x_root, event.y_root)
    
    def add_node_menu(self):
        """添加节点菜单项处理"""
        if not self.selected_node:
            messagebox.showinfo("提示", "请先选择一个节点作为参考位置")
            return
        
        # 获取用户输入的节点ID和值
        node_id = simpledialog.askstring("添加节点", "输入节点ID:")
        if not node_id:
            return
            
        node_value = simpledialog.askstring("添加节点", "输入节点值:", initialvalue=node_id)
        if node_value is None:
            return
        
        # 计算新节点的位置(在选中节点的右侧)
        x = self.selected_node.x + 150
        y = self.selected_node.y
        
        try:
            self.add_node(node_id, node_value, x, y)
        except ValueError as e:
            messagebox.showerror("错误", str(e))
    
    def add_child_node_menu(self):
        """添加子节点菜单项处理"""
        if not self.selected_node:
            messagebox.showinfo("提示", "请先选择一个父节点")
            return
        
        # 获取用户输入的节点ID和值
        node_id = simpledialog.askstring("添加子节点", "输入子节点ID:")
        if not node_id:
            return
            
        node_value = simpledialog.askstring("添加子节点", "输入子节点值:", initialvalue=node_id)
        if node_value is None:
            return
        
        # 计算新节点的位置(在父节点下方)
        x = self.selected_node.x
        y = self.selected_node.y + 120
        
        try:
            new_node = self.add_node(node_id, node_value, x, y)
            self.add_connection(self.selected_node.id, new_node.id)
        except ValueError as e:
            messagebox.showerror("错误", str(e))
    
    def delete_node_menu(self):
        """删除节点菜单项处理"""
        if not self.selected_node:
            messagebox.showinfo("提示", "请先选择要删除的节点")
            return
        
        if messagebox.askyesno("确认删除", f"确定要删除节点 '{self.selected_node.id}' 及其所有子节点吗?"):
            self.delete_node(self.selected_node)
    
    def start_connection_menu(self):
        """开始连接菜单项处理"""
        if not self.selected_node:
            messagebox.showinfo("提示", "请先选择一个起始节点")
            return
        
        self.connecting_node = self.selected_node
        self.update()
    
    def cancel_connection_menu(self):
        """取消连接菜单项处理"""
        self.connecting_node = None
        self.update()


class App:
    """主应用类"""
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("数据结构可视化工具")
        self.root.geometry("1000x600")
        
        # 设置主题
        self.root.tk_setPalette(background="#F9FAFB", foreground="#1F2937")
        
        # 创建主框架
        self.main_frame = ttk.Frame(root)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建顶部工具栏
        self.create_toolbar()
        
        # 创建画布
        self.canvas_frame = ttk.Frame(self.main_frame)
        self.canvas_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.canvas = tk.Canvas(self.canvas_frame, bg="#FFFFFF", highlightthickness=1, highlightbackground="#E5E7EB")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # 创建滚动条
        self.h_scrollbar = ttk.Scrollbar(self.canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        self.v_scrollbar = ttk.Scrollbar(self.canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=self.h_scrollbar.set, yscrollcommand=self.v_scrollbar.set)
        
        self.h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        self.v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 创建图可视化器
        self.graph = GraphVisualizer(self.canvas, 1000, 600)
        
        # 初始化示例数据
        self.create_example_data()
    
    def create_toolbar(self):
        """创建顶部工具栏"""
        self.toolbar = ttk.Frame(self.main_frame, padding="5")
        self.toolbar.pack(fill=tk.X)
        
        # 添加节点按钮
        ttk.Button(self.toolbar, text="添加节点", command=self.add_node).pack(side=tk.LEFT, padx=2)
        
        # 添加子节点按钮
        ttk.Button(self.toolbar, text="添加子节点", command=self.add_child_node).pack(side=tk.LEFT, padx=2)
        
        # 删除节点按钮
        ttk.Button(self.toolbar, text="删除节点", command=self.delete_node).pack(side=tk.LEFT, padx=2)
        
        # 开始连接按钮
        ttk.Button(self.toolbar, text="开始连接", command=self.start_connection).pack(side=tk.LEFT, padx=2)
        
        # 取消连接按钮
        ttk.Button(self.toolbar, text="取消连接", command=self.cancel_connection).pack(side=tk.LEFT, padx=2)
        
        # 布局按钮
        ttk.Button(self.toolbar, text="树状布局", command=self.layout_tree).pack(side=tk.LEFT, padx=2)
        
        # 添加分隔符
        ttk.Separator(self.toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, padx=5, fill=tk.Y)
        
        # 示例数据按钮
        ttk.Button(self.toolbar, text="加载示例数据", command=self.create_example_data).pack(side=tk.LEFT, padx=2)
        
        # 清空按钮
        ttk.Button(self.toolbar, text="清空画布", command=self.clear_canvas).pack(side=tk.LEFT, padx=2)
    
    def add_node(self):
        """添加节点"""
        if not self.graph.nodes:
            # 如果没有节点，创建根节点
            node_id = simpledialog.askstring("添加根节点", "输入根节点ID:", initialvalue="root")
            if not node_id:
                return
                
            node_value = simpledialog.askstring("添加根节点", "输入根节点值:", initialvalue=node_id)
            if node_value is None:
                return
                
            self.graph.add_node(node_id, node_value, 500, 100)
        else:
            self.graph.add_node_menu()
    
    def add_child_node(self):
        """添加子节点"""
        self.graph.add_child_node_menu()
    
    def delete_node(self):
        """删除节点"""
        self.graph.delete_node_menu()
    
    def start_connection(self):
        """开始连接"""
        self.graph.start_connection_menu()
    
    def cancel_connection(self):
        """取消连接"""
        self.graph.cancel_connection_menu()
    
    def layout_tree(self):
        """应用树状布局"""
        if not self.graph.nodes:
            messagebox.showinfo("提示", "画布为空，没有节点可布局")
            return
        
        # 尝试找到根节点(没有父节点的节点)
        root_nodes = [node for node in self.graph.nodes.values() if node.parent is None]
        
        if not root_nodes:
            messagebox.showinfo("提示", "无法找到根节点")
            return
        
        # 对每个根节点应用树状布局
        x_offset = 0
        max_width = 0
        
        for root in root_nodes:
            # 计算子树的节点数
            node_count = self._count_nodes(root)
            # 估计子树的宽度
            estimated_width = node_count * 80
            
            self.graph.layout_tree(root, 500 + x_offset, 100)
            
            # 更新偏移量
            x_offset += estimated_width
            if estimated_width > max_width:
                max_width = estimated_width
        
        self.graph.update()
    
    def _count_nodes(self, node: Node) -> int:
        """递归计算节点及其所有子节点的数量"""
        count = 1
        for child in node.children:
            count += self._count_nodes(child)
        return count
    
    def create_example_data(self):
        """创建示例数据"""
        self.clear_canvas()
        
        # 创建一个树结构示例
        root = self.graph.add_node("root", "项目", 500, 100)
        
        # 第一级子节点
        node1 = self.graph.add_node("node1", "功能A", 350, 220)
        node2 = self.graph.add_node("node2", "功能B", 500, 220)
        node3 = self.graph.add_node("node3", "功能C", 650, 220)
        
        # 第二级子节点
        node1_1 = self.graph.add_node("node1_1", "子功能A1", 300, 340)
        node1_2 = self.graph.add_node("node1_2", "子功能A2", 400, 340)
        
        node2_1 = self.graph.add_node("node2_1", "子功能B1", 450, 340)
        node2_2 = self.graph.add_node("node2_2", "子功能B2", 550, 340)
        
        node3_1 = self.graph.add_node("node3_1", "子功能C1", 600, 340)
        node3_2 = self.graph.add_node("node3_2", "子功能C2", 700, 340)
        
        # 第三级子节点
        node1_1_1 = self.graph.add_node("node1_1_1", "实现细节", 300, 460)
        
        # 添加连接
        self.graph.add_connection("root", "node1")
        self.graph.add_connection("root", "node2")
        self.graph.add_connection("root", "node3")
        
        self.graph.add_connection("node1", "node1_1")
        self.graph.add_connection("node1", "node1_2")
        
        self.graph.add_connection("node2", "node2_1")
        self.graph.add_connection("node2", "node2_2")
        
        self.graph.add_connection("node3", "node3_1")
        self.graph.add_connection("node3", "node3_2")
        
        self.graph.add_connection("node1_1", "node1_1_1")
    
    def clear_canvas(self):
        """清空画布"""
        if messagebox.askyesno("确认清空", "确定要清空画布吗?"):
            self.graph.nodes = {}
            self.graph.selected_node = None
            self.graph.connecting_node = None
            self.graph.update()


if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()    