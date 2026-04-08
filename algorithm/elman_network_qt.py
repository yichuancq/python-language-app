import sys
import numpy as np
import matplotlib
matplotlib.use('Qt5Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QPushButton, QSlider, QSpinBox, 
                            QDoubleSpinBox, QComboBox, QGroupBox, QTabWidget, 
                            QProgressBar, QTextEdit, QMessageBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont

# 设置matplotlib中文字体
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
plt.rcParams["axes.unicode_minus"] = False  # 解决负号显示问题

class ElmanNetwork:
    def __init__(self, input_size, hidden_size, output_size, activation='tanh'):
        """
        初始化Elman网络
        input_size: 输入层大小
        hidden_size: 隐藏层大小
        output_size: 输出层大小
        activation: 隐藏层激活函数类型
        """
        self.input_size = input_size
        self.hidden_size = hidden_size
        self.output_size = output_size
        
        # 初始化权重
        self.W_xh = np.random.normal(0, 0.1, (hidden_size, input_size))
        self.W_hh = np.random.normal(0, 0.1, (hidden_size, hidden_size))
        self.W_hy = np.random.normal(0, 0.1, (output_size, hidden_size))
        
        # 初始化偏置
        self.b_h = np.zeros((hidden_size, 1))
        self.b_y = np.zeros((output_size, 1))
        
        # 设置激活函数
        if activation == 'tanh':
            self.activation = np.tanh
            self.activation_deriv = lambda x: 1 - x**2
        elif activation == 'sigmoid':
            self.activation = lambda x: 1 / (1 + np.exp(-x))
            self.activation_deriv = lambda x: x * (1 - x)
        else:
            raise ValueError("不支持的激活函数类型")
    
    def forward(self, X):
        """
        前向传播计算
        X: 输入序列，形状为(序列长度, 输入维度)
        """
        seq_length = X.shape[0]
        
        # 初始化隐藏状态和输出
        h = np.zeros((seq_length + 1, self.hidden_size, 1))  # 包含h_{-1}
        y = np.zeros((seq_length, self.output_size, 1))
        
        # 存储中间计算结果用于反向传播
        self.X = X
        self.h = h
        self.y = y
        
        # 前向传播
        for t in range(seq_length):
            # 隐藏层状态计算
            h_input = np.dot(self.W_xh, X[t].reshape(-1, 1)) + np.dot(self.W_hh, h[t-1]) + self.b_h
            h[t] = self.activation(h_input)
            
            # 输出层计算
            y[t] = np.dot(self.W_hy, h[t]) + self.b_y
        
        return y
    
    def backward(self, dE_dy):
        """
        反向传播计算梯度 (BPTT)
        dE_dy: 损失函数对输出的梯度，形状为(序列长度, 输出维度)
        """
        seq_length = self.X.shape[0]
        
        # 初始化梯度
        dW_xh = np.zeros_like(self.W_xh)
        dW_hh = np.zeros_like(self.W_hh)
        dW_hy = np.zeros_like(self.W_hy)
        db_h = np.zeros_like(self.b_h)
        db_y = np.zeros_like(self.b_y)
        
        # 初始化下一时刻隐藏层的梯度
        dh_next = np.zeros_like(self.h[0])
        
        # 反向传播 (时间从后向前)
        for t in reversed(range(seq_length)):
            # 输出层梯度
            dy = dE_dy[t].reshape(-1, 1)
            dW_hy += np.dot(dy, self.h[t].T)
            db_y += dy
            
            # 隐藏层梯度
            dh = np.dot(self.W_hy.T, dy) + dh_next
            dh_raw = dh * self.activation_deriv(self.h[t])  # 应用激活函数导数
            
            # 更新梯度
            dW_xh += np.dot(dh_raw, self.X[t].reshape(1, -1))
            dW_hh += np.dot(dh_raw, self.h[t-1].T)
            db_h += dh_raw
            
            # 传递到上一时刻的隐藏层梯度
            dh_next = np.dot(self.W_hh.T, dh_raw)
        
        return dW_xh, dW_hh, dW_hy, db_h, db_y
    
    def train_step(self, X, y_true, learning_rate):
        """执行一次训练步骤并返回损失"""
        # 前向传播
        y_pred = self.forward(X)
        
        # 计算损失 (均方误差)
        error = y_true - y_pred.reshape(y_true.shape)
        loss = np.mean(error**2)
        
        # 计算损失函数对输出的梯度
        dE_dy = -2 * error / y_pred.size
        
        # 反向传播
        dW_xh, dW_hh, dW_hy, db_h, db_y = self.backward(dE_dy)
        
        # 更新权重和偏置
        self.W_xh -= learning_rate * dW_xh
        self.W_hh -= learning_rate * dW_hh
        self.W_hy -= learning_rate * dW_hy
        self.b_h -= learning_rate * db_h
        self.b_y -= learning_rate * db_y
        
        return loss

# 生成数据
def generate_sine_data(seq_length, num_samples, noise=0.0):
    """生成正弦波序列数据"""
    X = []
    y = []
    
    for _ in range(num_samples):
        start = np.random.uniform(0, 2*np.pi)
        end = start + seq_length * 0.1
        t = np.linspace(start, end, seq_length+1)
        
        # 输入序列是前seq_length个点
        x_seq = np.sin(t[:-1]) + np.random.normal(0, noise, seq_length)
        # 目标是下一个点
        y_seq = np.sin(t[1:])
        
        X.append(x_seq.reshape(-1, 1))
        y.append(y_seq.reshape(-1, 1))
    
    return np.array(X), np.array(y)

# 训练线程
class TrainingThread(QThread):
    update_progress = pyqtSignal(int)
    update_loss = pyqtSignal(float)
    training_complete = pyqtSignal()
    update_prediction = pyqtSignal(np.ndarray, np.ndarray)
    
    def __init__(self, elman, X, y, learning_rate, epochs, test_X, test_y):
        super().__init__()
        self.elman = elman
        self.X = X
        self.y = y
        self.learning_rate = learning_rate
        self.epochs = epochs
        self.test_X = test_X
        self.test_y = test_y
        self.is_running = True
    
    def run(self):
        losses = []
        for epoch in range(self.epochs):
            if not self.is_running:
                break
                
            epoch_loss = 0
            for i in range(len(self.X)):
                loss = self.elman.train_step(self.X[i], self.y[i], self.learning_rate)
                epoch_loss += loss
            
            avg_loss = epoch_loss / len(self.X)
            losses.append(avg_loss)
            
            # 每10个epoch更新一次UI
            if epoch % 10 == 0:
                progress = int(100 * (epoch + 1) / self.epochs)
                self.update_progress.emit(progress)
                self.update_loss.emit(avg_loss)
                
                # 每50个epoch更新一次预测结果
                if epoch % 50 == 0:
                    y_pred = self.elman.forward(self.test_X[0])
                    self.update_prediction.emit(self.test_y[0].flatten(), y_pred.flatten())
            
            self.msleep(10)  # 给UI线程一些时间
            
        self.training_complete.emit()
    
    def stop(self):
        self.is_running = False
        self.wait()

# 自定义Matplotlib画布
class MplCanvas(FigureCanvas):
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        super(MplCanvas, self).__init__(self.fig)
        self.fig.tight_layout()

# 主窗口
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Elman神经网络可视化")
        self.setGeometry(100, 100, 1200, 800)
        
        # 创建中心部件和布局
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QHBoxLayout(self.central_widget)
        
        # 左侧控制面板
        self.control_panel = QWidget()
        self.control_layout = QVBoxLayout(self.control_panel)
        self.control_panel.setMaximumWidth(350)
        
        # 网络参数设置
        self.param_group = QGroupBox("网络参数")
        self.param_layout = QVBoxLayout(self.param_group)
        
        # 输入层大小
        self.input_size_layout = QHBoxLayout()
        self.input_size_label = QLabel("输入层大小:")
        self.input_size_spin = QSpinBox()
        self.input_size_spin.setRange(1, 100)
        self.input_size_spin.setValue(1)
        self.input_size_layout.addWidget(self.input_size_label)
        self.input_size_layout.addWidget(self.input_size_spin)
        self.param_layout.addLayout(self.input_size_layout)
        
        # 隐藏层大小
        self.hidden_size_layout = QHBoxLayout()
        self.hidden_size_label = QLabel("隐藏层大小:")
        self.hidden_size_spin = QSpinBox()
        self.hidden_size_spin.setRange(1, 100)
        self.hidden_size_spin.setValue(10)
        self.hidden_size_layout.addWidget(self.hidden_size_label)
        self.hidden_size_layout.addWidget(self.hidden_size_spin)
        self.param_layout.addLayout(self.hidden_size_layout)
        
        # 输出层大小
        self.output_size_layout = QHBoxLayout()
        self.output_size_label = QLabel("输出层大小:")
        self.output_size_spin = QSpinBox()
        self.output_size_spin.setRange(1, 100)
        self.output_size_spin.setValue(1)
        self.output_size_layout.addWidget(self.output_size_label)
        self.output_size_layout.addWidget(self.output_size_spin)
        self.param_layout.addLayout(self.output_size_layout)
        
        # 激活函数
        self.activation_layout = QHBoxLayout()
        self.activation_label = QLabel("激活函数:")
        self.activation_combo = QComboBox()
        self.activation_combo.addItems(["tanh", "sigmoid"])
        self.activation_layout.addWidget(self.activation_label)
        self.activation_layout.addWidget(self.activation_combo)
        self.param_layout.addLayout(self.activation_layout)
        
        # 学习率
        self.lr_layout = QHBoxLayout()
        self.lr_label = QLabel("学习率:")
        self.lr_spin = QDoubleSpinBox()
        self.lr_spin.setRange(0.001, 1.0)
        self.lr_spin.setSingleStep(0.001)
        self.lr_spin.setValue(0.01)
        self.lr_layout.addWidget(self.lr_label)
        self.lr_layout.addWidget(self.lr_spin)
        self.param_layout.addLayout(self.lr_layout)
        
        # 训练轮数
        self.epochs_layout = QHBoxLayout()
        self.epochs_label = QLabel("训练轮数:")
        self.epochs_spin = QSpinBox()
        self.epochs_spin.setRange(10, 10000)
        self.epochs_spin.setValue(500)
        self.epochs_layout.addWidget(self.epochs_label)
        self.epochs_layout.addWidget(self.epochs_spin)
        self.param_layout.addLayout(self.epochs_layout)
        
        # 序列长度
        self.seq_length_layout = QHBoxLayout()
        self.seq_length_label = QLabel("序列长度:")
        self.seq_length_spin = QSpinBox()
        self.seq_length_spin.setRange(5, 100)
        self.seq_length_spin.setValue(20)
        self.seq_length_layout.addWidget(self.seq_length_label)
        self.seq_length_layout.addWidget(self.seq_length_spin)
        self.param_layout.addLayout(self.seq_length_layout)
        
        # 样本数量
        self.num_samples_layout = QHBoxLayout()
        self.num_samples_label = QLabel("样本数量:")
        self.num_samples_spin = QSpinBox()
        self.num_samples_spin.setRange(10, 1000)
        self.num_samples_spin.setValue(100)
        self.num_samples_layout.addWidget(self.num_samples_label)
        self.num_samples_layout.addWidget(self.num_samples_spin)
        self.param_layout.addLayout(self.num_samples_layout)
        
        # 噪声水平
        self.noise_layout = QHBoxLayout()
        self.noise_label = QLabel("噪声水平:")
        self.noise_spin = QDoubleSpinBox()
        self.noise_spin.setRange(0.0, 1.0)
        self.noise_spin.setSingleStep(0.01)
        self.noise_spin.setValue(0.0)
        self.noise_layout.addWidget(self.noise_label)
        self.noise_layout.addWidget(self.noise_spin)
        self.param_layout.addLayout(self.noise_layout)
        
        self.control_layout.addWidget(self.param_group)
        
        # 训练控制
        self.train_group = QGroupBox("训练控制")
        self.train_layout = QVBoxLayout(self.train_group)
        
        # 训练按钮
        self.train_button = QPushButton("开始训练")
        self.train_button.clicked.connect(self.toggle_training)
        self.train_layout.addWidget(self.train_button)
        
        # 重置按钮
        self.reset_button = QPushButton("重置网络")
        self.reset_button.clicked.connect(self.reset_network)
        self.train_layout.addWidget(self.reset_button)
        
        # 进度条
        self.progress_layout = QHBoxLayout()
        self.progress_label = QLabel("训练进度:")
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_layout.addWidget(self.progress_label)
        self.progress_layout.addWidget(self.progress_bar)
        self.train_layout.addLayout(self.progress_layout)
        
        # 当前损失
        self.loss_layout = QHBoxLayout()
        self.loss_label = QLabel("当前损失:")
        self.loss_value = QLabel("0.0")
        self.loss_value.setAlignment(Qt.AlignRight)
        self.loss_layout.addWidget(self.loss_label)
        self.loss_layout.addWidget(self.loss_value)
        self.train_layout.addLayout(self.loss_layout)
        
        self.control_layout.addWidget(self.train_group)
        
        # 日志区域
        self.log_group = QGroupBox("训练日志")
        self.log_layout = QVBoxLayout(self.log_group)
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_layout.addWidget(self.log_text)
        self.control_layout.addWidget(self.log_group)
        
        self.control_layout.addStretch()
        
        # 右侧显示区域
        self.display_panel = QTabWidget()
        
        # 损失曲线
        self.loss_canvas = MplCanvas(self, width=5, height=4, dpi=100)
        self.display_panel.addTab(self.loss_canvas, "损失曲线")
        
        # 预测结果
        self.prediction_canvas = MplCanvas(self, width=5, height=4, dpi=100)
        self.display_panel.addTab(self.prediction_canvas, "预测结果")
        
        # 权重可视化
        self.weights_canvas = MplCanvas(self, width=5, height=4, dpi=100)
        self.display_panel.addTab(self.weights_canvas, "权重分布")
        
        # 添加到主布局
        self.main_layout.addWidget(self.control_panel)
        self.main_layout.addWidget(self.display_panel, 1)
        
        # 初始化网络和数据
        self.is_training = False
        self.elman = None
        self.training_thread = None
        self.X = None
        self.y = None
        self.test_X = None
        self.test_y = None
        self.losses = []
        
        # 初始化图表
        self.init_charts()
        
        # 记录日志
        self.log("欢迎使用Elman神经网络可视化工具")
        self.log("请设置网络参数，然后点击'开始训练'按钮")
    
    def init_charts(self):
        # 初始化损失曲线
        self.loss_canvas.axes.clear()
        self.loss_canvas.axes.set_title('训练损失')
        self.loss_canvas.axes.set_xlabel('Epoch')
        self.loss_canvas.axes.set_ylabel('损失')
        self.loss_canvas.axes.grid(True)
        self.loss_canvas.draw()
        
        # 初始化预测结果
        self.prediction_canvas.axes.clear()
        self.prediction_canvas.axes.set_title('正弦波预测')
        self.prediction_canvas.axes.set_xlabel('时间步')
        self.prediction_canvas.axes.set_ylabel('值')
        self.prediction_canvas.axes.grid(True)
        self.prediction_canvas.draw()
        
        # 初始化权重可视化
        self.weights_canvas.axes.clear()
        self.weights_canvas.axes.set_title('权重分布')
        self.weights_canvas.draw()
    
    def log(self, message):
        self.log_text.append(message)
        self.log_text.verticalScrollBar().setValue(self.log_text.verticalScrollBar().maximum())
    
    def reset_network(self):
        self.log("重置网络...")
        self.init_charts()
        self.losses = []
        self.progress_bar.setValue(0)
        self.loss_value.setText("0.0")
        
        # 获取参数
        input_size = self.input_size_spin.value()
        hidden_size = self.hidden_size_spin.value()
        output_size = self.output_size_spin.value()
        activation = self.activation_combo.currentText()
        
        # 创建网络
        self.elman = ElmanNetwork(input_size, hidden_size, output_size, activation)
        self.log(f"创建新的Elman网络: 输入层={input_size}, 隐藏层={hidden_size}, 输出层={output_size}, 激活函数={activation}")
        
        # 生成数据
        seq_length = self.seq_length_spin.value()
        num_samples = self.num_samples_spin.value()
        noise = self.noise_spin.value()
        
        self.X, self.y = generate_sine_data(seq_length, num_samples, noise)
        self.test_X, self.test_y = generate_sine_data(seq_length, 1, noise)
        
        self.log(f"生成数据: 序列长度={seq_length}, 样本数量={num_samples}, 噪声水平={noise}")
        
        # 更新权重可视化
        self.update_weights_visualization()
    
    def update_loss_chart(self):
        self.loss_canvas.axes.clear()
        self.loss_canvas.axes.plot(self.losses)
        self.loss_canvas.axes.set_title('训练损失')
        self.loss_canvas.axes.set_xlabel('Epoch')
        self.loss_canvas.axes.set_ylabel('损失')
        self.loss_canvas.axes.grid(True)
        self.loss_canvas.draw()
    
    def update_prediction_chart(self, y_true, y_pred):
        self.prediction_canvas.axes.clear()
        self.prediction_canvas.axes.plot(y_true, 'b-', label='真实值')
        self.prediction_canvas.axes.plot(y_pred, 'r--', label='预测值')
        self.prediction_canvas.axes.set_title('正弦波预测')
        self.prediction_canvas.axes.set_xlabel('时间步')
        self.prediction_canvas.axes.set_ylabel('值')
        self.prediction_canvas.axes.legend()
        self.prediction_canvas.axes.grid(True)
        self.prediction_canvas.draw()
    
    def update_weights_visualization(self):
        if self.elman is None:
            return
            
        self.weights_canvas.axes.clear()
        
        # 绘制权重直方图
        ax = self.weights_canvas.axes
        ax.hist(self.elman.W_xh.flatten(), bins=20, alpha=0.5, label='W_xh')
        ax.hist(self.elman.W_hh.flatten(), bins=20, alpha=0.5, label='W_hh')
        ax.hist(self.elman.W_hy.flatten(), bins=20, alpha=0.5, label='W_hy')
        
        ax.set_title('权重分布')
        ax.set_xlabel('权重值')
        ax.set_ylabel('频率')
        ax.legend()
        ax.grid(True)
        
        self.weights_canvas.draw()
    
    def toggle_training(self):
        if self.is_training:
            self.stop_training()
        else:
            self.start_training()
    
    def start_training(self):
        if self.elman is None:
            self.reset_network()
        
        self.is_training = True
        self.train_button.setText("停止训练")
        self.reset_button.setEnabled(False)
        
        # 获取参数
        learning_rate = self.lr_spin.value()
        epochs = self.epochs_spin.value()
        
        self.log(f"开始训练: 学习率={learning_rate}, 训练轮数={epochs}")
        
        # 创建训练线程
        self.training_thread = TrainingThread(
            self.elman, self.X, self.y, learning_rate, epochs, self.test_X, self.test_y
        )
        
        # 连接信号
        self.training_thread.update_progress.connect(self.progress_bar.setValue)
        self.training_thread.update_loss.connect(self.update_loss)
        self.training_thread.training_complete.connect(self.training_complete)
        self.training_thread.update_prediction.connect(self.update_prediction)
        
        # 开始训练
        self.training_thread.start()
    
    def stop_training(self):
        self.is_training = False
        self.train_button.setText("开始训练")
        self.reset_button.setEnabled(True)
        
        if self.training_thread is not None:
            self.training_thread.stop()
            self.log("训练已停止")
    
    def update_loss(self, loss):
        self.losses.append(loss)
        self.loss_value.setText(f"{loss:.6f}")
        if len(self.losses) % 50 == 0:
            self.update_loss_chart()
    
    def update_prediction(self, y_true, y_pred):
        self.update_prediction_chart(y_true, y_pred)
    
    def training_complete(self):
        self.is_training = False
        self.train_button.setText("开始训练")
        self.reset_button.setEnabled(True)
        
        self.log(f"训练完成! 最终损失: {self.losses[-1]:.6f}")
        
        # 更新权重可视化
        self.update_weights_visualization()
        
        # 显示最终预测结果
        y_pred = self.elman.forward(self.test_X[0])
        self.update_prediction_chart(self.test_y[0].flatten(), y_pred.flatten())
        
        # 显示完成消息
        QMessageBox.information(self, "训练完成", f"训练已完成！最终损失: {self.losses[-1]:.6f}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())    