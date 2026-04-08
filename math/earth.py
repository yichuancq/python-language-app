import tkinter as tk
from tkinter import ttk, messagebox
import requests
from datetime import datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import pandas as pd

class EarthquakeDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("全球地震数据看板")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)
        
        # 设置中文字体
        plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
        
        # API配置
        self.api_url = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson"
        
        # 创建UI
        self.create_widgets()
        
        # 初始化数据
        self.earthquake_data = []
        self.filtered_data = []
        self.current_sort_column = None
        self.sort_ascending = True
        
        # 加载数据
        self.load_data()
    
    def create_widgets(self):
        # 创建顶部菜单栏
        self.create_menu()
        
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建控制面板
        control_frame = ttk.LabelFrame(main_frame, text="控制面板", padding=10)
        control_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 刷新按钮
        ttk.Button(control_frame, text="刷新数据", command=self.load_data).pack(side=tk.LEFT, padx=(0, 10))
        
        # 最小震级筛选
        ttk.Label(control_frame, text="最小震级:").pack(side=tk.LEFT, padx=(10, 5))
        self.min_magnitude = tk.StringVar(value="0")
        ttk.Combobox(control_frame, textvariable=self.min_magnitude, values=["0", "1", "2", "3", "4", "5", "6", "7"], width=5).pack(side=tk.LEFT, padx=(0, 10))
        
        # 筛选按钮
        ttk.Button(control_frame, text="筛选", command=self.filter_data).pack(side=tk.LEFT, padx=(0, 10))
        
        # 清除筛选按钮
        ttk.Button(control_frame, text="清除筛选", command=self.clear_filter).pack(side=tk.LEFT)
        
        # 创建数据显示区域
        data_frame = ttk.Frame(main_frame)
        data_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建表格
        columns = ("时间", "地点", "震级", "深度(km)", "经度", "纬度")
        self.tree = ttk.Treeview(data_frame, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.tree.heading(col, text=col, command=lambda c=col: self.sort_column(c))
            self.tree.column(col, width=150, anchor=tk.CENTER)
        
        # 配置列宽
        self.tree.column("时间", width=200)
        self.tree.column("地点", width=300)
        
        # 添加滚动条
        scrollbar_y = ttk.Scrollbar(data_frame, orient=tk.VERTICAL, command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(data_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscroll=scrollbar_y.set, xscroll=scrollbar_x.set)
        
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # 绑定双击事件
        self.tree.bind("<Double-1>", self.on_tree_double_click)
        
        # 创建统计图表区域
        stats_frame = ttk.LabelFrame(main_frame, text="地震统计", padding=10)
        stats_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # 创建图表
        self.fig, (self.ax1, self.ax2) = plt.subplots(1, 2, figsize=(10, 4))
        self.canvas = FigureCanvasTkAgg(self.fig, master=stats_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def create_menu(self):
        menubar = tk.Menu(self.root)
        
        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="刷新数据", command=self.load_data, accelerator="F5")
        file_menu.add_separator()
        file_menu.add_command(label="导出数据", command=self.export_data)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        menubar.add_cascade(label="文件", menu=file_menu)
        
        # 视图菜单
        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_command(label="放大", command=self.zoom_in)
        view_menu.add_command(label="缩小", command=self.zoom_out)
        menubar.add_cascade(label="视图", menu=view_menu)
        
        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="关于", command=self.show_about)
        menubar.add_cascade(label="帮助", menu=help_menu)
        
        self.root.config(menu=menubar)
        
        # 绑定快捷键
        self.root.bind("<F5>", lambda event: self.load_data())
    
    def load_data(self):
        """从USGS API加载地震数据"""
        try:
            response = requests.get(self.api_url)
            if response.status_code == 200:
                data = response.json()
                self.process_data(data)
                self.update_treeview()
                self.update_charts()
                print("数据加载成功！")
                #messagebox.showinfo("成功", "数据加载成功！")
            else:
                messagebox.showerror("错误", f"API请求失败，状态码: {response.status_code}")
        except Exception as e:
            messagebox.showerror("错误", f"加载数据时出错: {str(e)}")
    
    def process_data(self, data):
        """处理API返回的数据"""
        self.earthquake_data = []
        
        for feature in data.get("features", []):
            properties = feature.get("properties", {})
            geometry = feature.get("geometry", {})
            
            # 提取所需信息
            magnitude = properties.get("mag", "N/A")
            place = properties.get("place", "未知地点")
            time = properties.get("time", 0)
            coordinates = geometry.get("coordinates", [])
            
            # 转换时间戳
            if time != 0:
                time = datetime.fromtimestamp(time / 1000).strftime("%Y-%m-%d %H:%M:%S")
            
            # 提取经纬度和深度
            if len(coordinates) >= 3:
                longitude, latitude, depth = coordinates[:3]
            else:
                longitude, latitude, depth = "N/A", "N/A", "N/A"
            
            # 添加到数据列表
            self.earthquake_data.append({
                "时间": time,
                "地点": place,
                "震级": magnitude,
                "深度(km)": depth,
                "经度": longitude,
                "纬度": latitude
            })
        
        # 默认按震级降序排序
        self.earthquake_data.sort(key=lambda x: x["震级"], reverse=True)
        self.filtered_data = self.earthquake_data.copy()
    
    def update_treeview(self):
        """更新表格显示"""
        # 清空表格
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 填充表格
        for data in self.filtered_data:
            values = (data["时间"], data["地点"], data["震级"], data["深度(km)"], data["经度"], data["纬度"])
            tag = ""
            
            # 根据震级设置不同的标签
            if isinstance(data["震级"], (int, float)):
                if data["震级"] >= 7:
                    tag = "major"
                elif data["震级"] >= 5:
                    tag = "moderate"
                elif data["震级"] >= 3:
                    tag = "minor"
            
            self.tree.insert("", tk.END, values=values, tags=(tag,))
        
        # 设置标签样式
        self.tree.tag_configure("major", foreground="red")
        self.tree.tag_configure("moderate", foreground="orange")
        self.tree.tag_configure("minor", foreground="blue")
    
    def update_charts(self):
        """更新统计图表"""
        # 清空图表
        self.ax1.clear()
        self.ax2.clear()
        
        if not self.filtered_data:
            self.canvas.draw()
            return
        
        # 提取震级数据
        magnitudes = [item["震级"] for item in self.filtered_data if isinstance(item["震级"], (int, float))]
        
        # 震级分布直方图
        if magnitudes:
            self.ax1.hist(magnitudes, bins=10, alpha=0.7, color='skyblue')
            self.ax1.set_title('地震震级分布')
            self.ax1.set_xlabel('震级')
            self.ax1.set_ylabel('数量')
            self.ax1.grid(True, linestyle='--', alpha=0.7)
        
        # 深度与震级散点图
        depth_mag_data = [
            (item["深度(km)"], item["震级"]) 
            for item in self.filtered_data 
            if isinstance(item["震级"], (int, float)) and isinstance(item["深度(km)"], (int, float))
        ]
        
        if depth_mag_data:
            depths, mags = zip(*depth_mag_data)
            self.ax2.scatter(mags, depths, alpha=0.7, color='green')
            self.ax2.set_title('震级与深度关系')
            self.ax2.set_xlabel('震级')
            self.ax2.set_ylabel('深度(km)')
            self.ax2.grid(True, linestyle='--', alpha=0.7)
            self.ax2.invert_yaxis()  # 深度越大，位置越低
        
        # 调整布局并绘制
        self.fig.tight_layout()
        self.canvas.draw()
    
    def filter_data(self):
        """根据最小震级筛选数据"""
        try:
            min_mag = float(self.min_magnitude.get())
            self.filtered_data = [
                item for item in self.earthquake_data 
                if isinstance(item["震级"], (int, float)) and item["震级"] >= min_mag
            ]
            self.update_treeview()
            self.update_charts()
        except ValueError:
            messagebox.showerror("错误", "请输入有效的最小震级值！")
    
    def clear_filter(self):
        """清除筛选，显示所有数据"""
        self.min_magnitude.set("0")
        self.filtered_data = self.earthquake_data.copy()
        self.update_treeview()
        self.update_charts()
    
    def sort_column(self, column):
        """按列排序"""
        # 如果点击同一列，则切换排序方向
        if self.current_sort_column == column:
            self.sort_ascending = not self.sort_ascending
        else:
            self.current_sort_column = column
            self.sort_ascending = True
        
        # 排序数据
        self.filtered_data.sort(
            key=lambda x: x[column], 
            reverse=not self.sort_ascending
        )
        
        # 更新表格
        self.update_treeview()
    
    def on_tree_double_click(self, event):
        """表格双击事件处理"""
        item = self.tree.selection()
        if item:
            data = self.tree.item(item[0])["values"]
            if data:
                # 创建详情窗口
                detail_window = tk.Toplevel(self.root)
                detail_window.title("地震详情")
                detail_window.geometry("400x300")
                detail_window.resizable(False, False)
                
                # 创建详情内容
                ttk.Label(detail_window, text="地震详情", font=("SimHei", 14, "bold")).pack(pady=10)
                
                info_frame = ttk.Frame(detail_window, padding=10)
                info_frame.pack(fill=tk.BOTH, expand=True)
                
                labels = ["时间:", "地点:", "震级:", "深度:", "经度:", "纬度:"]
                for i, label in enumerate(labels):
                    ttk.Label(info_frame, text=label, font=("SimHei", 10, "bold")).grid(row=i, column=0, sticky=tk.W, pady=5)
                    ttk.Label(info_frame, text=data[i], font=("SimHei", 10)).grid(row=i, column=1, sticky=tk.W, pady=5)
    
    def export_data(self):
        """导出数据到CSV文件"""
        if not self.filtered_data:
            messagebox.showinfo("提示", "没有数据可导出！")
            return
        
        try:
            from tkinter import filedialog
            file_path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV文件", "*.csv"), ("所有文件", "*.*")]
            )
            
            if file_path:
                # 转换数据为DataFrame
                df = pd.DataFrame(self.filtered_data)
                
                # 导出到CSV
                df.to_csv(file_path, index=False, encoding="utf-8-sig")
                messagebox.showinfo("成功", f"数据已导出到: {file_path}")
        except Exception as e:
            messagebox.showerror("错误", f"导出数据时出错: {str(e)}")
    
    def zoom_in(self):
        """放大表格字体"""
        current_font = self.tree.cget("font")
        if not current_font:
            current_font = ("SimHei", 10)
        elif isinstance(current_font, tuple):
            if len(current_font) >= 2 and isinstance(current_font[1], int):
                size = current_font[1] + 1
                self.tree.configure(font=("SimHei", size))
    
    def zoom_out(self):
        """缩小表格字体"""
        current_font = self.tree.cget("font")
        if not current_font:
            current_font = ("SimHei", 10)
        elif isinstance(current_font, tuple):
            if len(current_font) >= 2 and isinstance(current_font[1], int) and current_font[1] > 6:
                size = current_font[1] - 1
                self.tree.configure(font=("SimHei", size))
    
    def show_about(self):
        """显示关于对话框"""
        messagebox.showinfo(
            "关于", 
            "全球地震数据看板\n\n"
            "版本: 1.0\n"
            "作者: yichuan\n"
            "数据来源: USGS Earthquake API\n\n"
            "此应用程序显示全球最新地震数据，"
            "包括地震时间、地点、震级和深度等信息。"
        )

if __name__ == "__main__":
    root = tk.Tk()
    app = EarthquakeDashboard(root)
    root.mainloop()    