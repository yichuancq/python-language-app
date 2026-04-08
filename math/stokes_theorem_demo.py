
import sys
import numpy as np
import logging
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QSlider, QPushButton, QComboBox,
                            QGroupBox, QGridLayout, QSplitter)
from PyQt5.QtCore import Qt, pyqtSignal, QThread, pyqtSlot
from PyQt5.QtGui import QFont
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from matplotlib import cm
from PyQt5.QtWidgets import QSizePolicy
# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
# 使用 PyQt5 替代 matplotlib 原生 GUI：PyQt5 提供了更高效的事件处理和渲染机制，大幅提升界面响应速度。
# 分离计算和 UI 线程：
# 创建了专门的计算线程 (CalculationThread) 处理复杂的积分计算
# 使用信号槽机制在计算完成后更新 UI
# 计算过程中禁用按钮并显示状态，提升用户体验
# 改进 UI 布局：
# 使用 QSplitter 实现可调整大小的面板
# 分类组织控件，增强视觉层次结构
# 添加结果显示区域和日志面板
# 优化数值计算：
# 添加了对零除情况的处理
# 优化了向量场和旋度的计算
# 增强交互体验：
# 使用滑块控制曲线参数，提供更精确的控制
# 添加下拉菜单选择向量场类型，替代原有的复选框
# 计算结果实时显示在界面上
# 设置中文字体支持
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC", "sans-serif"]
plt.rcParams["axes.unicode_minus"] = False  # 正确显示负号

class MplCanvas(FigureCanvas):
    """Matplotlib画布，用于在Qt中显示3D图形"""
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111, projection='3d')
        super(MplCanvas, self).__init__(self.fig)
        self.setParent(parent)
        
        # 修改这里，使用正确的枚举值
        policy = QSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setSizePolicy(policy)
        FigureCanvas.updateGeometry(self)

class CalculationThread(QThread):
    """计算线程，用于在后台执行复杂计算，避免界面卡顿"""
    calculation_done = pyqtSignal(float, float, str)
    
    def __init__(self, boundary_curve, vector_field, curl, surface, t_max, num_points, plot_resolution):
        super(CalculationThread, self).__init__()
        self.boundary_curve = boundary_curve
        self.vector_field = vector_field
        self.curl = curl
        self.surface = surface
        self.t_max = t_max
        self.num_points = num_points
        self.plot_resolution = plot_resolution
        
    def run(self):
        try:
            # 计算曲线积分（环量）
            t = np.linspace(0, self.t_max, self.num_points)
            x, y, z = self.boundary_curve(t)
            
            dx_dt = np.gradient(x, t)
            dy_dt = np.gradient(y, t)
            dz_dt = np.gradient(z, t)
            
            line_integral = 0
            for i in range(len(t)-1):
                mid_t = (t[i] + t[i+1]) / 2
                mid_x, mid_y, mid_z = self.boundary_curve(mid_t)
                Fx, Fy, Fz = self.vector_field(mid_x, mid_y, mid_z)
                
                dlx = (x[i+1] - x[i])
                dly = (y[i+1] - y[i])
                dlz = (z[i+1] - z[i])
                
                line_integral += (Fx * dlx + Fy * dly + Fz * dlz)
            
            # 计算曲面积分（通量）
            u = np.linspace(0, 1, self.plot_resolution)
            v = np.linspace(0, self.t_max, self.plot_resolution)
            u_grid, v_grid = np.meshgrid(u, v)
            
            x_s, y_s, z_s = self.surface(u_grid, v_grid)
            
            # 使用参数化曲面计算法向量
            dx_du = np.gradient(x_s, u, axis=0)
            dy_du = np.gradient(y_s, u, axis=0)
            dz_du = np.gradient(z_s, u, axis=0)
            
            dx_dv = np.gradient(x_s, v, axis=1)
            dy_dv = np.gradient(y_s, v, axis=1)
            dz_dv = np.gradient(z_s, v, axis=1)
            
            # 计算叉积得到法向量
            nx = dy_du * dz_dv - dz_du * dy_dv
            ny = dz_du * dx_dv - dx_du * dz_dv
            nz = dx_du * dy_dv - dy_du * dx_dv
            
            # 法向量归一化
            norm = np.sqrt(nx**2 + ny**2 + nz**2)
            # 处理可能的零除情况
            mask = norm > 1e-10
            nx[mask] /= norm[mask]
            ny[mask] /= norm[mask]
            nz[mask] /= norm[mask]
            
            flux = 0
            for i in range(len(u)-1):
                for j in range(len(v)-1):
                    mid_u = (u[i] + u[i+1]) / 2
                    mid_v = (v[j] + v[j+1]) / 2
                    mid_x, mid_y, mid_z = self.surface(mid_u, mid_v)
                    
                    curl_x, curl_y, curl_z = self.curl(mid_x, mid_y, mid_z)
                    
                    # 计算微元面积
                    du = u[i+1] - u[i]
                    dv = v[j+1] - v[j]
                    
                    # 使用四个角点的法向量平均值
                    nxa = (nx[i,j] + nx[i+1,j] + nx[i,j+1] + nx[i+1,j+1]) / 4
                    nya = (ny[i,j] + ny[i+1,j] + ny[i,j+1] + ny[i+1,j+1]) / 4
                    nza = (nz[i,j] + nz[i+1,j] + nz[i,j+1] + nz[i+1,j+1]) / 4
                    
                    # 计算通量微元并累加
                    flux += (curl_x * nxa + curl_y * nya + curl_z * nza) * du * dv
            
            # 输出结果到日志
            error = abs(line_integral - flux)
            result_text = f"斯托克斯公式验证: 环量 ≈ 通量 ({error:.6f} 的误差)"
            logging.info(f"曲线积分结果（环量）: {line_integral:.4f}")
            logging.info(f"曲面积分结果（通量）: {flux:.4f}")
            logging.info(result_text)
            
            self.calculation_done.emit(line_integral, flux, result_text)
        except Exception as e:
            logging.error(f"计算过程中发生错误: {str(e)}")
            self.calculation_done.emit(0, 0, f"计算错误: {str(e)}")

