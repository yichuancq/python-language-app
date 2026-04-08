import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import RadioButtons, Slider, Button
import matplotlib.font_manager as fm

class InfiniteSeriesDemo:
    """无穷级数演示类"""
    
    def __init__(self):
        # 设置中文字体
        self.setup_chinese_font()
        
        # 定义各种级数的计算函数
        self.series_functions = {
            '调和级数': self.harmonic_series,
            '几何级数 (1/2)': self.geometric_series_half,
            '几何级数 (2/3)': self.geometric_series_two_thirds,
            '交错调和级数': self.alternating_harmonic_series,
            '1/n²级数': self.one_over_n_squared,
            '1/n³级数': self.one_over_n_cubed,
            '指数级数 (e)': self.exponential_series
        }
        
        # 初始化图形
        self.fig, (self.ax_sum, self.ax_term) = plt.subplots(2, 1, figsize=(10, 10))
        plt.subplots_adjust(left=0.25, bottom=0.25)
        
        # 初始级数和最大项数
        self.current_series = '调和级数'
        self.max_terms = 50
        
        # 创建控件
        self.create_controls()
        
        # 初始化绘图
        self.update_plot()
        
    def setup_chinese_font(self):
        """设置中文字体"""
        # 获取系统可用字体列表
        available_fonts = fm.findSystemFonts()
        
        # 尝试几种常见的中文字体
        chinese_fonts = ['SimHei', 'WenQuanYi Micro Hei', 'Heiti TC', 'Microsoft YaHei']
        
        # 检查系统中是否存在这些中文字体
        found_font = None
        for font in chinese_fonts:
            if any(font.lower() in f.lower() for f in available_fonts):
                found_font = font
                break
        
        # 如果找到中文字体，则设置为默认字体
        if found_font:
            plt.rcParams["font.family"] = found_font
            print(f"已设置中文字体: {found_font}")
        else:
            print("未找到可用的中文字体，图形中的中文可能无法正常显示。")
            print("可用字体列表:", [fm.FontProperties(fname=f).get_name() for f in available_fonts])
    
    def harmonic_series(self, n):
        """调和级数: 1 + 1/2 + 1/3 + ... + 1/n"""
        return np.sum(1 / np.arange(1, n+1))
    
    def geometric_series_half(self, n):
        """几何级数 (公比1/2): 1 + 1/2 + 1/4 + ... + 1/2^n"""
        return np.sum(0.5 ** np.arange(0, n))
    
    def geometric_series_two_thirds(self, n):
        """几何级数 (公比2/3): 1 + 2/3 + 4/9 + ... + (2/3)^n"""
        return np.sum((2/3) ** np.arange(0, n))
    
    def alternating_harmonic_series(self, n):
        """交错调和级数: 1 - 1/2 + 1/3 - 1/4 + ..."""
        terms = (-1) ** np.arange(0, n) / np.arange(1, n+1)
        return np.sum(terms)
    
    def one_over_n_squared(self, n):
        """1/n²级数: 1 + 1/4 + 1/9 + ... + 1/n²"""
        return np.sum(1 / np.arange(1, n+1)**2)
    
    def one_over_n_cubed(self, n):
        """1/n³级数: 1 + 1/8 + 1/27 + ... + 1/n³"""
        return np.sum(1 / np.arange(1, n+1)**3)
    
    def exponential_series(self, n):
        """指数级数 (e): 1 + 1 + 1/2! + 1/3! + ... + 1/n!"""
        terms = 1 / np.array([np.math.factorial(i) for i in range(n)])
        return np.sum(terms)
    
    def create_controls(self):
        """创建交互控件"""
        # 级数选择
        ax_color = 'lightgoldenrodyellow'
        ax_series = plt.axes([0.05, 0.7, 0.15, 0.25], facecolor=ax_color)
        self.series_radio = RadioButtons(ax_series, list(self.series_functions.keys()), active=0)
        self.series_radio.on_clicked(self.update_series)
        
        # 最大项数滑块
        ax_max_terms = plt.axes([0.25, 0.1, 0.65, 0.03], facecolor=ax_color)
        self.slider_max_terms = Slider(ax_max_terms, '最大项数', 10, 200, valinit=self.max_terms, valstep=10)
        self.slider_max_terms.on_changed(self.update_max_terms)
        
        # 重置按钮
        ax_reset = plt.axes([0.8, 0.025, 0.1, 0.04])
        self.button_reset = Button(ax_reset, '重置视图', color=ax_color, hovercolor='0.975')
        self.button_reset.on_clicked(self.reset_view)
    
    def update_series(self, label):
        """更新选择的级数"""
        self.current_series = label
        self.update_plot()
    
    def update_max_terms(self, val):
        """更新最大项数"""
        self.max_terms = int(val)
        self.update_plot()
    
    def reset_view(self, event):
        """重置视图"""
        self.ax_sum.relim()
        self.ax_sum.autoscale_view()
        self.ax_term.relim()
        self.ax_term.autoscale_view()
        self.fig.canvas.draw_idle()
    
    def update_plot(self):
        """更新图形"""
        # 清除当前图形
        self.ax_sum.clear()
        self.ax_term.clear()
        
        # 计算级数
        n_values = np.arange(1, self.max_terms + 1)
        sum_values = np.array([self.series_functions[self.current_series](n) for n in n_values])
        
        # 计算最后一项的值
        term_values = np.zeros_like(n_values, dtype=float)
        for i, n in enumerate(n_values):
            if n == 1:
                term_values[i] = self.series_functions[self.current_series](1)
            else:
                term_values[i] = self.series_functions[self.current_series](n) - self.series_functions[self.current_series](n-1)
        
        # 绘制部分和
        self.ax_sum.plot(n_values, sum_values, 'b-', linewidth=2)
        self.ax_sum.set_title(f'{self.current_series} 的部分和')
        self.ax_sum.set_xlabel('项数 n')
        self.ax_sum.set_ylabel('部分和')
        self.ax_sum.grid(True)
        
        # 绘制通项
        self.ax_term.plot(n_values, term_values, 'r-', linewidth=2)
        self.ax_term.set_title(f'{self.current_series} 的通项')
        self.ax_term.set_xlabel('项数 n')
        self.ax_term.set_ylabel('通项值')
        self.ax_term.grid(True)
        
        # 调整布局
        plt.tight_layout(rect=[0, 0.15, 1, 1])
        self.fig.canvas.draw_idle()
    
    def show(self):
        """显示图形"""
        plt.show()

if __name__ == "__main__":
    demo = InfiniteSeriesDemo()
    demo.show()    