import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import time
from scipy import stats

# 设置中文字体
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]

def calculate_theoretical_probability(ground_size, bottle_cap_radius, coin_radius):
    """计算理论概率"""
    # 有效瓶盖半径(考虑硬币大小)
    effective_radius = bottle_cap_radius - coin_radius
    
    if effective_radius <= 0:
        return 0.0
    
    # 瓶盖面积
    cap_area = np.pi * effective_radius**2
    # 地面面积
    ground_area = ground_size**2
    
    return cap_area / ground_area

def uniform_random_sampling(num_simulations, ground_size, bottle_cap_radius, coin_radius):
    """均匀随机采样算法"""
    success_count = 0
    bottle_cap_center_x = ground_size / 2
    bottle_cap_center_y = ground_size / 2
    
    for _ in range(num_simulations):
        x = np.random.uniform(0, ground_size)
        y = np.random.uniform(0, ground_size)
        
        distance = np.sqrt((x - bottle_cap_center_x)**2 + (y - bottle_cap_center_y)**2)
        
        if distance <= (bottle_cap_radius - coin_radius):
            success_count += 1
    
    return success_count / num_simulations

def stratified_sampling(num_simulations, ground_size, bottle_cap_radius, coin_radius):
    """分层采样算法"""
    success_count = 0
    bottle_cap_center_x = ground_size / 2
    bottle_cap_center_y = ground_size / 2
    
    # 将地面分成9个区域(3x3网格)
    num_regions = 9
    simulations_per_region = num_simulations // num_regions
    region_size = ground_size / 3
    
    for i in range(3):
        for j in range(3):
            region_x_min = i * region_size
            region_y_min = j * region_size
            
            for _ in range(simulations_per_region):
                x = np.random.uniform(region_x_min, region_x_min + region_size)
                y = np.random.uniform(region_y_min, region_y_min + region_size)
                
                distance = np.sqrt((x - bottle_cap_center_x)**2 + (y - bottle_cap_center_y)**2)
                
                if distance <= (bottle_cap_radius - coin_radius):
                    success_count += 1
    
    return success_count / num_simulations

def importance_sampling(num_simulations, ground_size, bottle_cap_radius, coin_radius):
    """重要性采样算法"""
    success_count = 0
    bottle_cap_center_x = ground_size / 2
    bottle_cap_center_y = ground_size / 2
    
    # 以瓶盖为中心的正态分布参数
    sigma = ground_size / 6  # 标准差，控制分布的宽度
    
    for _ in range(num_simulations):
        # 从正态分布采样
        x = np.random.normal(bottle_cap_center_x, sigma)
        y = np.random.normal(bottle_cap_center_y, sigma)
        
        # 如果采样点超出地面范围，则忽略
        if x < 0 or x > ground_size or y < 0 or y > ground_size:
            continue
        
        distance = np.sqrt((x - bottle_cap_center_x)**2 + (y - bottle_cap_center_y)**2)
        
        # 计算重要性权重
        p_x = stats.norm.pdf(x, bottle_cap_center_x, sigma)
        p_y = stats.norm.pdf(y, bottle_cap_center_y, sigma)
        q_x = 1.0 / ground_size
        q_y = 1.0 / ground_size
        weight = (q_x * q_y) / (p_x * p_y)
        
        if distance <= (bottle_cap_radius - coin_radius):
            success_count += weight
    
    return success_count / num_simulations

def latin_hypercube_sampling(num_simulations, ground_size, bottle_cap_radius, coin_radius):
    """拉丁超立方采样算法"""
    success_count = 0
    bottle_cap_center_x = ground_size / 2
    bottle_cap_center_y = ground_size / 2
    
    # 创建网格
    grid = np.linspace(0, ground_size, num_simulations + 1)
    
    # 随机打乱每个维度的区间
    x_intervals = np.random.permutation(num_simulations)
    y_intervals = np.random.permutation(num_simulations)
    
    for i in range(num_simulations):
        # 在每个区间内随机采样
        x = np.random.uniform(grid[x_intervals[i]], grid[x_intervals[i] + 1])
        y = np.random.uniform(grid[y_intervals[i]], grid[y_intervals[i] + 1])
        
        distance = np.sqrt((x - bottle_cap_center_x)**2 + (y - bottle_cap_center_y)**2)
        
        if distance <= (bottle_cap_radius - coin_radius):
            success_count += 1
    
    return success_count / num_simulations

