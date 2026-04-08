import numpy as np
import matplotlib.pyplot as plt
from sklearn.metrics import confusion_matrix, precision_recall_curve, roc_curve
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

# 设置中文字体
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

# 生成样本数据
X, y = make_classification(
    n_samples=1000, 
    n_classes=2, 
    weights=[0.7, 0.3],  # 不平衡样本
    random_state=42
)

# 划分训练集和测试集
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42)

# 训练模型并预测概率
model = LogisticRegression()
model.fit(X_train, y_train)
y_scores = model.predict_proba(X_test)[:, 1]  # 正例概率

# 计算不同阈值下的指标
thresholds = np.linspace(0, 1, 100)
tpr_list, fpr_list, p_list, r_list = [], [], [], []

for threshold in thresholds:
    y_pred = (y_scores >= threshold).astype(int)
    
    # 计算混淆矩阵
    tn, fp, fn, tp = confusion_matrix(y_test, y_pred).ravel()
    
    # 计算指标
    tpr = tp / (tp + fn) if (tp + fn) > 0 else 0  # 真正例率 = 查全率
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0  # 假正例率
    p = tp / (tp + fp) if (tp + fp) > 0 else 0    # 查准率
    r = tpr                                        # 查全率 = 真正例率
    
    tpr_list.append(tpr)
    fpr_list.append(fpr)
    p_list.append(p)
    r_list.append(r)

# 计算ROC曲线和PR曲线数据
fpr_roc, tpr_roc, _ = roc_curve(y_test, y_scores)
p_pr, r_pr, _ = precision_recall_curve(y_test, y_scores)

# 创建图表
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# 1. TPR/FPR与阈值的关系
axes[0, 0].plot(thresholds, tpr_list, 'b-', label='真正例率 (TPR)')
axes[0, 0].plot(thresholds, fpr_list, 'r-', label='假正例率 (FPR)')
axes[0, 0].set_xlabel('分类阈值')
axes[0, 0].set_ylabel('比率')
axes[0, 0].set_title('TPR/FPR 与 阈值 的关系')
axes[0, 0].legend()
axes[0, 0].grid(True)

# 2. P/R与阈值的关系
axes[0, 1].plot(thresholds, p_list, 'g-', label='查准率 (P)')
axes[0, 1].plot(thresholds, r_list, 'm-', label='查全率 (R)')
axes[0, 1].set_xlabel('分类阈值')
axes[0, 1].set_ylabel('比率')
axes[0, 1].set_title('查准率(P)/查全率(R) 与 阈值 的关系')
axes[0, 1].legend()
axes[0, 1].grid(True)

# 3. ROC曲线 (TPR vs FPR)
axes[1, 0].plot(fpr_roc, tpr_roc, 'b-')
axes[1, 0].plot([0, 1], [0, 1], 'r--', alpha=0.5)
axes[1, 0].set_xlabel('假正例率 (FPR)')
axes[1, 0].set_ylabel('真正例率 (TPR)')
axes[1, 0].set_title('ROC曲线 (TPR vs FPR)')
axes[1, 0].grid(True)

# 4. PR曲线 (P vs R)
axes[1, 1].plot(r_pr, p_pr, 'g-')
axes[1, 1].set_xlabel('查全率 (R = TPR)')
axes[1, 1].set_ylabel('查准率 (P)')
axes[1, 1].set_title('PR曲线 (查准率 vs 查全率)')
axes[1, 1].grid(True)

plt.tight_layout()
plt.show()    

    
### 指标间的数学联系

# 真正例率(TPR)、假正例率(FPR)与查准率(P)、查全率(R)是分类模型评估的核心指标，它们的定义和联系如下：

# 1. **定义**：
#    - **TPR (真正例率)** = TP / (TP + FN) = 所有正例中被正确预测的比例 → 也称为**查全率(R)**或**召回率(Recall)**
#    - **FPR (假正例率)** = FP / (FP + TN) = 所有反例中被错误预测为正例的比例
#    - **P (查准率)** = TP / (TP + FP) = 所有预测为正例的样本中，实际为正例的比例

# 2. **核心联系**：
#    - **TPR = R**：两者计算方式完全相同，名称不同源于应用场景（ROC曲线 vs PR曲线）
#    - **互补关系**：FPR关注反例的误判，而P关注正例的预测准确性
#    - **阈值影响**：提高分类阈值时，P通常上升（预测更谨慎），而R和TPR通常下降（漏掉更多正例）

# 3. **几何意义**：
#    - **ROC曲线**以FPR为横轴、TPR为纵轴，展示模型在不同阈值下的表现
#    - **PR曲线**以R(=TPR)为横轴、P为纵轴，更关注正例的预测质量

# ### 代码实现解析

# 上述代码通过以下步骤展示指标间的关系：

# 1. **数据准备**：生成一个类别不平衡的二分类数据集（70%负例，30%正例）
# 2. **模型训练**：使用逻辑回归模型并获取样本的预测概率
# 3. **指标计算**：遍历100个不同阈值，计算每个阈值下的TPR、FPR、P、R
# 4. **可视化分析**：
#    - 绘制TPR/FPR随阈值变化的曲线
#    - 绘制P/R随阈值变化的曲线
#    - 绘制ROC曲线（TPR vs FPR）
#    - 绘制PR曲线（P vs R）

# 通过观察这些曲线，可以直观理解：
# - 当阈值提高时，TPR(=R)下降而FPR也下降
# - P可能随阈值先升后降（当FP减少速度快于TP时P上升，反之下降）
# - ROC曲线反映模型对正负例的区分能力，而PR曲线更适合不平衡数据集