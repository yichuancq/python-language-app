import numpy as np
from itertools import combinations
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D

class COCCode:
    def __init__(self, code_length, num_classes):
        """
        初始化COC码构造器
        code_length: 码长
        num_classes: 类别数
        """
        self.code_length = code_length
        self.num_classes = num_classes
        self.code_matrix = None  # 编码矩阵
    
    def construct_optimal_code(self):
        """构造理论最优的COC二元码"""
        # 根据类别数确定每个类的比特位置
        bits_per_class = self.code_length // self.num_classes
        
        # 初始化编码矩阵
        self.code_matrix = np.zeros((self.num_classes, self.code_length), dtype=int)
        
        # 为每个类别分配特定的比特位置
        for i in range(self.num_classes):
            start_idx = i * bits_per_class
            end_idx = start_idx + bits_per_class
            
            # 处理最后一个类别，确保使用所有剩余比特
            if i == self.num_classes - 1:
                end_idx = self.code_length
            
            self.code_matrix[i, start_idx:end_idx] = 1
        
        return self.code_matrix
    
    def calculate_hamming_distances(self):
        """计算所有类别对之间的海明距离"""
        if self.code_matrix is None:
            raise ValueError("请先构造编码矩阵")
        
        distances = []
        for i in range(self.num_classes):
            for j in range(i + 1, self.num_classes):
                dist = np.sum(self.code_matrix[i] != self.code_matrix[j])
                distances.append((i, j, dist))
        
        return distances
    
    def verify_minimum_distance(self):
        """验证最小海明距离是否达到理论下界"""
        distances = self.calculate_hamming_distances()
        min_distance = min(d[2] for d in distances)
        
        # 理论下界：ceil(code_length / 2)
        theoretical_lower_bound = (self.code_length + 1) // 2
        
        return min_distance, theoretical_lower_bound, min_distance >= theoretical_lower_bound
    
    def visualize_code_matrix(self):
        """可视化编码矩阵"""
        if self.code_matrix is None:
            raise ValueError("请先构造编码矩阵")
        
        plt.figure(figsize=(10, 6))
        plt.imshow(self.code_matrix, cmap='binary', interpolation='nearest')
        plt.colorbar(label='比特值')
        plt.xlabel('比特位置')
        plt.ylabel('类别')
        plt.title(f'COC二元码矩阵 (码长={self.code_length}, 类别数={self.num_classes})')
        plt.grid(True, which='minor', linestyle='-', color='gray', alpha=0.2)
        plt.minorticks_on()
        plt.xticks(np.arange(self.code_length))
        plt.yticks(np.arange(self.num_classes))
        plt.show()
    
    def visualize_hamming_distances(self):
        """可视化海明距离分布"""
        distances = self.calculate_hamming_distances()
        
        plt.figure(figsize=(10, 6))
        class_pairs = [f'({d[0]},{d[1]})' for d in distances]
        dist_values = [d[2] for d in distances]
        
        plt.bar(class_pairs, dist_values, color='skyblue')
        plt.xlabel('类别对')
        plt.ylabel('海明距离')
        plt.title(f'类别间海明距离分布 (最小距离={min(dist_values)})')
        plt.xticks(rotation=45)
        plt.grid(True, axis='y', linestyle='--', alpha=0.7)
        
        # 添加数值标签
        for i, v in enumerate(dist_values):
            plt.text(i, v + 0.1, str(v), ha='center')
        
        plt.tight_layout()
        plt.show()


# 主函数：构造并验证最优COC码
def main():
    code_length = 9
    num_classes = 4
    
    # 构造COC码
    coc = COCCode(code_length, num_classes)
    code_matrix = coc.construct_optimal_code()
    
    # 打印编码矩阵
    print(f"构造的COC二元码矩阵 (码长={code_length}, 类别数={num_classes}):")
    for i, code in enumerate(code_matrix):
        print(f"类别 {i}: {''.join(map(str, code))}")
    
    # 计算海明距离
    distances = coc.calculate_hamming_distances()
    print("\n类别间海明距离:")
    for d in distances:
        print(f"类别 {d[0]} 和 {d[1]}: 距离 = {d[2]}")
    
    # 验证最小海明距离
    min_distance, lower_bound, is_optimal = coc.verify_minimum_distance()
    print(f"\n最小海明距离: {min_distance}")
    print(f"理论下界: {lower_bound}")
    print(f"{'该编码是理论最优的' if is_optimal else '该编码不是理论最优的'}")
    
    # 可视化编码矩阵
    coc.visualize_code_matrix()
    
    # 可视化海明距离
    coc.visualize_hamming_distances()

if __name__ == "__main__":
    main()    