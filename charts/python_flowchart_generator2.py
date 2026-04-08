import sys
import os
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import ast
from graphviz import Digraph
import tempfile
import logging
from PIL import Image, ImageTk
import os
# 替换为你的Graphviz安装路径
os.environ["PATH"] += os.pathsep + 'C:/Program Files/Graphviz/bin'  # Windows
from graphviz import Digraph

# 配置日志
def setup_logger():
    logger = logging.getLogger('python_flowchart_generator')
    logger.setLevel(logging.DEBUG)
    
    # 创建文件处理器
    file_handler = logging.FileHandler('python_flowchart_generator.log', encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    
    # 创建控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    
    # 创建格式化器并添加到处理器
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # 添加处理器到logger
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger

class ScrollableImageFrame(tk.Frame):
    """支持缩放和拖动的图像显示框架"""
    def __init__(self, parent, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.parent = parent
        
        # 创建画布和滚动条
        self.canvas = tk.Canvas(self, bg="white", highlightthickness=0)
        self.h_scrollbar = ttk.Scrollbar(self, orient="horizontal", command=self.canvas.xview)
        self.v_scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        
        # 配置画布
        self.canvas.configure(xscrollcommand=self.h_scrollbar.set, yscrollcommand=self.v_scrollbar.set)
        
        # 网格布局
        self.v_scrollbar.pack(side="right", fill="y")
        self.h_scrollbar.pack(side="bottom", fill="x")
        self.canvas.pack(side="left", fill="both", expand=True)
        
        # 图像相关变量
        self.original_image = None
        self.displayed_image = None
        self.image_item = None
        self.current_scale = 1.0
        
        # 拖动相关变量
        self.dragging = False
        self.last_x = 0
        self.last_y = 0
        
        # 绑定事件
        self.canvas.bind("<ButtonPress-1>", self.on_mouse_press)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_release)
        self.canvas.bind("<MouseWheel>", self.on_mouse_wheel)  # Windows
        self.canvas.bind("<Button-4>", self.on_mouse_wheel)    # Linux滚轮上滚
        self.canvas.bind("<Button-5>", self.on_mouse_wheel)    # Linux滚轮下滚
        
    def load_image(self, image_path):
        """加载并显示图像"""
        try:
            self.original_image = Image.open(image_path)
            self.display_image()
        except Exception as e:
            logging.error(f"加载图像失败: {str(e)}")
            messagebox.showerror("错误", f"加载图像失败: {str(e)}")
    
    def display_image(self):
        """显示当前缩放状态的图像"""
        if self.original_image:
            # 计算缩放后的尺寸
            width, height = self.original_image.size
            new_width = int(width * self.current_scale)
            new_height = int(height * self.current_scale)
            
            # 缩放图像
            self.displayed_image = self.original_image.resize((new_width, new_height), Image.LANCZOS)
            self.photo_image = ImageTk.PhotoImage(self.displayed_image)
            
            # 在画布上显示图像
            if self.image_item:
                self.canvas.delete(self.image_item)
            
            self.image_item = self.canvas.create_image(0, 0, anchor="nw", image=self.photo_image)
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
            
            # 居中显示图像
            self.canvas.xview_moveto(0.5)
            self.canvas.yview_moveto(0.5)
    
    def on_mouse_press(self, event):
        """鼠标按下事件 - 开始拖动"""
        self.dragging = True
        self.last_x = event.x
        self.last_y = event.y
    
    def on_mouse_drag(self, event):
        """鼠标拖动事件 - 处理拖动"""
        if self.dragging and self.image_item:
            dx = event.x - self.last_x
            dy = event.y - self.last_y
            self.canvas.move(self.image_item, dx, dy)
            self.last_x = event.x
            self.last_y = event.y
    
    def on_mouse_release(self, event):
        """鼠标释放事件 - 结束拖动"""
        self.dragging = False
    
    def on_mouse_wheel(self, event):
        """鼠标滚轮事件 - 用于缩放"""
        # 处理不同平台的滚轮事件
        if event.num == 4 or event.delta > 0:  # 滚轮上滚
            self.zoom_in()
        elif event.num == 5 or event.delta < 0:  # 滚轮下滚
            self.zoom_out()
    
    def zoom_in(self):
        """放大图像"""
        if self.current_scale < 10.0:  # 最大缩放比例
            self.current_scale *= 1.1
            self.display_image()
    
    def zoom_out(self):
        """缩小图像"""
        if self.current_scale > 0.1:  # 最小缩放比例
            self.current_scale /= 1.1
            self.display_image()
    
    def reset_view(self):
        """重置视图到初始状态"""
        self.current_scale = 1.0
        self.display_image()

class PythonASTVisitor(ast.NodeVisitor):
    """Python AST节点访问器，用于生成流程图"""
    def __init__(self, dot):
        self.dot = dot
        self.current_node_id = 0
        self.parent_node_id = None
        self.edge_labels = []
        self.indent_level = 0
        self.current_cluster = None
        self.function_clusters = {}
        
    def get_next_node_id(self):
        """获取下一个节点ID"""
        node_id = self.current_node_id
        self.current_node_id += 1
        return node_id
    
    def add_node(self, label, shape='box', color='lightblue', cluster=None):
        """添加节点到流程图"""
        node_id = self.get_next_node_id()
        
        # 如果指定了集群，在集群内创建节点
        if cluster:
            with self.dot.subgraph(name=f'cluster_{cluster}') as c:
                c.attr(label="", style='filled', color='white', penwidth='1')
                c.node(str(node_id), label, shape=shape, style='filled', color=color)
        else:
            self.dot.node(str(node_id), label, shape=shape, style='filled', color=color)
        
        # 如果有父节点，添加边
        if self.parent_node_id is not None:
            edge_label = self.edge_labels.pop(0) if self.edge_labels else ""
            self.dot.edge(str(self.parent_node_id), str(node_id), label=edge_label)
        
        return node_id
    
    def add_subgraph(self, nodes, label="", shape='box', color='lightgray'):
        """添加子图（复合节点）"""
        if not nodes:
            return None
            
        with self.dot.subgraph(name=f'cluster_{self.get_next_node_id()}') as c:
            c.attr(label=label, style='filled', color=color, penwidth='1')
            c.attr('node', shape='box', style='filled', color='white')
            for node in nodes:
                c.node(str(node))
        
        return nodes[0]  # 返回第一个节点作为子图的入口
    
    def visit_Module(self, node):
        """访问模块节点"""
        self.indent_level += 1
        self.parent_node_id = self.add_node("开始", shape='ellipse')
        
        # 处理模块中的所有语句
        child_nodes = []
        for stmt in node.body:
            # 如果是函数定义，为函数创建单独的集群
            if isinstance(stmt, ast.FunctionDef):
                func_node = self.visit(stmt)
                child_nodes.append(func_node)
            else:
                child_node = self.visit(stmt)
                if child_node is not None:
                    child_nodes.append(child_node)
        
        # 添加结束节点
        end_node = self.add_node("结束", shape='ellipse')
        
        # 如果有子节点，连接到结束节点
        if child_nodes:
            self.dot.edge(str(child_nodes[-1]), str(end_node))
        
        self.indent_level -= 1
    
    def visit_FunctionDef(self, node):
        """访问函数定义节点"""
        func_cluster = self.get_next_node_id()
        self.function_clusters[node.name] = func_cluster
        
        # 创建函数集群
        with self.dot.subgraph(name=f'cluster_{func_cluster}') as c:
            c.attr(label=f"函数: {node.name}()", style='filled', color='lightyellow', penwidth='2')
            c.attr('node', shape='box', style='filled', color='white')
            
            # 创建函数入口节点
            entry_node = self.get_next_node_id()
            c.node(str(entry_node), "函数入口", shape='ellipse')
            
            # 保存当前父节点和集群
            old_parent_node_id = self.parent_node_id
            old_cluster = self.current_cluster
            
            # 设置新的父节点和集群
            self.parent_node_id = entry_node
            self.current_cluster = func_cluster
            
            # 处理函数体
            child_nodes = []
            for stmt in node.body:
                child_node = self.visit(stmt)
                if child_node is not None:
                    child_nodes.append(child_node)
            
            # 创建函数出口节点
            exit_node = self.get_next_node_id()
            c.node(str(exit_node), "函数出口", shape='ellipse')
            
            # 如果有子节点，连接到出口节点
            if child_nodes:
                self.dot.edge(str(child_nodes[-1]), str(exit_node))
            
            # 恢复父节点和集群
            self.parent_node_id = old_parent_node_id
            self.current_cluster = old_cluster
        
        return entry_node
    
    def visit_If(self, node):
        """访问if语句节点"""
        # 添加条件判断节点
        test_code = self._simplify_ast_expression(node.test)
        if_node = self.add_node(f"if: {test_code}", shape='diamond', cluster=self.current_cluster)
        
        # 保存当前父节点
        old_parent_node_id = self.parent_node_id
        self.parent_node_id = if_node
        
        # 处理if分支
        self.edge_labels.append("是")
        if_body_nodes = []
        
        # 创建if分支集群
        if_cluster = self.get_next_node_id() if len(node.body) > 1 else None
        if if_cluster:
            with self.dot.subgraph(name=f'cluster_{if_cluster}') as c:
                c.attr(label="if分支", style='filled', color='lightgreen', penwidth='1')
                c.attr('node', shape='box', style='filled', color='white')
                
                for stmt in node.body:
                    child_node = self.visit(stmt)
                    if child_node is not None:
                        if_body_nodes.append(child_node)
        else:
            for stmt in node.body:
                child_node = self.visit(stmt)
                if child_node is not None:
                    if_body_nodes.append(child_node)
        
        # 处理else分支（如果有）
        else_body_nodes = []
        if node.orelse:
            self.edge_labels.append("否")
            
            # 创建else分支集群
            else_cluster = self.get_next_node_id() if len(node.orelse) > 1 else None
            if else_cluster:
                with self.dot.subgraph(name=f'cluster_{else_cluster}') as c:
                    c.attr(label="else分支", style='filled', color='lightpink', penwidth='1')
                    c.attr('node', shape='box', style='filled', color='white')
                    
                    for stmt in node.orelse:
                        child_node = self.visit(stmt)
                        if child_node is not None:
                            else_body_nodes.append(child_node)
            else:
                for stmt in node.orelse:
                    child_node = self.visit(stmt)
                    if child_node is not None:
                        else_body_nodes.append(child_node)
            
            # 如果else分支包含if语句，标记为elif
            if len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If):
                self.dot.edge(str(if_node), str(else_body_nodes[0]), label="elif")
            else:
                self.dot.edge(str(if_node), str(else_body_nodes[0]), label="否")
            
            # 创建合并节点
            merge_node = self.get_next_node_id()
            self.dot.node(str(merge_node), "", shape='point')
            
            # 连接if分支和else分支到合并节点
            if if_body_nodes:
                self.dot.edge(str(if_body_nodes[-1]), str(merge_node))
            if else_body_nodes:
                self.dot.edge(str(else_body_nodes[-1]), str(merge_node))
            
            result_node = merge_node
        else:
            # 如果没有else分支，直接返回if分支的最后一个节点
            result_node = if_body_nodes[-1] if if_body_nodes else if_node
        
        # 恢复父节点
        self.parent_node_id = old_parent_node_id
        
        return result_node
    
    def visit_While(self, node):
        """访问while循环节点"""
        # 添加条件判断节点
        test_code = self._simplify_ast_expression(node.test)
        while_node = self.add_node(f"while: {test_code}", shape='diamond', cluster=self.current_cluster)
        
        # 保存当前父节点
        old_parent_node_id = self.parent_node_id
        self.parent_node_id = while_node
        
        # 处理循环体
        self.edge_labels.append("是")
        body_nodes = []
        
        # 创建循环体集群
        body_cluster = self.get_next_node_id() if len(node.body) > 1 else None
        if body_cluster:
            with self.dot.subgraph(name=f'cluster_{body_cluster}') as c:
                c.attr(label="循环体", style='filled', color='lightblue', penwidth='1')
                c.attr('node', shape='box', style='filled', color='white')
                
                for stmt in node.body:
                    child_node = self.visit(stmt)
                    if child_node is not None:
                        body_nodes.append(child_node)
        else:
            for stmt in node.body:
                child_node = self.visit(stmt)
                if child_node is not None:
                    body_nodes.append(child_node)
        
        # 连接循环体的最后一个节点回到条件判断节点
        if body_nodes:
            self.dot.edge(str(body_nodes[-1]), str(while_node), label="继续")
        
        # 添加循环结束后的节点
        exit_node = self.get_next_node_id()
        self.dot.node(str(exit_node), "", shape='point')
        self.dot.edge(str(while_node), str(exit_node), label="否")
        
        # 恢复父节点
        self.parent_node_id = old_parent_node_id
        
        return exit_node
    
    def visit_For(self, node):
        """访问for循环节点"""
        # 简化目标和迭代器表达式
        target = self._simplify_ast_expression(node.target)
        iter_ = self._simplify_ast_expression(node.iter)
        
        # 添加循环标题节点
        for_node = self.add_node(f"for {target} in {iter_}:", shape='diamond', cluster=self.current_cluster)
        
        # 保存当前父节点
        old_parent_node_id = self.parent_node_id
        self.parent_node_id = for_node
        
        # 处理循环体
        self.edge_labels.append("循环")
        body_nodes = []
        
        # 创建循环体集群
        body_cluster = self.get_next_node_id() if len(node.body) > 1 else None
        if body_cluster:
            with self.dot.subgraph(name=f'cluster_{body_cluster}') as c:
                c.attr(label="循环体", style='filled', color='lightblue', penwidth='1')
                c.attr('node', shape='box', style='filled', color='white')
                
                for stmt in node.body:
                    child_node = self.visit(stmt)
                    if child_node is not None:
                        body_nodes.append(child_node)
        else:
            for stmt in node.body:
                child_node = self.visit(stmt)
                if child_node is not None:
                    body_nodes.append(child_node)
        
        # 连接循环体的最后一个节点回到循环开始节点
        if body_nodes:
            self.dot.edge(str(body_nodes[-1]), str(for_node), label="继续")
        
        # 添加循环结束后的节点
        exit_node = self.get_next_node_id()
        self.dot.node(str(exit_node), "", shape='point')
        self.dot.edge(str(for_node), str(exit_node), label="结束")
        
        # 恢复父节点
        self.parent_node_id = old_parent_node_id
        
        return exit_node
    
    def visit_Expr(self, node):
        """访问表达式节点"""
        expr_code = self._simplify_ast_expression(node.value)
        return self.add_node(f"表达式: {expr_code}", cluster=self.current_cluster)
    
    def visit_Assign(self, node):
        """访问赋值语句节点"""
        targets = ', '.join([self._simplify_ast_expression(t) for t in node.targets])
        value = self._simplify_ast_expression(node.value)
        return self.add_node(f"赋值: {targets} = {value}", cluster=self.current_cluster)
    
    def visit_Return(self, node):
        """访问返回语句节点"""
        value = self._simplify_ast_expression(node.value) if node.value is not None else "None"
        return self.add_node(f"返回: {value}", cluster=self.current_cluster)
    
    def visit_Call(self, node):
        """访问函数调用节点"""
        func_name = self._simplify_ast_expression(node.func)
        args = ', '.join([self._simplify_ast_expression(arg) for arg in node.args])
        return self.add_node(f"调用: {func_name}({args})", cluster=self.current_cluster)
    
    def visit_Pass(self, node):
        """访问pass语句节点"""
        return self.add_node("pass", cluster=self.current_cluster)
    
    def _simplify_ast_expression(self, node):
        """简化AST表达式为更易读的形式"""
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Str):
            return f'"{node.s}"'
        elif isinstance(node, ast.Num):
            return str(node.n)
        elif isinstance(node, ast.BinOp):
            left = self._simplify_ast_expression(node.left)
            op = type(node.op).__name__
            right = self._simplify_ast_expression(node.right)
            return f"{left} {op} {right}"
        elif isinstance(node, ast.Compare):
            left = self._simplify_ast_expression(node.left)
            ops = [type(op).__name__ for op in node.ops]
            comparators = [self._simplify_ast_expression(c) for c in node.comparators]
            return f"{left} {' '.join(ops)} {' '.join(comparators)}"
        elif isinstance(node, ast.Call):
            func = self._simplify_ast_expression(node.func)
            args = ', '.join([self._simplify_ast_expression(arg) for arg in node.args])
            return f"{func}({args})"
        elif isinstance(node, ast.Attribute):
            value = self._simplify_ast_expression(node.value)
            return f"{value}.{node.attr}"
        elif isinstance(node, ast.List):
            elts = ', '.join([self._simplify_ast_expression(e) for e in node.elts])
            return f"[{elts}]"
        elif isinstance(node, ast.Dict):
            keys = [self._simplify_ast_expression(k) for k in node.keys]
            values = [self._simplify_ast_expression(v) for v in node.values]
            items = ', '.join([f"{k}: {v}" for k, v in zip(keys, values)])
            return f"{{{items}}}"
        else:
            # 对于其他类型的节点，返回简化的表示形式
            return type(node).__name__
    
    def generic_visit(self, node):
        """默认访问方法"""
        node_type = type(node).__name__
        return self.add_node(f"{node_type}", cluster=self.current_cluster)

