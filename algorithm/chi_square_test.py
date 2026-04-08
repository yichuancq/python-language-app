import numpy as np
import matplotlib.pyplot as plt
from scipy import stats
from scipy.stats import chi2

# 设置中文字体
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

class ChiSquareTest:
    def __init__(self, observed, significance_level=0.05):
        """
        初始化卡方检验
        observed: 观测值数组或列联表
        significance_level: 显著性水平，默认为0.05
        """
        self.observed = np.array(observed)
        self.significance_level = significance_level
        self.dof = None  # 自由度
        self.expected = None  # 期望值
        self.chi_square_stat = None  # 卡方统计量
        self.p_value = None  # p值
        self.critical_value = None  # 临界值
        self.result = None  # 检验结果
    
    def run_test(self):
        """执行卡方检验"""
        # 检查输入是一维还是二维
        if self.observed.ndim == 1:
            # 拟合优度检验
            self._run_goodness_of_fit()
        elif self.observed.ndim == 2:
            # 独立性检验
            self._run_independence_test()
        else:
            raise ValueError("输入数据维度必须是1或2")
        
        # 确定检验结果
        self._determine_result()
        
        return self
    
    def _run_goodness_of_fit(self):
        """执行拟合优度检验"""
        # 假设均匀分布
        n = np.sum(self.observed)
        k = len(self.observed)
        self.expected = np.full(k, n / k)  # 均匀分布下的期望值
        
        # 计算卡方统计量
        self.chi_square_stat = np.sum((self.observed - self.expected) ** 2 / self.expected)
        
        # 计算自由度 (k-1)
        self.dof = k - 1
        
        # 计算p值
        self.p_value = 1 - chi2.cdf(self.chi_square_stat, self.dof)
        
        # 计算临界值
        self.critical_value = chi2.ppf(1 - self.significance_level, self.dof)
    
    def _run_independence_test(self):
        """执行独立性检验"""
        # 计算行和列的总和
        row_totals = np.sum(self.observed, axis=1)
        col_totals = np.sum(self.observed, axis=0)
        n = np.sum(self.observed)
        
        # 计算期望值
        self.expected = np.outer(row_totals, col_totals) / n
        
        # 计算卡方统计量
        self.chi_square_stat = np.sum((self.observed - self.expected) ** 2 / self.expected)
        
        # 计算自由度 (行数-1)*(列数-1)
        self.dof = (self.observed.shape[0] - 1) * (self.observed.shape[1] - 1)
        
        # 计算p值
        self.p_value = 1 - chi2.cdf(self.chi_square_stat, self.dof)
        
        # 计算临界值
        self.critical_value = chi2.ppf(1 - self.significance_level, self.dof)
    
    def _determine_result(self):
        """确定检验结果"""
        if self.p_value < self.significance_level:
            self.result = f"拒绝原假设 (p值={self.p_value:.4f} < {self.significance_level})"
        else:
            self.result = f"不拒绝原假设 (p值={self.p_value:.4f} ≥ {self.significance_level})"
    
    def visualize(self):
        """可视化卡方分布和检验结果"""
        if self.chi_square_stat is None:
            raise ValueError("请先执行检验")
        
        # 创建图表
        plt.figure(figsize=(10, 6))
        
        # 生成卡方分布曲线
        x = np.linspace(0, chi2.ppf(0.999, self.dof), 1000)
        plt.plot(x, chi2.pdf(x, self.dof), 'b-', lw=2, label=f'χ²分布 (df={self.dof})')
        
        # 填充临界区域
        x_critical = np.linspace(self.critical_value, chi2.ppf(0.999, self.dof), 100)
        plt.fill_between(x_critical, chi2.pdf(x_critical, self.dof), color='red', alpha=0.3, 
                         label=f'临界区域 (α={self.significance_level})')
        
        # 标记卡方统计量
        plt.axvline(x=self.chi_square_stat, color='green', linestyle='--', lw=2,
                   label=f'卡方统计量 = {self.chi_square_stat:.4f}')
        
        # 标记临界值
        plt.axvline(x=self.critical_value, color='purple', linestyle='-.', lw=2,
                   label=f'临界值 = {self.critical_value:.4f}')
        
        # 添加标题和标签
        plt.title('卡方检验结果可视化')
        plt.xlabel('卡方值')
        plt.ylabel('概率密度')
        plt.legend()
        plt.grid(True, linestyle='--', alpha=0.7)
        
        plt.tight_layout()
        plt.show()
    
    def summary(self):
        """输出检验摘要"""
        if self.chi_square_stat is None:
            raise ValueError("请先执行检验")
        
        if self.observed.ndim == 1:
            test_type = "拟合优度检验"
            hypothesis = "H0: 样本符合假设分布\nH1: 样本不符合假设分布"
        else:
            test_type = "独立性检验"
            hypothesis = "H0: 两个变量相互独立\nH1: 两个变量相关"
        
        print(f"=== {test_type} ===")
        print(f"显著性水平: {self.significance_level}")
        print(f"自由度: {self.dof}")
        print("\n原假设与备择假设:")
        print(hypothesis)
        
        print("\n观测值:")
        print(self.observed)
        
        print("\n期望值:")
        print(self.expected.round(2))
        
        print(f"\n卡方统计量: {self.chi_square_stat:.4f}")
        print(f"临界值: {self.critical_value:.4f}")
        print(f"p值: {self.p_value:.4f}")
        
        print(f"\n检验结果: {self.result}")


# 示例1: 拟合优度检验
def example_goodness_of_fit():
    print("\n=== 示例1: 拟合优度检验 ===")
    # 掷骰子结果 (观测值)
    observed = [16, 20, 25, 14, 29, 16]  # 每个面出现的次数
    
    test = ChiSquareTest(observed)
    test.run_test()
    test.summary()
    test.visualize()

# 示例2: 独立性检验
def example_independence_test():
    print("\n=== 示例2: 独立性检验 ===")
    # 列联表数据 (行: 性别, 列: 喜欢的颜色)
    observed = [
        [20, 15, 10],  # 男性喜欢红、绿、蓝的人数
        [30, 25, 15]   # 女性喜欢红、绿、蓝的人数
    ]
    
    test = ChiSquareTest(observed)
    test.run_test()
    test.summary()
    test.visualize()

if __name__ == "__main__":
    example_goodness_of_fit()
    example_independence_test()    