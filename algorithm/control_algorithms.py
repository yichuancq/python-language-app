import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp

class PIDController:
    """
    比例-积分-微分控制器实现
    包含抗积分饱和和微分滤波功能
    """
    def __init__(self, kp=0, ki=0, kd=0, setpoint=0, 
                 output_limits=None, derivative_filter=0.1):
        """初始化PID控制器参数"""
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.setpoint = setpoint
        
        self.output_limits = output_limits
        self.derivative_filter = derivative_filter
        
        self._last_error = 0
        self._integral = 0
        self._last_derivative = 0
        
    def update(self, process_value, dt):
        """更新PID控制器"""
        error = self.setpoint - process_value
        
        # 比例项
        proportional = self.kp * error
        
        # 积分项（带抗积分饱和）
        if self.ki != 0 and dt > 0:
            self._integral += self.ki * error * dt
            
            # 如果设置了输出限制，则进行抗积分饱和处理
            if self.output_limits is not None:
                output_min, output_max = self.output_limits
                # 计算比例+微分部分
                temp_output = proportional + self._last_derivative
                # 限制积分项，防止输出饱和
                if temp_output > output_max:
                    self._integral = max(0, (output_max - temp_output) / self.ki)
                elif temp_output < output_min:
                    self._integral = min(0, (output_min - temp_output) / self.ki)
        
        # 微分项（带滤波）
        if dt > 0 and self.kd != 0:
            derivative = (error - self._last_error) / dt
            # 一阶低通滤波
            derivative = self.derivative_filter * derivative + \
                        (1 - self.derivative_filter) * self._last_derivative
            self._last_derivative = self.kd * derivative
        else:
            self._last_derivative = 0
            
        self._last_error = error
        
        # 计算总输出
        output = proportional + self._integral + self._last_derivative
        
        # 应用输出限制
        if self.output_limits is not None:
            output = np.clip(output, self.output_limits[0], self.output_limits[1])
            
        return output
    
    def reset(self):
        """重置PID控制器状态"""
        self._last_error = 0
        self._integral = 0
        self._last_derivative = 0


class FeedbackLinearizationController:
    """
    反馈线性化控制器实现
    适用于非线性系统控制
    """
    def __init__(self, system_model, kp=0, kv=0, setpoint=0):
        """初始化反馈线性化控制器"""
        self.system_model = system_model  # 系统模型 f(x), g(x)
        self.kp = kp
        self.kv = kv
        self.setpoint = setpoint
        
    def update(self, x, x_dot):
        """
        更新反馈线性化控制器
        
        参数修改：确保x是一个状态向量（列表或数组）
        """
        # 确保x是一个可索引的向量
        if not isinstance(x, (list, np.ndarray)):
            x = [x, x_dot]  # 如果x是标量，将其转换为状态向量
        
        # 获取系统模型
        f, g = self.system_model(x)
        
        # 计算期望轨迹及其导数
        x_d = self.setpoint
        x_d_dot = 0  # 假设期望速度为0
        x_d_ddot = 0  # 假设期望加速度为0
        
        # 计算线性化控制律
        error = x_d - x[0]  # 使用位置误差
        error_dot = x_d_dot - x_dot
        
        # 线性反馈控制律
        v = x_d_ddot + self.kv * error_dot + self.kp * error
        
        # 反馈线性化
        u = (v - f) / g
        
        return u


class ImpedanceController:
    """
    阻抗控制器实现
    适用于机器人与环境交互控制
    """
    def __init__(self, mass=1.0, damping=2.0, stiffness=1.0, 
                 setpoint=0, force_limit=None):
        """初始化阻抗控制器"""
        self.mass = mass          # M
        self.damping = damping    # B
        self.stiffness = stiffness# K
        
        self.setpoint = setpoint
        self.force_limit = force_limit
        
        self._last_position = 0
        self._last_velocity = 0
        
    def update(self, current_position, external_force=0, dt=0.01):
        """更新阻抗控制器"""
        # 计算速度（数值微分）
        if dt > 0:
            current_velocity = (current_position - self._last_position) / dt
            # 低通滤波平滑速度
            current_velocity = 0.2 * current_velocity + 0.8 * self._last_velocity
        else:
            current_velocity = 0
            
        # 位置误差
        position_error = self.setpoint - current_position
        
        # 阻抗控制律: M*a + B*v + K*x = F_ext
        # 求解加速度 a = (F_ext - B*v - K*x)/M
        desired_acceleration = (external_force 
                               - self.damping * current_velocity 
                               - self.stiffness * position_error) / self.mass
        
        # 存储当前状态用于下次计算
        self._last_position = current_position
        self._last_velocity = current_velocity
        
        return desired_acceleration


