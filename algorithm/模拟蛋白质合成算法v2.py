# import numpy as np
# import pandas as pd
# from sklearn.linear_model import LogisticRegression
# from sklearn.preprocessing import OneHotEncoder
# from sklearn.model_selection import train_test_split
# from sklearn.metrics import accuracy_score

# # ====================== 1. 定义核心生物数据 ======================
# # 标准密码子表（简化版，仅保留常用密码子）
# codon_table = {
#     'UUU': 'Phe', 'UUC': 'Phe', 'UUA': 'Leu', 'UUG': 'Leu',
#     'UCU': 'Ser', 'UCC': 'Ser', 'UCA': 'Ser', 'UCG': 'Ser',
#     'UAU': 'Tyr', 'UAC': 'Tyr', 'UAA': 'Stop', 'UAG': 'Stop',
#     'UGU': 'Cys', 'UGC': 'Cys', 'UGA': 'Stop', 'UGG': 'Trp',
#     'CUU': 'Leu', 'CUC': 'Leu', 'CUA': 'Leu', 'CUG': 'Leu',
#     'CCU': 'Pro', 'CCC': 'Pro', 'CCA': 'Pro', 'CCG': 'Pro',
#     'CAU': 'His', 'CAC': 'His', 'CAA': 'Gln', 'CAG': 'Gln',
#     'CGU': 'Arg', 'CGC': 'Arg', 'CGA': 'Arg', 'CGG': 'Arg',
#     'AUU': 'Ile', 'AUC': 'Ile', 'AUA': 'Ile', 'AUG': 'Met',  # 起始密码子
#     'ACU': 'Thr', 'ACC': 'Thr', 'ACA': 'Thr', 'ACG': 'Thr',
#     'AAU': 'Asn', 'AAC': 'Asn', 'AAA': 'Lys', 'AAG': 'Lys',
#     'AGU': 'Ser', 'AGC': 'Ser', 'AGA': 'Arg', 'AGG': 'Arg',
#     'GUU': 'Val', 'GUC': 'Val', 'GUA': 'Val', 'GUG': 'Val',
#     'GCU': 'Ala', 'GCC': 'Ala', 'GCA': 'Ala', 'GCG': 'Ala',
#     'GAU': 'Asp', 'GAC': 'Asp', 'GAA': 'Glu', 'GAG': 'Glu',
#     'GGU': 'Gly', 'GGC': 'Gly', 'GGA': 'Gly', 'GGG': 'Gly'
# }

# # 氨基酸理化性质（疏水性：高=1，低=0；电荷：正=1，负=-1，中性=0）
# amino_acid_properties = {
#     'Phe': {'hydrophobic': 1, 'charge': 0},
#     'Leu': {'hydrophobic': 1, 'charge': 0},
#     'Ser': {'hydrophobic': 0, 'charge': 0},
#     'Tyr': {'hydrophobic': 1, 'charge': 0},
#     'Cys': {'hydrophobic': 1, 'charge': 0},
#     'Trp': {'hydrophobic': 1, 'charge': 0},
#     'Pro': {'hydrophobic': 1, 'charge': 0},
#     'His': {'hydrophobic': 0, 'charge': 1},
#     'Gln': {'hydrophobic': 0, 'charge': 0},
#     'Arg': {'hydrophobic': 0, 'charge': 1},
#     'Ile': {'hydrophobic': 1, 'charge': 0},
#     'Met': {'hydrophobic': 1, 'charge': 0},
#     'Thr': {'hydrophobic': 0, 'charge': 0},
#     'Asn': {'hydrophobic': 0, 'charge': 0},
#     'Lys': {'hydrophobic': 0, 'charge': 1},
#     'Val': {'hydrophobic': 1, 'charge': 0},
#     'Ala': {'hydrophobic': 1, 'charge': 0},
#     'Asp': {'hydrophobic': 0, 'charge': -1},
#     'Glu': {'hydrophobic': 0, 'charge': -1},
#     'Gly': {'hydrophobic': 0, 'charge': 0},
#     'Stop': {'hydrophobic': 0, 'charge': 0}
# }

# # ====================== 2. 构建机器学习模型（密码子→氨基酸预测） ======================
# def build_codon_amino_acid_model():
#     """
#     构建并训练逻辑回归模型，学习密码子到氨基酸的映射
#     """
#     # 准备训练数据：密码子（特征）和氨基酸（标签）
#     codons = list(codon_table.keys())
#     amino_acids = list(codon_table.values())
    
#     # 特征编码：将密码子（如UUU）的每个核苷酸独热编码
#     codon_chars = [list(codon) for codon in codons]
#     encoder = OneHotEncoder(sparse_output=False, categories='auto')
#     X = encoder.fit_transform(codon_chars)  # 特征矩阵：12维向量（4种核苷酸×3个位置）
    