class StokesTheoremDemo(QMainWindow):
    def __init__(self):
        super(StokesTheoremDemo, self).__init__()
        logging.info("初始化斯托克斯公式演示程序")
        
        self.setWindowTitle("斯托克斯公式演示")
        self.setGeometry(100, 100, 1200, 800)
        
        # 向量场参数
        self.v_field_type = '螺旋场'
        self.t_max = 2 * np.pi
        self.num_points = 50
        self.plot_resolution = 20
        
        # 创建主布局
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QHBoxLayout(self.central_widget)
        
        # 创建左侧控制面板
        self.control_panel = QWidget()
        self.control_layout = QVBoxLayout(self.control_panel)
        self.control_panel.setMaximumWidth(300)
        
        # 添加向量场选择
        self.field_group = QGroupBox("向量场类型")
        self.field_layout = QVBoxLayout(self.field_group)
        
        self.field_combo = QComboBox()
        self.field_combo.addItems(['螺旋场', '径向场', '旋转场'])
        self.field_combo.currentTextChanged.connect(self.update_field_type)
        self.field_layout.addWidget(QLabel("选择向量场类型:"))
        self.field_layout.addWidget(self.field_combo)
        
        self.control_layout.addWidget(self.field_group)
        
        # 添加曲线参数控制
        self.curve_group = QGroupBox("曲线参数")
        self.curve_layout = QVBoxLayout(self.curve_group)
        
        self.t_label = QLabel(f"曲线参数范围: {self.t_max:.2f}π")
        self.t_slider = QSlider(Qt.Horizontal)
        self.t_slider.setMinimum(1)
        self.t_slider.setMaximum(20)
        self.t_slider.setValue(20)  # 对应2π
        self.t_slider.valueChanged.connect(self.update_t)
        
        self.curve_layout.addWidget(self.t_label)
        self.curve_layout.addWidget(self.t_slider)
        
        self.control_layout.addWidget(self.curve_group)
        
        # 添加计算按钮
        self.calculate_button = QPushButton("刷新计算")
        self.calculate_button.clicked.connect(self.refresh_calculation)
        self.control_layout.addWidget(self.calculate_button)
        
        # 添加结果显示
        self.result_group = QGroupBox("计算结果")
        self.result_layout = QVBoxLayout(self.result_group)
        
        self.line_integral_label = QLabel("曲线积分（环量）:")
        self.flux_label = QLabel("曲面积分（通量）:")
        self.theorem_label = QLabel("验证结果:")
        
        self.result_layout.addWidget(self.line_integral_label)
        self.result_layout.addWidget(self.flux_label)
        self.result_layout.addWidget(self.theorem_label)
        
        self.control_layout.addWidget(self.result_group)
        
        # 添加日志显示
        self.logging_group = QGroupBox("日志")
        self.logging_layout = QVBoxLayout(self.logging_group)
        
        self.logging_text = QLabel("")
        self.logging_text.setWordWrap(True)
        self.logging_text.setAlignment(Qt.AlignTop)
        self.logging_text.setFont(QFont("Monospace", 9))
        
        self.logging_layout.addWidget(self.logging_text)
        self.control_layout.addWidget(self.logging_group)
        
        self.control_layout.addStretch(1)
        
        # 创建右侧3D绘图区域
        self.canvas = MplCanvas(self, width=8, height=6, dpi=100)
        
        # 添加分割器
        self.splitter = QSplitter(Qt.Horizontal)
        self.splitter.addWidget(self.control_panel)
        self.splitter.addWidget(self.canvas)
        self.splitter.setSizes([300, 900])
        
        self.main_layout.addWidget(self.splitter)
        
        # 初始化图形
        self.update_plot()
        
        logging.info("演示程序初始化完成")
    
    def vector_field(self, x, y, z, field_type=None):
        """定义不同类型的向量场"""
        if field_type is None:
            field_type = self.v_field_type
            
        logging.debug(f"计算{field_type}向量场在点({x:.2f}, {y:.2f}, {z:.2f})的值")
        
        if field_type == '螺旋场':
            Fx = -y
            Fy = x
            Fz = z/5
        elif field_type == '径向场':
            r = np.sqrt(x**2 + y**2 + z**2)
            Fx = x/r if r > 0 else 0
            Fy = y/r if r > 0 else 0
            Fz = z/r if r > 0 else 0
        elif field_type == '旋转场':
            Fx = -y
            Fy = x
            Fz = 0
        else:
            Fx = 0
            Fy = 0
            Fz = 0
            
        return Fx, Fy, Fz
    
    def curl(self, x, y, z, field_type=None):
        """计算向量场的旋度"""
        if field_type is None:
            field_type = self.v_field_type
            
        logging.debug(f"计算{field_type}向量场在点({x:.2f}, {y:.2f}, {z:.2f})的旋度")
        
        # 由于解析计算旋度较复杂，这里使用有限差分近似
        h = 0.01
        
        # 计算 curl F = (∂Fz/∂y - ∂Fy/∂z, ∂Fx/∂z - ∂Fz/∂x, ∂Fy/∂x - ∂Fx/∂y)
        Fx_y, Fy_y, Fz_y = self.vector_field(x, y+h, z, field_type)
        Fx_yn, Fy_yn, Fz_yn = self.vector_field(x, y-h, z, field_type)
        dFz_dy = (Fz_y - Fz_yn) / (2*h)
        dFy_dz = (self.vector_field(x, y, z+h, field_type)[1] - 
                  self.vector_field(x, y, z-h, field_type)[1]) / (2*h)
        
        Fx_z, Fy_z, Fz_z = self.vector_field(x, y, z+h, field_type)
        Fx_zn, Fy_zn, Fz_zn = self.vector_field(x, y, z-h, field_type)
        dFx_dz = (Fx_z - Fx_zn) / (2*h)
        dFz_dx = (self.vector_field(x+h, y, z, field_type)[2] - 
                  self.vector_field(x-h, y, z, field_type)[2]) / (2*h)
        
        Fx_x, Fy_x, Fz_x = self.vector_field(x+h, y, z, field_type)
        Fx_xn, Fy_xn, Fz_xn = self.vector_field(x-h, y, z, field_type)
        dFy_dx = (Fy_x - Fy_xn) / (2*h)
        dFx_dy = (self.vector_field(x, y+h, z, field_type)[0] - 
                  self.vector_field(x, y-h, z, field_type)[0]) / (2*h)
        
        curl_x = dFz_dy - dFy_dz
        curl_y = dFx_dz - dFz_dx
        curl_z = dFy_dx - dFx_dy
        
        return curl_x, curl_y, curl_z
    
    def boundary_curve(self, t):
        """定义边界曲线"""
        logging.debug(f"计算边界曲线上参数t的点坐标（t类型: {type(t).__name__}）")
        
        x = np.cos(t)
        y = np.sin(t)
        z = np.sin(2*t)/2
        return x, y, z
    
    def surface(self, u, v):
        """定义曲面（由边界曲线张成）"""
        logging.debug(f"计算曲面上参数u和v的点坐标（u,v类型: {type(u).__name__},{type(v).__name__}）")
        
        x = u * np.cos(v)
        y = u * np.sin(v)
        z = u * np.sin(2*v)/2
        return x, y, z
    
    def update_field_type(self, field_type):
        """更新向量场类型"""
        logging.info(f"向量场类型切换为: {field_type}")
        self.v_field_type = field_type
        self.update_plot()
    
    def update_t(self, value):
        """更新曲线参数"""
        self.t_max = value * np.pi / 10  # 将滑块值映射到0.1π到2π
        self.t_label.setText(f"曲线参数范围: {self.t_max/np.pi:.2f}π")
        logging.info(f"曲线参数更新为: {self.t_max:.2f}")
        self.update_plot()
    
    def update_plot(self):
        """更新图形显示"""
        logging.info("更新图形显示")
        self.canvas.axes.clear()
        
        # 设置图形范围
        self.canvas.axes.set_xlim([-1.5, 1.5])
        self.canvas.axes.set_ylim([-1.5, 1.5])
        self.canvas.axes.set_zlim([-1.5, 1.5])
        
        # 绘制向量场
        x_grid, y_grid, z_grid = np.meshgrid(
            np.linspace(-1.5, 1.5, 8),
            np.linspace(-1.5, 1.5, 8),
            np.linspace(-1.5, 1.5, 4)
        )
        
        Fx, Fy, Fz = np.zeros_like(x_grid), np.zeros_like(y_grid), np.zeros_like(z_grid)
        for i in range(x_grid.shape[0]):
            for j in range(x_grid.shape[1]):
                for k in range(x_grid.shape[2]):
                    Fx[i,j,k], Fy[i,j,k], Fz[i,j,k] = self.vector_field(
                        x_grid[i,j,k], y_grid[i,j,k], z_grid[i,j,k]
                    )
        
        # 规范化向量长度以便于观察
        norm = np.sqrt(Fx**2 + Fy**2 + Fz**2)
        max_norm = np.max(norm)
        if max_norm > 0:
            Fx = Fx / max_norm * 0.3
            Fy = Fy / max_norm * 0.3
            Fz = Fz / max_norm * 0.3
        
        self.canvas.axes.quiver(x_grid, y_grid, z_grid, Fx, Fy, Fz, 
                      color='blue', length=0.3, normalize=False, label='向量场')
        
        # 绘制边界曲线
        t = np.linspace(0, self.t_max, self.num_points)
        x, y, z = self.boundary_curve(t)
        self.canvas.axes.plot(x, y, z, 'r-', linewidth=2, label='边界曲线')
        
        # 绘制曲面
        u = np.linspace(0, 1, self.plot_resolution)
        v = np.linspace(0, self.t_max, self.plot_resolution)
        u_grid, v_grid = np.meshgrid(u, v)
        
        x_s, y_s, z_s = self.surface(u_grid, v_grid)
        surf = self.canvas.axes.plot_surface(x_s, y_s, z_s, alpha=0.3, cmap=cm.coolwarm,
                                  linewidth=0, antialiased=True)
        
        # 绘制旋度向量场
        curl_x, curl_y, curl_z = np.zeros_like(x_grid), np.zeros_like(y_grid), np.zeros_like(z_grid)
        for i in range(x_grid.shape[0]):
            for j in range(x_grid.shape[1]):
                for k in range(x_grid.shape[2]):
                    curl_x[i,j,k], curl_y[i,j,k], curl_z[i,j,k] = self.curl(
                        x_grid[i,j,k], y_grid[i,j,k], z_grid[i,j,k]
                    )
        
        # 规范化旋度向量长度以便于观察
        curl_norm = np.sqrt(curl_x**2 + curl_y**2 + curl_z**2)
        max_curl_norm = np.max(curl_norm)
        if max_curl_norm > 0:
            curl_x = curl_x / max_curl_norm * 0.3
            curl_y = curl_y / max_curl_norm * 0.3
            curl_z = curl_z / max_curl_norm * 0.3
        
        self.canvas.axes.quiver(x_grid, y_grid, z_grid, curl_x, curl_y, curl_z, 
                      color='green', length=0.3, normalize=False, label='旋度场')
        
        # 添加图例和标签
        self.canvas.axes.set_xlabel('X')
        self.canvas.axes.set_ylabel('Y')
        self.canvas.axes.set_zlabel('Z')
        self.canvas.axes.set_title(f'斯托克斯公式演示 - {self.v_field_type}')
        self.canvas.axes.legend()
        
        self.canvas.draw()
    
    def refresh_calculation(self):
        """刷新计算并输出结果"""
        logging.info("刷新计算结果")
        self.calculate_button.setEnabled(False)
        self.calculate_button.setText("计算中...")
        
        # 在单独的线程中执行计算，避免界面卡顿
        self.calculation_thread = CalculationThread(
            self.boundary_curve, 
            self.vector_field, 
            self.curl,
            self.surface,
            self.t_max,
            self.num_points,
            self.plot_resolution
        )
        self.calculation_thread.calculation_done.connect(self.on_calculation_done)
        self.calculation_thread.start()
    
    @pyqtSlot(float, float, str)
    def on_calculation_done(self, line_integral, flux, result_text):
        """计算完成后的回调函数"""
        self.calculate_button.setEnabled(True)
        self.calculate_button.setText("刷新计算")
        
        # 更新结果显示
        self.line_integral_label.setText(f"曲线积分（环量）: {line_integral:.4f}")
        self.flux_label.setText(f"曲面积分（通量）: {flux:.4f}")
        self.theorem_label.setText(f"验证结果: {result_text}")
        
        # 更新标题
        self.canvas.axes.set_title(f'斯托克斯公式演示 - {self.v_field_type} - 环量: {line_integral:.4f}, 通量: {flux:.4f}')
        self.canvas.draw()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = StokesTheoremDemo()
    window.show()
    sys.exit(app.exec_())    
