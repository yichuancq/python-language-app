# ```python
import tkinter as tk
from tkinter import messagebox, simpledialog
import math

class Department:
    def __init__(self, id, name, parent=None):
        self.id = id
        self.name = name
        self.parent = parent
        self.children = []  # 子部门列表
        
    def __str__(self):
        return f"{self.id}: {self.name}"

class DepartmentTreeVisualizer:
    def __init__(self, root=None):
        self.root = root
        self.node_radius = 30
        self.level_spacing = 120
        self.node_spacing = 60
        
        # 创建主窗口
        self.root_window = tk.Tk()
        self.root_window.title("部门树可视化工具")
        self.root_window.geometry("1000x700")
        
        # 创建顶部控制面板
        self.control_frame = tk.Frame(self.root_window)
        self.control_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # 添加部门按钮
        self.add_button = tk.Button(self.control_frame, text="添加部门", command=self.add_department)
        self.add_button.pack(side=tk.LEFT, padx=5)
        
        # 删除部门按钮
        self.delete_button = tk.Button(self.control_frame, text="删除部门", command=self.delete_department)
        self.delete_button.pack(side=tk.LEFT, padx=5)
        
        # 清空树按钮
        self.clear_button = tk.Button(self.control_frame, text="清空组织", command=self.clear_tree)
        self.clear_button.pack(side=tk.LEFT, padx=5)
        
        # 查找部门按钮
        self.search_button = tk.Button(self.control_frame, text="查找部门", command=self.search_department)
        self.search_button.pack(side=tk.LEFT, padx=5)
        
        # 模拟数据按钮
        self.demo_button = tk.Button(self.control_frame, text="加载模拟数据", command=self.load_demo_data)
        self.demo_button.pack(side=tk.LEFT, padx=5)
        
        # 创建画布
        self.canvas_frame = tk.Frame(self.root_window)
        self.canvas_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.canvas = tk.Canvas(self.canvas_frame, bg="white")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # 添加滚动条
        self.h_scrollbar = tk.Scrollbar(self.canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        self.h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.v_scrollbar = tk.Scrollbar(self.canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        self.v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.canvas.configure(xscrollcommand=self.h_scrollbar.set, yscrollcommand=self.v_scrollbar.set)
        
        # 绑定画布事件
        self.canvas.bind("<Configure>", self.on_canvas_configure)
        
        # 用于拖动画布的变量
        self.dragging = False
        self.last_x = 0
        self.last_y = 0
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
        self.last_y = event.y
    
    def on_mouse_drag(self, event):
        # 鼠标拖动事件，移动画布
        if self.dragging:
            delta_x = event.x - self.last_x
            delta_y = event.y - self.last_y
            self.canvas.xview_scroll(-delta_x, "units")
            self.canvas.yview_scroll(-delta_y, "units")
            self.last_x = event.x
            self.last_y = event.y
    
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
        self.zoom_factor = max(0.3, min(self.zoom_factor, 2.0))
        
        # 重绘树
        self.draw_tree()
    
    def add_department(self):
        # 添加部门对话框
        name = simpledialog.askstring("添加部门", "请输入部门名称:", parent=self.root_window)
        if not name:
            return
            
        if self.root is None:
            # 创建根部门
            id = 1
            self.root = Department(id, name)
            messagebox.showinfo("成功", f"创建根部门: {name}")
        else:
            # 创建子部门
            parent_id = simpledialog.askinteger("添加部门", "请输入父部门ID:", parent=self.root_window)
            if parent_id is None:
                return
                
            parent = self.find_department(self.root, parent_id)
            if parent is None:
                messagebox.showerror("错误", f"找不到ID为{parent_id}的父部门!")
                return
                
            # 获取新部门ID
            max_id = self.get_max_id(self.root)
            new_id = max_id + 1
            
            # 创建新部门
            new_department = Department(new_id, name, parent)
            parent.children.append(new_department)
                
            messagebox.showinfo("成功", f"添加部门: {name} 到 {parent.name}")
        
        # 重绘树
        self.draw_tree()
    
    def delete_department(self):
        # 删除部门对话框
        id = simpledialog.askinteger("删除部门", "请输入要删除的部门ID:", parent=self.root_window)
        if id is None:
            return
            
        if self.root is None:
            messagebox.showerror("错误", "组织为空!")
            return
            
        if self.root.id == id:
            if messagebox.askyesno("确认", "确定要删除整个组织吗?"):
                self.root = None
        else:
            parent = self.find_parent(self.root, id)
            if parent is None:
                messagebox.showerror("错误", f"找不到ID为{id}的部门!")
                return
                
            # 从父部门的子列表中移除
            for i, child in enumerate(parent.children):
                if child.id == id:
                    parent.children.pop(i)
                    break
                
            messagebox.showinfo("成功", f"已删除部门ID: {id}")
        
        # 重绘树
        self.draw_tree()
    
    def clear_tree(self):
        # 清空树
        if messagebox.askyesno("确认", "确定要清空整个组织吗?"):
            self.root = None
            self.draw_tree()
    
    def search_department(self):
        # 查找部门对话框
        id = simpledialog.askinteger("查找部门", "请输入要查找的部门ID:", parent=self.root_window)
        if id is None:
            return
            
        department = self.find_department(self.root, id)
        if department is None:
            messagebox.showinfo("查找结果", f"找不到ID为{id}的部门!")
        else:
            info = f"找到部门:\nID: {department.id}\n名称: {department.name}"
            if department.parent:
                info += f"\n上级部门: {department.parent.name}"
            else:
                info += "\n上级部门: 无 (根部门)"
                
            messagebox.showinfo("查找结果", info)
    
    def find_department(self, current, id):
        # 递归查找部门
        if current is None:
            return None
        if current.id == id:
            return current
            
        for child in current.children:
            result = self.find_department(child, id)
            if result:
                return result
                
        return None
    
    def find_parent(self, current, id):
        # 递归查找父部门
        if current is None:
            return None
            
        for child in current.children:
            if child.id == id:
                return current
                
            result = self.find_parent(child, id)
            if result:
                return result
                
        return None
    
    def get_max_id(self, current):
        # 获取最大ID
        if current is None:
            return 0
            
        max_id = current.id
        for child in current.children:
            child_max = self.get_max_id(child)
            max_id = max(max_id, child_max)
            
        return max_id
    
    def calculate_tree_dimensions(self, node):
        # 计算树的宽度和高度
        if node is None:
            return 0, 0
            
        total_width = 0
        max_child_height = 0
        
        for child in node.children:
            child_width, child_height = self.calculate_tree_dimensions(child)
            total_width += child_width
            max_child_height = max(max_child_height, child_height)
            
        # 如果没有子节点，宽度为1
        if not node.children:
            total_width = 1
            
        return total_width, max_child_height + 1
    
    def draw_tree(self):
        # 清空画布
        self.canvas.delete("all")
        
        if self.root is None:
            self.canvas.create_text(500, 350, text="组织为空", font=("Arial", 24, "bold"))
            return
            
        # 计算树的尺寸
        tree_width, tree_height = self.calculate_tree_dimensions(self.root)
        
        # 计算根节点的位置
        start_x = self.canvas.winfo_width() / 2
        start_y = 50
        
        # 计算树的实际宽度和高度（考虑节点大小）
        actual_width = tree_width * self.node_spacing * 1.2
        actual_height = tree_height * self.level_spacing
        
        # 设置画布滚动区域
        self.canvas.configure(scrollregion=(0, 0, max(actual_width, self.canvas.winfo_width()), 
                                          max(actual_height, self.canvas.winfo_height())))
        
        # 递归绘制树
        self._draw_tree_recursive(self.root, start_x, start_y, tree_width)
    
    def _draw_tree_recursive(self, node, x, y, available_width):
        if node is None:
            return
            
        # 如果没有子节点，可用宽度为1
        if not node.children:
            child_width = 1
        else:
            child_width = available_width / len(node.children)
            
        # 绘制当前节点
        self.canvas.create_oval(
            x - self.node_radius, y - self.node_radius,
            x + self.node_radius, y + self.node_radius,
            fill="#4CAF50", outline="#2E7D32", width=3
        )
        
        # 绘制部门ID和名称
        self.canvas.create_text(x, y - 8, text=str(node.id), font=("Arial", 12, "bold"), fill="white")
        self.canvas.create_text(x, y + 8, text=node.name, font=("Arial", 10), fill="white")
        
        # 计算子节点的位置
        vertical_spacing = self.level_spacing / self.zoom_factor
        next_y = y + vertical_spacing
        
        # 子节点的起始x坐标
        start_child_x = x - (available_width * self.node_spacing * 0.5) / 2 + child_width * self.node_spacing / 2
        
        # 绘制子节点和连接线
        for i, child in enumerate(node.children):
            child_x = start_child_x + i * child_width * self.node_spacing
            
            # 绘制连接线
            self.canvas.create_line(x, y + self.node_radius, child_x, next_y - self.node_radius, 
                                   fill="#999999", width=2, arrow=tk.LAST)
            
            # 递归绘制子节点
            self._draw_tree_recursive(child, child_x, next_y, child_width)
    
    def load_demo_data(self):
        # 加载模拟部门数据
        if self.root is not None:
            if not messagebox.askyesno("确认", "当前已有数据，是否覆盖?"):
                return
                
        # 创建模拟部门数据
        self.root = Department(1, "董事会")
        
        hr = Department(2, "人力资源部", self.root)
        it = Department(3, "信息技术部", self.root)
        finance = Department(4, "财务部", self.root)
        marketing = Department(5, "市场部", self.root)
        self.root.children = [hr, it, finance, marketing]
        
        # 人力资源部子部门
        recruit = Department(6, "招聘组", hr)
        training = Department(7, "培训组", hr)
        payroll = Department(8, "薪酬组", hr)
        hr.children = [recruit, training, payroll]
        
        # 信息技术部子部门
        dev = Department(9, "开发组", it)
        ops = Department(10, "运维组", it)
        qa = Department(11, "测试组", it)
        it.children = [dev, ops, qa]
        
        # 开发组子部门
        frontend = Department(12, "前端开发", dev)
        backend = Department(13, "后端开发", dev)
        mobile = Department(14, "移动开发", dev)
        dev.children = [frontend, backend, mobile]
        
        # 市场部子部门
        brand = Department(15, "品牌推广", marketing)
        digital = Department(16, "数字营销", marketing)
        marketing.children = [brand, digital]
        
        # 重绘树
        self.draw_tree()
        messagebox.showinfo("成功", "已加载模拟部门数据!")
    
    def run(self):
        # 运行主循环
        self.root_window.mainloop()

if __name__ == "__main__":
    # 创建并运行可视化工具
    visualizer = DepartmentTreeVisualizer()
    visualizer.run()