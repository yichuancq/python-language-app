import numpy as np
import matplotlib.pyplot as plt
from sklearn.metrics import mean_squared_error, accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.datasets import load_boston, load_iris, load_wine, load_diabetes
from sklearn.preprocessing import StandardScaler
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import threading
import time

# 设置中文字体支持
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
plt.rcParams["axes.unicode_minus"] = False  # 解决负号显示问题

class StandardBP:
    def __init__(self, layers, learning_rate=0.1):
        self.layers = layers
        self.learning_rate = learning_rate
        self.weights = []
        self.biases = []
        for i in range(len(layers) - 1):
            self.weights.append(np.random.randn(layers[i], layers[i+1]) * 0.1)
            self.biases.append(np.random.randn(1, layers[i+1]) * 0.1)
    
    def sigmoid(self, x):
        return 1 / (1 + np.exp(-x))
    
    def sigmoid_derivative(self, x):
        return x * (1 - x)
    
    def forward(self, X):
        activations = [X]
        zs = []
        for w, b in zip(self.weights, self.biases):
            z = np.dot(activations[-1], w) + b
            zs.append(z)
            activation = self.sigmoid(z)
            activations.append(activation)
        return activations, zs
    
    def backward(self, X, y, activations, zs):
        deltas = [activations[-1] - y]
        for i in range(len(self.layers) - 2, 0, -1):
            delta = np.dot(deltas[-1], self.weights[i].T) * self.sigmoid_derivative(activations[i])
            deltas.append(delta)
        deltas.reverse()
        
        for i in range(len(self.weights)):
            self.weights[i] -= self.learning_rate * np.dot(activations[i].T, deltas[i])
            self.biases[i] -= self.learning_rate * np.sum(deltas[i], axis=0, keepdims=True)
    
    def train(self, X, y, epochs, callback=None):
        errors = []
        for epoch in range(epochs):
            activations, zs = self.forward(X)
            self.backward(X, y, activations, zs)
            error = mean_squared_error(y, activations[-1])
            errors.append(error)
            
            if callback and epoch % 10 == 0:
                callback(epoch, error)
                
        return errors

class ImprovedBP(StandardBP):
    def __init__(self, layers, learning_rate=0.1, alpha=1.05, beta=0.7):
        super().__init__(layers, learning_rate)
        self.alpha = alpha  # 学习率增加因子
        self.beta = beta    # 学习率减小因子
        self.previous_error = float('inf')
        self.learning_rates = [learning_rate]
    
    def train(self, X, y, epochs, callback=None):
        errors = []
        for epoch in range(epochs):
            activations, zs = self.forward(X)
            current_error = mean_squared_error(y, activations[-1])
            errors.append(current_error)
            
            # 动态调整学习率
            if epoch > 0:
                if current_error < self.previous_error:
                    self.learning_rate *= self.alpha  # 误差减小，增加学习率
                else:
                    self.learning_rate *= self.beta   # 误差增加，减小学习率
                    # 回退权重和偏置
                    for i in range(len(self.weights)):
                        self.weights[i] = self.previous_weights[i]
                        self.biases[i] = self.previous_biases[i]
                    activations, zs = self.forward(X)  # 重新计算
                    
            self.learning_rates.append(self.learning_rate)
            self.previous_error = current_error
            
            # 保存当前权重和偏置，用于回退
            self.previous_weights = [w.copy() for w in self.weights]
            self.previous_biases = [b.copy() for b in self.biases]
            
            if callback and epoch % 10 == 0:
                callback(epoch, current_error, self.learning_rate)
                
        return errors, self.learning_rates

