import sys
import math
import configparser
from datetime import datetime
from PyQt5.QtWidgets import (QApplication, QMainWindow, QGraphicsScene, QGraphicsView, 
                            QGraphicsItem, QGraphicsRectItem, QGraphicsTextItem, 
                            QGraphicsLineItem, QGraphicsItemGroup, QMenu, QAction, 
                            QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                            QPushButton, QColorDialog, QComboBox, QSpinBox, QToolBar,
                            QStatusBar, QMessageBox, QInputDialog, QWidget)
from PyQt5.QtCore import Qt, QPointF, QLineF, QRectF, QTimer, pyqtSignal
from PyQt5.QtGui import QPen, QBrush, QColor, QFont, QPainterPath, QPainter, QIcon

try:
    import mysql.connector
    from mysql.connector import Error
    HAS_MYSQL = True
except ImportError:
    HAS_MYSQL = False

class NotebookNode(QGraphicsItemGroup):
    """表示笔记本树中的一个节点"""
    
    nodeSelected = pyqtSignal(int)
    nodeDoubleClicked = pyqtSignal(int)
    
    def __init__(self, node_id, title, x, y, width=120, height=50, parent=None):
        super().__init__(parent)
        
        self.node_id = node_id
        self.title = title
        self.width = width
        self.height = height
        self.x = x
        self.y = y
        
        # 节点样式
        self.bg_color = QColor("#ffffff")
        self.border_color = QColor("#3b82f6")
        self.border_width = 2
        self.text_color = QColor("#000000")
        
        # 创建节点元素
        self.create_node_items()
        
        # 拖放相关
        self.setFlag(QGraphicsItem.ItemIsMovable)
        self.setFlag(QGraphicsItem.ItemIsSelectable)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges)
        self.setCacheMode(QGraphicsItem.DeviceCoordinateCache)
        
        # 记录初始位置，用于撤销操作
        self.initial_pos = QPointF(x, y)
    
    def create_node_items(self):
        """创建节点的图形元素"""
        # 背景矩形
        self.rect = QGraphicsRectItem(0, 0, self.width, self.height, self)
        self.rect.setBrush(QBrush(self.bg_color))
        self.rect.setPen(QPen(self.border_color, self.border_width))
        
        # ID文本
        self.id_text = QGraphicsTextItem(f"ID: {self.node_id}", self)
        self.id_text.setDefaultTextColor(self.text_color)
        self.id_text.setFont(QFont("SimHei", 9))
        self.id_text.setPos(10, 5)
        
        # 标题文本
        self.title_text = QGraphicsTextItem(self.title, self)
        self.title_text.setDefaultTextColor(self.text_color)
        self.title_text.setFont(QFont("SimHei", 9, QFont.Bold))
        self.title_text.setPos(10, 25)
        
        # 将元素添加到组
        self.addToGroup(self.rect)
        self.addToGroup(self.id_text)
        self.addToGroup(self.title_text)
    
    def itemChange(self, change, value):
        """处理项目变更事件"""
        if change == QGraphicsItem.ItemPositionHasChanged and self.scene():
            # 节点位置改变时，通知场景更新连接线
            self.scene().update_connections(self.node_id)
            
            # 更新状态栏
            self.scene().status_updated.emit(f"移动节点 ID: {self.node_id} 到位置: ({int(self.x)}, {int(self.y)})")
        
        elif change == QGraphicsItem.ItemSelectedHasChanged:
            # 节点选择状态改变时，发出信号
            self.nodeSelected.emit(self.node_id if self.isSelected() else -1)
        
        return super().itemChange(change, value)
    
    def mouseDoubleClickEvent(self, event):
        """处理鼠标双击事件"""
        self.nodeDoubleClicked.emit(self.node_id)
        super().mouseDoubleClickEvent(event)
    
    def set_position(self, x, y):
        """设置节点位置"""
        self.setPos(x, y)
        self.x = x
        self.y = y
    
    def set_bg_color(self, color):
        """设置节点背景颜色"""
        self.bg_color = color
        self.rect.setBrush(QBrush(self.bg_color))
    
    def set_border_color(self, color):
        """设置节点边框颜色"""
        self.border_color = color
        self.rect.setPen(QPen(self.border_color, self.border_width))
    
    def set_border_width(self, width):
        """设置节点边框宽度"""
        self.border_width = width
        self.rect.setPen(QPen(self.border_color, self.border_width))
    
    def get_center(self):
        """获取节点中心位置"""
        return QPointF(self.x + self.width/2, self.y + self.height/2)


