import numpy as np
import pandas as pd
from sklearn.datasets import load_iris, make_classification
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression

class TreeNode:
    """决策树节点类"""
    def __init__(self, feature_idx=None, threshold=None, left=None, right=None, value=None, is_leaf=False):
        self.feature_idx = feature_idx  # 特征索引
        self.threshold = threshold      # 分裂阈值
        self.left = left                # 左子树
        self.right = right              # 右子树
        self.value = value              # 叶节点值（类别或回归值）
        self.is_leaf = is_leaf          # 是否为叶节点

class DecisionTree:
    """决策树基类"""
    def __init__(self, criterion='entropy', max_depth=None, min_samples_split=2, 
                 min_samples_leaf=1, prune=False, regression=False):
        self.root = None
        self.criterion = criterion               # 划分准则：'entropy', 'gini' 或 'logistic'
        self.max_depth = max_depth               # 最大深度
        self.min_samples_split = min_samples_split  # 最小分裂样本数
        self.min_samples_leaf = min_samples_leaf    # 最小叶节点样本数
        self.prune = prune                       # 是否剪枝
        self.regression = regression             # 是否为回归树
        self.X_val = None                        # 验证集特征
        self.y_val = None                        # 验证集标签
    
    def fit(self, X, y, X_val=None, y_val=None):
        """训练决策树"""
        self.X_val = X_val
        self.y_val = y_val
        
        if self.prune and (X_val is None or y_val is None):
            raise ValueError("使用剪枝时需要提供验证集")
        
        self.root = self._build_tree(X, y, depth=0)
        
        if self.prune:
            self._post_prune(self.root, X_val, y_val)
        
        return self
    
    def _build_tree(self, X, y, depth):
        """递归构建决策树"""
        n_samples, n_features = X.shape
        
        # 终止条件：样本数少于最小分裂数、所有样本属于同一类、达到最大深度
        if (n_samples < self.min_samples_split or 
            (not self.regression and len(np.unique(y)) == 1) or
            (self.max_depth is not None and depth >= self.max_depth)):
            return TreeNode(value=self._get_leaf_value(y), is_leaf=True)
        
        # 寻找最佳分裂特征和阈值
        best_gain = -float('inf')
        best_feature_idx = None
        best_threshold = None
        
        for feature_idx in range(n_features):
            thresholds = np.unique(X[:, feature_idx])
            for threshold in thresholds:
                gain = self._calculate_gain(X, y, feature_idx, threshold)
                if gain > best_gain:
                    best_gain = gain
                    best_feature_idx = feature_idx
                    best_threshold = threshold
        
        # 如果没有找到有效的分裂，创建叶节点
        if best_gain <= 0:
            return TreeNode(value=self._get_leaf_value(y), is_leaf=True)
        
        # 分裂数据集
        left_indices = X[:, best_feature_idx] <= best_threshold
        right_indices = ~left_indices
        
        # 检查子节点样本数是否满足最小叶节点要求
        if (np.sum(left_indices) < self.min_samples_leaf or 
            np.sum(right_indices) < self.min_samples_leaf):
            return TreeNode(value=self._get_leaf_value(y), is_leaf=True)
        
        # 递归构建左右子树
        left = self._build_tree(X[left_indices], y[left_indices], depth + 1)
        right = self._build_tree(X[right_indices], y[right_indices], depth + 1)
        
        return TreeNode(feature_idx=best_feature_idx, threshold=best_threshold, 
                        left=left, right=right, is_leaf=False)
    
    def _get_leaf_value(self, y):
        """确定叶节点的值"""
        if self.regression:
            return np.mean(y)
        else:
            # 返回多数表决结果
            unique, counts = np.unique(y, return_counts=True)
            return unique[np.argmax(counts)]
    
    def _calculate_gain(self, X, y, feature_idx, threshold):
        """计算分裂后的信息增益或基尼指数下降"""
        if self.criterion == 'entropy':
            parent_entropy = self._entropy(y)
            left_indices = X[:, feature_idx] <= threshold
            right_indices = ~left_indices
            
            if len(y[left_indices]) == 0 or len(y[right_indices]) == 0:
                return 0
            
            # 计算加权平均子节点熵
            child_entropy = (len(y[left_indices]) / len(y)) * self._entropy(y[left_indices]) + \
                           (len(y[right_indices]) / len(y)) * self._entropy(y[right_indices])
            
            return parent_entropy - child_entropy
        
        elif self.criterion == 'gini':
            parent_gini = self._gini(y)
            left_indices = X[:, feature_idx] <= threshold
            right_indices = ~left_indices
            
            if len(y[left_indices]) == 0 or len(y[right_indices]) == 0:
                return 0
            
            # 计算加权平均子节点基尼指数
            child_gini = (len(y[left_indices]) / len(y)) * self._gini(y[left_indices]) + \
                        (len(y[right_indices]) / len(y)) * self._gini(y[right_indices])
            
            return parent_gini - child_gini
        
        elif self.criterion == 'logistic':
            # 使用逻辑回归的对数损失作为分裂准则
            return self._logistic_gain(X, y, feature_idx, threshold)
        
        else:
            raise ValueError(f"不支持的划分准则: {self.criterion}")
    
    def _entropy(self, y):
        """计算信息熵"""
        if len(y) == 0:
            return 0
        
        _, counts = np.unique(y, return_counts=True)
        probabilities = counts / len(y)
        return -np.sum(probabilities * np.log2(probabilities + 1e-10))
    
    def _gini(self, y):
        """计算基尼指数"""
        if len(y) == 0:
            return 0
        
        _, counts = np.unique(y, return_counts=True)
        probabilities = counts / len(y)
        return 1 - np.sum(probabilities ** 2)
    
    def _logistic_gain(self, X, y, feature_idx, threshold):
        """使用逻辑回归计算分裂增益"""
        # 将特征二值化
        X_feature = (X[:, feature_idx] <= threshold).astype(int).reshape(-1, 1)
        
        # 训练逻辑回归模型
        lr = LogisticRegression()
        lr.fit(X_feature, y)
        
        # 计算对数损失
        y_pred_proba = lr.predict_proba(X_feature)
        y_one_hot = np.eye(len(np.unique(y)))[y]
        
        # 计算平均对数损失
        log_loss = -np.mean(np.sum(y_one_hot * np.log(y_pred_proba + 1e-10), axis=1))
        
        # 对数损失越小，增益越大（取负值）
        return -log_loss
    
    def _post_prune(self, node, X_val, y_val):
        """后剪枝：递归地检查每个节点是否应该被剪枝"""
        if node.is_leaf:
            return
        
        # 递归剪枝子树
        if node.left:
            self._post_prune(node.left, X_val, y_val)
        if node.right:
            self._post_prune(node.right, X_val, y_val)
        
        # 检查当前节点是否应该被剪枝
        if node.left.is_leaf and node.right.is_leaf:
            # 计算剪枝前的验证集准确率
            y_pred_before = self.predict(X_val)
            acc_before = accuracy_score(y_val, y_pred_before)
            
            # 保存当前节点的子节点
            left = node.left
            right = node.right
            
            # 剪枝：将当前节点变为叶节点
            node.is_leaf = True
            node.value = self._get_leaf_value(np.concatenate([
                np.array([left.value] * len(y_val[X_val[:, node.feature_idx] <= node.threshold])),
                np.array([right.value] * len(y_val[X_val[:, node.feature_idx] > node.threshold]))
            ]))
            node.left = None
            node.right = None
            
            # 计算剪枝后的验证集准确率
            y_pred_after = self.predict(X_val)
            acc_after = accuracy_score(y_val, y_pred_after)
            
            # 如果剪枝后准确率提高或不变，则保留剪枝
            if acc_after >= acc_before:
                pass
            else:
                # 否则恢复原节点
                node.is_leaf = False
                node.value = None
                node.left = left
                node.right = right
    
    def predict(self, X):
        """预测"""
        return np.array([self._predict_sample(sample) for sample in X])
    
    def _predict_sample(self, sample):
        """预测单个样本"""
        node = self.root
        while not node.is_leaf:
            if sample[node.feature_idx] <= node.threshold:
                node = node.left
            else:
                node = node.right
        return node.value
    
    def print_tree(self):
        """打印决策树"""
        self._print_node(self.root, 0)
    
    def _print_node(self, node, depth):
        """递归打印节点"""
        indent = "  " * depth
        if node.is_leaf:
            print(f"{indent}Leaf: value = {node.value}")
        else:
            print(f"{indent}Feature {node.feature_idx} <= {node.threshold}")
            print(f"{indent}Left:")
            self._print_node(node.left, depth + 1)
            print(f"{indent}Right:")
            self._print_node(node.right, depth + 1)

