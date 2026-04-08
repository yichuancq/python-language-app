import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import OneHotEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
import os
import pickle
from functools import lru_cache
import time
import random
import warnings

# 忽略Biopython弃用警告（可选，也可以替换为新API）
warnings.filterwarnings("ignore", category=DeprecationWarning)

# ====================== 0. 全局配置 ======================
# 模型缓存路径
MODEL_CACHE_PATH = "codon_model_cache.pkl"
# 批量运行次数
RUN_TIMES = 1000
# 合格阈值（可根据需要调整）
QUALIFIED_THRESHOLD = 0.7
# 扁平化氨基酸属性字典
HYDROPHOBIC_DICT = {
    'Phe': 1, 'Leu': 1, 'Ser': 0, 'Tyr': 1, 'Cys': 1, 'Trp': 1,
    'Pro': 1, 'His': 0, 'Gln': 0, 'Arg': 0, 'Ile': 1, 'Met': 1,
    'Thr': 0, 'Asn': 0, 'Lys': 0, 'Val': 1, 'Ala': 1, 'Asp': 0,
    'Glu': 0, 'Gly': 0, 'Stop': 0
}
CHARGE_DICT = {
    'Phe': 0, 'Leu': 0, 'Ser': 0, 'Tyr': 0, 'Cys': 0, 'Trp': 0,
    'Pro': 0, 'His': 1, 'Gln': 0, 'Arg': 1, 'Ile': 0, 'Met': 0,
    'Thr': 0, 'Asn': 0, 'Lys': 1, 'Val': 0, 'Ala': 0, 'Asp': -1,
    'Glu': -1, 'Gly': 0, 'Stop': 0
}

# ====================== 1. 核心生物数据 ======================
codon_table = {
    'UUU': 'Phe', 'UUC': 'Phe', 'UUA': 'Leu', 'UUG': 'Leu',
    'UCU': 'Ser', 'UCC': 'Ser', 'UCA': 'Ser', 'UCG': 'Ser',
    'UAU': 'Tyr', 'UAC': 'Tyr', 'UAA': 'Stop', 'UAG': 'Stop',
    'UGU': 'Cys', 'UGC': 'Cys', 'UGA': 'Stop', 'UGG': 'Trp',
    'CUU': 'Leu', 'CUC': 'Leu', 'CUA': 'Leu', 'CUG': 'Leu',
    'CCU': 'Pro', 'CCC': 'Pro', 'CCA': 'Pro', 'CCG': 'Pro',
    'CAU': 'His', 'CAC': 'His', 'CAA': 'Gln', 'CAG': 'Gln',
    'CGU': 'Arg', 'CGC': 'Arg', 'CGA': 'Arg', 'CGG': 'Arg',
    'AUU': 'Ile', 'AUC': 'Ile', 'AUA': 'Ile', 'AUG': 'Met',
    'ACU': 'Thr', 'ACC': 'Thr', 'ACA': 'Thr', 'ACG': 'Thr',
    'AAU': 'Asn', 'AAC': 'Asn', 'AAA': 'Lys', 'AAG': 'Lys',
    'AGU': 'Ser', 'AGC': 'Ser', 'AGA': 'Arg', 'AGG': 'Arg',
    'GUU': 'Val', 'GUC': 'Val', 'GUA': 'Val', 'GUG': 'Val',
    'GCU': 'Ala', 'GCC': 'Ala', 'GCA': 'Ala', 'GCG': 'Ala',
    'GAU': 'Asp', 'GAC': 'Asp', 'GAA': 'Glu', 'GAG': 'Glu',
    'GGU': 'Gly', 'GGC': 'Gly', 'GGA': 'Gly', 'GGG': 'Gly'
}

