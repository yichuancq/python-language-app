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

    # 添加所有站点
    for sid, name, pos in line1_stations:
        graph.add_station(sid, name, pos)
    for sid, name, pos in line2_stations:
        graph.add_station(sid, name, pos)
    for sid, name, pos in line3_stations:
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

    # 添加换乘站连接
    graph.add_edge(104, 203, "换乘通道")  # 1号线和2号线在公园前站换乘
    graph.add_edge(102, 302, "换乘通道")  # 1号线和3号线在体育西路站换乘

    return graph


def visualize_subway_graph(graph):
    """简单打印地铁线路图信息"""
    print("==== 广州地铁线路图 ====")
    print(f"总站点数: {len(graph.stations)}")
    print(f"线路: 1号线, 2号线, 3号线")
    
    print("\n主要换乘站:")
    transfer_stations = {
        104: "公园前站(1/2号线)",
        102: "体育西路站(1/3号线)"
    }
    for sid, name in transfer_stations.items():
        station = graph.get_station(sid)
        print(f"- {name}: 可换乘线路 {', '.join(station.lines)}")
    
    print("\n示例路径规划:")
    start_id = 101  # 广州东站
    end_id = 201    # 广州南站
    path = graph.get_shortest_path(start_id, end_id)
    
    if path:
        print(f"从 {graph.get_station(start_id).name} 到 {graph.get_station(end_id).name} 的最短路径:")
        for i in range(len(path) - 1):
            current = path[i]
            next_station = path[i+1]
            line = graph.adjacency[current][next_station]['line']
            print(f"  {graph.get_station(current).name} -> {graph.get_station(next_station).name} ({line})")
    else:
        print("未找到可行路径")


if __name__ == "__main__":
    # 创建广州地铁图
    subway_graph = create_guangzhou_subway_graph()
    
    # 可视化图结构信息
    visualize_subway_graph(subway_graph)    