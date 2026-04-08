import sys
import tempfile
import os
import subprocess
import logging
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
from PIL import Image, ImageTk, ImageFilter
import os
# 替换为你的Graphviz安装路径
os.environ["PATH"] += os.pathsep + 'C:/Program Files/Graphviz/bin'  # Windows
from graphviz import Digraph

# 配置日志
def setup_logger():
    logger = logging.getLogger('bubble_sort_visualizer')
    logger.setLevel(logging.DEBUG)
    
    # 创建文件处理器
    file_handler = logging.FileHandler('bubble_sort_visualizer.log', encoding='utf-8')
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

class BubbleSortVisualizer:
    def __init__(self, root):
        self.root = root
        self.root.title('冒泡排序流程图可视化工具')
        self.root.geometry('1000x700')
        
        self.logger = setup_logger()
        self.logger.info("应用程序启动")
        self.program_dir = os.path.dirname(os.path.abspath(__file__))
        
        # 创建主框架
        self.main_frame = ttk.Frame(root, padding="10")
        self.main_frame.pack(fill="both", expand=True)
        
        # 创建顶部按钮框架
        self.button_frame = ttk.Frame(self.main_frame)
        self.button_frame.pack(fill="x", pady=(0, 10))
        
        # 生成按钮
        self.generate_button = ttk.Button(self.button_frame, text="生成冒泡排序流程图", command=self.generate_flowchart)
        self.generate_button.pack(side="left", padx=(0, 10))
        
        # 保存按钮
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
        self.paned_window = ttk.PanedWindow(self.main_frame, orient="vertical")
        self.paned_window.pack(fill="both", expand=True, pady=(10, 0))
        
        # 代码显示区域
        self.code_frame = ttk.LabelFrame(self.paned_window, text="流程图代码")
        self.code_text = scrolledtext.ScrolledText(self.code_frame, wrap=tk.WORD, width=40, height=10)
        self.code_text.pack(fill="both", expand=True, padx=5, pady=5)
        self.code_text.config(state="disabled")
        
        # 图像显示区域
        self.image_frame = ttk.LabelFrame(self.paned_window, text="流程图预览")
        self.image_display = ScrollableImageFrame(self.image_frame)
        self.image_display.pack(fill="both", expand=True)
        
        # 添加到分割器
        self.paned_window.add(self.code_frame, weight=1)
        self.paned_window.add(self.image_frame, weight=3)
        
        # 状态栏
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        self.status_bar = ttk.Label(root, textvariable=self.status_var, relief="sunken", anchor=tk.W)
        self.status_bar.pack(side="bottom", fill="x")
    
    def generate_flowchart(self):
        """生成冒泡排序流程图"""
        try:
            self.logger.info("开始生成冒泡排序流程图")
            self.status_var.set("正在生成流程图...")
            
            # 创建一个有向图对象
            dot = Digraph(comment='冒泡排序算法', format='png')
            dot.attr(rankdir='TB', size='12,12', dpi='300')
            
            # 设置中文字体支持
            font_name = self.get_supported_font()
            self.logger.info(f"使用字体: {font_name}")
            dot.attr('graph', fontname=font_name)
            dot.attr('node', shape='box', style='filled', color='lightblue', fontname=font_name)
            dot.attr('edge', fontname=font_name)
            
            # 定义冒泡排序的步骤
            steps = [
                "开始",
                "设置外循环变量 i = 0",
                "判断 i < n-1",
                "设置内循环变量 j = 0",
                "判断 j < n-i-1",
                "比较 arr[j] 和 arr[j+1]",
                "如果 arr[j] > arr[j+1]，交换它们",
                "j = j + 1",
                "i = i + 1",
                "排序完成",
                "结束"
            ]
            
            # 添加节点
            for i, step in enumerate(steps):
                dot.node(f'step{i}', step)
            
            # 添加边（控制流）
            dot.edge('step0', 'step1', label='初始化')
            dot.edge('step1', 'step2', label='开始外循环')
            dot.edge('step2', 'step3', label='是')
            dot.edge('step2', 'step9', label='否')
            dot.edge('step3', 'step4', label='开始内循环')
            dot.edge('step4', 'step5', label='是')
            dot.edge('step4', 'step8', label='否')
            dot.edge('step5', 'step6', label='比较元素')
            dot.edge('step6', 'step7', label='需要交换')
            dot.edge('step6', 'step7', label='不需要交换', style='dashed')
            dot.edge('step7', 'step4', label='内循环继续')
            dot.edge('step8', 'step2', label='外循环继续')
            dot.edge('step9', 'step10', label='完成排序')
            dot.edge('step10', 'step11', label='结束')
            
            # 保存流程图代码
            self.flowchart = dot
            self.code_text.config(state="normal")
            self.code_text.delete(1.0, tk.END)
            self.code_text.insert(tk.END, dot.source)
            self.code_text.config(state="disabled")
            
            # 创建临时输出文件 - 修复重复添加.png后缀的问题
            with tempfile.NamedTemporaryFile(delete=False, dir=self.program_dir) as temp_file:
                # 获取不带扩展名的临时文件名
                temp_file_path = temp_file.name
                # 直接使用此路径作为渲染目标，graphviz会自动添加.png扩展名
                self.temp_image_file = temp_file_path
                self.logger.info(f"临时图像文件路径 (不带扩展名): {self.temp_image_file}")
            
            # 保存DOT文件用于调试
            with tempfile.NamedTemporaryFile(delete=False, suffix='.gv', dir=self.program_dir) as temp_dot_file:
                temp_dot_file.write(dot.source.encode('utf-8'))
                self.logger.info(f"临时DOT文件已保存到: {temp_dot_file.name}")
            
            try:
                # 尝试渲染流程图 - 让graphviz处理扩展名，不手动添加
                self.logger.info("开始渲染流程图...")
                # 指定format='png'，但不手动添加.png后缀到文件名
                dot.render(self.temp_image_file, format='png', cleanup=True, view=False)
                # graphviz会生成 self.temp_image_file + '.png'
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
            self.image_display.load_image(self.temp_image_file)
            
            # 启用保存按钮
            self.save_button.config(state="normal")
            
            self.logger.info(f"流程图生成成功")
            self.status_var.set("流程图生成成功")
            messagebox.showinfo("成功", "冒泡排序流程图生成成功！")
            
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
            default_file = os.path.join(default_dir, "bubble_sort_flowchart")
            
            # 获取用户选择的文件路径和格式
            file_path = filedialog.asksaveasfilename(
                defaultextension=".png",
                filetypes=[
                    ("PNG图像", "*.png"),
                    ("SVG图像", "*.svg"),
                    ("DOT文件", "*.gv")
                ],
                initialdir=default_dir,
                initialfile="bubble_sort_flowchart"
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
        self.image_display.zoom_in()
    
    def zoom_out(self):
        """缩小图像"""
        self.image_display.zoom_out()
    
    def reset_zoom(self):
        """重置缩放和位置"""
        self.image_display.reset_view()

if __name__ == '__main__':
    # 确保在使用中文显示
    try:
        import matplotlib
        matplotlib.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
    except ImportError:
        pass
    
    root = tk.Tk()
    app = BubbleSortVisualizer(root)
    root.mainloop()    