import math
import matplotlib.pyplot as plt
import random
from typing import Dict, Tuple

# 设置中文字体
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
plt.rcParams['axes.unicode_minus'] = False

class BacillusSimulator:
    """芽孢杆菌繁殖模拟器（优化图形输出版）"""
    
    def __init__(self, initial_count: int = 100):
        self.initial_count = initial_count
        self.current_count = initial_count
        self.time_steps = 0
        
        # 环境参数
        self.temperature = 37
        self.humidity = 80
        self.env_suitability = 0.9
        
        # 扩展的历史记录（记录所有关键参数）
        self.count_history = [initial_count]
        self.time_history = [0]
        self.temp_history = [37]
        self.humidity_history = [80]
        self.rate_history = [0.0]  # 繁殖速率历史

    def _get_temp_factor(self) -> float:
        mu = 37
        sigma = 5
        temp_factor = math.exp(-((self.temperature - mu) ** 2) / (2 * sigma ** 2))
        if self.temperature < 10 or self.temperature > 55:
            temp_factor = 0
        return temp_factor

    def _get_humidity_factor(self) -> float:
        if self.humidity < 40 or self.humidity > 95:
            return 0
        elif 40 <= self.humidity < 60:
            return (self.humidity - 40) / 20
        elif 60 <= self.humidity <= 90:
            return 1.0
        else:
            return 1 - (self.humidity - 90) / 5

    def _get_reproduction_rate(self) -> float:
        base_rate = 0.2
        temp_factor = self._get_temp_factor()
        humidity_factor = self._get_humidity_factor()
        reproduction_rate = (base_rate * temp_factor * humidity_factor * self.env_suitability 
                            + random.uniform(-0.01, 0.01))
        return max(0, reproduction_rate)

    def simulate_step(self, time_step: int = 1):
        for _ in range(time_step):
            reproduction_rate = self._get_reproduction_rate()
            new_bacteria = self.current_count * reproduction_rate
            
            death_rate = 0.01
            self.current_count = self.current_count * (1 - death_rate) + new_bacteria
            
            # 记录所有参数
            self.time_steps += 1
            self.count_history.append(self.current_count)
            self.time_history.append(self.time_steps)
            self.temp_history.append(self.temperature)
            self.humidity_history.append(self.humidity)
            self.rate_history.append(reproduction_rate)

    def set_environment_params(self, temperature: float = None, humidity: float = None, env_suitability: float = None):
        if temperature is not None:
            self.temperature = temperature
        if humidity is not None:
            self.humidity = humidity
        if env_suitability is not None:
            self.env_suitability = max(0, min(1, env_suitability))

    def plot_combined_results(self):
        """多子图组合可视化"""
        # 创建2行2列的子图布局
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(14, 10))
        
        # 子图1：细菌数量变化
        ax1.plot(self.time_history, self.count_history, 'b-', linewidth=2, label='细菌数量')
        ax1.set_title('芽孢杆菌数量变化', fontsize=12)
        ax1.set_xlabel('时间（小时）')
        ax1.set_ylabel('数量')
        ax1.grid(True, alpha=0.3)
        ax1.legend()
        
        # 子图2：温度变化
        ax2.plot(self.time_history, self.temp_history, 'r-', linewidth=2, label='温度')
        ax2.axhline(y=37, color='r', linestyle='--', alpha=0.5, label='最适温度(37℃)')
        ax2.set_title('温度变化', fontsize=12)
        ax2.set_xlabel('时间（小时）')
        ax2.set_ylabel('温度（℃）')
        ax2.grid(True, alpha=0.3)
        ax2.legend()
        
        # 子图3：湿度变化
        ax3.plot(self.time_history, self.humidity_history, 'g-', linewidth=2, label='湿度')
        ax3.axhline(y=80, color='g', linestyle='--', alpha=0.5, label='最适湿度(80%)')
        ax3.set_title('湿度变化', fontsize=12)
        ax3.set_xlabel('时间（小时）')
        ax3.set_ylabel('湿度（%）')
        ax3.grid(True, alpha=0.3)
        ax3.legend()
        
        # 子图4：繁殖速率变化
        ax4.plot(self.time_history, self.rate_history, 'purple', linewidth=2, label='繁殖速率')
        ax4.set_title('繁殖速率变化', fontsize=12)
        ax4.set_xlabel('时间（小时）')
        ax4.set_ylabel('每小时繁殖速率')
        ax4.grid(True, alpha=0.3)
        ax4.legend()
        
        # 总标题
        fig.suptitle(f'芽孢杆菌繁殖模拟综合分析（初始数量：{self.initial_count}）', fontsize=16)
        plt.tight_layout()
        plt.show()

    def get_summary(self) -> Dict[str, float]:
        return {
            "初始数量": self.initial_count,
            "最终数量": round(self.current_count, 2),
            "模拟时长": self.time_steps,
            "当前温度": self.temperature,
            "当前湿度": self.humidity,
            "环境适宜度": self.env_suitability,
            "当前繁殖速率": round(self._get_reproduction_rate(), 4)
        }

# 示例使用
if __name__ == "__main__":
    simulator = BacillusSimulator(initial_count=100)
    
    # 第一阶段：适宜环境
    simulator.set_environment_params(temperature=37, humidity=80, env_suitability=0.9)
    simulator.simulate_step(time_step=10)
    
    # 第二阶段：温度升高
    simulator.set_environment_params(temperature=45, humidity=75, env_suitability=0.7)
    simulator.simulate_step(time_step=5)
    
    # 第三阶段：低温
    simulator.set_environment_params(temperature=15, humidity=70, env_suitability=0.6)
    simulator.simulate_step(time_step=5)
    
    # 输出总结
    summary = simulator.get_summary()
    print("=== 模拟总结 ===")
    for key, value in summary.items():
        print(f"{key}: {value}")
    
    # 绘制组合图表
    simulator.plot_combined_results()