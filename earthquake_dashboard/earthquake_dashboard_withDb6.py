import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import requests
import json
from datetime import datetime

# 数据库配置
DB_NAME = "earthquakes.db"
TABLE_NAME = "earthquakes"

# 分页配置
ITEMS_PER_PAGE = 50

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
        # 顶部操作栏
        self.toolbar = ttk.Frame(self.root, padding=10)
        self.toolbar.pack(fill=tk.X)
        
        ttk.Button(self.toolbar, text="同步数据", command=self.sync_data).pack(side=tk.LEFT, padx=5)
        ttk.Button(self.toolbar, text="导出数据", command=self.export_data).pack(side=tk.LEFT, padx=5)
        
        # 搜索框
        self.search_frame = ttk.Frame(self.root, padding=10)
        self.search_frame.pack(fill=tk.X)
        
        ttk.Label(self.search_frame, text="搜索:").pack(side=tk.LEFT, padx=(0, 5))
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(self.search_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(self.search_frame, text="搜索", command=self.search_data).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(self.search_frame, text="重置", command=self.reset_search).pack(side=tk.LEFT)
        
        # 数据表格
        self.tree_frame = ttk.Frame(self.root, padding=10)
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
        
        # 绑定点击事件
        self.tree.bind("<ButtonRelease-1>", self.on_tree_click)
        
        self.tree.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
        
        self.scrollbar = ttk.Scrollbar(self.tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.scrollbar.set)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 分页控制
        self.pagination_frame = ttk.Frame(self.root, padding=10)
        self.pagination_frame.pack(fill=tk.X)
        
        self.prev_button = ttk.Button(self.pagination_frame, text="上一页", command=self.prev_page)
        self.prev_button.pack(side=tk.LEFT, padx=5)
        
        self.page_label = ttk.Label(self.pagination_frame, text="第 1 页，共 1 页")
        self.page_label.pack(side=tk.LEFT, padx=10)
        
        self.next_button = ttk.Button(self.pagination_frame, text="下一页", command=self.next_page)
        self.next_button.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(self.pagination_frame, text="跳转到:").pack(side=tk.LEFT, padx=(20, 5))
        
        self.page_var = tk.StringVar(value="1")
        self.page_entry = ttk.Entry(self.pagination_frame, textvariable=self.page_var, width=5)
        self.page_entry.pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(self.pagination_frame, text="确定", command=self.goto_page).pack(side=tk.LEFT)
        
        # 状态栏
        self.status_var = tk.StringVar(value="就绪")
        self.status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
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
                    
                    self.tree.insert("", tk.END, values=row, tags=(tag,))
            
            # 设置标签样式
            self.tree.tag_configure("major", foreground="red")
            self.tree.tag_configure("moderate", foreground="orange")
            self.tree.tag_configure("minor", foreground="blue")
            
            # 更新分页信息
            self.update_pagination()
            
            # 更新状态栏
            self.status_var.set(f"共 {self.total_records} 条记录")
            
        except Exception as e:
            messagebox.showerror("错误", f"加载数据失败: {str(e)}")
    
    def fetch_from_api(self):
        """从USGS API获取数据"""
        api_url = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_month.geojson"
        try:
            # 更新状态栏
            self.status_var.set("正在获取数据...")
            self.root.update_idletasks()
            
            response = requests.get(api_url)
            if response.status_code == 200:
                data = json.loads(response.text)
                return self.process_api_data(data)
            else:
                messagebox.showerror("错误", f"API请求失败: {response.status_code}")
                return []
        except Exception as e:
            messagebox.showerror("错误", f"获取数据失败: {str(e)}")
            return []
        finally:
            # 恢复状态栏
            self.status_var.set("就绪")
    
    def process_api_data(self, data):
        """处理API返回数据"""
        processed_data = []
        for feature in data.get("features", []):
            props = feature["properties"]
            geo = feature["geometry"]
            
            time = datetime.fromtimestamp(props["time"]/1000).strftime("%Y-%m-%d %H:%M:%S")
            place = props["place"]
            magnitude = props.get("mag", 0.0)
            depth = geo["coordinates"][2]
            longitude = geo["coordinates"][0]
            latitude = geo["coordinates"][1]
            
            # 只保留实际需要的6个字段
            processed_data.append((
                time, place, magnitude, depth, longitude, latitude
            ))
        return processed_data
    
    def sync_data(self):
        """同步数据到数据库"""
        if messagebox.askyesno("确认", "是否清空现有数据并重新同步？"):
            try:
                # 更新状态栏
                self.status_var.set("正在同步数据...")
                self.root.update_idletasks()
                
                # 清空数据库
                query = f"DELETE FROM {TABLE_NAME}"
                with self.conn:
                    self.conn.execute(query)
                
                # 获取并插入新数据
                api_data = self.fetch_from_api()
                if api_data:
                    query = f'''
                    INSERT INTO {TABLE_NAME} 
                    (time, place, magnitude, depth, longitude, latitude) 
                    VALUES (?, ?, ?, ?, ?, ?)
                    '''
                    with self.conn:
                        self.conn.executemany(query, api_data)
                    
                    messagebox.showinfo("成功", f"已同步 {len(api_data)} 条数据")
                    self.load_from_database()
                else:
                    messagebox.showinfo("提示", "没有新数据可同步")
            except Exception as e:
                messagebox.showerror("错误", f"数据同步失败: {str(e)}")
            finally:
                # 恢复状态栏
                self.status_var.set("就绪")
    
    def clear_table(self):
        """清空表格数据"""
        for item in self.tree.get_children():
            self.tree.delete(item)
    
    def export_data(self):
        """导出数据到CSV"""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV文件", "*.csv"), ("所有文件", "*.*")]
        )
        if file_path:
            try:
                # 更新状态栏
                self.status_var.set("正在导出数据...")
                self.root.update_idletasks()
                
                with open(file_path, "w", encoding="utf-8-sig") as f:
                    f.write("id,time,place,magnitude,depth,longitude,latitude\n")
                    # 获取所有数据而不仅仅是当前页
                    query = f"SELECT * FROM {TABLE_NAME} ORDER BY created_at DESC"
                    with self.conn:
                        cursor = self.conn.execute(query)
                        for row in cursor.fetchall():
                            f.write(",".join(map(str, row)) + "\n")
                
                messagebox.showinfo("成功", f"数据已导出到 {file_path}")
            except Exception as e:
                messagebox.showerror("错误", f"导出数据失败: {str(e)}")
            finally:
                # 恢复状态栏
                self.status_var.set("就绪")
    
    def update_pagination(self):
        """更新分页信息"""
        self.page_label.config(text=f"第 {self.current_page} 页，共 {self.total_pages} 页")
        
        # 禁用/启用按钮
        self.prev_button.config(state=tk.NORMAL if self.current_page > 1 else tk.DISABLED)
        self.next_button.config(state=tk.NORMAL if self.current_page < self.total_pages else tk.DISABLED)
    
    def prev_page(self):
        """上一页"""
        if self.current_page > 1:
            search_text = self.search_var.get()
            self.load_from_database(self.current_page - 1, search_text)
    
    def next_page(self):
        """下一页"""
        if self.current_page < self.total_pages:
            search_text = self.search_var.get()
            self.load_from_database(self.current_page + 1, search_text)
    
    def goto_page(self):
        """跳转到指定页"""
        try:
            page = int(self.page_var.get())
            if 1 <= page <= self.total_pages:
                search_text = self.search_var.get()
                self.load_from_database(page, search_text)
            else:
                messagebox.showerror("错误", f"请输入1到{self.total_pages}之间的页码")
        except ValueError:
            messagebox.showerror("错误", "请输入有效的页码")
    
    def search_data(self):
        """搜索数据"""
        search_text = self.search_var.get()
        self.load_from_database(1, search_text)
    
    def reset_search(self):
        """重置搜索"""
        self.search_var.set("")
        self.load_from_database()
    
    def close(self):
        """关闭数据库连接"""
        self.conn.close()
        self.root.destroy()
    
    def on_tree_click(self, event):
        """处理表格点击事件"""
        region = self.tree.identify_region(event.x, event.y)
        column = self.tree.identify_column(event.x)
        
        # 只处理地址列的点击
        if region == "cell" and column == "#3":
            # 获取点击的行
            item_id = self.tree.identify_row(event.y)
            if item_id:
                # 获取经纬度信息
                values = self.tree.item(item_id, "values")
                if len(values) >= 7:  # 确保有足够的字段
                    # 将经纬度从字符串转换为浮点数
                    try:
                        longitude = float(values[5])
                        latitude = float(values[6])
                        place = values[2]
                        
                        # 打开地图
                        self.open_map(longitude, latitude, place)
                    except ValueError as e:
                        messagebox.showerror("错误", f"无法解析经纬度值: {str(e)}")
    
    def open_map(self, longitude, latitude, place):
        """使用纯Python代码打开地图显示指定位置并居中"""
        # 导入必要的模块
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        import matplotlib.pyplot as plt
        import cartopy.crs as ccrs
        import cartopy.feature as cfeature
        
        # 创建新窗口
        map_window = tk.Toplevel(self.root)
        map_window.title(f"地震位置地图: {place}")
        map_window.geometry("800x600")  # 设置窗口大小
        
        # 窗口居中显示
        self.center_window(map_window, 800, 600)
        
        # 创建Matplotlib图形
        fig = plt.figure(figsize=(8, 6), dpi=100)
        ax = fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
        
        # 设置地图范围，在震中周围显示
        margin = 5  # 震中周围的度数范围
        ax.set_extent([longitude-margin, longitude+margin, latitude-margin, latitude+margin], crs=ccrs.PlateCarree())
        
        # 添加地图特征
        ax.add_feature(cfeature.LAND)
        ax.add_feature(cfeature.OCEAN)
        ax.add_feature(cfeature.COASTLINE)
        ax.add_feature(cfeature.BORDERS, linestyle=':')
        ax.add_feature(cfeature.LAKES, alpha=0.5)
        ax.add_feature(cfeature.RIVERS)
        
        # 添加震中标记
        ax.plot(longitude, latitude, 'ro', markersize=8, transform=ccrs.PlateCarree())
        
        # 添加震中标签
        ax.text(longitude+0.1, latitude+0.1, place, fontsize=10, transform=ccrs.PlateCarree())
        
        # 添加网格线
        ax.gridlines(draw_labels=True, dms=True, x_inline=False, y_inline=False)
        
        # 在Tkinter窗口中嵌入Matplotlib图形
        canvas = FigureCanvasTkAgg(fig, master=map_window)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # 添加关闭按钮
        button_frame = ttk.Frame(map_window)
        button_frame.pack(pady=10)
        
        ttk.Button(button_frame, text="关闭", command=map_window.destroy).pack()
        
        # 更新状态栏
        self.status_var.set(f"已在应用内打开地图查看: {place}")
    
    def center_window(self, window, width, height):
        """将窗口居中显示"""
        screen_width = window.winfo_screenwidth()
        screen_height = window.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        window.geometry(f"{width}x{height}+{x}+{y}")
        window.update_idletasks()

def main():
    """程序入口函数"""
    root = tk.Tk()
    # 添加对中文字体的支持
    root.option_add("*Font", "SimHei 10")
    app = EarthquakeManager(root)
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()

if __name__ == "__main__":
    main()