import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import pandas as pd
import matplotlib.lines as mlines

class SOM:
    def __init__(self, x_size, y_size, input_len, learning_rate=0.5, decay_rate=0.99, sigma=None):
        """
        初始化SOM网络
        x_size, y_size: 输出网格的大小
        input_len: 输入数据的维度
        learning_rate: 初始学习率
        decay_rate: 学习率和邻域半径的衰减率
        sigma: 初始邻域半径，默认取网格尺寸的一半
        """
        self.x_size = x_size
        self.y_size = y_size
        self.input_len = input_len
        self.learning_rate = learning_rate
        self.decay_rate = decay_rate
        self.sigma = sigma if sigma else max(x_size, y_size) / 2.0
        
        # 初始化权重为随机值
        self.weights = np.random.rand(x_size, y_size, input_len)
        
    def _find_bmu(self, x):
        """找到最佳匹配单元(Best Matching Unit)"""
        distances = np.sum((self.weights - x) ** 2, axis=2)
        return np.unravel_index(np.argmin(distances), distances.shape)
    
    def _neighborhood_function(self, bmu_pos, current_iteration, max_iterations):
        """计算邻域函数，确定更新范围"""
        # 随时间衰减的邻域半径
        current_sigma = self.sigma * (self.decay_rate ** current_iteration)
        
        # 创建网格坐标
        x, y = np.meshgrid(np.arange(self.x_size), np.arange(self.y_size))
        grid_positions = np.dstack((x, y)).transpose(1, 0, 2)
        
        # 计算每个神经元到BMU的距离
        distances = np.sum((grid_positions - np.array(bmu_pos)) ** 2, axis=2)
        
        # 计算邻域函数值
        return np.exp(-distances / (2 * current_sigma ** 2))
    
    def train(self, data, max_iterations):
        """训练SOM网络"""
        for iteration in range(max_iterations):
            # 随机选择一个样本
            sample_idx = np.random.randint(0, len(data))
            sample = data[sample_idx]
            
            # 找到最佳匹配单元
            bmu_pos = self._find_bmu(sample)
            
            # 计算邻域函数
            neighborhood = self._neighborhood_function(bmu_pos, iteration, max_iterations)
            
            # 随时间衰减学习率
            current_learning_rate = self.learning_rate * (self.decay_rate ** iteration)
            
            # 更新权重
            self.weights += current_learning_rate * neighborhood[:, :, np.newaxis] * (sample - self.weights)
    
    def get_quantization_error(self, data):
        """计算量化误差"""
        errors = []
        for sample in data:
            bmu_pos = self._find_bmu(sample)
            bmu = self.weights[bmu_pos]
            errors.append(np.sum((sample - bmu) ** 2))
        return np.mean(errors)
    
    def classify(self, data):
        """对数据进行分类"""
        classes = np.zeros(len(data), dtype=int)
        for i, sample in enumerate(data):
            bmu_pos = self._find_bmu(sample)
            classes[i] = bmu_pos[0] * self.y_size + bmu_pos[1]
        return classes

