import random
import math
import matplotlib.pyplot as plt
import matplotlib.animation as animation

# 定义全局参数
GRID_SIZE = 20  # 清扫区域网格大小
NUM_ROBOTS = 3  # 机器人数量
OBSTACLE_RATIO = 0.1  # 障碍占比
EVAPORATION_RATE = 0.05  # 信息素挥发率
DEPOSIT_RATE = 0.5  # 清扫后信息素沉积率
SENSOR_RANGE = 1  # 机器人感知范围（周围1格）

class CleaningRobot:
    """扫地机器人类，模拟单只蚂蚁的行为"""
    def __init__(self, id, grid_size):
        self.id = id  # 机器人ID
        self.grid_size = grid_size
        # 随机初始化位置（避开障碍）
        self.x = random.randint(0, grid_size-1)
        self.y = random.randint(0, grid_size-1)
        self.cleaned_cells = 0  # 已清扫格子数

    def move(self, grid, pheromone):
        """根据信息素和网格状态移动机器人"""
        # 感知周围可移动的方向（上下左右，且在网格内、非障碍）
        possible_moves = []
        for dx, dy in [(-1,0), (1,0), (0,-1), (0,1)]:
            nx = self.x + dx
            ny = self.y + dy
            if 0 <= nx < self.grid_size and 0 <= ny < self.grid_size:
                if grid[nx][ny] != -1:  # 不是障碍
                    # 计算该方向的优先级：信息素浓度越高，优先级越高
                    priority = pheromone[nx][ny] + random.uniform(0, 0.1)  # 加随机值避免死锁
                    possible_moves.append((priority, nx, ny))
        
        if possible_moves:
            # 选择优先级最高的方向移动
            possible_moves.sort(reverse=True, key=lambda x: x[0])
            _, self.x, self.y = possible_moves[0]
            # 清扫当前格子（如果未清扫）
            if grid[self.x][self.y] == 0:
                grid[self.x][self.y] = 1
                self.cleaned_cells += 1

class AntColonyCleaningSim:
    """蚂蚁群算法实现多机器人清扫仿真"""
    def __init__(self):
        # 初始化网格：0=未清扫，1=已清扫，-1=障碍
        self.grid = [[0 for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
        # 随机生成障碍
        self._generate_obstacles()
        # 初始化信息素矩阵：未清扫区域初始浓度1，已清扫/障碍0
        self.pheromone = [[1.0 if self.grid[i][j] == 0 else 0.0 for j in range(GRID_SIZE)] for i in range(GRID_SIZE)]
        # 初始化机器人
        self.robots = [CleaningRobot(i, GRID_SIZE) for i in range(NUM_ROBOTS)]
        # 记录清扫进度
        self.clean_progress = []

    def _generate_obstacles(self):
        """随机生成障碍"""
        num_obstacles = int(GRID_SIZE * GRID_SIZE * OBSTACLE_RATIO)
        for _ in range(num_obstacles):
            x = random.randint(0, GRID_SIZE-1)
            y = random.randint(0, GRID_SIZE-1)
            self.grid[x][y] = -1

    def _update_pheromone(self):
        """更新信息素：挥发 + 沉积"""
        # 1. 信息素全局挥发
        for i in range(GRID_SIZE):
            for j in range(GRID_SIZE):
                self.pheromone[i][j] *= (1 - EVAPORATION_RATE)
        
        # 2. 已清扫区域沉积低浓度信息素（标记为已完成，避免重复）
        for i in range(GRID_SIZE):
            for j in range(GRID_SIZE):
                if self.grid[i][j] == 1:
                    self.pheromone[i][j] = max(0, self.pheromone[i][j] - DEPOSIT_RATE)
                elif self.grid[i][j] == 0:
                    # 未清扫区域保持高浓度，吸引机器人
                    self.pheromone[i][j] = min(1, self.pheromone[i][j] + 0.1)

    def calculate_clean_progress(self):
        """计算清扫进度（已清扫格子数/总可清扫格子数）"""
        total_cleanable = sum(1 for i in range(GRID_SIZE) for j in range(GRID_SIZE) if self.grid[i][j] != -1)
        cleaned = sum(1 for i in range(GRID_SIZE) for j in range(GRID_SIZE) if self.grid[i][j] == 1)
        return cleaned / total_cleanable if total_cleanable > 0 else 1.0

    def step(self):
        """仿真一步：机器人移动+清扫 + 信息素更新"""
        # 所有机器人执行移动和清扫
        for robot in self.robots:
            robot.move(self.grid, self.pheromone)
        # 更新信息素
        self._update_pheromone()
        # 记录进度
        progress = self.calculate_clean_progress()
        self.clean_progress.append(progress)
        return progress

    def run_simulation(self, max_steps=100):
        """运行仿真直到清扫完成或达到最大步数"""
        steps = 0
        while steps < max_steps and self.calculate_clean_progress() < 1.0:
            self.step()
            steps += 1
        print(f"仿真结束，总步数：{steps}")
        for i, robot in enumerate(self.robots):
            print(f"机器人{i}清扫格子数：{robot.cleaned_cells}")

    def visualize(self):
        """可视化仿真过程"""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
        
        # 子图1：网格和机器人位置
        def update_frame(frame):
            self.step()
            ax1.clear()
            # 绘制网格
            im = ax1.imshow(self.grid, cmap='gray', vmin=-1, vmax=1)
            # 标记机器人位置（红色点）
            robot_x = [r.x for r in self.robots]
            robot_y = [r.y for r in self.robots]
            ax1.scatter(robot_y, robot_x, c='red', s=50, label='Robots')
            ax1.set_title(f"Step {frame+1} | Clean Progress: {self.clean_progress[-1]:.2%}")
            ax1.legend()
            
            # 子图2：清扫进度曲线
            ax2.clear()
            ax2.plot(self.clean_progress, 'b-')
            ax2.set_xlabel('Step')
            ax2.set_ylabel('Clean Progress')
            ax2.set_ylim(0, 1)
            ax2.set_title('Clean Progress Over Time')
            return im,
        
        ani = animation.FuncAnimation(fig, update_frame, frames=100, interval=200, blit=True)
        plt.tight_layout()
        plt.show()

# 运行仿真
if __name__ == "__main__":
    sim = AntColonyCleaningSim()
    # 可视化仿真过程（也可以直接运行sim.run_simulation()）
    sim.visualize()