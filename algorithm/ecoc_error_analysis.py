import numpy as np
import matplotlib.pyplot as plt
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.metrics import confusion_matrix
from sklearn.preprocessing import label_binarize
import seaborn as sns
import pandas as pd

class ECOCAnalyzer:
    def __init__(self, n_classes=5, n_samples=1000, random_state=42):
        """
        初始化ECOC分析器
        n_classes: 类别数
        n_samples: 样本数
        """
        self.n_classes = n_classes
        self.n_samples = n_samples
        self.random_state = random_state
        self.X = None
        self.y = None
        self.X_train = None
        self.X_test = None
        self.y_train = None
        self.y_test = None
        self.code_matrix = None
        self.binary_classifiers = None
        self.prediction_errors = None
    
    def generate_data(self):
        """生成多分类数据集"""
        self.X, self.y = make_classification(
            n_samples=self.n_samples,
            n_features=20,
            n_informative=10,
            n_redundant=5,
            n_classes=self.n_classes,
            random_state=self.random_state
        )
        
        # 划分训练集和测试集
        self.X_train, self.X_test, self.y_train, self.y_test = train_test_split(
            self.X, self.y, test_size=0.3, random_state=self.random_state
        )
        
        return self
    
    def construct_random_ecoc_matrix(self, code_length=None):
        """构造随机ECOC编码矩阵"""
        if code_length is None:
            code_length = self.n_classes * 2  # 默认码长为类别数的2倍
        
        # 生成随机编码矩阵 (-1, 1)
        self.code_matrix = np.random.choice([-1, 1], size=(self.n_classes, code_length))
        
        # 确保每列至少有两个不同的值
        for col in range(code_length):
            if len(np.unique(self.code_matrix[:, col])) < 2:
                # 随机选择两个类别并翻转其中一个
                idx1, idx2 = np.random.choice(self.n_classes, 2, replace=False)
                self.code_matrix[idx1, col] = -self.code_matrix[idx1, col]
        
        return self.code_matrix
    
    def train_binary_classifiers(self, classifier_type='svm'):
        """训练ECOC编码对应的二元分类器"""
        if self.code_matrix is None:
            self.construct_random_ecoc_matrix()
        
        code_length = self.code_matrix.shape[1]
        self.binary_classifiers = [None] * code_length
        
        # 对每个编码位训练一个二元分类器
        for i in range(code_length):
            # 获取该位的编码
            code = self.code_matrix[:, i]
            
            # 将训练标签转换为二元标签
            y_binary = np.array([code[label] for label in self.y_train])
            
            # 选择分类器类型
            if classifier_type == 'svm':
                clf = SVC(probability=True, random_state=self.random_state)
            elif classifier_type == 'rf':
                clf = RandomForestClassifier(random_state=self.random_state)
            else:
                raise ValueError("不支持的分类器类型")
            
            # 训练分类器
            clf.fit(self.X_train, y_binary)
            self.binary_classifiers[i] = clf
        
        return self
    
    def predict_and_analyze_errors(self):
        """预测并分析各位编码的错误"""
        if self.binary_classifiers is None:
            raise ValueError("请先训练二元分类器")
        
        code_length = len(self.binary_classifiers)
        n_test_samples = len(self.X_test)
        
        # 存储每个样本在各位编码上的预测结果
        binary_predictions = np.zeros((n_test_samples, code_length))
        
        # 对每个编码位进行预测
        for i, clf in enumerate(self.binary_classifiers):
            binary_predictions[:, i] = clf.predict(self.X_test)
        
        # 计算每个样本的真实编码
        true_codes = np.array([self.code_matrix[label] for label in self.y_test])
        
        # 计算各位编码上的错误（预测值与真实值不同）
        self.prediction_errors = binary_predictions != true_codes
        
        return self.prediction_errors
    
    def analyze_error_independence(self):
        """分析各位编码错误的独立性"""
        if self.prediction_errors is None:
            raise ValueError("请先进行预测并分析错误")
        
        code_length = self.prediction_errors.shape[1]
        
        # 计算各位编码的错误率
        error_rates = np.mean(self.prediction_errors, axis=0)
        
        # 计算错误之间的相关性矩阵
        correlation_matrix = np.zeros((code_length, code_length))
        for i in range(code_length):
            for j in range(i, code_length):
                if i == j:
                    correlation_matrix[i, j] = 1.0
                else:
                    # 计算错误同时发生的频率
                    co_occurrence = np.mean(self.prediction_errors[:, i] & self.prediction_errors[:, j])
                    # 计算相关系数
                    corr = (co_occurrence - error_rates[i] * error_rates[j]) / \
                           np.sqrt(error_rates[i] * (1 - error_rates[i]) * error_rates[j] * (1 - error_rates[j]))
                    correlation_matrix[i, j] = corr
                    correlation_matrix[j, i] = corr
        
        return error_rates, correlation_matrix
    
    def visualize_error_analysis(self, error_rates, correlation_matrix):
        """可视化错误分析结果"""
        code_length = len(error_rates)
        
        # 创建两个子图
        fig, axes = plt.subplots(1, 2, figsize=(16, 6))
        
        # 1. 绘制各位编码的错误率
        axes[0].bar(range(code_length), error_rates, color='skyblue')
        axes[0].set_xlabel('编码位')
        axes[0].set_ylabel('错误率')
        axes[0].set_title('各位编码的错误率')
        axes[0].grid(True, axis='y', linestyle='--', alpha=0.7)
        
        # 添加数值标签
        for i, rate in enumerate(error_rates):
            axes[0].text(i, rate + 0.01, f'{rate:.3f}', ha='center')
        
        # 2. 绘制错误相关性热图
        mask = np.triu(np.ones_like(correlation_matrix, dtype=bool))
        sns.heatmap(correlation_matrix, mask=mask, annot=True, fmt=".2f", 
                   cmap='coolwarm', square=True, ax=axes[1])
        axes[1].set_title('错误相关性矩阵')
        axes[1].set_xlabel('编码位')
        axes[1].set_ylabel('编码位')
        
        plt.tight_layout()
        plt.savefig('error_analysis.png')
        plt.close()
    
    def evaluate_ecoc_performance(self):
        """评估ECOC编码的整体性能"""
        if self.prediction_errors is None:
            raise ValueError("请先进行预测并分析错误")
        
        code_length = self.prediction_errors.shape[1]
        n_test_samples = len(self.X_test)
        
        # 计算每个样本的预测编码
        predicted_codes = np.zeros_like(self.prediction_errors, dtype=int)
        for i in range(n_test_samples):
            for j in range(code_length):
                predicted_codes[i, j] = 1 if not self.prediction_errors[i, j] else -1
        
        # 解码：找到与预测编码距离最近的真实编码
        decoded_labels = np.zeros(n_test_samples, dtype=int)
        for i in range(n_test_samples):
            distances = [np.sum((predicted_codes[i] - self.code_matrix[j])**2) 
                         for j in range(self.n_classes)]
            decoded_labels[i] = np.argmin(distances)
        
        # 计算准确率
        accuracy = np.mean(decoded_labels == self.y_test)
        
        # 计算混淆矩阵
        cm = confusion_matrix(self.y_test, decoded_labels)
        
        return accuracy, cm
    
    def visualize_confusion_matrix(self, cm):
        """可视化混淆矩阵"""
        plt.figure(figsize=(8, 6))
        sns.heatmap(cm, annot=True, fmt="d", cmap="Blues")
        plt.xlabel('预测类别')
        plt.ylabel('真实类别')
        plt.title('ECOC分类结果混淆矩阵')
        plt.tight_layout()
        plt.savefig('confusion_matrix.png')
        plt.close()


