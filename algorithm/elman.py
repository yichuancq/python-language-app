import numpy as np
import matplotlib.pyplot as plt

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
    
    def train(self, X, y_true, learning_rate=0.01, epochs=100):
        """
        训练Elman网络
        X: 输入序列，形状为(样本数, 序列长度, 输入维度)
        y_true: 目标输出，形状为(样本数, 序列长度, 输出维度)
        learning_rate: 学习率
        epochs: 训练轮数
        """
        losses = []
        
        for epoch in range(epochs):
            epoch_loss = 0
            
            for i in range(len(X)):
                # 前向传播
                y_pred = self.forward(X[i])
                
                # 计算损失 (均方误差)
                error = y_true[i] - y_pred.reshape(y_true[i].shape)
                loss = np.mean(error**2)
                epoch_loss += loss
                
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
            
            # 记录平均损失
            avg_loss = epoch_loss / len(X)
            losses.append(avg_loss)
            
            if epoch % 100 == 0:
                print(f"Epoch {epoch}, Loss: {avg_loss:.6f}")
        
        return losses

# 示例：使用Elman网络学习正弦函数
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

# 测试Elman网络
def test_elman_network():
    # 生成数据
    seq_length = 20
    num_samples = 100
    X, y = generate_sine_data(seq_length, num_samples)
    
    # 创建Elman网络
    input_size = 1
    hidden_size = 10
    output_size = 1
    elman = ElmanNetwork(input_size, hidden_size, output_size)
    
    # 训练网络
    losses = elman.train(X, y, learning_rate=0.01, epochs=500)
    
    # 绘制损失曲线
    plt.figure(figsize=(10, 4))
    plt.plot(losses)
    plt.title('训练损失')
    plt.xlabel('Epoch')
    plt.ylabel('损失')
    plt.grid(True)
    plt.show()
    
    # 测试网络
    test_X, test_y = generate_sine_data(seq_length, 1)
    y_pred = elman.forward(test_X[0])
    
    # 绘制预测结果
    plt.figure(figsize=(10, 4))
    plt.plot(test_y[0].flatten(), 'b-', label='真实值')
    plt.plot(y_pred.flatten(), 'r--', label='预测值')
    plt.title('正弦波预测')
    plt.xlabel('时间步')
    plt.ylabel('值')
    plt.legend()
    plt.grid(True)
    plt.show()

if __name__ == "__main__":
    test_elman_network()