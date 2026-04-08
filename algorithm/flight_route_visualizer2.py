import sys
import math
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QPushButton, QComboBox, 
                             QSpinBox, QRadioButton, QButtonGroup, QDialog, 
                             QFormLayout, QLineEdit, QMessageBox, QScrollArea)
from PyQt5.QtCore import Qt, QPointF, QRectF
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QFont, QPainterPath

class AirportNode:
    def __init__(self, code, name, x, y):
        self.code = code
        self.name = name
        self.x = x
        self.y = y
        self.selected = False
        self.rect = QRectF(x-30, y-20, 60, 40)  # 节点矩形区域
    
    def contains(self, point):
        return self.rect.contains(point)
    
    def move(self, dx, dy):
        self.x += dx
        self.y += dy
        self.rect.moveTo(self.x-30, self.y-20)
    
    def draw(self, painter):
        # 绘制机场矩形
        color = QColor(231, 76, 60) if not self.selected else QColor(46, 204, 113)
        painter.setBrush(QBrush(color))
        painter.setPen(QPen(QColor(192, 57, 43), 2))
        painter.drawRoundedRect(self.rect, 5, 5)
        
        # 绘制机场名称和代码
        painter.setFont(QFont("Arial", 10, QFont.Bold))
        painter.setPen(QPen(Qt.white))
        painter.drawText(self.rect, Qt.AlignCenter, f"{self.code}\n{self.name}")

class Route:
    def __init__(self, start_node, end_node, passengers, line_type="直线"):
        self.start_node = start_node
        self.end_node = end_node
        self.passengers = passengers
        self.line_type = line_type
    
    def draw(self, painter):
        # 计算起点和终点位置（从矩形边缘出发）
        dx = self.end_node.x - self.start_node.x
        dy = self.end_node.y - self.start_node.y
        distance = math.sqrt(dx*dx + dy*dy)
        
        if distance == 0:
            return
        
        # 从矩形边缘出发的调整
        adjust_factor = 30 / distance  # 30是矩形宽度的一半
        start_x = self.start_node.x + dx * adjust_factor
        start_y = self.start_node.y + dy * adjust_factor
        end_x = self.end_node.x - dx * adjust_factor
        end_y = self.end_node.y - dy * adjust_factor
        
        # 绘制航线
        painter.setPen(QPen(QColor(52, 152, 219), 2))
        
        if self.line_type == "直线":
            # 绘制直线
            painter.drawLine(start_x, start_y, end_x, end_y)
            
            # 绘制箭头
            self._draw_arrow(painter, end_x, end_y, dx/distance, dy/distance)
            
            # 计算标签位置
            mid_x = (start_x + end_x) / 2
            mid_y = (start_y + end_y) / 2
            angle = math.atan2(dy, dx)
        else:  # 折线
            # 计算中间控制点（水平折线）
            control_x = (start_x + end_x) / 2
            
            # 绘制折线
            painter.drawLine(start_x, start_y, control_x, start_y)
            painter.drawLine(control_x, start_y, control_x, end_y)
            painter.drawLine(control_x, end_y, end_x, end_y)
            
            # 绘制箭头
            self._draw_arrow(painter, end_x, end_y, dx/distance, dy/distance)
            
            # 计算标签位置（放在折线中间）
            mid_x = control_x
            mid_y = (start_y + end_y) / 2
            angle = math.atan2(dy, dx) if dy != 0 else (0 if dx > 0 else math.pi)
        
        # 绘制人数标签
        label_distance = 30
        label_x = mid_x + label_distance * math.sin(angle)
        label_y = mid_y - label_distance * math.cos(angle)
        
        painter.setBrush(QBrush(Qt.white))
        painter.setPen(QPen(QColor(44, 62, 80), 1))
        painter.drawEllipse(QPointF(label_x, label_y), 15, 15)
        
        painter.setFont(QFont("Arial", 10, QFont.Bold))
        painter.setPen(QPen(QColor(44, 62, 80)))
        painter.drawText(QPointF(label_x, label_y), str(self.passengers))
    
    def _draw_arrow(self, painter, x, y, dx, dy):
        # 绘制箭头
        arrow_size = 10
        arrow_angle = math.pi / 6
        
        # 计算箭头的两个点
        angle = math.atan2(dy, dx)
        arrow_x1 = x - arrow_size * math.cos(angle - arrow_angle)
        arrow_y1 = y - arrow_size * math.sin(angle - arrow_angle)
        arrow_x2 = x - arrow_size * math.cos(angle + arrow_angle)
        arrow_y2 = y - arrow_size * math.sin(angle + arrow_angle)
        
        # 绘制箭头三角形
        path = QPainterPath()
        path.moveTo(x, y)
        path.lineTo(arrow_x1, arrow_y1)
        path.lineTo(arrow_x2, arrow_y2)
        path.closeSubpath()
        
        painter.fillPath(path, QBrush(QColor(52, 152, 219)))

class MapWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(800, 500)
        self.airports = []
        self.routes = []
        self.dragging = False
        self.dragged_node = None
        self.last_pos = QPointF()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # 绘制航线
        for route in self.routes:
            route.draw(painter)
        
        # 绘制机场
        for airport in self.airports:
            airport.draw(painter)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            pos = event.pos()
            # 检查是否点击了某个机场
            for airport in self.airports:
                if airport.contains(pos):
                    self.dragging = True
                    self.dragged_node = airport
                    self.last_pos = pos
                    airport.selected = True
                    self.update()
                    return
            
            # 未点击任何机场，取消所有选择
            for airport in self.airports:
                if airport.selected:
                    airport.selected = False
            self.update()
    
    def mouseMoveEvent(self, event):
        if self.dragging and self.dragged_node:
            pos = event.pos()
            dx = pos.x() - self.last_pos.x()
            dy = pos.y() - self.last_pos.y()
            
            # 移动被拖动的节点
            self.dragged_node.move(dx, dy)
            self.last_pos = pos
            
            # 重绘
            self.update()
    
    def mouseReleaseEvent(self, event):
        self.dragging = False
        self.dragged_node = None
    
    def add_airport(self, code, name, x, y):
        # 检查三字码是否已存在
        for airport in self.airports:
            if airport.code == code:
                return False
        
        self.airports.append(AirportNode(code, name, x, y))
        self.update()
        return True
    
    def add_route(self, start_code, end_code, passengers, line_type="直线"):
        # 查找起点和终点机场
        start_node = next((a for a in self.airports if a.code == start_code), None)
        end_node = next((a for a in self.airports if a.code == end_code), None)
        
        if not start_node or not end_node:
            return False
        
        # 检查航线是否已存在
        for route in self.routes:
            if route.start_node == start_node and route.end_node == end_node:
                return False
        
        self.routes.append(Route(start_node, end_node, passengers, line_type))
        self.update()
        return True
    
    def clear_all(self):
        self.airports = []
        self.routes = []
        self.update()
    
    def set_route_type(self, route_type):
        for route in self.routes:
            route.line_type = route_type
        self.update()

class AddAirportDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("添加机场")
        self.resize(300, 200)
        
        layout = QFormLayout(self)
        
        self.code_edit = QLineEdit()
        self.name_edit = QLineEdit()
        self.x_edit = QLineEdit()
        self.y_edit = QLineEdit()
        
        layout.addRow("三字码:", self.code_edit)
        layout.addRow("名称:", self.name_edit)
        layout.addRow("X坐标:", self.x_edit)
        layout.addRow("Y坐标:", self.y_edit)
        
        button_layout = QHBoxLayout()
        ok_button = QPushButton("添加")
        cancel_button = QPushButton("取消")
        
        ok_button.clicked.connect(self.accept)
        cancel_button.clicked.connect(self.reject)
        
        button_layout.addWidget(ok_button)
        button_layout.addWidget(cancel_button)
        layout.addRow(button_layout)
    
    def get_data(self):
        try:
            return (
                self.code_edit.text().strip().upper(),
                self.name_edit.text().strip(),
                int(self.x_edit.text()),
                int(self.y_edit.text())
            )
        except ValueError:
            return None, None, None, None

