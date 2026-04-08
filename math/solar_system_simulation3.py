import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation
from matplotlib.widgets import Button, Slider

# 设置中文字体支持
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]

def main():
    # 太阳的位置（假设在坐标原点）
    sun_x = 0
    sun_y = 0

    # 行星轨道半径（单位：AU，天文单位）
    planet_radii = [0.39, 0.72, 1.0, 1.52, 5.2, 9.54, 19.18, 30.07]
    # 行星名称
    planet_names = ['水星', '金星', '地球', '火星', '木星', '土星', '天王星', '海王星']
    # 行星公转周期（单位：年）
    planet_periods = [0.24, 0.62, 1.0, 1.88, 11.86, 29.46, 84.01, 164.8]
    # 行星颜色
    planet_colors = ['gray', 'orange', 'blue', 'red', 'brown', 'goldenrod', 'lightblue', 'darkblue']
    # 行星大小比例
    planet_sizes = [0.38, 0.95, 1.0, 0.53, 11.2, 9.45, 4.0, 3.88]

    # 创建图形和轴
    fig = plt.figure(figsize=(10, 8))
    gs = fig.add_gridspec(1, 1, bottom=0.15, top=0.95)
    ax = fig.add_subplot(gs[0, 0])

    # 设置按钮和滑块的位置
    axpause = fig.add_axes([0.1, 0.05, 0.1, 0.04])
    axreset = fig.add_axes([0.25, 0.05, 0.1, 0.04])
    axspeed = fig.add_axes([0.45, 0.05, 0.4, 0.03])

    # 创建按钮和滑块
    btn_pause = Button(axpause, '暂停')
    btn_reset = Button(axreset, '重置')
    slider_speed = Slider(axspeed, '速度', 0.1, 10.0, valinit=1.0)

    # 绘制太阳
    sun_plot, = ax.plot([sun_x], [sun_y], 'yo', markersize=20, label='太阳')

    # 初始化行星位置和轨迹
    planet_plots = []
    planet_trails = []
    planet_trail_x = [[] for _ in range(len(planet_names))]
    planet_trail_y = [[] for _ in range(len(planet_names))]
    max_trail_length = 300  # 轨迹最大长度

    for i in range(len(planet_names)):
        # 行星位置点
        planet_plot, = ax.plot([], [], 'o', color=planet_colors[i], 
                            markersize=3*planet_sizes[i], label=planet_names[i])
        planet_plots.append(planet_plot)
        
        # 行星轨迹线
        trail_plot, = ax.plot([], [], '-', color=planet_colors[i], alpha=0.5, linewidth=1)
        planet_trails.append(trail_plot)

    # 设置图表
    ax.set_xlabel('X (AU)')
    ax.set_ylabel('Y (AU)')
    ax.set_title('太阳系八大行星运动模拟')
    ax.legend(loc='upper right')
    ax.axis('equal')
    ax.set_xlim(-35, 35)
    ax.set_ylim(-35, 35)

    # 添加网格
    ax.grid(True, linestyle='--', alpha=0.7)

    # 动画控制变量
    paused = False
    current_time = 0
    speed_factor = 1.0

    # 初始化函数
    def init():
        sun_plot.set_data([sun_x], [sun_y])
        for plot in planet_plots:
            plot.set_data([], [])
        for trail in planet_trails:
            trail.set_data([], [])
        return [sun_plot] + planet_plots + planet_trails

    # 更新函数
    def update(frame):
        nonlocal current_time, paused
        
        if not paused:
            current_time += 0.01 * speed_factor
            
            # 更新行星位置
            for i in range(len(planet_names)):
                # 计算行星在轨道上的位置
                angle = 2 * np.pi * current_time / planet_periods[i]
                x = planet_radii[i] * np.cos(angle)
                y = planet_radii[i] * np.sin(angle)
                
                # 更新行星位置点
                planet_plots[i].set_data([x], [y])
                
                # 更新行星轨迹
                planet_trail_x[i].append(x)
                planet_trail_y[i].append(y)
                
                # 限制轨迹长度
                if len(planet_trail_x[i]) > max_trail_length:
                    planet_trail_x[i] = planet_trail_x[i][-max_trail_length:]
                    planet_trail_y[i] = planet_trail_y[i][-max_trail_length:]
                    
                planet_trails[i].set_data(planet_trail_x[i], planet_trail_y[i])
        
        return [sun_plot] + planet_plots + planet_trails

    # 按钮回调函数
    def pause_animation(event):
        nonlocal paused
        paused = not paused
        btn_pause.label.set_text('继续' if paused else '暂停')

    def reset_animation(event):
        nonlocal current_time, paused
        current_time = 0
        paused = False
        btn_pause.label.set_text('暂停')
        for i in range(len(planet_names)):
            planet_trail_x[i].clear()
            planet_trail_y[i].clear()

    def update_speed(val):
        nonlocal speed_factor
        speed_factor = val

    # 连接按钮和滑块的回调函数
    btn_pause.on_clicked(pause_animation)
    btn_reset.on_clicked(reset_animation)
    slider_speed.on_changed(update_speed)

    # 创建动画
    ani = FuncAnimation(fig, update, init_func=init, frames=np.arange(0, 1000), 
                        interval=20, blit=True)

    plt.show()

if __name__ == "__main__":
    main()    