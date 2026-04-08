import math
import matplotlib.pyplot as plt
import random
from typing import Dict, List, Optional

# 设置中文字体
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
plt.rcParams['axes.unicode_minus'] = False

# 常量定义
OPTIMAL_TEMP = 37
OPTIMAL_HUMIDITY = 80
TEMP_SIGMA = 5
TEMP_MIN, TEMP_MAX = 10, 55
HUMIDITY_MIN, HUMIDITY_MAX = 40, 95
HUMIDITY_OPTIMAL_RANGE = (60, 90)
BASE_RATE = 0.2
DEATH_RATE = 0.01
RATE_NOISE = 0.01


class BacillusSimulator:
    """芽孢杆菌繁殖模拟器（优化图形输出版）"""

    def __init__(self, initial_count: int = 100):
        self.initial_count = initial_count
        self.current_count = float(initial_count)
        self.time_steps = 0

        # 环境参数
        self.temperature = OPTIMAL_TEMP
        self.humidity = OPTIMAL_HUMIDITY
        self.env_suitability = 0.9

        # 历史记录：使用单次 append 减少操作
        self.count_history: List[float] = [float(initial_count)]
        self.time_history: List[int] = [0]
        self.temp_history: List[float] = [OPTIMAL_TEMP]
        self.humidity_history: List[float] = [OPTIMAL_HUMIDITY]
        self.rate_history: List[float] = [0.0]

        # 缓存环境因子（仅在环境变化时重算）
        self._cached_temp_factor: Optional[float] = None
        self._cached_humidity_factor: Optional[float] = None

    def _get_temp_factor(self) -> float:
        if self.temperature < TEMP_MIN or self.temperature > TEMP_MAX:
            return 0.0
        if self._cached_temp_factor is None:
            exp = -((self.temperature - OPTIMAL_TEMP) ** 2) / (2 * TEMP_SIGMA ** 2)
            self._cached_temp_factor = math.exp(exp)
        return self._cached_temp_factor

    def _get_humidity_factor(self) -> float:
        if self.humidity < HUMIDITY_MIN or self.humidity > HUMIDITY_MAX:
            return 0.0
        if self._cached_humidity_factor is not None:
            return self._cached_humidity_factor
        low, high = HUMIDITY_OPTIMAL_RANGE
        if self.humidity < low:
            self._cached_humidity_factor = (self.humidity - HUMIDITY_MIN) / 20
        elif self.humidity <= high:
            self._cached_humidity_factor = 1.0
        else:
            self._cached_humidity_factor = 1 - (self.humidity - high) / 5
        return self._cached_humidity_factor

    def _get_reproduction_rate(self) -> float:
        temp_factor = self._get_temp_factor()
        humidity_factor = self._get_humidity_factor()
        rate = (
            BASE_RATE * temp_factor * humidity_factor * self.env_suitability
            + random.uniform(-RATE_NOISE, RATE_NOISE)
        )
        return max(0.0, rate)

    def simulate_step(self, time_step: int = 1) -> None:
        survival = 1 - DEATH_RATE
        t_hist, temp_hist, hum_hist = self.time_history, self.temp_history, self.humidity_history
        c_hist, r_hist = self.count_history, self.rate_history
        temp, hum = self.temperature, self.humidity

        for _ in range(time_step):
            rate = self._get_reproduction_rate()
            new_bacteria = self.current_count * rate
            self.current_count = self.current_count * survival + new_bacteria

            self.time_steps += 1
            t_hist.append(self.time_steps)
            c_hist.append(self.current_count)
            temp_hist.append(temp)
            hum_hist.append(hum)
            r_hist.append(rate)

    def set_environment_params(
        self,
        temperature: Optional[float] = None,
        humidity: Optional[float] = None,
        env_suitability: Optional[float] = None,
    ) -> None:
        if temperature is not None:
            self.temperature = temperature
            self._cached_temp_factor = None
        if humidity is not None:
            self.humidity = humidity
            self._cached_humidity_factor = None
        if env_suitability is not None:
            self.env_suitability = max(0.0, min(1.0, env_suitability))

    def _plot_subplot(
        self,
        ax: plt.Axes,
        y_data: List[float],
        color: str,
        title: str,
        ylabel: str,
        label: str,
        ref_line: Optional[float] = None,
        ref_label: Optional[str] = None,
    ) -> None:
        """统一的子图绘制逻辑"""
        ax.plot(self.time_history, y_data, color=color, linewidth=2, label=label)
        if ref_line is not None and ref_label is not None:
            ax.axhline(y=ref_line, color=color, linestyle='--', alpha=0.5, label=ref_label)
        ax.set_title(title, fontsize=12)
        ax.set_xlabel('时间（小时）')
        ax.set_ylabel(ylabel)
        ax.grid(True, alpha=0.3)
        ax.legend()

    def plot_combined_results(self) -> None:
        """多子图组合可视化"""
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(14, 10))

        self._plot_subplot(ax1, self.count_history, 'b', '芽孢杆菌数量变化', '数量', '细菌数量')
        self._plot_subplot(ax2, self.temp_history, 'r', '温度变化', '温度（℃）', '温度', 37, '最适温度(37℃)')
        self._plot_subplot(ax3, self.humidity_history, 'g', '湿度变化', '湿度（%）', '湿度', 80, '最适湿度(80%)')
        self._plot_subplot(ax4, self.rate_history, 'purple', '繁殖速率变化', '每小时繁殖速率', '繁殖速率')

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