class Connection(QGraphicsLineItem):
    """表示节点之间的连接线"""
    
    def __init__(self, source_node, target_node, parent=None):
        super().__init__(parent)
        
        self.source_node = source_node
        self.target_node = target_node
        
        # 线条样式
        self.line_color = QColor("#9ca3af")
        self.line_width = 2
        self.line_style = Qt.SolidLine  # 默认实线
        
        self.update_position()
        self.setPen(QPen(self.line_color, self.line_width, self.line_style))
    
    def update_position(self):
        """更新连接线位置"""
        if self.source_node and self.target_node:
            source_center = self.source_node.get_center()
            target_center = self.target_node.get_center()
            
            # 调整线条起点和终点，使其从节点边缘开始和结束
            dx = target_center.x() - source_center.x()
            dy = target_center.y() - source_center.y()
            
            if dx == 0:  # 垂直线
                start_point = QPointF(source_center.x(), source_center.y() + self.source_node.height/2)
                end_point = QPointF(target_center.x(), target_center.y() - self.target_node.height/2)
            else:
                angle = math.atan2(dy, dx)
                start_x = source_center.x() + (self.source_node.width/2) * math.cos(angle)
                start_y = source_center.y() + (self.source_node.height/2) * math.sin(angle)
                end_x = target_center.x() - (self.target_node.width/2) * math.cos(angle)
                end_y = target_center.y() - (self.target_node.height/2) * math.sin(angle)
                
                start_point = QPointF(start_x, start_y)
                end_point = QPointF(end_x, end_y)
            
            self.setLine(QLineF(start_point, end_point))
    
    def set_line_color(self, color):
        """设置线条颜色"""
        self.line_color = color
        self.setPen(QPen(self.line_color, self.line_width, self.line_style))
    
    def set_line_width(self, width):
        """设置线条宽度"""
        self.line_width = width
        self.setPen(QPen(self.line_color, self.line_width, self.line_style))
    
    def set_line_style(self, style):
        """设置线条样式"""
        self.line_style = style
        self.setPen(QPen(self.line_color, self.line_width, self.line_style))


