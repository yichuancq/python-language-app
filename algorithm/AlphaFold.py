import numpy as np
import matplotlib.pyplot as plt
from scipy.spatial.distance import cdist
from scipy.optimize import minimize
import random

# ====================== 1. 核心参数与基础数据 ======================
# 氨基酸单字母→三字母映射
AA_3TO1 = {'Ala':'A', 'Arg':'R', 'Asn':'N', 'Asp':'D', 'Cys':'C',
           'Gln':'Q', 'Glu':'E', 'Gly':'G', 'His':'H', 'Ile':'I',
           'Leu':'L', 'Lys':'K', 'Met':'M', 'Phe':'F', 'Pro':'P',
           'Ser':'S', 'Thr':'T', 'Trp':'W', 'Tyr':'Y', 'Val':'V'}
AA_1TO3 = {v:k for k,v in AA_3TO1.items()}

# 标准氨基酸键长/键角（简化物理规则）
BOND_LENGTHS = {'CA-C': 1.53, 'C-N': 1.33, 'N-CA': 1.46}  # 单位：Å
BOND_ANGLES = {'CA-C-N': 116.0, 'C-N-CA': 121.0, 'N-CA-C': 111.0}  # 单位：度

# ====================== 2. 工具函数 ======================
def _sigmoid(x):
    """Sigmoid激活函数（独立函数，替代类内方法）"""
    return 1 / (1 + np.exp(-x))

# ====================== 3. MSA特征提取（简化版） ======================
def generate_msa(seq, num_homologs=50):
    """
    生成简化的MSA（多序列比对）特征
    :param seq: 目标氨基酸序列（单字母）
    :param num_homologs: 同源序列数量
    :return: MSA特征矩阵 (num_homologs+1, len(seq))，第一行为目标序列
    """
    msa = [list(seq)]  # 第一行是目标序列
    seq_len = len(seq)
    
    # 模拟同源序列变异（核心：保守残基变异少，非保守残基变异多）
    for _ in range(num_homologs):
        homolog = []
        for aa in seq:
            # 保守残基（如Cys、Trp）变异概率低，非保守（如Ala、Ser）变异概率高
            conserved_aas = ['C', 'W', 'F', 'M']
            if aa in conserved_aas:
                mutate_prob = 0.05
            else:
                mutate_prob = 0.2
            
            if random.random() < mutate_prob:
                # 随机变异为其他氨基酸
                new_aa = random.choice(list(AA_1TO3.keys()))
                homolog.append(new_aa)
            else:
                homolog.append(aa)
        msa.append(homolog)
    
    # 将MSA转化为特征矩阵（简化：0=保守，1=变异）
    msa_features = np.zeros((num_homologs+1, seq_len))
    for i in range(1, num_homologs+1):
        for j in range(seq_len):
            if msa[i][j] != msa[0][j]:
                msa_features[i][j] = 1
    
    return msa_features

def compute_contact_map(msa_features, threshold=0.1):
    """
    从MSA特征计算接触图（残基对接触概率）
    :param msa_features: MSA特征矩阵
    :param threshold: 保守性阈值
    :return: 接触概率矩阵 (seq_len, seq_len)
    """
    seq_len = msa_features.shape[1]
    contact_map = np.zeros((seq_len, seq_len))
    
    # 核心逻辑：共变异的残基对接触概率高
    for i in range(seq_len):
        for j in range(i+1, seq_len):
            # 计算i和j位置的共变异分数
            covar = np.corrcoef(msa_features[:,i], msa_features[:,j])[0,1]
            # 将相关系数转化为接触概率（0-1）
            contact_prob = 1 / (1 + np.exp(-10 * (covar - threshold)))
            contact_map[i,j] = contact_map[j,i] = contact_prob
    
    return contact_map

# ====================== 4. Evoformer简化版：残基对特征编码 ======================
class SimplifiedEvoformer:
    def __init__(self, seq_len, d_model=64):
        self.seq_len = seq_len
        self.d_model = d_model  # 特征维度
        # 简化的注意力权重（模拟自注意力）
        self.attention_weights = np.random.randn(seq_len, seq_len) / np.sqrt(d_model)
    
    def encode(self, contact_map):
        """
        编码残基对特征（模拟Evoformer的核心：捕捉长距离相互作用）
        :param contact_map: 接触概率矩阵
        :return: 编码后的残基对特征 (seq_len, seq_len, d_model)
        """
        # 步骤1：自注意力加权（模拟Transformer注意力）
        attn = self._softmax(self.attention_weights * contact_map)  # 接触概率加权注意力
        
        # 步骤2：特征编码（简化为随机初始化+注意力加权）
        pair_features = np.random.randn(self.seq_len, self.seq_len, self.d_model)
        encoded_features = np.einsum('ij,jkd->ikd', attn, pair_features)
        
        return encoded_features
    
    def _softmax(self, x):
        """行归一化的softmax（类内方法，保留self）"""
        exp_x = np.exp(x - np.max(x, axis=-1, keepdims=True))
        return exp_x / np.sum(exp_x, axis=-1, keepdims=True)

# ====================== 5. 结构生成：从特征到3D坐标 ======================
def predict_distances(encoded_features):
    """
    从编码特征预测残基CA原子间的距离
    :param encoded_features: 残基对特征
    :return: 距离矩阵 (seq_len, seq_len)
    """
    # 简化：取特征的均值作为距离预测（真实AlphaFold用神经网络回归）
    dist_logits = np.mean(encoded_features, axis=-1)
    # 修复：使用独立的_sigmoid函数，移除self
    distances = 2 + 18 * _sigmoid(dist_logits)
    # 对角线设为0（自身距离）
    np.fill_diagonal(distances, 0)
    return distances

