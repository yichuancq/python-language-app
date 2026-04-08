# 使用 ttk.Notebook 创建了三个标签页，分别显示地震数据表格、统计图表和地震地图
# 每个标签页专注于特定类型的信息，提高了用户体验
# 保留了原有的所有功能，包括数据筛选、排序、导出和详情查看
# 地图和统计图表会在数据加载后自动更新
# 添加了菜单项，可以快速切换不同的标签页
import tkinter as tk
from tkinter import ttk, messagebox
import requests
from datetime import datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import pandas as pd
# 添加地图支持 (使用 cartopy 替代 basemap)
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import numpy as np

class EarthquakeDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("全球地震数据看板")
        self.root.geometry("1200x900")
        self.root.minsize(1000, 800)
        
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
        
        # 创建标签页控件
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # 创建三个标签页
        self.tab_data = ttk.Frame(self.notebook)
        self.tab_stats = ttk.Frame(self.notebook)
        self.tab_map = ttk.Frame(self.notebook)
        
        # 添加标签页到Notebook
        self.notebook.add(self.tab_data, text="地震数据")
        self.notebook.add(self.tab_stats, text="统计图表")
        self.notebook.add(self.tab_map, text="地震地图")
        
        # 创建数据表格
        self.create_data_table()
        
        # 创建统计图表
        self.create_stats_charts()
        
        # 初始化地图
        self.init_map()
    
    def create_data_table(self):
        """创建数据表格"""
        # 创建表格
        columns = ("时间", "地点", "震级", "深度(km)", "经度", "纬度")
        self.tree = ttk.Treeview(self.tab_data, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.tree.heading(col, text=col, command=lambda c=col: self.sort_column(c))
            self.tree.column(col, width=150, anchor=tk.CENTER)
        
        # 配置列宽
        self.tree.column("时间", width=200)
        self.tree.column("地点", width=300)
        
        # 添加滚动条
        scrollbar_y = ttk.Scrollbar(self.tab_data, orient=tk.VERTICAL, command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(self.tab_data, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscroll=scrollbar_y.set, xscroll=scrollbar_x.set)
        
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # 绑定双击事件
        self.tree.bind("<Double-1>", self.on_tree_double_click)
    
    def create_stats_charts(self):
        """创建统计图表"""
        stats_frame = ttk.Frame(self.tab_stats, padding=10)
        stats_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建图表
        self.fig, (self.ax1, self.ax2) = plt.subplots(1, 2, figsize=(10, 4))
        self.canvas = FigureCanvasTkAgg(self.fig, master=stats_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def init_map(self):
        """初始化地图"""
        map_frame = ttk.Frame(self.tab_map, padding=10)
        map_frame.pack(fill=tk.BOTH, expand=True)
        
        self.map_fig = plt.figure(figsize=(10, 5))
        self.map_canvas = FigureCanvasTkAgg(self.map_fig, master=map_frame)
        self.map_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # 创建基础地图
        self.ax_map = self.map_fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
        self.ax_map.set_global()
        
        # 添加地理特征
        self.ax_map.add_feature(cfeature.COASTLINE)
        self.ax_map.add_feature(cfeature.BORDERS, linestyle=':')
        self.ax_map.add_feature(cfeature.OCEAN, color='lightblue')
        self.ax_map.add_feature(cfeature.LAND, color='lightgreen')
        self.ax_map.add_feature(cfeature.LAKES, color='lightblue', alpha=0.5)
        self.ax_map.add_feature(cfeature.RIVERS)
        
        # 添加网格线
        self.ax_map.gridlines(draw_labels=True, dms=True, x_inline=False, y_inline=False)
        
        self.map_canvas.draw()
    
    # def update_map(self):
    #     """更新地图显示，标注最新的10条地震数据"""
    #     self.ax_map.clear()
        
    #     # 创建基础地图
    #     self.ax_map = self.map_fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
    #     self.ax_map.set_global()
        
    #     # 添加地理特征
    #     self.ax_map.add_feature(cfeature.COASTLINE)
    #     self.ax_map.add_feature(cfeature.BORDERS, linestyle=':')
    #     self.ax_map.add_feature(cfeature.OCEAN, color='lightblue')
    #     self.ax_map.add_feature(cfeature.LAND, color='lightgreen')
    #     self.ax_map.add_feature(cfeature.LAKES, color='lightblue', alpha=0.5)
    #     self.ax_map.add_feature(cfeature.RIVERS)
        
    #     # 添加网格线
    #     self.ax_map.gridlines(draw_labels=True, dms=True, x_inline=False, y_inline=False)
        
    #     # 获取最新的10条数据
    #     latest_data = self.earthquake_data[:10] if len(self.earthquake_data) > 0 else []
        
    #     if not latest_data:
    #         self.map_canvas.draw()
    #         return
        
    #     # 提取经纬度和震级
    #     lons = []
    #     lats = []
    #     mags = []
        
    #     for data in latest_data:
    #         lon = data["经度"]
    #         lat = data["纬度"]
    #         mag = data["震级"]
            
    #         if isinstance(lon, (int, float)) and isinstance(lat, (int, float)) and isinstance(mag, (int, float)):
    #             lons.append(lon)
    #             lats.append(lat)
    #             mags.append(mag)
        
    #     if not lons:
    #         self.map_canvas.draw()
    #         return
        
    #     # 确定震级大小范围
    #     if mags:
    #         min_mag = min(mags)
    #         max_mag = max(mags)
    #     else:
    #         min_mag = 0
    #         max_mag = 1
        
    #     # 绘制地震点
    #     scatter = self.ax_map.scatter(
    #         lons, lats, 
    #         s=[(mag - min_mag + 1) * 10 for mag in mags], 
    #         c=mags, cmap='Reds', alpha=0.7, edgecolors='k', linewidths=1,
    #         transform=ccrs.PlateCarree()
    #     )
        
    #     # 添加颜色条
    #     cbar = plt.colorbar(scatter, ax=self.ax_map, orientation='horizontal', pad=0.05)
    #     cbar.set_label('震级')
        
    #     # 添加标题
    #     self.ax_map.set_title('最近10次地震位置分布')
        
    #     # 为每个点添加标签
    #     for i, (lon, lat, mag, place) in enumerate(zip(lons, lats, mags, [data["地点"] for data in latest_data])):
    #         # 缩短地点名称
    #         short_place = place if len(place) < 15 else place[:15] + "..."
    #         self.ax_map.annotate(
    #             f"M{mag:.1f}\n{short_place}", 
    #             (lon, lat), 
    #             textcoords="offset points", 
    #             xytext=(0,5), 
    #             ha='center',
    #             fontsize=8,
    #             transform=ccrs.PlateCarree()
    #         )
        
    #     self.map_canvas.draw()
    def update_map(self):
        """更新地图显示，标注最新的10条地震数据"""
        self.ax_map.clear()
        
        # 创建基础地图
        self.ax_map = self.map_fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
        self.ax_map.set_global()
        
        # 添加地理特征
        self.ax_map.add_feature(cfeature.COASTLINE)
        self.ax_map.add_feature(cfeature.BORDERS, linestyle=':')
        self.ax_map.add_feature(cfeature.OCEAN, color='lightblue')
        self.ax_map.add_feature(cfeature.LAND, color='lightgreen')
        self.ax_map.add_feature(cfeature.LAKES, color='lightblue', alpha=0.5)
        self.ax_map.add_feature(cfeature.RIVERS)
        
        # 添加网格线
        self.ax_map.gridlines(draw_labels=True, dms=True, x_inline=False, y_inline=False)
        
        # 获取最新的10条数据
        latest_data = self.earthquake_data[:10] if len(self.earthquake_data) > 0 else []
        
        if not latest_data:
            self.map_canvas.draw()
            return
        
        # 提取经纬度和震级
        lons = []
        lats = []
        mags = []
        
        for data in latest_data:
            lon = data["经度"]
            lat = data["纬度"]
            mag = data["震级"]
            
            if isinstance(lon, (int, float)) and isinstance(lat, (int, float)) and isinstance(mag, (int, float)):
                lons.append(lon)
                lats.append(lat)
                mags.append(mag)
        
        if not lons:
            self.map_canvas.draw()
            return
        
        # 确定震级大小范围
        if mags:
            min_mag = min(mags)
            max_mag = max(mags)
        else:
            min_mag = 0
            max_mag = 1
        
        # 绘制地震点
        scatter = self.ax_map.scatter(
            lons, lats, 
            s=[(mag - min_mag + 1) * 10 for mag in mags], 
            c=mags, cmap='Reds', alpha=0.7, edgecolors='k', linewidths=1,
            transform=ccrs.PlateCarree()
        )
        
        # 添加颜色条
        cbar = plt.colorbar(scatter, ax=self.ax_map, orientation='horizontal', pad=0.05)
        cbar.set_label('震级')
        
        # 添加标题
        self.ax_map.set_title('最近10次地震位置分布')
        
        # 为每个点添加标签
        for i, (lon, lat, mag, place) in enumerate(zip(lons, lats, mags, [data["地点"] for data in latest_data])):
            # 缩短地点名称
            short_place = place if len(place) < 15 else place[:15] + "..."
            self.ax_map.annotate(
                f"M{mag:.1f}\n{short_place}", 
                (lon, lat), 
                textcoords="offset points", 
                xytext=(0,5), 
                ha='center',
                fontsize=8,
                transform=ccrs.PlateCarree()
            )
            self.map_canvas.draw()
    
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
        view_menu.add_command(label="切换到数据页", command=lambda: self.notebook.select(0))
        view_menu.add_command(label="切换到统计页", command=lambda: self.notebook.select(1))
        view_menu.add_command(label="切换到地图页", command=lambda: self.notebook.select(2))
        view_menu.add_separator()
        view_menu.add_command(label="放大表格", command=self.zoom_in)
        view_menu.add_command(label="缩小表格", command=self.zoom_out)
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
                self.update_map()  # 更新地图
                print("数据加载成功！")
            else:
                messagebox.showerror("错误", f"API请求失败，状态码: {response.status_code}")
        except Exception as e:
            messagebox.showerror("错误", f"加载数据时出错: {str(e)}")
    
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
            "作者: Doubao\n"
            "数据来源: USGS Earthquake API\n\n"
            "此应用程序显示全球最新地震数据，"
            "包括地震时间、地点、震级和深度等信息。"
        )
    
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
    
    def sort_column(self, col):
        """对表格列进行排序"""
        if self.current_sort_column == col:
            self.sort_ascending = not self.sort_ascending
        else:
            self.current_sort_column = col
            self.sort_ascending = True
        
        # 获取所有行数据
        data = [(self.tree.set(item, col), item) for item in self.tree.get_children('')]
        
        # 尝试将数据转换为数字进行排序
        def try_convert(value):
            try:
                return float(value)
            except (ValueError, TypeError):
                return value
        
        # 排序
        data.sort(key=lambda x: try_convert(x[0]), reverse=not self.sort_ascending)
        
        # 重新插入行
        for index, (val, item) in enumerate(data):
            self.tree.move(item, '', index)

if __name__ == "__main__":
    root = tk.Tk()
    app = EarthquakeDashboard(root)
    root.mainloop()    