class NotebookScene(QGraphicsScene):
    """笔记本树状图场景"""
    
    status_updated = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.nodes = {}  # 存储节点
        self.connections = {}  # 存储连接线
        self.node_data = {}  # 存储节点数据
        self.selected_node_id = -1
        
        # 线条样式映射
        self.line_styles = {
            "实线": Qt.SolidLine,
            "虚线": Qt.DashLine,
            "点线": Qt.DotLine,
            "点划线": Qt.DashDotLine
        }
        
        # 默认线条样式
        self.default_line_style = Qt.SolidLine
        self.default_line_width = 2
        self.default_line_color = QColor("#9ca3af")
    
    def add_node(self, node_id, title, x, y):
        """添加节点到场景"""
        if node_id in self.nodes:
            return
        
        node = NotebookNode(node_id, title, x, y)
        node.nodeSelected.connect(self.on_node_selected)
        node.nodeDoubleClicked.connect(self.on_node_double_clicked)
        self.addItem(node)
        self.nodes[node_id] = node
        
        # 更新状态栏
        self.status_updated.emit(f"添加节点: {title} (ID: {node_id})")
    
    def add_connection(self, source_id, target_id):
        """添加连接线"""
        if source_id not in self.nodes or target_id not in self.nodes:
            return
        
        # 检查是否已存在相同的连接
        conn_key = f"{source_id}_{target_id}"
        if conn_key in self.connections:
            return
        
        connection = Connection(self.nodes[source_id], self.nodes[target_id])
        self.addItem(connection)
        self.connections[conn_key] = connection
        
        # 设置默认线条样式
        connection.set_line_style(self.default_line_style)
        connection.set_line_width(self.default_line_width)
        connection.set_line_color(self.default_line_color)
    
    def update_connections(self, node_id):
        """更新与指定节点相关的所有连接线"""
        if node_id not in self.nodes:
            return
        
        # 更新作为源节点的连接线
        for conn_key, conn in self.connections.items():
            if conn.source_node.node_id == node_id:
                conn.update_position()
    
    def on_node_selected(self, node_id):
        """处理节点选择事件"""
        self.selected_node_id = node_id
        
        # 取消其他节点的选择状态
        for id, node in self.nodes.items():
            if id != node_id:
                node.setSelected(False)
    
    def on_node_double_clicked(self, node_id):
        """处理节点双击事件"""
        if node_id in self.nodes:
            self.status_updated.emit(f"双击节点: {self.nodes[node_id].title} (ID: {node_id})")
    
    def clear_all(self):
        """清除所有节点和连接线"""
        # 移除所有连接线
        for conn in list(self.connections.values()):
            self.removeItem(conn)
        self.connections.clear()
        
        # 移除所有节点
        for node in list(self.nodes.values()):
            self.removeItem(node)
        self.nodes.clear()
        
        self.selected_node_id = -1
        self.status_updated.emit("已清空所有数据")
    
    def set_node_bg_color(self, node_id, color):
        """设置节点背景颜色"""
        if node_id in self.nodes:
            self.nodes[node_id].set_bg_color(color)
    
    def set_node_border_color(self, node_id, color):
        """设置节点边框颜色"""
        if node_id in self.nodes:
            self.nodes[node_id].set_border_color(color)
    
    def set_node_border_width(self, node_id, width):
        """设置节点边框宽度"""
        if node_id in self.nodes:
            self.nodes[node_id].set_border_width(width)
    
    def set_default_line_style(self, style_name):
        """设置默认线条样式"""
        if style_name in self.line_styles:
            self.default_line_style = self.line_styles[style_name]
            
            # 更新所有连接线
            for conn in self.connections.values():
                conn.set_line_style(self.default_line_style)
    
    def set_default_line_width(self, width):
        """设置默认线条宽度"""
        self.default_line_width = width
        
        # 更新所有连接线
        for conn in self.connections.values():
            conn.set_line_width(self.default_line_width)
    
    def set_default_line_color(self, color):
        """设置默认线条颜色"""
        self.default_line_color = color
        
        # 更新所有连接线
        for conn in self.connections.values():
            conn.set_line_color(self.default_line_color)


class NodePropertiesDialog(QDialog):
    """节点属性对话框"""
    
    def __init__(self, node_id, title, parent=None):
        super().__init__(parent)
        
        self.node_id = node_id
        self.title = title
        self.bg_color = QColor("#ffffff")
        self.border_color = QColor("#3b82f6")
        self.border_width = 2
        
        self.init_ui()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle(f"节点属性 - ID: {self.node_id}")
        self.setMinimumWidth(300)
        
        layout = QVBoxLayout(self)
        
        # 标题
        title_layout = QHBoxLayout()
        title_layout.addWidget(QLabel("标题:"))
        self.title_edit = QLineEdit(self.title)
        title_layout.addWidget(self.title_edit)
        layout.addLayout(title_layout)
        
        # 背景颜色
        bg_color_layout = QHBoxLayout()
        bg_color_layout.addWidget(QLabel("背景颜色:"))
        self.bg_color_btn = QPushButton("选择颜色")
        self.bg_color_btn.clicked.connect(self.select_bg_color)
        bg_color_layout.addWidget(self.bg_color_btn)
        layout.addLayout(bg_color_layout)
        
        # 边框颜色
        border_color_layout = QHBoxLayout()
        border_color_layout.addWidget(QLabel("边框颜色:"))
        self.border_color_btn = QPushButton("选择颜色")
        self.border_color_btn.clicked.connect(self.select_border_color)
        border_color_layout.addWidget(self.border_color_btn)
        layout.addLayout(border_color_layout)
        
        # 边框宽度
        border_width_layout = QHBoxLayout()
        border_width_layout.addWidget(QLabel("边框宽度:"))
        self.border_width_spin = QSpinBox()
        self.border_width_spin.setRange(1, 10)
        self.border_width_spin.setValue(self.border_width)
        border_width_layout.addWidget(self.border_width_spin)
        layout.addLayout(border_width_layout)
        
        # 按钮
        btn_layout = QHBoxLayout()
        self.ok_btn = QPushButton("确定")
        self.ok_btn.clicked.connect(self.accept)
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.ok_btn)
        btn_layout.addWidget(self.cancel_btn)
        layout.addLayout(btn_layout)
    
    def select_bg_color(self):
        """选择背景颜色"""
        color = QColorDialog.getColor(self.bg_color, self, "选择背景颜色")
        if color.isValid():
            self.bg_color = color
    
    def select_border_color(self):
        """选择边框颜色"""
        color = QColorDialog.getColor(self.border_color, self, "选择边框颜色")
        if color.isValid():
            self.border_color = color
    
    def get_properties(self):
        """获取设置的属性"""
        return {
            'title': self.title_edit.text(),
            'bg_color': self.bg_color,
            'border_color': self.border_color,
            'border_width': self.border_width_spin.value()
        }


