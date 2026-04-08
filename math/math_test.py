import sympy
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D

# 定义符号变量
x, y = sympy.symbols('x y')
# 定义函数
z = x**2 + 3*x*y + y**2

# 求关于x的偏导数
dz_dx = sympy.diff(z, x)
# 求关于y的偏导数
dz_dy = sympy.diff(z, y)

# 计算在点(1, 2)处的偏导数
point_x = 1
point_y = 2
dz_dx_value = dz_dx.subs({x: point_x, y: point_y})
dz_dy_value = dz_dy.subs({x: point_x, y: point_y})
print(f"在点({point_x}, {point_y})处，∂z/∂x 的值为: {dz_dx_value}")
print(f"在点({point_x}, {point_y})处，∂z/∂y 的值为: {dz_dy_value}")

# 生成网格数据用于绘图
x_vals = np.linspace(-5, 5, 100)
y_vals = np.linspace(-5, 5, 100)
X, Y = np.meshgrid(x_vals, y_vals)
Z = X**2 + 3*X*Y + Y**2

# 绘制函数z的3D表面图
fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')
ax.plot_surface(X, Y, Z, cmap='viridis')
ax.set_xlabel('x')
ax.set_ylabel('y')
ax.set_zlabel('z')
ax.set_title('Function z = x^2 + 3xy + y^2')
plt.show()

# 绘制在点(1, 2)处关于x的偏导数的斜率示意图（这里只是简单示意，在平面y = 2上的切线斜率）
y_fixed = 2
X_fixed = np.linspace(-5, 5, 100)
Z_fixed = X_fixed**2 + 3*X_fixed*y_fixed + y_fixed**2
plt.plot(X_fixed, Z_fixed)
plt.plot([point_x], [point_x**2 + 3*point_x*point_y + point_y**2], 'ro')
plt.xlabel('x')
plt.ylabel('z')
plt.title(f'Slope of ∂z/∂x at (x={point_x}, y={point_y}) on y={point_y} plane')
plt.show()

# 绘制在点(1, 2)处关于y的偏导数的斜率示意图（这里只是简单示意，在平面x = 1上的切线斜率）
x_fixed = 1
Y_fixed = np.linspace(-5, 5, 100)
Z_fixed = x_fixed**2 + 3*x_fixed*Y_fixed + Y_fixed**2
plt.plot(Y_fixed, Z_fixed)
plt.plot([point_y], [point_x**2 + 3*point_x*point_y + point_y**2], 'ro')
plt.xlabel('y')
plt.ylabel('z')
plt.title(f'Slope of ∂z/∂y at (x={point_x}, y={point_y}) on x={point_x} plane')
plt.show()