#     # 标签编码：将氨基酸转换为数字ID
#     aa_unique = list(set(amino_acids))
#     aa_to_id = {aa: i for i, aa in enumerate(aa_unique)}
#     y = [aa_to_id[aa] for aa in amino_acids]
    
#     # 划分训练集和测试集
#     X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
#     # 训练逻辑回归模型
#     model = LogisticRegression(max_iter=1000, random_state=42)
#     model.fit(X_train, y_train)
    
#     # 评估模型
#     y_pred = model.predict(X_test)
#     accuracy = accuracy_score(y_test, y_pred)
#     print(f"【模型训练】密码子→氨基酸预测模型准确率：{accuracy:.2f}")
    
#     return model, encoder, aa_to_id, aa_unique

# # ====================== 3. 蛋白质合成模拟核心函数 ======================
# def transcribe_dna_to_rna(dna_sequence):
#     """DNA转录为RNA（T→U）"""
#     return dna_sequence.replace('T', 'U')

# def translate_rna_to_amino_acids(rna_sequence, model, encoder, aa_to_id, aa_unique):
#     """
#     用ML模型将RNA序列翻译为氨基酸序列（从起始密码子AUG开始，到终止密码子结束）
#     """
#     # 找到起始密码子AUG的位置
#     start_idx = rna_sequence.find('AUG')
#     if start_idx == -1:
#         raise ValueError("RNA序列中未找到起始密码子AUG")
    
#     amino_acids = []
#     # 从起始密码子开始，每3个核苷酸为一个密码子
#     for i in range(start_idx, len(rna_sequence)-2, 3):
#         codon = rna_sequence[i:i+3]
#         # 编码密码子用于模型预测
#         codon_encoded = encoder.transform([list(codon)])
#         # 预测氨基酸ID并转换为名称
#         aa_id = model.predict(codon_encoded)[0]
#         aa = aa_unique[aa_id]
        
#         if aa == 'Stop':  # 遇到终止密码子，停止翻译
#             break
#         amino_acids.append(aa)
    
#     return amino_acids

# def simulate_protein_folding(amino_acids):
#     """
#     基于氨基酸理化性质模拟蛋白质初步折叠，返回折叠后的简化坐标（2D）
#     规则：疏水性氨基酸倾向于聚集在内部，带电氨基酸倾向于在外部
#     """
#     coords = [(0, 0)]  # 起始坐标
#     direction = 0  # 0:右, 1:上, 2:左, 3:下
#     step_size = 1
    
#     for aa in amino_acids[1:]:
#         # 获取当前位置
#         x, y = coords[-1]
#         # 根据氨基酸性质调整方向
#         prop = amino_acid_properties[aa]
#         if prop['hydrophobic'] == 1:
#             # 疏水性：随机改变方向（±1）
#             direction = (direction + np.random.choice([-1, 1])) % 4
#         elif prop['charge'] != 0:
#             # 带电：保持当前方向或反向
#             direction = direction if np.random.random() > 0.5 else (direction + 2) % 4
        
#         # 计算新坐标
#         if direction == 0:
#             new_coords = (x + step_size, y)
#         elif direction == 1:
#             new_coords = (x, y + step_size)
#         elif direction == 2:
#             new_coords = (x - step_size, y)
#         else:
#             new_coords = (x, y - step_size)
        
#         coords.append(new_coords)
    
#     return coords

# # ====================== 4. 评估函数 ======================
# def evaluate_translation_accuracy(rna_sequence, model, encoder, aa_to_id, aa_unique):
#     """评估ML模型翻译的准确性：对比规则翻译和模型翻译的结果"""
#     # 纯规则翻译（作为"真实值"）
#     def rule_based_translation(rna):
#         start_idx = rna.find('AUG')
#         if start_idx == -1:
#             return []
#         aa_rule = []
#         for i in range(start_idx, len(rna)-2, 3):
#             codon = rna[i:i+3]
#             aa = codon_table.get(codon, 'Unknown')
#             if aa == 'Stop':
#                 break
#             aa_rule.append(aa)
#         return aa_rule
    
#     # 规则翻译结果 vs ML模型翻译结果
#     aa_rule = rule_based_translation(rna_sequence)
#     try:
#         aa_model = translate_rna_to_amino_acids(rna_sequence, model, encoder, aa_to_id, aa_unique)
#     except ValueError:
#         aa_model = []
    
#     # 计算准确率
#     min_len = min(len(aa_rule), len(aa_model))
#     accuracy = sum([1 for i in range(min_len) if aa_rule[i] == aa_model[i]]) / min_len if min_len > 0 else 0.0
    