class LinePropertiesDialog(QDialog):
    """线条属性对话框"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.line_style = "实线"
        self.line_width = 2
        self.line_color = QColor("#9ca3af")
        
        self.init_ui()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle("线条属性")
        self.setMinimumWidth(300)
        
        layout = QVBoxLayout(self)
        
        # 线条样式
        style_layout = QHBoxLayout()
        style_layout.addWidget(QLabel("线条样式:"))
        self.style_combo = QComboBox()
        self.style_combo.addItems(["实线", "虚线", "点线", "点划线"])
        self.style_combo.setCurrentText(self.line_style)
        style_layout.addWidget(self.style_combo)
        layout.addLayout(style_layout)
        
        # 线条宽度
        width_layout = QHBoxLayout()
        width_layout.addWidget(QLabel("线条宽度:"))
        self.width_spin = QSpinBox()
        self.width_spin.setRange(1, 10)
        self.width_spin.setValue(self.line_width)
        width_layout.addWidget(self.width_spin)
        layout.addLayout(width_layout)
        
        # 线条颜色
        color_layout = QHBoxLayout()
        color_layout.addWidget(QLabel("线条颜色:"))
        self.color_btn = QPushButton("选择颜色")
        self.color_btn.clicked.connect(self.select_color)
        color_layout.addWidget(self.color_btn)
        layout.addLayout(color_layout)
        
        # 按钮
        btn_layout = QHBoxLayout()
        self.ok_btn = QPushButton("确定")
        self.ok_btn.clicked.connect(self.accept)
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.ok_btn)
        btn_layout.addWidget(self.cancel_btn)
        layout.addLayout(btn_layout)
    
    def select_color(self):
        """选择线条颜色"""
        color = QColorDialog.getColor(self.line_color, self, "选择线条颜色")
        if color.isValid():
            self.line_color = color
    
    def get_properties(self):
        """获取设置的属性"""
        return {
            'line_style': self.style_combo.currentText(),
            'line_width': self.width_spin.value(),
            'line_color': self.line_color
        }


class DatabaseConfigDialog(QDialog):
    """数据库配置对话框"""
    
    def __init__(self, config=None, parent=None):
        super().__init__(parent)
        
        self.config = config or {
            'host': 'localhost',
            'port': '3306',
            'user': 'root',
            'password': '',
            'database': 'dbtest'
        }
        
        self.init_ui()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle("数据库配置")
        self.setMinimumWidth(400)
        
        layout = QVBoxLayout(self)
        
        # 主机
        host_layout = QHBoxLayout()
        host_layout.addWidget(QLabel("主机:"))
        self.host_edit = QLineEdit(self.config.get('host', 'localhost'))
        host_layout.addWidget(self.host_edit)
        layout.addLayout(host_layout)
        
        # 端口
        port_layout = QHBoxLayout()
        port_layout.addWidget(QLabel("端口:"))
        self.port_edit = QLineEdit(self.config.get('port', '3306'))
        port_layout.addWidget(self.port_edit)
        layout.addLayout(port_layout)
        
        # 用户
        user_layout = QHBoxLayout()
        user_layout.addWidget(QLabel("用户名:"))
        self.user_edit = QLineEdit(self.config.get('user', 'root'))
        user_layout.addWidget(self.user_edit)
        layout.addLayout(user_layout)
        
        # 密码
        password_layout = QHBoxLayout()
        password_layout.addWidget(QLabel("密码:"))
        self.password_edit = QLineEdit(self.config.get('password', ''))
        self.password_edit.setEchoMode(QLineEdit.Password)
        password_layout.addWidget(self.password_edit)
        layout.addLayout(password_layout)
        
        # 数据库
        db_layout = QHBoxLayout()
        db_layout.addWidget(QLabel("数据库:"))
        self.db_edit = QLineEdit(self.config.get('database', 'dbtest'))
        db_layout.addWidget(self.db_edit)
        layout.addLayout(db_layout)
        
        # 按钮
        btn_layout = QHBoxLayout()
        self.ok_btn = QPushButton("确定")
        self.ok_btn.clicked.connect(self.accept)
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.ok_btn)
        btn_layout.addWidget(self.cancel_btn)
        layout.addLayout(btn_layout)
    
    def get_config(self):
        """获取配置"""
        return {
            'host': self.host_edit.text(),
            'port': self.port_edit.text(),
            'user': self.user_edit.text(),
            'password': self.password_edit.text(),
            'database': self.db_edit.text()
        }


class NotebookTreeViewer(QMainWindow):
    """笔记本树状结构查看器主窗口"""
    
    def __init__(self):
        super().__init__()
        
        # 数据库配置
        self.db_config = {
            'host': 'localhost',
            'port': '3306',
            'user': 'root',
            'password': '123456',
            'database': 'dbtest'
        }
        
        self.connection = None
        self.notebooks = []
        
        self.init_ui()
        self.load_db_config()
        
        # 如果安装了mysql-connector，尝试连接数据库
        if HAS_MYSQL:
            self.connect_to_database()
            self.load_notebooks_from_db()
        else:
            self.statusBar().showMessage("未安装mysql-connector，无法连接数据库")
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle("笔记本树状结构可视化")
        self.setGeometry(100, 100, 900, 600)
        
        # 创建场景和视图
        self.scene = NotebookScene(self)
        self.scene.status_updated.connect(self.update_status)
        
        self.view = QGraphicsView(self.scene)
        self.view.setRenderHint(QPainter.Antialiasing)
        self.view.setDragMode(QGraphicsView.RubberBandDrag)
        self.setCentralWidget(self.view)
        
        # 创建工具栏
        self.create_toolbar()
        
        # 创建状态栏
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage("就绪")
        
        # 右键菜单
        self.scene.contextMenuEvent = self.show_context_menu
    
    def create_toolbar(self):
        """创建工具栏"""
        toolbar = QToolBar("工具栏", self)
        self.addToolBar(toolbar)
        
        # 自动布局按钮
        auto_layout_action = QAction("自动布局", self)
        auto_layout_action.triggered.connect(self.auto_layout)
        toolbar.addAction(auto_layout_action)
        
        toolbar.addSeparator()
        
        # 刷新数据按钮
        refresh_action = QAction("刷新数据", self)
        refresh_action.triggered.connect(self.refresh_data)
        toolbar.addAction(refresh_action)
        
        # 数据库配置按钮
        db_config_action = QAction("数据库配置", self)
        db_config_action.triggered.connect(self.configure_database)
        toolbar.addAction(db_config_action)
        
        toolbar.addSeparator()
        
        # 节点属性按钮
        node_props_action = QAction("节点属性", self)
        node_props_action.triggered.connect(self.edit_node_properties)
        toolbar.addAction(node_props_action)
        
        # 线条属性按钮
        line_props_action = QAction("线条属性", self)
        line_props_action.triggered.connect(self.edit_line_properties)
        toolbar.addAction(line_props_action)
        
        toolbar.addSeparator()
        
        # 放大缩小按钮
        zoom_in_action = QAction("放大", self)
        zoom_in_action.triggered.connect(self.zoom_in)
        toolbar.addAction(zoom_in_action)
        
        zoom_out_action = QAction("缩小", self)
        zoom_out_action.triggered.connect(self.zoom_out)
        toolbar.addAction(zoom_out_action)
        
        fit_action = QAction("适应视图", self)
        fit_action.triggered.connect(self.fit_to_view)
        toolbar.addAction(fit_action)
    
    def load_db_config(self):
        """加载数据库配置"""
        try:
            config = configparser.ConfigParser()
            config.read('notebootCfg.ini')
            
            if 'database' in config:
                db_config = config['database']
                self.db_config['host'] = db_config.get('host', 'localhost')
                self.db_config['port'] = db_config.get('port', '3306')
                self.db_config['user'] = db_config.get('user', 'root')
                self.db_config['password'] = db_config.get('password', '')
                self.db_config['database'] = db_config.get('database', 'dbtest')
        except Exception as e:
            print(f"加载数据库配置失败: {e}")
    
    def save_db_config(self):
        """保存数据库配置"""
        try:
            config = configparser.ConfigParser()
            config['database'] = self.db_config
            
            with open('notebootCfg.ini', 'w') as configfile:
                config.write(configfile)
        except Exception as e:
            print(f"保存数据库配置失败: {e}")
    
    def connect_to_database(self):
        """连接到数据库"""
        if not HAS_MYSQL:
            QMessageBox.warning(self, "警告", "未安装mysql-connector，无法连接数据库")
            return False
        
        try:
            self.connection = mysql.connector.connect(
                host=self.db_config['host'],
                port=self.db_config['port'],
                user=self.db_config['user'],
                password=self.db_config['password'],
                database=self.db_config['database']
            )
            
            if self.connection.is_connected():
                self.statusBar.showMessage("已连接到数据库")
                return True
            else:
                self.statusBar.showMessage("数据库连接失败")
                return False
                
        except Error as e:
            QMessageBox.critical(self, "数据库错误", f"连接数据库失败: {str(e)}")
            self.statusBar.showMessage("数据库连接失败")
            return False
    
    def load_notebooks_from_db(self):
        """从数据库加载笔记本数据"""
        if not self.connection or not self.connection.is_connected():
            return
        
        try:
            cursor = self.connection.cursor(dictionary=True)
            # 注意：这里假设实际主键列名为id，如果不是，请修改为实际列名
            query = "SELECT * FROM notebooks ORDER BY id"
            cursor.execute(query)
            self.notebooks = cursor.fetchall()
            cursor.close()
            
            self.update_status(f"从数据库加载了 {len(self.notebooks)} 个笔记本")
            self.initialize_tree()
            
        except Error as e:
            QMessageBox.critical(self, "数据库错误", f"读取数据失败: {str(e)}")
            self.statusBar.showMessage("读取数据失败")
    
    def initialize_tree(self):
        """初始化树状图"""
        self.scene.clear_all()
        
        # 先添加所有节点
        for nb in self.notebooks:
            # 假设表中主键列名为id，标题列名为title
            # 如果列名不同，请相应修改
            node_id = nb.get('id', 0)
            title = nb.get('title', f"笔记本 {node_id}")
            self.scene.add_node(node_id, title, 0, 0)
        
        # 然后添加连接线
        for nb in self.notebooks:
            node_id = nb.get('id', 0)
            parent_id = nb.get('parent_id')
            
            if parent_id is not None and parent_id in self.scene.nodes:
                self.scene.add_connection(parent_id, node_id)
        
        # 应用自动布局
        self.auto_layout()
    
    def auto_layout(self):
        """应用自动布局"""
        if not self.scene.nodes:
            return
        
        # 获取根节点（没有父节点的节点）
        root_nodes = []
        for node_id, node in self.scene.nodes.items():
            is_root = True
            for conn_key in self.scene.connections:
                if conn_key.endswith(f"_{node_id}"):
                    is_root = False
                    break
            if is_root:
                root_nodes.append(node)
        
        if not root_nodes:
            QMessageBox.warning(self, "警告", "找不到根节点，无法进行自动布局")
            return
        
        # 设置节点间距
        horizontal_spacing = 150
        vertical_spacing = 120
        
        # 递归布局
        self.layout_subtree(root_nodes, 0, horizontal_spacing, vertical_spacing)
        
        # 调整视图
        self.fit_to_view()
    
    def layout_subtree(self, nodes, level, horizontal_spacing, vertical_spacing):
        """递归布局子树"""
        x = 0
        y = level * vertical_spacing
        
        for node in nodes:
            # 获取子节点
            children = []
            for conn_key, conn in self.scene.connections.items():
                if conn.source_node.node_id == node.node_id:
                    children.append(conn.target_node)
            
            # 递归布局子节点
            child_x = self.layout_subtree(children, level + 1, horizontal_spacing, vertical_spacing)
            
            # 计算当前节点的x坐标（子节点的中心位置）
            if children:
                node_x = child_x / len(children)
            else:
                node_x = x
            
            # 设置节点位置
            node.set_position(node_x, y)
            
            # 更新x坐标
            x += horizontal_spacing
        
        return x - horizontal_spacing
    
    def refresh_data(self):
        """刷新数据"""
        if HAS_MYSQL and self.connection and self.connection.is_connected():
            self.load_notebooks_from_db()
        else:
            self.statusBar.showMessage("未连接到数据库，无法刷新数据")
    
    def configure_database(self):
        """配置数据库连接"""
        dialog = DatabaseConfigDialog(self.db_config, self)
        if dialog.exec_():
            self.db_config = dialog.get_config()
            self.save_db_config()
            self.connect_to_database()
            self.refresh_data()
    
    def edit_node_properties(self):
        """编辑节点属性"""
        if self.scene.selected_node_id == -1:
            QMessageBox.information(self, "提示", "请先选择一个节点")
            return
        
        node_id = self.scene.selected_node_id
        node = self.scene.nodes[node_id]
        
        dialog = NodePropertiesDialog(node_id, node.title, self)
        if dialog.exec_():
            props = dialog.get_properties()
            
            # 更新节点属性
            node.title = props['title']
            node.title_text.setPlainText(node.title)
            node.set_bg_color(props['bg_color'])
            node.set_border_color(props['border_color'])
            node.set_border_width(props['border_width'])
            
            self.update_status(f"更新节点属性: ID={node_id}")
    
    def edit_line_properties(self):
        """编辑线条属性"""
        dialog = LinePropertiesDialog(self)
        if dialog.exec_():
            props = dialog.get_properties()
            
            # 更新线条属性
            self.scene.set_default_line_style(props['line_style'])
            self.scene.set_default_line_width(props['line_width'])
            self.scene.set_default_line_color(props['line_color'])
            
            self.update_status(f"更新线条属性: 样式={props['line_style']}, 宽度={props['line_width']}")
    
    def show_context_menu(self, event):
        """显示右键菜单"""
        items = self.scene.items(event.scenePos())
        
        # 如果点击了节点，显示节点菜单
        for item in items:
            if isinstance(item, NotebookNode):
                menu = QMenu(self)
                
                edit_action = QAction("编辑节点", self)
                edit_action.triggered.connect(lambda: self.edit_node_properties())
                menu.addAction(edit_action)
                
                menu.exec_(event.screenPos())
                return
        
        # 否则显示通用菜单
        menu = QMenu(self)
        
        auto_layout_action = QAction("自动布局", self)
        auto_layout_action.triggered.connect(self.auto_layout)
        menu.addAction(auto_layout_action)
        
        menu.exec_(event.screenPos())
    
    def zoom_in(self):
        """放大视图"""
        self.view.scale(1.2, 1.2)
    
    def zoom_out(self):
        """缩小视图"""
        self.view.scale(0.8, 0.8)
    
    def fit_to_view(self):
        """适应视图"""
        if not self.scene.itemsBoundingRect().isNull():
            self.view.fitInView(self.scene.itemsBoundingRect(), Qt.KeepAspectRatio)
    
    def update_status(self, message):
        """更新状态栏消息"""
        self.statusBar.showMessage(message)
        # 3秒后清除消息
        QTimer.singleShot(3000, lambda: self.statusBar.showMessage("就绪") if self.statusBar.currentMessage() == message else None)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # 设置中文字体
    font = QFont("SimHei")
    app.setFont(font)
    
    window = NotebookTreeViewer()
    window.show()
    
    sys.exit(app.exec_())