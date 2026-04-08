import sys
import networkx as nx
import matplotlib.pyplot as plt
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QComboBox, QPushButton, 
                            QMessageBox, QToolBar, QAction, QStatusBar, 
                            QSplitter)
from PyQt5.QtCore import Qt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.colors as mcolors
from PyQt5.QtWidgets import QSizePolicy
import matplotlib.patches as mpatches
import matplotlib.lines as mlines
from matplotlib.font_manager import FontProperties

# 设置中文字体
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]

class SubwayStation:
    """地铁站类"""
    def __init__(self, station_id, name, position=None, lines=None):
        self.station_id = station_id
        self.name = name
        self.position = position  # 格式: (x, y)
        self.lines = lines or []  # 经过该站的线路列表
    
    def add_line(self, line):
        """添加线路"""
        if line not in self.lines:
            self.lines.append(line)
    
    def __str__(self):
        return f"{self.name}({self.station_id})"

class SubwayLine:
    """地铁线路类"""
    def __init__(self, line_id, name, color):
        self.line_id = line_id
        self.name = name
        self.color = color  # 线路颜色，例如 "#FF0000"
        self.stations = []  # 线路上的站点列表
    
    def add_station(self, station, index=None):
        """添加站点到线路"""
        if station not in self.stations:
            if index is not None:
                self.stations.insert(index, station)
            else:
                self.stations.append(station)
            station.add_line(self.name)
    
    def get_station_index(self, station):
        """获取站点在线路中的索引"""
        return self.stations.index(station) if station in self.stations else -1
    
    def get_next_station(self, station):
        """获取线路中下一个站点"""
        index = self.get_station_index(station)
        if index != -1 and index < len(self.stations) - 1:
            return self.stations[index + 1]
        return None
    
    def get_prev_station(self, station):
        """获取线路中上一个站点"""
        index = self.get_station_index(station)
        if index > 0:
            return self.stations[index - 1]
        return None
    
    def __str__(self):
        return f"{self.name}线"

class SubwayGraph:
    """地铁图类"""
    def __init__(self):
        self.stations = {}  # 站点字典，键为站点ID，值为SubwayStation对象
        self.lines = {}  # 线路字典，键为线路ID，值为SubwayLine对象
    
    def add_station(self, station_id, name, position=None):
        """添加站点"""
        if station_id not in self.stations:
            station = SubwayStation(station_id, name, position)
            self.stations[station_id] = station
            return station
        return self.stations[station_id]
    
    def add_line(self, line_id, name, color):
        """添加线路"""
        if line_id not in self.lines:
            line = SubwayLine(line_id, name, color)
            self.lines[line_id] = line
            return line
        return self.lines[line_id]
    
    def add_edge(self, station1_id, station2_id, line_id):
        """添加边（两个站点之间的连接）"""
        if station1_id in self.stations and station2_id in self.stations:
            if line_id in self.lines:
                line = self.lines[line_id]
                station1 = self.stations[station1_id]
                station2 = self.stations[station2_id]
                
                # 将站点添加到线路
                if station1 not in line.stations:
                    line.add_station(station1)
                if station2 not in line.stations:
                    line.add_station(station2)
    
    def get_station(self, station_id):
        """获取站点"""
        return self.stations.get(station_id)
    
    def get_line(self, line_id):
        """获取线路"""
        return self.lines.get(line_id)
    
    def get_all_stations(self):
        """获取所有站点"""
        return list(self.stations.values())
    
    def get_all_lines(self):
        """获取所有线路"""
        return list(self.lines.values())
    
    def to_networkx(self):
        """转换为NetworkX图"""
        G = nx.Graph()
        
        # 添加节点
        for station_id, station in self.stations.items():
            G.add_node(station_id, name=station.name, pos=station.position, lines=station.lines)
        
        # 添加边
        for line_id, line in self.lines.items():
            for i in range(len(line.stations) - 1):
                station1 = line.stations[i]
                station2 = line.stations[i + 1]
                G.add_edge(station1.station_id, station2.station_id, line=line.name, color=line.color)
        
        return G
    
    def get_shortest_path(self, start_id, end_id):
        """计算最短路径"""
        G = self.to_networkx()
        try:
            path = nx.shortest_path(G, source=start_id, target=end_id)
            return path
        except nx.NetworkXNoPath:
            return None

