import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QGraphicsScene, QGraphicsView, 
                            QGraphicsItem, QGraphicsEllipseItem, QGraphicsTextItem, 
                            QGraphicsLineItem, QToolBar, QAction, QInputDialog, 
                            QMessageBox, QGraphicsItemGroup)
from PyQt5.QtCore import Qt, QPointF, QRectF, QLineF
from PyQt5.QtGui import QPen, QBrush, QColor, QFont, QPainterPath, QPainter  # 添加QPainter导入

class Department:
    def __init__(self, id, name, parent=None):
        self.id = id
        self.name = name
        self.parent = parent
        self.children = []
        
    def __str__(self):
        return f"{self.id}: {self.name}"

class NodeItem(QGraphicsItemGroup):
    def __init__(self, department, parent=None):
        super().__init__(parent)
        self.department = department
        self.radius = 30
        self.setupNode()
        
    def setupNode(self):
        # 创建节点圆形
        circle = QGraphicsEllipseItem(0, 0, self.radius*2, self.radius*2, self)
        circle.setBrush(QBrush(QColor("#4CAF50")))
        circle.setPen(QPen(QColor("#2E7D32"), 2))
        circle.setZValue(1)
        
        # 创建ID文本
        id_text = QGraphicsTextItem(str(self.department.id), self)
        font = QFont("Arial", 12, QFont.Bold)
        id_text.setFont(font)
        id_text.setDefaultTextColor(Qt.white)
        id_text.setPos(self.radius - id_text.boundingRect().width()/2, 
                       self.radius - id_text.boundingRect().height() - 2)
        id_text.setZValue(2)
        
        # 创建名称文本
        name_text = QGraphicsTextItem(self.department.name, self)
        font = QFont("Arial", 10)
        name_text.setFont(font)
        name_text.setDefaultTextColor(Qt.white)
        name_text.setPos(self.radius - name_text.boundingRect().width()/2, 
                        self.radius + 2)
        name_text.setZValue(2)
        
        # 设置整个组的位置
        self.setPos(-self.radius, -self.radius)
        
    def boundingRect(self):
        return QRectF(-self.radius, -self.radius, self.radius*2, self.radius*2)

