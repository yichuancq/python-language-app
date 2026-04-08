import random
import math
import itertools
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import matplotlib.colors as mcolors

# 全局参数（优化路径规划+显示稳定性）
GRID_SIZE = 50
NUM_ROBOTS = 10
OBSTACLE_RATIO = 0.1
EVAPORATION_RATE = 0.1
DEPOSIT_RATE = 0.8
SENSOR_RANGE = 3  # 扩大感知范围，解决机器人找不到未清扫区域问题
ANIMATION_INTERVAL = 50
UN_CLEANED_BONUS = 8.0  # 提高未清扫区域吸引力
EXPLORE_RATE = 0.2  # 增加探索率，避免局部最优
SAFE_MAX_STEPS = 1000
MOVE_STEP = 1  # 移动步长，确保机器人能逐步到达远区域

class CleaningRobot:
    """扫地机器人（修复显示消失+优化路径规划）"""
    def __init__(self, id, grid_size, grid):
        self.id = id
        self.grid_size = grid_size
        self.x, self.y = self._get_valid_start_pos(grid)
        self.cleaned_cells = 0
        self.invalid_moves = 0
        # 记录历史位置，防止位置越界
        self.last_valid_x = self.x
        self.last_valid_y = self.y

    def _get_valid_start_pos(self, grid):
        """获取有效初始位置"""
        while True:
            x = random.randint(0, self.grid_size-1)
            y = random.randint(0, self.grid_size-1)
            if grid[x][y] != -1:
                return x, y

    def _get_path_to_uncleaned(self, grid, pheromone):
        """获取到最近未清扫区域的路径（解决机器人到不了未清扫区域问题）"""
        # 1. 找到所有未清扫区域
        uncleaned = []
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                if grid[i][j] == 0:
                    # 计算距离当前位置的曼哈顿距离
                    distance = abs(i - self.x) + abs(j - self.y)
                    uncleaned.append((distance, i, j))
        
        if not uncleaned:
            return None
        
        # 2. 优先选择最近的未清扫区域
        uncleaned.sort(key=lambda x: x[0])
        target_dist, target_x, target_y = uncleaned[0]
        
        # 3. 计算向目标移动的下一步
        dx = 0
        dy = 0
        if self.x < target_x:
            dx = MOVE_STEP
        elif self.x > target_x:
            dx = -MOVE_STEP
        
        if self.y < target_y:
            dy = MOVE_STEP
        elif self.y > target_y:
            dy = -MOVE_STEP
        
        # 4. 验证下一步是否有效（非障碍+在网格内）
        nx = self.x + dx
        ny = self.y + dy
        if 0 <= nx < self.grid_size and 0 <= ny < self.grid_size:
            if grid[nx][ny] != -1:
                return (nx, ny)
        
        # 5. 如果目标方向不可达，选择次优方向
        return self._get_alternative_move(grid, pheromone)

    def _get_alternative_move(self, grid, pheromone):
        """获取备选移动方向（确保机器人总有移动方向）"""
        possible_moves = []
        for dx in range(-SENSOR_RANGE, SENSOR_RANGE+1):
            for dy in range(-SENSOR_RANGE, SENSOR_RANGE+1):
                if dx == 0 and dy == 0:
                    continue
                nx = self.x + dx
                ny = self.y + dy
                if 0 <= nx < self.grid_size and 0 <= ny < self.grid_size:
                    if grid[nx][ny] != -1:
                        if grid[nx][ny] == 0:
                            priority = pheromone[nx][ny] + UN_CLEANED_BONUS + random.uniform(0, EXPLORE_RATE)
                        else:
                            priority = pheromone[nx][ny] * 0.1
                        possible_moves.append((priority, nx, ny))
        
        if possible_moves:
            possible_moves.sort(reverse=True, key=lambda x: x[0])
            return (possible_moves[0][1], possible_moves[0][2])
        else:
            # 无有效移动时，返回当前位置
            return (self.x, self.y)

    def move(self, grid, pheromone):
        """优化移动逻辑：确保机器人能到达所有未清扫区域+位置稳定"""
        # 1. 获取目标位置
        target_pos = self._get_path_to_uncleaned(grid, pheromone)
        if not target_pos:
            # 无未清扫区域
            self.invalid_moves += 1
            return
        
        nx, ny = target_pos
        
        # 2. 验证位置有效性（核心：防止机器人位置越界/消失）
        if 0 <= nx < self.grid_size and 0 <= ny < self.grid_size:
            self.x, self.y = nx, ny
            self.last_valid_x = nx
            self.last_valid_y = ny
        else:
            # 回退到上一个有效位置
            self.x = self.last_valid_x
            self.y = self.last_valid_y
        
        # 3. 清扫逻辑
        if grid[self.x][self.y] == 0:
            grid[self.x][self.y] = 1
            self.cleaned_cells += 1
            self.invalid_moves = 0
        else:
            self.invalid_moves += 1

