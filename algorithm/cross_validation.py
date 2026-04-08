import numpy as np
from sklearn.model_selection import StratifiedKFold
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score

# 生成数据集（10000样本，5000正例，5000反例）
X, y = make_classification(
    n_samples=10000,
    n_classes=2,
    weights=[0.5, 0.5],  # 平衡类别
    random_state=42
)

# 配置参数
n_splits = 5  # 5折交叉验证
train_ratio = 0.6
test_ratio = 0.4

# 初始化分层k折交叉验证器
skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)

# 存储每次折叠的准确率
fold_accuracies = []

# 执行交叉验证
for fold_idx, (train_val_idx, test_idx) in enumerate(skf.split(X, y)):
    # 进一步将训练+验证集划分为训练集和验证集
    train_size = int(len(train_val_idx) * (train_ratio / (train_ratio + test_ratio)))
    train_idx = train_val_idx[:train_size]
    val_idx = train_val_idx[train_size:]
    
    # 获取数据
    X_train, X_val, X_test = X[train_idx], X[val_idx], X[test_idx]
    y_train, y_val, y_test = y[train_idx], y[val_idx], y[test_idx]
    
    # 确保各集合类别平衡
    train_pos_ratio = np.mean(y_train)
    val_pos_ratio = np.mean(y_val)
    test_pos_ratio = np.mean(y_test)
    
    # 训练模型
    model = LogisticRegression(max_iter=1000)
    model.fit(X_train, y_train)
    
    # 评估模型
    y_pred = model.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    fold_accuracies.append(accuracy)
    
    # 输出折叠信息
    print(f"Fold {fold_idx+1}/{n_splits}:")
    print(f"  训练集: {len(X_train)} samples ({train_pos_ratio:.2%} positive)")
    print(f"  验证集: {len(X_val)} samples ({val_pos_ratio:.2%} positive)")
    print(f"  测试集: {len(X_test)} samples ({test_pos_ratio:.2%} positive)")
    print(f"  测试准确率: {accuracy:.4f}\n")

# 输出总体结果
print(f"5折交叉验证平均准确率: {np.mean(fold_accuracies):.4f} ± {np.std(fold_accuracies):.4f}")