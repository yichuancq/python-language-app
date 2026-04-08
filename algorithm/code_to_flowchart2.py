import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import re
import os
from PIL import Image, ImageTk
import tempfile

class CodeEditor:
    def __init__(self, root):
        self.root = root
        self.root.title("代码编辑器")
        self.root.geometry("800x600")
        
        # 设置中文字体支持
        self.font_config()
        
        # 创建主框架
        self.main_frame = ttk.Frame(root, padding="10")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建代码编辑区域
        self.create_code_editor()
        
        # 创建底部按钮区域
        self.create_button_frame()
        
        # 初始化示例代码
        self.load_example_code()
        
        # 流程图窗口引用
        self.flowchart_window = None
    
    def font_config(self):
        """配置字体以确保中文显示正常"""
        # 尝试设置多种中文字体
        fonts = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC", "Microsoft YaHei"]
        for font in fonts:
            try:
                # 测试字体是否可用
                label = ttk.Label(self.root, text="测试字体", font=(font, 10))
                label.pack()
                label.destroy()
                self.default_font = (font, 10)
                self.header_font = (font, 12, "bold")
                return
            except:
                continue
        # 如果没有找到中文字体，使用默认字体
        self.default_font = ("TkDefaultFont", 10)
        self.header_font = ("TkDefaultFont", 12, "bold")
    
    def create_code_editor(self):
        """创建代码编辑区域"""
        # 标题
        ttk.Label(self.main_frame, text="代码编辑区", font=self.header_font).pack(anchor=tk.W)
        
        # 创建滚动条
        scrollbar = ttk.Scrollbar(self.main_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 创建文本编辑区
        self.code_text = tk.Text(self.main_frame, wrap=tk.NONE, yscrollcommand=scrollbar.set,
                                font=self.default_font, undo=True)
        self.code_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.code_text.yview)
        
        # 添加行号
        self.line_number_frame = ttk.Frame(self.main_frame)
        self.line_number_frame.pack(side=tk.LEFT, fill=tk.Y)
        self.line_numbers = tk.Text(self.line_number_frame, width=4, padx=3, takefocus=0,
                                  borderwidth=0, background="#f0f0f0", state=tk.DISABLED,
                                  wrap=tk.NONE, font=self.default_font)
        self.line_numbers.pack(side=tk.LEFT, fill=tk.Y)
        
        # 绑定事件更新行号
        self.code_text.bind("<KeyRelease>", self.update_line_numbers)
        self.code_text.bind("<MouseWheel>", self.update_line_numbers)
        self.code_text.bind("<Configure>", self.update_line_numbers)
    
    def update_line_numbers(self, event=None):
        """更新行号显示"""
        # 获取文本行数
        line_count = str(self.code_text.index('end')).split('.')[0]
        
        # 生成行号文本
        line_numbers = "\n".join(str(i) for i in range(1, int(line_count)))
        
        # 更新行号文本控件
        self.line_numbers.config(state=tk.NORMAL)
        self.line_numbers.delete(1.0, tk.END)
        self.line_numbers.insert(tk.END, line_numbers)
        self.line_numbers.config(state=tk.DISABLED)
    
    def create_button_frame(self):
        """创建按钮区域"""
        button_frame = ttk.Frame(self.main_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        # 打开文件按钮
        ttk.Button(button_frame, text="打开文件", command=self.open_file).pack(side=tk.LEFT, padx=5)
        
        # 保存文件按钮
        ttk.Button(button_frame, text="保存代码", command=self.save_file).pack(side=tk.LEFT, padx=5)
        
        # 生成流程图按钮
        ttk.Button(button_frame, text="生成流程图", command=self.generate_flowchart,
                  style='Accent.TButton').pack(side=tk.RIGHT, padx=20)
    
    def load_example_code(self):
        """加载示例Python代码"""
        example_code = """def calculate_average(numbers):
    # 计算列表中数字的平均值
    if not numbers:
        return 0
    
    total = 0
    for num in numbers:
        total += num
    
    average = total / len(numbers)
    return average

# 主函数
def main():
    data = [10, 20, 30, 40, 50]
    result = calculate_average(data)
    print(f"平均值是: {result}")
    
    if result > 30:
        print("平均值高于30")
    else:
        print("平均值低于或等于30")

if __name__ == "__main__":
    main()"""
        self.code_text.delete(1.0, tk.END)
        self.code_text.insert(tk.END, example_code)
        self.update_line_numbers()
    
    def open_file(self):
        """打开文件对话框"""
        file_path = filedialog.askopenfilename(
            defaultextension=".py",
            filetypes=[("Python Files", "*.py"), ("All Files", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, "r", encoding="utf-8") as file:
                    content = file.read()
                self.code_text.delete(1.0, tk.END)
                self.code_text.insert(tk.END, content)
                self.update_line_numbers()
                self.root.title(f"代码编辑器 - {os.path.basename(file_path)}")
            except Exception as e:
                messagebox.showerror("错误", f"无法打开文件: {str(e)}")
    
    def save_file(self):
        """保存文件对话框"""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".py",
            filetypes=[("Python Files", "*.py"), ("All Files", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, "w", encoding="utf-8") as file:
                    content = self.code_text.get(1.0, tk.END)
                    file.write(content)
                messagebox.showinfo("成功", f"文件已保存至: {file_path}")
            except Exception as e:
                messagebox.showerror("错误", f"无法保存文件: {str(e)}")
    
    def generate_flowchart(self):
        """生成流程图"""
        code = self.code_text.get(1.0, tk.END)
        
        try:
            # 解析代码并生成流程图
            flowchart = self.parse_code_to_flowchart(code)
            
            # 如果流程图窗口已存在，更新它
            if self.flowchart_window and self.flowchart_window.winfo_exists():
                self.flowchart_window.update_flowchart(flowchart)
                self.flowchart_window.lift()
            else:
                # 创建新的流程图窗口
                self.flowchart_window = FlowchartWindow(self.root, flowchart)
                
        except Exception as e:
            messagebox.showerror("错误", f"生成流程图失败: {str(e)}")
    
    def parse_code_to_flowchart(self, code):
        """将代码解析为流程图结构"""
        # 这是一个简化的解析器，实际应用中需要使用更复杂的AST分析
        
        flowchart = {
            "nodes": [],
            "connections": []
        }
        
        lines = code.strip().split('\n')
        current_node = None
        prev_node = None
        indent_level = 0
        indent_map = {}
        
        # 简单解析代码结构
        for i, line in enumerate(lines):
            stripped_line = line.strip()
            if not stripped_line:
                continue
                
            # 计算缩进
            current_indent = len(line) - len(line.lstrip())
            
            # 处理函数定义
            if stripped_line.startswith("def "):
                func_name = stripped_line.split("def ")[1].split("(")[0]
                node = {
                    "id": f"node_{i}",
                    "type": "function",
                    "label": f"函数: {func_name}",
                    "indent": current_indent
                }
                flowchart["nodes"].append(node)
                current_node = node
                
                # 连接到上一个节点
                if prev_node and current_indent >= prev_node.get("indent", 0):
                    flowchart["connections"].append({
                        "from": prev_node["id"],
                        "to": current_node["id"]
                    })
                
                indent_map[current_indent] = current_node
                prev_node = current_node
            
            # 处理if语句
            elif stripped_line.startswith("if ") or stripped_line.startswith("elif ") or stripped_line.startswith("else:"):
                condition = stripped_line.replace("if ", "").replace("elif ", "").replace(":", "")
                node = {
                    "id": f"node_{i}",
                    "type": "condition",
                    "label": f"条件: {condition}",
                    "indent": current_indent
                }
                flowchart["nodes"].append(node)
                current_node = node
                
                # 连接到父缩进级别节点
                parent_indent = max(k for k in indent_map.keys() if k < current_indent) if current_indent > 0 else None
                if parent_indent is not None:
                    parent_node = indent_map[parent_indent]
                    flowchart["connections"].append({
                        "from": parent_node["id"],
                        "to": current_node["id"]
                    })
                
                indent_map[current_indent] = current_node
                prev_node = current_node
            
            # 处理循环
            elif stripped_line.startswith("for ") or stripped_line.startswith("while "):
                loop_condition = stripped_line.replace("for ", "").replace("while ", "").replace(":", "")
                node = {
                    "id": f"node_{i}",
                    "type": "loop",
                    "label": f"循环: {loop_condition}",
                    "indent": current_indent
                }
                flowchart["nodes"].append(node)
                current_node = node
                
                # 连接到父缩进级别节点
                parent_indent = max(k for k in indent_map.keys() if k < current_indent) if current_indent > 0 else None
                if parent_indent is not None:
                    parent_node = indent_map[parent_indent]
                    flowchart["connections"].append({
                        "from": parent_node["id"],
                        "to": current_node["id"]
                    })
                
                indent_map[current_indent] = current_node
                prev_node = current_node
            
            # 处理普通语句
            else:
                # 提取关键操作
                operation = stripped_line
                if "=" in stripped_line:
                    operation = "赋值: " + stripped_line
                elif stripped_line.startswith("print("):
                    operation = "输出: " + stripped_line.replace("print(", "").replace(")", "")
                
                node = {
                    "id": f"node_{i}",
                    "type": "operation",
                    "label": operation,
                    "indent": current_indent
                }
                flowchart["nodes"].append(node)
                current_node = node
                
                # 连接到父缩进级别节点
                parent_indent = max(k for k in indent_map.keys() if k <= current_indent) if current_indent > 0 else None
                if parent_indent is not None:
                    parent_node = indent_map[parent_indent]
                    flowchart["connections"].append({
                        "from": parent_node["id"],
                        "to": current_node["id"]
                    })
                
                indent_map[current_indent] = current_node
                prev_node = current_node
        
        return flowchart

class FlowchartWindow:
    def __init__(self, parent, flowchart):
        self.parent = parent
        self.flowchart = flowchart
        
        # 创建新窗口
        self.window = tk.Toplevel(parent)
        self.window.title("流程图预览")
        self.window.geometry("900x700")
        
        # 确保中文字体
        self.font_config()
        
        # 创建流程图显示区域
        self.create_flowchart_display()
        
        # 创建按钮区域
        self.create_button_frame()
        
        # 绘制流程图
        self.draw_flowchart(flowchart)
    
    def font_config(self):
        """配置字体以确保中文显示正常"""
        # 尝试设置多种中文字体
        fonts = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC", "Microsoft YaHei"]
        for font in fonts:
            try:
                # 测试字体是否可用
                label = ttk.Label(self.window, text="测试字体", font=(font, 10))
                label.pack()
                label.destroy()
                self.default_font = (font, 10)
                self.header_font = (font, 12, "bold")
                return
            except:
                continue
        # 如果没有找到中文字体，使用默认字体
        self.default_font = ("TkDefaultFont", 10)
        self.header_font = ("TkDefaultFont", 12, "bold")
    
    def create_flowchart_display(self):
        """创建流程图显示区域"""
        # 标题
        ttk.Label(self.window, text="流程图预览", font=self.header_font).pack(anchor=tk.W, padx=10, pady=5)
        
        # 创建画布用于显示流程图
        self.canvas_frame = ttk.Frame(self.window)
        self.canvas_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # 水平和垂直滚动条
        h_scrollbar = ttk.Scrollbar(self.canvas_frame, orient=tk.HORIZONTAL)
        v_scrollbar = ttk.Scrollbar(self.canvas_frame, orient=tk.VERTICAL)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 创建画布
        self.canvas = tk.Canvas(self.canvas_frame, xscrollcommand=h_scrollbar.set,
                              yscrollcommand=v_scrollbar.set, bg="white")
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 配置滚动条
        h_scrollbar.config(command=self.canvas.xview)
        v_scrollbar.config(command=self.canvas.yview)
        
        # 绑定鼠标滚轮事件
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
    
    def _on_mousewheel(self, event):
        """处理鼠标滚轮事件"""
        if event.state & 0x1:  # 按住Shift键
            self.canvas.xview_scroll(int(-1*(event.delta/120)), "units")
        else:
            self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    def create_button_frame(self):
        """创建按钮区域"""
        button_frame = ttk.Frame(self.window)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # 保存图片按钮
        ttk.Button(button_frame, text="保存图片", command=self.save_image,
                  style='Accent.TButton').pack(side=tk.RIGHT, padx=5)
        
        # 刷新按钮
        ttk.Button(button_frame, text="刷新", command=self.refresh_flowchart).pack(side=tk.RIGHT, padx=5)
    
    def update_flowchart(self, flowchart):
        """更新流程图"""
        self.flowchart = flowchart
        self.draw_flowchart(flowchart)
    
    def draw_flowchart(self, flowchart):
        """在画布上绘制流程图"""
        # 清空画布
        self.canvas.delete("all")
        
        # 定义节点尺寸和间距
        node_width = 200
        node_height = 60
        x_spacing = 30
        y_spacing = 80
        
        # 计算节点位置
        node_positions = {}
        y = 50
        
        # 按缩进级别分组节点
        indent_levels = {}
        for node in flowchart["nodes"]:
            indent = node["indent"]
            if indent not in indent_levels:
                indent_levels[indent] = []
            indent_levels[indent].append(node)
        
        # 按缩进级别排序
        sorted_indents = sorted(indent_levels.keys())
        
        # 计算每个节点的位置
        for indent in sorted_indents:
            nodes = indent_levels[indent]
            x = 50 + (indent // 4) * (node_width + x_spacing)
            
            for node in nodes:
                node_positions[node["id"]] = (x, y)
                y += node_height + y_spacing
        
        # 绘制连接线
        for conn in flowchart["connections"]:
            from_id = conn["from"]
            to_id = conn["to"]
            
            if from_id in node_positions and to_id in node_positions:
                from_x, from_y = node_positions[from_id]
                to_x, to_y = node_positions[to_id]
                
                # 计算节点中心
                from_center_x = from_x + node_width / 2
                from_center_y = from_y + node_height
                to_center_x = to_x + node_width / 2
                to_center_y = to_y
                
                # 绘制连接线
                self.canvas.create_line(from_center_x, from_center_y, 
                                       from_center_x, from_center_y + 20,
                                       to_center_x, from_center_y + 20,
                                       to_center_x, to_center_y - 10,
                                       width=2, arrow=tk.LAST)
        
        # 绘制节点
        for node in flowchart["nodes"]:
            x, y = node_positions[node["id"]]
            
            # 根据节点类型选择形状
            if node["type"] == "function":
                # 圆角矩形
                self.canvas.create_oval(x, y, x + node_width, y + 15, fill="#4CAF50", outline="")
                self.canvas.create_rectangle(x, y + 7, x + node_width, y + node_height - 7, 
                                            fill="#4CAF50", outline="")
                self.canvas.create_oval(x, y + node_height - 15, x + node_width, y + node_height, 
                                       fill="#4CAF50", outline="")
                text_fill = "white"
            elif node["type"] == "condition":
                # 菱形
                points = [x + node_width/2, y, 
                         x + node_width, y + node_height/2, 
                         x + node_width/2, y + node_height, 
                         x, y + node_height/2]
                self.canvas.create_polygon(points, fill="#2196F3", outline="")
                text_fill = "white"
            elif node["type"] == "loop":
                # 椭圆
                self.canvas.create_oval(x, y, x + node_width, y + node_height, 
                                       fill="#FF9800", outline="")
                text_fill = "white"
            else:
                # 矩形
                self.canvas.create_rectangle(x, y, x + node_width, y + node_height, 
                                            fill="#E0E0E0", outline="")
                text_fill = "black"
            
            # 绘制节点文本
            lines = node["label"].split('\n')
            if len(lines) == 1:
                self.canvas.create_text(x + node_width/2, y + node_height/2, 
                                       text=node["label"], fill=text_fill,
                                       font=self.default_font, width=node_width - 20)
            else:
                for i, line in enumerate(lines):
                    self.canvas.create_text(x + node_width/2, y + node_height/2 - 10 + i*20, 
                                           text=line, fill=text_fill,
                                           font=self.default_font, width=node_width - 20)
        
        # 更新画布滚动区域
        self.canvas.update_idletasks()
        self.canvas.config(scrollregion=self.canvas.bbox("all"))
    
    def refresh_flowchart(self):
        """刷新流程图"""
        self.draw_flowchart(self.flowchart)
    
    def save_image(self):
        """保存流程图为图片"""
        try:
            # 获取保存路径
            file_path = filedialog.asksaveasfilename(
                defaultextension=".png",
                filetypes=[("PNG Images", "*.png"), ("JPEG Images", "*.jpg"), 
                          ("All Files", "*.*")]
            )
            
            if file_path:
                # 创建临时文件
                temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.eps')
                temp_file.close()
                
                # 将画布内容导出为EPS格式
                self.canvas.postscript(file=temp_file.name, colormode='color')
                
                # 使用PIL将EPS转换为所需格式
                try:
                    img = Image.open(temp_file.name)
                    img.save(file_path, 'PNG')
                    messagebox.showinfo("成功", f"流程图已保存至: {file_path}")
                except Exception as e:
                    messagebox.showerror("错误", f"转换图片失败: {str(e)}")
                finally:
                    # 删除临时文件
                    os.unlink(temp_file.name)
                
        except Exception as e:
            messagebox.showerror("错误", f"保存图片失败: {str(e)}")

if __name__ == "__main__":
    root = tk.Tk()
    # 配置ttk样式
    style = ttk.Style()
    style.configure('Accent.TButton', font=('TkDefaultFont', 10, 'bold'))
    app = CodeEditor(root)
    root.mainloop()    