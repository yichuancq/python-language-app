import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import requests
import json
from datetime import datetime

# 数据库配置
DB_NAME = "earthquakes.db"
TABLE_NAME = "earthquakes"

class EarthquakeManager:
    def __init__(self, root):
        self.root = root
        self.root.title("全球地震数据管理系统")
        self.root.geometry("1000x600")
        
        # 初始化数据库
        self.conn = sqlite3.connect(DB_NAME)
        self.create_table()
        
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
        
        # 数据表格
        self.tree = ttk.Treeview(self.root, columns=(
            "id", "time", "place", "magnitude", "depth", "longitude", "latitude"
        ), show="headings", height=20)
        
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
        self.tree.column("place", width=200, anchor=tk.W)
        self.tree.column("magnitude", width=80, anchor=tk.CENTER)
        self.tree.column("depth", width=80, anchor=tk.CENTER)
        self.tree.column("longitude", width=100, anchor=tk.CENTER)
        self.tree.column("latitude", width=100, anchor=tk.CENTER)
        
        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.scrollbar = ttk.Scrollbar(self.root, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.scrollbar.set)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def load_from_database(self):
        """从数据库加载数据"""
        try:
            self.clear_table()
            query = f"SELECT * FROM {TABLE_NAME} ORDER BY created_at DESC"
            with self.conn:
                cursor = self.conn.execute(query)
                for row in cursor.fetchall():
                    self.tree.insert("", tk.END, values=row)
        except Exception as e:
            messagebox.showerror("错误", f"加载数据失败: {str(e)}")
    
    def fetch_from_api(self):
        """从USGS API获取数据"""
        api_url = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_month.geojson"
        try:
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
            
            # 移除多余的None参数，只保留实际需要的6个字段
            processed_data.append((
                time, place, magnitude, depth, longitude, latitude
            ))
        return processed_data
    
    def sync_data(self):
        """同步数据到数据库"""
        if messagebox.askyesno("确认", "是否清空现有数据并重新同步？"):
            try:
                # 清空表
                self.clear_table()
                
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
            except Exception as e:
                messagebox.showerror("错误", f"数据同步失败: {str(e)}")
    
    def clear_table(self):
        """清空表格数据"""
        # 清空界面显示
        for item in self.tree.get_children():
            self.tree.delete(item)
        # 不清空数据库，仅重新查询最新数据
        pass
    
    def export_data(self):
        """导出数据到CSV"""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV文件", "*.csv"), ("所有文件", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, "w", encoding="utf-8-sig") as f:
                    f.write("id,time,place,magnitude,depth,longitude,latitude\n")
                    for item in self.tree.get_children():
                        row = self.tree.item(item)["values"]
                        f.write(",".join(map(str, row)) + "\n")
                messagebox.showinfo("成功", f"数据已导出到 {file_path}")
            except Exception as e:
                messagebox.showerror("错误", f"导出数据失败: {str(e)}")
    
    def close(self):
        """关闭数据库连接"""
        self.conn.close()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = EarthquakeManager(root)
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()