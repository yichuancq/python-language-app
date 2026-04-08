import sys
import math
import networkx as nx
import matplotlib.pyplot as plt
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QComboBox, QPushButton, 
                            QMessageBox, QTreeWidget, QTreeWidgetItem, 
                            QSplitter, QStatusBar, QToolBar, QAction, QToolTip)
from PyQt5.QtCore import Qt, QPointF, QTimer
from PyQt5.QtGui import QCursor, QFont
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
import os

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


def load_subway_config(config_file="stationCfg.txt"):
    """从配置文件加载地铁线路图数据"""
    subway_graph = SubwayGraph()
    
    # 检查文件是否存在
    if not os.path.exists(config_file):
        return None, f"配置文件 '{config_file}' 不存在"
    
    try:
        with open(config_file, 'r', encoding='utf-8') as file:
            current_section = None
            stations = {}
            lines = {}
            
            for line in file:
                line = line.strip()
                if not line or line.startswith('#'):  # 跳过空行和注释
                    continue
                
                if line.startswith('[') and line.endswith(']'):
                    current_section = line[1:-1]
                    continue
                
                if current_section == 'stations':
                    # 解析站点信息: id,name,x,y
                    parts = line.split(',')
                    if len(parts) >= 3:
                        station_id = int(parts[0])
                        name = parts[1]
                        x = float(parts[2])
                        y = float(parts[3]) if len(parts) > 3 else 0.0
                        subway_graph.add_station(station_id, name, (x, y))
                        stations[station_id] = name
                elif current_section == 'lines':
                    # 解析线路信息: line_name,station_id1,station_id2,...
                    parts = line.split(',')
                    if len(parts) >= 3:
                        line_name = parts[0]
                        line_stations = [int(sid) for sid in parts[1:]]
                        lines[line_name] = line_stations
                elif current_section == 'transfers':
                    # 解析换乘信息: station_id1,station_id2,transfer_type
                    parts = line.split(',')
                    if len(parts) == 3:
                        station_id1 = int(parts[0])
                        station_id2 = int(parts[1])
                        transfer_type = parts[2]
                        subway_graph.add_edge(station_id1, station_id2, transfer_type)
            
            # 添加线路边
            for line_name, line_stations in lines.items():
                for i in range(len(line_stations) - 1):
                    station_id1 = line_stations[i]
                    station_id2 = line_stations[i+1]
                    subway_graph.add_edge(station_id1, station_id2, line_name)
            
            return subway_graph, None
    
    except Exception as e:
        return None, f"加载配置文件时出错: {str(e)}"


def create_default_subway_config(config_file="stationCfg.txt"):
    """创建默认的地铁配置文件"""
    try:
        with open(config_file, 'w', encoding='utf-8') as file:
            file.write("# 广州地铁线路图配置文件\n")
            file.write("# 格式说明:\n")
            file.write("# [stations] - 站点定义: id,name,x,y\n")
            file.write("# [lines] - 线路定义: line_name,station_id1,station_id2,...\n")
            file.write("# [transfers] - 换乘站连接: station_id1,station_id2,transfer_type\n\n")
            
            file.write("[stations]\n")
            # 1号线站点
            file.write("101,广州东站,113.3311,23.1321\n")
            file.write("102,体育中心,113.3300,23.1273\n")
            file.write("103,烈士陵园,113.3430,23.1220\n")
            file.write("104,公园前,113.3338,23.1200\n")
            file.write("105,陈家祠,113.3215,23.1220\n")
            file.write("106,西塱,113.2880,23.1080\n")
            
            # 2号线站点
            file.write("201,广州南站,113.2800,22.9900\n")
            file.write("202,昌岗,113.3200,23.0950\n")
            file.write("203,公园前,113.3338,23.1200\n")
            file.write("204,越秀公园,113.3250,23.1370\n")
            file.write("205,广州火车站,113.2990,23.1460\n")
            file.write("206,嘉禾望岗,113.2800,23.2100\n")
            
            # 3号线站点
            file.write("301,天河客运站,113.3510,23.1650\n")
            file.write("302,体育西路,113.3280,23.1240\n")
            file.write("303,珠江新城,113.3250,23.1120\n")
            file.write("304,客村,113.3250,23.0920\n")
            file.write("305,番禺广场,113.3700,22.9600\n")
            
            # 5号线站点
            file.write("501,滘口,113.2500,23.1100\n")
            file.write("502,坦尾,113.2800,23.1150\n")
            file.write("503,中山八,113.2950,23.1200\n")
            file.write("504,西村,113.3050,23.1300\n")
            file.write("505,广州火车站,113.2990,23.1460\n")
            file.write("506,小北,113.3200,23.1450\n")
            file.write("507,杨箕,113.3400,23.1250\n")
            file.write("508,五羊邨,113.3350,23.1100\n")
            file.write("509,猎德,113.3300,23.1000\n")
            file.write("510,潭村,113.3400,23.0900\n")
            
            file.write("\n[lines]\n")
            file.write("1号线,101,102,103,104,105,106\n")
            file.write("2号线,201,202,203,204,205,206\n")
            file.write("3号线,301,302,303,304,305\n")
            file.write("5号线,501,502,503,504,505,506,507,508,509,510\n")
            
            file.write("\n[transfers]\n")
            file.write("104,203,换乘通道\n")  # 1号线和2号线在公园前站换乘
            file.write("102,302,换乘通道\n")  # 1号线和3号线在体育西路站换乘
            file.write("205,505,换乘通道\n")  # 2号线和5号线在广州火车站换乘
        
        return True, None
    except Exception as e:
        return False, f"创建配置文件时出错: {str(e)}"


