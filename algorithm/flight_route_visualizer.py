import tkinter as tk
from tkinter import ttk, messagebox
import math

class FlightRouteVisualizer:
    def __init__(self, root):
        self.root = root
        self.root.title("航线图绘制工具")
        self.root.geometry("900x600")
        
        # 机场数据：[三字码, 名称, X坐标, Y坐标]
        self.airports = [
            ["HLD", "海拉尔东山机场", 150, 150],
            ["HET", "呼和浩特白塔机场", 400, 250],
            ["CAN", "广州白云国际机场", 650, 400]
        ]
        
        # 航线数据：[起点, 终点, 人数]
        self.routes = [
            ["HLD", "HET", 72],
            ["HLD", "CAN", 84],
            ["HET", "CAN", 136]
        ]
        
        # 创建UI
        self.create_widgets()
        
        # 初始绘制
        self.draw_route_map()
    
    def create_widgets(self):
        # 创建主框架
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 创建顶部控制面板
        control_frame = ttk.LabelFrame(main_frame, text="控制面板")
        control_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Button(control_frame, text="添加机场", command=self.add_airport).pack(side=tk.LEFT, padx=5, pady=5)
        ttk.Button(control_frame, text="添加航线", command=self.add_route).pack(side=tk.LEFT, padx=5, pady=5)
        ttk.Button(control_frame, text="清除所有", command=self.clear_all).pack(side=tk.LEFT, padx=5, pady=5)
        
        # 创建航线图画布
        self.canvas_frame = ttk.LabelFrame(main_frame, text="航线图")
        self.canvas_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.canvas = tk.Canvas(self.canvas_frame, bg="white")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # 添加滚动条
        scrollbar_x = ttk.Scrollbar(self.canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        scrollbar_y = ttk.Scrollbar(self.canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=scrollbar_x.set, yscrollcommand=scrollbar_y.set)
        
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 绑定画布事件
        self.canvas.bind("<Configure>", self.on_canvas_configure)
    
    def on_canvas_configure(self, event):
        # 更新画布滚动区域
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def draw_route_map(self):
        # 清空画布
        self.canvas.delete("all")
        
        # 绘制航线
        for route in self.routes:
            start_code, end_code, passengers = route
            
            # 查找起点和终点机场坐标
            start_airport = next((a for a in self.airports if a[0] == start_code), None)
            end_airport = next((a for a in self.airports if a[0] == end_code), None)
            
            if start_airport and end_airport:
                x1, y1 = start_airport[2], start_airport[3]
                x2, y2 = end_airport[2], end_airport[3]
                
                # 计算箭头位置
                dx = x2 - x1
                dy = y2 - y1
                distance = math.sqrt(dx*dx + dy*dy)
                
                # 箭头大小
                arrow_size = 10
                
                # 计算箭头顶点
                angle = math.atan2(dy, dx)
                arrow_x1 = x2 - arrow_size * math.cos(angle - math.pi/6)
                arrow_y1 = y2 - arrow_size * math.sin(angle - math.pi/6)
                arrow_x2 = x2 - arrow_size * math.cos(angle + math.pi/6)
                arrow_y2 = y2 - arrow_size * math.sin(angle + math.pi/6)
                
                # 绘制航线和箭头
                self.canvas.create_line(x1, y1, x2, y2, width=2, fill="#3498db")
                self.canvas.create_polygon(x2, y2, arrow_x1, arrow_y1, arrow_x2, arrow_y2, fill="#3498db")
                
                # 绘制人数标签（位于航线中间位置）
                mid_x = (x1 + x2) / 2
                mid_y = (y1 + y2) / 2
                
                # 根据箭头方向调整标签位置，避免遮挡
                label_x = mid_x + 15 * math.sin(angle)
                label_y = mid_y - 15 * math.cos(angle)
                
                self.canvas.create_oval(label_x-15, label_y-15, label_x+15, label_y+15, fill="white", outline="#2c3e50")
                self.canvas.create_text(label_x, label_y, text=str(passengers), font=("Arial", 10, "bold"))
        
        # 绘制机场
        for airport in self.airports:
            code, name, x, y = airport
            
            # 绘制机场点
            self.canvas.create_oval(x-10, y-10, x+10, y+10, fill="#e74c3c", outline="#c0392b")
            
            # 绘制机场名称和代码
            self.canvas.create_text(x, y-25, text=code, font=("Arial", 12, "bold"))
            self.canvas.create_text(x, y+25, text=name, font=("Arial", 10))
    
    def add_airport(self):
        # 创建添加机场对话框
        dialog = tk.Toplevel(self.root)
        dialog.title("添加机场")
        dialog.geometry("300x200")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 输入字段
        ttk.Label(dialog, text="三字码:").grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)
        code_entry = ttk.Entry(dialog)
        code_entry.grid(row=0, column=1, padx=10, pady=10)
        
        ttk.Label(dialog, text="名称:").grid(row=1, column=0, padx=10, pady=10, sticky=tk.W)
        name_entry = ttk.Entry(dialog)
        name_entry.grid(row=1, column=1, padx=10, pady=10)
        
        ttk.Label(dialog, text="X坐标:").grid(row=2, column=0, padx=10, pady=10, sticky=tk.W)
        x_entry = ttk.Entry(dialog)
        x_entry.grid(row=2, column=1, padx=10, pady=10)
        
        ttk.Label(dialog, text="Y坐标:").grid(row=3, column=0, padx=10, pady=10, sticky=tk.W)
        y_entry = ttk.Entry(dialog)
        y_entry.grid(row=3, column=1, padx=10, pady=10)
        
        # 确认按钮
        def add_airport_action():
            code = code_entry.get().strip().upper()
            name = name_entry.get().strip()
            
            try:
                x = int(x_entry.get())
                y = int(y_entry.get())
            except ValueError:
                messagebox.showerror("错误", "坐标必须是整数")
                return
            
            # 检查三字码是否已存在
            if any(a[0] == code for a in self.airports):
                messagebox.showerror("错误", f"三字码 {code} 已存在")
                return
            
            # 添加机场
            self.airports.append([code, name, x, y])
            self.draw_route_map()
            dialog.destroy()
        
        ttk.Button(dialog, text="添加", command=add_airport_action).grid(row=4, column=0, columnspan=2, pady=10)
    
    def add_route(self):
        # 创建添加航线对话框
        dialog = tk.Toplevel(self.root)
        dialog.title("添加航线")
        dialog.geometry("300x150")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 起点下拉菜单
        ttk.Label(dialog, text="起点:").grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)
        start_var = tk.StringVar()
        start_combo = ttk.Combobox(dialog, textvariable=start_var, values=[a[0] for a in self.airports])
        start_combo.grid(row=0, column=1, padx=10, pady=10)
        
        # 终点下拉菜单
        ttk.Label(dialog, text="终点:").grid(row=1, column=0, padx=10, pady=10, sticky=tk.W)
        end_var = tk.StringVar()
        end_combo = ttk.Combobox(dialog, textvariable=end_var, values=[a[0] for a in self.airports])
        end_combo.grid(row=1, column=1, padx=10, pady=10)
        
        # 人数输入
        ttk.Label(dialog, text="人数:").grid(row=2, column=0, padx=10, pady=10, sticky=tk.W)
        passengers_entry = ttk.Entry(dialog)
        passengers_entry.grid(row=2, column=1, padx=10, pady=10)
        
        # 确认按钮
        def add_route_action():
            start = start_var.get()
            end = end_var.get()
            
            try:
                passengers = int(passengers_entry.get())
            except ValueError:
                messagebox.showerror("错误", "人数必须是整数")
                return
            
            # 检查起点和终点是否相同
            if start == end:
                messagebox.showerror("错误", "起点和终点不能相同")
                return
            
            # 检查起点和终点是否存在
            if not any(a[0] == start for a in self.airports):
                messagebox.showerror("错误", f"起点 {start} 不存在")
                return
            
            if not any(a[0] == end for a in self.airports):
                messagebox.showerror("错误", f"终点 {end} 不存在")
                return
            
            # 检查航线是否已存在
            if any(r[0] == start and r[1] == end for r in self.routes):
                messagebox.showerror("错误", f"航线 {start} 到 {end} 已存在")
                return
            
            # 添加航线
            self.routes.append([start, end, passengers])
            self.draw_route_map()
            dialog.destroy()
        
        ttk.Button(dialog, text="添加", command=add_route_action).grid(row=3, column=0, columnspan=2, pady=10)
    
    def clear_all(self):
        # 确认对话框
        if messagebox.askyesno("确认", "确定要清除所有机场和航线吗？"):
            self.airports = []
            self.routes = []
            self.draw_route_map()

if __name__ == "__main__":
    root = tk.Tk()
    app = FlightRouteVisualizer(root)
    root.mainloop()    