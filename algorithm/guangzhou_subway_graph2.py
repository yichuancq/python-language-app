import tkinter as tk
from tkinter import ttk, messagebox
import math
import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.font_manager as fm

# 设置中文字体
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]

class Station:
    """表示地铁线路中的站点"""
    def __init__(self, station_id, name, position=None):
        self.station_id = station_id  # 站点唯一标识
        self.name = name  # 站点名称
        self.position = position or (0, 0)  # 站点在地图中的坐标 (x, y)
        self.lines = set()  # 经过该站点的线路集合

    def add_line(self, line_name):
        """添加经过该站点的线路"""
        self.lines.add(line_name)

    def __str__(self):
        return f"站点#{self.station_id}({self.name})"


class SubwayGraph:
    """表示地铁线路图的图数据结构"""
    def __init__(self):
        self.stations = {}  # 存储所有站点: {station_id: Station}
        self.adjacency = {}  # 邻接表: {station_id: {neighbor_id: {'distance': 1, 'line': '3号线'}}}

    def add_station(self, station_id, name, position=None):
        """添加站点"""
        if station_id not in self.stations:
            station = Station(station_id, name, position)
            self.stations[station_id] = station
            self.adjacency[station_id] = {}
        return self.stations[station_id]

    def add_edge(self, station_id1, station_id2, line_name, distance=1):
        """添加两个站点之间的连接（边）"""
        if station_id1 not in self.stations or station_id2 not in self.stations:
            raise ValueError("站点不存在")
        
        # 添加双向连接
        self.adjacency[station_id1][station_id2] = {'distance': distance, 'line': line_name}
        self.adjacency[station_id2][station_id1] = {'distance': distance, 'line': line_name}
        
        # 为站点添加线路信息
        self.stations[station_id1].add_line(line_name)
        self.stations[station_id2].add_line(line_name)

    def get_neighbors(self, station_id):
        """获取站点的所有相邻站点"""
        return self.adjacency.get(station_id, {})

    def get_station(self, station_id):
        """获取指定ID的站点"""
        return self.stations.get(station_id)

    def get_all_stations(self):
        """获取所有站点"""
        return list(self.stations.values())

    def get_shortest_path(self, start_id, end_id):
        """使用Dijkstra算法计算最短路径"""
        import heapq
        distances = {station_id: float('inf') for station_id in self.stations}
        distances[start_id] = 0
        previous_nodes = {station_id: None for station_id in self.stations}
        nodes = [(0, start_id)]

        while nodes:
            current_distance, current_node = heapq.heappop(nodes)

            if current_node == end_id:
                path = []
                while current_node is not None:
                    path.append(current_node)
                    current_node = previous_nodes[current_node]
                return path[::-1]

            if current_distance > distances[current_node]:
                continue

            for neighbor, data in self.adjacency[current_node].items():
                distance = current_distance + data['distance']
                if distance < distances[neighbor]:
                    distances[neighbor] = distance
                    previous_nodes[neighbor] = current_node
                    heapq.heappush(nodes, (distance, neighbor))

        return None  # 没有找到路径

    def to_networkx(self):
        """转换为NetworkX图，用于可视化"""
        G = nx.Graph()
        for station_id, station in self.stations.items():
            G.add_node(station_id, pos=station.position, name=station.name, lines=list(station.lines))
        
        for station_id1, neighbors in self.adjacency.items():
            for station_id2, data in neighbors.items():
                if station_id1 < station_id2:  # 避免重复添加边
                    G.add_edge(station_id1, station_id2, line=data['line'])
        
        return G