# 数据集加载器
class DataLoader:
    @staticmethod
    def load_boston():
        data = load_boston()
        X = data.data
        y = data.target.reshape(-1, 1)
        scaler_X = StandardScaler()
        scaler_y = StandardScaler()
        X = scaler_X.fit_transform(X)
        y = scaler_y.fit_transform(y)
        return X, y, "回归", [13, 10, 1]
    
    @staticmethod
    def load_iris():
        data = load_iris()
        X = data.data
        y = data.target
        y_onehot = np.zeros((len(y), 3))
        for i in range(len(y)):
            y_onehot[i, y[i]] = 1
        scaler = StandardScaler()
        X = scaler.fit_transform(X)
        return X, y_onehot, "分类", [4, 10, 3]
    
    @staticmethod
    def load_wine():
        data = load_wine()
        X = data.data
        y = data.target
        y_onehot = np.zeros((len(y), 3))
        for i in range(len(y)):
            y_onehot[i, y[i]] = 1
        scaler = StandardScaler()
        X = scaler.fit_transform(X)
        return X, y_onehot, "分类", [13, 10, 3]
    
    @staticmethod
    def load_diabetes():
        data = load_diabetes()
        X = data.data
        y = data.target.reshape(-1, 1)
        scaler_X = StandardScaler()
        scaler_y = StandardScaler()
        X = scaler_X.fit_transform(X)
        y = scaler_y.fit_transform(y)
        return X, y, "回归", [10, 10, 1]
    
    @staticmethod
    def get_available_datasets():
        return {
            "波士顿房价": DataLoader.load_boston,
            "鸢尾花": DataLoader.load_iris,
            "葡萄酒": DataLoader.load_wine,
            "糖尿病": DataLoader.load_diabetes
        }