class InteractiveMplCanvas(FigureCanvas):
    """交互式Matplotlib画布"""
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
        
        # FigureCanvas.setSizePolicy(self,
        #                            QWidget.Expanding,
        #                            QWidget.Expanding)
        # FigureCanvas.updateGeometry(self)

           # 修改这里，使用正确的枚举值
        FigureCanvas.setSizePolicy(self,
                                   QSizePolicy.Expanding,
                                   QSizePolicy.Expanding)
        FigureCanvas.updateGeometry(self)
        
        
        self.subway_graph = None
        self.selected_node = None
        self.path = None
        
        # 节点样式设置
        self.node_facecolor = "#b3cde0"
        self.node_linestyle = "-"
        self.node_linewidth = 0.8  # 减小默认边框宽度
        self.node_alpha = 0.7
        
        # 初始化鼠标交互
        self.init_mouse_interaction()
    
    def init_mouse_interaction(self):
        """初始化鼠标交互"""
        self.mpl_connect('button_press_event', self.on_mouse_click)
        self.mpl_connect('scroll_event', self.on_mouse_scroll)
        self.mpl_connect('motion_notify_event', self.on_mouse_move)
        
        # 缩放和平移相关变量
        self.panning = False
        self.start_x = 0
        self.start_y = 0
        self.xlim = None
        self.ylim = None
    
    def set_subway_graph(self, subway_graph):
        """设置地铁图"""
        self.subway_graph = subway_graph
    
    def set_node_style(self, facecolor="#b3cde0", linestyle="-", linewidth=1.0, alpha=0.7):
        """设置节点样式"""
        self.node_facecolor = facecolor
        self.node_linestyle = linestyle
        self.node_linewidth = linewidth
        self.node_alpha = alpha
        self.update_map()
    def update_map(self, path=None):
        """更新地图显示"""
        self.path = path
        self.axes.clear()
        
        if not self.subway_graph:
            return
            
        # 获取NetworkX图
        G = self.subway_graph.to_networkx()
        
        # 获取节点位置
        pos = {node: G.nodes[node]['pos'] for node in G.nodes()}
        
        # 计算视图范围，用于动态调整节点边框宽度
        x_coords = [x for x, y in pos.values()]
        y_coords = [y for x, y in pos.values()]
        x_min, x_max = min(x_coords), max(x_coords)
        y_min, y_max = min(y_coords), max(y_coords)
        view_width = x_max - x_min
        view_height = y_max - y_min
        
        # 绘制边（线路）
        for u, v, data in G.edges(data=True):
            line_color = data.get('color', '#000000')
            line_name = data.get('line', '')
            
            # 检查此边是否在路径中
            if path and (u in path and v in path and abs(path.index(u) - path.index(v)) == 1):
                # 路径中的边用更粗的线高亮显示
                self.axes.plot([pos[u][0], pos[v][0]], [pos[u][1], pos[v][1]], 
                            color=line_color, linewidth=3.0, zorder=1)
            else:
                # 普通边
                self.axes.plot([pos[u][0], pos[v][0]], [pos[u][1], pos[v][1]], 
                            color=line_color, linewidth=1.5, zorder=1)
        
        # 绘制节点
        node_colors = []
        node_sizes = []
        node_edgecolors = []
        node_linewidths = []
        
        for node in G.nodes():
            # 如果是选中的节点，使用不同的颜色和大小
            if node == self.selected_node:
                node_colors.append("#FF5733")  # 高亮颜色
                node_sizes.append(400)
                node_edgecolors.append("#FF0000")
                node_linewidths.append(self.node_linewidth * 1.5)  # 选中节点边框更粗
            else:
                node_colors.append(self.node_facecolor)
                node_sizes.append(250)
                node_edgecolors.append("#000000")
                
                # 根据视图范围动态调整边框宽度，防止在放大时边框过粗
                scaled_linewidth = self.node_linewidth * min(view_width, view_height) / 10.0
                node_linewidths.append(min(scaled_linewidth, 2.0))  # 限制最大边框宽度
        
        # 修改这里：不直接使用zorder参数，而是后续设置
        nodes = nx.draw_networkx_nodes(G, pos, ax=self.axes, 
                                    node_color=node_colors,
                                    node_size=node_sizes,
                                    edgecolors=node_edgecolors,
                                    linewidths=node_linewidths,
                                    alpha=self.node_alpha)
        nodes.set_zorder(2)  # 设置节点的zorder
        
        # 绘制节点标签
        for node, (x, y) in pos.items():
            station = self.subway_graph.get_station(node)
            if station:
                # 如果是选中的节点，标签字体更大
                if node == self.selected_node:
                    font_size = 10
                    font_weight = 'bold'
                else:
                    font_size = 8
                    font_weight = 'normal'
                
                # 显示站点名称和线路
                self.axes.text(x, y, station.name, 
                            fontsize=font_size, 
                            ha='center', va='center',
                            bbox=dict(facecolor='white', alpha=0.8, boxstyle='round,pad=0.2'),
                            fontweight=font_weight,
                            zorder=3)
        
        # 添加图例
        lines = self.subway_graph.get_all_lines()
        legend_items = []
        
        for line in lines:
            legend_items.append(mlines.Line2D([], [], color=line.color, lw=2, label=line.name))
        
        self.axes.legend(handles=legend_items, loc='upper right', frameon=True)
        
        # 设置坐标轴
        self.axes.set_aspect('equal')
        self.axes.axis('off')
        
        # 保存初始视图范围，用于重置视图
        if self.xlim is None and self.ylim is None:
            self.xlim = self.axes.get_xlim()
            self.ylim = self.axes.get_ylim()
        
        # 更新画布
        self.fig.tight_layout()
        self.draw()
    
    def on_mouse_click(self, event):
        """处理鼠标点击事件"""
        if event.inaxes != self.axes:
            return
            
        if event.button == 1:  # 左键点击
            # 获取点击位置附近的节点
            G = self.subway_graph.to_networkx()
            pos = {node: G.nodes[node]['pos'] for node in G.nodes()}
            
            # 计算点击位置与所有节点的距离
            click_x, click_y = event.xdata, event.ydata
            min_dist = float('inf')
            closest_node = None
            
            for node, (x, y) in pos.items():
                dist = ((x - click_x) ** 2 + (y - click_y) ** 2) ** 0.5
                if dist < min_dist and dist < 0.05:  # 设置一个阈值
                    min_dist = dist
                    closest_node = node
            
            # 如果找到附近的节点，选中它
            if closest_node is not None:
                self.selected_node = closest_node
                self.update_map(self.path)
                
                # 通知主窗口更新状态栏
                station = self.subway_graph.get_station(closest_node)
                if station:
                    self.parent().parent().statusBar.showMessage(f"选中站点: {station.name}")
            else:
                # 如果没有点击到节点，取消选择
                self.selected_node = None
                self.update_map(self.path)
        
        elif event.button == 3:  # 右键点击开始平移
            self.panning = True
            self.start_x = event.xdata
            self.start_y = event.ydata
    
    def on_mouse_scroll(self, event):
        """处理鼠标滚轮事件（缩放）"""
        if event.inaxes != self.axes:
            return
            
        # 获取当前视图范围
        xlim = self.axes.get_xlim()
        ylim = self.axes.get_ylim()
        
        x_center = (xlim[0] + xlim[1]) / 2
        y_center = (ylim[0] + ylim[1]) / 2
        
        # 缩放因子
        scale_factor = 0.9 if event.button == 'up' else 1.1
        
        # 计算新的视图范围
        new_x_width = (xlim[1] - xlim[0]) * scale_factor
        new_y_width = (ylim[1] - ylim[0]) * scale_factor
        
        # 以鼠标位置为中心缩放
        mouse_x, mouse_y = event.xdata, event.ydata
        if mouse_x is not None and mouse_y is not None:
            # 计算鼠标位置相对于视图中心的比例
            x_ratio = (mouse_x - xlim[0]) / (xlim[1] - xlim[0])
            y_ratio = (mouse_y - ylim[0]) / (ylim[1] - ylim[0])
            
            # 根据比例计算新的视图范围
            new_x_left = mouse_x - new_x_width * x_ratio
            new_x_right = mouse_x + new_x_width * (1 - x_ratio)
            new_y_bottom = mouse_y - new_y_width * y_ratio
            new_y_top = mouse_y + new_y_width * (1 - y_ratio)
            
            self.axes.set_xlim(new_x_left, new_x_right)
            self.axes.set_ylim(new_y_bottom, new_y_top)
        else:
            # 如果鼠标不在视图内，以视图中心为中心缩放
            self.axes.set_xlim(x_center - new_x_width/2, x_center + new_x_width/2)
            self.axes.set_ylim(y_center - new_y_width/2, y_center + new_y_width/2)
        
        self.draw()
    
    def on_mouse_move(self, event):
        """处理鼠标移动事件"""
        if not self.panning or event.inaxes != self.axes:
            return
            
        # 计算平移量
        dx = event.xdata - self.start_x
        dy = event.ydata - self.start_y
        
        # 获取当前视图范围
        xlim = self.axes.get_xlim()
        ylim = self.axes.get_ylim()
        
        # 更新视图范围
        self.axes.set_xlim(xlim[0] - dx, xlim[1] - dx)
        self.axes.set_ylim(ylim[0] - dy, ylim[1] - dy)
        
        # 更新起始位置
        self.start_x = event.xdata
        self.start_y = event.ydata
        
        self.draw()
    
    def mouseReleaseEvent(self, event):
        """处理鼠标释放事件"""
        super().mouseReleaseEvent(event)
        self.panning = False
    
    def reset_view(self):
        """重置视图到初始状态"""
        if self.xlim and self.ylim:
            self.axes.set_xlim(self.xlim)
            self.axes.set_ylim(self.ylim)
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
        
        # 注意：这里我们不再需要"显示站点信息"按钮，因为信息会直接显示在节点旁边
        
        station_layout.addWidget(station_label)
        station_layout.addWidget(self.station_combo)
        # station_layout.addWidget(station_info_btn)  # 不再需要此按钮
        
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
        
        # 透明度选择
        alpha_label = QLabel("透明度:")
        self.alpha_combo = QComboBox()
        self.alpha_combo.addItems(["0.7", "0.8", "0.9", "1.0"])
        self.alpha_combo.currentTextChanged.connect(self.update_node_style)
        
        style_layout.addWidget(style_label)
        style_layout.addWidget(color_label)
        style_layout.addWidget(self.color_combo)
        style_layout.addWidget(border_label)
        style_layout.addWidget(self.border_combo)
        style_layout.addWidget(width_label)
        style_layout.addWidget(self.width_combo)
        style_layout.addWidget(alpha_label)
        style_layout.addWidget(self.alpha_combo)
        
        # 添加到控制面板
        control_layout.addWidget(station_group)
        control_layout.addWidget(path_group)
        control_layout.addWidget(style_group)
        
        # 添加到分割器
        self.splitter.addWidget(control_widget)
        self.splitter.setSizes([250, 950])  # 设置初始大小比例
    
    def create_map_display(self):
        """创建地图显示区域"""
        self.canvas = InteractiveMplCanvas(self, width=10, height=8, dpi=100)
        self.canvas.set_subway_graph(self.subway_graph)
        self.canvas.update_map()
        
        # 添加到分割器
        self.splitter.addWidget(self.canvas)
    
    def on_station_selected(self, text):
        """处理站点选择事件"""
        if not text:
            return
            
        station_id = int(text.split(':')[0])
        self.selected_station = station_id
        
        # 更新地图，高亮显示选中的站点
        self.canvas.selected_node = station_id
        self.canvas.update_map()
        
        # 更新状态栏
        station = self.subway_graph.get_station(station_id)
        if station:
            self.statusBar.showMessage(f"选中站点: {station.name}")
    
    def calculate_path(self):
        """计算并显示最短路径"""
        start_text = self.start_combo.currentText()
        end_text = self.end_combo.currentText()
        
        if not start_text or not end_text:
            QMessageBox.warning(self, "警告", "请选择起点和终点站点")
            return
            
        start_id = int(start_text.split(':')[0])
        end_id = int(end_text.split(':')[0])
        
        # 计算最短路径
        path = self.subway_graph.get_shortest_path(start_id, end_id)
        
        if path:
            # 更新地图，高亮显示路径
            self.canvas.update_map(path)
            
            # 构建路径文本
            path_text = " -> ".join([str(station_id) for station_id in path])
            
            # 获取站点名称
            station_names = [self.subway_graph.get_station(station_id).name for station_id in path]
            path_name_text = " -> ".join(station_names)
            
            # 显示路径信息
            self.statusBar.showMessage(f"最短路径: {path_name_text}")
            
            # 弹出对话框显示详细路径
            QMessageBox.information(
                self, 
                "最短路径", 
                f"从 {self.subway_graph.get_station(start_id).name} 到 {self.subway_graph.get_station(end_id).name} 的最短路径:\n\n" +
                path_name_text + 
                f"\n\n共 {len(path)-1} 站"
            )
        else:
            QMessageBox.warning(self, "路径计算", "无法找到路径")
    
    def update_layout(self, layout_type):
        """更新图的布局"""
        if layout_type == 'random':
            pos = nx.random_layout(self.G)
        elif layout_type == 'circular':
            pos = nx.circular_layout(self.G)
        elif layout_type == 'spring':
            pos = nx.spring_layout(self.G, k=0.3, iterations=50)
        elif layout_type == 'grid':
            # 自定义网格布局，尝试保留线路的大致方向
            pos = {node: self.G.nodes[node]['pos'] for node in self.G.nodes()}
        else:
            return
            
        # 更新节点位置
        for node, (x, y) in pos.items():
            station = self.subway_graph.get_station(node)
            if station:
                station.position = (x, y)
        
        # 更新地图
        self.canvas.update_map()
        
        # 更新状态栏
        self.statusBar.showMessage(f"应用 {layout_type} 布局")
    
    def reset_view(self):
        """重置视图"""
        self.canvas.reset_view()
        self.statusBar.showMessage("视图已重置")
    
    def update_node_style(self):
        """更新节点样式"""
        facecolor = self.color_combo.currentText()
        
        # 转换边框样式
        linestyle_text = self.border_combo.currentText()
        linestyle_map = {
            "- (实线)": "-",
            "-- (虚线)": "--",
            "-. (点划线)": "-.",
            ": (虚线点)": ":"
        }
        linestyle = linestyle_map.get(linestyle_text, "-")
        
        linewidth = float(self.width_combo.currentText())
        alpha = float(self.alpha_combo.currentText())
        
        # 更新节点样式
        self.canvas.set_node_style(
            facecolor=facecolor,
            linestyle=linestyle,
            linewidth=linewidth,
            alpha=alpha
        )
        
        # 更新状态栏
        self.statusBar.showMessage("节点样式已更新")