# 测试与演示
def test_control_algorithms():
    """测试三种控制算法在简单系统上的表现"""
    # 时间参数
    t_start = 0
    t_end = 10
    dt = 0.01
    t = np.arange(t_start, t_end, dt)
    
    # 系统模型：简单的二阶系统 (例如：质量-弹簧-阻尼系统)
    def system_dynamics(t, x, u):
        """系统动力学模型: dx/dt = [x1, (u - c*x1 - k*x0)/m]"""
        m = 1.0  # 质量
        c = 0.5  # 阻尼系数
        k = 2.0  # 刚度系数
        return [x[1], (u - c*x[1] - k*x[0])/m]
    
    # 非线性系统模型（用于反馈线性化）
    def nonlinear_system_model(x):
        """非线性系统模型: f(x) 和 g(x)"""
        # 示例：带非线性阻尼的系统
        f = -0.5 * x[1] - 2.0 * x[0] - 0.1 * x[1]**3  # 非线性项
        g = 1.0  # 输入矩阵
        return f, g
    
    # 目标轨迹
    def reference_trajectory(t):
        """参考轨迹：方波信号"""
        return np.where((t % 4) < 2, 1.0, 0.0)
    
    # 初始化控制器
    pid = PIDController(kp=15, ki=2, kd=3, output_limits=(-10, 10))
    fb_linear = FeedbackLinearizationController(nonlinear_system_model, kp=10, kv=5)
    impedance = ImpedanceController(mass=1.0, damping=5.0, stiffness=10.0)
    
    # 初始化系统状态
    x_pid = [0, 0]  # [位置, 速度]
    x_fb = [0, 0]
    x_impedance = [0, 0]
    
    # 存储结果
    pid_positions = []
    fb_positions = []
    impedance_positions = []
    references = []
    
    # 模拟控制过程
    for i in range(len(t)):
        # 更新参考轨迹
        ref = reference_trajectory(t[i])
        pid.setpoint = ref
        fb_linear.setpoint = ref
        impedance.setpoint = ref
        
        # PID控制
        u_pid = pid.update(x_pid[0], dt)
        dx_pid = system_dynamics(t[i], x_pid, u_pid)
        x_pid[0] += dx_pid[0] * dt
        x_pid[1] += dx_pid[1] * dt
        
        # 反馈线性化控制 - 修复参数传递
        u_fb = fb_linear.update(x_fb[0], x_fb[1])
        dx_fb = system_dynamics(t[i], x_fb, u_fb)
        x_fb[0] += dx_fb[0] * dt
        x_fb[1] += dx_fb[1] * dt
        
        # 阻抗控制 (模拟环境力)
        env_force = 0.5 if x_impedance[0] > 0.8 else 0  # 简单接触力模型
        accel = impedance.update(x_impedance[0], env_force, dt)
        x_impedance[1] += accel * dt
        x_impedance[0] += x_impedance[1] * dt
        
        # 存储数据
        pid_positions.append(x_pid[0])
        fb_positions.append(x_fb[0])
        impedance_positions.append(x_impedance[0])
        references.append(ref)
    
    # 绘制结果
    plt.figure(figsize=(12, 8))
    
    plt.subplot(3, 1, 1)
    plt.plot(t, references, 'r--', label='参考轨迹')
    plt.plot(t, pid_positions, 'b', label='PID控制')
    plt.title('PID控制器响应')
    plt.ylabel('位置')
    plt.legend()
    
    plt.subplot(3, 1, 2)
    plt.plot(t, references, 'r--', label='参考轨迹')
    plt.plot(t, fb_positions, 'g', label='反馈线性化控制')
    plt.title('反馈线性化控制器响应')
    plt.ylabel('位置')
    plt.legend()
    
    plt.subplot(3, 1, 3)
    plt.plot(t, references, 'r--', label='参考轨迹')
    plt.plot(t, impedance_positions, 'm', label='阻抗控制')
    plt.title('阻抗控制器响应')
    plt.xlabel('时间 (s)')
    plt.ylabel('位置')
    plt.legend()
    
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    test_control_algorithms()
    