def run_ecoc_analysis(n_classes=5, code_length=None, n_samples=1000, classifier_type='svm'):
    """运行ECOC错误独立性分析"""
    # 创建分析器实例
    analyzer = ECOCAnalyzer(n_classes=n_classes, n_samples=n_samples)
    
    # 生成数据
    analyzer.generate_data()
    
    # 构造ECOC编码矩阵
    if code_length is None:
        code_length = n_classes * 2
    analyzer.construct_random_ecoc_matrix(code_length)
    
    # 训练二元分类器
    analyzer.train_binary_classifiers(classifier_type)
    
    # 预测并分析错误
    analyzer.predict_and_analyze_errors()
    
    # 分析错误独立性
    error_rates, correlation_matrix = analyzer.analyze_error_independence()
    
    # 可视化错误分析结果
    analyzer.visualize_error_analysis(error_rates, correlation_matrix)
    
    # 评估ECOC性能
    accuracy, cm = analyzer.evaluate_ecoc_performance()
    analyzer.visualize_confusion_matrix(cm)
    
    # 打印分析结果
    print(f"=== ECOC分析结果 ===")
    print(f"类别数: {n_classes}")
    print(f"编码长度: {code_length}")
    print(f"分类器类型: {classifier_type.upper()}")
    print(f"\n平均错误率: {np.mean(error_rates):.4f}")
    print(f"错误率标准差: {np.std(error_rates):.4f}")
    print(f"最大错误相关性: {np.max(correlation_matrix[correlation_matrix < 1]):.4f}")
    print(f"\nECOC分类准确率: {accuracy:.4f}")
    
    # 分析错误率分布
    error_rate_deviation = np.std(error_rates)
    high_correlation_pairs = np.sum(correlation_matrix > 0.5) - code_length  # 减去对角线
    
    print("\n=== 条件满足程度分析 ===")
    print(f"1. 错误率一致性: {1 - error_rate_deviation:.2f}/1.00")
    print(f"2. 错误独立性: {1 - high_correlation_pairs/(code_length*(code_length-1)/2):.2f}/1.00")
    
    if error_rate_deviation < 0.05 and high_correlation_pairs < code_length:
        print("\n结论: 该ECOC编码基本满足错误率相当且独立的条件")
        print("预期纠错效果: 良好")
    elif error_rate_deviation < 0.1 and high_correlation_pairs < code_length*2:
        print("\n结论: 该ECOC编码部分满足错误率相当且独立的条件")
        print("预期纠错效果: 一般")
    else:
        print("\n结论: 该ECOC编码不满足错误率相当且独立的条件")
        print("预期纠错效果: 较差")
    
    # 返回关键指标
    return {
        'error_rates': error_rates,
        'correlation_matrix': correlation_matrix,
        'accuracy': accuracy,
        'error_rate_deviation': error_rate_deviation,
        'high_correlation_pairs': high_correlation_pairs
    }