# ====================== 2. 随机DNA序列生成（修复边界值问题） ======================
def generate_random_dna(min_length=21, max_length=60):
    """
    生成随机DNA序列（长度为3的倍数，确保密码子完整）
    确保包含起始密码子ATG，随机包含终止密码子（TAA/TAG/TGA）
    修复：增加边界判断，避免randint空范围异常
    """
    bases = ['A', 'T', 'C', 'G']
    # 长度为3的倍数，范围21-60（7-20个密码子）
    length = random.randint(min_length//3, max_length//3) * 3
    dna = ''.join(random.choice(bases) for _ in range(length))
    
    # 确保包含起始密码子ATG（避免翻译失败）
    if 'ATG' not in dna:
        insert_pos = random.randint(0, length-3)
        dna = dna[:insert_pos] + 'ATG' + dna[insert_pos+3:]
    
    # 随机插入终止密码子（10%概率），增加序列多样性
    if random.random() < 0.1:
        stop_codons_dna = ['TAA', 'TAG', 'TGA']
        stop_codon = random.choice(stop_codons_dna)
        # 终止密码子插入在起始密码子之后
        start_pos = dna.find('ATG')
        # 修复核心：增加边界判断，确保插入范围有效
        min_insert_pos = start_pos + 6
        max_insert_pos = length - 3
        # 只有当最小插入位置 <= 最大插入位置时，才执行插入
        if min_insert_pos <= max_insert_pos:
            insert_pos = random.randint(min_insert_pos, max_insert_pos)
            dna = dna[:insert_pos] + stop_codon + dna[insert_pos+3:]
        # 否则跳过终止密码子插入，避免异常
    
    return dna

# ====================== 3. 模型构建与缓存 ======================
@lru_cache(maxsize=1)
def build_codon_amino_acid_model():
    if os.path.exists(MODEL_CACHE_PATH):
        with open(MODEL_CACHE_PATH, 'rb') as f:
            model, encoder, aa_to_id, aa_unique = pickle.load(f)
        print(f"【模型加载】从缓存加载模型，跳过训练")
        return model, encoder, aa_to_id, aa_unique
    
    codons = list(codon_table.keys())
    amino_acids = list(codon_table.values())
    
    codon_chars = np.array([list(codon) for codon in codons])
    encoder = OneHotEncoder(sparse_output=False, categories='auto')
    X = encoder.fit_transform(codon_chars)
    
    aa_unique = list(set(amino_acids))
    aa_to_id = {aa: i for i, aa in enumerate(aa_unique)}
    y = np.array([aa_to_id[aa] for aa in amino_acids])
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    
    model = LogisticRegression(
        max_iter=500,
        random_state=42,
        n_jobs=-1
    )
    model.fit(X_train, y_train)
    
    y_pred = model.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    print(f"【模型训练】密码子→氨基酸预测模型准确率：{accuracy:.2f}")
    
    with open(MODEL_CACHE_PATH, 'wb') as f:
        pickle.dump((model, encoder, aa_to_id, aa_unique), f)
    
    return model, encoder, aa_to_id, aa_unique

# ====================== 4. 核心模拟函数（增强随机性） ======================
def transcribe_dna_to_rna(dna_sequence):
    return dna_sequence.replace('T', 'U')

def translate_rna_to_amino_acids(rna_sequence, model, encoder, aa_to_id, aa_unique):
    start_idx = rna_sequence.find('AUG')
    if start_idx == -1:
        raise ValueError("RNA序列中未找到起始密码子AUG")
    
    codons = []
    for i in range(start_idx, len(rna_sequence)-2, 3):
        codon = rna_sequence[i:i+3]
        codons.append(codon)
        if codon_table.get(codon) == 'Stop':
            break
    
    if not codons:
        return []
    
    codon_chars = np.array([list(c) for c in codons])
    codon_encoded = encoder.transform(codon_chars)
    
    aa_ids = model.predict(codon_encoded)
    amino_acids = [aa_unique[id] for id in aa_ids if aa_unique[id] != 'Stop']
    
    return amino_acids

def simulate_protein_folding(amino_acids):
    """增强随机性的折叠模拟函数"""
    if not amino_acids:
        return []
    
    # 每次调用重置随机种子，确保随机性
    np.random.seed(None)
    random.seed(None)
    
    coords = np.zeros((len(amino_acids), 2), dtype=np.int32)
    direction = random.randint(0, 3)  # 随机初始方向
    step_size = 1
    
    for i in range(1, len(amino_acids)):
        aa = amino_acids[i]
        is_hydrophobic = HYDROPHOBIC_DICT[aa]
        charge = CHARGE_DICT[aa]
        
        # 增强方向调整的随机性
        if is_hydrophobic:
            # 疏水性氨基酸：随机调整方向（-2/-1/1/2）
            direction = (direction + random.choice([-2, -1, 1, 2])) % 4
        elif charge != 0:
            # 带电氨基酸：更高概率调整方向
            direction = direction if np.random.random() > 0.3 else (direction + 2) % 4
        else:
            # 中性氨基酸：小概率随机调整方向
            if np.random.random() > 0.8:
                direction = (direction + random.choice([-1, 1])) % 4
        
        # 计算新坐标
        x_prev, y_prev = coords[i-1]
        if direction == 0:
            coords[i] = [x_prev + step_size, y_prev]
        elif direction == 1:
            coords[i] = [x_prev, y_prev + step_size]
        elif direction == 2:
            coords[i] = [x_prev - step_size, y_prev]
        else:
            coords[i] = [x_prev, y_prev - step_size]
    
    return coords.tolist()

def simulate_protein_merging(protein_list, simulation_id):
    """
    模拟关键蛋白质合并过程
    :param protein_list: 待合并的蛋白质列表（每个元素包含氨基酸序列和折叠坐标）
    :param simulation_id: 模拟编号，用于日志标识
    :return: 合并后的蛋白质信息 + 合并过程日志
    """
    merge_log = []
    merge_log.append(f"【蛋白质合并-{simulation_id}】开始合并过程，待合并蛋白质数量：{len(protein_list)}")
    
    # 过滤无效蛋白质（空序列或坐标）
    valid_proteins = []
    for idx, (aa_seq, coords) in enumerate(protein_list):
        if len(aa_seq) > 0 and len(coords) == len(aa_seq):
            valid_proteins.append((aa_seq, coords))
            merge_log.append(f"【蛋白质合并-{simulation_id}】蛋白质{idx+1}有效，氨基酸长度：{len(aa_seq)}")
        else:
            merge_log.append(f"【蛋白质合并-{simulation_id}】蛋白质{idx+1}无效，跳过合并")
    
    if len(valid_proteins) < 2:
        merge_log.append(f"【蛋白质合并-{simulation_id}】有效蛋白质数量不足（<2），合并失败")
        return None, merge_log
    
    # 模拟合并逻辑：基于疏水核心匹配度选择合并伙伴
    merge_log.append(f"【蛋白质合并-{simulation_id}】开始计算蛋白质间匹配度（共{len(valid_proteins)}个有效蛋白）")
    
    # 计算每个蛋白质的疏水核心特征
    protein_features = []
    for idx, (aa_seq, coords) in enumerate(valid_proteins):
        # 计算疏水核心
        core_size = max(1, int(len(aa_seq) * 0.2))
        coords_arr = np.array(coords)
        dist_matrix = np.sqrt(np.sum((coords_arr[:, np.newaxis] - coords_arr) ** 2, axis=-1))
        np.fill_diagonal(dist_matrix, np.inf)
        center_scores = np.sum(dist_matrix, axis=1)
        core_indices = np.argsort(center_scores)[:core_size]
        core_hydrophobic = [HYDROPHOBIC_DICT[aa_seq[i]] for i in core_indices]
        core_charge = [CHARGE_DICT[aa_seq[i]] for i in core_indices]
        
        feature = {
            'hydrophobic_core_ratio': np.mean(core_hydrophobic),
            'charge_core_mean': np.mean(core_charge),
            'center_pos': coords_arr[np.argmin(center_scores)]
        }
        protein_features.append(feature)
        merge_log.append(f"【蛋白质合并-{simulation_id}】蛋白质{idx+1}特征 - 疏水核心占比：{feature['hydrophobic_core_ratio']:.3f}，核心电荷均值：{feature['charge_core_mean']:.3f}")
    
    # 选择匹配度最高的两个蛋白质进行合并
    best_match_idx = (0, 1)
    best_match_score = 0
    for i in range(len(valid_proteins)):
        for j in range(i+1, len(valid_proteins)):
            # 计算匹配度：疏水核心相似度 + 电荷互补性
            hydro_sim = 1 - abs(protein_features[i]['hydrophobic_core_ratio'] - protein_features[j]['hydrophobic_core_ratio'])
            charge_comp = 1 / (1 + abs(protein_features[i]['charge_core_mean'] + protein_features[j]['charge_core_mean']))
            match_score = (hydro_sim * 0.7) + (charge_comp * 0.3)
            
            if match_score > best_match_score:
                best_match_score = match_score
                best_match_idx = (i, j)
    
    p1_idx, p2_idx = best_match_idx
    p1_aa, p1_coords = valid_proteins[p1_idx]
    p2_aa, p2_coords = valid_proteins[p2_idx]
    
    merge_log.append(f"【蛋白质合并-{simulation_id}】最佳匹配对：蛋白质{p1_idx+1} ↔ 蛋白质{p2_idx+1}，匹配度：{best_match_score:.3f}")
    
    # 模拟合并：拼接氨基酸序列，调整坐标
    merged_aa = p1_aa + p2_aa
    p1_coords_arr = np.array(p1_coords)
    p2_coords_arr = np.array(p2_coords)
    
    # 调整第二个蛋白质的坐标，使其中心与第一个蛋白质的核心对齐
    p1_center = protein_features[p1_idx]['center_pos']
    p2_center = protein_features[p2_idx]['center_pos']
    offset = p1_center - p2_center + np.array([len(p1_aa), 0])  # 沿x轴偏移避免重叠
    merged_coords = np.vstack([p1_coords_arr, p2_coords_arr + offset])
    
    merge_log.append(f"【蛋白质合并-{simulation_id}】合并完成 - 原蛋白1长度：{len(p1_aa)}，原蛋白2长度：{len(p2_aa)}，合并后长度：{len(merged_aa)}")
    merge_log.append(f"【蛋白质合并-{simulation_id}】坐标调整偏移量：x={offset[0]}, y={offset[1]}")
    
    merged_protein = {
        'amino_acid_sequence': merged_aa,
        'folding_coords': merged_coords.tolist(),
        'merged_from': [p1_idx+1, p2_idx+1],
        'match_score': best_match_score
    }
    
    return merged_protein, merge_log

# ====================== 5. 评估函数 ======================
def evaluate_translation_accuracy(rna_sequence, model, encoder, aa_to_id, aa_unique, pred_aa_seq):
    def rule_based_translation(rna):
        start_idx = rna.find('AUG')
        if start_idx == -1:
            return []
        aa_rule = []
        for i in range(start_idx, len(rna)-2, 3):
            codon = rna[i:i+3]
            aa = codon_table.get(codon, 'Unknown')
            if aa == 'Stop':
                break
            aa_rule.append(aa)
        return aa_rule
    
    aa_rule = rule_based_translation(rna_sequence)
    aa_model = pred_aa_seq
    
    min_len = min(len(aa_rule), len(aa_model))
    if min_len == 0:
        accuracy = 0.0
    else:
        rule_arr = np.array(aa_rule[:min_len])
        model_arr = np.array(aa_model[:min_len])
        accuracy = np.sum(rule_arr == model_arr) / min_len
    
    start_codon_correct = 'AUG' in rna_sequence
    stop_codon_identified = any([codon_table.get(rna_sequence[i:i+3]) == 'Stop' 
                                for i in range(len(rna_sequence)-2)])
    
    return {
        'translation_accuracy': accuracy,
        'start_codon_correct': start_codon_correct,
        'stop_codon_identified': stop_codon_identified
    }

def evaluate_amino_acid_composition(amino_sequence):
    if not amino_sequence:
        return {'hydrophobic_ratio': 0, 'charged_ratio': 0, 'length_valid': False, 'composition_valid': False}
    
    aa_arr = np.array(amino_sequence)
    total = len(aa_arr)
    hydrophobic_count = np.sum([HYDROPHOBIC_DICT[aa] for aa in aa_arr])
    charged_count = np.sum([1 for aa in aa_arr if CHARGE_DICT[aa] != 0])
    
    hydrophobic_ratio = hydrophobic_count / total
    charged_ratio = charged_count / total
    length_valid = 5 <= total <= 1000
    comp_valid = (0.3 <= hydrophobic_ratio <= 0.5) and (0.1 <= charged_ratio <= 0.3)
    
    return {
        'hydrophobic_ratio': hydrophobic_ratio,
        'charged_ratio': charged_ratio,
        'length_valid': length_valid,
        'composition_valid': comp_valid
    }

def evaluate_folding_structure(coords, amino_sequence):
    if len(coords) != len(amino_sequence) or len(coords) < 5:
        return {'hydrophobic_core_ratio': 0, 'structure_valid': False, 'center_scores': []}
    
    coords_arr = np.array(coords, dtype=np.float32)
    diff = coords_arr[:, np.newaxis, :] - coords_arr[np.newaxis, :, :]
    dist_matrix = np.sqrt(np.sum(diff**2, axis=-1))
    np.fill_diagonal(dist_matrix, 0)
    center_scores = np.sum(dist_matrix, axis=1) / (len(coords_arr)-1)
    
    core_size = max(1, int(len(center_scores) * 0.2))
    core_indices = np.argsort(center_scores)[:core_size]
    core_hydrophobic = np.sum([HYDROPHOBIC_DICT[amino_sequence[i]] for i in core_indices])
    hydrophobic_core_ratio = core_hydrophobic / core_size
    structure_valid = hydrophobic_core_ratio >= 0.7
    
    return {
        'hydrophobic_core_ratio': hydrophobic_core_ratio,
        'structure_valid': structure_valid,
        'center_scores': center_scores.tolist()
    }

def evaluate_sequence_homology(amino_sequence, real_protein_seq):
    """
    评估序列同源性（替换为新的Biopython API，避免弃用警告）
    """
    aa_code = {
        'Phe':'F', 'Leu':'L', 'Ser':'S', 'Tyr':'Y', 'Cys':'C', 'Trp':'W',
        'Pro':'P', 'His':'H', 'Gln':'Q', 'Arg':'R', 'Ile':'I', 'Met':'M',
        'Thr':'T', 'Asn':'N', 'Lys':'K', 'Val':'V', 'Ala':'A', 'Asp':'D',
        'Glu':'E', 'Gly':'G'
    }
    sim_seq = ''.join([aa_code.get(aa, '') for aa in amino_sequence])
    real_seq = real_protein_seq
    
    # 空序列直接返回0
    if len(sim_seq) == 0 or len(real_seq) == 0:
        return {'homology_identity': 0.0}
    
    try:
        # 使用新的Biopython API（推荐）
        from Bio.Align import PairwiseAligner
        aligner = PairwiseAligner()
        aligner.mode = 'global'
        alignments = aligner.align(sim_seq, real_seq)
        best_align = alignments[0]
        
        # 计算一致性
        match_count = sum(1 for a, b in zip(best_align[0], best_align[1]) if a == b and a != '-')
        identity = match_count / max(len(sim_seq), len(real_seq))
        
    except ImportError:
        # 备用方案：如果没有安装新版本Biopython，使用简单的序列比对
        min_len = min(len(sim_seq), len(real_seq))
        match_count = sum(1 for a, b in zip(sim_seq[:min_len], real_seq[:min_len]) if a == b)
        identity = match_count / min_len
    
    return {'homology_identity': identity}

def calculate_comprehensive_score(eval_trans, eval_comp, eval_fold, eval_homo=None):
    """
    计算综合评分，使用可配置的合格阈值
    修复：增加参数默认值和空值判断，避免KeyError
    """
    # 初始化默认值，防止传入空字典
    trans_acc = eval_trans.get('translation_accuracy', 0.0)
    comp_valid = eval_comp.get('composition_valid', False)
    hydro_ratio = eval_comp.get('hydrophobic_ratio', 0.0)
    charge_ratio = eval_comp.get('charged_ratio', 0.0)
    hydro_core_ratio = eval_fold.get('hydrophobic_core_ratio', 0.0)
    homo_identity = eval_homo.get('homology_identity', 0.0) if eval_homo else 0.0
    
    # 翻译准确率（权重0.4）
    score = trans_acc * 0.4
    
    # 氨基酸组成合理性（权重0.3）
    comp_score = 1.0 if comp_valid else ((hydro_ratio/0.4 + charge_ratio/0.2) / 2)
    score += min(comp_score, 1.0) * 0.3
    
    # 疏水核心形成率（权重0.2）
    score += min(hydro_core_ratio, 1.0) * 0.2
    
    # 序列同源性（权重0.1）
    score += min(homo_identity, 1.0) * 0.1
    
    # 使用全局配置的合格阈值
    is_qualified = score >= QUALIFIED_THRESHOLD
    return score, is_qualified

# ====================== 6. 单次模拟执行函数 ======================
def run_single_simulation(model, encoder, aa_to_id, aa_unique, simulation_id):
    """执行单次模拟（使用随机DNA序列）"""
    # 初始化合并成功标记
    merge_success = False
    merge_bonus = 0.0
    
    # 生成随机DNA序列
    dna_sequence = generate_random_dna()
    print(f"【第{simulation_id}次模拟】生成DNA序列：{dna_sequence[:30]}...（长度：{len(dna_sequence)}）")
    
    # 转录
    rna_sequence = transcribe_dna_to_rna(dna_sequence)
    print(f"【第{simulation_id}次模拟】转录完成，RNA序列：{rna_sequence[:30]}...")
    
    # 翻译
    try:
        amino_acid_sequence = translate_rna_to_amino_acids(rna_sequence, model, encoder, aa_to_id, aa_unique)
        print(f"【第{simulation_id}次模拟】翻译完成，氨基酸序列长度：{len(amino_acid_sequence)}")
    except ValueError as e:
        amino_acid_sequence = []
        print(f"【第{simulation_id}次模拟】翻译失败：{str(e)}")
    
    # 折叠
    if amino_acid_sequence:
        folding_coords = simulate_protein_folding(amino_acid_sequence)
        print(f"【第{simulation_id}次模拟】折叠完成，坐标点数：{len(folding_coords)}")
    else:
        folding_coords = []
        print(f"【第{simulation_id}次模拟】无有效氨基酸序列，跳过折叠")
    
    # 模拟蛋白质合并（生成2-3个蛋白质进行合并）
    protein_list = [(amino_acid_sequence, folding_coords)]
    # 额外生成1-2个随机蛋白质用于合并
    for _ in range(random.randint(1, 2)):
        temp_dna = generate_random_dna()
        temp_rna = transcribe_dna_to_rna(temp_dna)
        try:
            temp_aa = translate_rna_to_amino_acids(temp_rna, model, encoder, aa_to_id, aa_unique)
            temp_coords = simulate_protein_folding(temp_aa)
            protein_list.append((temp_aa, temp_coords))
        except:
            protein_list.append(([], []))
    
    # 执行蛋白质合并并打印日志
    merged_protein, merge_log = simulate_protein_merging(protein_list, simulation_id)
    # 打印合并日志
    for log in merge_log:
        print(log)
    
    # 评估
    eval_trans = evaluate_translation_accuracy(rna_sequence, model, encoder, aa_to_id, aa_unique, amino_acid_sequence)
    eval_comp = evaluate_amino_acid_composition(amino_acid_sequence)
    eval_fold = evaluate_folding_structure(folding_coords, amino_acid_sequence)
    # 胰岛素真实序列
    real_insulin_seq = 'MALWMRLLPLLALLALWGPDPAAAFVNQHLCGSHLVEALYLVCGERGFFYTPKTRREAEDLQVGQVELGGGPGAGSLQPLALEGSLQKRGIVEQCCTSICSLYQLENYCN'
    eval_homo = evaluate_sequence_homology(amino_acid_sequence, real_insulin_seq)
    
    # 计算综合评分
    score, is_qualified = calculate_comprehensive_score(eval_trans, eval_comp, eval_fold, eval_homo)
    
    # 补充合并结果到评分
    if merged_protein:
        merge_success = True
        merge_bonus = min(merged_protein['match_score'], 0.2)  # 合并匹配度加分（最高0.2）
        score = min(score + merge_bonus, 1.0)  # 总分不超过1.0
        is_qualified = score >= QUALIFIED_THRESHOLD
        print(f"【第{simulation_id}次模拟】合并成功，匹配度加分：{merge_bonus:.4f}，加分后总分：{score:.4f}")
    
    return score, is_qualified, merge_success

# ====================== 7. 批量运行主函数 ======================
def run_batch_simulation(run_times=1000):
    """批量运行模拟，打印每次结果并统计"""
    # 初始化模型（仅一次）
    model, encoder, aa_to_id, aa_unique = build_codon_amino_acid_model()
    
    print(f"\n===== 开始批量运行模拟（共{run_times}次，合格阈值：{QUALIFIED_THRESHOLD}） =====")
    start_total_time = time.time()
    
    # 存储结果
    all_scores = []
    qualified_count = 0
    merge_success_count = 0  # 统计合并成功次数
    
    # 循环执行
    for i in range(run_times):
        print(f"\n{'='*80}")
        # 修复：接收合并成功标记
        score, is_qualified, merge_success = run_single_simulation(model, encoder, aa_to_id, aa_unique, i+1)
        
        # 记录结果
        all_scores.append(score)
        if is_qualified:
            qualified_count += 1
        
        # 统计合并成功次数（直接使用返回的标记）
        if merge_success:
            merge_success_count += 1
        
        # 打印单次结果
        print(f"\n【第{i+1}次模拟】=== 综合评估得分 ===")
        print(f"综合评分：{score:.4f}（满分1.0，≥{QUALIFIED_THRESHOLD}为合格）")
        print(f"模拟结果是否合格：{is_qualified}")
        print("-" * 60)
    
    # 统计汇总
    avg_score = np.mean(all_scores)
    std_score = np.std(all_scores)
    max_score = np.max(all_scores)
    min_score = np.min(all_scores)
    qualified_rate = qualified_count / run_times
    merge_success_rate = merge_success_count / run_times
    
    total_time = time.time() - start_total_time
    
    # 打印汇总
    print(f"\n===== 批量模拟完成（共{run_times}次） =====")
    print(f"平均综合评分：{avg_score:.4f}")
    print(f"评分标准差：{std_score:.4f}（越小越稳定）")
    print(f"最高评分：{max_score:.4f} | 最低评分：{min_score:.4f}")
    print(f"合格次数：{qualified_count} | 合格率：{qualified_rate:.2%}")
    print(f"蛋白质合并成功次数：{merge_success_count} | 合并成功率：{merge_success_rate:.2%}")
    print(f"总运行时间：{total_time:.2f}秒 | 单次平均耗时：{total_time/run_times:.4f}秒")

# ====================== 8. 程序入口 ======================
if __name__ == "__main__":
    # 运行批量模拟
    run_batch_simulation(RUN_TIMES)
    
    # 可选：清理模型缓存（如需重新训练）
    # if os.path.exists(MODEL_CACHE_PATH):
    #     os.remove(MODEL_CACHE_PATH)