def coords_from_distances(dist_matrix, seq):
    """
    从距离矩阵生成3D坐标（满足物理规则）
    :param dist_matrix: 预测的CA原子距离矩阵
    :param seq: 氨基酸序列（单字母）
    :return: CA原子3D坐标 (seq_len, 3)
    """
    seq_len = len(seq)
    # 初始化坐标（第一个残基在原点，第二个在x轴）
    coords = np.zeros((seq_len, 3))
    if seq_len >= 2:
        coords[1, 0] = BOND_LENGTHS['N-CA']  # 第二个残基CA在x轴
    
    # 优化目标：最小化预测距离与实际距离的误差 + 满足物理规则
    def loss_fn(x):
        """损失函数：距离误差 + 物理规则惩罚"""
        coords_flat = x.reshape(-1, 3)
        # 1. 距离误差（预测vs实际）
        actual_dist = cdist(coords_flat, coords_flat)
        dist_error = np.mean((actual_dist - dist_matrix)**2)
        
        # 2. 物理规则惩罚（键长/键角偏离）
        phys_penalty = 0.0
        for i in range(1, seq_len-1):
            # 键长惩罚
            ca1, ca2 = coords_flat[i], coords_flat[i+1]
            bond_len = np.linalg.norm(ca2 - ca1)
            phys_penalty += (bond_len - BOND_LENGTHS['N-CA'])**2
            
            # 键角惩罚（简化为CA-CA-CA角度）
            if i >= 2:
                ca0 = coords_flat[i-1]
                v1 = ca1 - ca0
                v2 = ca2 - ca1
                # 防止除零错误（添加极小值）
                norm_v1 = np.linalg.norm(v1) + 1e-8
                norm_v2 = np.linalg.norm(v2) + 1e-8
                angle = np.degrees(np.arccos(np.clip(np.dot(v1, v2)/(norm_v1*norm_v2), -1.0, 1.0)))
                phys_penalty += (angle - BOND_ANGLES['N-CA-C'])**2
        
        return dist_error + 0.1 * phys_penalty  # 权重平衡
    
    # 优化坐标
    if seq_len > 2:
        x0 = coords.flatten()
        result = minimize(loss_fn, x0, method='L-BFGS-B')
        coords = result.x.reshape(-1, 3)
    
    return coords

# ====================== 6. AlphaFold简化版主流程 ======================
def alphafold_simplified(seq):
    """
    AlphaFold核心逻辑简化实现
    :param seq: 氨基酸序列（单字母）
    :return: CA原子3D坐标、接触图、MSA特征
    """
    seq_len = len(seq)
    print(f"处理序列：{seq}（长度：{seq_len}）")
    
    # 步骤1：生成MSA特征
    print("步骤1：生成MSA特征...")
    msa_features = generate_msa(seq)
    
    # 步骤2：计算接触图（残基对接触概率）
    print("步骤2：计算接触图...")
    contact_map = compute_contact_map(msa_features)
    
    # 步骤3：Evoformer编码特征
    print("步骤3：Evoformer特征编码...")
    evoformer = SimplifiedEvoformer(seq_len)
    encoded_features = evoformer.encode(contact_map)
    
    # 步骤4：预测距离矩阵
    print("步骤4：预测残基距离矩阵...")
    dist_matrix = predict_distances(encoded_features)
    
    # 步骤5：生成3D坐标（满足物理规则）
    print("步骤5：生成并优化3D坐标...")
    coords = coords_from_distances(dist_matrix, seq)
    
    return coords, contact_map, msa_features

# ====================== 7. 可视化结果 ======================
def plot_results(seq, coords, contact_map):
    """可视化折叠结果：3D坐标+接触图"""
    fig = plt.figure(figsize=(12, 5))
    
    # 子图1：3D坐标（CA原子轨迹）
    ax1 = fig.add_subplot(121, projection='3d')
    ax1.plot(coords[:,0], coords[:,1], coords[:,2], 'b-', linewidth=2)
    ax1.scatter(coords[:,0], coords[:,1], coords[:,2], c='r', s=50)
    ax1.set_xlabel('X (Å)')
    ax1.set_ylabel('Y (Å)')
    ax1.set_zlabel('Z (Å)')
    ax1.set_title(f'AlphaFold简化版折叠结果\n序列：{seq[:10]}...（长度：{len(seq)}）')
    
    # 子图2：接触图
    ax2 = fig.add_subplot(122)
    im = ax2.imshow(contact_map, cmap='Reds', vmin=0, vmax=1)
    ax2.set_xlabel('残基位置')
    ax2.set_ylabel('残基位置')
    ax2.set_title('接触概率图（越红接触概率越高）')
    plt.colorbar(im, ax=ax2)
    
    plt.tight_layout()
    plt.show()

# ====================== 8. 测试运行 ======================
if __name__ == "__main__":
    # 测试序列：胰岛素B链（简化）
    test_seq = "FVNQHLCGSHLVEALYLVCGERGFFYTPK"
    # 运行简化版AlphaFold
    coords, contact_map, msa_features = alphafold_simplified(test_seq)
    # 可视化结果
    plot_results(test_seq, coords, contact_map)
    
    # 输出关键结果
    print("\n=== 核心结果 ===")
    print(f"CA原子3D坐标（前5个残基）：\n{coords[:5]}")
    print(f"接触概率最高的残基对：{np.unravel_index(np.argmax(contact_map), contact_map.shape)}")
    print(f"平均接触概率：{np.mean(contact_map):.3f}")