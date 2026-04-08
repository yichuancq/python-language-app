import sys
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QSpinBox, QDoubleSpinBox, 
                            QComboBox, QPushButton, QGroupBox, QGridLayout)
from PyQt5.QtCore import Qt
from sklearn.model_selection import StratifiedKFold, LeaveOneOut
from sklearn.datasets import make_classification

# 设置matplotlib支持中文显示
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]

class CrossValidationCanvas(FigureCanvas):
    """交叉验证结果绘图组件"""
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
        self.fig.tight_layout()

class CrossValidationTool(QMainWindow):
    """交叉验证可视化工具主窗口"""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("交叉验证可视化工具")
        self.setGeometry(100, 100, 1000, 600)
        
        # 创建中心部件和布局
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QHBoxLayout(self.central_widget)
        
        # 创建参数设置面板
        self.setup_parameter_panel()
        
        # 创建结果显示面板
        self.setup_result_panel()
        
        # 初始化数据和结果
        self.results = None
        
    def setup_parameter_panel(self):
        """设置参数面板"""
        param_panel = QGroupBox("参数设置")
        param_layout = QGridLayout(param_panel)
        
        # 样本数量设置
        param_layout.addWidget(QLabel("样本总数:"), 0, 0)
        self.sample_count = QSpinBox()
        self.sample_count.setRange(20, 1000)
        self.sample_count.setValue(100)
        param_layout.addWidget(self.sample_count, 0, 1)
        
        # 正例比例设置
        param_layout.addWidget(QLabel("正例比例:"), 1, 0)
        self.positive_ratio = QDoubleSpinBox()
        self.positive_ratio.setRange(0.1, 0.9)
        self.positive_ratio.setValue(0.5)
        self.positive_ratio.setSingleStep(0.05)
        param_layout.addWidget(self.positive_ratio, 1, 1)
        
        # 交叉验证方法设置
        param_layout.addWidget(QLabel("验证方法:"), 2, 0)
        self.cv_method = QComboBox()
        self.cv_method.addItems(["10折交叉验证", "留一法交叉验证"])
        param_layout.addWidget(self.cv_method, 2, 1)
        
        # 随机种子设置
        param_layout.addWidget(QLabel("随机种子:"), 3, 0)
        self.random_seed = QSpinBox()
        self.random_seed.setRange(0, 9999)
        self.random_seed.setValue(42)
        param_layout.addWidget(self.random_seed, 3, 1)
        
        # 运行按钮
        self.run_button = QPushButton("运行验证")
        self.run_button.clicked.connect(self.run_cross_validation)
        param_layout.addWidget(self.run_button, 4, 0, 1, 2)
        
        # 添加到主布局
        self.main_layout.addWidget(param_panel, 1)
    
    def setup_result_panel(self):
        """设置结果显示面板"""
        result_panel = QGroupBox("验证结果")
        result_layout = QVBoxLayout(result_panel)
        
        # 创建结果统计信息区域
        self.stats_label = QLabel("结果统计将显示在这里")
        self.stats_label.setAlignment(Qt.AlignCenter)
        result_layout.addWidget(self.stats_label)
        
        # 创建绘图区域
        self.canvas = CrossValidationCanvas(self, width=7, height=5)
        result_layout.addWidget(self.canvas)
        
        # 添加到主布局
        self.main_layout.addWidget(result_panel, 3)
    
    def run_cross_validation(self):
        """执行交叉验证并显示结果"""
        # 获取参数
        n_samples = self.sample_count.value()
        pos_ratio = self.positive_ratio.value()
        cv_type = self.cv_method.currentText()
        random_seed = self.random_seed.value()
        
        # 生成数据集
        X, y = make_classification(
            n_samples=n_samples,
            n_classes=2,
            weights=[pos_ratio, 1-pos_ratio],
            random_state=random_seed
        )
        
        # 执行交叉验证
        errors = []
        cv_name = ""
        
        if cv_type == "10折交叉验证":
            cv = StratifiedKFold(n_splits=10, shuffle=True, random_state=random_seed)
            cv_name = "10折交叉验证"
            for train_idx, test_idx in cv.split(X, y):
                X_train, X_test = X[train_idx], X[test_idx]
                y_train, y_test = y[train_idx], y[test_idx]
                
                # 训练集中正例数量
                pos_count = np.sum(y_train)
                neg_count = len(y_train) - pos_count
                
                # 模型预测逻辑
                if pos_count > neg_count:
                    y_pred = np.ones_like(y_test)
                elif pos_count < neg_count:
                    y_pred = np.zeros_like(y_test)
                else:
                    # 训练集类别平衡时随机预测
                    y_pred = np.random.choice([0, 1], size=len(y_test))
                
                # 计算错误率
                error = np.mean(y_pred != y_test)
                errors.append(error)
        
        else:  # 留一法
            cv = LeaveOneOut()
            cv_name = "留一法交叉验证"
            for train_idx, test_idx in cv.split(X):
                X_train, X_test = X[train_idx], X[test_idx]
                y_train, y_test = y[train_idx], y[test_idx]
                
                # 训练集中正例数量
                pos_count = np.sum(y_train)
                neg_count = len(y_train) - pos_count
                
                # 模型预测逻辑
                if pos_count > neg_count:
                    y_pred = np.ones_like(y_test)
                elif pos_count < neg_count:
                    y_pred = np.zeros_like(y_test)
                else:
                    # 训练集类别平衡时随机预测
                    y_pred = np.random.choice([0, 1])
                
                # 计算错误率
                error = np.mean(y_pred != y_test)
                errors.append(error)
        
        # 保存结果
        self.results = {
            'errors': errors,
            'cv_name': cv_name,
            'avg_error': np.mean(errors),
            'std_error': np.std(errors)
        }
        
        # 更新UI显示
        self.update_result_display()
    
    def update_result_display(self):
        """更新结果显示"""
        if self.results is None:
            return
            
        # 更新统计信息
        stats_text = (f"{self.results['cv_name']}结果:\n"
                     f"样本总数: {self.sample_count.value()}\n"
                     f"正例比例: {self.positive_ratio.value():.2f}\n"
                     f"平均错误率: {self.results['avg_error']:.4f} ± {self.results['std_error']:.4f}")
        self.stats_label.setText(stats_text)
        
        # 绘制结果图表
        self.canvas.axes.clear()
        
        if self.results['cv_name'] == "10折交叉验证":
            # 绘制各折错误率条形图
            self.canvas.axes.bar(range(1, 11), self.results['errors'], color='skyblue')
            self.canvas.axes.axhline(y=self.results['avg_error'], color='r', linestyle='--', label='平均错误率')
            self.canvas.axes.set_xlabel('折叠序号')
            self.canvas.axes.set_ylabel('错误率')
            self.canvas.axes.set_title('各折交叉验证错误率')
            self.canvas.axes.set_xticks(range(1, 11))
            self.canvas.axes.legend()
        else:  # 留一法
            # 绘制错误率分布直方图
            self.canvas.axes.hist(self.results['errors'], bins=10, color='lightgreen', alpha=0.7)
            self.canvas.axes.axvline(x=self.results['avg_error'], color='r', linestyle='--', label='平均错误率')
            self.canvas.axes.set_xlabel('错误率')
            self.canvas.axes.set_ylabel('频率')
            self.canvas.axes.set_title('留一法验证错误率分布')
            self.canvas.axes.legend()
        
        self.canvas.fig.tight_layout()
        self.canvas.draw()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = CrossValidationTool()
    window.show()
    sys.exit(app.exec_())    