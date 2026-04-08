import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import requests
import json
from datetime import datetime
import webbrowser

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
                    magnitude = values[3]
                    depth = values[4]
                    
                    # 打开地图窗口
                    if longitude != "N/A" and latitude != "N/A":
                        self.open_map_window(place, float(longitude), float(latitude), magnitude, depth)
    
    def open_map_window(self, place, longitude, latitude, magnitude, depth):
        """打开地图窗口"""
        map_window = tk.Toplevel(self.root)
        map_window.title(f"{place} 地震位置地图")
        map_window.geometry("800x600")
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
        
        # 创建HTML视图容器
        self.map_html = tk.Text(map_container, wrap=tk.NONE, bg="white")
        self.map_html.pack(fill=tk.BOTH, expand=True)
        
        # 加载地图
        self.load_osm_map(self.map_html, longitude, latitude, place, magnitude, depth)
        
        # 添加缩放控制
        scale_frame = ttk.Frame(map_window)
        scale_frame.pack(side=tk.BOTTOM, pady=10)
        
        ttk.Button(scale_frame, text="在浏览器中打开", command=lambda: self.open_map_in_browser(longitude, latitude, place, magnitude, depth)).pack(side=tk.LEFT, padx=5)
    
    def load_osm_map(self, text_widget, longitude, latitude, place, magnitude, depth):
        """加载OpenStreetMap地图"""
        # 清除现有内容
        text_widget.delete(1.0, tk.END)
        
        # 地图HTML内容
        map_html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>地震位置地图</title>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin=""/>
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
    <style>
        #map {{
            width: 100%;
            height: 100%;
        }}
    </style>
</head>
<body>
    <div id="map"></div>
    <script>
        // 初始化地图
        var map = L.map('map').setView([{latitude}, {longitude}], 8);
        
        // 添加OpenStreetMap图层
        L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        }}).addTo(map);
        
        // 添加地震标记
        var marker = L.marker([{latitude}, {longitude}]).addTo(map);
        
        // 添加标记弹出信息
        marker.bindPopup(`
            <b>{place}</b><br>
            震级: {magnitude}<br>
            深度: {depth} km<br>
            经纬度: {longitude}, {latitude}
        `).openPopup();
        
        // 添加缩放控件
        map.addControl(new L.Control.Zoom({{ position: 'topleft' }}));
    </script>
</body>
</html>
"""
        
        # 插入HTML内容
        text_widget.insert(tk.END, map_html)
        text_widget.config(state=tk.DISABLED)
    
    def open_map_in_browser(self, longitude, latitude, place, magnitude, depth):
        """在浏览器中打开地图"""
        map_html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>{place} 地震位置地图</title>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin=""/>
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
    <style>
        body, html, #map {{
            width: 100%;
            height: 100%;
            margin: 0;
        }}
    </style>
</head>
<body>
    <div id="map"></div>
    <script>
        // 初始化地图
        var map = L.map('map').setView([{latitude}, {longitude}], 8);
        
        // 添加OpenStreetMap图层
        L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        }}).addTo(map);
        
        // 添加地震标记
        var marker = L.marker([{latitude}, {longitude}]).addTo(map);
        
        // 添加标记弹出信息
        marker.bindPopup(`
            <b>{place}</b><br>
            震级: {magnitude}<br>
            深度: {depth} km<br>
            经纬度: {longitude}, {latitude}
        `).openPopup();
        
        // 添加缩放控件
        map.addControl(new L.Control.Zoom({{ position: 'topleft' }}));
    </script>
</body>
</html>
"""
        
        # 创建临时文件
        import tempfile
        with tempfile.NamedTemporaryFile("w", delete=False, suffix=".html", encoding="utf-8") as f:
            f.write(map_html)
            temp_file = f.name
        
        # 在浏览器中打开
        webbrowser.open_new_tab(f"file://{temp_file}")
    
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

if __name__ == "__main__":
    root = tk.Tk()
    # 添加对中文字体的支持
    root.option_add("*Font", "SimHei 10")
    app = EarthquakeManager(root)
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()