class AddRouteDialog(QDialog):
    def __init__(self, airports, parent=None):
        super().__init__(parent)
        self.setWindowTitle("添加航线")
        self.resize(350, 200)
        
        layout = QFormLayout(self)
        
        self.start_combo = QComboBox()
        self.end_combo = QComboBox()
        self.passengers_edit = QLineEdit()
        
        for airport in airports:
            self.start_combo.addItem(airport.code)
            self.end_combo.addItem(airport.code)
        
        # 线路类型选择
        self.line_type_group = QButtonGroup(self)
        self.straight_radio = QRadioButton("直线")
        self.broken_radio = QRadioButton("折线")
        
        self.line_type_group.addButton(self.straight_radio, 0)
        self.line_type_group.addButton(self.broken_radio, 1)
        self.straight_radio.setChecked(True)
        
        line_type_layout = QHBoxLayout()
        line_type_layout.addWidget(self.straight_radio)
        line_type_layout.addWidget(self.broken_radio)
        
        layout.addRow("起点:", self.start_combo)
        layout.addRow("终点:", self.end_combo)
        layout.addRow("人数:", self.passengers_edit)
        layout.addRow("线路类型:", line_type_layout)
        
        button_layout = QHBoxLayout()
        ok_button = QPushButton("添加")
        cancel_button = QPushButton("取消")
        
        ok_button.clicked.connect(self.accept)
        cancel_button.clicked.connect(self.reject)
        
        button_layout.addWidget(ok_button)
        button_layout.addWidget(cancel_button)
        layout.addRow(button_layout)
    
    def get_data(self):
        try:
            line_type = "直线" if self.straight_radio.isChecked() else "折线"
            return (
                self.start_combo.currentText(),
                self.end_combo.currentText(),
                int(self.passengers_edit.text()),
                line_type
            )
        except ValueError:
            return None, None, None, None

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("航线图绘制工具")
        self.resize(900, 600)
        
        # 创建中心部件和布局
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # 创建控制面板
        control_layout = QHBoxLayout()
        
        self.add_airport_btn = QPushButton("添加机场")
        self.add_route_btn = QPushButton("添加航线")
        self.clear_btn = QPushButton("清除所有")
        
        self.line_type_label = QLabel("线路类型:")
        self.straight_radio = QRadioButton("直线")
        self.broken_radio = QRadioButton("折线")
        self.apply_line_type_btn = QPushButton("应用线路类型")
        
        self.add_airport_btn.clicked.connect(self.add_airport)
        self.add_route_btn.clicked.connect(self.add_route)
        self.clear_btn.clicked.connect(self.clear_all)
        self.apply_line_type_btn.clicked.connect(self.apply_line_type)
        
        control_layout.addWidget(self.add_airport_btn)
        control_layout.addWidget(self.add_route_btn)
        control_layout.addWidget(self.clear_btn)
        control_layout.addWidget(self.line_type_label)
        control_layout.addWidget(self.straight_radio)
        control_layout.addWidget(self.broken_radio)
        control_layout.addWidget(self.apply_line_type_btn)
        
        main_layout.addLayout(control_layout)
        
        # 创建地图部件
        self.map_widget = MapWidget()
        
        # 添加滚动区域
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(self.map_widget)
        
        main_layout.addWidget(scroll_area)
        
        # 初始化数据
        self.init_data()
    
    def init_data(self):
        # 添加示例机场
        self.map_widget.add_airport("HLD", "海拉尔东山机场", 150, 150)
        self.map_widget.add_airport("HET", "呼和浩特白塔机场", 400, 250)
        self.map_widget.add_airport("CAN", "广州白云国际机场", 650, 400)
        
        # 添加示例航线
        self.map_widget.add_route("HLD", "HET", 72, "直线")
        self.map_widget.add_route("HLD", "CAN", 84, "折线")
        self.map_widget.add_route("HET", "CAN", 136, "直线")
    
    def add_airport(self):
        dialog = AddAirportDialog(self)
        
        # 设置默认坐标为地图中心
        dialog.x_edit.setText(str(self.map_widget.width() // 2))
        dialog.y_edit.setText(str(self.map_widget.height() // 2))
        
        if dialog.exec_():
            code, name, x, y = dialog.get_data()
            if code and name and x is not None and y is not None:
                if not self.map_widget.add_airport(code, name, x, y):
                    QMessageBox.warning(self, "错误", f"三字码 {code} 已存在")
    
    def add_route(self):
        if not self.map_widget.airports:
            QMessageBox.warning(self, "错误", "请先添加机场")
            return
        
        dialog = AddRouteDialog(self.map_widget.airports, self)
        if dialog.exec_():
            start, end, passengers, line_type = dialog.get_data()
            if start and end and passengers is not None:
                if start == end:
                    QMessageBox.warning(self, "错误", "起点和终点不能相同")
                    return
                
                if not self.map_widget.add_route(start, end, passengers, line_type):
                    QMessageBox.warning(self, "错误", f"航线 {start} 到 {end} 已存在或机场不存在")
    
    def clear_all(self):
        if QMessageBox.question(self, "确认", "确定要清除所有机场和航线吗？") == QMessageBox.Yes:
            self.map_widget.clear_all()
    
    def apply_line_type(self):
        line_type = "直线" if self.straight_radio.isChecked() else "折线"
        self.map_widget.set_route_type(line_type)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())    