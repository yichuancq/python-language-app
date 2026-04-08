import numpy as np
import matplotlib.pyplot as plt


# 定义生成随机点的数量
N = 100000

# 生成 N 个随机点的 x 坐标，范围在 -1 到 1 之间
x = np.random.uniform(-1, 1, N)
# 生成 N 个随机点的 y 坐标，范围在 -1 到 1 之间
y = np.random.uniform(-1, 1, N)

# 计算每个点到原点 (0, 0) 的距离
distances = np.sqrt(x ** 2 + y ** 2)

# 判断每个点是否落在半径为 1 的圆内
inside_circle = distances <= 1

# 统计落在圆内的点的数量
num_inside = np.sum(inside_circle)

# 根据蒙特卡罗方法估算圆周率
pi_estimate = 4 * num_inside / N

# 设置图片清晰度
plt.rcParams['figure.dpi'] = 300

# 创建一个图形窗口
plt.figure(figsize=(8, 8))

# 绘制落在圆内的点，颜色为蓝色，点的大小为 2
plt.scatter(x[inside_circle], y[inside_circle], color='blue', s=2)

# 绘制落在圆外的点，颜色为红色，点的大小为 2
plt.scatter(x[~inside_circle], y[~inside_circle], color='red', s=2)

# 绘制半径为 1 的圆，颜色为绿色，不填充
circle = plt.Circle((0, 0), 1, color='green', fill=False)
plt.gca().add_artist(circle)

# 设置 x 轴的范围为 -1 到 1
plt.xlim(-1, 1)
# 设置 y 轴的范围为 -1 到 1
plt.ylim(-1, 1)

# 添加标题，显示估算的圆周率值和随机点的数量
plt.title(f'Pi Estimation: {pi_estimate:.6f} (N = {N})')
# 添加 x 轴标签
plt.xlabel('X')
# 添加 y 轴标签
plt.ylabel('Y')

# 显示网格线，方便查看点的分布
plt.grid(True)

# 显示绘制好的图形
plt.show()
    