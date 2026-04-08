import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import OneHotEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
import matplotlib.pyplot as plt

# ====================== 1. 定义核心生物数据 ======================
# 标准密码子表（简化版，仅保留常用密码子）
codon_table = {
    'UUU': 'Phe', 'UUC': 'Phe', 'UUA': 'Leu', 'UUG': 'Leu',
    'UCU': 'Ser', 'UCC': 'Ser', 'UCA': 'Ser', 'UCG': 'Ser',
    'UAU': 'Tyr', 'UAC': 'Tyr', 'UAA': 'Stop', 'UAG': 'Stop',
    'UGU': 'Cys', 'UGC': 'Cys', 'UGA': 'Stop', 'UGG': 'Trp',
    'CUU': 'Leu', 'CUC': 'Leu', 'CUA': 'Leu', 'CUG': 'Leu',
    'CCU': 'Pro', 'CCC': 'Pro', 'CCA': 'Pro', 'CCG': 'Pro',
    'CAU': 'His', 'CAC': 'His', 'CAA': 'Gln', 'CAG': 'Gln',
    'CGU': 'Arg', 'CGC': 'Arg', 'CGA': 'Arg', 'CGG': 'Arg',
    'AUU': 'Ile', 'AUC': 'Ile', 'AUA': 'Ile', 'AUG': 'Met',  # 起始密码子
    'ACU': 'Thr', 'ACC': 'Thr', 'ACA': 'Thr', 'ACG': 'Thr',
    'AAU': 'Asn', 'AAC': 'Asn', 'AAA': 'Lys', 'AAG': 'Lys',
    'AGU': 'Ser', 'AGC': 'Ser', 'AGA': 'Arg', 'AGG': 'Arg',
    'GUU': 'Val', 'GUC': 'Val', 'GUA': 'Val', 'GUG': 'Val',
    'GCU': 'Ala', 'GCC': 'Ala', 'GCA': 'Ala', 'GCG': 'Ala',
    'GAU': 'Asp', 'GAC': 'Asp', 'GAA': 'Glu', 'GAG': 'Glu',
    'GGU': 'Gly', 'GGC': 'Gly', 'GGA': 'Gly', 'GGG': 'Gly'
}

# 氨基酸理化性质（疏水性：高=1，低=0；电荷：正=1，负=-1，中性=0）
amino_acid_properties = {
    'Phe': {'hydrophobic': 1, 'charge': 0},
    'Leu': {'hydrophobic': 1, 'charge': 0},
    'Ser': {'hydrophobic': 0, 'charge': 0},
    'Tyr': {'hydrophobic': 1, 'charge': 0},
    'Cys': {'hydrophobic': 1, 'charge': 0},
    'Trp': {'hydrophobic': 1, 'charge': 0},
    'Pro': {'hydrophobic': 1, 'charge': 0},
    'His': {'hydrophobic': 0, 'charge': 1},
    'Gln': {'hydrophobic': 0, 'charge': 0},
    'Arg': {'hydrophobic': 0, 'charge': 1},
    'Ile': {'hydrophobic': 1, 'charge': 0},
    'Met': {'hydrophobic': 1, 'charge': 0},
    'Thr': {'hydrophobic': 0, 'charge': 0},
    'Asn': {'hydrophobic': 0, 'charge': 0},
    'Lys': {'hydrophobic': 0, 'charge': 1},
    'Val': {'hydrophobic': 1, 'charge': 0},
    'Ala': {'hydrophobic': 1, 'charge': 0},
    'Asp': {'hydrophobic': 0, 'charge': -1},
    'Glu': {'hydrophobic': 0, 'charge': -1},
    'Gly': {'hydrophobic': 0, 'charge': 0},
    'Stop': {'hydrophobic': 0, 'charge': 0}
}

# ====================== 2. 构建机器学习模型（密码子→氨基酸预测） ======================
def build_codon_amino_acid_model():
    """
    构建并训练逻辑回归模型，学习密码子到氨基酸的映射
    """
    # 准备训练数据：密码子（特征）和氨基酸（标签）
    codons = list(codon_table.keys())
    amino_acids = list(codon_table.values())
    
    # 特征编码：将密码子（如UUU）的每个核苷酸独热编码
    # 拆分密码子为单个核苷酸（如UUU → ['U','U','U']）
    codon_chars = [list(codon) for codon in codons]
    encoder = OneHotEncoder(sparse_output=False, categories='auto')
    X = encoder.fit_transform(codon_chars)  # 特征矩阵：每个密码子编码为12维向量（4种核苷酸×3个位置）
    
    # 标签编码：将氨基酸转换为数字ID
    aa_unique = list(set(amino_acids))
    aa_to_id = {aa: i for i, aa in enumerate(aa_unique)}
    y = [aa_to_id[aa] for aa in amino_acids]
    
    # 划分训练集和测试集
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # 训练逻辑回归模型
    model = LogisticRegression(max_iter=1000, random_state=42)
    model.fit(X_train, y_train)
    
    # 评估模型
    y_pred = model.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    print(f"密码子→氨基酸预测模型准确率：{accuracy:.2f}")
    
    return model, encoder, aa_to_id, aa_unique