class AntColonyCleaningSim:
    """仿真主类（修复进度更新+机器人显示）"""
    def __init__(self):
        self.grid = [[0 for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
        self._generate_obstacles()
        self.pheromone = [[2.0 if self.grid[i][j] == 0 else 0.0 for j in range(GRID_SIZE)] for i in range(GRID_SIZE)]
        self.robots = [CleaningRobot(i, GRID_SIZE, self.grid) for i in range(NUM_ROBOTS)]
        self.clean_progress = [self.calculate_clean_progress()]
        self.is_complete = False
        self.current_step = 0
        self.ani = None
        # 用于强制更新标题的文本对象
        self.title_obj = None

    def _generate_obstacles(self):
        """生成障碍（避免障碍过多导致机器人无法通行）"""
        num_obstacles = int(GRID_SIZE * GRID_SIZE * OBSTACLE_RATIO)
        obstacle_count = 0
        while obstacle_count < num_obstacles:
            x = random.randint(0, GRID_SIZE-1)
            y = random.randint(0, GRID_SIZE-1)
            if self.grid[x][y] != -1:
                self.grid[x][y] = -1
                obstacle_count += 1

    def _update_pheromone(self):
        """更新信息素"""
        for i in range(GRID_SIZE):
            for j in range(GRID_SIZE):
                self.pheromone[i][j] *= (1 - EVAPORATION_RATE)
        
        for i in range(GRID_SIZE):
            for j in range(GRID_SIZE):
                if self.grid[i][j] == 1:
                    self.pheromone[i][j] = max(0, self.pheromone[i][j] - DEPOSIT_RATE)
                elif self.grid[i][j] == 0:
                    self.pheromone[i][j] = min(5.0, self.pheromone[i][j] + 1.0)  # 提高未清扫区域信息素

    def calculate_clean_progress(self):
        """计算清扫进度"""
        total_cleanable = sum(1 for i in range(GRID_SIZE) for j in range(GRID_SIZE) if self.grid[i][j] != -1)
        cleaned = sum(1 for i in range(GRID_SIZE) for j in range(GRID_SIZE) if self.grid[i][j] == 1)
        progress = cleaned / total_cleanable if total_cleanable > 0 else 1.0
        self.is_complete = (progress >= 1.0)
        return progress

    def step(self):
        """仿真一步"""
        if self.is_complete or self.current_step >= SAFE_MAX_STEPS:
            return self.clean_progress[-1]
        
        for robot in self.robots:
            robot.move(self.grid, self.pheromone)
        
        self._update_pheromone()
        current_progress = self.calculate_clean_progress()
        self.current_step += 1
        return current_progress

    def run_simulation(self):
        """运行仿真"""
        while not self.is_complete and self.current_step < SAFE_MAX_STEPS:
            progress = self.step()
            self.clean_progress.append(progress)
        
        total_invalid = sum(robot.invalid_moves for robot in self.robots)
        avg_invalid = total_invalid / NUM_ROBOTS if NUM_ROBOTS > 0 else 0
        
        print(f"\n===== 仿真统计 =====")
        print(f"总步数：{self.current_step}")
        print(f"最终清扫进度：{self.clean_progress[-1]:.2%}")
        total_cleaned = sum(robot.cleaned_cells for robot in self.robots)
        print(f"所有机器人总清扫格子数：{total_cleaned}")
        print(f"机器人平均无效移动次数：{avg_invalid:.1f}")
        
        # 检查未清扫区域
        uncleaned = sum(1 for i in range(GRID_SIZE) for j in range(GRID_SIZE) if self.grid[i][j] == 0)
        print(f"未清扫区域数量：{uncleaned}")
        
        if self.is_complete:
            print("✅ 清扫任务已完全完成！")
        else:
            print("⚠️ 已达到安全兜底步数，仿真终止")
        for i, robot in enumerate(self.robots):
            print(f"机器人{i} - 清扫数：{robot.cleaned_cells} | 无效移动：{robot.invalid_moves}")

    def visualize(self):
        """可视化（修复进度更新+机器人显示）"""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 7))
        
        # 自定义配色
        colors = ['#4B0082', '#E6E6FA', '#90EE90']
        cmap = mcolors.LinearSegmentedColormap.from_list('custom_cmap', colors, N=3)
        
        # 初始化网格
        im = ax1.imshow(self.grid, cmap=cmap, vmin=-1, vmax=1)
        
        # 初始化机器人散点（核心：保存散点对象，确保更新不丢失）
        robot_x = [r.x for r in self.robots]
        robot_y = [r.y for r in self.robots]
        self.robot_scatter = ax1.scatter(
            robot_y, robot_x,  # 注意：matplotlib是(y,x)坐标
            c='red', s=60, marker='o', edgecolors='black', linewidth=1.5, zorder=10
        )
        
        # 初始化标题（保存文本对象用于强制更新）
        self.title_obj = ax1.set_title(
            f"Step 0 | Clean Progress: {self.clean_progress[0]:.2%}",
            fontsize=12, fontweight='bold'
        )
        ax1.set_xlabel("Grid Y", fontsize=10)
        ax1.set_ylabel("Grid X", fontsize=10)
        ax1.legend(['Robots'], loc='upper right')
        ax1.set_xlim(-1, GRID_SIZE)  # 扩展x轴范围，防止机器人出界
        ax1.set_ylim(-1, GRID_SIZE)  # 扩展y轴范围
        
        # 进度曲线
        self.progress_line, = ax2.plot([0], [self.clean_progress[0]], 'b-', linewidth=2)
        ax2.set_xlabel('Step', fontsize=12)
        ax2.set_ylabel('Clean Progress', fontsize=12)
        ax2.set_ylim(0, 1.05)
        ax2.set_xlim(0, SAFE_MAX_STEPS)
        ax2.set_title('Clean Progress Over Time', fontsize=12)
        ax2.grid(True, alpha=0.3)

        def update_frame(frame):
            """帧更新函数（修复所有问题）"""
            # 终止条件
            if self.is_complete or self.current_step >= SAFE_MAX_STEPS:
                return im, self.robot_scatter, self.progress_line, self.title_obj,
            
            # 执行仿真步骤
            new_progress = self.step()
            self.clean_progress.append(new_progress)
            
            # 1. 更新网格显示
            im.set_data(self.grid)
            
            # 2. 更新机器人位置（核心：确保所有机器人都显示）
            robot_pos = []
            for robot in self.robots:
                # 再次验证位置有效性
                rx = max(0, min(robot.x, GRID_SIZE-1))
                ry = max(0, min(robot.y, GRID_SIZE-1))
                robot_pos.append([ry, rx])  # matplotlib坐标是(y,x)
            
            # 强制更新散点位置（防止消失）
            self.robot_scatter.set_offsets(robot_pos)
            
            # 3. 强制更新进度标题（核心修复：确保实时更新）
            latest_progress = self.clean_progress[-1]
            self.title_obj.set_text(f"Step {self.current_step} | Clean Progress: {latest_progress:.2%}")
            
            # 4. 更新进度曲线
            self.progress_line.set_data(range(len(self.clean_progress)), self.clean_progress)
            ax2.set_xlim(0, min(self.current_step, SAFE_MAX_STEPS))
            
            # 完成提示
            if self.is_complete:
                print(f"\n✅ 清扫完成！总耗时步数：{self.current_step}")
                self.ani.event_source.stop()
            
            return im, self.robot_scatter, self.progress_line, self.title_obj,
        
        # 创建动画
        self.ani = animation.FuncAnimation(
            fig, update_frame,
            frames=itertools.count(),
            interval=ANIMATION_INTERVAL,
            blit=True,
            repeat=False,
            cache_frame_data=False
        )
        
        plt.tight_layout()
        plt.show()

# 运行仿真
if __name__ == "__main__":
    sim = AntColonyCleaningSim()
    sim.visualize()
    sim.run_simulation()