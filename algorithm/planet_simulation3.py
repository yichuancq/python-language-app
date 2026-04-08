import tkinter as tk
from tkinter import ttk, messagebox
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.animation import FuncAnimation
from matplotlib.figure import Figure
import threading
import time

# 设置中文字体支持
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

class SolarSystemSimulation:
    def __init__(self, root):
        self.root = root
        self.root.title("太阳系八大行星运行轨迹模拟")
        self.root.geometry("1200x800")
        
        # 设置行星数据（轨道半径、轨道周期、行星大小、颜色、初始角度）
        self.planets = {
            "太阳": {"radius": 0, "period": 0, "size": 20, "color": "#FFD700", "angle": 0},
            "水星": {"radius": 0.39, "period": 0.24, "size": 4, "color": "#A9A9A9", "angle": 0},
            "金星": {"radius": 0.72, "period": 0.62, "size": 6, "color": "#FFA500", "angle": np.pi/4},
            "地球": {"radius": 1.00, "period": 1.00, "size": 6, "color": "#00BFFF", "angle": np.pi/2},
            "火星": {"radius": 1.52, "period": 1.88, "size": 5, "color": "#FF4500", "angle": 3*np.pi/4},
            "木星": {"radius": 5.20, "period": 11.86, "size": 12, "color": "#FF8C00", "angle": np.pi},
            "土星": {"radius": 9.54, "period": 29.46, "size": 10, "color": "#F4A460", "angle": 5*np.pi/4},
            "天王星": {"radius": 19.19, "period": 84.01, "size": 8, "color": "#00FFFF", "angle": 3*np.pi/2},
            "海王星": {"radius": 30.07, "period": 164.8, "size": 8, "color": "#1E90FF", "angle": 7*np.pi/4}
        }
        
        # 模拟控制变量
        self.anim_running = False
        self.speed_factor = 1.0
        self.time_elapsed = 0
        self.paused_time = 0
        self.planet_visibility = {planet: tk.BooleanVar(value=True) for planet in self.planets}
        self.trail_visibility = tk.BooleanVar(value=True)
        self.orbit_visibility = tk.BooleanVar(value=True)
        
        # 创建UI界面
        self.create_ui()
        
        # 创建太阳系视图
        self.create_solar_system_view()
        
        # 启动模拟线程
        self.simulation_thread = threading.Thread(target=self.run_simulation, daemon=True)
        self.simulation_thread.start()
        
    def create_ui(self):
        # 创建左侧控制面板
        control_frame = ttk.LabelFrame(self.root, text="控制面板")
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
        
        # 控制按钮
        button_frame = ttk.Frame(control_frame)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.start_button = ttk.Button(button_frame, text="开始", command=self.toggle_simulation)
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        self.reset_button = ttk.Button(button_frame, text="重置", command=self.reset_simulation)
        self.reset_button.pack(side=tk.LEFT, padx=5)
        
        # 速度控制
        speed_frame = ttk.LabelFrame(control_frame, text="模拟速度")
        speed_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.speed_scale = ttk.Scale(speed_frame, from_=0.1, to=10.0, orient=tk.HORIZONTAL,
                                     command=self.set_speed, value=self.speed_factor)
        self.speed_scale.pack(fill=tk.X, padx=10, pady=5)
        
        self.speed_label = ttk.Label(speed_frame, text=f"速度: {self.speed_factor:.1f}x")
        self.speed_label.pack(pady=5)
        
        # 行星可见性控制
        planet_frame = ttk.LabelFrame(control_frame, text="行星显示")
        planet_frame.pack(fill=tk.X, padx=10, pady=10)
        
        for planet in list(self.planets.keys())[1:]:  # 跳过太阳
            ttk.Checkbutton(planet_frame, text=planet, variable=self.planet_visibility[planet],
                           command=self.update_visibility).pack(anchor=tk.W, padx=5, pady=2)
        
        # 轨迹和轨道控制
        view_frame = ttk.LabelFrame(control_frame, text="视图选项")
        view_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Checkbutton(view_frame, text="显示轨迹", variable=self.trail_visibility,
                       command=self.update_visibility).pack(anchor=tk.W, padx=5, pady=2)
        
        ttk.Checkbutton(view_frame, text="显示轨道", variable=self.orbit_visibility,
                       command=self.update_visibility).pack(anchor=tk.W, padx=5, pady=2)
        
        # 信息面板
        info_frame = ttk.LabelFrame(control_frame, text="模拟信息")
        info_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.time_label = ttk.Label(info_frame, text="时间: 0 地球年")
        self.time_label.pack(pady=5)
        
        # 创建右侧显示区域
        self.display_frame = ttk.Frame(self.root)
        self.display_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def create_solar_system_view(self):
        # 创建Matplotlib图形
        self.fig = Figure(figsize=(8, 8), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.display_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # 设置图形属性
        self.ax.set_xlim(-35, 35)
        self.ax.set_ylim(-35, 35)
        self.ax.set_aspect('equal')
        self.ax.set_title("太阳系八大行星运行轨迹（俯视图）")
        self.ax.set_xlabel("天文单位 (AU)")
        self.ax.set_ylabel("天文单位 (AU)")
        
        # 创建行星对象和轨迹
        self.planet_points = {}
        self.planet_trails = {}
        self.planet_orbits = {}
        
        # 绘制太阳
        sun = self.planets["太阳"]
        self.planet_points["太阳"], = self.ax.plot(0, 0, 'o', markersize=sun["size"], color=sun["color"], 
                                                  label="太阳")
        
        # 绘制行星轨道和初始位置
        for planet, data in list(self.planets.items())[1:]:  # 跳过太阳
            # 绘制轨道
            theta = np.linspace(0, 2*np.pi, 360)
            x = data["radius"] * np.cos(theta)
            y = data["radius"] * np.sin(theta)
            self.planet_orbits[planet], = self.ax.plot(x, y, '--', color=data["color"], alpha=0.3)
            
            # 初始化行星位置（使用初始角度）
            x_init = data["radius"] * np.cos(data["angle"])
            y_init = data["radius"] * np.sin(data["angle"])
            self.planet_points[planet], = self.ax.plot(x_init, y_init, 'o', markersize=data["size"], 
                                                     color=data["color"], label=planet)
            
            # 初始化行星轨迹
            self.planet_trails[planet], = self.ax.plot([], [], '-', color=data["color"], linewidth=1)
        
        # 添加图例
        self.ax.legend(loc='upper right')
        
    def run_simulation(self):
        """运行模拟的线程函数"""
        last_time = time.time()
        
        while True:
            if self.anim_running:
                current_time = time.time()
                delta_time = current_time - last_time
                self.time_elapsed += delta_time * self.speed_factor
                last_time = current_time
                
                # 更新行星位置
                self.update_planets()
                
                # 更新时间显示
                self.root.after(0, lambda: self.time_label.config(
                    text=f"时间: {self.time_elapsed:.2f} 地球年"))
            else:
                last_time = time.time()
                
            time.sleep(0.01)  # 降低CPU使用率
    
    def update_planets(self):
        """更新行星位置和轨迹"""
        for planet, data in list(self.planets.items())[1:]:  # 跳过太阳
            # 计算行星位置（考虑初始角度）
            angle = data["angle"] + 2 * np.pi * self.time_elapsed / data["period"]
            x = data["radius"] * np.cos(angle)
            y = data["radius"] * np.sin(angle)
            
            # 更新行星位置
            if self.planet_visibility[planet].get():
                self.planet_points[planet].set_data(x, y)
                self.planet_points[planet].set_visible(True)
            else:
                self.planet_points[planet].set_visible(False)
            
            # 更新行星轨迹
            if self.trail_visibility.get() and self.planet_visibility[planet].get():
                x_data, y_data = self.planet_trails[planet].get_data()
                x_data = np.append(x_data, x)
                y_data = np.append(y_data, y)
                
                # 限制轨迹长度
                max_trail_length = 1000
                if len(x_data) > max_trail_length:
                    x_data = x_data[-max_trail_length:]
                    y_data = y_data[-max_trail_length:]
                
                self.planet_trails[planet].set_data(x_data, y_data)
                self.planet_trails[planet].set_visible(True)
            else:
                self.planet_trails[planet].set_data([], [])
                self.planet_trails[planet].set_visible(False)
            
            # 更新行星轨道可见性
            if self.orbit_visibility.get() and self.planet_visibility[planet].get():
                self.planet_orbits[planet].set_visible(True)
            else:
                self.planet_orbits[planet].set_visible(False)
        
        # 刷新画布
        self.canvas.draw_idle()
    
    def toggle_simulation(self):
        """切换模拟状态（开始/暂停）"""
        self.anim_running = not self.anim_running
        self.start_button.config(text="暂停" if self.anim_running else "开始")
    
    def reset_simulation(self):
        """重置模拟"""
        self.time_elapsed = 0
        
        # 清除所有轨迹
        for planet in list(self.planets.keys())[1:]:  # 跳过太阳
            self.planet_trails[planet].set_data([], [])
        
        # 更新时间显示
        self.time_label.config(text=f"时间: {self.time_elapsed:.2f} 地球年")
    
    def set_speed(self, value):
        """设置模拟速度"""
        self.speed_factor = float(value)
        self.speed_label.config(text=f"速度: {self.speed_factor:.1f}x")
    
    def update_visibility(self):
        """更新可见性设置"""
        # 立即更新行星和轨迹的可见性
        for planet in list(self.planets.keys())[1:]:  # 跳过太阳
            # 更新行星位置可见性
            if self.planet_visibility[planet].get():
                self.planet_points[planet].set_visible(True)
            else:
                self.planet_points[planet].set_visible(False)
            
            # 更新行星轨迹可见性
            if self.trail_visibility.get() and self.planet_visibility[planet].get():
                self.planet_trails[planet].set_visible(True)
            else:
                self.planet_trails[planet].set_visible(False)
            
            # 更新行星轨道可见性
            if self.orbit_visibility.get() and self.planet_visibility[planet].get():
                self.planet_orbits[planet].set_visible(True)
            else:
                self.planet_orbits[planet].set_visible(False)
        
        # 刷新画布
        self.canvas.draw_idle()

if __name__ == "__main__":
    root = tk.Tk()
    app = SolarSystemSimulation(root)
    root.mainloop()    