# ====================== 3. 蛋白质合成模拟核心函数 ======================
def transcribe_dna_to_rna(dna_sequence):
    """DNA转录为RNA（T→U）"""
    return dna_sequence.replace('T', 'U')

def translate_rna_to_amino_acids(rna_sequence, model, encoder, aa_to_id, aa_unique):
    """
    用ML模型将RNA序列翻译为氨基酸序列（从起始密码子AUG开始，到终止密码子结束）
    """
    # 找到起始密码子AUG的位置
    start_idx = rna_sequence.find('AUG')
    if start_idx == -1:
        raise ValueError("RNA序列中未找到起始密码子AUG")
    
    amino_acids = []
    # 从起始密码子开始，每3个核苷酸为一个密码子
    for i in range(start_idx, len(rna_sequence)-2, 3):
        codon = rna_sequence[i:i+3]
        # 编码密码子用于模型预测
        codon_encoded = encoder.transform([list(codon)])
        # 预测氨基酸ID并转换为名称
        aa_id = model.predict(codon_encoded)[0]
        aa = aa_unique[aa_id]
        
        if aa == 'Stop':  # 遇到终止密码子，停止翻译
            break
        amino_acids.append(aa)
    
    return amino_acids

def simulate_protein_folding(amino_acids):
    """
    基于氨基酸理化性质模拟蛋白质初步折叠
    规则：疏水性氨基酸倾向于聚集在内部，带电氨基酸倾向于在外部
    返回折叠后的简化坐标（2D）
    """
    coords = [(0, 0)]  # 起始坐标
    direction = 0  # 0:右, 1:上, 2:左, 3:下
    step_size = 1
    
    for aa in amino_acids[1:]:
        # 获取当前位置
        x, y = coords[-1]
        # 根据氨基酸性质调整方向：疏水性氨基酸转向内部（随机左转/右转），带电氨基酸保持直行
        prop = amino_acid_properties[aa]
        if prop['hydrophobic'] == 1:
            # 疏水性：随机改变方向（±1）
            direction = (direction + np.random.choice([-1, 1])) % 4
        elif prop['charge'] != 0:
            # 带电：保持当前方向或反向
            direction = direction if np.random.random() > 0.5 else (direction + 2) % 4
        
        # 计算新坐标
        if direction == 0:
            new_coords = (x + step_size, y)
        elif direction == 1:
            new_coords = (x, y + step_size)
        elif direction == 2:
            new_coords = (x - step_size, y)
        else:
            new_coords = (x, y - step_size)
        
        coords.append(new_coords)
    
    return coords

# ====================== 4. 可视化折叠结构 ======================
def plot_protein_structure(coords, amino_acids):
    """可视化蛋白质折叠后的2D结构"""
    x = [c[0] for c in coords]
    y = [c[1] for c in coords]
    
    plt.figure(figsize=(8, 6))
    # 绘制主链
    plt.plot(x, y, '-b', linewidth=2, label='Protein Backbone')
    # 标记氨基酸（疏水性：红色，带电：绿色，中性：蓝色）
    for i, (xi, yi) in enumerate(coords):
        aa = amino_acids[i]
        prop = amino_acid_properties[aa]
        if prop['hydrophobic'] == 1:
            color = 'red'
            label = 'Hydrophobic' if i == 0 else ""
        elif prop['charge'] != 0:
            color = 'green'
            label = 'Charged' if i == 0 else ""
        else:
            color = 'blue'
            label = 'Neutral' if i == 0 else ""
        plt.scatter(xi, yi, c=color, s=100, label=label)
        plt.text(xi+0.1, yi+0.1, aa, fontsize=8)
    
    plt.xlabel('X Coordinate')
    plt.ylabel('Y Coordinate')
    plt.title('Simulated Protein Folding Structure')
    plt.legend(loc='best')
    plt.grid(True)
    plt.axis('equal')
    plt.show()

# ====================== 5. 主运行流程 ======================
if __name__ == "__main__":
    # 步骤1：构建并训练密码子→氨基酸预测模型
    model, encoder, aa_to_id, aa_unique = build_codon_amino_acid_model()
    
    # 步骤2：输入DNA序列（示例：简化的胰岛素前体序列片段）
    dna_sequence = "ATGGCCGTATTTGAAGCGTACGAGTAA"  # 注意：真实DNA序列更长，此处为简化示例
    print(f"\n输入DNA序列：{dna_sequence}")
    
    # 步骤3：DNA转录为RNA
    rna_sequence = transcribe_dna_to_rna(dna_sequence)
    print(f"转录后的RNA序列：{rna_sequence}")
    
    # 步骤4：RNA翻译为氨基酸序列（ML模型预测）
    amino_acid_sequence = translate_rna_to_amino_acids(rna_sequence, model, encoder, aa_to_id, aa_unique)
    print(f"翻译后的氨基酸序列：{amino_acid_sequence}")
    
    # 步骤5：模拟蛋白质折叠
    folding_coords = simulate_protein_folding(amino_acid_sequence)
    print(f"蛋白质折叠后的坐标（前5个）：{folding_coords[:5]}")
    
    # 步骤6：可视化折叠结构
    plot_protein_structure(folding_coords, amino_acid_sequence)