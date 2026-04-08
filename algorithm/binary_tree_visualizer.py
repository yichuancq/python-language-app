import tkinter as tk
from tkinter import messagebox, simpledialog
import math

class TreeNode:
    def __init__(self, value=0, left=None, right=None):
        self.value = value
        self.left = left
        self.right = right

class BinaryTreeVisualizer:
    def __init__(self, root=None):
        self.root = root
        self.node_radius = 20
        self.level_spacing = 100
        self.node_spacing = 50
        
        # 创建主窗口
        self.root_window = tk.Tk()
        self.root_window.title("二叉树可视化工具")
        self.root_window.geometry("800x600")
        
        # 创建顶部控制面板
        self.control_frame = tk.Frame(self.root_window)
        self.control_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # 添加节点按钮
        self.add_button = tk.Button(self.control_frame, text="添加节点", command=self.add_node)
        self.add_button.pack(side=tk.LEFT, padx=5)
        
        # 删除节点按钮
        self.delete_button = tk.Button(self.control_frame, text="删除节点", command=self.delete_node)
        self.delete_button.pack(side=tk.LEFT, padx=5)
        
        # 清空树按钮
        self.clear_button = tk.Button(self.control_frame, text="清空树", command=self.clear_tree)
        self.clear_button.pack(side=tk.LEFT, padx=5)
        
        # 查找节点按钮
        self.search_button = tk.Button(self.control_frame, text="查找节点", command=self.search_node)
        self.search_button.pack(side=tk.LEFT, padx=5)
        
        # 创建画布
        self.canvas_frame = tk.Frame(self.root_window)
        self.canvas_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.canvas = tk.Canvas(self.canvas_frame, bg="white")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # 添加滚动条
        self.scrollbar = tk.Scrollbar(self.canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        self.scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        self.canvas.configure(xscrollcommand=self.scrollbar.set)
        
        # 绑定画布事件
        self.canvas.bind("<Configure>", self.on_canvas_configure)
        
        # 用于拖动画布的变量
        self.dragging = False
        self.last_x = 0
        self.canvas.bind("<ButtonPress-1>", self.on_mouse_press)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_release)
        
        # 用于缩放画布的变量
        self.zoom_factor = 1.0
        self.canvas.bind("<MouseWheel>", self.on_mouse_wheel)  # Windows
        self.canvas.bind("<Button-4>", self.on_mouse_wheel)    # Linux
        self.canvas.bind("<Button-5>", self.on_mouse_wheel)    # Linux
        
        # 初始绘制
        self.draw_tree()
    
    def on_canvas_configure(self, event):
        # 当画布大小改变时，重绘树
        self.draw_tree()
    
    def on_mouse_press(self, event):
        # 鼠标按下事件，开始拖动
        self.dragging = True
        self.last_x = event.x
    
    def on_mouse_drag(self, event):
        # 鼠标拖动事件，移动画布
        if self.dragging:
            delta_x = event.x - self.last_x
            self.canvas.xview_scroll(-delta_x, "units")
            self.last_x = event.x
    
    def on_mouse_release(self, event):
        # 鼠标释放事件，结束拖动
        self.dragging = False
    
    def on_mouse_wheel(self, event):
        # 鼠标滚轮事件，缩放画布
        if event.num == 5 or event.delta < 0:  # 向下滚动，缩小
            self.zoom_factor *= 0.9
        else:  # 向上滚动，放大
            self.zoom_factor *= 1.1
        
        # 限制缩放范围
        self.zoom_factor = max(0.5, min(self.zoom_factor, 2.0))
        
        # 重绘树
        self.draw_tree()
    
    def add_node(self):
        # 添加节点对话框
        value = simpledialog.askinteger("添加节点", "请输入节点值:", parent=self.root_window)
        if value is not None:
            parent_value = simpledialog.askinteger("添加节点", "请输入父节点值(根节点为None):", parent=self.root_window)
            if parent_value is None:
                if self.root is None:
                    self.root = TreeNode(value)
                else:
                    messagebox.showerror("错误", "根节点已存在!")
            else:
                parent_node = self.find_node(self.root, parent_value)
                if parent_node is None:
                    messagebox.showerror("错误", f"找不到值为{parent_value}的父节点!")
                    return
                
                position = simpledialog.askstring("添加节点", "请输入位置(left/right):", parent=self.root_window)
                if position.lower() == "left":
                    if parent_node.left is not None:
                        messagebox.showerror("错误", f"节点{parent_value}的左子节点已存在!")
                        return
                    parent_node.left = TreeNode(value)
                elif position.lower() == "right":
                    if parent_node.right is not None:
                        messagebox.showerror("错误", f"节点{parent_value}的右子节点已存在!")
                        return
                    parent_node.right = TreeNode(value)
                else:
                    messagebox.showerror("错误", "位置输入错误!")
                    return
            
            # 重绘树
            self.draw_tree()
    
    def delete_node(self):
        # 删除节点对话框
        value = simpledialog.askinteger("删除节点", "请输入要删除的节点值:", parent=self.root_window)
        if value is not None:
            if self.root is None:
                messagebox.showerror("错误", "树为空!")
                return
            
            if self.root.value == value:
                self.root = None
            else:
                parent = self.find_parent(self.root, value)
                if parent is None:
                    messagebox.showerror("错误", f"找不到值为{value}的节点!")
                    return
                
                if parent.left and parent.left.value == value:
                    parent.left = None
                elif parent.right and parent.right.value == value:
                    parent.right = None
            
            # 重绘树
            self.draw_tree()
    
    def clear_tree(self):
        # 清空树
        if messagebox.askyesno("确认", "确定要清空整棵树吗?"):
            self.root = None
            self.draw_tree()
    
    def search_node(self):
        # 查找节点对话框
        value = simpledialog.askinteger("查找节点", "请输入要查找的节点值:", parent=self.root_window)
        if value is not None:
            node = self.find_node(self.root, value)
            if node is None:
                messagebox.showinfo("查找结果", f"找不到值为{value}的节点!")
            else:
                messagebox.showinfo("查找结果", f"找到节点{value}!")
    
    def find_node(self, current_node, value):
        # 递归查找节点
        if current_node is None:
            return None
        if current_node.value == value:
            return current_node
        left_result = self.find_node(current_node.left, value)
        if left_result:
            return left_result
        return self.find_node(current_node.right, value)
    
    def find_parent(self, current_node, value):
        # 递归查找父节点
        if current_node is None:
            return None
        
        if (current_node.left and current_node.left.value == value) or \
           (current_node.right and current_node.right.value == value):
            return current_node
        
        left_result = self.find_parent(current_node.left, value)
        if left_result:
            return left_result
        
        return self.find_parent(current_node.right, value)
    
    def calculate_tree_dimensions(self, node, level=0):
        # 计算树的宽度和高度
        if node is None:
            return 0, 0
        
        left_width, left_height = self.calculate_tree_dimensions(node.left, level + 1)
        right_width, right_height = self.calculate_tree_dimensions(node.right, level + 1)
        
        total_width = max(left_width, right_width) * 2 + 1
        max_height = max(left_height, right_height) + 1
        
        return total_width, max_height
    
    def draw_tree(self):
        # 清空画布
        self.canvas.delete("all")
        
        if self.root is None:
            self.canvas.create_text(400, 300, text="树为空", font=("Arial", 16))
            return
        
        # 计算树的尺寸
        tree_width, tree_height = self.calculate_tree_dimensions(self.root)
        
        # 计算根节点的位置
        start_x = self.canvas.winfo_width() / 2
        start_y = 50
        
        # 递归绘制树
        self._draw_tree_recursive(self.root, start_x, start_y, tree_width / 2, 1, tree_height)
    
    def _draw_tree_recursive(self, node, x, y, horizontal_scale, current_level, max_level):
        if node is None:
            return
        
        # 计算子节点的位置
        next_level = current_level + 1
        vertical_spacing = self.level_spacing / self.zoom_factor
        horizontal_spacing = (horizontal_scale / 2) * (self.node_spacing / self.zoom_factor)
        
        # 绘制到子节点的连接线
        if node.left is not None:
            left_x = x - horizontal_spacing
            left_y = y + vertical_spacing
            self.canvas.create_line(x, y + self.node_radius, left_x, left_y - self.node_radius, fill="gray", width=2)
            self._draw_tree_recursive(node.left, left_x, left_y, horizontal_scale / 2, next_level, max_level)
        
        if node.right is not None:
            right_x = x + horizontal_spacing
            right_y = y + vertical_spacing
            self.canvas.create_line(x, y + self.node_radius, right_x, right_y - self.node_radius, fill="gray", width=2)
            self._draw_tree_recursive(node.right, right_x, right_y, horizontal_scale / 2, next_level, max_level)
        
        # 绘制当前节点
        self.canvas.create_oval(
            x - self.node_radius, y - self.node_radius,
            x + self.node_radius, y + self.node_radius,
            fill="lightblue", outline="black", width=2
        )
        self.canvas.create_text(x, y, text=str(node.value), font=("Arial", 12, "bold"))
    
    def run(self):
        # 运行主循环
        self.root_window.mainloop()

if __name__ == "__main__":
    # 创建并运行可视化工具
    visualizer = BinaryTreeVisualizer()
    visualizer.run()    