class TreeScene(QGraphicsScene):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.root = None
        self.level_spacing = 120
        self.node_spacing = 60
        self.nodes = {}  # 存储节点项
        self.edges = []  # 存储边
        
    def setRoot(self, root):
        self.root = root
        self.clear()
        self.nodes.clear()
        self.edges.clear()
        if self.root:
            self.drawTree()
            
    def drawTree(self):
        if not self.root:
            return
            
        # 计算树的尺寸
        tree_width = self.calculateTreeWidth(self.root)
        
        # 绘制树
        self._drawTreeRecursive(self.root, 0, tree_width, 50)
        
        # 调整场景边界
        self.setSceneRect(self.itemsBoundingRect())
        
    def calculateTreeWidth(self, node):
        if not node.children:
            return 1
        total_width = 0
        for child in node.children:
            total_width += self.calculateTreeWidth(child)
        return total_width
        
    def _drawTreeRecursive(self, node, start_idx, total_width, y):
        if not node:
            return
            
        # 计算当前节点的x位置
        if not node.children:
            child_width = 1
            x = start_idx * self.node_spacing + self.node_spacing / 2
        else:
            child_width = total_width / len(node.children)
            x = start_idx * self.node_spacing + total_width * self.node_spacing / 2
            
        # 创建节点项
        node_item = NodeItem(node)
        node_item.setPos(x, y)
        self.addItem(node_item)
        self.nodes[node.id] = node_item
        
        # 绘制子节点和连接线
        next_y = y + self.level_spacing
        child_start_idx = start_idx
        
        for child in node.children:
            child_width = self.calculateTreeWidth(child)
            child_x = child_start_idx * self.node_spacing + child_width * self.node_spacing / 2
            
            # 绘制连接线
            edge = QGraphicsLineItem(x, y + 30, child_x, next_y - 30)
            pen = QPen(QColor("#999999"), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            edge.setPen(pen)
            self.addItem(edge)
            self.edges.append(edge)
            
            # 递归绘制子节点
            self._drawTreeRecursive(child, child_start_idx, child_width, next_y)
            
            child_start_idx += child_width

class DepartmentTreeVisualizer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.root = None
        self.initUI()
        
    def initUI(self):
        # 设置窗口
        self.setWindowTitle("部门树可视化工具")
        self.setGeometry(100, 100, 1000, 700)
        
        # 创建场景和视图
        self.scene = TreeScene(self)
        self.view = QGraphicsView(self.scene)
        self.view.setRenderHint(QPainter.Antialiasing)  # 修正抗锯齿设置
        self.view.setDragMode(QGraphicsView.RubberBandDrag)
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.view.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setCentralWidget(self.view)
        
        # 创建工具栏
        self.createToolBar()
        
        # 初始绘制
        self.updateTree()
        
    def createToolBar(self):
        toolbar = QToolBar("工具栏", self)
        self.addToolBar(toolbar)
        
        # 添加部门按钮
        add_action = QAction("添加部门", self)
        add_action.triggered.connect(self.addDepartment)
        toolbar.addAction(add_action)
        
        # 删除部门按钮
        delete_action = QAction("删除部门", self)
        delete_action.triggered.connect(self.deleteDepartment)
        toolbar.addAction(delete_action)
        
        # 清空树按钮
        clear_action = QAction("清空组织", self)
        clear_action.triggered.connect(self.clearTree)
        toolbar.addAction(clear_action)
        
        # 查找部门按钮
        search_action = QAction("查找部门", self)
        search_action.triggered.connect(self.searchDepartment)
        toolbar.addAction(search_action)
        
        # 模拟数据按钮
        demo_action = QAction("加载模拟数据", self)
        demo_action.triggered.connect(self.loadDemoData)
        toolbar.addAction(demo_action)
        
        # 缩放按钮
        zoom_in_action = QAction("放大", self)
        zoom_in_action.triggered.connect(self.zoomIn)
        toolbar.addAction(zoom_in_action)
        
        zoom_out_action = QAction("缩小", self)
        zoom_out_action.triggered.connect(self.zoomOut)
        toolbar.addAction(zoom_out_action)
        
        fit_action = QAction("适应视图", self)
        fit_action.triggered.connect(self.fitView)
        toolbar.addAction(fit_action)
        
    def updateTree(self):
        self.scene.setRoot(self.root)
        
    def addDepartment(self):
        name, ok = QInputDialog.getText(self, "添加部门", "请输入部门名称:")
        if not ok or not name:
            return
            
        if self.root is None:
            # 创建根部门
            self.root = Department(1, name)
            QMessageBox.information(self, "成功", f"创建根部门: {name}")
        else:
            # 创建子部门
            parent_id, ok = QInputDialog.getInt(self, "添加部门", "请输入父部门ID:", 
                                             min=1, max=1000)
            if not ok:
                return
                
            parent = self.findDepartment(self.root, parent_id)
            if not parent:
                QMessageBox.critical(self, "错误", f"找不到ID为{parent_id}的父部门!")
                return
                
            # 获取新部门ID
            max_id = self.getMaxId(self.root)
            new_id = max_id + 1
            
            # 创建新部门
            new_department = Department(new_id, name, parent)
            parent.children.append(new_department)
                
            QMessageBox.information(self, "成功", f"添加部门: {name} 到 {parent.name}")
        
        # 重绘树
        self.updateTree()
    
    def deleteDepartment(self):
        id, ok = QInputDialog.getInt(self, "删除部门", "请输入要删除的部门ID:", 
                                  min=1, max=1000)
        if not ok:
            return
            
        if self.root is None:
            QMessageBox.critical(self, "错误", "组织为空!")
            return
            
        if self.root.id == id:
            if QMessageBox.question(self, "确认", "确定要删除整个组织吗?", 
                                 QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
                self.root = None
        else:
            parent = self.findParent(self.root, id)
            if not parent:
                QMessageBox.critical(self, "错误", f"找不到ID为{id}的部门!")
                return
                
            # 从父部门的子列表中移除
            for i, child in enumerate(parent.children):
                if child.id == id:
                    parent.children.pop(i)
                    break
                
            QMessageBox.information(self, "成功", f"已删除部门ID: {id}")
        
        # 重绘树
        self.updateTree()
    
    def clearTree(self):
        if QMessageBox.question(self, "确认", "确定要清空整个组织吗?", 
                             QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            self.root = None
            self.updateTree()
    
    def searchDepartment(self):
        id, ok = QInputDialog.getInt(self, "查找部门", "请输入要查找的部门ID:", 
                                  min=1, max=1000)
        if not ok:
            return
            
        department = self.findDepartment(self.root, id)
        if not department:
            QMessageBox.information(self, "查找结果", f"找不到ID为{id}的部门!")
        else:
            info = f"找到部门:\nID: {department.id}\n名称: {department.name}"
            if department.parent:
                info += f"\n上级部门: {department.parent.name}"
            else:
                info += "\n上级部门: 无 (根部门)"
                
            QMessageBox.information(self, "查找结果", info)
            
            # 如果找到，滚动到该节点
            if department.id in self.scene.nodes:
                node_item = self.scene.nodes[department.id]
                self.view.centerOn(node_item)
    
    def findDepartment(self):
        if not current:
            return None
        if current.id == id:
            return current
            
        for child in current.children:
            result = self.findDepartment(child, id)
            if result:
                return result
                
        return None
    
    def findParent(self, current, id):
        if not current:
            return None
            
        for child in current.children:
            if child.id == id:
                return current
                
            result = self.findParent(child, id)
            if result:
                return result
                
        return None
    
    def getMaxId(self, current):
        if not current:
            return 0
            
        max_id = current.id
        for child in current.children:
            child_max = self.getMaxId(child)
            max_id = max(max_id, child_max)
            
        return max_id
    
    def loadDemoData(self):
        if self.root and QMessageBox.question(self, "确认", "当前已有数据，是否覆盖?", 
                                           QMessageBox.Yes | QMessageBox.No) == QMessageBox.No:
            return
                
        # 创建模拟部门数据
        self.root = Department(1, "董事会")
        
        hr = Department(2, "人力资源部", self.root)
        it = Department(3, "信息技术部", self.root)
        finance = Department(4, "财务部", self.root)
        marketing = Department(5, "市场部", self.root)
        self.root.children = [hr, it, finance, marketing]
        
        # 人力资源部子部门
        recruit = Department(6, "招聘组", hr)
        training = Department(7, "培训组", hr)
        payroll = Department(8, "薪酬组", hr)
        hr.children = [recruit, training, payroll]
        
        # 信息技术部子部门
        dev = Department(9, "开发组", it)
        ops = Department(10, "运维组", it)
        qa = Department(11, "测试组", it)
        it.children = [dev, ops, qa]
        
        # 开发组子部门
        frontend = Department(12, "前端开发", dev)
        backend = Department(13, "后端开发", dev)
        mobile = Department(14, "移动开发", dev)
        dev.children = [frontend, backend, mobile]
        
        # 市场部子部门
        brand = Department(15, "品牌推广", marketing)
        digital = Department(16, "数字营销", marketing)
        marketing.children = [brand, digital]
        
        # 重绘树
        self.updateTree()
        QMessageBox.information(self, "成功", "已加载模拟部门数据!")
    
    def zoomIn(self):
        self.view.scale(1.2, 1.2)
    
    def zoomOut(self):
        self.view.scale(0.8, 0.8)
    
    def fitView(self):
        if not self.scene.itemsBoundingRect().isNull():
            self.view.fitInView(self.scene.itemsBoundingRect(), Qt.KeepAspectRatio)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = DepartmentTreeVisualizer()
    window.show()
    sys.exit(app.exec_())    