def create_guangzhou_subway_graph():
    """创建广州地铁线路图的示例数据"""
    graph = SubwayGraph()

    # 1号线站点
    line1_stations = [
        (101, "广州东站", (113.3311, 23.1321)),
        (102, "体育中心", (113.3300, 23.1273)),
        (103, "烈士陵园", (113.3430, 23.1220)),
        (104, "公园前", (113.3338, 23.1200)),
        (105, "陈家祠", (113.3215, 23.1220)),
        (106, "西塱", (113.2880, 23.1080))
    ]

    # 2号线站点
    line2_stations = [
        (201, "广州南站", (113.2800, 22.9900)),
        (202, "昌岗", (113.3200, 23.0950)),
        (203, "公园前", (113.3338, 23.1200)),  # 换乘站
        (204, "越秀公园", (113.3250, 23.1370)),
        (205, "广州火车站", (113.2990, 23.1460)),
        (206, "嘉禾望岗", (113.2800, 23.2100))
    ]

    # 3号线站点
    line3_stations = [
        (301, "天河客运站", (113.3510, 23.1650)),
        (302, "体育西路", (113.3280, 23.1240)),
        (303, "珠江新城", (113.3250, 23.1120)),
        (304, "客村", (113.3250, 23.0920)),
        (305, "番禺广场", (113.3700, 22.9600))
    ]

    # 5号线站点
    line5_stations = [
        (501, "滘口", (113.2500, 23.1100)),
        (502, "坦尾", (113.2800, 23.1150)),
        (503, "中山八", (113.2950, 23.1200)),
        (504, "西村", (113.3050, 23.1300)),
        (505, "广州火车站", (113.2990, 23.1460)),  # 换乘站
        (506, "小北", (113.3200, 23.1450)),
        (507, "杨箕", (113.3400, 23.1250)),
        (508, "五羊邨", (113.3350, 23.1100)),
        (509, "猎德", (113.3300, 23.1000)),
        (510, "潭村", (113.3400, 23.0900))
    ]

    # 添加所有站点
    for sid, name, pos in line1_stations:
        graph.add_station(sid, name, pos)
    for sid, name, pos in line2_stations:
        graph.add_station(sid, name, pos)
    for sid, name, pos in line3_stations:
        graph.add_station(sid, name, pos)
    for sid, name, pos in line5_stations:
        graph.add_station(sid, name, pos)

    # 添加1号线的边
    for i in range(len(line1_stations) - 1):
        sid1 = line1_stations[i][0]
        sid2 = line1_stations[i+1][0]
        graph.add_edge(sid1, sid2, "1号线")

    # 添加2号线的边
    for i in range(len(line2_stations) - 1):
        sid1 = line2_stations[i][0]
        sid2 = line2_stations[i+1][0]
        graph.add_edge(sid1, sid2, "2号线")

    # 添加3号线的边
    for i in range(len(line3_stations) - 1):
        sid1 = line3_stations[i][0]
        sid2 = line3_stations[i+1][0]
        graph.add_edge(sid1, sid2, "3号线")

    # 添加5号线的边
    for i in range(len(line5_stations) - 1):
        sid1 = line5_stations[i][0]
        sid2 = line5_stations[i+1][0]
        graph.add_edge(sid1, sid2, "5号线")

    # 添加换乘站连接
    graph.add_edge(104, 203, "换乘通道")  # 1号线和2号线在公园前站换乘
    graph.add_edge(102, 302, "换乘通道")  # 1号线和3号线在体育西路站换乘
    graph.add_edge(205, 505, "换乘通道")  # 2号线和5号线在广州火车站换乘

    return graph


