import numpy as np
import pandas as pd
import os
import pickle
from functools import lru_cache
import time
import random
import warnings

# 忽略Biopython弃用警告
warnings.filterwarnings("ignore", category=DeprecationWarning)

# ====================== 0. 全局配置 ======================
# 模型缓存路径（已移除机器学习模型，改为精准翻译）
MODEL_CACHE_PATH = "codon_model_cache.pkl"
# 批量运行次数
RUN_TIMES = 100  # 建议先小批量测试，可改回1000
# 合格阈值（可根据需要调整）
QUALIFIED_THRESHOLD = 0.7
# 细胞环境参数（人体细胞默认值）
DEFAULT_TEMPERATURE = 37.0  # 摄氏度
DEFAULT_PH = 7.4            # 生理pH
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

# ====================== 1. 核心生物数据（增强版） ======================
# 标准密码子表（精准映射，无预测误差）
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

# tRNA摆动配对规则（真实生物学）
WOBBLE_PAIRING = {
    'U': ['A', 'G'],  # 反密码子U可配对密码子A/G
    'G': ['C', 'U'],  # 反密码子G可配对密码子C/U
    'I': ['A', 'C', 'U'],  # 次黄嘌呤I可配对A/C/U
    'A': ['U'],
    'C': ['G']
}

# 人类密码子偏好性表（真实数据简化版）
CODON_BIAS_HUMAN = {
    'Phe': {'UUU': 0.57, 'UUC': 0.43},
    'Leu': {'UUA': 0.07, 'UUG': 0.13, 'CUU': 0.14, 'CUC': 0.20, 'CUA': 0.06, 'CUG': 0.40},
    'Ser': {'UCU': 0.19, 'UCC': 0.22, 'UCA': 0.15, 'UCG': 0.05, 'AGU': 0.15, 'AGC': 0.24},
    'Tyr': {'UAU': 0.54, 'UAC': 0.46},
    'Cys': {'UGU': 0.5, 'UGC': 0.5},  # 修复此处的语法错误
    'Trp': {'UGG': 1.0},
    'Pro': {'CCU': 0.20, 'CCC': 0.26, 'CCA': 0.28, 'CCG': 0.26},
    'His': {'CAU': 0.57, 'CAC': 0.43},
    'Gln': {'CAA': 0.27, 'CAG': 0.73},
    'Arg': {'CGU': 0.08, 'CGC': 0.18, 'CGA': 0.07, 'CGG': 0.10, 'AGA': 0.25, 'AGG': 0.32},
    'Ile': {'AUU': 0.46, 'AUC': 0.47, 'AUA': 0.07},
    'Met': {'AUG': 1.0},
    'Thr': {'ACU': 0.25, 'ACC': 0.36, 'ACA': 0.21, 'ACG': 0.18},
    'Asn': {'AAU': 0.59, 'AAC': 0.41},
    'Lys': {'AAA': 0.42, 'AAG': 0.58},
    'Val': {'GUU': 0.26, 'GUC': 0.23, 'GUA': 0.22, 'GUG': 0.29},
    'Ala': {'GCU': 0.27, 'GCC': 0.41, 'GCA': 0.22, 'GCG': 0.10},
    'Asp': {'GAU': 0.62, 'GAC': 0.38},
    'Glu': {'GAA': 0.43, 'GAG': 0.57},
    'Gly': {'GGU': 0.18, 'GGC': 0.34, 'GGA': 0.25, 'GGG': 0.23},
    'Stop': {'UAA': 0.61, 'UAG': 0.07, 'UGA': 0.32}
}