#     # 额外指标
#     start_codon_correct = (rna_sequence.find('AUG') != -1)
#     stop_codon_identified = ('Stop' in [codon_table.get(rna_sequence[i:i+3], '') 
#                                         for i in range(len(rna_sequence)-2)])
    
#     # 控制台输出
#     print("\n=== 翻译准确性评估 ===")
#     print(f"规则翻译的氨基酸序列：{aa_rule}")
#     print(f"ML模型翻译的氨基酸序列：{aa_model}")
#     print(f"翻译准确率：{accuracy:.4f}")
#     print(f"起始密码子定位正确：{start_codon_correct}")
#     print(f"终止密码子识别：{stop_codon_identified}")
    
#     return {
#         'translation_accuracy': accuracy,
#         'start_codon_correct': start_codon_correct,
#         'stop_codon_identified': stop_codon_identified
#     }

# def evaluate_amino_acid_composition(amino_sequence):
#     """评估氨基酸序列的组成合理性：对比真实蛋白质的统计特征"""
#     if not amino_sequence:
#         return {'hydrophobic_ratio': 0, 'charged_ratio': 0, 'length_valid': False, 'composition_valid': False}
    
#     # 计算核心指标
#     total = len(amino_sequence)
#     hydrophobic_count = sum([1 for aa in amino_sequence if amino_acid_properties[aa]['hydrophobic'] == 1])
#     charged_count = sum([1 for aa in amino_sequence if amino_acid_properties[aa]['charge'] != 0])
    
#     hydrophobic_ratio = hydrophobic_count / total
#     charged_ratio = charged_count / total
#     length_valid = 5 <= total <= 1000  # 放宽后的长度阈值
#     comp_valid = (0.3 <= hydrophobic_ratio <= 0.5) and (0.1 <= charged_ratio <= 0.3)
    
#     # 控制台输出
#     print("\n=== 氨基酸序列组成评估 ===")
#     print(f"序列长度：{total}（合理范围：5-1000）：{length_valid}")
#     print(f"疏水性氨基酸占比：{hydrophobic_ratio:.4f}（参考值：~0.4）")
#     print(f"带电氨基酸占比：{charged_ratio:.4f}（参考值：~0.2）")
#     print(f"组成分布符合真实蛋白质特征：{comp_valid}")
    
#     return {
#         'hydrophobic_ratio': hydrophobic_ratio,
#         'charged_ratio': charged_ratio,
#         'length_valid': length_valid,
#         'composition_valid': comp_valid
#     }

# def evaluate_folding_structure(coords, amino_sequence):
#     """评估蛋白质折叠结构的合理性：验证疏水核心是否形成"""
#     if len(coords) != len(amino_sequence) or len(coords) < 5:
#         return {'hydrophobic_core_ratio': 0, 'structure_valid': False, 'center_scores': []}
    
#     # 计算每个氨基酸的中心度（越小人越内部）
#     center_scores = []
#     for i, (x1, y1) in enumerate(coords):
#         dist_sum = 0
#         for j, (x2, y2) in enumerate(coords):
#             if i != j:
#                 dist_sum += np.sqrt((x1-x2)**2 + (y1-y2)**2)
#         center_scores.append(dist_sum / (len(coords)-1))
    
#     # 计算核心区域疏水性占比
#     core_size = max(1, int(len(center_scores) * 0.2))
#     core_indices = np.argsort(center_scores)[:core_size]
#     core_hydrophobic = sum([1 for i in core_indices if amino_acid_properties[amino_sequence[i]]['hydrophobic'] == 1])
#     hydrophobic_core_ratio = core_hydrophobic / core_size
#     structure_valid = hydrophobic_core_ratio >= 0.7
    
#     # 控制台输出
#     print("\n=== 蛋白质折叠结构评估 ===")
#     print(f"核心区域氨基酸数量：{core_size}")
#     print(f"核心区域疏水性氨基酸占比：{hydrophobic_core_ratio:.4f}")
#     print(f"疏水核心形成（≥70%）：{structure_valid}")
#     print(f"折叠坐标（前5个）：{coords[:5]}")  # 替代可视化的坐标输出
    
#     return {
#         'hydrophobic_core_ratio': hydrophobic_core_ratio,
#         'structure_valid': structure_valid,
#         'center_scores': center_scores
#     }

# def evaluate_sequence_homology(amino_sequence, real_protein_seq):
#     """对比模拟序列与真实蛋白质序列的同源性（以胰岛素为例）"""
#     # 氨基酸三字母→单字母映射
#     aa_code = {
#         'Phe':'F', 'Leu':'L', 'Ser':'S', 'Tyr':'Y', 'Cys':'C', 'Trp':'W',
#         'Pro':'P', 'His':'H', 'Gln':'Q', 'Arg':'R', 'Ile':'I', 'Met':'M',
#         'Thr':'T', 'Asn':'N', 'Lys':'K', 'Val':'V', 'Ala':'A', 'Asp':'D',
#         'Glu':'E', 'Gly':'G'
#     }
#     sim_seq = ''.join([aa_code.get(aa, '') for aa in amino_sequence])
#     real_seq = real_protein_seq
    