class SubwayVisualizer:
    """地铁线路图可视化界面"""
    def __init__(self, root, subway_graph):
        self.root = root
        self.root.title("广州地铁线路图")
        self.root.geometry("1200x800")
        
        self.subway_graph = subway_graph
        self.selected_station = None
        
        # 创建NetworkX图用于可视化
        self.G = self.subway_graph.to_networkx()
        
        # 创建界面组件
        self.create_widgets()
        
        # 初始化地图显示
        self.update_map()
    
    def create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 左侧控制面板
        control_frame = ttk.LabelFrame(main_frame, text="控制面板")
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=5)
        
        # 站点选择下拉框
        ttk.Label(control_frame, text="选择站点:").pack(anchor=tk.W, padx=5, pady=5)
        self.station_var = tk.StringVar()
        station_names = [f"{station.station_id}: {station.name}" for station in self.subway_graph.get_all_stations()]
        station_names.sort()
        self.station_combo = ttk.Combobox(control_frame, textvariable=self.station_var, values=station_names)
        self.station_combo.pack(fill=tk.X, padx=5, pady=5)
        self.station_combo.bind("<<ComboboxSelected>>", self.on_station_selected)
        
        # 显示站点信息按钮
        ttk.Button(control_frame, text="显示站点信息", command=self.show_station_info).pack(fill=tk.X, padx=5, pady=5)
        
        # 路径规划起点和终点选择
        ttk.Label(control_frame, text="路径规划").pack(anchor=tk.W, padx=5, pady=10)
        
        ttk.Label(control_frame, text="起点:").pack(anchor=tk.W, padx=5, pady=2)
        self.start_var = tk.StringVar()
        self.start_combo = ttk.Combobox(control_frame, textvariable=self.start_var, values=station_names)
        self.start_combo.pack(fill=tk.X, padx=5, pady=2)
        
        ttk.Label(control_frame, text="终点:").pack(anchor=tk.W, padx=5, pady=2)
        self.end_var = tk.StringVar()
        self.end_combo = ttk.Combobox(control_frame, textvariable=self.end_var, values=station_names)
        self.end_combo.pack(fill=tk.X, padx=5, pady=2)
        
        ttk.Button(control_frame, text="计算最短路径", command=self.calculate_path).pack(fill=tk.X, padx=5, pady=10)
        
        # 显示所有站点信息按钮
        ttk.Button(control_frame, text="显示所有站点信息", command=self.show_all_stations).pack(fill=tk.X, padx=5, pady=5)
        
        # 重置视图按钮
        ttk.Button(control_frame, text="重置视图", command=self.reset_view).pack(fill=tk.X, padx=5, pady=20)
        
        # 右侧地图显示区域
        self.map_frame = ttk.LabelFrame(main_frame, text="地铁线路图")
        self.map_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 创建Matplotlib图形
        self.fig = Figure(figsize=(10, 8), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.map_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # 底部状态栏
        self.status_var = tk.StringVar()
        self.status_var.set("请选择一个站点查看详细信息")
        self.status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def update_map(self, highlight_path=None):
        """更新地图显示"""
        self.ax.clear()
        
        # 获取节点位置
        pos = {node: self.G.nodes[node]['pos'] for node in self.G.nodes()}
        
        # 定义线路颜色
        line_colors = {
            "1号线": "#ee2e24",
            "2号线": "#0052a0",
            "3号线": "#ff8200",
            "5号线": "#9933cc",
            "换乘通道": "#808080"
        }
        
        # 绘制不同线路的边
        for line_name in set(data['line'] for _, _, data in self.G.edges(data=True)):
            edges = [(u, v) for u, v, data in self.G.edges(data=True) if data['line'] == line_name]
            if edges:
                nx.draw_networkx_edges(
                    self.G, pos, edgelist=edges, width=2.5, alpha=0.8,
                    edge_color=line_colors.get(line_name, "#000000"),
                    ax=self.ax
                )
        
        # 节点颜色 - 默认颜色
        node_colors = ['#b3cde0'] * len(self.G.nodes())
        
        # 如果有高亮路径，设置路径上的节点颜色
        if highlight_path:
            for i, node in enumerate(self.G.nodes()):
                if node in highlight_path:
                    if node == highlight_path[0]:  # 起点
                        node_colors[i] = '#4daf4a'
                    elif node == highlight_path[-1]:  # 终点
                        node_colors[i] = '#e41a1c'
                    else:  # 中间点
                        node_colors[i] = '#ff7f00'
        
        # 绘制节点
        nx.draw_networkx_nodes(
            self.G, pos, node_size=200, node_color=node_colors,
            alpha=0.9, edgecolors='k', linewidths=1.0, ax=self.ax
        )
        
        # 绘制节点标签 (站点ID和名称)
        node_labels = {node: f"{node}\n{self.G.nodes[node]['name']}" for node in self.G.nodes()}
        nx.draw_networkx_labels(
            self.G, pos, labels=node_labels, font_size=8, 
            font_family='SimHei', font_weight='bold', ax=self.ax
        )
        
        # 设置图形属性
        self.ax.set_title("广州地铁线路图", fontsize=14, fontweight='bold')
        self.ax.set_axis_off()
        
        # 添加图例
        from matplotlib.patches import Patch
        legend_elements = [Patch(facecolor=color, label=line) for line, color in line_colors.items()]
        self.ax.legend(handles=legend_elements, loc='upper right')
        
        # 调整布局
        self.fig.tight_layout()
        self.canvas.draw()
    
    def on_station_selected(self, event=None):
        """处理站点选择事件"""
        selection = self.station_var.get()
        if selection:
            station_id = int(selection.split(":")[0])
            self.selected_station = station_id
            self.status_var.set(f"已选择站点: {self.subway_graph.get_station(station_id).name}")
    
    def show_station_info(self):
        """显示选中站点的详细信息"""
        if not self.selected_station:
            messagebox.showinfo("提示", "请先选择一个站点")
            return
        
        station = self.subway_graph.get_station(self.selected_station)
        if not station:
            messagebox.showerror("错误", "未找到该站点")
            return
        
        # 创建信息窗口
        info_window = tk.Toplevel(self.root)
        info_window.title(f"站点信息: {station.name}")
        info_window.geometry("400x300")
        
        # 显示站点信息
        frame = ttk.Frame(info_window)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        ttk.Label(frame, text=f"站点ID: {station.station_id}", font=('SimHei', 12, 'bold')).pack(anchor=tk.W, pady=5)
        ttk.Label(frame, text=f"站点名称: {station.name}", font=('SimHei', 12, 'bold')).pack(anchor=tk.W, pady=5)
        ttk.Label(frame, text=f"坐标: {station.position}", font=('SimHei', 10)).pack(anchor=tk.W, pady=2)
        
        ttk.Label(frame, text="经过线路:", font=('SimHei', 10, 'bold')).pack(anchor=tk.W, pady=5)
        for line in sorted(station.lines):
            ttk.Label(frame, text=f"- {line}", font=('SimHei', 10)).pack(anchor=tk.W, padx=10)
        
        ttk.Label(frame, text="相邻站点:", font=('SimHei', 10, 'bold')).pack(anchor=tk.W, pady=5)
        neighbors = self.subway_graph.get_neighbors(station.station_id)
        for neighbor_id, data in neighbors.items():
            neighbor = self.subway_graph.get_station(neighbor_id)
            ttk.Label(frame, text=f"- {neighbor.name} ({data['line']})", font=('SimHei', 10)).pack(anchor=tk.W, padx=10)
    
    def calculate_path(self):
        """计算并显示最短路径"""
        start_selection = self.start_var.get()
        end_selection = self.end_var.get()
        
        if not start_selection or not end_selection:
            messagebox.showinfo("提示", "请选择起点和终点")
            return
        
        start_id = int(start_selection.split(":")[0])
        end_id = int(end_selection.split(":")[0])
        
        path = self.subway_graph.get_shortest_path(start_id, end_id)
        
        if not path:
            messagebox.showinfo("结果", "未找到可行路径")
            self.update_map()
            return
        
        # 显示路径信息
        path_info = f"从 {self.subway_graph.get_station(start_id).name} 到 {self.subway_graph.get_station(end_id).name} 的最短路径:\n\n"
        for i in range(len(path) - 1):
            current = path[i]
            next_station = path[i+1]
            line = self.subway_graph.adjacency[current][next_station]['line']
            path_info += f"{i+1}. {self.subway_graph.get_station(current).name} -> {self.subway_graph.get_station(next_station).name} ({line})\n"
        
        messagebox.showinfo("路径信息", path_info)
        
        # 更新地图显示路径
        self.update_map(highlight_path=path)
    
    def show_all_stations(self):
        """显示所有站点信息"""
        all_stations = self.subway_graph.get_all_stations()
        
        # 创建信息窗口
        info_window = tk.Toplevel(self.root)
        info_window.title("所有站点信息")
        info_window.geometry("600x500")
        
        # 创建表格
        columns = ("ID", "站点名称", "坐标", "经过线路")
        tree = ttk.Treeview(info_window, columns=columns, show="headings")
        
        # 设置列标题
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=150, anchor=tk.CENTER)
        
        # 添加数据
        for station in sorted(all_stations, key=lambda s: s.station_id):
            lines = ", ".join(sorted(station.lines))
            tree.insert("", tk.END, values=(station.station_id, station.name, station.position, lines))
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(info_window, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscroll=scrollbar.set)
        
        # 布局
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        tree.pack(fill=tk.BOTH, expand=True)
    
    def reset_view(self):
        """重置视图"""
        self.station_combo.set("")
        self.start_combo.set("")
        self.end_combo.set("")
        self.selected_station = None
        self.status_var.set("请选择一个站点查看详细信息")
        self.update_map()


if __name__ == "__main__":
    # 创建广州地铁图
    subway_graph = create_guangzhou_subway_graph()
    
    # 创建GUI应用
    root = tk.Tk()
    app = SubwayVisualizer(root, subway_graph)
    root.mainloop()