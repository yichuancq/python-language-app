import numpy as np
import matplotlib.pyplot as plt
from scipy import stats
import pandas as pd
from itertools import combinations

# 设置中文字体
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

class FriedmanTest:
    def __init__(self, data, alpha=0.05):
        """
        初始化Friedman检验
        data: 二维数组，每行代表一个样本，每列代表一个处理
        alpha: 显著性水平，默认为0.05
        """
        self.data = np.array(data)
        self.alpha = alpha
        self.n_samples, self.n_treatments = self.data.shape
        self.rankings = None  # 排名矩阵
        self.mean_rankings = None  # 平均排名
        self.friedman_stat = None  # Friedman统计量
        self.p_value = None  # p值
        self.critical_value = None  # 临界值
        self.post_hoc_results = None  # 事后检验结果
    
    def run_test(self):
        """执行Friedman检验"""
        # 计算排名
        self._calculate_rankings()
        
        # 计算Friedman统计量
        self._calculate_friedman_stat()
        
        # 计算p值和临界值
        self._calculate_p_value_and_critical()
        
        return self
    
    def _calculate_rankings(self):
        """计算每个样本中各处理的排名"""
        self.rankings = np.zeros_like(self.data, dtype=float)
        
        for i in range(self.n_samples):
            # 获取当前样本的观测值
            sample_values = self.data[i, :]
            
            # 处理平局情况
            ranks = stats.rankdata(sample_values, method='average')
            self.rankings[i, :] = ranks
        
        # 计算平均排名
        self.mean_rankings = np.mean(self.rankings, axis=0)
    
    def _calculate_friedman_stat(self):
        """计算Friedman统计量"""
        # 计算平均排名的平方和
        sum_mean_ranks_squared = np.sum(self.mean_rankings ** 2)
        
        # 计算Friedman统计量
        self.friedman_stat = (12 * self.n_samples) / (self.n_treatments * (self.n_treatments + 1)) * \
                             sum_mean_ranks_squared - 3 * self.n_samples * (self.n_treatments + 1)
    
    def _calculate_p_value_and_critical(self):
        """计算p值和临界值"""
        # 自由度
        df = self.n_treatments - 1
        
        # 计算p值（使用卡方近似）
        self.p_value = 1 - stats.chi2.cdf(self.friedman_stat, df)
        
        # 计算临界值
        self.critical_value = stats.chi2.ppf(1 - self.alpha, df)
    
    def post_hoc_test(self, method='nemenyi'):
        """
        执行事后检验
        method: 事后检验方法，支持'nemenyi'或'bonferroni-dunn'
        """
        if self.rankings is None:
            raise ValueError("请先执行Friedman检验")
        
        # 存储事后检验结果
        results = []
        
        # 计算CD（Critical Difference）
        if method == 'nemenyi':
            # Nemenyi检验的CD值
            q_alpha = self._get_q_alpha()
            cd = q_alpha * np.sqrt(self.n_treatments * (self.n_treatments + 1) / (6 * self.n_samples))
        elif method == 'bonferroni-dunn':
            # Bonferroni-Dunn检验的CD值
            t_test = stats.t.ppf(1 - self.alpha / 2, self.n_samples - 1)
            cd = t_test * np.sqrt(2 * self.n_treatments * (self.n_treatments + 1) / (6 * self.n_samples))
        else:
            raise ValueError("不支持的事后检验方法")
        
        # 比较所有处理对
        for i, j in combinations(range(self.n_treatments), 2):
            mean_diff = abs(self.mean_rankings[i] - self.mean_rankings[j])
            significant = mean_diff > cd
            
            results.append({
                '处理1': i,
                '处理2': j,
                '平均排名差异': mean_diff,
                '临界差异(CD)': cd,
                '是否显著': significant
            })
        
        self.post_hoc_results = results
        return results
    
    def _get_q_alpha(self):
        """获取Nemenyi检验所需的q_alpha值"""
        # 简化版本，实际应用中应根据自由度和显著性水平查表
        # 这里使用近似值，实际应用中建议使用更精确的表格或计算方法
        q_values = {
            2: 1.960,
            3: 2.344,
            4: 2.569,
            5: 2.728,
            6: 2.850,
            7: 2.948,
            8: 3.031,
            9: 3.102,
            10: 3.164
        }
        
        # 如果处理数超过10，使用近似值
        k = self.n_treatments
        if k in q_values:
            return q_values[k]
        else:
            return 3.164 + 0.1 * (k - 10)  # 简单近似外推
    
    def visualize(self):
        """可视化Friedman检验结果"""
        if self.rankings is None:
            raise ValueError("请先执行Friedman检验")
        
        # 创建图表
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        
        # 1. 绘制平均排名条形图
        treatments = [f'处理{i+1}' for i in range(self.n_treatments)]
        axes[0].bar(treatments, self.mean_rankings, color='skyblue')
        axes[0].set_xlabel('处理')
        axes[0].set_ylabel('平均排名')
        axes[0].set_title('各处理的平均排名')
        axes[0].tick_params(axis='x', rotation=45)
        axes[0].grid(True, axis='y', linestyle='--', alpha=0.7)
        
        # 添加数值标签
        for i, v in enumerate(self.mean_rankings):
            axes[0].text(i, v + 0.05, f'{v:.2f}', ha='center')
        
        # 2. 绘制卡方分布和检验结果
        df = self.n_treatments - 1
        x = np.linspace(0, stats.chi2.ppf(0.999, df), 1000)
        axes[1].plot(x, stats.chi2.pdf(x, df), 'b-', lw=2)
        axes[1].set_xlabel('卡方值')
        axes[1].set_ylabel('概率密度')
        axes[1].set_title('Friedman检验统计量分布')
        axes[1].grid(True, linestyle='--', alpha=0.7)
        
        # 填充临界区域
        x_critical = np.linspace(self.critical_value, stats.chi2.ppf(0.999, df), 100)
        axes[1].fill_between(x_critical, stats.chi2.pdf(x_critical, df), color='red', alpha=0.3,
                            label=f'临界区域 (α={self.alpha})')
        
        # 标记Friedman统计量
        axes[1].axvline(x=self.friedman_stat, color='green', linestyle='--', lw=2,
                       label=f'Friedman统计量 = {self.friedman_stat:.4f}')
        
        # 标记临界值
        axes[1].axvline(x=self.critical_value, color='purple', linestyle='-.', lw=2,
                       label=f'临界值 = {self.critical_value:.4f}')
        
        axes[1].legend()
        
        plt.tight_layout()
        plt.show()
    
    def summary(self):
        """输出检验摘要"""
        if self.rankings is None:
            raise ValueError("请先执行Friedman检验")
        
        print("=== Friedman检验结果 ===")
        print(f"样本数: {self.n_samples}")
        print(f"处理数: {self.n_treatments}")
        print(f"显著性水平: {self.alpha}")
        
        print("\n各处理的平均排名:")
        for i, rank in enumerate(self.mean_rankings):
            print(f"处理{i+1}: {rank:.4f}")
        
        print(f"\nFriedman统计量: {self.friedman_stat:.4f}")
        print(f"临界值: {self.critical_value:.4f}")
        print(f"p值: {self.p_value:.4f}")
        
        if self.p_value < self.alpha:
            print(f"\n结果: 拒绝原假设 (p值={self.p_value:.4f} < {self.alpha})")
            print("结论: 至少存在一对处理之间存在显著差异")
            
            if self.post_hoc_results:
                print("\n=== 事后检验结果 ===")
                significant_pairs = [res for res in self.post_hoc_results if res['是否显著']]
                
                if significant_pairs:
                    print("显著差异的处理对:")
                    for res in significant_pairs:
                        print(f"处理{res['处理1']+1} vs 处理{res['处理2']+1}: "
                              f"平均排名差异={res['平均排名差异']:.4f}, CD={res['临界差异(CD)']:.4f}")
                else:
                    print("没有发现显著差异的处理对")
        else:
            print(f"\n结果: 不拒绝原假设 (p值={self.p_value:.4f} ≥ {self.alpha})")
            print("结论: 所有处理之间没有显著差异")


