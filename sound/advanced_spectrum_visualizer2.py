import tkinter as tk
import logging
import math
# 添加了时间计数器来控制波形动画
# 优化了条形的排列算法，确保填满整个画布
# 使用了更加现代的渐变色方案
# 添加了装饰性元素增强视觉效果
# 优化了窗口大小和布局
# 配置日志
logging.basicConfig(filename='audio_ui_operation.log', level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')

class AudioUI:
    def __init__(self, root):
        self.root = root
        self.root.title("音频波形可视化")
        self.root.configure(bg='#1a1a2e')  # 深紫色背景
        
        # 创建一个有边框和阴影效果的Canvas
        self.canvas_frame = tk.Frame(root, bg='#16213e', bd=5)
        self.canvas_frame.pack(pady=20, padx=20, fill=tk.BOTH, expand=True)
        
        self.canvas = tk.Canvas(self.canvas_frame, width=800, height=200, bg='#16213e', highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
         
        self.bars = []
        self.time_counter = 0  # 添加时间计数器
        self.create_bars()
        self.update_bars()
       
    def create_bars(self):
        bar_width = 4  # 减小宽度使波形更密集
        #bar_width = 8  # 减小宽度使波形更密集
        spacing = 4    # 间距
        # spacing = 2    # 间距
        total_width = 1000
        center_y = 120  # 调整中心位置
        
        # 计算总数量，确保填满画布
        bar_count = int(total_width / (bar_width + spacing))
        
        for i in range(bar_count):
            x = i * (bar_width + spacing) + (total_width - bar_count * (bar_width + spacing)) / 2
            bar = self.canvas.create_rectangle(x, center_y, x + bar_width, center_y, 
                                              fill='#4CAF50', outline='', width=0)
            self.bars.append(bar)

    def update_bars(self):
        import random
        center_y = 120
        
        # 创建颜色渐变方案 - 从深蓝到紫色到粉红
        colors = [
            '#0f3460', '#1a4a7c', '#246098', '#2e76b4', '#388cd0',
            '#43a2ec', '#5eb5f0', '#79c8f4', '#94dbf8', '#aeeefc',
            '#c9e0f7', '#d6d4f2', '#e3c7ed', '#f0bae8', '#fdaee3',
            '#fdb6d8', '#fdbdcd', '#fdc4c2', '#fdcbb7', '#fdd2ac'
        ]
        
        color_count = len(colors)
        
        # 更新时间计数器
        self.time_counter += 1
        
        for i, bar in enumerate(self.bars):
            # 添加一些随机性和波形变化
            base_height = random.randint(30, 100)
            
            # 使用时间计数器代替after_idle
            wave_factor = math.sin(i * 0.1 + self.time_counter * 0.01) * 10
            
            height = base_height + wave_factor
            
            x1, _, x2, _ = self.canvas.coords(bar)
            bar_height = height
            
            # 使中间的条形更高，形成立体感
            center_factor = 1 - abs((i - len(self.bars)/2) / (len(self.bars)/2)) * 0.3
            bar_height *= center_factor
            
            # 计算顶部和底部坐标
            top_y = center_y - bar_height
            bottom_y = center_y + bar_height
            
            # 更新条形位置
            self.canvas.coords(bar, x1, top_y, x2, bottom_y)
            
            # 根据高度选择颜色，创造渐变效果
            color_index = min(int((bar_height / 100) * color_count), color_count - 1)
            self.canvas.itemconfig(bar, fill=colors[color_index])
            
            # 添加边框效果
            border_color = '#ffffff' if bar_height > 80 else '#f0f0f0'
            self.canvas.itemconfig(bar, outline=border_color, width=0.5)
        
        logging.info("Bars updated")
        self.root.after(80, self.update_bars)  # 加快更新速度使动画更流畅

if __name__ == "__main__":
    root = tk.Tk()
    # 设置窗口大小和位置
    root.geometry("850x300+200+200")
    app = AudioUI(root)
    root.mainloop()    