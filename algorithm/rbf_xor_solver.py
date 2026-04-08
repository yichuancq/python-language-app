import numpy as np
import matplotlib.pyplot as plt

class RBFNetwork:
    def __init__(self, num_centers=4, sigma=1.0):
        """
        初始化RBF神经网络
        num_centers: 隐藏层RBF神经元数量
        sigma: RBF核函数的宽度参数
        """
        self.num_centers = num_centers
        self.sigma = sigma
        self.centers = None  # RBF中心
        self.weights = None  # 输出层权重
    
    def _rbf(self, x, c):
        """计算径向基函数值 (高斯核)"""
        return np.exp(-np.sum((x - c)**2, axis=1) / (2 * self.sigma**2))
    
    def _rbf_matrix(self, X):
        """计算RBF激活矩阵"""
        n_samples = X.shape[0]
        matrix = np.zeros((n_samples, self.num_centers))
        
        for i in range(self.num_centers):
            matrix[:, i] = self._rbf(X, self.centers[i])
        
        return matrix
    
    def fit(self, X, y):
        """训练RBF网络"""
        # 选择训练数据点作为中心
        self.centers = X.copy()
        
        # 计算RBF矩阵
        rbf_matrix = self._rbf_matrix(X)
        
        # 使用伪逆法求解输出权重
        self.weights = np.linalg.pinv(rbf_matrix) @ y
    
    def predict(self, X):
        """预测输出"""
        rbf_matrix = self._rbf_matrix(X)
        return rbf_matrix @ self.weights

# 生成异或数据集
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]])
y = np.array([[0], [1], [1], [0]])

# 创建并训练RBF网络
rbf = RBFNetwork(num_centers=4, sigma=0.5)
rbf.fit(X, y)

# 测试网络
predictions = rbf.predict(X)

# 打印结果
print("XOR问题测试结果:")
print("输入\t目标输出\t网络输出\t舍入结果")
for i in range(len(X)):
    print(f"{X[i]}\t{y[i][0]}\t\t{predictions[i][0]:.4f}\t\t{round(predictions[i][0])}")

# 可视化决策边界
plt.figure(figsize=(8, 6))

# 绘制决策边界
x_min, x_max = -0.5, 1.5
y_min, y_max = -0.5, 1.5
xx, yy = np.meshgrid(np.linspace(x_min, x_max, 100), np.linspace(y_min, y_max, 100))
Z = rbf.predict(np.c_[xx.ravel(), yy.ravel()])
Z = Z.reshape(xx.shape)
plt.contourf(xx, yy, Z, alpha=0.8, cmap=plt.cm.coolwarm)

# 绘制数据点
plt.scatter(X[:, 0], X[:, 1], c=y, cmap=plt.cm.coolwarm, edgecolors='k', s=200)

plt.title('RBF神经网络解决XOR问题的决策边界')
plt.xlabel('输入1')
plt.ylabel('输入2')
plt.grid(True)
plt.colorbar(label='网络输出')
plt.show()    