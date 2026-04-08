import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle

# 设置中文字体
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]

def coin_in_bottle_cap_simulation(num_simulations=100000, ground_size=10.0, bottle_cap_radius=1.0, coin_radius=0.5):
    """
    模拟从楼顶往地面抛出一枚硬币，砸到地面上瓶盖里面的概率
    
    参数:
    num_simulations (int): 模拟次数
    ground_size (float): 正方形地面的边长(米)
    bottle_cap_radius (float): 瓶盖半径(米)
    coin_radius (float): 硬币半径(米)
    
    返回:
    float: 硬币落入瓶盖的概率
    """
    # 初始化落入次数
    success_count = 0
    
    # 瓶盖中心位置(假设在地面中心)
    bottle_cap_center_x = ground_size / 2
    bottle_cap_center_y = ground_size / 2
    
    # 进行模拟
    for _ in range(num_simulations):
        # 随机生成硬币中心的坐标(在地面范围内)
        x = np.random.uniform(0, ground_size)
        y = np.random.uniform(0, ground_size)
        
        # 计算硬币中心到瓶盖中心的距离
        distance = np.sqrt((x - bottle_cap_center_x)**2 + (y - bottle_cap_center_y)**2)
        
        # 判断硬币是否完全落入瓶盖内
        if distance <= (bottle_cap_radius - coin_radius):
            success_count += 1
    
    # 计算概率
    probability = success_count / num_simulations
    
    return probability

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

def run_simulation_and_plot():
    """运行模拟并绘制结果"""
    # 模拟参数
    ground_size = 10.0  # 10平米正方形地面(边长10米)
    bottle_cap_radius = 0.01  # 瓶盖半径(米)，假设瓶盖直径为2厘米
    coin_radius = 0.005  # 硬币半径(米)，假设硬币直径为1厘米
    
    # 理论概率
    theoretical_prob = calculate_theoretical_probability(ground_size, bottle_cap_radius, coin_radius)
    
    # 模拟不同次数，观察概率收敛情况
    simulation_counts = [10, 50, 100, 500, 1000, 5000, 10000, 50000, 100000, 500000, 1000000]
    probabilities = []
    
    for count in simulation_counts:
        prob = coin_in_bottle_cap_simulation(
            count, 
            ground_size=ground_size, 
            bottle_cap_radius=bottle_cap_radius, 
            coin_radius=coin_radius
        )
        probabilities.append(prob)
        print(f"模拟 {count} 次的概率: {prob:.8f}")
    
    # 绘制收敛图
    plt.figure(figsize=(12, 5))
    
    # 概率收敛图
    plt.subplot(1, 2, 1)
    plt.plot(simulation_counts, probabilities, 'o-', label='模拟概率')
    plt.axhline(y=theoretical_prob, color='r', linestyle='--', label=f'理论概率 ({theoretical_prob:.8f})')
    plt.xscale('log')
    plt.xlabel('模拟次数')
    plt.ylabel('概率')
    plt.title('硬币落入瓶盖概率的模拟收敛图')
    plt.legend()
    plt.grid(True)
    
    # 可视化地面和瓶盖(放大显示)
    plt.subplot(1, 2, 2)
    plt.gca().set_aspect('equal')
    plt.plot([0, ground_size, ground_size, 0, 0], [0, 0, ground_size, ground_size, 0], 'k-')
    bottle_cap = Circle((ground_size/2, ground_size/2), bottle_cap_radius, fill=True, color='blue', alpha=0.5)
    plt.gca().add_patch(bottle_cap)
    
    # 随机绘制一些模拟点
    num_points = 500
    points_x = np.random.uniform(0, ground_size, num_points)
    points_y = np.random.uniform(0, ground_size, num_points)
    
    distances = np.sqrt((points_x - ground_size/2)**2 + (points_y - ground_size/2)**2)
    inside = distances <= (bottle_cap_radius - coin_radius)
    
    plt.scatter(points_x[~inside], points_y[~inside], s=5, color='gray', alpha=0.5, label='未落入')
    plt.scatter(points_x[inside], points_y[inside], s=5, color='red', alpha=0.8, label='落入')
    
    plt.xlim(ground_size/2 - 0.1, ground_size/2 + 0.1)
    plt.ylim(ground_size/2 - 0.1, ground_size/2 + 0.1)
    plt.xlabel('X坐标 (米)')
    plt.ylabel('Y坐标 (米)')
    plt.title('地面和瓶盖的局部放大图')
    plt.legend(loc='upper right')
    plt.grid(True)
    
    plt.tight_layout()
    plt.savefig('coin_simulation_results.png')
    plt.close()
    
    return probabilities, theoretical_prob

if __name__ == "__main__":
    # 运行模拟并获取结果
    probabilities, theoretical_prob = run_simulation_and_plot()
    
    # 打印最终结果
    print("\n最终模拟结果:")
    print(f"地面大小: {10.0}m x {10.0}m")
    print(f"瓶盖半径: {0.01}m (直径2厘米)")
    print(f"硬币半径: {0.005}m (直径1厘米)")
    print(f"模拟次数: 1000000")
    print(f"硬币落入瓶盖的概率: {probabilities[-1]:.8f}")
    print(f"理论概率: {theoretical_prob:.8f}")
    print(f"相对误差: {abs(probabilities[-1] - theoretical_prob)/theoretical_prob*100:.4f}%")    