# 示例：比较多个分类器在多个数据集上的性能
def example_friedman_test():
    # 数据：5个分类器在10个数据集上的准确率
    data = [
        [0.85, 0.88, 0.90, 0.82, 0.87],  # 数据集1上5个分类器的准确率
        [0.78, 0.82, 0.85, 0.76, 0.80],  # 数据集2上5个分类器的准确率
        [0.92, 0.94, 0.96, 0.90, 0.93],  # 数据集3上5个分类器的准确率
        [0.76, 0.79, 0.81, 0.74, 0.78],  # 数据集4上5个分类器的准确率
        [0.88, 0.90, 0.92, 0.86, 0.89],  # 数据集5上5个分类器的准确率
        [0.81, 0.84, 0.86, 0.79, 0.83],  # 数据集6上5个分类器的准确率
        [0.79, 0.82, 0.84, 0.77, 0.81],  # 数据集7上5个分类器的准确率
        [0.87, 0.89, 0.91, 0.85, 0.88],  # 数据集8上5个分类器的准确率
        [0.83, 0.86, 0.88, 0.81, 0.85],  # 数据集9上5个分类器的准确率
        [0.80, 0.83, 0.85, 0.78, 0.82]   # 数据集10上5个分类器的准确率
    ]
    
    # 执行Friedman检验
    test = FriedmanTest(data, alpha=0.05)
    test.run_test()
    
    # 执行事后检验
    test.post_hoc_test(method='nemenyi')
    
    # 输出结果和可视化
    test.summary()
    test.visualize()

if __name__ == "__main__":
    example_friedman_test()    