# 西瓜数据集3.0x
def load_watermelon_data():
    """加载西瓜数据集3.0x"""
    data = pd.DataFrame({
        '密度': [0.697, 0.774, 0.634, 0.608, 0.556, 0.403, 0.481, 0.437, 0.666, 0.243, 0.245, 0.343, 0.639, 0.657, 0.360, 0.593, 0.719],
        '含糖率': [0.460, 0.376, 0.264, 0.318, 0.215, 0.237, 0.149, 0.211, 0.091, 0.267, 0.057, 0.099, 0.161, 0.198, 0.370, 0.042, 0.103],
        '好瓜': [1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    })
    return data

# 可视化SOM结果
def visualize_som(som, data, feature_names, class_names, title):
    """可视化SOM网络的结果"""
    # 获取数据和标签
    X = data[feature_names].values
    y = data[class_names[0]].values
    
    # 对数据进行分类
    classes = som.classify(X)
    
    # 创建网格
    grid = np.zeros((som.x_size, som.y_size))
    
    # 计算每个神经元的激活频率
    for c in classes:
        grid[c // som.y_size, c % som.y_size] += 1
    
    # 创建自定义颜色映射
    cmap = ListedColormap(['lightblue', 'lightgreen'])
    
    # 绘制SOM网格
    plt.figure(figsize=(10, 8))
    plt.imshow(grid, cmap=cmap, interpolation='nearest')
    plt.colorbar(label='神经元激活频率')
    
    # 标记每个数据点的BMU
    for i, (x, y_val) in enumerate(zip(X, y)):
        bmu_pos = som._find_bmu(x)
        color = 'red' if y_val == 1 else 'blue'
        marker = 'o' if y_val == 1 else 'x'
        plt.scatter(bmu_pos[1], bmu_pos[0], c=color, marker=marker, s=50, edgecolors='k')
    
    # 添加图例
    red_circle = mlines.Line2D([], [], color='white', marker='o', markerfacecolor='red', label='好瓜', markersize=10)
    blue_cross = mlines.Line2D([], [], color='white', marker='x', markerfacecolor='blue', label='坏瓜', markersize=10)
    plt.legend(handles=[red_circle, blue_cross], loc='upper right')
    
    # 为每个神经元添加权重向量的可视化
    for i in range(som.x_size):
        for j in range(som.y_size):
            plt.text(j, i, f"({som.weights[i, j, 0]:.2f},\n{som.weights[i, j, 1]:.2f})", 
                     ha='center', va='center', color='black', fontsize=8)
    
    plt.title(title)
    plt.xlabel('SOM网格X坐标')
    plt.ylabel('SOM网格Y坐标')
    plt.grid(True)
    plt.tight_layout()
    plt.show()
def main():
    # 加载西瓜数据集
    data = load_watermelon_data()
    
    # 准备数据
    feature_names = ['密度', '含糖率']
    class_names = ['好瓜']
    
    # 数据标准化
    X = data[feature_names].values
    y = data[class_names[0]].values  # 获取标签数据
    X_normalized = (X - X.mean(axis=0)) / X.std(axis=0)
    
    # 创建并训练SOM网络
    som = SOM(x_size=4, y_size=4, input_len=len(feature_names), learning_rate=0.5, decay_rate=0.99)
    som.train(X_normalized, max_iterations=1000)
    
    # 计算量化误差
    quantization_error = som.get_quantization_error(X_normalized)
    print(f"量化误差: {quantization_error:.4f}")
    
    # 可视化SOM结果
    visualize_som(som, data, feature_names, class_names, "SOM网络在西瓜数据集3.0x上的聚类结果")
    
    # 可视化原始数据
    plt.figure(figsize=(8, 6))
    plt.scatter(X[y==1, 0], X[y==1, 1], c='red', marker='o', label='好瓜')
    plt.scatter(X[y==0, 0], X[y==0, 1], c='blue', marker='x', label='坏瓜')
    plt.xlabel('密度')
    plt.ylabel('含糖率')
    plt.title('西瓜数据集3.0x原始数据分布')
    plt.legend()
    plt.grid(True)
    plt.show()
# 主函数
# def main():
#     # 加载西瓜数据集
#     data = load_watermelon_data()
    
#     # 准备数据
#     feature_names = ['密度', '含糖率']
#     class_names = ['好瓜']
    
#     # 数据标准化
#     X = data[feature_names].values
#     X_normalized = (X - X.mean(axis=0)) / X.std(axis=0)
#     # y = data[class_names[0]].values
#     y = data[class_names[0]].values  # 获取标签数据
#     # 创建并训练SOM网络
#     som = SOM(x_size=4, y_size=4, input_len=len(feature_names), learning_rate=0.5, decay_rate=0.99)
#     som.train(X_normalized, max_iterations=1000)
    
#     # 计算量化误差
#     quantization_error = som.get_quantization_error(X_normalized)
#     print(f"量化误差: {quantization_error:.4f}")
    
#     # 可视化SOM结果
#     visualize_som(som, data, feature_names, class_names, "SOM网络在西瓜数据集3.0x上的聚类结果")
    
#     # 可视化原始数据
#     plt.figure(figsize=(8, 6))
#     plt.scatter(X[y==1, 0], X[y==1, 1], c='red', marker='o', label='好瓜')
#     plt.scatter(X[y==0, 0], X[y==0, 1], c='blue', marker='x', label='坏瓜')
#     plt.xlabel('密度')
#     plt.ylabel('含糖率')
#     plt.title('西瓜数据集3.0x原始数据分布')
#     plt.legend()
#     plt.grid(True)
#     plt.show()

if __name__ == "__main__":
    main()    