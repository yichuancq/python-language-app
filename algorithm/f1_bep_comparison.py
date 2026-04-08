import sys
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QDoubleSpinBox, QPushButton, 
                            QGroupBox, QGridLayout, QTabWidget)
from PyQt5.QtCore import Qt

# 设置matplotlib支持中文显示
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

class F1BEPComparisonTool(QMainWindow):
    """F1值与BEP值比较工具主窗口"""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("F1值与BEP值比较工具")
        self.setGeometry(100, 100, 1000, 600)
        
        # 创建中心部件和布局
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QHBoxLayout(self.central_widget)
        
        # 创建参数设置面板
        self.setup_parameter_panel()
        
        # 创建结果显示面板
        self.setup_result_panel()
        
        # 初始化数据
        self.results = None
    
    def setup_parameter_panel(self):
        """设置参数面板"""
        param_panel = QGroupBox("学习器参数设置")
        param_layout = QGridLayout(param_panel)
        
        # 学习器A参数
        a_group = QGroupBox("学习器A")
        a_layout = QGridLayout(a_group)
        
        a_layout.addWidget(QLabel("精确率 (P):"), 0, 0)
        self.p_a = QDoubleSpinBox()
        self.p_a.setRange(0.01, 0.99)
        self.p_a.setValue(0.8)
        self.p_a.setSingleStep(0.01)
        a_layout.addWidget(self.p_a, 0, 1)
        
        a_layout.addWidget(QLabel("召回率 (R):"), 1, 0)
        self.r_a = QDoubleSpinBox()
        self.r_a.setRange(0.01, 0.99)
        self.r_a.setValue(0.6)
        self.r_a.setSingleStep(0.01)
        a_layout.addWidget(self.r_a, 1, 1)
        
        param_layout.addWidget(a_group, 0, 0, 1, 2)
        
        # 学习器B参数
        b_group = QGroupBox("学习器B")
        b_layout = QGridLayout(b_group)
        
        b_layout.addWidget(QLabel("精确率 (P):"), 0, 0)
        self.p_b = QDoubleSpinBox()
        self.p_b.setRange(0.01, 0.99)
        self.p_b.setValue(0.6)
        self.p_b.setSingleStep(0.01)
        b_layout.addWidget(self.p_b, 0, 1)
        
        b_layout.addWidget(QLabel("召回率 (R):"), 1, 0)
        self.r_b = QDoubleSpinBox()
        self.r_b.setRange(0.01, 0.99)
        self.r_b.setValue(0.8)
        self.r_b.setSingleStep(0.01)
        b_layout.addWidget(self.r_b, 1, 1)
        
        param_layout.addWidget(b_group, 1, 0, 1, 2)
        
        # 计算按钮
        self.calculate_button = QPushButton("计算并比较")
        self.calculate_button.clicked.connect(self.calculate_metrics)
        param_layout.addWidget(self.calculate_button, 2, 0, 1, 2)
        
        # 添加到主布局
        self.main_layout.addWidget(param_panel, 1)
    
    def setup_result_panel(self):
        """设置结果显示面板"""
        result_panel = QGroupBox("比较结果")
        result_layout = QVBoxLayout(result_panel)
        
        # 创建标签页控件
        self.tab_widget = QTabWidget()
        
        # 统计信息标签页
        self.stats_tab = QWidget()
        self.stats_layout = QVBoxLayout(self.stats_tab)
        self.stats_label = QLabel("计算结果将显示在这里")
        self.stats_label.setAlignment(Qt.AlignCenter)
        self.stats_layout.addWidget(self.stats_label)
        self.tab_widget.addTab(self.stats_tab, "统计信息")
        
        # F1-BEP关系图标签页
        self.f1_bep_tab = QWidget()
        self.f1_bep_layout = QVBoxLayout(self.f1_bep_tab)
        self.f1_bep_canvas = FigureCanvas(Figure(figsize=(7, 5)))
        self.f1_bep_layout.addWidget(self.f1_bep_canvas)
        self.tab_widget.addTab(self.f1_bep_tab, "F1-BEP关系图")
        
        # PR曲线图标签页
        self.pr_tab = QWidget()
        self.pr_layout = QVBoxLayout(self.pr_tab)
        self.pr_canvas = FigureCanvas(Figure(figsize=(7, 5)))
        self.pr_layout.addWidget(self.pr_canvas)
        self.tab_widget.addTab(self.pr_tab, "PR曲线图")
        
        # 添加标签页控件到结果布局
        result_layout.addWidget(self.tab_widget)
        
        # 添加到主布局
        self.main_layout.addWidget(result_panel, 3)
    
    def calculate_metrics(self):
        """计算并比较F1值和BEP值"""
        # 获取参数
        p_a = self.p_a.value()
        r_a = self.r_a.value()
        p_b = self.p_b.value()
        r_b = self.r_b.value()
        
        # 计算F1值
        f1_a = 2 * p_a * r_a / (p_a + r_a) if (p_a + r_a) > 0 else 0
        f1_b = 2 * p_b * r_b / (p_b + r_b) if (p_b + r_b) > 0 else 0
        
        # 计算BEP值 (P=R时的值)
        # 这里简化为直接使用给定的P和R中较接近的值
        bep_a = min(p_a, r_a)
        bep_b = min(p_b, r_b)
        
        # 生成不同阈值下的PR曲线数据点 (简化模拟)
        thresholds = np.linspace(0, 1, 100)
        
        # 模拟学习器A的PR曲线 (假设学习器A在高阈值时有更好的P-R平衡)
        p_curve_a = p_a * np.exp(-2 * thresholds) + 0.1
        r_curve_a = r_a * (1 - np.exp(-5 * thresholds))
        
        # 模拟学习器B的PR曲线 (假设学习器B在低阈值时有更好的召回率)
        p_curve_b = p_b * np.exp(-1 * thresholds) + 0.1
        r_curve_b = r_b * (1 - np.exp(-3 * thresholds))
        
        # 确保PR值在合理范围内
        p_curve_a = np.clip(p_curve_a, 0, 1)
        r_curve_a = np.clip(r_curve_a, 0, 1)
        p_curve_b = np.clip(p_curve_b, 0, 1)
        r_curve_b = np.clip(r_curve_b, 0, 1)
        
        # 找出每个学习器的BEP点 (P=R的点)
        bep_idx_a = np.argmin(np.abs(p_curve_a - r_curve_a))
        bep_p_a, bep_r_a = p_curve_a[bep_idx_a], r_curve_a[bep_idx_a]
        
        bep_idx_b = np.argmin(np.abs(p_curve_b - r_curve_b))
        bep_p_b, bep_r_b = p_curve_b[bep_idx_b], r_curve_b[bep_idx_b]
        
        # 保存结果
        self.results = {
            'f1_a': f1_a, 'f1_b': f1_b,
            'bep_a': bep_a, 'bep_b': bep_b,
            'p_curve_a': p_curve_a, 'r_curve_a': r_curve_a,
            'p_curve_b': p_curve_b, 'r_curve_b': r_curve_b,
            'bep_p_a': bep_p_a, 'bep_r_a': bep_r_a,
            'bep_p_b': bep_p_b, 'bep_r_b': bep_r_b
        }
        
        # 更新UI显示
        self.update_result_display()
    
    def update_result_display(self):
        """更新结果显示"""
        if self.results is None:
            return
            
        # 更新统计信息
        f1_a = self.results['f1_a']
        f1_b = self.results['f1_b']
        bep_a = self.results['bep_a']
        bep_b = self.results['bep_b']
        
        stats_text = (f"学习器A: F1 = {f1_a:.4f}, BEP = {bep_a:.4f}\n"
                     f"学习器B: F1 = {f1_b:.4f}, BEP = {bep_b:.4f}\n\n"
                     f"{'F1值比较: 学习器A > 学习器B' if f1_a > f1_b else 'F1值比较: 学习器B > 学习器A'}\n"
                     f"{'BEP值比较: 学习器A > 学习器B' if bep_a > bep_b else 'BEP值比较: 学习器B > 学习器A'}\n\n"
                     f"{'结论: F1值高的学习器BEP值也高' if (f1_a > f1_b) == (bep_a > bep_b) else '结论: F1值高的学习器BEP值不一定高'}")
        
        self.stats_label.setText(stats_text)
        
        # 更新F1-BEP关系图
        self.f1_bep_canvas.figure.clear()
        ax = self.f1_bep_canvas.figure.add_subplot(111)
        
        # 绘制F1和BEP点
        ax.scatter([f1_a], [bep_a], color='blue', s=100, label='学习器A')
        ax.scatter([f1_b], [bep_b], color='red', s=100, label='学习器B')
        
        # 添加参考线
        ax.axhline(y=max(bep_a, bep_b), color='gray', linestyle='--', alpha=0.5)
        ax.axvline(x=max(f1_a, f1_b), color='gray', linestyle='--', alpha=0.5)
        
        # 设置图表属性
        ax.set_xlabel('F1值')
        ax.set_ylabel('BEP值')
        ax.set_title('F1值与BEP值比较')
        ax.legend()
        ax.grid(True, linestyle='--', alpha=0.7)
        
        self.f1_bep_canvas.figure.tight_layout()
        self.f1_bep_canvas.draw()
        
        # 更新PR曲线图
        self.pr_canvas.figure.clear()
        ax = self.pr_canvas.figure.add_subplot(111)
        
        # 绘制PR曲线
        ax.plot(self.results['r_curve_a'], self.results['p_curve_a'], 
                color='blue', label='学习器A PR曲线')
        ax.plot(self.results['r_curve_b'], self.results['p_curve_b'], 
                color='red', label='学习器B PR曲线')
        
        # 标记BEP点
        ax.scatter([self.results['bep_r_a']], [self.results['bep_p_a']], 
                  color='blue', s=100, marker='*', label='学习器A BEP')
        ax.scatter([self.results['bep_r_b']], [self.results['bep_p_b']], 
                  color='red', s=100, marker='*', label='学习器B BEP')
        
        # 添加F1等高线
        f1_levels = [0.2, 0.4, 0.6, 0.8]
        r_grid = np.linspace(0.01, 1, 100)
        p_grid = np.linspace(0.01, 1, 100)
        R, P = np.meshgrid(r_grid, p_grid)
        F1 = 2 * P * R / (P + R)
        
        contour = ax.contour(R, P, F1, levels=f1_levels, colors='gray', linestyles='--', alpha=0.5)
        ax.clabel(contour, inline=True, fontsize=8)
        
        # 设置图表属性
        ax.set_xlabel('召回率 (R)')
        ax.set_ylabel('精确率 (P)')
        ax.set_title('PR曲线与BEP点')
        ax.legend()
        ax.grid(True, linestyle='--', alpha=0.7)
        ax.set_xlim(0, 1.05)
        ax.set_ylim(0, 1.05)
        
        self.pr_canvas.figure.tight_layout()
        self.pr_canvas.draw()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = F1BEPComparisonTool()
    window.show()
    sys.exit(app.exec_())    


# 这个应用程序创建了一个直观的图形界面，用于比较两个学习器的 F1 值和 BEP 值之间的关系。主要功能包括：
# 参数自定义：
# 可设置学习器 A 和 B 的精确率 (P) 和召回率 (R)
# 实时计算并比较 F1 值和 BEP 值
# 结果可视化：
# 在统计信息面板中显示两个学习器的 F1 值和 BEP 值
# 绘制 F1-BEP 关系图，直观展示两个学习器在这两个指标上的表现
# 绘制 PR 曲线图，展示精确率和召回率的关系，并标记 BEP 点
# 交互体验：
# 清晰的参数设置面板和多标签结果显示区域
# 中文界面支持，确保所有文本正常显示
# PR 曲线图中添加了 F1 等高线，帮助理解 F1 值与 PR 值的关系
# 通过调整不同的精确率和召回率组合，用户可以直观地观察到：即使学习器 A 的 F1 值比学习器 B 高，其 BEP 值也不一定比 B 高。
# 这验证了 F1 值和 BEP 值是从不同角度评估模型性能的指标，两者之间没有必然的关联