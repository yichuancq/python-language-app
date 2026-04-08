import numpy as np
from sklearn.model_selection import StratifiedKFold, LeaveOneOut
from sklearn.datasets import make_classification
from sklearn.base import BaseEstimator, ClassifierMixin

# 创建平衡的二分类数据集 (100样本，50正例，50反例)
X, y = make_classification(
    n_samples=100, 
    n_classes=2, 
    weights=[0.5, 0.5], 
    random_state=42
)

# 自定义分类器：预测训练集中数量较多的类别
class MajorityVoteClassifier(BaseEstimator, ClassifierMixin):
    def fit(self, X, y):
        self.majority_class = np.bincount(y).argmax()
        return self
    
    def predict(self, X):
        return np.full(X.shape[0], self.majority_class)

# 10折交叉验证
skf = StratifiedKFold(n_splits=10, shuffle=True, random_state=42)
ten_fold_errors = []

for train_index, test_index in skf.split(X, y):
    X_train, X_test = X[train_index], X[test_index]
    y_train, y_test = y[train_index], y[test_index]
    
    # 训练集中正例数量
    pos_count = np.sum(y_train)
    neg_count = len(y_train) - pos_count
    
    # 模型预测逻辑
    if pos_count > neg_count:
        y_pred = np.ones_like(y_test)
    elif pos_count < neg_count:
        y_pred = np.zeros_like(y_test)
    else:
        # 训练集类别平衡时随机预测
        y_pred = np.random.choice([0, 1], size=len(y_test))
    
    # 计算错误率
    error = np.mean(y_pred != y_test)
    ten_fold_errors.append(error)

# 留一法交叉验证
loo = LeaveOneOut()
loo_errors = []

for train_index, test_index in loo.split(X):
    X_train, X_test = X[train_index], X[test_index]
    y_train, y_test = y[train_index], y[test_index]
    
    # 训练集中正例数量
    pos_count = np.sum(y_train)
    neg_count = len(y_train) - pos_count
    
    # 模型预测逻辑
    if pos_count > neg_count:
        y_pred = np.ones_like(y_test)
    elif pos_count < neg_count:
        y_pred = np.zeros_like(y_test)
    else:
        # 训练集类别平衡时随机预测
        y_pred = np.random.choice([0, 1])
    
    # 计算错误率
    error = np.mean(y_pred != y_test)
    loo_errors.append(error)

# 输出结果
print("10折交叉验证结果:")
print(f"每次折叠错误率: {[round(e, 3) for e in ten_fold_errors]}")
print(f"平均错误率: {np.mean(ten_fold_errors):.3f} ± {np.std(ten_fold_errors):.3f}")

print("\n留一法交叉验证结果:")
print(f"每次验证错误率: {[round(e, 3) for e in loo_errors[:10]]}...（共100次）")
print(f"平均错误率: {np.mean(loo_errors):.3f} ± {np.std(loo_errors):.3f}")    