#     # 处理Biopython依赖
#     try:
#         from Bio import pairwise2
#         alignments = pairwise2.align.globalxx(sim_seq, real_seq)
#         best_align = alignments[0]
#         identity = sum([1 for a, b in zip(best_align[0], best_align[1]) if a == b]) / len(best_align[0])
#     except ImportError:
#         print("\n提示：未安装Biopython，跳过序列同源性评估（可执行 pip install biopython 安装）")
#         identity = 0.0
    
#     # 控制台输出
#     print("\n=== 序列同源性评估 ===")
#     print(f"模拟序列（单字母）：{sim_seq}")
#     print(f"真实序列（截取等长）：{real_seq[:len(sim_seq)]}")
#     print(f"序列同源性（一致性）：{identity:.4f}")
    
#     return {'homology_identity': identity}

# def calculate_comprehensive_score(eval_trans, eval_comp, eval_fold, eval_homo=None):
#     """计算综合评分（满分1.0）"""
#     score = 0
#     # 翻译准确率（权重0.4）
#     score += eval_trans['translation_accuracy'] * 0.4
#     # 氨基酸组成合理性（权重0.3）
#     comp_score = 1.0 if eval_comp['composition_valid'] else (
#         (eval_comp['hydrophobic_ratio']/0.4 + eval_comp['charged_ratio']/0.2) / 2
#     )
#     score += min(comp_score, 1.0) * 0.3
#     # 疏水核心形成率（权重0.2）
#     score += min(eval_fold['hydrophobic_core_ratio'], 1.0) * 0.2
#     # 序列同源性（可选，权重0.1）
#     if eval_homo:
#         score += min(eval_homo['homology_identity'], 1.0) * 0.1
    
#     # 控制台输出
#     print(f"\n=== 综合评估得分 ===")
#     print(f"综合评分：{score:.4f}（满分1.0，≥0.8为合格）")
#     print(f"模拟结果是否合格：{score >= 0.8}")
    
#     return score

# # ====================== 5. 主运行流程 ======================
# if __name__ == "__main__":
#     print("===== 蛋白质合成模拟开始 =====")
    
#     # 步骤1：构建并训练模型
#     model, encoder, aa_to_id, aa_unique = build_codon_amino_acid_model()
    
#     # 步骤2：输入DNA序列
#     dna_sequence = "ATGGCCGTATTTGAAGCGTACGAGTAA"
#     print(f"\n【序列输入】DNA序列：{dna_sequence}")
    
#     # 步骤3：DNA转录为RNA
#     rna_sequence = transcribe_dna_to_rna(dna_sequence)
#     print(f"【转录】RNA序列：{rna_sequence}")
    
#     # 步骤4：RNA翻译为氨基酸序列
#     try:
#         amino_acid_sequence = translate_rna_to_amino_acids(rna_sequence, model, encoder, aa_to_id, aa_unique)
#         print(f"【翻译】氨基酸序列：{amino_acid_sequence}")
#     except ValueError as e:
#         print(f"【翻译失败】{e}")
#         amino_acid_sequence = []
    
#     # 步骤5：模拟蛋白质折叠
#     if amino_acid_sequence:
#         folding_coords = simulate_protein_folding(amino_acid_sequence)
#         print(f"【折叠】蛋白质折叠坐标总数：{len(folding_coords)}")
#     else:
#         folding_coords = []
    
#     # 步骤6：全维度评估
#     eval_trans = evaluate_translation_accuracy(rna_sequence, model, encoder, aa_to_id, aa_unique)
#     eval_comp = evaluate_amino_acid_composition(amino_acid_sequence)
#     eval_fold = evaluate_folding_structure(folding_coords, amino_acid_sequence)
    
#     # 序列同源性评估（胰岛素真实序列）
#     real_insulin_seq = 'MALWMRLLPLLALLALWGPDPAAAFVNQHLCGSHLVEALYLVCGERGFFYTPKTRREAEDLQVGQVELGGGPGAGSLQPLALEGSLQKRGIVEQCCTSICSLYQLENYCN'
#     eval_homo = evaluate_sequence_homology(amino_acid_sequence, real_insulin_seq)
    
#     # 综合评分
#     comprehensive_score = calculate_comprehensive_score(eval_trans, eval_comp, eval_fold, eval_homo)
    
#     print("\n===== 蛋白质合成模拟结束 =====")