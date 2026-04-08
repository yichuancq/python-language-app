import numpy as np
import matplotlib.pyplot as plt

class Normalizer:
    """数据规范化工具类"""
    
    def __init__(self):
        self.x_min = None
        self.x_max = None
        self.x_mean = None
        self.x_std = None
    
    def fit_minmax(self, data):
        """计算min-max规范化所需的统计量"""
        self.x_min = np.min(data)
        self.x_max = np.max(data)
        return self
    
    def transform_minmax(self, data, new_min=0, new_max=1):
        """执行min-max规范化"""
        if self.x_min is None or self.x_max is None:
            raise ValueError("请先调用fit_minmax方法")
        
        # 处理特殊情况：所有值都相同
        if self.x_min == self.x_max:
            return np.full_like(data, (new_min + new_max) / 2)
        
        return (data - self.x_min) * (new_max - new_min) / (self.x_max - self.x_min) + new_min
    
    def fit_zscore(self, data):
        """计算z-score规范化所需的统计量"""
        self.x_mean = np.mean(data)
        self.x_std = np.std(data)
        return self
    
    def transform_zscore(self, data):
        """执行z-score规范化"""
        if self.x_mean is None or self.x_std is None:
            raise ValueError("请先调用fit_zscore方法")
        
        # 处理特殊情况：标准差为0（所有值都相同）
        if self.x_std == 0:
            return np.zeros_like(data)
        
        return (data - self.x_mean) / self.x_std
    
    def visualize(self, original_data, minmax_data, zscore_data):
        """可视化规范化结果"""
        fig, axes = plt.subplots(1, 3, figsize=(15, 5))
        
        # 原始数据分布
        axes[0].hist(original_data, bins=20, color='skyblue', alpha=0.7)
        axes[0].set_title('原始数据分布')
        axes[0].set_xlabel('值')
        axes[0].set_ylabel('频率')
        
        # Min-max规范化后分布
        axes[1].hist(minmax_data, bins=20, color='lightgreen', alpha=0.7)
        axes[1].set_title('Min-max规范化后分布')
        axes[1].set_xlabel('值')
        axes[1].set_ylabel('频率')
        
        # Z-score规范化后分布
        axes[2].hist(zscore_data, bins=20, color='salmon', alpha=0.7)
        axes[2].set_title('Z-score规范化后分布')
        axes[2].set_xlabel('值')
        axes[2].set_ylabel('频率')
        
        plt.tight_layout()
        plt.show()

def demonstrate_normalization():
    """演示规范化过程"""
    # 生成示例数据（正态分布，均值50，标准差15）
    np.random.seed(42)  # 设置随机种子，确保结果可重现
    original_data = np.random.normal(loc=50, scale=15, size=1000)
    
    # 创建规范化器实例
    normalizer = Normalizer()
    
    # 执行min-max规范化（默认范围[0,1]）
    normalizer.fit_minmax(original_data)
    minmax_data = normalizer.transform_minmax(original_data)
    
    # 执行z-score规范化
    normalizer.fit_zscore(original_data)
    zscore_data = normalizer.transform_zscore(original_data)
    
    # 输出统计信息
    print("原始数据统计信息:")
    print(f"  最小值: {np.min(original_data):.4f}")
    print(f"  最大值: {np.max(original_data):.4f}")
    print(f"  均值: {np.mean(original_data):.4f}")
    print(f"  标准差: {np.std(original_data):.4f}")
    
    print("\nMin-max规范化后统计信息:")
    print(f"  最小值: {np.min(minmax_data):.4f}")
    print(f"  最大值: {np.max(minmax_data):.4f}")
    print(f"  均值: {np.mean(minmax_data):.4f}")
    print(f"  标准差: {np.std(minmax_data):.4f}")
    
    print("\nZ-score规范化后统计信息:")
    print(f"  最小值: {np.min(zscore_data):.4f}")
    print(f"  最大值: {np.max(zscore_data):.4f}")
    print(f"  均值: {np.mean(zscore_data):.4f}")
    print(f"  标准差: {np.std(zscore_data):.4f}")
    
    # 可视化结果
    normalizer.visualize(original_data, minmax_data, zscore_data)

if __name__ == "__main__":
    demonstrate_normalization()    