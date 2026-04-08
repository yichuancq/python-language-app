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
from matplotlib.patches import Circle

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
        self.node_labels = {}  # 存储节点标签
        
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
        
        # 计算节点大小以适应ID
        max_id_length = max(len(str(node)) for node in G.nodes())
        # 基于ID长度动态调整节点大小
        node_size = 150 + max_id_length * 20  # 基础大小 + 每个字符增加的大小
        
        # 绘制节点并保存节点对象
        node_collection = nx.draw_networkx_nodes(
            G, pos, node_size=node_size, node_color=node_colors,
            alpha=0.9, edgecolors='k', linewidths=1.0, ax=self.ax
        )
        
        # 为每个节点创建圆形补丁并存储节点ID
        for i, node in enumerate(G.nodes()):
            x, y = pos[node]
            # 根据节点大小计算半径
            radius = math.sqrt(node_size / math.pi) / 1000  # 转换为坐标单位
            circle = Circle((x, y), radius, facecolor=node_colors[i], edgecolor='k', linewidth=1.0, alpha=0.9)
            self.ax.add_patch(circle)
            self.nodes[circle] = node
            
            # 只显示节点ID作为标签
            label = self.ax.text(
                x, y, str(node),
                horizontalalignment='center',
                verticalalignment='center',
                fontsize=8,
                fontweight='bold',
                color='black',
                bbox=dict(facecolor='white', alpha=0.5, boxstyle='circle,pad=0.1')
            )
            self.node_labels[node] = label
        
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
                self.node_props = node_patch.get_facecolor()
                node_patch.set_facecolor('#ff0000')  # 高亮选中的节点
                self.draw()
                return
        
        # 如果没有点击节点，检查是否开始平移
        self._pan_start = (event.xdata, event.ydata)
    
    def on_mouse_release(self, event):
        """处理鼠标释放事件"""
        if self.dragging_node is not None:
            # 恢复节点颜色
            for node_patch, station_id in self.nodes.items():
                if station_id == self.dragging_node:
                    node_patch.set_facecolor(self.node_props)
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
                    node_patch.center = (event.xdata, event.ydata)
                    # 更新标签位置
                    self.node_labels[station_id].set_position((event.xdata, event.ydata))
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
        
        # 创建状态栏
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage("请选择一个站点查看详细信息")
        
        # 初始化地图显示
        self.update_map()
    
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
        control_layout.addWidget(all_stations_btn)
        control_layout.addSpacing(20)
        control_layout.addWidget(reset_btn)
        
        # 添加到分割器
        self.splitter.addWidget(control_widget)
        self.splitter.setSizes([300, 900])  # 初始大小比例
    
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
            station.position = (x, y)
        
        # 更新地图
        self.update_map()
        self.statusBar.showMessage(f"已应用{layout_type}布局")
    
    def on_station_selected(self, selection):
        """处理站点选择事件"""
        if selection:
            station_id = int(selection.split(":")[0])
            self.selected_station = station_id
            self.statusBar.showMessage(f"已选择站点: {self.subway_graph.get_station(station_id).name}")
    
    def show_station_info(self):
        """显示选中站点的详细信息"""
        if not self.selected_station:
            QMessageBox.information(self, "提示", "请先选择一个站点")
            return
        
        station = self.subway_graph.get_station(self.selected_station)
        if not station:
            QMessageBox.critical(self, "错误", "未找到该站点")
            return
        
        # 创建信息窗口
        info_window = QWidget()
        info_window.setWindowTitle(f"站点信息: {station.name}")
        info_window.setGeometry(100, 100, 400, 300)
        
        layout = QVBoxLayout(info_window)
        
        # 站点基本信息
        id_label = QLabel(f"站点ID: {station.station_id}")
        id_label.setStyleSheet("font-weight: bold; font-size: 12pt;")
        
        name_label = QLabel(f"站点名称: {station.name}")
        name_label.setStyleSheet("font-weight: bold; font-size: 12pt;")
        
        pos_label = QLabel(f"坐标: {station.position}")
        
        # 经过线路
        lines_label = QLabel("经过线路:")
        lines_label.setStyleSheet("font-weight: bold;")
        
        lines_list = QWidget()
        lines_layout = QVBoxLayout(lines_list)
        lines_layout.setAlignment(Qt.AlignTop)
        
        for line in sorted(station.lines):
            line_item = QLabel(f"- {line}")
            lines_layout.addWidget(line_item)
        
        # 相邻站点
        neighbors_label = QLabel("相邻站点:")
        neighbors_label.setStyleSheet("font-weight: bold;")
        
        neighbors_list = QWidget()
        neighbors_layout = QVBoxLayout(neighbors_list)
        neighbors_layout.setAlignment(Qt.AlignTop)
        
        neighbors = self.subway_graph.get_neighbors(station.station_id)
        for neighbor_id, data in neighbors.items():
            neighbor = self.subway_graph.get_station(neighbor_id)
            neighbor_item = QLabel(f"- {neighbor.name} ({data['line']})")
            neighbors_layout.addWidget(neighbor_item)
        
        # 添加到布局
        layout.addWidget(id_label)
        layout.addWidget(name_label)
        layout.addWidget(pos_label)
        layout.addSpacing(10)
        layout.addWidget(lines_label)
        layout.addWidget(lines_list)
        layout.addSpacing(10)
        layout.addWidget(neighbors_label)
        layout.addWidget(neighbors_list)
        
        info_window.show()
    
    def calculate_path(self):
        """计算并显示最短路径"""
        start_selection = self.start_combo.currentText()
        end_selection = self.end_combo.currentText()
        
        if not start_selection or not end_selection:
            QMessageBox.information(self, "提示", "请选择起点和终点")
            return
        
        start_id = int(start_selection.split(":")[0])
        end_id = int(end_selection.split(":")[0])
        
        path = self.subway_graph.get_shortest_path(start_id, end_id)
        
        if not path:
            QMessageBox.information(self, "结果", "未找到可行路径")
            self.update_map()
            return
        
        # 显示路径信息
        path_info = f"从 {self.subway_graph.get_station(start_id).name} 到 {self.subway_graph.get_station(end_id).name} 的最短路径:\n\n"
        for i in range(len(path) - 1):
            current = path[i]
            next_station = path[i+1]
            line = self.subway_graph.adjacency[current][next_station]['line']
            path_info += f"{i+1}. {self.subway_graph.get_station(current).name} -> {self.subway_graph.get_station(next_station).name} ({line})\n"
        
        QMessageBox.information(self, "路径信息", path_info)
        
        # 更新地图显示路径
        self.update_map(highlight_path=path)
    
    def show_all_stations(self):
        """显示所有站点信息"""
        all_stations = self.subway_graph.get_all_stations()
        
        # 创建信息窗口
        info_window = QWidget()
        info_window.setWindowTitle("所有站点信息")
        info_window.setGeometry(100, 100, 600, 500)
        
        layout = QVBoxLayout(info_window)
        
        # 创建表格
        tree = QTreeWidget()
        tree.setColumnCount(4)
        tree.setHeaderLabels(["ID", "站点名称", "坐标", "经过线路"])
        
        # 添加数据
        for station in sorted(all_stations, key=lambda s: s.station_id):
            lines = ", ".join(sorted(station.lines))
            item = QTreeWidgetItem([str(station.station_id), station.name, str(station.position), lines])
            tree.addTopLevelItem(item)
        
        # 调整列宽
        tree.setColumnWidth(0, 80)
        tree.setColumnWidth(1, 150)
        tree.setColumnWidth(2, 150)
        tree.setColumnWidth(3, 200)
        
        # 添加到布局
        layout.addWidget(tree)
        
        info_window.show()
    
    def reset_view(self):
        """重置视图"""
        self.station_combo.setCurrentIndex(0)
        self.start_combo.setCurrentIndex(0)
        self.end_combo.setCurrentIndex(0)
        self.selected_station = None
        self.statusBar.showMessage("请选择一个站点查看详细信息")
        self.canvas.reset_view()
        self.update_map()


if __name__ == "__main__":
    # 创建广州地铁图
    subway_graph = create_guangzhou_subway_graph()
    
    # 创建GUI应用
    app = QApplication(sys.argv)
    window = SubwayVisualizer(subway_graph)
    window.show()
    sys.exit(app.exec_())