# ====================== 2. DNA序列生成（增强版：密码子偏好性） ======================
def generate_dna_with_codon_bias(min_length=21, max_length=60, species='human'):
    """
    生成符合物种密码子偏好性的DNA序列（更接近真实生物序列）
    :param min_length: 最小长度（3的倍数）
    :param max_length: 最大长度（3的倍数）
    :param species: 物种（目前仅支持human）
    :return: 符合密码子偏好性的DNA序列
    """
    bases = ['A', 'T', 'C', 'G']
    # 确保长度为3的倍数
    codon_num = random.randint(min_length//3, max_length//3)
    length = codon_num * 3
    
    # 步骤1：随机生成氨基酸序列（排除Stop）
    valid_aas = [aa for aa in HYDROPHOBIC_DICT.keys() if aa != 'Stop']
    aa_sequence = [random.choice(valid_aas) for _ in range(codon_num)]
    
    # 步骤2：按物种密码子偏好性反向生成DNA
    dna_sequence = ''
    for aa in aa_sequence:
        if aa not in CODON_BIAS_HUMAN:
            # 无偏好性数据时随机选择同义密码子
            codons = [k for k, v in codon_table.items() if v == aa]
            codon = random.choice(codons)
        else:
            # 按偏好性概率选择密码子
            codon_probs = CODON_BIAS_HUMAN[aa]
            codons = list(codon_probs.keys())
            probs = list(codon_probs.values())
            codon = np.random.choice(codons, p=probs)
        # 转换为DNA（U→T）
        dna_codon = codon.replace('U', 'T')
        dna_sequence += dna_codon
    
    # 步骤3：确保起始密码子ATG存在（真实编码序列必需）
    if 'ATG' not in dna_sequence:
        insert_pos = random.randint(0, length-3)
        dna_sequence = dna_sequence[:insert_pos] + 'ATG' + dna_sequence[insert_pos+3:]
    
    # 步骤4：随机插入终止密码子（10%概率）
    if random.random() < 0.1:
        stop_codons_dna = ['TAA', 'TAG', 'TGA']
        stop_codon = random.choice(stop_codons_dna)
        start_pos = dna_sequence.find('ATG')
        min_insert_pos = start_pos + 6
        max_insert_pos = len(dna_sequence) - 3
        if min_insert_pos <= max_insert_pos:
            insert_pos = random.randint(min_insert_pos, max_insert_pos)
            dna_sequence = dna_sequence[:insert_pos] + stop_codon + dna_sequence[insert_pos+3:]
    
    return dna_sequence

# ====================== 3. 转录与mRNA加工（增强版） ======================
def transcribe_dna_to_rna(dna_sequence):
    """DNA转录为RNA（T→U）"""
    return dna_sequence.replace('T', 'U')

def process_mrna(rna_sequence, is_eukaryote=True):
    """
    模拟mRNA转录后修饰（真核/原核差异）
    :param rna_sequence: 原始RNA序列
    :param is_eukaryote: 是否真核生物（人类为真核）
    :return: 加工后的成熟mRNA
    """
    if not is_eukaryote:
        # 原核生物：添加SD序列（核糖体结合位点，位于AUG上游）
        sd_sequence = "AGGAGGU"
        aug_pos = rna_sequence.find('AUG')
        if aug_pos > 6:
            rna_sequence = rna_sequence[:aug_pos-6] + sd_sequence + rna_sequence[aug_pos-6:]
        return rna_sequence
    
    # 真核生物（人类）：5'加帽 + 3'加polyA尾（真实mRNA必需修饰）
    # 1. 5'加帽（7-甲基鸟嘌呤帽结构）
    capped_rna = "m7Gppp" + rna_sequence
    
    # 2. 3'加polyA尾（长度50-200个A，真实范围）
    stop_pos = -1
    for i in range(len(capped_rna)-2):
        codon = capped_rna[i:i+3]
        if codon_table.get(codon) == 'Stop':
            stop_pos = i + 3
            break
    if stop_pos != -1:
        polyA_length = random.randint(50, 200)
        processed_rna = capped_rna[:stop_pos] + 'A'*polyA_length
    else:
        # 无终止密码子时默认加尾
        polyA_length = random.randint(80, 150)
        processed_rna = capped_rna + 'A'*polyA_length
    
    return processed_rna

# ====================== 4. 翻译（精准版：无预测误差） ======================
def translate_rna_to_amino_acids_accurate(rna_sequence):
    """
    精准翻译mRNA为氨基酸序列（基于密码子表，模拟核糖体翻译）
    :param rna_sequence: 成熟mRNA序列
    :return: 氨基酸序列
    :raises ValueError: 无起始密码子AUG
    """
    # 移除mRNA修饰部分（帽结构和polyA尾）
    clean_rna = rna_sequence.replace("m7Gppp", "")
    clean_rna = clean_rna.rstrip('A')  # 移除polyA尾
    
    # 找到起始密码子AUG（翻译起点）
    start_idx = clean_rna.find('AUG')
    if start_idx == -1:
        raise ValueError("RNA序列中未找到起始密码子AUG，无法启动翻译")
    
    # 从AUG开始，按3个碱基/密码子翻译，直到终止密码子
    aa_sequence = []
    for i in range(start_idx, len(clean_rna)-2, 3):
        codon = clean_rna[i:i+3]
        aa = codon_table.get(codon, 'Unknown')
        if aa == 'Stop':
            break  # 终止密码子终止翻译
        if aa != 'Unknown':
            aa_sequence.append(aa)
    
    return aa_sequence

# ====================== 5. 蛋白质折叠（3D版：能量驱动） ======================
def simulate_protein_folding_3d(amino_acids, temperature=DEFAULT_TEMPERATURE, ph=DEFAULT_PH):
    """
    3D蛋白质折叠模拟（基于自由能最小化，模拟真实物理化学规则）
    :param amino_acids: 氨基酸序列
    :param temperature: 细胞温度（影响折叠错误率）
    :param ph: 细胞pH（影响电荷相互作用）
    :return: 3D折叠坐标, 总自由能, 折叠错误率
    """
    if not amino_acids:
        return [], 0.0, 0.0
    
    # 初始化3D坐标（x,y,z）
    coords = np.zeros((len(amino_acids), 3), dtype=np.float32)
    total_energy = 0.0  # 折叠自由能（越低越稳定）
    step_size = 1.0
    
    # 温度相关的折叠错误率（生理温度37℃错误率最低）
    temp_error_rate = max(0.0, min(0.3, (temperature - 37) * 0.02))  # 0-30%错误率
    # pH相关的电荷作用因子（偏离7.4则电荷作用减弱）
    ph_charge_factor = max(0.5, 1 - abs(ph - 7.4) * 0.1)
    
    for i in range(1, len(amino_acids)):
        aa = amino_acids[i]
        is_hydrophobic = HYDROPHOBIC_DICT[aa]
        charge = CHARGE_DICT[aa] * ph_charge_factor  # pH调整后的电荷
        
        # 计算当前位置的近邻氨基酸（距离<3Å）
        neighbor_coords = coords[:i]
        distances = np.sqrt(np.sum((neighbor_coords - coords[i-1])**2, axis=1))
        close_neighbors_idx = np.where(distances < 3)[0]
        close_neighbors = neighbor_coords[close_neighbors_idx]
        
        # 计算能量贡献（自由能最小化是折叠的核心驱动力）
        # 1. 疏水作用：疏水氨基酸在内侧（近邻多）能量更低
        hydrophobic_energy = -1.0 * is_hydrophobic * len(close_neighbors)
        # 2. 电荷相互作用：异种电荷吸引（能量低），同种电荷排斥（能量高）
        charge_energy = sum([charge * CHARGE_DICT[amino_acids[j]] * ph_charge_factor 
                           for j in close_neighbors_idx])
        # 3. 总能量（越低越稳定）
        current_energy = hydrophobic_energy + charge_energy
        total_energy += current_energy
        
        # 选择能量最低的方向（6个3D方向：上下前后左右）
        possible_directions = list(range(6))
        possible_energies = []
        
        for d in possible_directions:
            new_coords = coords[i-1].copy()
            # 6个3D方向的坐标偏移
            if d == 0: new_coords[0] += step_size  # +x
            elif d == 1: new_coords[0] -= step_size  # -x
            elif d == 2: new_coords[1] += step_size  # +y
            elif d == 3: new_coords[1] -= step_size  # -y
            elif d == 4: new_coords[2] += step_size  # +z
            elif d == 5: new_coords[2] -= step_size  # -z
            
            # 计算该方向的能量
            new_distances = np.sqrt(np.sum((neighbor_coords - new_coords)**2, axis=1))
            new_close_idx = np.where(new_distances < 3)[0]
            
            new_hydrophobic_energy = -1.0 * is_hydrophobic * len(new_close_idx)
            new_charge_energy = sum([charge * CHARGE_DICT[amino_acids[j]] * ph_charge_factor 
                                   for j in new_close_idx])
            possible_energies.append(new_hydrophobic_energy + new_charge_energy)
        
        # 选择能量最低的方向（真实折叠趋向于能量最小）
        best_direction = possible_directions[np.argmin(possible_energies)]
        
        # 引入随机错误（温度相关）
        if random.random() < temp_error_rate:
            best_direction = random.choice(possible_directions)
        
        # 更新当前氨基酸的3D坐标
        x_prev, y_prev, z_prev = coords[i-1]
        if best_direction == 0: coords[i] = [x_prev + step_size, y_prev, z_prev]
        elif best_direction == 1: coords[i] = [x_prev - step_size, y_prev, z_prev]
        elif best_direction == 2: coords[i] = [x_prev, y_prev + step_size, z_prev]
        elif best_direction == 3: coords[i] = [x_prev, y_prev - step_size, z_prev]
        elif best_direction == 4: coords[i] = [x_prev, y_prev, z_prev + step_size]
        else: coords[i] = [x_prev, y_prev, z_prev - step_size]
    
    # 计算折叠错误率（坐标重叠数/总氨基酸数）
    unique_coords = [tuple(coord) for coord in coords]
    overlap_count = len(unique_coords) - len(set(unique_coords))
    fold_error_rate = overlap_count / len(amino_acids)
    
    return coords.tolist(), total_energy, fold_error_rate

# ====================== 6. 翻译后修饰（PTM） ======================
def simulate_post_translational_modification(amino_acids, coords):
    """
    模拟翻译后修饰（真实蛋白质功能的关键步骤）
    包含：磷酸化、糖基化、肽链剪切（如胰岛素前体）
    """
    modified_aa = amino_acids.copy()
    modification_log = []
    modified_coords = coords.copy()
    
    # 1. 磷酸化（Ser/Thr/Tyr残基，20%概率）
    phosphorylation_sites = [i for i, aa in enumerate(modified_aa) if aa in ['Ser', 'Thr', 'Tyr']]
    for site in phosphorylation_sites:
        if random.random() < 0.2:
            modified_aa[site] = f"{modified_aa[site]}-P"
            modification_log.append(f"位点{site}：{modified_aa[site].split('-')[0]}磷酸化")
    
    # 2. N-糖基化（Asn残基，10%概率）
    glycosylation_sites = [i for i, aa in enumerate(modified_aa) if aa == 'Asn']
    for site in glycosylation_sites:
        if random.random() < 0.1:
            modified_aa[site] = f"{modified_aa[site]}-Gly"
            modification_log.append(f"位点{site}：{modified_aa[site].split('-')[0]}糖基化")
    
    # 3. 肽链剪切（如胰岛素前体的加工，15%概率）
    if 'Met' in modified_aa and len(modified_aa) > 20:
        if random.random() < 0.15:
            cut_pos = modified_aa.index('Met') + random.randint(5, 15)
            if cut_pos < len(modified_aa):
                modified_aa = modified_aa[:cut_pos]
                modified_coords = modified_coords[:cut_pos]
                modification_log.append(f"肽链剪切：位点{cut_pos}处截断，剩余长度{len(modified_aa)}")
    
    # 4. 二硫键形成（Cys残基之间，10%概率）
    cys_sites = [i for i, aa in enumerate(modified_aa) if 'Cys' in aa]
    if len(cys_sites) >= 2 and random.random() < 0.1:
        site1, site2 = random.sample(cys_sites, 2)
        modification_log.append(f"二硫键形成：位点{site1}与{site2}的Cys残基连接")
    
    return modified_aa, modified_coords, modification_log

# ====================== 7. 评估函数（增强版） ======================
def evaluate_translation_accuracy(rna_sequence, pred_aa_seq):
    """评估翻译准确性（基于密码子表的精准比对）"""
    def rule_based_translation(rna):
        clean_rna = rna.replace("m7Gppp", "").rstrip('A')
        start_idx = clean_rna.find('AUG')
        if start_idx == -1:
            return []
        aa_rule = []
        for i in range(start_idx, len(clean_rna)-2, 3):
            codon = clean_rna[i:i+3]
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
        model_arr = np.array([aa.split('-')[0] for aa in aa_model[:min_len]])  # 忽略修饰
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
    """评估氨基酸组成合理性（疏水性/带电性）"""
    if not amino_sequence:
        return {'hydrophobic_ratio': 0, 'charged_ratio': 0, 'length_valid': False, 'composition_valid': False}
    
    # 移除修饰标记，只保留原始氨基酸
    clean_aa = [aa.split('-')[0] for aa in amino_sequence]
    total = len(clean_aa)
    
    hydrophobic_count = np.sum([HYDROPHOBIC_DICT[aa] for aa in clean_aa])
    charged_count = np.sum([1 for aa in clean_aa if CHARGE_DICT[aa] != 0])
    
    hydrophobic_ratio = hydrophobic_count / total
    charged_ratio = charged_count / total
    length_valid = 5 <= total <= 1000  # 生理范围内的蛋白质长度
    # 人体蛋白质的典型组成比例
    comp_valid = (0.3 <= hydrophobic_ratio <= 0.5) and (0.1 <= charged_ratio <= 0.3)
    
    return {
        'hydrophobic_ratio': hydrophobic_ratio,
        'charged_ratio': charged_ratio,
        'length_valid': length_valid,
        'composition_valid': comp_valid
    }

def evaluate_folding_quality(coords, amino_sequence, total_energy, fold_error_rate):
    """评估蛋白质折叠质量（3D结构合理性）"""
    if len(coords) != len(amino_sequence) or len(coords) < 5:
        return {'hydrophobic_core_ratio': 0, 'structure_valid': False, 'energy_valid': False, 'fold_error_rate': 0}
    
    # 计算疏水核心比例
    coords_arr = np.array(coords, dtype=np.float32)
    # 计算每个氨基酸到中心的距离
    center = np.mean(coords_arr, axis=0)
    distances_to_center = np.sqrt(np.sum((coords_arr - center)**2, axis=1))
    # 核心区域：距离中心最近的20%氨基酸
    core_size = max(1, int(len(distances_to_center) * 0.2))
    core_indices = np.argsort(distances_to_center)[:core_size]
    
    clean_aa = [aa.split('-')[0] for aa in amino_sequence]
    core_hydrophobic = np.sum([HYDROPHOBIC_DICT[clean_aa[i]] for i in core_indices])
    hydrophobic_core_ratio = core_hydrophobic / core_size
    
    # 结构有效性判断
    structure_valid = hydrophobic_core_ratio >= 0.7  # 疏水核心占比≥70%
    # 能量有效性：自由能<0（稳定结构）
    energy_valid = total_energy < 0
    # 折叠错误率<5%为合格
    fold_error_acceptable = fold_error_rate < 0.05
    
    return {
        'hydrophobic_core_ratio': hydrophobic_core_ratio,
        'structure_valid': structure_valid,
        'energy_valid': energy_valid,
        'fold_error_rate': fold_error_rate,
        'fold_error_acceptable': fold_error_acceptable
    }

def evaluate_sequence_homology(amino_sequence, real_protein_seq):
    """评估与真实胰岛素序列的同源性（使用新版Biopython API）"""
    aa_code = {
        'Phe':'F', 'Leu':'L', 'Ser':'S', 'Tyr':'Y', 'Cys':'C', 'Trp':'W',
        'Pro':'P', 'His':'H', 'Gln':'Q', 'Arg':'R', 'Ile':'I', 'Met':'M',
        'Thr':'T', 'Asn':'N', 'Lys':'K', 'Val':'V', 'Ala':'A', 'Asp':'D',
        'Glu':'E', 'Gly':'G'
    }
    # 移除修饰标记，转换为单字母编码
    clean_aa = [aa.split('-')[0] for aa in amino_sequence]
    sim_seq = ''.join([aa_code.get(aa, '') for aa in clean_aa])
    real_seq = real_protein_seq
    
    if len(sim_seq) == 0 or len(real_seq) == 0:
        return {'homology_identity': 0.0}
    
    try:
        from Bio.Align import PairwiseAligner
        aligner = PairwiseAligner()
        aligner.mode = 'global'
        alignments = aligner.align(sim_seq, real_seq)
        best_align = alignments[0]
        
        # 计算序列一致性（匹配数/最长序列长度）
        match_count = sum(1 for a, b in zip(best_align[0], best_align[1]) if a == b and a != '-')
        identity = match_count / max(len(sim_seq), len(real_seq))
    except ImportError:
        # 降级方案：简单序列比对
        min_len = min(len(sim_seq), len(real_seq))
        match_count = sum(1 for a, b in zip(sim_seq[:min_len], real_seq[:min_len]) if a == b)
        identity = match_count / min_len
    
    return {'homology_identity': identity}

def calculate_comprehensive_score(eval_trans, eval_comp, eval_fold, eval_homo=None):
    """计算综合评分（权重优化，更贴合生物学意义）"""
    # 安全获取参数，设置默认值
    trans_acc = eval_trans.get('translation_accuracy', 0.0)
    comp_valid = eval_comp.get('composition_valid', False)
    hydro_ratio = eval_comp.get('hydrophobic_ratio', 0.0)
    charge_ratio = eval_comp.get('charged_ratio', 0.0)
    hydro_core_ratio = eval_fold.get('hydrophobic_core_ratio', 0.0)
    energy_valid = eval_fold.get('energy_valid', False)
    fold_error_acceptable = eval_fold.get('fold_error_acceptable', False)
    homo_identity = eval_homo.get('homology_identity', 0.0) if eval_homo else 0.0
    
    # 1. 翻译准确性（权重0.3）：精准翻译是基础
    score = trans_acc * 0.3
    
    # 2. 氨基酸组成（权重0.2）：符合生理比例
    comp_score = 1.0 if comp_valid else ((hydro_ratio/0.4 + charge_ratio/0.2) / 2)
    score += min(comp_score, 1.0) * 0.2
    
    # 3. 折叠质量（权重0.3）：结构+能量+错误率
    fold_score = (hydro_core_ratio * 0.5) + (1.0 if energy_valid else 0.0) * 0.3 + (1.0 if fold_error_acceptable else 0.0) * 0.2
    score += min(fold_score, 1.0) * 0.3
    
    # 4. 序列同源性（权重0.1）：与真实蛋白质的相似度
    score += min(homo_identity, 1.0) * 0.1
    
    # 5. 翻译后修饰完整性（权重0.1）：有修饰则加分
    mod_score = 1.0 if any('-' in aa for aa in eval_comp.get('aa_seq', [])) else 0.5
    score += mod_score * 0.1
    
    score = min(score, 1.0)  # 总分不超过1.0
    is_qualified = score >= QUALIFIED_THRESHOLD
    return score, is_qualified

# ====================== 8. 单次模拟执行函数（增强版） ======================
def run_single_simulation(simulation_id, temperature=DEFAULT_TEMPERATURE, ph=DEFAULT_PH):
    """执行单次完整的蛋白质合成模拟（增强版）"""
    # 初始化标记
    merge_success = False
    merge_bonus = 0.0
    modification_log = []
    
    try:
        # 1. 生成DNA序列（密码子偏好性）
        dna_sequence = generate_dna_with_codon_bias()
        print(f"【第{simulation_id}次模拟】生成DNA序列：{dna_sequence[:30]}...（长度：{len(dna_sequence)}）")
        
        # 2. 转录为RNA
        rna_sequence = transcribe_dna_to_rna(dna_sequence)
        print(f"【第{simulation_id}次模拟】转录完成，原始RNA长度：{len(rna_sequence)}")
        
        # 3. mRNA加工（真核生物）
        mature_mrna = process_mrna(rna_sequence, is_eukaryote=True)
        print(f"【第{simulation_id}次模拟】mRNA加工完成，成熟mRNA长度：{len(mature_mrna)}")
        
        # 4. 精准翻译为氨基酸序列
        amino_acid_sequence = translate_rna_to_amino_acids_accurate(mature_mrna)
        print(f"【第{simulation_id}次模拟】翻译完成，原始氨基酸序列长度：{len(amino_acid_sequence)}")
        
        # 5. 3D蛋白质折叠（能量驱动）
        if amino_acid_sequence:
            folding_coords, total_energy, fold_error_rate = simulate_protein_folding_3d(
                amino_acid_sequence, temperature, ph
            )
            print(f"【第{simulation_id}次模拟】3D折叠完成 - 总自由能：{total_energy:.2f}（越低越稳定），折叠错误率：{fold_error_rate:.2%}")
        else:
            folding_coords = []
            total_energy = 0.0
            fold_error_rate = 1.0
            print(f"【第{simulation_id}次模拟】无有效氨基酸序列，跳过折叠")
        
        # 6. 翻译后修饰（PTM）
        if amino_acid_sequence:
            modified_aa, modified_coords, modification_log = simulate_post_translational_modification(
                amino_acid_sequence, folding_coords
            )
            print(f"【第{simulation_id}次模拟】翻译后修饰：{'; '.join(modification_log) if modification_log else '无修饰'}")
        else:
            modified_aa = []
            modified_coords = []
        
        # 7. 准备用于合并的蛋白质列表
        protein_list = [(modified_aa, modified_coords)]
        # 额外生成1-2个蛋白质用于合并
        for _ in range(random.randint(1, 2)):
            temp_dna = generate_dna_with_codon_bias()
            temp_rna = transcribe_dna_to_rna(temp_dna)
            temp_mrna = process_mrna(temp_rna)
            try:
                temp_aa = translate_rna_to_amino_acids_accurate(temp_mrna)
                temp_coords, _, _ = simulate_protein_folding_3d(temp_aa)
                protein_list.append((temp_aa, temp_coords))
            except:
                protein_list.append(([], []))
        
        # 8. 蛋白质合并模拟
        merged_protein, merge_log = simulate_protein_merging(protein_list, simulation_id)
        for log in merge_log:
            print(log)
        
        if merged_protein:
            merge_success = True
            merge_bonus = min(merged_protein['match_score'], 0.1)  # 合并加分（最高0.1）
        
        # 9. 评估
        eval_trans = evaluate_translation_accuracy(mature_mrna, modified_aa)
        eval_comp = evaluate_amino_acid_composition(modified_aa)
        eval_comp['aa_seq'] = modified_aa  # 传递氨基酸序列用于评分
        eval_fold = evaluate_folding_quality(modified_coords, modified_aa, total_energy, fold_error_rate)
        
        # 胰岛素真实序列（单字母编码）
        real_insulin_seq = 'MALWMRLLPLLALLALWGPDPAAAFVNQHLCGSHLVEALYLVCGERGFFYTPKTRREAEDLQVGQVELGGGPGAGSLQPLALEGSLQKRGIVEQCCTSICSLYQLENYCN'
        eval_homo = evaluate_sequence_homology(modified_aa, real_insulin_seq)
        
        # 10. 计算综合评分
        score, is_qualified = calculate_comprehensive_score(eval_trans, eval_comp, eval_fold, eval_homo)
        
        # 合并加分
        if merge_success:
            score = min(score + merge_bonus, 1.0)
            is_qualified = score >= QUALIFIED_THRESHOLD
            print(f"【第{simulation_id}次模拟】合并成功，匹配度加分：{merge_bonus:.4f}，加分后总分：{score:.4f}")
        
    except Exception as e:
        print(f"【第{simulation_id}次模拟】执行失败：{str(e)}")
        score = 0.0
        is_qualified = False
    
    return score, is_qualified, merge_success

# ====================== 9. 蛋白质合并模拟（兼容增强版） ======================
def simulate_protein_merging(protein_list, simulation_id):
    """模拟蛋白质合并过程（兼容3D坐标）"""
    merge_log = []
    merge_log.append(f"【蛋白质合并-{simulation_id}】开始合并过程，待合并蛋白质数量：{len(protein_list)}")
    
    # 过滤无效蛋白质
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
    
    # 计算每个蛋白质的疏水核心特征（3D）
    protein_features = []
    for idx, (aa_seq, coords) in enumerate(valid_proteins):
        core_size = max(1, int(len(aa_seq) * 0.2))
        coords_arr = np.array(coords)
        # 3D距离矩阵
        dist_matrix = np.sqrt(np.sum((coords_arr[:, np.newaxis] - coords_arr) ** 2, axis=-1))
        np.fill_diagonal(dist_matrix, np.inf)
        center_scores = np.sum(dist_matrix, axis=1)
        core_indices = np.argsort(center_scores)[:core_size]
        
        clean_aa = [aa.split('-')[0] for aa in aa_seq]
        core_hydrophobic = [HYDROPHOBIC_DICT[clean_aa[i]] for i in core_indices]
        core_charge = [CHARGE_DICT[clean_aa[i]] for i in core_indices]
        
        feature = {
            'hydrophobic_core_ratio': np.mean(core_hydrophobic),
            'charge_core_mean': np.mean(core_charge),
            'center_pos': coords_arr[np.argmin(center_scores)]
        }
        protein_features.append(feature)
        merge_log.append(f"【蛋白质合并-{simulation_id}】蛋白质{idx+1}特征 - 疏水核心占比：{feature['hydrophobic_core_ratio']:.3f}，核心电荷均值：{feature['charge_core_mean']:.3f}")
    
    # 选择最佳匹配对
    best_match_idx = (0, 1)
    best_match_score = 0
    for i in range(len(valid_proteins)):
        for j in range(i+1, len(valid_proteins)):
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
    
    # 3D合并：调整坐标避免重叠
    merged_aa = p1_aa + p2_aa
    p1_coords_arr = np.array(p1_coords)
    p2_coords_arr = np.array(p2_coords)
    
    p1_center = protein_features[p1_idx]['center_pos']
    p2_center = protein_features[p2_idx]['center_pos']
    offset = p1_center - p2_center + np.array([len(p1_aa), 0, 0])  # 3D偏移
    merged_coords = np.vstack([p1_coords_arr, p2_coords_arr + offset])
    
    merge_log.append(f"【蛋白质合并-{simulation_id}】合并完成 - 合并后氨基酸长度：{len(merged_aa)}")
    merge_log.append(f"【蛋白质合并-{simulation_id}】3D坐标偏移量：x={offset[0]:.1f}, y={offset[1]:.1f}, z={offset[2]:.1f}")
    
    merged_protein = {
        'amino_acid_sequence': merged_aa,
        'folding_coords': merged_coords.tolist(),
        'merged_from': [p1_idx+1, p2_idx+1],
        'match_score': best_match_score
    }
    
    return merged_protein, merge_log

# ====================== 9. 批量运行主函数（增强版） ======================
def run_batch_simulation(run_times=RUN_TIMES, temperature=DEFAULT_TEMPERATURE, ph=DEFAULT_PH):
    """批量运行增强版蛋白质合成模拟"""
    print(f"\n===== 开始批量运行增强版蛋白质合成模拟（共{run_times}次，合格阈值：{QUALIFIED_THRESHOLD}） =====")
    print(f"模拟参数：温度={temperature}℃，pH={ph}")
    start_total_time = time.time()
    
    # 存储结果
    all_scores = []
    qualified_count = 0
    merge_success_count = 0
    error_count = 0
    
    # 循环执行
    for i in range(run_times):
        print(f"\n{'='*80}")
        try:
            score, is_qualified, merge_success = run_single_simulation(
                i+1, temperature, ph
            )
        except Exception as e:
            print(f"【第{i+1}次模拟】执行出错：{str(e)}")
            score = 0.0
            is_qualified = False
            merge_success = False
            error_count += 1
        
        # 记录结果
        all_scores.append(score)
        if is_qualified:
            qualified_count += 1
        if merge_success:
            merge_success_count += 1
        
        # 打印单次结果
        print(f"\n【第{i+1}次模拟】=== 综合评估得分 ===")
        print(f"综合评分：{score:.4f}（满分1.0，≥{QUALIFIED_THRESHOLD}为合格）")
        print(f"模拟结果是否合格：{is_qualified}")
        print("-" * 60)
    
    # 统计汇总
    if all_scores:
        avg_score = np.mean(all_scores)
        std_score = np.std(all_scores)
        max_score = np.max(all_scores)
        min_score = np.min(all_scores)
        qualified_rate = qualified_count / run_times
        merge_success_rate = merge_success_count / run_times
        error_rate = error_count / run_times
    else:
        avg_score = std_score = max_score = min_score = 0.0
        qualified_rate = merge_success_rate = error_rate = 0.0
    
    total_time = time.time() - start_total_time
    
    # 打印汇总
    print(f"\n===== 批量模拟完成（共{run_times}次） =====")
    print(f"平均综合评分：{avg_score:.4f}")
    print(f"评分标准差：{std_score:.4f}（越小越稳定）")
    print(f"最高评分：{max_score:.4f} | 最低评分：{min_score:.4f}")
    print(f"合格次数：{qualified_count} | 合格率：{qualified_rate:.2%}")
    print(f"蛋白质合并成功次数：{merge_success_count} | 合并成功率：{merge_success_rate:.2%}")
    print(f"执行错误次数：{error_count} | 错误率：{error_rate:.2%}")
    print(f"总运行时间：{total_time:.2f}秒 | 单次平均耗时：{total_time/run_times:.4f}秒")

# ====================== 10. 程序入口 ======================
if __name__ == "__main__":
    # 运行批量模拟（可调整温度/pH参数）
    run_batch_simulation(
        run_times=RUN_TIMES,
        temperature=DEFAULT_TEMPERATURE,
        ph=DEFAULT_PH
    )
    
    # 可选：清理模型缓存（本版本已移除机器学习模型，此代码仅作兼容）
    # if os.path.exists(MODEL_CACHE_PATH):
    #     os.remove(MODEL_CACHE_PATH)