class PythonFlowchartGenerator:
    def __init__(self, root):
        self.root = root
        self.root.title('Python 代码流程图生成器')
        self.root.geometry('1200x800')
        
        self.logger = setup_logger()
        self.logger.info("应用程序启动")
        self.program_dir = os.path.dirname(os.path.abspath(__file__))
        
        # 创建主框架
        self.main_frame = ttk.Frame(root, padding="10")
        self.main_frame.pack(fill="both", expand=True)
        
        # 创建顶部按钮框架
        self.button_frame = ttk.Frame(self.main_frame)
        self.button_frame.pack(fill="x", pady=(0, 10))
        
        # 打开文件按钮
        self.open_button = ttk.Button(self.button_frame, text="打开 Python 文件", command=self.open_file)
        self.open_button.pack(side="left", padx=(0, 10))
        
        # 生成流程图按钮
        self.generate_button = ttk.Button(self.button_frame, text="生成流程图", command=self.generate_flowchart, state="disabled")
        self.generate_button.pack(side="left", padx=(0, 10))
        
        # 保存流程图按钮
        self.save_button = ttk.Button(self.button_frame, text="保存流程图", command=self.save_flowchart, state="disabled")
        self.save_button.pack(side="left", padx=(0, 10))
        
        # 缩放控制按钮
        self.zoom_in_button = ttk.Button(self.button_frame, text="放大", command=self.zoom_in)
        self.zoom_in_button.pack(side="left", padx=(0, 10))
        
        self.zoom_out_button = ttk.Button(self.button_frame, text="缩小", command=self.zoom_out)
        self.zoom_out_button.pack(side="left", padx=(0, 10))
        
        self.reset_zoom_button = ttk.Button(self.button_frame, text="重置缩放", command=self.reset_zoom)
        self.reset_zoom_button.pack(side="left")
        
        # 创建分割器
        self.paned_window = ttk.PanedWindow(self.main_frame, orient="horizontal")
        self.paned_window.pack(fill="both", expand=True, pady=(10, 0))
        
        # 代码显示区域
        self.code_frame = ttk.LabelFrame(self.paned_window, text="Python 代码")
        self.code_text = scrolledtext.ScrolledText(self.code_frame, wrap=tk.WORD, width=40, height=10)
        self.code_text.pack(fill="both", expand=True, padx=5, pady=5)
        self.code_text.config(state="disabled")
        
        # 流程图显示区域
        self.flowchart_frame = ttk.LabelFrame(self.paned_window, text="流程图预览")
        self.flowchart_display = ScrollableImageFrame(self.flowchart_frame)
        self.flowchart_display.pack(fill="both", expand=True)
        
        # 添加到分割器
        self.paned_window.add(self.code_frame, weight=1)
        self.paned_window.add(self.flowchart_frame, weight=2)
        
        # 状态栏
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        self.status_bar = ttk.Label(root, textvariable=self.status_var, relief="sunken", anchor=tk.W)
        self.status_bar.pack(side="bottom", fill="x")
        
        # 当前打开的文件
        self.current_file = None
        self.flowchart = None
    
    def open_file(self):
        """打开Python文件"""
        try:
            file_path = filedialog.askopenfilename(
                defaultextension=".py",
                filetypes=[("Python文件", "*.py"), ("所有文件", "*.*")]
            )
            
            if file_path:
                self.current_file = file_path
                self.status_var.set(f"已打开文件: {os.path.basename(file_path)}")
                
                # 读取文件内容
                with open(file_path, 'r', encoding='utf-8') as file:
                    content = file.read()
                
                # 显示文件内容
                self.code_text.config(state="normal")
                self.code_text.delete(1.0, tk.END)
                self.code_text.insert(tk.END, content)
                self.code_text.config(state="disabled")
                
                # 启用生成按钮
                self.generate_button.config(state="normal")
                
                self.logger.info(f"成功打开文件: {file_path}")
                
        except Exception as e:
            self.logger.exception("打开文件时发生错误")
            self.status_var.set("打开文件失败")
            messagebox.showerror("错误", f"打开文件时出错: {str(e)}")
    
    def generate_flowchart(self):
        """生成流程图"""
        if not self.current_file:
            self.logger.warning("尝试在未选择文件的情况下生成流程图")
            messagebox.showwarning("警告", "请先选择一个Python文件！")
            return
            
        try:
            self.logger.info(f"开始为文件 {self.current_file} 生成流程图")
            self.status_var.set("正在生成流程图...")
            
            # 读取文件内容
            with open(self.current_file, 'r', encoding='utf-8') as file:
                content = file.read()
            
            # 解析Python代码为AST
            try:
                tree = ast.parse(content)
            except SyntaxError as se:
                self.logger.error(f"解析Python代码时出错: {str(se)}")
                messagebox.showerror("语法错误", f"解析Python代码时出错:\n{str(se)}")
                self.status_var.set("解析代码失败")
                return
            
            # 创建一个有向图对象
            dot = Digraph(comment=f'Python 代码流程图: {os.path.basename(self.current_file)}', format='png')
            
            # 优化布局参数以提高清晰度和美观度
            dot.attr(rankdir='TB', size='16,16', dpi='300')  # 增加DPI提高清晰度
            dot.attr('graph', concentrate='false')  # 避免边交叉
            dot.attr('graph', nodesep='0.8', ranksep='1.2')  # 增加节点和层级之间的间距
            dot.attr('edge', fontsize='12', penwidth='1.2')  # 设置边的字体大小和粗细
            dot.attr('node', fontsize='14', height='0.6', width='1.5')  # 设置节点的字体大小和尺寸
            
            # 设置中文字体支持
            font_name = self.get_supported_font()
            self.logger.info(f"使用字体: {font_name}")
            dot.attr('graph', fontname=font_name)
            dot.attr('node', shape='box', style='filled', color='lightblue', fontname=font_name)
            dot.attr('edge', fontname=font_name)
            
            # 遍历AST生成流程图
            visitor = PythonASTVisitor(dot)
            visitor.visit(tree)
            
            # 保存流程图代码
            self.flowchart = dot
            
            # 创建临时输出文件
            with tempfile.NamedTemporaryFile(delete=False, dir=self.program_dir) as temp_file:
                temp_file_path = temp_file.name
                self.temp_image_file = temp_file_path
                self.logger.info(f"临时图像文件路径 (不带扩展名): {self.temp_image_file}")
            
            # 保存DOT文件用于调试
            with tempfile.NamedTemporaryFile(delete=False, suffix='.gv', dir=self.program_dir) as temp_dot_file:
                temp_dot_file.write(dot.source.encode('utf-8'))
                self.logger.info(f"临时DOT文件已保存到: {temp_dot_file.name}")
            
            try:
                # 尝试渲染流程图
                self.logger.info("开始渲染流程图...")
                dot.render(self.temp_image_file, format='png', cleanup=True, view=False)
                self.temp_image_file = f"{self.temp_image_file}.png"
                self.logger.info(f"渲染后的图像文件路径: {self.temp_image_file}")
                
                # 验证文件是否存在且非空
                if not os.path.exists(self.temp_image_file):
                    raise Exception(f"渲染后的文件不存在: {self.temp_image_file}")
                    
                file_size = os.path.getsize(self.temp_image_file)
                if file_size == 0:
                    raise Exception(f"渲染后的文件为空: {self.temp_image_file}")
                    
                self.logger.info(f"渲染后的图像文件大小: {file_size} 字节")
                
            except Exception as render_error:
                self.logger.exception("渲染流程图时发生错误")
                error_msg = (f"渲染流程图失败: {str(render_error)}\n\n"
                            f"1. 请确保Graphviz已正确安装并配置\n"
                            f"2. 临时DOT文件已保存到: {temp_dot_file.name}\n"
                            f"   你可以尝试手动使用dot命令渲染此文件:\n"
                            f"   dot -Tpng {temp_dot_file.name} -o output.png")
                messagebox.showerror("渲染错误", error_msg)
                self.status_var.set("渲染流程图失败")
                return
                
            # 加载并显示图像
            self.logger.info(f"尝试加载图像: {self.temp_image_file}")
            self.flowchart_display.load_image(self.temp_image_file)
            
            # 启用保存按钮
            self.save_button.config(state="normal")
            
            self.logger.info(f"流程图生成成功")
            self.status_var.set("流程图生成成功")
            messagebox.showinfo("成功", "流程图生成成功！")
            
        except Exception as e:
            self.logger.exception("生成流程图时发生错误")
            self.status_var.set("生成流程图失败")
            messagebox.showerror("错误", f"生成流程图时出错: {str(e)}")
    
    def get_supported_font(self):
        """根据操作系统选择支持中文的字体"""
        if sys.platform.startswith('win'):
            # Windows系统
            return 'SimHei'  # 黑体
        elif sys.platform.startswith('darwin'):
            # macOS系统
            return 'Heiti TC'  # 冬青黑体
        elif sys.platform.startswith('linux'):
            # Linux系统
            # 尝试常见的中文字体
            possible_fonts = ['WenQuanYi Micro Hei', 'SimHei', 'Heiti TC']
            for font in possible_fonts:
                if self.check_font_availability(font):
                    return font
            return 'sans-serif'  # 默认回退字体
        else:
            return 'sans-serif'  # 默认回退字体
    
    def check_font_availability(self, font_name):
        """检查字体是否可用（在Linux上尝试）"""
        try:
            # 简单的检查方法，尝试创建一个临时的DOT文件并查看是否包含字体设置
            dot = Digraph()
            dot.attr('node', fontname=font_name)
            dot.node('test', '测试')
            dot_code = dot.source
            return font_name in dot_code
        except Exception:
            return False
    
    def save_flowchart(self):
        """保存流程图"""
        if not hasattr(self, 'flowchart'):
            self.logger.warning("尝试保存未生成的流程图")
            messagebox.showwarning("警告", "请先生成流程图！")
            return
            
        try:
            self.logger.info("开始保存流程图")
            self.status_var.set("正在保存流程图...")
            
            # 设置默认目录为程序所在目录
            default_dir = self.program_dir
            default_file = os.path.join(default_dir, "python_flowchart")
            
            # 获取用户选择的文件路径和格式
            file_path = filedialog.asksaveasfilename(
                defaultextension=".png",
                filetypes=[
                    ("PNG图像", "*.png"),
                    ("SVG图像", "*.svg"),
                    ("DOT文件", "*.gv")
                ],
                initialdir=default_dir,
                initialfile="python_flowchart"
            )
            
            if file_path:
                # 获取文件扩展名
                file_ext = os.path.splitext(file_path)[1].lower()
                
                # 确定格式
                if file_ext == '.png':
                    format_type = 'png'
                elif file_ext == '.svg':
                    format_type = 'svg'
                elif file_ext == '.gv':
                    format_type = 'gv'
                else:
                    format_type = 'png'
                    file_path += '.png'
                
                self.logger.info(f"使用格式: {format_type}，保存路径: {file_path}")
                
                if format_type == 'gv':
                    # 保存DOT源代码
                    with open(file_path, 'w') as f:
                        f.write(self.flowchart.source)
                    self.logger.info(f"已保存DOT源代码到: {file_path}")
                else:
                    # 渲染并保存为图像
                    self.flowchart.render(file_path, format=format_type, cleanup=True, view=False)
                    self.logger.info(f"已保存{format_type.upper()}图像到: {file_path}")
                
                self.status_var.set(f'流程图已保存到: {file_path}')
                messagebox.showinfo("成功", f'流程图已保存到: {file_path}')
                
        except Exception as e:
            self.logger.exception("保存流程图时发生错误")
            self.status_var.set("保存流程图失败")
            messagebox.showerror("错误", f"保存流程图时出错: {str(e)}")
    
    def zoom_in(self):
        """放大图像"""
        self.flowchart_display.zoom_in()
    
    def zoom_out(self):
        """缩小图像"""
        self.flowchart_display.zoom_out()
    
    def reset_zoom(self):
        """重置缩放和位置"""
        self.flowchart_display.reset_view()

if __name__ == '__main__':
    root = tk.Tk()
    app = PythonFlowchartGenerator(root)
    root.mainloop()    