if __name__ == "__main__":
    # 运行分析（使用SVM分类器）
    print("=== 使用SVM分类器的ECOC分析 ===")
    results_svm = run_ecoc_analysis(n_classes=5, n_samples=1000, classifier_type='svm')
    
    # 对比使用随机森林分类器的结果
    print("\n\n=== 使用随机森林分类器的ECOC分析 ===")
    results_rf = run_ecoc_analysis(n_classes=5, n_samples=1000, classifier_type='rf')
    
    # 对比结果
    print("\n\n=== 分类器对比 ===")
    print(f"SVM准确率: {results_svm['accuracy']:.4f}")
    print(f"随机森林准确率: {results_rf['accuracy']:.4f}")
    print(f"SVM错误率标准差: {results_svm['error_rate_deviation']:.4f}")
    print(f"随机森林错误率标准差: {results_rf['error_rate_deviation']:.4f}")
    print(f"SVM高相关性对数: {results_svm['high_correlation_pairs']}")
    print(f"随机森林高相关性对数: {results_rf['high_correlation_pairs']}")    


    
    



### **ECOC编码错误独立性分析**

#### **ECOC编码理想纠错的条件分析**

# ECOC(Error-Correcting Output Codes)编码能有效纠错的关键假设是：**每个二元分类器的错误是独立且等概率的**。然而，在实际多分类任务中，这一条件往往难以满足：

# 1. **错误率不均等**：
#    - 不同类别对的区分难度不同（如类别A与B易混淆，而与C不易混淆）
#    - 某些特征维度对特定类别对的区分能力更强
#    - 数据分布不均匀导致某些分类器样本量不足

# 2. **错误相关性**：
#    - 共享相同特征的分类器可能产生相关错误
#    - 相似的类别对可能被相似的特征所区分，导致错误同时发生
#    - 模型偏差（如线性分类器无法处理非线性边界）可能影响多个分类器


# #### **Python实现分析**

# 上述代码通过以下步骤分析ECOC编码的错误独立性：

# 1. **数据生成**：创建多分类数据集（默认5类，1000样本）
# 2. **编码矩阵构造**：生成随机ECOC编码矩阵
# 3. **二元分类器训练**：为每个编码位训练一个二元分类器（支持SVM和随机森林）
# 4. **错误分析**：
#    - 计算每个编码位的错误率
#    - 计算错误之间的相关性矩阵
#    - 评估整体分类性能
# 5. **可视化**：
#    - 绘制各位编码的错误率分布
#    - 绘制错误相关性热图
#    - 生成混淆矩阵


# #### **关键评估指标**

# 1. **错误率标准差**：衡量错误率的一致性
#    - 值越小，表示各位编码的错误率越接近
#    - 理想情况：标准差接近0

# 2. **高相关性对数**：计算相关系数>0.5的编码位对数
#    - 值越小，表示错误越独立
#    - 理想情况：高相关性对数接近0

# 3. **综合评分**：
#    - 错误率一致性 = 1 - 错误率标准差
#    - 错误独立性 = 1 - (高相关性对数/总可能对数)


# #### **典型结果分析**

# 在实际运行中，你可能会观察到：

# 1. **错误率不均等**：
#    - 某些编码位的错误率显著高于其他位
#    - 这通常是由于对应类别对较难区分

# 2. **错误相关性**：
#    - 热图中可能出现局部高相关性区域
#    - 表明这些编码位的错误倾向于同时发生

# 3. **分类器影响**：
#    - 不同分类器（如SVM和随机森林）产生的错误模式不同
#    - 非线性分类器可能减少相关错误


# #### **对ECOC性能的影响**

# 当错误率不均等且相关时：
# 1. **纠错能力下降**：ECOC设计时假设的均匀错误分布被打破
# 2. **解码歧义增加**：某些错误组合可能导致更难恢复正确类别
# 3. **整体准确率降低**：实际性能可能远低于理论上限

# 为改善这一情况，可以考虑：
# 1. **智能编码设计**：使用基于类别相似性的非随机编码
# 2. **特征选择**：为不同编码位选择差异化的特征子集
# 3. **集成多样性**：使用不同类型的分类器训练编码位

# 通过上述代码，你可以定量分析特定ECOC编码在给定数据集上的错误独立性，并据此优化编码策略。