# 主应用程序
class BPNeuralNetworkApp:
    def __init__(self, root):
        self.root = root
        self.root.title("BP神经网络比较工具")
        self.root.geometry("1200x800")
        self.root.resizable(True, True)
        
        self.is_running = False
        self.standard_errors = []
        self.improved_errors = []
        self.learning_rates = []
        
        self.create_widgets()
        self.setup_layout()
    
    def create_widgets(self):
        # 左侧控制面板
        self.control_frame = ttk.LabelFrame(self.root, text="参数设置")
        
        # 数据集选择
        ttk.Label(self.control_frame, text="选择数据集:").grid(row=0, column=0, sticky="w", padx=10, pady=5)
        self.dataset_var = tk.StringVar(value="波士顿房价")
        self.dataset_combo = ttk.Combobox(
            self.control_frame, 
            textvariable=self.dataset_var,
            values=list(DataLoader.get_available_datasets().keys()),
            state="readonly",
            width=20
        )
        self.dataset_combo.grid(row=0, column=1, sticky="w", padx=10, pady=5)
        
        # 学习率设置
        ttk.Label(self.control_frame, text="初始学习率:").grid(row=1, column=0, sticky="w", padx=10, pady=5)
        self.lr_var = tk.DoubleVar(value=0.1)
        ttk.Scale(
            self.control_frame,
            variable=self.lr_var,
            from_=0.001,
            to=0.5,
            orient="horizontal",
            length=200
        ).grid(row=1, column=1, sticky="w", padx=10, pady=5)
        self.lr_value_label = ttk.Label(self.control_frame, text=f"{self.lr_var.get():.3f}")
        self.lr_value_label.grid(row=1, column=2, sticky="w", padx=5, pady=5)
        self.lr_var.trace_add("write", lambda *args: self.lr_value_label.config(text=f"{self.lr_var.get():.3f}"))
        
        # 动态学习率参数
        ttk.Label(self.control_frame, text="学习率增加因子:").grid(row=2, column=0, sticky="w", padx=10, pady=5)
        self.alpha_var = tk.DoubleVar(value=1.05)
        ttk.Entry(self.control_frame, textvariable=self.alpha_var, width=10).grid(row=2, column=1, sticky="w", padx=10, pady=5)
        
        ttk.Label(self.control_frame, text="学习率减小因子:").grid(row=3, column=0, sticky="w", padx=10, pady=5)
        self.beta_var = tk.DoubleVar(value=0.7)
        ttk.Entry(self.control_frame, textvariable=self.beta_var, width=10).grid(row=3, column=1, sticky="w", padx=10, pady=5)
        
        # 训练轮数
        ttk.Label(self.control_frame, text="训练轮数:").grid(row=4, column=0, sticky="w", padx=10, pady=5)
        self.epochs_var = tk.IntVar(value=1000)
        ttk.Scale(
            self.control_frame,
            variable=self.epochs_var,
            from_=100,
            to=5000,
            orient="horizontal",
            length=200
        ).grid(row=4, column=1, sticky="w", padx=10, pady=5)
        self.epochs_value_label = ttk.Label(self.control_frame, text=f"{self.epochs_var.get()}")
        self.epochs_value_label.grid(row=4, column=2, sticky="w", padx=5, pady=5)
        self.epochs_var.trace_add("write", lambda *args: self.epochs_value_label.config(text=f"{self.epochs_var.get()}"))
        
        # 网络结构
        ttk.Label(self.control_frame, text="网络结构:").grid(row=5, column=0, sticky="w", padx=10, pady=5)
        self.layers_var = tk.StringVar(value="")
        ttk.Entry(self.control_frame, textvariable=self.layers_var, width=20).grid(row=5, column=1, sticky="w", padx=10, pady=5)
        ttk.Button(
            self.control_frame,
            text="自动设置",
            command=self.auto_set_layers
        ).grid(row=5, column=2, sticky="w", padx=5, pady=5)
        
        # 运行按钮
        self.run_button = ttk.Button(
            self.control_frame,
            text="开始训练",
            command=self.run_training
        )
        self.run_button.grid(row=6, column=0, columnspan=3, pady=20)
        
        # 状态标签
        self.status_var = tk.StringVar(value="就绪")
        ttk.Label(self.control_frame, textvariable=self.status_var).grid(row=7, column=0, columnspan=3, pady=10)
        
        # 结果文本框
        self.result_text = scrolledtext.ScrolledText(self.control_frame, width=40, height=15)
        self.result_text.grid(row=8, column=0, columnspan=3, padx=10, pady=10)
        
        # 右侧图表区域
        self.chart_frame = ttk.LabelFrame(self.root, text="训练结果可视化")
        
        # 创建图表
        self.fig = Figure(figsize=(8, 6), dpi=100)
        self.ax1 = self.fig.add_subplot(211)
        self.ax2 = self.fig.add_subplot(212)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.chart_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def setup_layout(self):
        self.control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
        self.chart_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def auto_set_layers(self):
        dataset_name = self.dataset_var.get()
        dataset_loader = DataLoader.get_available_datasets()[dataset_name]
        _, _, _, default_layers = dataset_loader()
        self.layers_var.set(",".join(map(str, default_layers)))
    
    def update_status(self, text):
        self.status_var.set(text)
        self.root.update_idletasks()
    
    def update_result_text(self, text):
        self.result_text.insert(tk.END, text + "\n")
        self.result_text.see(tk.END)
        self.root.update_idletasks()
    
    def update_charts(self):
        self.ax1.clear()
        self.ax2.clear()
        
        if self.standard_errors and self.improved_errors:
            self.ax1.plot(self.standard_errors, label='标准BP')
            self.ax1.plot(self.improved_errors, label='改进BP')
            self.ax1.set_xlabel('Epoch')
            self.ax1.set_ylabel('MSE')
            self.ax1.set_title('收敛比较')
            self.ax1.legend()
            self.ax1.grid(True)
            
            if self.learning_rates:
                self.ax2.plot(self.learning_rates)
                self.ax2.set_xlabel('Epoch')
                self.ax2.set_ylabel('学习率')
                self.ax2.set_title('动态学习率')
                self.ax2.grid(True)
        
        self.fig.tight_layout()
        self.canvas.draw()
    
    def run_training(self):
        if self.is_running:
            self.is_running = False
            self.run_button.config(text="开始训练")
            self.update_status("已停止")
            return
        
        self.is_running = True
        self.run_button.config(text="停止训练")
        self.update_status("正在训练...")
        self.result_text.delete(1.0, tk.END)
        
        # 清空之前的结果
        self.standard_errors = []
        self.improved_errors = []
        self.learning_rates = []
        
        # 获取参数
        dataset_name = self.dataset_var.get()
        learning_rate = self.lr_var.get()
        alpha = self.alpha_var.get()
        beta = self.beta_var.get()
        epochs = self.epochs_var.get()
        
        # 获取网络结构
        try:
            layers_str = self.layers_var.get()
            if not layers_str:
                self.auto_set_layers()
                layers_str = self.layers_var.get()
            layers = [int(x.strip()) for x in layers_str.split(',')]
        except:
            messagebox.showerror("错误", "请输入有效的网络结构，例如: 13,10,1")
            self.is_running = False
            self.run_button.config(text="开始训练")
            self.update_status("就绪")
            return
        
        # 加载数据集
        dataset_loader = DataLoader.get_available_datasets()[dataset_name]
        X, y, task_type, _ = dataset_loader()
        is_classification = task_type == "分类"
        
        self.update_result_text(f"数据集: {dataset_name} ({task_type}任务)")
        self.update_result_text(f"网络结构: {layers}")
        self.update_result_text(f"初始学习率: {learning_rate}")
        self.update_result_text(f"学习率调整参数: α={alpha}, β={beta}")
        self.update_result_text(f"训练轮数: {epochs}")
        self.update_result_text("-" * 40)
        
        # 分割数据集
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # 在单独的线程中运行训练，避免GUI冻结
        threading.Thread(target=self.train_models, args=(
            X_train, y_train, X_test, y_test, 
            layers, learning_rate, alpha, beta, 
            epochs, is_classification
        )).start()
    
    def train_models(self, X_train, y_train, X_test, y_test, layers, learning_rate, alpha, beta, epochs, is_classification):
        try:
            # 训练标准BP
            self.update_result_text("开始训练标准BP神经网络...")
            standard_bp = StandardBP(layers, learning_rate)
            
            def standard_callback(epoch, error):
                if not self.is_running:
                    return
                self.standard_errors.append(error)
                if epoch % 100 == 0:
                    self.update_result_text(f"Epoch {epoch}, MSE: {error:.6f}")
                    self.update_charts()
            
            start_time = time.time()
            standard_bp.train(X_train, y_train, epochs, standard_callback)
            standard_time = time.time() - start_time
            
            # 训练改进BP
            self.update_result_text("\n开始训练改进BP神经网络...")
            improved_bp = ImprovedBP(layers, learning_rate, alpha, beta)
            
            def improved_callback(epoch, error, lr):
                if not self.is_running:
                    return
                self.improved_errors.append(error)
                self.learning_rates.append(lr)
                if epoch % 100 == 0:
                    self.update_result_text(f"Epoch {epoch}, MSE: {error:.6f}, 学习率: {lr:.6f}")
                    self.update_charts()
            
            start_time = time.time()
            improved_bp.train(X_train, y_train, epochs, improved_callback)
            improved_time = time.time() - start_time
            
            # 评估模型
            self.update_result_text("\n===== 评估结果 =====")
            
            if is_classification:
                # 分类问题评估
                standard_preds = standard_bp.forward(X_test)[0][-1]
                standard_preds = np.argmax(standard_preds, axis=1)
                y_test_classes = np.argmax(y_test, axis=1)
                
                improved_preds = improved_bp.forward(X_test)[0][-1]
                improved_preds = np.argmax(improved_preds, axis=1)
                
                standard_accuracy = accuracy_score(y_test_classes, standard_preds)
                improved_accuracy = accuracy_score(y_test_classes, improved_preds)
                
                self.update_result_text(f"标准BP - 训练时间: {standard_time:.2f}s, 测试准确率: {standard_accuracy:.4f}")
                self.update_result_text(f"改进BP - 训练时间: {improved_time:.2f}s, 测试准确率: {improved_accuracy:.4f}")
                self.update_result_text(f"准确率提升: {100 * (improved_accuracy - standard_accuracy)/standard_accuracy:.2f}%")
                self.update_result_text(f"训练时间减少: {100 * (1 - improved_time/standard_time):.2f}%")
            else:
                # 回归问题评估
                standard_test_mse = mean_squared_error(y_test, standard_bp.forward(X_test)[0][-1])
                improved_test_mse = mean_squared_error(y_test, improved_bp.forward(X_test)[0][-1])
                
                self.update_result_text(f"标准BP - 训练时间: {standard_time:.2f}s, 测试MSE: {standard_test_mse:.6f}")
                self.update_result_text(f"改进BP - 训练时间: {improved_time:.2f}s, 测试MSE: {improved_test_mse:.6f}")
                self.update_result_text(f"测试MSE降低: {100 * (1 - improved_test_mse/standard_test_mse):.2f}%")
                self.update_result_text(f"训练时间减少: {100 * (1 - improved_time/standard_time):.2f}%")
            
            # 更新最终图表
            self.update_charts()
            
        except Exception as e:
            self.update_result_text(f"训练过程中出错: {str(e)}")
        finally:
            self.is_running = False
            self.root.after(0, lambda: self.run_button.config(text="开始训练"))
            self.root.after(0, lambda: self.update_status("训练完成"))

if __name__ == "__main__":
    root = tk.Tk()
    app = BPNeuralNetworkApp(root)
    root.mainloop()    