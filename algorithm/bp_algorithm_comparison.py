import numpy as np
import matplotlib.pyplot as plt
from sklearn.metrics import mean_squared_error
from sklearn.model_selection import train_test_split
import time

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
    
    def train(self, X, y, epochs):
        errors = []
        for epoch in range(epochs):
            activations, zs = self.forward(X)
            self.backward(X, y, activations, zs)
            error = mean_squared_error(y, activations[-1])
            errors.append(error)
            if epoch % 100 == 0:
                print(f"Epoch {epoch}, MSE: {error:.6f}")
        return errors

class ImprovedBP(StandardBP):
    def __init__(self, layers, learning_rate=0.1, alpha=1.05, beta=0.7):
        super().__init__(layers, learning_rate)
        self.alpha = alpha  # 学习率增加因子
        self.beta = beta    # 学习率减小因子
        self.previous_error = float('inf')
        self.learning_rates = [learning_rate]
    
    def train(self, X, y, epochs):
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
            
            # 反向传播
            self.backward(X, y, activations, zs)
            
            if epoch % 100 == 0:
                print(f"Epoch {epoch}, MSE: {current_error:.6f}, Learning Rate: {self.learning_rate:.6f}")
        return errors, self.learning_rates

# 生成模拟数据集1: 非线性回归问题
def generate_dataset1(n_samples=500):
    X = np.random.uniform(-5, 5, (n_samples, 2))
    y = np.sin(X[:, 0]) + 0.5 * np.cos(X[:, 1]) + 0.1 * X[:, 0] * X[:, 1]
    y = y.reshape(-1, 1)
    return X, y

# 生成模拟数据集2: 分类问题
def generate_dataset2(n_samples=500):
    X = np.random.randn(n_samples, 2)
    y = np.zeros((n_samples, 1))
    y[(X[:, 0]**2 + X[:, 1]**2) > 2] = 1
    return X, y

# 可视化结果
def plot_results(standard_errors, improved_errors, improved_lrs, title):
    plt.figure(figsize=(15, 5))
    
    plt.subplot(1, 2, 1)
    plt.plot(standard_errors, label='Standard BP')
    plt.plot(improved_errors, label='Improved BP')
    plt.xlabel('Epoch')
    plt.ylabel('MSE')
    plt.title(f'Convergence Comparison - {title}')
    plt.legend()
    plt.grid(True)
    
    plt.subplot(1, 2, 2)
    plt.plot(improved_lrs)
    plt.xlabel('Epoch')
    plt.ylabel('Learning Rate')
    plt.title(f'Dynamic Learning Rate - {title}')
    plt.grid(True)
    
    plt.tight_layout()
    plt.show()

# 主实验函数
def run_experiment(dataset_generator, dataset_name, layers):
    print(f"\n===== Experiment on {dataset_name} =====")
    X, y = dataset_generator()
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # 标准BP
    print("\nTraining Standard BP...")
    standard_bp = StandardBP(layers, learning_rate=0.1)
    start_time = time.time()
    standard_errors = standard_bp.train(X_train, y_train, epochs=1000)
    standard_time = time.time() - start_time
    standard_test_mse = mean_squared_error(y_test, standard_bp.forward(X_test)[0][-1])
    
    # 改进BP
    print("\nTraining Improved BP...")
    improved_bp = ImprovedBP(layers, learning_rate=0.1)
    start_time = time.time()
    improved_errors, learning_rates = improved_bp.train(X_train, y_train, epochs=1000)
    improved_time = time.time() - start_time
    improved_test_mse = mean_squared_error(y_test, improved_bp.forward(X_test)[0][-1])
    
    # 结果汇总
    print("\n===== Results =====")
    print(f"Standard BP - Training Time: {standard_time:.2f}s, Test MSE: {standard_test_mse:.6f}")
    print(f"Improved BP - Training Time: {improved_time:.2f}s, Test MSE: {improved_test_mse:.6f}")
    print(f"Improvement in Test MSE: {100 * (1 - improved_test_mse/standard_test_mse):.2f}%")
    print(f"Improvement in Training Time: {100 * (1 - improved_time/standard_time):.2f}%")
    
    # 可视化
    plot_results(standard_errors, improved_errors, learning_rates, dataset_name)

# 运行实验
if __name__ == "__main__":
    # 实验1: 非线性回归问题
    run_experiment(generate_dataset1, "Nonlinear Regression", layers=[2, 10, 1])
    
    # 实验2: 分类问题
    run_experiment(generate_dataset2, "Classification", layers=[2, 10, 1])    