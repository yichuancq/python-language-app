import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import requests
import json
from datetime import datetime
import threading
import os
import matplotlib
matplotlib.use("TkAgg")  # 使用Tkinter后端
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import numpy as np
from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties

# 数据库配置
DB_NAME = "earthquakes.db"
TABLE_NAME = "earthquakes"

# 分页配置
ITEMS_PER_PAGE = 50

# API配置
USGS_API_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_week.geojson"

# 地图缓存
map_cache = {}

# 设置中文字体
try:
    matplotlib.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
    matplotlib.rcParams["axes.unicode_minus"] = False  # 正确显示负号
except:
    print("无法设置中文字体，地图中的中文可能显示为方块")

class EarthquakeManager:
    def __init__(self, root):
        self.root = root
        self.root.title("全球地震数据管理系统")
        self.root.geometry("1200x700")
        self.root.minsize(1000, 600)
        
        # 设置样式
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # 配置表格样式
        self.style.configure("Treeview",
            background="#f0f0f0",
            foreground="black",
            rowheight=25,
            fieldbackground="#f0f0f0",
            font=('SimHei', 10)
        )
        self.style.configure("Treeview.Heading",
            font=('SimHei', 10, 'bold'),
            background="#d0d0d0",
            foreground="black"
        )
        self.style.map("Treeview",
            background=[('selected', '#a6c9e2')]
        )
        
        # 初始化数据库
        self.conn = sqlite3.connect(DB_NAME)
        self.create_table()
        
        # 当前页码
        self.current_page = 1
        self.total_pages = 1
        self.total_records = 0
        
        # 创建UI组件
        self.create_widgets()
        
        # 启动时加载数据库数据
        self.load_from_database()
    
    def create_table(self):
        """创建数据库表"""
        query = '''
        CREATE TABLE IF NOT EXISTS {} (
            id INTEGER PRIMARY KEY,
            time TEXT,
            place TEXT,
            magnitude REAL,
            depth REAL,
            longitude REAL,
            latitude REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        '''.format(TABLE_NAME)
        with self.conn:
            self.conn.execute(query)
    
    def create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding=15)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 顶部操作栏
        self.toolbar = ttk.Frame(main_frame, padding=10)
        self.toolbar.pack(fill=tk.X, pady=(0, 10))
        
        # 美化按钮
        self.style.configure("TButton",
            font=('SimHei', 10),
            padding=5,
            background="#e0e0e0",
            relief=tk.RAISED
        )
        self.style.map("TButton",
            background=[('active', '#d0d0d0'), ('pressed', '#c0c0c0')]
        )
        
        ttk.Button(self.toolbar, text="同步数据", command=self.sync_data).pack(side=tk.LEFT, padx=5)
        ttk.Button(self.toolbar, text="导出数据", command=self.export_data).pack(side=tk.LEFT, padx=5)
        
        # 搜索框 - 美化
        self.search_frame = ttk.LabelFrame(main_frame, text="搜索", padding=10)
        self.search_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(self.search_frame, text="地点关键词:", font=('SimHei', 10)).pack(side=tk.LEFT, padx=(0, 5))
        
        # 美化搜索框
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(self.search_frame, textvariable=self.search_var, width=30, font=('SimHei', 10))
        self.search_entry.pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(self.search_frame, text="搜索", command=self.search_data).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(self.search_frame, text="重置", command=self.reset_search).pack(side=tk.LEFT)
        
        # 数据表格
        self.tree_frame = ttk.Frame(main_frame, padding=10)
        self.tree_frame.pack(fill=tk.BOTH, expand=True)
        
        self.tree = ttk.Treeview(self.tree_frame, columns=(
            "id", "time", "place", "magnitude", "depth", "longitude", "latitude"
        ), show="headings", height=18)
        
        # 表格列配置
        self.tree.heading("id", text="ID")
        self.tree.heading("time", text="时间")
        self.tree.heading("place", text="地点")
        self.tree.heading("magnitude", text="震级")
        self.tree.heading("depth", text="深度(km)")
        self.tree.heading("longitude", text="经度")
        self.tree.heading("latitude", text="纬度")
        
        self.tree.column("id", width=50, anchor=tk.CENTER)
        self.tree.column("time", width=150, anchor=tk.W)
        self.tree.column("place", width=300, anchor=tk.W)
        self.tree.column("magnitude", width=80, anchor=tk.CENTER)
        self.tree.column("depth", width=80, anchor=tk.CENTER)
        self.tree.column("longitude", width=100, anchor=tk.CENTER)
        self.tree.column("latitude", width=100, anchor=tk.CENTER)
        
        self.tree.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
        
        self.scrollbar = ttk.Scrollbar(self.tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.scrollbar.set)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 绑定地点列点击事件
        self.tree.bind("<Button-1>", self.on_tree_click)
        
        # 绑定鼠标悬停事件 - 仅针对地点列
        self.tree.bind("<Motion>", self.on_tree_motion)
        self.tree.bind("<Leave>", self.on_tree_leave)
        
        # 分页控制
        self.pagination_frame = ttk.Frame(main_frame, padding=10)
        self.pagination_frame.pack(fill=tk.X)
        
        self.prev_button = ttk.Button(self.pagination_frame, text="上一页", command=self.prev_page)
        self.prev_button.pack(side=tk.LEFT, padx=5)
        
        self.page_label = ttk.Label(self.pagination_frame, text="第 1 页，共 1 页", font=('SimHei', 10))
        self.page_label.pack(side=tk.LEFT, padx=10)
        
        self.next_button = ttk.Button(self.pagination_frame, text="下一页", command=self.next_page)
        self.next_button.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(self.pagination_frame, text="跳转到:", font=('SimHei', 10)).pack(side=tk.LEFT, padx=(20, 5))
        
        self.page_var = tk.StringVar(value="1")
        self.page_entry = ttk.Entry(self.pagination_frame, textvariable=self.page_var, width=5, font=('SimHei', 10))
        self.page_entry.pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(self.pagination_frame, text="确定", command=self.goto_page).pack(side=tk.LEFT)
        
        # 状态栏
        self.status_var = tk.StringVar(value="就绪")
        self.status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W, padding=(10, 5))
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def load_from_database(self, page=1, search_text=""):
        """从数据库加载数据"""
        try:
            self.current_page = page
            
            # 获取总记录数
            count_query = f"SELECT COUNT(*) FROM {TABLE_NAME}"
            if search_text:
                count_query += f" WHERE place LIKE '%{search_text}%'"
            
            with self.conn:
                cursor = self.conn.execute(count_query)
                self.total_records = cursor.fetchone()[0]
            
            # 计算总页数
            self.total_pages = max(1, (self.total_records + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE)
            
            # 调整当前页
            if self.current_page > self.total_pages:
                self.current_page = self.total_pages
            
            # 清空表格
            self.clear_table()
            
            # 查询当前页数据
            offset = (self.current_page - 1) * ITEMS_PER_PAGE
            query = f"SELECT * FROM {TABLE_NAME}"
            
            if search_text:
                query += f" WHERE place LIKE '%{search_text}%'"
            
            query += f" ORDER BY created_at DESC LIMIT {ITEMS_PER_PAGE} OFFSET {offset}"
            
            with self.conn:
                cursor = self.conn.execute(query)
                for row in cursor.fetchall():
                    # 根据震级设置不同的标签
                    tag = ""
                    if isinstance(row[3], (int, float)):
                        if row[3] >= 7:
                            tag = "major"
                        elif row[3] >= 5:
                            tag = "moderate"
                        elif row[3] >= 3:
                            tag = "minor"
                    
                    place_value = row[2] if row[2] else ""
                    values = (row[0], row[1], place_value, row[3], row[4], row[5], row[6])
                    
                    # 只给地点列添加超链接标签
                    tags = [tag]
                    if place_value:
                        tags.append("hyperlink")
                    
                    self.tree.insert("", tk.END, values=values, tags=tags)
            
            # 设置标签样式
            self.tree.tag_configure("major", foreground="red")
            self.tree.tag_configure("moderate", foreground="orange")
            self.tree.tag_configure("minor", foreground="blue")
            self.tree.tag_configure("hyperlink", foreground="blue", font=('SimHei', 10, 'underline'))
            self.tree.tag_configure("hyperlink_hover", foreground="darkblue", font=('SimHei', 10, 'underline', 'bold'))
            
            # 更新分页信息
            self.update_pagination()
            
            # 更新状态栏
            self.status_var.set(f"共 {self.total_records} 条记录")
            
        except Exception as e:
            messagebox.showerror("错误", f"加载数据失败: {str(e)}")
    
    def on_tree_motion(self, event):
        """处理表格鼠标移动事件 - 用于悬停效果"""
        region = self.tree.identify_region(event.x, event.y)
        if region == "cell":
            # 获取鼠标位置的行和列
            item = self.tree.identify_row(event.y)
            column = self.tree.identify_column(event.x)
            
            # 如果是地点列
            if column == "#3":
                # 设置悬停样式
                self.tree.item(item, tags=("hyperlink_hover",))
                self.tree.config(cursor="hand2")  # 改变鼠标指针样式
                return
        
        # 恢复默认样式
        self.reset_tree_hyperlink_styles()
    
    def on_tree_leave(self, event):
        """处理鼠标离开表格事件"""
        self.reset_tree_hyperlink_styles()
    
    def reset_tree_hyperlink_styles(self):
        """重置表格中超链接的样式"""
        for item in self.tree.get_children():
            tags = self.tree.item(item, "tags")
            if "hyperlink_hover" in tags:
                new_tags = [tag for tag in tags if tag != "hyperlink_hover"]
                if "major" not in new_tags and "moderate" not in new_tags and "minor" not in new_tags:
                    new_tags.append("hyperlink")
                self.tree.item(item, tags=new_tags)
        self.tree.config(cursor="")  # 恢复默认鼠标指针样式
    
    def on_tree_click(self, event):
        """处理表格点击事件"""
        region = self.tree.identify_region(event.x, event.y)
        if region == "cell":
            # 获取点击的行和列
            item = self.tree.identify_row(event.y)
            column = self.tree.identify_column(event.x)
            
            # 如果点击的是地点列
            if column == "#3":  # 地点列是第三列
                # 获取经纬度信息
                values = self.tree.item(item, "values")
                if len(values) >= 7:
                    longitude = values[5]
                    latitude = values[6]
                    place = values[2]
                    # 确保magnitude是数值类型
                    try:
                        magnitude = float(values[3]) if values[3] is not None else 0
                    except (ValueError, TypeError):
                        magnitude = 0
                        messagebox.showwarning("警告", "震级数据无效，使用默认值")
                    
                    depth = values[4]
                    
                    # 打开地图窗口
                    if longitude != "N/A" and latitude != "N/A":
                        self.open_map_window(place, float(longitude), float(latitude), magnitude, depth)
    
    def open_map_window(self, place, longitude, latitude, magnitude, depth):
        """异步打开地图窗口"""
        # 创建地图窗口
        map_window = tk.Toplevel(self.root)
        map_window.title(f"{place} 地震位置地图")
        map_window.geometry("1000x700")
        map_window.resizable(True, True)
        
        # 创建地图框架
        map_frame = ttk.Frame(map_window)
        map_frame.pack(fill=tk.BOTH, expand=True)
        
        # 地图信息面板
        info_frame = ttk.LabelFrame(map_frame, text="地震信息", padding=10)
        info_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(info_frame, text=f"地点: {place}", font=('SimHei', 10)).grid(row=0, column=0, sticky=tk.W, pady=2)
        ttk.Label(info_frame, text=f"震级: {magnitude}", font=('SimHei', 10)).grid(row=0, column=1, sticky=tk.W, padx=20, pady=2)
        ttk.Label(info_frame, text=f"深度: {depth} km", font=('SimHei', 10)).grid(row=0, column=2, sticky=tk.W, padx=20, pady=2)
        ttk.Label(info_frame, text=f"经纬度: {longitude}, {latitude}", font=('SimHei', 10)).grid(row=1, column=0, sticky=tk.W, pady=2)
        
        # 创建地图容器
        map_container = ttk.Frame(map_frame)
        map_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 创建加载提示
        loading_label = ttk.Label(map_container, text="地图加载中...", font=('SimHei', 14))
        loading_label.pack(pady=30)
        
        progress_var = tk.DoubleVar()
        progress_bar = ttk.Progressbar(map_container, variable=progress_var, mode='indeterminate', length=400)
        progress_bar.pack(pady=10)
        progress_bar.start()
        
        # 存储地图容器的引用
        map_window.map_container = map_container
        map_window.loading_label = loading_label
        map_window.progress_bar = progress_bar
        
        # 图层选择按钮 - 默认选择地形地图
        layer_frame = ttk.Frame(map_window)
        layer_frame.pack(side=tk.BOTTOM, pady=10)
        
        ttk.Label(layer_frame, text="地图图层:", font=('SimHei', 10)).pack(side=tk.LEFT, padx=(0, 5))
        
        layer_var = tk.StringVar(value="terrain")
        map_window.layer_var = layer_var
        
        def update_layer():
            # 移除现有地图
            for widget in map_container.winfo_children():
                widget.destroy()
            
            # 显示加载状态
            loading_label = ttk.Label(map_container, text="地图加载中...", font=('SimHei', 14))
            loading_label.pack(pady=30)
            
            progress_bar = ttk.Progressbar(map_container, variable=progress_var, mode='indeterminate', length=400)
            progress_bar.pack(pady=10)
            progress_bar.start()
            
            map_window.loading_label = loading_label
            map_window.progress_bar = progress_bar
            
            # 在新线程中创建地图
            threading.Thread(target=self._create_map_thread, args=(map_window, place, longitude, latitude, magnitude, depth, layer_var.get()), daemon=True).start()
        
        ttk.Radiobutton(layer_frame, text="标准地图", variable=layer_var, value="standard", 
                      command=update_layer).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(layer_frame, text="地形地图", variable=layer_var, value="terrain", 
                      command=update_layer).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(layer_frame, text="政治地图", variable=layer_var, value="political", 
                      command=update_layer).pack(side=tk.LEFT, padx=5)
        
        # 在新线程中创建地图
        threading.Thread(target=self._create_map_thread, args=(map_window, place, longitude, latitude, magnitude, depth, "terrain"), daemon=True).start()
    
    def _create_map_thread(self, map_window, place, longitude, latitude, magnitude, depth, layer):
        """在后台线程中创建地图"""
        try:
            # 确保magnitude是数值类型
            try:
                magnitude = float(magnitude)
            except (ValueError, TypeError):
                magnitude = 0
                messagebox.showwarning("警告", "震级数据无效，使用默认值")
            
            # 检查是否有缓存的地图
            cache_key = f"{place}_{longitude}_{latitude}_{magnitude}_{depth}_{layer}"
            if cache_key in map_cache:
                fig = map_cache[cache_key]
            else:
                # 创建图形和坐标轴
                fig = Figure(figsize=(10, 7), dpi=100)
                
                # 根据图层选择不同的投影和特征
                ax = fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
                
                if layer == "terrain":
                    ax.add_feature(cfeature.LAND, color='#f5f5f5')
                    ax.add_feature(cfeature.OCEAN, color='#a8d5ff')
                    ax.add_feature(cfeature.COASTLINE, linewidth=0.5)
                    ax.add_feature(cfeature.BORDERS, linestyle=':')
                    ax.add_feature(cfeature.LAKES, alpha=0.5)
                    ax.add_feature(cfeature.RIVERS)
                    ax.add_feature(cfeature.STATES, linewidth=0.3)
                    ax.stock_img()  # 添加地形图像
                elif layer == "political":
                    ax.add_feature(cfeature.LAND, color='#f5f5f5')
                    ax.add_feature(cfeature.OCEAN, color='#a8d5ff')
                    ax.add_feature(cfeature.COASTLINE, linewidth=0.5)
                    ax.add_feature(cfeature.BORDERS, linestyle='-', linewidth=1)
                    ax.add_feature(cfeature.LAKES, alpha=0.5)
                    ax.add_feature(cfeature.RIVERS)
                    ax.add_feature(cfeature.STATES, linewidth=0.3)
                else:  # standard
                    ax.add_feature(cfeature.LAND, color='#f5f5f5')
                    ax.add_feature(cfeature.OCEAN, color='#a8d5ff')
                    ax.add_feature(cfeature.COASTLINE, linewidth=0.5)
                    ax.add_feature(cfeature.BORDERS, linestyle=':')
                    ax.add_feature(cfeature.LAKES, alpha=0.5)
                
                # 设置地图范围，以震中为中心，放大显示
                padding = max(5, magnitude * 1.5)  # 根据震级调整显示范围
                ax.set_extent([longitude - padding, longitude + padding, 
                              latitude - padding, latitude + padding], crs=ccrs.PlateCarree())
                
                # 添加网格线
                ax.gridlines(draw_labels=True, dms=True, x_inline=False, y_inline=False)
                
                # 绘制震中位置
                color_map = plt.cm.Reds  # 颜色映射
                normalized_magnitude = (magnitude - 3) / (9 - 3)  # 假设震级范围3-9
                normalized_magnitude = max(0, min(1, normalized_magnitude))  # 确保在0-1范围内
                
                # 绘制震中标记
                scatter = ax.scatter(
                    longitude, latitude, 
                    s=magnitude * 20,  # 震级越大，标记越大
                    c=[color_map(normalized_magnitude)], 
                    edgecolors='black', 
                    linewidth=1,
                    transform=ccrs.PlateCarree(),
                    zorder=5  # 确保标记显示在最上层
                )
                
                # 添加震中标签
                ax.annotate(
                    f"{place}\n震级: {magnitude}\n深度: {depth} km",
                    xy=(longitude, latitude),
                    xytext=(10, 30),
                    textcoords="offset points",
                    bbox=dict(boxstyle="round,pad=0.5", fc="white", ec="black", alpha=0.8),
                    arrowprops=dict(arrowstyle="->", connectionstyle="arc3,rad=0"),
                    fontsize=10,
                    zorder=6
                )
                
                # 添加标题
                ax.set_title(f"{place} 地震位置地图", fontsize=14)
                
                # 创建图例
                magnitudes = [4, 6, 8]
                labels = [f"{mag}级" for mag in magnitudes]
                handles = [plt.Line2D([0], [0], marker='o', color='w', markerfacecolor='red', 
                                     markersize=mag * 2, alpha=0.7, markeredgecolor='black') for mag in magnitudes]
                ax.legend(handles, labels, title="震级图例", loc='lower right')
                
                # 缓存地图
                map_cache[cache_key] = fig
            
            # 在主线程中更新UI
            self.root.after(0, self._update_map_ui, map_window, fig)
            
        except Exception as e:
            # 在主线程中显示错误
            self.root.after(0, lambda: messagebox.showerror("错误", f"创建地图失败: {str(e)}"))
            self.root.after(0, lambda: map_window.destroy())
    
    def _update_map_ui(self, map_window, fig):
        """在主线程中更新地图UI"""
        # 移除加载状态
        map_window.loading_label.destroy()
        map_window.progress_bar.destroy()
        
        # 显示地图
        canvas = FigureCanvasTkAgg(fig, map_window.map_container)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def clear_table(self):
        """清空表格数据"""
        for item in self.tree.get_children():
            self.tree.delete(item)
    
    def update_pagination(self):
        """更新分页信息和按钮状态"""
        self.page_label.config(text=f"第 {self.current_page} 页，共 {self.total_pages} 页")
        
        # 更新按钮状态
        self.prev_button.config(state=tk.NORMAL if self.current_page > 1 else tk.DISABLED)
        self.next_button.config(state=tk.NORMAL if self.current_page < self.total_pages else tk.DISABLED)
    
    def prev_page(self):
        """上一页"""
        if self.current_page > 1:
            self.current_page -= 1
            self.load_from_database(self.current_page, self.search_var.get())
    
    def next_page(self):
        """下一页"""
        if self.current_page < self.total_pages:
            self.current_page += 1
            self.load_from_database(self.current_page, self.search_var.get())
    
    def goto_page(self):
        """跳转到指定页"""
        try:
            page = int(self.page_var.get())
            if 1 <= page <= self.total_pages:
                self.current_page = page
                self.load_from_database(self.current_page, self.search_var.get())
            else:
                messagebox.showwarning("警告", f"请输入1到{self.total_pages}之间的页码")
        except ValueError:
            messagebox.showwarning("警告", "请输入有效的页码")
    
    def search_data(self):
        """搜索数据"""
        search_text = self.search_var.get().strip()
        self.load_from_database(1, search_text)
    
    def reset_search(self):
        """重置搜索"""
        self.search_var.set("")
        self.load_from_database()
    
    def sync_data(self):
        """同步最新地震数据"""
        # 显示进度窗口
        progress_window = tk.Toplevel(self.root)
        progress_window.title("同步数据")
        progress_window.geometry("400x150")
        progress_window.resizable(False, False)
        progress_window.transient(self.root)
        progress_window.grab_set()
        
        ttk.Label(progress_window, text="正在从USGS获取最新地震数据...", font=('SimHei', 10)).pack(pady=20)
        
        progress_var = tk.DoubleVar()
        progress_bar = ttk.Progressbar(progress_window, variable=progress_var, maximum=100, length=300)
        progress_bar.pack(pady=10)
        
        status_var = tk.StringVar(value="准备中...")
        ttk.Label(progress_window, textvariable=status_var, font=('SimHei', 10)).pack(pady=5)
        
        def update_progress(percent, status):
            progress_var.set(percent)
            status_var.set(status)
            progress_window.update_idletasks()
        
        def fetch_data():
            try:
                update_progress(10, "正在连接USGS API...")
                response = requests.get(USGS_API_URL)
                if response.status_code != 200:
                    messagebox.showerror("错误", f"获取数据失败，状态码: {response.status_code}")
                    progress_window.destroy()
                    return
                
                update_progress(30, "正在解析数据...")
                data = response.json()
                features = data.get('features', [])
                
                if not features:
                    messagebox.showinfo("提示", "没有找到新的地震数据")
                    progress_window.destroy()
                    return
                
                total = len(features)
                inserted = 0
                skipped = 0
                
                update_progress(40, "正在更新数据库...")
                
                with self.conn:
                    # 检查是否有新数据
                    for i, feature in enumerate(features):
                        update_progress(40 + int(40 * i / total), f"正在处理 {i+1}/{total}...")
                        
                        properties = feature.get('properties', {})
                        geometry = feature.get('geometry', {})
                        
                        place = properties.get('place', '')
                        magnitude = properties.get('mag', 0)
                        time = datetime.fromtimestamp(properties.get('time', 0) / 1000).strftime('%Y-%m-%d %H:%M:%S')
                        
                        coordinates = geometry.get('coordinates', [])
                        if len(coordinates) >= 3:
                            longitude, latitude, depth = coordinates[0], coordinates[1], coordinates[2]
                        else:
                            longitude, latitude, depth = 0, 0, 0
                        
                        # 检查是否已经存在
                        cursor = self.conn.execute(
                            f"SELECT id FROM {TABLE_NAME} WHERE time = ? AND place = ? AND magnitude = ?",
                            (time, place, magnitude)
                        )
                        
                        if cursor.fetchone():
                            skipped += 1
                            continue
                        
                        # 插入新记录
                        self.conn.execute(
                            f"INSERT INTO {TABLE_NAME} (time, place, magnitude, depth, longitude, latitude) VALUES (?, ?, ?, ?, ?, ?)",
                            (time, place, magnitude, depth, longitude, latitude)
                        )
                        inserted += 1
                
                update_progress(90, "刷新数据显示...")
                self.load_from_database()
                
                update_progress(100, "完成!")
                progress_window.after(1000, progress_window.destroy)
                
                messagebox.showinfo("成功", f"数据同步完成!\n新增: {inserted} 条记录\n已存在: {skipped} 条记录")
                
            except Exception as e:
                messagebox.showerror("错误", f"同步数据失败: {str(e)}")
                progress_window.destroy()
        
        # 在新线程中执行数据获取
        threading.Thread(target=fetch_data, daemon=True).start()
    
    def export_data(self):
        """导出数据到CSV文件"""
        try:
            file_path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
                title="保存文件"
            )
            
            if not file_path:
                return
            
            with self.conn:
                cursor = self.conn.execute(f"SELECT * FROM {TABLE_NAME}")
                rows = cursor.fetchall()
                headers = [description[0] for description in cursor.description]
            
            if not rows:
                messagebox.showinfo("提示", "没有数据可导出")
                return
            
            with open(file_path, 'w', encoding='utf-8', newline='') as f:
                # 写入表头
                f.write(','.join(headers) + '\n')
                
                # 写入数据
                for row in rows:
                    # 处理可能包含逗号的字段
                    row_data = []
                    for value in row:
                        if isinstance(value, str) and ',' in value:
                            row_data.append(f'"{value}"')
                        else:
                            row_data.append(str(value) if value is not None else '')
                    
                    f.write(','.join(row_data) + '\n')
            
            messagebox.showinfo("成功", f"数据已成功导出到 {file_path}")
            
        except Exception as e:
            messagebox.showerror("错误", f"导出数据失败: {str(e)}")

if __name__ == "__main__":
    root = tk.Tk()
    # 确保中文显示正常
    root.option_add("*Font", "SimHei 10")
    app = EarthquakeManager(root)
    root.mainloop()    