def evaluate_algorithms():
    """评估不同算法的性能"""
    # 模拟参数
    ground_size = 10.0
    bottle_cap_radius = 0.01
    coin_radius = 0.005
    
    # 理论概率
    theoretical_prob = calculate_theoretical_probability(ground_size, bottle_cap_radius, coin_radius)
    print(f"理论概率: {theoretical_prob:.10f}")
    
    # 模拟次数
    simulation_counts = [100, 500, 1000, 5000, 10000, 50000, 100000, 500000, 1000000]
    
    # 算法列表
    algorithms = [
        ("均匀随机采样", uniform_random_sampling),
        ("分层采样", stratified_sampling),
        ("重要性采样", importance_sampling),
        ("拉丁超立方采样", latin_hypercube_sampling)
    ]
    
    # 存储结果
    results = {name: [] for name, _ in algorithms}
    runtimes = {name: [] for name, _ in algorithms}
    
    # 运行模拟
    for count in simulation_counts:
        print(f"\n模拟次数: {count}")
        for name, algorithm in algorithms:
            start_time = time.time()
            # 多次运行取平均
            num_runs = 5 if count < 100000 else 1
            probabilities = []
            for _ in range(num_runs):
                prob = algorithm(count, ground_size, bottle_cap_radius, coin_radius)
                probabilities.append(prob)
            
            avg_prob = np.mean(probabilities)
            std_dev = np.std(probabilities) if num_runs > 1 else 0
            runtime = time.time() - start_time
            error = abs(avg_prob - theoretical_prob) / theoretical_prob * 100
            
            results[name].append(avg_prob)
            runtimes[name].append(runtime / num_runs)
            
            print(f"{name}: 概率={avg_prob:.10f}, 误差={error:.6f}%, 标准差={std_dev:.10f}, 时间={runtime/num_runs:.4f}秒")
    
    # 绘制收敛图
    plt.figure(figsize=(14, 10))
    
    # 概率收敛图
    plt.subplot(2, 2, 1)
    for name in results:
        plt.plot(simulation_counts, results[name], 'o-', label=name)
    
    plt.axhline(y=theoretical_prob, color='r', linestyle='--', label='理论概率')
    plt.xscale('log')
    plt.xlabel('模拟次数')
    plt.ylabel('估计概率')
    plt.title('不同算法的概率收敛比较')
    plt.legend()
    plt.grid(True)
    
    # 误差图
    plt.subplot(2, 2, 2)
    for name in results:
        errors = [abs(p - theoretical_prob) / theoretical_prob * 100 for p in results[name]]
        plt.plot(simulation_counts, errors, 'o-', label=name)
    
    plt.xscale('log')
    plt.yscale('log')
    plt.xlabel('模拟次数')
    plt.ylabel('相对误差 (%)')
    plt.title('不同算法的误差比较')
    plt.legend()
    plt.grid(True)
    
    # 运行时间图
    plt.subplot(2, 2, 3)
    for name in runtimes:
        plt.plot(simulation_counts, runtimes[name], 'o-', label=name)
    
    plt.xscale('log')
    plt.yscale('log')
    plt.xlabel('模拟次数')
    plt.ylabel('运行时间 (秒)')
    plt.title('不同算法的运行时间比较')
    plt.legend()
    plt.grid(True)
    
    # 最终误差比较
    plt.subplot(2, 2, 4)
    names = list(results.keys())
    final_errors = [abs(results[name][-1] - theoretical_prob) / theoretical_prob * 100 for name in names]
    bars = plt.bar(names, final_errors)
    
    for bar in bars:
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.6f}%',
                ha='center', va='bottom', rotation=45)
    
    plt.ylabel('相对误差 (%)')
    plt.title('不同算法在100万次模拟时的误差')
    plt.xticks(rotation=30, ha='right')
    plt.tight_layout()
    
    plt.savefig('algorithm_comparison.png')
    plt.close()
    
    # 找出误差最小的算法
    best_algorithm = min(results, key=lambda name: abs(results[name][-1] - theoretical_prob))
    print(f"\n在100万次模拟中，误差最小的算法是: {best_algorithm}")
    print(f"最终估计概率: {results[best_algorithm][-1]:.10f}")
    print(f"相对误差: {abs(results[best_algorithm][-1] - theoretical_prob)/theoretical_prob*100:.6f}%")
    
    return results, theoretical_prob

if __name__ == "__main__":
    results, theoretical_prob = evaluate_algorithms()    



# 修改后的代码实现了四种不同的采样算法来模拟硬币落入瓶盖的概率，并对它们的性能进行了评估比较：

# 1. **均匀随机采样**：最基本的蒙特卡洛方法，在整个地面上均匀随机投点
# 2. **分层采样**：将地面分成网格，在每个网格内进行均匀采样
# 3. **重要性采样**：以瓶盖为中心的正态分布进行采样，更关注可能成功的区域
# 4. **拉丁超立方采样**：确保在每个维度上的采样点均匀分布

# 程序会在不同的模拟次数下运行这些算法，并计算：
# - 估计概率与理论概率的相对误差
# - 算法的运行时间
# - 多次运行结果的标准差（评估稳定性）

# 最终生成的图表包括：
# 1. 不同算法的概率收敛比较
# 2. 误差随模拟次数的变化
# 3. 运行时间比较
# 4. 最终误差的直接对比

# 运行程序后，会输出在100万次模拟中误差最小的算法及其性能指标。一般来说，
# 分层采样和拉丁超立方采样在相同模拟次数下会有更小的误差，因为它们更有效地覆盖了样本空间。重要性采样在处理小概率事件时也可能表现出色。