def create_guangzhou_subway_graph():
    """创建广州地铁线路图的示例数据"""
    # 尝试从配置文件加载
    subway_graph, error = load_subway_config()
    
    if subway_graph:
        print("成功从配置文件加载地铁数据")
        return subway_graph
    
    print(f"无法加载配置文件: {error}，创建默认配置文件")
    
    # 创建默认配置文件
    success, error = create_default_subway_config()
    
    if success:
        print("成功创建默认配置文件")
        # 再次尝试加载
        subway_graph, error = load_subway_config()
        if subway_graph:
            return subway_graph
    
    # 如果仍然失败，使用硬编码数据
    print(f"使用硬编码数据: {error}")
    
    # 以下是原有的硬编码数据...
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


class InteractiveMplCanvas(FigureCanvas):
    """支持交互的Matplotlib画布"""
    def __init__(self, parent=None, width=10, height=8, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.ax = self.fig.add_subplot(111)
        super(InteractiveMplCanvas, self).__init__(self.fig)
        self.setParent(parent)
        
        # 节点拖动相关变量
        self.dragging_node = None
        self.node_props = None  # 存储节点的原始属性，用于恢复
        self.nodes = {}  # 存储节点对象和对应的station_id
        self.node_labels = {}  # 存储节点ID标签
        self.station_names = {}  # 存储站点名称标签
        
        # 气泡提示相关变量
        self.tooltip_timer = QTimer(self)
        self.tooltip_timer.setSingleShot(True)
        self.tooltip_timer.timeout.connect(self.show_tooltip)
        self.tooltip_node = None
        self.tooltip_active = False
        
        # 启用鼠标交互
        self.mpl_connect('button_press_event', self.on_mouse_press)
        self.mpl_connect('button_release_event', self.on_mouse_release)
        self.mpl_connect('motion_notify_event', self.on_mouse_move)
        self.mpl_connect('figure_leave_event', self.on_leave_figure)
        
        # 缩放和平移相关变量
        self._pan_start = None
        self._scale_factor = 1.0
        self._initial_xlim = None
        self._initial_ylim = None
        
        # 启用缩放
        self.mpl_connect('scroll_event', self.on_scroll)
        
        # 节点样式配置
        self.node_style = {
            'facecolor': '#b3cde0',  # 填充颜色
            'edgecolor': 'k',        # 边框颜色
            'linestyle': '-',        # 边框样式: '-' 实线, '--' 虚线, '-.' 点划线, ':' 虚线点
            'linewidth': 1.0,        # 边框宽度
            'alpha': 0.9             # 透明度
        }
        
        # 高亮节点样式配置
        self.highlight_style = {
            'facecolor': '#ff0000',  # 高亮填充颜色
            'edgecolor': 'k',        # 高亮边框颜色
            'linestyle': '-',        # 高亮边框样式
            'linewidth': 1.5,        # 高亮边框宽度
            'alpha': 1.0             # 高亮透明度
        }
        
    def set_subway_graph(self, subway_graph):
        """设置地铁图数据"""
        self.subway_graph = subway_graph
        
    def update_map(self, highlight_path=None):
        """更新地图显示"""
        self.ax.clear()
        
        # 保存初始视图范围，用于重置
        if self._initial_xlim is None or self._initial_ylim is None:
            self._initial_xlim = self.ax.get_xlim()
            self._initial_ylim = self.ax.get_ylim()
        
        # 获取节点位置
        G = self.subway_graph.to_networkx()
        pos = {node: G.nodes[node]['pos'] for node in G.nodes()}
        
        # 定义线路颜色
        line_colors = {
            "1号线": "#ee2e24",
            "2号线": "#0052a0",
            "3号线": "#ff8200",
            "5号线": "#9933cc",
            "换乘通道": "#808080"
        }
        
        # 绘制不同线路的边
        for line_name in set(data['line'] for _, _, data in G.edges(data=True)):
            edges = [(u, v) for u, v, data in G.edges(data=True) if data['line'] == line_name]
            if edges:
                nx.draw_networkx_edges(
                    G, pos, edgelist=edges, width=2.5, alpha=0.8,
                    edge_color=line_colors.get(line_name, "#000000"),
                    ax=self.ax
                )
        
        # 节点颜色 - 默认颜色
        node_colors = ['#b3cde0'] * len(G.nodes())
        
        # 如果有高亮路径，设置路径上的节点颜色
        if highlight_path:
            for i, node in enumerate(G.nodes()):
                if node in highlight_path:
                    if node == highlight_path[0]:  # 起点
                        node_colors[i] = '#4daf4a'
                    elif node == highlight_path[-1]:  # 终点
                        node_colors[i] = '#e41a1c'
                    else:  # 中间点
                        node_colors[i] = '#ff7f00'
        
        # 清空之前的节点映射
        self.nodes = {}
        self.node_labels = {}
        self.station_names = {}
        
        # 计算节点大小以适应ID - 使用固定的基础大小和统一的计算方法
        max_id_length = max(len(str(node)) for node in G.nodes())
        # 基于ID长度动态调整节点大小，使用固定的基础值确保一致性
        node_size = 150 + max_id_length * 20  # 基础大小 + 每个字符增加的大小
        
        # 为每个节点创建矩形补丁并存储节点ID
        for i, node in enumerate(G.nodes()):
            x, y = pos[node]
            # 根据节点大小计算矩形的宽度和高度
            width = math.sqrt(node_size) / 250  # 转换为坐标单位
            height = math.sqrt(node_size) / 250  # 转换为坐标单位
            
            # 创建矩形
            rect = Rectangle(
                (x - width/2, y - height/2), width, height,
                facecolor=node_colors[i],
                edgecolor=self.node_style['edgecolor'],
                linestyle=self.node_style['linestyle'],
                linewidth=self.node_style['linewidth'],
                alpha=self.node_style['alpha']
            )
            self.ax.add_patch(rect)
            self.nodes[rect] = node
            
            # 节点ID标签（显示在矩形内部）
            label = self.ax.text(
                x, y, str(node),
                horizontalalignment='center',
                verticalalignment='center',
                fontsize=8,
                fontweight='bold',
                color='black'
            )
            self.node_labels[node] = label
            
            # 站点名称标签（显示在矩形外部右侧）
            # 计算2毫米在数据坐标中的值
            bbox = self.ax.get_window_extent().transformed(self.fig.dpi_scale_trans.inverted())
            width_fig, height_fig = bbox.width, bbox.height
            xlim = self.ax.get_xlim()
            ylim = self.ax.get_ylim()
            x_mm_per_unit = (xlim[1] - xlim[0]) / (width_fig * 25.4)  # 每毫米对应的x坐标单位
            offset = 2 * x_mm_per_unit  # 2毫米的偏移
            
            # 创建站点名称标签
            station_name = self.ax.text(
                x + width/2 + offset, y,  # x坐标向右偏移2毫米
                G.nodes[node]['name'],
                horizontalalignment='left',  # 左对齐，使文本从矩形右侧开始
                verticalalignment='center',
                fontsize=9,
                color='black'
            )
            self.station_names[node] = station_name
        
        # 设置图形属性
        self.ax.set_title("广州地铁线路图", fontsize=14, fontweight='bold')
        self.ax.set_axis_off()
        
        # 添加图例
        from matplotlib.patches import Patch
        legend_elements = [Patch(facecolor=color, label=line) for line, color in line_colors.items()]
        self.ax.legend(handles=legend_elements, loc='upper right')
        
        # 调整布局
        self.fig.tight_layout()
        self.draw()
    
    def on_mouse_press(self, event):
        """处理鼠标按下事件"""
        if event.inaxes != self.ax:
            return
        
        # 停止任何悬停计时器
        self.tooltip_timer.stop()
        self.tooltip_active = False
        
        # 检查是否点击了节点
        for node_patch, station_id in self.nodes.items():
            if node_patch.contains(event)[0]:
                self.dragging_node = station_id
                
                # 保存原始属性
                self.node_props = {
                    'facecolor': node_patch.get_facecolor(),
                    'edgecolor': node_patch.get_edgecolor(),
                    'linestyle': node_patch.get_linestyle(),
                    'linewidth': node_patch.get_linewidth(),
                    'alpha': node_patch.get_alpha()
                }
                
                # 应用高亮样式
                node_patch.set_facecolor(self.highlight_style['facecolor'])
                node_patch.set_edgecolor(self.highlight_style['edgecolor'])
                node_patch.set_linestyle(self.highlight_style['linestyle'])
                node_patch.set_linewidth(self.highlight_style['linewidth'])
                node_patch.set_alpha(self.highlight_style['alpha'])
                
                self.draw()
                return
        
        # 如果没有点击节点，检查是否开始平移
        self._pan_start = (event.xdata, event.ydata)
    
    def on_mouse_release(self, event):
        """处理鼠标释放事件"""
        if self.dragging_node is not None:
            # 恢复节点样式
            for node_patch, station_id in self.nodes.items():
                if station_id == self.dragging_node:
                    node_patch.set_facecolor(self.node_props['facecolor'])
                    node_patch.set_edgecolor(self.node_props['edgecolor'])
                    node_patch.set_linestyle(self.node_props['linestyle'])
                    node_patch.set_linewidth(self.node_props['linewidth'])
                    node_patch.set_alpha(self.node_props['alpha'])
                    break
            
            self.dragging_node = None
            self.node_props = None
            self.draw()
        
        self._pan_start = None
    
    def on_mouse_move(self, event):
        """处理鼠标移动事件"""
        if event.inaxes != self.ax:
            return
        
        # 如果正在拖动节点
        if self.dragging_node is not None:
            # 更新节点位置
            station = self.subway_graph.get_station(self.dragging_node)
            station.position = (event.xdata, event.ydata)
            
            # 更新NetworkX图中的节点位置
            G = self.subway_graph.to_networkx()
            G.nodes[self.dragging_node]['pos'] = (event.xdata, event.ydata)
            
            # 更新节点补丁位置
            for node_patch, station_id in self.nodes.items():
                if station_id == self.dragging_node:
                    # 获取当前矩形的属性
                    width = node_patch.get_width()
                    height = node_patch.get_height()
                    
                    # 更新矩形位置
                    node_patch.set_xy((event.xdata - width/2, event.ydata - height/2))
                    
                    # 更新ID标签位置
                    self.node_labels[station_id].set_position((event.xdata, event.ydata))
                    
                    # 更新站点名称标签位置
                    # 计算2毫米在数据坐标中的值
                    bbox = self.ax.get_window_extent().transformed(self.fig.dpi_scale_trans.inverted())
                    width_fig, height_fig = bbox.width, bbox.height
                    xlim = self.ax.get_xlim()
                    ylim = self.ax.get_ylim()
                    x_mm_per_unit = (xlim[1] - xlim[0]) / (width_fig * 25.4)  # 每毫米对应的x坐标单位
                    offset = 2 * x_mm_per_unit  # 2毫米的偏移
                    
                    self.station_names[station_id].set_position((
                        event.xdata + width/2 + offset, 
                        event.ydata
                    ))
                    break
            
            # 更新地图
            self.update_map()
        
        # 如果没有拖动，处理悬停效果
        elif self._pan_start is None:
            hovered_node = None
            for node_patch, station_id in self.nodes.items():
                if node_patch.contains(event)[0]:
                    hovered_node = station_id
                    break
            
            # 如果悬停在不同节点上，更新悬停状态
            if hovered_node != self.tooltip_node:
                self.tooltip_timer.stop()
                self.tooltip_node = hovered_node
                
                if hovered_node is not None:
                    # 设置短暂延迟后显示提示
                    self.tooltip_timer.start(500)  # 500ms延迟
                else:
                    # 移出节点，隐藏提示
                    QToolTip.hideText()
                    self.tooltip_active = False
    
    def on_leave_figure(self, event):
        """处理鼠标离开画布事件"""
        self.tooltip_timer.stop()
        QToolTip.hideText()
        self.tooltip_active = False
        self.tooltip_node = None
    
    def show_tooltip(self):
        """显示节点气泡提示"""
        if self.tooltip_node is not None:
            station = self.subway_graph.get_station(self.tooltip_node)
            if station:
                # 构建气泡提示内容
                tooltip_text = f"<b>站点名称:</b> {station.name}<br/>"
                tooltip_text += f"<b>站点ID:</b> {station.station_id}<br/>"
                tooltip_text += f"<b>坐标:</b> ({station.position[0]:.4f}, {station.position[1]:.4f})<br/>"
                tooltip_text += "<b>经过线路:</b> " + ", ".join(sorted(station.lines))
                
                # 获取鼠标位置并转换为屏幕坐标
                mouse_pos = QCursor.pos()
                
                # 显示气泡提示
                QToolTip.showText(mouse_pos, tooltip_text, self)
                self.tooltip_active = True
    
    def on_scroll(self, event):
        """处理鼠标滚轮事件（缩放）"""
        if event.inaxes != self.ax:
            return
        
        # 缩放因子
        scale_factor = 1.1 if event.button == 'up' else 0.9
        
        # 获取当前视图范围
        xlim = self.ax.get_xlim()
        ylim = self.ax.get_ylim()
        
        # 计算缩放中心
        x_center = (xlim[0] + xlim[1]) / 2
        y_center = (ylim[0] + ylim[1]) / 2
        
        # 应用缩放
        new_width = (xlim[1] - xlim[0]) * scale_factor
        new_height = (ylim[1] - ylim[0]) * scale_factor
        
        self.ax.set_xlim(x_center - new_width/2, x_center + new_width/2)
        self.ax.set_ylim(y_center - new_height/2, y_center + new_height/2)
        
        self.draw()
    
    def reset_view(self):
        """重置视图到初始状态"""
        if self._initial_xlim is not None and self._initial_ylim is not None:
            self.ax.set_xlim(self._initial_xlim)
            self.ax.set_ylim(self._initial_ylim)
            self.draw()
    
    def set_node_style(self, facecolor=None, edgecolor=None, linestyle=None, linewidth=None, alpha=None):
        """设置节点样式"""
        if facecolor is not None:
            self.node_style['facecolor'] = facecolor
        if edgecolor is not None:
            self.node_style['edgecolor'] = edgecolor
        if linestyle is not None:
            self.node_style['linestyle'] = linestyle
        if linewidth is not None:
            self.node_style['linewidth'] = linewidth
        if alpha is not None:
            self.node_style['alpha'] = alpha
        
        # 更新地图以应用新样式
        self.update_map()


class SubwayVisualizer(QMainWindow):
    """地铁线路图可视化界面"""
    def __init__(self, subway_graph):
        super().__init__()
        self.subway_graph = subway_graph
        self.selected_station = None
        
        # 创建NetworkX图用于可视化
        self.G = self.subway_graph.to_networkx()
        
        # 设置窗口属性
        self.setWindowTitle("广州地铁线路图")
        self.resize(1200, 800)
        
        # 创建中心部件
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        
        # 创建主布局
        self.main_layout = QHBoxLayout(self.central_widget)
        
        # 创建分割器
        self.splitter = QSplitter(Qt.Horizontal)
        self.main_layout.addWidget(self.splitter)
        
        # 创建工具栏
        self.create_toolbar()
        
        # 创建控制面板
        self.create_control_panel()
        
        # 创建地图显示区域
        self.create_map_display()
        
        # 创建站点信息显示区域
        self.create_station_info_panel()
        
        # 创建状态栏
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage("请选择一个站点查看详细信息")
        
        # 应用网格布局
        self.update_layout('grid')
    
    def create_toolbar(self):
        """创建工具栏"""
        toolbar = QToolBar("工具栏")
        self.addToolBar(toolbar)
        
        # 重置视图动作
        reset_action = QAction("重置视图", self)
        reset_action.triggered.connect(self.reset_view)
        toolbar.addAction(reset_action)
        
        # 随机布局动作
        random_layout_action = QAction("随机布局", self)
        random_layout_action.triggered.connect(lambda: self.update_layout('random'))
        toolbar.addAction(random_layout_action)
        
        # 圆形布局动作
        circular_layout_action = QAction("圆形布局", self)
        circular_layout_action.triggered.connect(lambda: self.update_layout('circular'))
        toolbar.addAction(circular_layout_action)
        
        # 弹簧布局动作
        spring_layout_action = QAction("弹簧布局", self)
        spring_layout_action.triggered.connect(lambda: self.update_layout('spring'))
        toolbar.addAction(spring_layout_action)
        
        # 网格布局动作
        grid_layout_action = QAction("网格布局", self)
        grid_layout_action.triggered.connect(lambda: self.update_layout('grid'))
        toolbar.addAction(grid_layout_action)
    
    def create_control_panel(self):
        """创建控制面板"""
        control_widget = QWidget()
        control_layout = QVBoxLayout(control_widget)
        control_layout.setAlignment(Qt.AlignTop)
        
        # 站点选择
        station_group = QWidget()
        station_layout = QVBoxLayout(station_group)
        station_layout.setAlignment(Qt.AlignTop)
        
        station_label = QLabel("选择站点:")
        self.station_combo = QComboBox()
        station_names = [f"{station.station_id}: {station.name}" for station in self.subway_graph.get_all_stations()]
        station_names.sort()
        self.station_combo.addItems(station_names)
        self.station_combo.currentTextChanged.connect(self.on_station_selected)
        
        station_info_btn = QPushButton("显示站点信息")
        station_info_btn.clicked.connect(self.show_station_info)
        
        station_layout.addWidget(station_label)
        station_layout.addWidget(self.station_combo)
        station_layout.addWidget(station_info_btn)
        
        # 路径规划
        path_group = QWidget()
        path_layout = QVBoxLayout(path_group)
        path_layout.setAlignment(Qt.AlignTop)
        
        path_label = QLabel("路径规划")
        start_label = QLabel("起点:")
        self.start_combo = QComboBox()
        self.start_combo.addItems(station_names)
        
        end_label = QLabel("终点:")
        self.end_combo = QComboBox()
        self.end_combo.addItems(station_names)
        
        path_btn = QPushButton("计算最短路径")
        path_btn.clicked.connect(self.calculate_path)
        
        path_layout.addWidget(path_label)
        path_layout.addWidget(start_label)
        path_layout.addWidget(self.start_combo)
        path_layout.addWidget(end_label)
        path_layout.addWidget(self.end_combo)
        path_layout.addWidget(path_btn)
        
        # 节点样式设置
        style_group = QWidget()
        style_layout = QVBoxLayout(style_group)
        style_layout.setAlignment(Qt.AlignTop)
        
        style_label = QLabel("节点样式设置")
        style_label.setStyleSheet("font-weight: bold;")
        
        # 填充颜色选择
        color_label = QLabel("填充颜色:")
        self.color_combo = QComboBox()
        self.color_combo.addItems(["#b3cde0", "#ff9999", "#99ff99", "#9999ff", "#ffff99"])
        self.color_combo.currentTextChanged.connect(self.update_node_style)
        
        # 边框样式选择
        border_label = QLabel("边框样式:")
        self.border_combo = QComboBox()
        self.border_combo.addItems(["- (实线)", "-- (虚线)", "-. (点划线)", ": (虚线点)"])
        self.border_combo.currentIndexChanged.connect(self.update_node_style)
        
        # 边框宽度选择
        width_label = QLabel("边框宽度:")
        self.width_combo = QComboBox()
        self.width_combo.addItems(["1.0", "1.5", "2.0", "2.5", "3.0"])
        self.width_combo.currentTextChanged.connect(self.update_node_style)
        
        # 应用样式按钮
        apply_style_btn = QPushButton("应用样式")
        apply_style_btn.clicked.connect(self.update_node_style)
        
        style_layout.addWidget(style_label)
        style_layout.addWidget(color_label)
        style_layout.addWidget(self.color_combo)
        style_layout.addWidget(border_label)
        style_layout.addWidget(self.border_combo)
        style_layout.addWidget(width_label)
        style_layout.addWidget(self.width_combo)
        style_layout.addWidget(apply_style_btn)
        
        # 所有站点信息
        all_stations_btn = QPushButton("显示所有站点信息")
        all_stations_btn.clicked.connect(self.show_all_stations)
        
        # 重置视图
        reset_btn = QPushButton("重置视图")
        reset_btn.clicked.connect(self.reset_view)
        
        # 添加到控制面板
        control_layout.addWidget(station_group)
        control_layout.addSpacing(20)
        control_layout.addWidget(path_group)
        control_layout.addSpacing(20)
        control_layout.addWidget(style_group)
        control_layout.addSpacing(20)
        control_layout.addWidget(all_stations_btn)
        control_layout.addSpacing(20)
        control_layout.addWidget(reset_btn)
        
        # 添加到分割器
        self.splitter.addWidget(control_widget)
        self.splitter.setSizes([250, 650, 300])  # 初始大小比例
    
    def create_map_display(self):
        """创建地图显示区域"""
        map_widget = QWidget()
        map_layout = QVBoxLayout(map_widget)
        
        # 创建支持交互的Matplotlib画布
        self.canvas = InteractiveMplCanvas(map_widget, width=10, height=8, dpi=100)
        self.canvas.set_subway_graph(self.subway_graph)
        
        map_layout.addWidget(self.canvas)
        
        # 添加到分割器
        self.splitter.addWidget(map_widget)
    
    def create_station_info_panel(self):
        """创建站点信息显示面板"""
        self.info_widget = QWidget()
        self.info_layout = QVBoxLayout(self.info_widget)
        
        # 标题
        self.info_title = QLabel("站点信息")
        self.info_title.setAlignment(Qt.AlignCenter)
        self.info_title.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 10px;")
        
        # 信息标签
        self.info_content = QLabel("请选择一个站点查看详细信息")
        self.info_content.setWordWrap(True)
        self.info_content.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        
        # 添加到布局
        self.info_layout.addWidget(self.info_title)
        self.info_layout.addWidget(self.info_content)
        
        # 添加到分割器
        self.splitter.addWidget(self.info_widget)
    
    def update_map(self, highlight_path=None):
        """更新地图显示"""
        self.canvas.update_map(highlight_path)
    
    def update_layout(self, layout_type):
        """更新图的布局"""
        if layout_type == 'random':
            pos = nx.random_layout(self.G)
        elif layout_type == 'circular':
            pos = nx.circular_layout(self.G)
        elif layout_type == 'spring':
            pos = nx.spring_layout(self.G, k=0.15, iterations=50)
        elif layout_type == 'grid':
            pos = nx.spectral_layout(self.G)  # 使用spectral作为网格布局的近似
        
        # 更新站点位置
        for node_id, (x, y) in pos.items():
            station = self.subway_graph.get_station(node_id)
            if station:
                station.position = (x, y)
        
        # 更新地图
        self.update_map()
    
    def on_station_selected(self, text):
        """处理站点选择事件"""
        if text:
            station_id = int(text.split(':')[0])
            self.selected_station = station_id
            self.statusBar.showMessage(f"已选择站点: {self.subway_graph.get_station(station_id).name}")
            self.update_station_info(station_id)
    
    def update_station_info(self, station_id):
        """更新站点信息显示"""
        station = self.subway_graph.get_station(station_id)
        if station:
            info = f"<b>站点名称:</b> {station.name}<br/><br/>"
            info += f"<b>站点ID:</b> {station.station_id}<br/><br/>"
            info += f"<b>坐标:</b> ({station.position[0]:.4f}, {station.position[1]:.4f})<br/><br/>"
            info += "<b>经过线路:</b> " + ", ".join(sorted(station.lines))
            
            # 更新信息面板
            self.info_title.setText(f"站点信息: {station.name}")
            self.info_content.setText(info)
    
    def show_station_info(self):
        """显示站点信息"""
        if self.selected_station is not None:
            station = self.subway_graph.get_station(self.selected_station)
            if station:
                info = f"站点名称: {station.name}\n"
                info += f"站点ID: {station.station_id}\n"
                info += f"坐标: ({station.position[0]:.4f}, {station.position[1]:.4f})\n"
                info += "经过线路: " + ", ".join(sorted(station.lines))
                
                QMessageBox.information(self, "站点信息", info)
    
    def calculate_path(self):
        """计算并显示最短路径"""
        start_text = self.start_combo.currentText()
        end_text = self.end_combo.currentText()
        
        if not start_text or not end_text:
            QMessageBox.warning(self, "警告", "请选择起点和终点")
            return
        
        start_id = int(start_text.split(':')[0])
        end_id = int(end_text.split(':')[0])
        
        if start_id == end_id:
            QMessageBox.warning(self, "警告", "起点和终点不能相同")
            return
        
        path = self.subway_graph.get_shortest_path(start_id, end_id)
        
        if path:
            # 构建路径信息
            path_info = "最短路径:\n"
            path_info += f"起点: {self.subway_graph.get_station(start_id).name}\n"
            path_info += f"终点: {self.subway_graph.get_station(end_id).name}\n"
            path_info += f"总站点数: {len(path)}\n\n"
            
            path_info += "详细路径:\n"
            for i in range(len(path) - 1):
                current_id = path[i]
                next_id = path[i + 1]
                line = self.subway_graph.get_neighbors(current_id)[next_id]['line']
                path_info += f"{i+1}. {self.subway_graph.get_station(current_id).name} -> "
                path_info += f"{self.subway_graph.get_station(next_id).name} ({line})\n"
            
            # 显示路径信息
            QMessageBox.information(self, "路径规划结果", path_info)
            
            # 高亮显示路径
            self.update_map(path)
        else:
            QMessageBox.warning(self, "错误", "无法找到从起点到终点的路径")
    
    def update_node_style(self):
        """更新节点样式"""
        facecolor = self.color_combo.currentText()
        
        border_index = self.border_combo.currentIndex()
        linestyles = ['-', '--', '-.', ':']
        linestyle = linestyles[border_index]
        
        linewidth = float(self.width_combo.currentText())
        
        # 更新画布节点样式
        self.canvas.set_node_style(
            facecolor=facecolor,
            linestyle=linestyle,
            linewidth=linewidth
        )
    
    def show_all_stations(self):
        """显示所有站点信息"""
        # 创建对话框
        dialog = QWidget(self)
        dialog.setWindowTitle("所有站点信息")
        dialog.resize(600, 400)
        
        # 创建布局
        layout = QVBoxLayout(dialog)
        
        # 创建树状控件
        tree = QTreeWidget()
        tree.setHeaderLabels(["站点ID", "站点名称", "坐标", "经过线路"])
        
        # 添加所有站点信息
        stations = self.subway_graph.get_all_stations()
        for station in stations:
            item = QTreeWidgetItem(tree)
            item.setText(0, str(station.station_id))
            item.setText(1, station.name)
            item.setText(2, f"({station.position[0]:.4f}, {station.position[1]:.4f})")
            item.setText(3, ", ".join(sorted(station.lines)))
        
        # 添加到布局
        layout.addWidget(tree)
        
        # 显示对话框
        dialog.show()
    
    def reset_view(self):
        """重置视图"""
        self.canvas.reset_view()


def main():
    """主函数"""
    # 创建应用
    app = QApplication(sys.argv)
    
    # 创建广州地铁图
    subway_graph = create_guangzhou_subway_graph()
    
    # 创建可视化器
    visualizer = SubwayVisualizer(subway_graph)
    
    # 显示窗口
    visualizer.show()
    
    # 运行应用
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()        

# 配置文件格式：使用清晰的文本格式，分为站点定义、线路定义和换乘站连接三部分
# 自动检测与创建：程序会自动检查配置文件是否存在，不存在则创建默认配置
# 错误处理：包含完整的错误处理机制，确保配置文件读取和写入的稳定性
# 向后兼容：如果配置文件加载失败，仍然会使用原有的硬编码数据
# 易于扩展：配置文件格式清晰，易于添加新的线路和站点