# 测试代码
def evaluate_decision_tree(criterion, prune=False):
    """评估不同准则和剪枝策略的决策树性能"""
    # 加载数据集
    iris = load_iris()
    X, y = iris.data, iris.target
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42)
    X_train, X_val, y_train, y_val = train_test_split(X_train, y_train, test_size=0.2, random_state=42)
    
    # 训练决策树
    tree = DecisionTree(criterion=criterion, max_depth=5, min_samples_split=2, 
                        min_samples_leaf=1, prune=prune)
    tree.fit(X_train, y_train, X_val, y_val)
    
    # 评估性能
    train_acc = accuracy_score(y_train, tree.predict(X_train))
    test_acc = accuracy_score(y_test, tree.predict(X_test))
    
    print(f"准则: {criterion}, 剪枝: {prune}")
    print(f"训练集准确率: {train_acc:.4f}")
    print(f"测试集准确率: {test_acc:.4f}")
    print("-" * 40)
    
    return tree, train_acc, test_acc

def compare_criteria():
    """比较不同划分准则和剪枝策略的性能"""
    criteria = ['entropy', 'gini', 'logistic']
    prune_options = [False, True]
    
    results = []
    
    for criterion in criteria:
        for prune in prune_options:
            tree, train_acc, test_acc = evaluate_decision_tree(criterion, prune)
            results.append({
                'criterion': criterion,
                'prune': prune,
                'train_acc': train_acc,
                'test_acc': test_acc
            })
    
    # 可视化结果
    plt.figure(figsize=(12, 6))
    x = np.arange(len(criteria))
    width = 0.35
    
    ax = plt.subplot(111)
    rects1 = ax.bar(x - width/2, [r['test_acc'] for r in results if not r['prune']], 
                   width, label='未剪枝')
    rects2 = ax.bar(x + width/2, [r['test_acc'] for r in results if r['prune']], 
                   width, label='剪枝')
    
    ax.set_ylabel('准确率')
    ax.set_title('不同准则和剪枝策略的决策树性能比较')
    ax.set_xticks(x)
    ax.set_xticklabels(criteria)
    ax.legend()
    
    def autolabel(rects):
        for rect in rects:
            height = rect.get_height()
            ax.annotate(f'{height:.4f}',
                        xy=(rect.get_x() + rect.get_width() / 2, height),
                        xytext=(0, 3),  # 3 points vertical offset
                        textcoords="offset points",
                        ha='center', va='bottom')
    
    autolabel(rects1)
    autolabel(rects2)
    
    plt.tight_layout()
    plt.savefig('decision_tree_comparison.png')
    plt.close()
    
    return results

if __name__ == "__main__":
    # 比较不同划分准则和剪枝策略
    results = compare_criteria()
    
    # 打印性能比较结果
    print("\n性能比较结果:")
    for result in results:
        print(f"准则: {result['criterion']}, 剪枝: {result['prune']}, "
              f"训练集准确率: {result['train_acc']:.4f}, 测试集准确率: {result['test_acc']:.4f}")