import sys
import random
import math
from datetime import datetime, timedelta
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QRadioButton, QButtonGroup, 
                            QPushButton, QSlider, QColorDialog, QSplitter, 
                            QGroupBox, QFrame)
from PyQt5.QtCore import Qt, QPointF, QRectF, QTimer
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QFont, QPainterPath

class Node:
    def __init__(self, id, title, content, created_at, updated_at, parent_id, status, x, y):
        self.id = id
        self.title = title
        self.content = content
        self.created_at = created_at
        self.updated_at = updated_at
        self.parent_id = parent_id
        self.status = status
        self.x = x
        self.y = y

class NotebookTreeViewer(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # 设置窗口属性
        self.setWindowTitle('笔记本树状结构可视化')
        self.resize(1200, 700)
        
        # 布局模式
        self.layout_mode = 'manual'
        
        # 树布局参数
        self.node_width = 120
        self.node_height = 50
        self.horizontal_padding = 50
        self.vertical_padding = 80
        
        # 贝塞尔曲线参数
        self.bezier_offset = 50
        
        # 节点样式参数
        self.node_border_color = QColor('#3b82f6')
        self.node_border_style = Qt.SolidLine
        self.node_fill_color = QColor('white')
        self.node_hover_color = QColor('#e0f2fe')
        self.node_hover_border_color = QColor('#0369a1')
        self.node_opacity = 1.0
        
        # 连接线样式参数
        self.link_color = QColor('#9ca3af')
        self.link_style = Qt.DashLine
        self.link_width = 2
        
        # 模拟数据
        self.notebooks = self.generate_mock_data()
        
        # 当前拖动的节点
        self.dragging_node = None
        self.drag_offset = QPointF(0, 0)
        
        # 创建UI
        self.init_ui()
    
    def init_ui(self):
        # 创建主布局
        main_widget = QWidget()
        main_layout = QHBoxLayout(main_widget)
        self.setCentralWidget(main_widget)
        
        # 创建控制面板
        control_panel = QWidget()
        control_panel.setFixedWidth(200)
        control_layout = QVBoxLayout(control_panel)
        
        # 布局模式选择
        layout_group = QGroupBox("布局模式")
        layout_layout = QVBoxLayout()
        
        self.manual_radio = QRadioButton("手动布局")
        self.auto_radio = QRadioButton("自动布局")
        self.manual_radio.setChecked(True)
        
        layout_layout.addWidget(self.manual_radio)
        layout_layout.addWidget(self.auto_radio)
        
        self.manual_radio.toggled.connect(self.change_layout_mode)
        self.auto_radio.toggled.connect(self.change_layout_mode)
        
        self.auto_layout_btn = QPushButton("应用自动布局")
        self.auto_layout_btn.clicked.connect(self.apply_auto_layout)
        
        layout_layout.addWidget(self.auto_layout_btn)
        layout_group.setLayout(layout_layout)
        control_layout.addWidget(layout_group)
        
        # 节点样式设置
        node_style_group = QGroupBox("节点样式")
        node_style_layout = QVBoxLayout()
        
        # 节点边框颜色
        border_color_layout = QHBoxLayout()
        border_color_label = QLabel("边框颜色:")
        self.border_color_btn = QPushButton()
        self.border_color_btn.setStyleSheet(f"background-color: {self.node_border_color.name()}")
        self.border_color_btn.clicked.connect(lambda: self.choose_color('node_border'))
        border_color_layout.addWidget(border_color_label)
        border_color_layout.addWidget(self.border_color_btn)
        node_style_layout.addLayout(border_color_layout)
        
        # 节点填充颜色
        fill_color_layout = QHBoxLayout()
        fill_color_label = QLabel("填充颜色:")
        self.fill_color_btn = QPushButton()
        self.fill_color_btn.setStyleSheet(f"background-color: {self.node_fill_color.name()}")
        self.fill_color_btn.clicked.connect(lambda: self.choose_color('node_fill'))
        fill_color_layout.addWidget(fill_color_label)
        fill_color_layout.addWidget(self.fill_color_btn)
        node_style_layout.addLayout(fill_color_layout)
        
        # 节点边框样式
        border_style_layout = QHBoxLayout()
        border_style_label = QLabel("边框样式:")
        self.solid_border_radio = QRadioButton("实线")
        self.dashed_border_radio = QRadioButton("虚线")
        self.solid_border_radio.setChecked(True)
        
        border_style_layout.addWidget(border_style_label)
        border_style_layout.addWidget(self.solid_border_radio)
        border_style_layout.addWidget(self.dashed_border_radio)
        
        self.solid_border_radio.toggled.connect(self.update_style)
        self.dashed_border_radio.toggled.connect(self.update_style)
        
        node_style_layout.addLayout(border_style_layout)
        
        # 节点透明度
        opacity_layout = QHBoxLayout()
        opacity_label = QLabel("透明度:")
        self.opacity_slider = QSlider(Qt.Horizontal)
        self.opacity_slider.setRange(10, 100)
        self.opacity_slider.setValue(100)
        self.opacity_slider.valueChanged.connect(self.update_style)
        
        opacity_layout.addWidget(opacity_label)
        opacity_layout.addWidget(self.opacity_slider)
        node_style_layout.addLayout(opacity_layout)
        
        node_style_group.setLayout(node_style_layout)
        control_layout.addWidget(node_style_group)
        
        # 连接线样式设置
        link_style_group = QGroupBox("连接线样式")
        link_style_layout = QVBoxLayout()
        
        # 连接线颜色
        link_color_layout = QHBoxLayout()
        link_color_label = QLabel("线条颜色:")
        self.link_color_btn = QPushButton()
        self.link_color_btn.setStyleSheet(f"background-color: {self.link_color.name()}")
        self.link_color_btn.clicked.connect(lambda: self.choose_color('link'))
        link_color_layout.addWidget(link_color_label)
        link_color_layout.addWidget(self.link_color_btn)
        link_style_layout.addLayout(link_color_layout)
        
        # 连接线样式
        link_style_type_layout = QHBoxLayout()
        link_style_type_label = QLabel("线条样式:")
        self.solid_link_radio = QRadioButton("实线")
        self.dashed_link_radio = QRadioButton("虚线")
        self.dashed_link_radio.setChecked(True)
        
        link_style_type_layout.addWidget(link_style_type_label)
        link_style_type_layout.addWidget(self.solid_link_radio)
        link_style_type_layout.addWidget(self.dashed_link_radio)
        
        self.solid_link_radio.toggled.connect(self.update_style)
        self.dashed_link_radio.toggled.connect(self.update_style)
        
        link_style_layout.addLayout(link_style_type_layout)
        
        # 连接线宽度
        width_layout = QHBoxLayout()
        width_label = QLabel("线条宽度:")
        self.width_slider = QSlider(Qt.Horizontal)
        self.width_slider.setRange(1, 5)
        self.width_slider.setValue(2)
        self.width_slider.valueChanged.connect(self.update_style)
        
        width_layout.addWidget(width_label)
        width_layout.addWidget(self.width_slider)
        link_style_layout.addLayout(width_layout)
        
        # 贝塞尔曲线偏移量
        bezier_layout = QHBoxLayout()
        bezier_label = QLabel("曲线弯曲度:")
        self.bezier_slider = QSlider(Qt.Horizontal)
        self.bezier_slider.setRange(20, 100)
        self.bezier_slider.setValue(50)
        self.bezier_slider.valueChanged.connect(self.update_style)
        
        bezier_layout.addWidget(bezier_label)
        bezier_layout.addWidget(self.bezier_slider)
        link_style_layout.addLayout(bezier_layout)
        
        link_style_group.setLayout(link_style_layout)
        control_layout.addWidget(link_style_group)
        
        # 应用和重置按钮
        btn_layout = QHBoxLayout()
        self.apply_btn = QPushButton("应用样式")
        self.reset_btn = QPushButton("重置默认值")
        self.apply_btn.clicked.connect(self.update_style)
        self.reset_btn.clicked.connect(self.reset_defaults)
        
        btn_layout.addWidget(self.apply_btn)
        btn_layout.addWidget(self.reset_btn)
        control_layout.addLayout(btn_layout)
        
        control_layout.addStretch()
        
        # 创建画布
        self.canvas = CanvasWidget(self)
        
        # 添加到主布局
        main_layout.addWidget(control_panel)
        main_layout.addWidget(self.canvas, 1)
    
    def generate_mock_data(self):
        """生成模拟数据"""
        titles = [
            "个人知识库", "技术学习", "前端开发", "后端开发", 
            "React框架", "Vue框架", "Node.js", "Django", 
            "生活记录", "旅行日志", "阅读笔记", "工作项目",
            "产品设计", "开发文档", "团队管理"
        ]
        
        # 确保有一个根节点
        notebooks = [
            Node(
                1, 
                "个人知识库", 
                "个人知识管理中心", 
                (datetime.now() - timedelta(days=150)).strftime("%Y-%m-%d %H:%M:%S"),
                (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S"),
                None,
                1,
                450,  # 初始X坐标
                100   # 初始Y坐标
            )
        ]
        
        # 随机生成剩余数据
        for i in range(2, 11):
            parent_id = random.choice([None] + [n.id for n in notebooks if n.id < i]) if i > 2 else 1
            
            # 确保只有一个根节点
            if parent_id is None and any(n.parent_id is None for n in notebooks):
                parent_id = random.choice([n.id for n in notebooks])
            
            title = random.choice(titles)
            titles.remove(title) if title in titles else None
            
            # 计算初始位置（基于父节点）
            parent_node = next((n for n in notebooks if n.id == parent_id), None)
            if parent_node:
                x = parent_node.x + random.randint(-100, 100)
                y = parent_node.y + self.node_height + self.vertical_padding
            else:
                x = random.randint(100, 800)
                y = random.randint(100, 300)
            
            notebooks.append(Node(
                i,
                title,
                f"{title}的相关内容",
                (datetime.now() - timedelta(days=random.randint(30, 150))).strftime("%Y-%m-%d %H:%M:%S"),
                (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d %H:%M:%S"),
                parent_id,
                random.choice([0, 1]),
                x,
                y
            ))
        
        return notebooks
    
    def change_layout_mode(self):
        """更改布局模式"""
        if self.manual_radio.isChecked():
            self.layout_mode = 'manual'
        elif self.auto_radio.isChecked():
            self.layout_mode = 'auto'
            self.apply_auto_layout()
    
    def apply_auto_layout(self):
        """应用自动布局"""
        # 获取根节点
        root_nodes = [nb for nb in self.notebooks if nb.parent_id is None]
        
        if not root_nodes:
            print("提示: 没有找到根节点")
            return
        
        # 计算树的布局
        self.calculate_tree_layout(root_nodes)
        
        # 重绘树
        self.canvas.update()
    
    def calculate_tree_layout(self, root_nodes):
        """计算树的布局，确保居中显示"""
        # 计算树的总宽度和高度
        max_level_width = {}
        level_height = self.node_height + self.vertical_padding
        
        # 第一次遍历：计算每层的最大宽度
        def calculate_level_width(node, level):
            if level not in max_level_width:
                max_level_width[level] = 0
            
            children = [nb for nb in self.notebooks if nb.parent_id == node.id]
            if not children:
                # 叶子节点宽度
                node_width = self.node_width
            else:
                # 子树总宽度
                node_width = 0
                for child in children:
                    child_width = calculate_level_width(child, level + 1)
                    node_width += child_width
                
                # 添加子节点之间的间距
                node_width += (len(children) - 1) * self.horizontal_padding
            
            # 更新当前层的最大宽度
            if node_width > max_level_width[level]:
                max_level_width[level] = node_width
            
            return node_width
        
        # 计算每层的最大宽度
        total_tree_width = 0
        for root in root_nodes:
            root_width = calculate_level_width(root, 0)
            total_tree_width += root_width
        
        # 计算根节点之间的间距
        if len(root_nodes) > 1:
            total_tree_width += (len(root_nodes) - 1) * self.horizontal_padding
        
        # 获取Canvas的可用宽度
        canvas_width = self.canvas.width() - 220  # 减去控制面板宽度
        
        # 计算水平偏移量使树居中
        x_offset = (canvas_width - total_tree_width) / 2
        
        # 第二次遍历：设置节点位置
        current_x = x_offset
        
        def set_node_positions(node, level, parent_x=None):
            nonlocal current_x
            
            children = [nb for nb in self.notebooks if nb.parent_id == node.id]
            
            if not children:
                # 叶子节点直接设置位置
                node.x = current_x + self.node_width / 2
                node.y = level * level_height + 50  # 顶部留出空间
                current_x += self.node_width
            else:
                # 先计算子节点位置
                child_x = current_x
                for child in children:
                    child_x = set_node_positions(child, level + 1, node.x)
                
                # 父节点居中于子节点
                if parent_x is not None:
                    node.x = parent_x
                else:
                    # 根节点使用计算出的位置
                    node.x = current_x + (child_x - current_x) / 2
                
                node.y = level * level_height + 50  # 顶部留出空间
                
                # 更新当前X坐标
                current_x = child_x
            
            # 为兄弟节点添加间距
            return current_x + self.horizontal_padding
        
        # 设置所有根节点的位置
        for root in root_nodes:
            current_x = set_node_positions(root, 0)
    
    def adjust_node_position(self, node):
        """调整节点位置以避免重叠"""
        # 检查与其他节点的重叠
        min_distance = self.node_width + 30  # 增加间距，确保不遮挡
        max_attempts = 50  # 最大尝试次数
        
        for attempt in range(max_attempts):
            overlapping = False
            conflict_node = None
            
            # 检查与其他节点的重叠
            for other_node in self.notebooks:
                if other_node.id == node.id:
                    continue
                
                dx = node.x - other_node.x
                dy = node.y - other_node.y
                distance = math.sqrt(dx*dx + dy*dy)
                
                if distance < min_distance:
                    overlapping = True
                    conflict_node = other_node
                    break
            
            if not overlapping:
                break  # 没有重叠，退出循环
            
            # 解决重叠冲突
            if conflict_node:
                # 计算远离方向
                angle = math.atan2(dy, dx)
                
                # 根据冲突次数增加移动距离，避免陷入局部最优
                move_distance = (min_distance - distance) * (1 + attempt * 0.1)
                
                # 移动节点
                node.x += move_distance * math.cos(angle)
                node.y += move_distance * math.sin(angle)
                
                # 检查边界
                canvas_width = self.canvas.width()
                canvas_height = self.canvas.height()
                
                # 保持节点在Canvas范围内
                if node.x < self.node_width / 2:
                    node.x = self.node_width / 2
                elif node.x > canvas_width - self.node_width / 2:
                    node.x = canvas_width - self.node_width / 2
                
                if node.y < self.node_height / 2:
                    node.y = self.node_height / 2
                elif node.y > canvas_height - self.node_height / 2:
                    node.y = canvas_height - self.node_height / 2
    
    def choose_color(self, color_type):
        """颜色选择对话框"""
        current_color = None
        
        if color_type == 'node_border':
            current_color = self.node_border_color
        elif color_type == 'node_fill':
            current_color = self.node_fill_color
        elif color_type == 'link':
            current_color = self.link_color
        
        color = QColorDialog.getColor(current_color, self, "选择颜色")
        
        if color.isValid():
            if color_type == 'node_border':
                self.node_border_color = color
                self.border_color_btn.setStyleSheet(f"background-color: {color.name()}")
            elif color_type == 'node_fill':
                self.node_fill_color = color
                self.fill_color_btn.setStyleSheet(f"background-color: {color.name()}")
            elif color_type == 'link':
                self.link_color = color
                self.link_color_btn.setStyleSheet(f"background-color: {color.name()}")
    
    def update_style(self):
        """更新样式设置"""
        # 更新节点样式参数
        self.node_border_style = Qt.SolidLine if self.solid_border_radio.isChecked() else Qt.DashLine
        self.node_opacity = self.opacity_slider.value() / 100.0
        
        # 更新连接线样式参数
        self.link_style = Qt.SolidLine if self.solid_link_radio.isChecked() else Qt.DashLine
        self.link_width = self.width_slider.value()
        self.bezier_offset = self.bezier_slider.value()
        
        # 重绘树以应用新样式
        self.canvas.update()
    
    def reset_defaults(self):
        """重置为默认值"""
        # 重置布局模式
        self.layout_mode = 'manual'
        self.manual_radio.setChecked(True)
        
        # 重置节点样式参数
        self.node_border_color = QColor('#3b82f6')
        self.node_border_style = Qt.SolidLine
        self.node_fill_color = QColor('white')
        self.node_hover_color = QColor('#e0f2fe')
        self.node_hover_border_color = QColor('#0369a1')
        self.node_opacity = 1.0
        
        # 重置连接线样式参数
        self.link_color = QColor('#9ca3af')
        self.link_style = Qt.DashLine
        self.link_width = 2
        self.bezier_offset = 50
        
        # 更新UI控件
        self.solid_border_radio.setChecked(True)
        self.opacity_slider.setValue(100)
        self.dashed_link_radio.setChecked(True)
        self.width_slider.setValue(2)
        self.bezier_slider.setValue(50)
        
        self.border_color_btn.setStyleSheet(f"background-color: {self.node_border_color.name()}")
        self.fill_color_btn.setStyleSheet(f"background-color: {self.node_fill_color.name()}")
        self.link_color_btn.setStyleSheet(f"background-color: {self.link_color.name()}")
        
        # 重绘树以应用默认样式
        self.canvas.update()

class CanvasWidget(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.dragging_node = None
        self.drag_offset = QPointF(0, 0)
        self.hover_node = None
        self.setMouseTracking(True)  # 启用鼠标跟踪
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # 绘制连接线
        self.draw_links(painter)
        
        # 绘制节点
        self.draw_nodes(painter)
    
    def draw_links(self, painter):
        """绘制连接线"""
        painter.setPen(QPen(self.parent.link_color, self.parent.link_width, self.parent.link_style))
        
        for node in self.parent.notebooks:
            if node.parent_id is not None:
                parent = next((n for n in self.parent.notebooks if n.id == node.parent_id), None)
                if parent:
                    # 计算起点和终点
                    start_x = parent.x
                    start_y = parent.y + self.parent.node_height / 2
                    end_x = node.x
                    end_y = node.y - self.parent.node_height / 2
                    
                    # 绘制贝塞尔曲线
                    path = QPainterPath()
                    path.moveTo(start_x, start_y)
                    
                    # 计算控制点
                    control1_x = start_x + self.parent.bezier_offset
                    control1_y = start_y
                    control2_x = end_x - self.parent.bezier_offset
                    control2_y = end_y
                    
                    path.cubicTo(control1_x, control1_y, control2_x, control2_y, end_x, end_y)
                    painter.drawPath(path)
    
    def draw_nodes(self, painter):
        """绘制节点"""
        for node in self.parent.notebooks:
            # 检查是否是悬停节点
            is_hover = self.hover_node is not None and self.hover_node.id == node.id
            
            # 设置节点样式
            fill_color = self.parent.node_hover_color if is_hover else self.parent.node_fill_color
            border_color = self.parent.node_hover_border_color if is_hover else self.parent.node_border_color
            
            # 绘制节点矩形
            rect = QRectF(node.x - self.parent.node_width / 2, 
                         node.y - self.parent.node_height / 2, 
                         self.parent.node_width, 
                         self.parent.node_height)
            
            painter.setPen(QPen(border_color, 2, self.parent.node_border_style))
            painter.setBrush(QBrush(fill_color))
            painter.drawRoundedRect(rect, 5, 5)
            
            # 绘制节点文本
            painter.setPen(QPen(Qt.black))
            painter.setFont(QFont("SimHei", 9))
            
            # 绘制ID和标题
            painter.drawText(rect, Qt.AlignCenter, f"ID: {node.id}\n{node.title}")
    
    def mousePressEvent(self, event):
        """鼠标按下事件处理"""
        if event.button() == Qt.LeftButton:
            # 检查是否点击了节点
            pos = event.pos()
            for node in self.parent.notebooks:
                rect = QRectF(node.x - self.parent.node_width / 2, 
                             node.y - self.parent.node_height / 2, 
                             self.parent.node_width, 
                             self.parent.node_height)
                
                if rect.contains(pos):
                    self.dragging_node = node
                    self.drag_offset = QPointF(pos.x() - node.x, pos.y() - node.y)
                    self.update()
                    break
    
    def mouseReleaseEvent(self, event):
        """鼠标释放事件处理"""
        if event.button() == Qt.LeftButton and self.dragging_node:
            if self.parent.layout_mode == 'auto':
                # 在自动布局模式下，调整节点位置以避免重叠
                self.parent.adjust_node_position(self.dragging_node)
            
            self.dragging_node = None
            self.update()
    
    def mouseMoveEvent(self, event):
        """鼠标移动事件处理"""
        pos = event.pos()
        
        # 检查悬停节点
        hover_node = None
        for node in self.parent.notebooks:
            rect = QRectF(node.x - self.parent.node_width / 2, 
                         node.y - self.parent.node_height / 2, 
                         self.parent.node_width, 
                         self.parent.node_height)
            
            if rect.contains(pos):
                hover_node = node
                break
        
        if hover_node != self.hover_node:
            self.hover_node = hover_node
            self.update()
        
        # 处理拖动
        if self.dragging_node:
            # 计算新位置
            new_x = pos.x() - self.drag_offset.x()
            new_y = pos.y() - self.drag_offset.y()
            
            # 确保节点在画布内
            canvas_width = self.width()
            canvas_height = self.height()
            
            new_x = max(self.parent.node_width/2, min(canvas_width - self.parent.node_width/2, new_x))
            new_y = max(self.parent.node_height/2, min(canvas_height - self.parent.node_height/2, new_y))
            
            # 更新节点位置
            self.dragging_node.x = new_x
            self.dragging_node.y = new_y
            
            self.update()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = NotebookTreeViewer()
    window.show()
    sys.exit(app.exec_())