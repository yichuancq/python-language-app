# 蓝色渐变方形波纹音频
import tkinter as tk
import logging

# 配置日志
logging.basicConfig(filename='audio_ui_operation.log', level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')

class AudioUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Audio Visualizer")
        self.canvas = tk.Canvas(self.root, width=800, height=200, bg='white')
        self.canvas.pack()
        self.bars = []
        self.create_bars()
        self.update_bars()

    def create_bars(self):
        bar_width = 10
        x = 0
        for _ in range(80):
            bar = self.canvas.create_rectangle(x, 100, x + bar_width, 100, fill='blue', outline='')
            self.bars.append(bar)
            x += bar_width + 2

    def update_bars(self):
        import random
        for i, bar in enumerate(self.bars):
            height = random.randint(20, 180)
            self.canvas.coords(bar, i * 12, 200 - height, i * 12 + 10, 200)
            # 根据高度计算渐变颜色（简单示例，实际可更精确）
            color_value = int((height / 180) * 100) + 155
            color = '#{:02x}{:02x}{:02x}'.format(0, 0, color_value)
            self.canvas.itemconfig(bar, fill=color)
        logging.info("Bars updated")
        self.root.after(100, self.update_bars)

if __name__ == "__main__":
    root = tk.Tk()
    app = AudioUI(root)
    root.mainloop()