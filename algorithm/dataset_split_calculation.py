import math

# 计算组合数 C(n, k) = n! / (k! * (n-k)!)
def combination(n, k):
    return math.comb(n, k)

# 数据集总样本数
total_samples = 1000
# 正例和反例数量
positive_samples = 500
negative_samples = 500
# 训练集占比
train_ratio = 0.7
# 测试集占比
test_ratio = 0.3

# 计算训练集和测试集的样本数
train_samples = int(total_samples * train_ratio)
test_samples = total_samples - train_samples

# 训练集中需要的正例和反例数量（保持类别平衡）
train_positive = int(positive_samples * train_ratio)
train_negative = int(negative_samples * train_ratio)

# 测试集中的正例和反例数量
test_positive = positive_samples - train_positive
test_negative = negative_samples - train_negative

# 计算划分方式的总数
ways = combination(positive_samples, train_positive) * combination(negative_samples, train_negative)

print(f"训练集样本数: {train_samples} ({train_positive}正例, {train_negative}反例)")
print(f"测试集样本数: {test_samples} ({test_positive}正例, {test_negative}反例)")
print(f"共有 {ways:.2e} 种不同的划分方式")    