def create_guangzhou_subway_graph():
    """创建广州地铁图"""
    subway = SubwayGraph()
    
    # 添加1号线站点
    line1 = subway.add_line(1, "1", "#FF4500")  # 橙色
    s1_1 = subway.add_station(101, "广州东站", (1, 1))
    s1_2 = subway.add_station(102, "体育中心", (2, 1))
    s1_3 = subway.add_station(103, "体育西路", (3, 1))
    s1_4 = subway.add_station(104, "杨箕", (4, 1))
    s1_5 = subway.add_station(105, "东山口", (5, 1))
    s1_6 = subway.add_station(106, "烈士陵园", (6, 1))
    s1_7 = subway.add_station(107, "农讲所", (7, 1))
    s1_8 = subway.add_station(108, "公园前", (8, 1))
    s1_9 = subway.add_station(109, "西门口", (9, 1))
    s1_10 = subway.add_station(110, "陈家祠", (10, 1))
    s1_11 = subway.add_station(111, "长寿路", (11, 1))
    s1_12 = subway.add_station(112, "黄沙", (12, 1))
    
    # 添加2号线站点
    line2 = subway.add_line(2, "2", "#0000CD")  # 蓝色
    s2_1 = subway.add_station(201, "广州南站", (8, 5))
    s2_2 = subway.add_station(202, "石壁", (8, 4))
    s2_3 = subway.add_station(203, "会江", (8, 3))
    s2_4 = subway.add_station(204, "南浦", (8, 2))
    s2_5 = subway.add_station(205, "洛溪", (8, 1))
    s2_6 = subway.add_station(206, "昌岗", (8, 0))
    s2_7 = subway.add_station(207, "江南西", (7, 0))
    s2_8 = subway.add_station(208, "市二宫", (6, 0))
    s2_9 = subway.add_station(209, "海珠广场", (5, 0))
    s2_10 = subway.add_station(210, "公园前", (4, 0))  # 换乘站
    s2_11 = subway.add_station(211, "纪念堂", (3, 0))
    s2_12 = subway.add_station(212, "越秀公园", (2, 0))
    s2_13 = subway.add_station(213, "广州火车站", (1, 0))
    s2_14 = subway.add_station(214, "三元里", (0, 0))
    
    # 添加3号线站点
    line3 = subway.add_line(3, "3", "#008000")  # 绿色
    s3_1 = subway.add_station(301, "天河客运站", (0, 2))
    s3_2 = subway.add_station(302, "五山", (1, 2))
    s3_3 = subway.add_station(303, "华师", (2, 2))
    s3_4 = subway.add_station(304, "岗顶", (3, 2))
    s3_5 = subway.add_station(305, "石牌桥", (4, 2))
    s3_6 = subway.add_station(306, "体育西路", (5, 2))  # 换乘站
    s3_7 = subway.add_station(307, "珠江新城", (6, 2))
    s3_8 = subway.add_station(308, "赤岗塔", (7, 2))
    s3_9 = subway.add_station(309, "客村", (8, 2))  # 换乘站
    
    # 添加3号线北延段站点
    line3n = subway.add_line(31, "3北延", "#008000")  # 与3号线同色
    s3n_1 = subway.add_station(311, "机场北(2号航站楼)", (-2, 2))
    s3n_2 = subway.add_station(312, "机场南(1号航站楼)", (-1, 2))
    s3n_3 = subway.add_station(313, "高增", (0, 2))
    s3n_4 = subway.add_station(314, "人和", (1, 2))
    s3n_5 = subway.add_station(315, "龙归", (2, 2))
    s3n_6 = subway.add_station(316, "嘉禾望岗", (3, 2))  # 换乘站
    s3n_7 = subway.add_station(317, "白云大道北", (4, 2))
    s3n_8 = subway.add_station(318, "永泰", (5, 2))
    s3n_9 = subway.add_station(319, "同和", (6, 2))
    s3n_10 = subway.add_station(320, "京溪南方医院", (7, 2))
    s3n_11 = subway.add_station(321, "梅花园", (8, 2))
    s3n_12 = subway.add_station(322, "燕塘", (9, 2))
    s3n_13 = subway.add_station(323, "广州东站", (10, 2))  # 换乘站
    
    # 添加4号线站点
    line4 = subway.add_line(4, "4", "#800080")  # 紫色
    s4_1 = subway.add_station(401, "黄村", (5, 3))
    s4_2 = subway.add_station(402, "车陂", (5, 4))
    s4_3 = subway.add_station(403, "车陂南", (5, 5))  # 换乘站
    s4_4 = subway.add_station(404, "万胜围", (5, 6))  # 换乘站
    s4_5 = subway.add_station(405, "官洲", (5, 7))
    s4_6 = subway.add_station(406, "大学城北", (5, 8))
    s4_7 = subway.add_station(407, "大学城南", (5, 9))
    s4_8 = subway.add_station(408, "新造", (5, 10))
    s4_9 = subway.add_station(409, "石碁", (5, 11))
    s4_10 = subway.add_station(410, "海傍", (5, 12))
    s4_11 = subway.add_station(411, "低涌", (5, 13))
    s4_12 = subway.add_station(412, "东涌", (5, 14))
    s4_13 = subway.add_station(413, "黄阁汽车城", (5, 15))
    s4_14 = subway.add_station(414, "黄阁", (5, 16))
    s4_15 = subway.add_station(415, "蕉门", (5, 17))
    s4_16 = subway.add_station(416, "金洲", (5, 18))
    
    # 添加5号线站点
    line5 = subway.add_line(5, "5", "#FFD700")  # 黄色
    s5_1 = subway.add_station(501, "滘口", (0, -2))
    s5_2 = subway.add_station(502, "坦尾", (1, -2))
    s5_3 = subway.add_station(503, "中山八", (2, -2))
    s5_4 = subway.add_station(504, "西场", (3, -2))
    s5_5 = subway.add_station(505, "西村", (4, -2))
    s5_6 = subway.add_station(506, "广州火车站", (5, -2))  # 换乘站
    s5_7 = subway.add_station(507, "小北", (6, -2))
    s5_8 = subway.add_station(508, "淘金", (7, -2))
    s5_9 = subway.add_station(509, "区庄", (8, -2))
    s5_10 = subway.add_station(510, "动物园", (9, -2))
    s5_11 = subway.add_station(511, "杨箕", (10, -2))  # 换乘站
    s5_12 = subway.add_station(512, "五羊邨", (11, -2))
    s5_13 = subway.add_station(513, "珠江新城", (12, -2))  # 换乘站
    s5_14 = subway.add_station(514, "猎德", (13, -2))
    s5_15 = subway.add_station(515, "潭村", (14, -2))
    s5_16 = subway.add_station(516, "员村", (15, -2))
    s5_17 = subway.add_station(517, "科韵路", (16, -2))
    s5_18 = subway.add_station(518, "车陂南", (17, -2))  # 换乘站
    s5_19 = subway.add_station(519, "东圃", (18, -2))
    s5_20 = subway.add_station(520, "三溪", (19, -2))
    s5_21 = subway.add_station(521, "鱼珠", (20, -2))
    s5_22 = subway.add_station(522, "大沙地", (21, -2))
    s5_23 = subway.add_station(523, "黄村", (22, -2))  # 换乘站
    
    # 添加6号线站点
    line6 = subway.add_line(6, "6", "#4B0082")  # 靛蓝色
    s6_1 = subway.add_station(601, "浔峰岗", (-2, -3))
    s6_2 = subway.add_station(602, "横沙", (-1, -3))
    s6_3 = subway.add_station(603, "沙贝", (0, -3))
    s6_4 = subway.add_station(604, "河沙", (1, -3))
    s6_5 = subway.add_station(605, "坦尾", (2, -3))  # 换乘站
    s6_6 = subway.add_station(606, "如意坊", (3, -3))
    s6_7 = subway.add_station(607, "黄沙", (4, -3))  # 换乘站
    s6_8 = subway.add_station(608, "文化公园", (5, -3))
    s6_9 = subway.add_station(609, "长寿路", (6, -3))  # 换乘站
    s6_10 = subway.add_station(610, "陈家祠", (7, -3))  # 换乘站
    s6_11 = subway.add_station(611, "中山纪念堂", (8, -3))
    s6_12 = subway.add_station(612, "越秀公园", (9, -3))  # 换乘站
    s6_13 = subway.add_station(613, "海珠广场", (10, -3))  # 换乘站
    s6_14 = subway.add_station(614, "北京路", (11, -3))
    s6_15 = subway.add_station(615, "团一大广场", (12, -3))
    s6_16 = subway.add_station(616, "东湖", (13, -3))
    s6_17 = subway.add_station(617, "东山口", (14, -3))  # 换乘站
    s6_18 = subway.add_station(618, "区庄", (15, -3))  # 换乘站
    s6_19 = subway.add_station(619, "黄花岗", (16, -3))
    s6_20 = subway.add_station(620, "沙河顶", (17, -3))
    s6_21 = subway.add_station(621, "天平架", (18, -3))
    s6_22 = subway.add_station(622, "燕塘", (19, -3))  # 换乘站
    s6_23 = subway.add_station(623, "天河客运站", (20, -3))  # 换乘站
    
    # 添加7号线站点
    line7 = subway.add_line(7, "7", "#B22222")  # 砖红色
    s7_1 = subway.add_station(701, "广州南站", (0, -4))
    s7_2 = subway.add_station(702, "石壁", (1, -4))
    s7_3 = subway.add_station(703, "谢村", (2, -4))
    s7_4 = subway.add_station(704, "钟村", (3, -4))
    s7_5 = subway.add_station(705, "汉溪长隆", (4, -4))
    s7_6 = subway.add_station(706, "南村万博", (5, -4))
    s7_7 = subway.add_station(707, "员岗", (6, -4))
    s7_8 = subway.add_station(708, "板桥", (7, -4))
    s7_9 = subway.add_station(709, "大学城南", (8, -4))  # 换乘站
    s7_10 = subway.add_station(710, "深井", (9, -4))
    s7_11 = subway.add_station(711, "长洲", (10, -4))
    s7_12 = subway.add_station(712, "洪圣沙", (11, -4))
    s7_13 = subway.add_station(713, "裕丰围", (12, -4))
    s7_14 = subway.add_station(714, "大沙东", (13, -4))
    s7_15 = subway.add_station(715, "鱼珠", (14, -4))  # 换乘站
    
    # 添加8号线站点
    line8 = subway.add_line(8, "8", "#00CED1")  # 暗青色
    s8_1 = subway.add_station(801, "万胜围", (6, 7))  # 换乘站
    s8_2 = subway.add_station(802, "琶洲", (6, 6))
    s8_3 = subway.add_station(803, "新港东", (6, 5))
    s8_4 = subway.add_station(804, "磨碟沙", (6, 4))
    s8_5 = subway.add_station(805, "赤岗", (6, 3))
    s8_6 = subway.add_station(806, "客村", (6, 2))  # 换乘站
    s8_7 = subway.add_station(807, "鹭江", (6, 1))
    s8_8 = subway.add_station(808, "中大", (6, 0))
    s8_9 = subway.add_station(809, "晓港", (6, -1))
    s8_10 = subway.add_station(810, "昌岗", (6, -2))  # 换乘站
    s8_11 = subway.add_station(811, "宝岗大道", (6, -3))
    s8_12 = subway.add_station(812, "沙园", (6, -4))
    s8_13 = subway.add_station(813, "凤凰新村", (6, -5))
    s8_14 = subway.add_station(814, "同福西", (6, -6))
    s8_15 = subway.add_station(815, "文化公园", (6, -7))  # 换乘站
    
    # 添加APM线站点
    lineAPM = subway.add_line(9, "APM", "#FF69B4")  # 粉色
    sAPM_1 = subway.add_station(901, "林和西", (5, 3))
    sAPM_2 = subway.add_station(902, "体育中心南", (5, 4))
    sAPM_3 = subway.add_station(903, "天河南", (5, 5))
    sAPM_4 = subway.add_station(904, "黄埔大道", (5, 6))
    sAPM_5 = subway.add_station(905, "妇儿中心", (5, 7))
    sAPM_6 = subway.add_station(906, "花城大道", (5, 8))
    sAPM_7 = subway.add_station(907, "大剧院", (5, 9))
    sAPM_8 = subway.add_station(908, "海心沙", (5, 10))
    sAPM_9 = subway.add_station(909, "广州塔", (5, 11))
    
    # 添加各线路的边
    # 1号线
    subway.add_edge(101, 102, 1)
    subway.add_edge(102, 103, 1)
    subway.add_edge(103, 104, 1)
    subway.add_edge(104, 105, 1)
    subway.add_edge(105, 106, 1)
    subway.add_edge(106, 107, 1)
    subway.add_edge(107, 108, 1)
    subway.add_edge(108, 109, 1)
    subway.add_edge(109, 110, 1)
    subway.add_edge(110, 111, 1)
    subway.add_edge(111, 112, 1)
    
    # 2号线
    subway.add_edge(201, 202, 2)
    subway.add_edge(202, 203, 2)
    subway.add_edge(203, 204, 2)
    subway.add_edge(204, 205, 2)
    subway.add_edge(205, 206, 2)
    subway.add_edge(206, 207, 2)
    subway.add_edge(207, 208, 2)
    subway.add_edge(208, 209, 2)
    subway.add_edge(209, 210, 2)
    subway.add_edge(210, 211, 2)
    subway.add_edge(211, 212, 2)
    subway.add_edge(212, 213, 2)
    subway.add_edge(213, 214, 2)
    
    # 3号线
    subway.add_edge(301, 302, 3)
    subway.add_edge(302, 303, 3)
    subway.add_edge(303, 304, 3)
    subway.add_edge(304, 305, 3)
    subway.add_edge(305, 306, 3)
    subway.add_edge(306, 307, 3)
    subway.add_edge(307, 308, 3)
    subway.add_edge(308, 309, 3)
    
    # 3号线北延段
    subway.add_edge(311, 312, 31)
    subway.add_edge(312, 313, 31)
    subway.add_edge(313, 314, 31)
    subway.add_edge(314, 315, 31)
    subway.add_edge(315, 316, 31)
    subway.add_edge(316, 317, 31)
    subway.add_edge(317, 318, 31)
    subway.add_edge(318, 319, 31)
    subway.add_edge(319, 320, 31)
    subway.add_edge(320, 321, 31)
    subway.add_edge(321, 322, 31)
    subway.add_edge(322, 323, 31)
    
    # 4号线
    subway.add_edge(401, 402, 4)
    subway.add_edge(402, 403, 4)
    subway.add_edge(403, 404, 4)
    subway.add_edge(404, 405, 4)
    subway.add_edge(405, 406, 4)
    subway.add_edge(406, 407, 4)
    subway.add_edge(407, 408, 4)
    subway.add_edge(408, 409, 4)
    subway.add_edge(409, 410, 4)
    subway.add_edge(410, 411, 4)
    subway.add_edge(411, 412, 4)
    subway.add_edge(412, 413, 4)
    subway.add_edge(413, 414, 4)
    subway.add_edge(414, 415, 4)
    subway.add_edge(415, 416, 4)
    
    # 5号线
    subway.add_edge(501, 502, 5)
    subway.add_edge(502, 503, 5)
    subway.add_edge(503, 504, 5)
    subway.add_edge(504, 505, 5)
    subway.add_edge(505, 506, 5)
    subway.add_edge(506, 507, 5)
    subway.add_edge(507, 508, 5)
    subway.add_edge(508, 509, 5)
    subway.add_edge(509, 510, 5)
    subway.add_edge(510, 511, 5)
    subway.add_edge(511, 512, 5)
    subway.add_edge(512, 513, 5)
    subway.add_edge(513, 514, 5)
    subway.add_edge(514, 515, 5)
    subway.add_edge(515, 516, 5)
    subway.add_edge(516, 517, 5)
    subway.add_edge(517, 518, 5)
    subway.add_edge(518, 519, 5)
    subway.add_edge(519, 520, 5)
    subway.add_edge(520, 521, 5)
    subway.add_edge(521, 522, 5)
    subway.add_edge(522, 523, 5)
    
    # 6号线
    subway.add_edge(601, 602, 6)
    subway.add_edge(602, 603, 6)
    subway.add_edge(603, 604, 6)
    subway.add_edge(604, 605, 6)
    subway.add_edge(605, 606, 6)
    subway.add_edge(606, 607, 6)
    subway.add_edge(607, 608, 6)
    subway.add_edge(608, 609, 6)
    subway.add_edge(609, 610, 6)
    subway.add_edge(610, 611, 6)
    subway.add_edge(611, 612, 6)
    subway.add_edge(612, 613, 6)
    subway.add_edge(613, 614, 6)
    subway.add_edge(614, 615, 6)
    subway.add_edge(615, 616, 6)
    subway.add_edge(616, 617, 6)
    subway.add_edge(617, 618, 6)
    subway.add_edge(618, 619, 6)
    subway.add_edge(619, 620, 6)
    subway.add_edge(620, 621, 6)
    subway.add_edge(621, 622, 6)
    subway.add_edge(622, 623, 6)
    
    # 7号线
    subway.add_edge(701, 702, 7)
    subway.add_edge(702, 703, 7)
    subway.add_edge(703, 704, 7)
    subway.add_edge(704, 705, 7)
    subway.add_edge(705, 706, 7)
    subway.add_edge(706, 707, 7)
    subway.add_edge(707, 708, 7)
    subway.add_edge(708, 709, 7)
    subway.add_edge(709, 710, 7)
    subway.add_edge(710, 711, 7)
    subway.add_edge(711, 712, 7)
    subway.add_edge(712, 713, 7)
    subway.add_edge(713, 714, 7)
    subway.add_edge(714, 715, 7)
    
    # 8号线
    subway.add_edge(801, 802, 8)
    subway.add_edge(802, 803, 8)
    subway.add_edge(803, 804, 8)
    subway.add_edge(804, 805, 8)
    subway.add_edge(805, 806, 8)
    subway.add_edge(806, 807, 8)
    subway.add_edge(807, 808, 8)
    subway.add_edge(808, 809, 8)
    subway.add_edge(809, 810, 8)
    subway.add_edge(810, 811, 8)
    subway.add_edge(811, 812, 8)
    subway.add_edge(812, 813, 8)
    subway.add_edge(813, 814, 8)
    subway.add_edge(814, 815, 8)
    
    # APM线
    subway.add_edge(901, 902, 9)
    subway.add_edge(902, 903, 9)
    subway.add_edge(903, 904, 9)
    subway.add_edge(904, 905, 9)
    subway.add_edge(905, 906, 9)
    subway.add_edge(906, 907, 9)
    subway.add_edge(907, 908, 9)
    subway.add_edge(908, 909, 9)
    
    # 设置换乘站位置
    # 公园前站(1号线与2号线换乘)
    s1_8.position = (8, 1)
    s2_10.position = (8, 1)
    
    # 体育西路站(1号线与3号线换乘)
    s1_3.position = (3, 1)
    s3_6.position = (3, 1)
    
    # 杨箕站(1号线与5号线换乘)
    s1_4.position = (4, 1)
    s5_11.position = (4, 1)
    
    # 东山口站(1号线与6号线换乘)
    s1_5.position = (5, 1)
    s6_17.position = (5, 1)
    
    # 客村站(3号线与8号线换乘)
    s3_9.position = (8, 2)
    s8_6.position = (8, 2)
    
    # 昌岗站(2号线与8号线换乘)
    s2_6.position = (8, 0)
    s8_10.position = (8, 0)
    
    # 车陂南站(4号线与5号线换乘)
    s4_3.position = (5, 5)
    s5_18.position = (5, 5)
    
    # 万胜围站(4号线与8号线换乘)
    s4_4.position = (5, 6)
    s8_1.position = (5, 6)
    
    # 珠江新城站(3号线与5号线换乘)
    s3_7.position = (6, 2)
    s5_13.position = (6, 2)
    
    # 广州火车站(2号线与5号线换乘)
    s2_13.position = (1, 0)
    s5_6.position = (1, 0)
    
    # 员村站(5号线与APM线换乘)
    s5_16.position = (15, -2)
    sAPM_3.position = (15, -2)
    
    # 黄花岗站(6号线与APM线换乘)
    s6_19.position = (16, -3)
    sAPM_4.position = (16, -3)
    
    # 动物园站(5号线与APM线换乘)
    s5_10.position = (9, -2)
    sAPM_5.position = (9, -2)
    
    # 区庄站(5号线与6号线换乘)
    s5_9.position = (8, -2)
    s6_18.position = (8, -2)
    
    # 黄沙站(1号线与6号线换乘)
    s1_12.position = (12, 1)
    s6_7.position = (12, 1)
    
    # 长寿路站(1号线与6号线换乘)
    s1_11.position = (11, 1)
    s6_9.position = (11, 1)
    
    # 陈家祠站(1号线与6号线换乘)
    s1_10.position = (10, 1)
    s6_10.position = (10, 1)
    
    # 海珠广场站(2号线与6号线换乘)
    s2_9.position = (5, 0)
    s6_13.position = (5, 0)
    
    # 天河客运站(3号线与6号线换乘)
    s3_1.position = (0, 2)
    s6_23.position = (0, 2)
    
    # 广州东站(1号线与3号线北延段换乘)
    s1_1.position = (1, 1)
    s3n_13.position = (1, 1)
    
    # 燕塘站(3号线北延段与6号线换乘)
    s3n_12.position = (9, 2)
    s6_22.position = (9, 2)
    
    # 嘉禾望岗站(2号线与3号线北延段换乘)
    s2_14.position = (0, 0)
    s3n_6.position = (0, 0)
    
    # 大学城南(4号线与7号线换乘)
    s4_7.position = (5, 9)
    s7_9.position = (5, 9)
    
    # 鱼珠站(5号线与7号线换乘)
    s5_21.position = (20, -2)
    s7_15.position = (20, -2)
    
    # 文化公园站(6号线与8号线换乘)
    s6_8.position = (5, -3)
    s8_15.position = (5, -3)
    
    return subway

if __name__ == "__main__":
    # 创建广州地铁图
    subway_graph = create_guangzhou_subway_graph()
    
    # 创建应用程序
    app = QApplication(sys.argv)
    
    # 创建主窗口
    window = SubwayVisualizer(subway_graph)
    window.show()
    
    # 运行应用程序
    sys.exit(app.exec_())    