import random
import math
import threading
import queue
import time
import sys
import os
import tkinter as tk
from tkinter import ttk, font

# 全局参数
GRID_SIZE = 30  # 网格大小（适配GUI显示）
NUM_ROBOTS = 5
OBSTACLE_RATIO = 0.1
EVAPORATION_RATE = 0.1
DEPOSIT_RATE = 0.8
SENSOR_RANGE = 3
UN_CLEANED_BONUS = 8.0
EXPLORE_RATE = 0.2
SAFE_MAX_STEPS = 500
MOVE_STEP = 1
REFRESH_INTERVAL = 10  # GUI刷新间隔（ms）
CELL_SIZE = 25  # 每个格子的像素大小

# 线程安全队列：子线程→主线程传递仿真数据
sim_queue = queue.Queue(maxsize=1)
stop_event = threading.Event()  # 停止信号

class CleaningRobot:
    """扫地机器人类"""
    def __init__(self, id, grid_size, grid):
        self.id = id
        self.grid_size = grid_size
        # 深拷贝网格用于验证起始位置（避免原网格被修改）
        self.grid_ref = [row.copy() for row in grid]
        self.x, self.y = self._get_valid_start_pos()
        self.cleaned_cells = 0
        self.invalid_moves = 0
        self.last_valid_x = self.x
        self.last_valid_y = self.y

    def _get_valid_start_pos(self):
        """获取有效的起始位置（非障碍）"""
        while True:
            x = random.randint(0, self.grid_size-1)
            y = random.randint(0, self.grid_size-1)
            if self.grid_ref[x][y] != -1:
                return x, y

    def _get_path_to_uncleaned(self, grid, pheromone):
        """获取前往最近未清扫区域的路径"""
        uncleaned = []
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                # 仅收集：非障碍 + 未清扫 的格子
                if grid[i][j] == 0 and grid[i][j] != -1:
                    distance = abs(i - self.x) + abs(j - self.y)
                    uncleaned.append((distance, i, j))
        
        if not uncleaned:
            return None
        
        # 按距离排序，优先最近的未清扫区域
        uncleaned.sort(key=lambda x: x[0])
        target_dist, target_x, target_y = uncleaned[0]
        
        # 计算移动方向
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
        
        # 计算新位置
        nx = self.x + dx
        ny = self.y + dy
        
        # 验证新位置是否有效（在网格内 + 非障碍）
        if 0 <= nx < self.grid_size and 0 <= ny < self.grid_size:
            if grid[nx][ny] != -1:
                return (nx, ny)
        
        # 无法直接移动时，获取备选移动方案
        return self._get_alternative_move(grid, pheromone)

    def _get_alternative_move(self, grid, pheromone):
        """获取备选移动方案（基于信息素和探索率）"""
        possible_moves = []
        for dx in range(-SENSOR_RANGE, SENSOR_RANGE+1):
            for dy in range(-SENSOR_RANGE, SENSOR_RANGE+1):
                if dx == 0 and dy == 0:
                    continue
                nx = self.x + dx
                ny = self.y + dy
                # 验证位置有效性
                if 0 <= nx < self.grid_size and 0 <= ny < self.grid_size:
                    if grid[nx][ny] != -1:
                        # 计算移动优先级：未清扫区域加分，已清扫区域降权
                        if grid[nx][ny] == 0:
                            priority = pheromone[nx][ny] + UN_CLEANED_BONUS + random.uniform(0, EXPLORE_RATE)
                        else:
                            priority = pheromone[nx][ny] * 0.1
                        possible_moves.append((priority, nx, ny))
        
        # 按优先级排序，返回最优解
        if possible_moves:
            possible_moves.sort(reverse=True, key=lambda x: x[0])
            return (possible_moves[0][1], possible_moves[0][2])
        else:
            # 无有效移动时，停在原地
            return (self.x, self.y)

    def move(self, grid, pheromone):
        """机器人移动并清扫格子"""
        # 获取目标位置
        target_pos = self._get_path_to_uncleaned(grid, pheromone)
        if not target_pos:
            self.invalid_moves += 1
            return
        
        nx, ny = target_pos
        
        # 验证目标位置有效性
        if 0 <= nx < self.grid_size and 0 <= ny < self.grid_size and grid[nx][ny] != -1:
            self.x, self.y = nx, ny
            self.last_valid_x = nx
            self.last_valid_y = ny
        else:
            # 无效位置，回退到上一个有效位置
            self.x = self.last_valid_x
            self.y = self.last_valid_y
        
        # ========== 核心修复：仅当格子未清扫时，才标记为已清扫 ==========
        # 双重验证：确保是可清洁区域 + 未清扫状态
        if grid[self.x][self.y] == 0 and grid[self.x][self.y] != -1:
            # 标记为已清扫（关键：修改原网格）
            grid[self.x][self.y] = 1
            self.cleaned_cells += 1
            self.invalid_moves = 0
        else:
            self.invalid_moves += 1

class AntColonyCleaningSim:
    """Tkinter GUI版扫地机器人仿真（彻底修复进度与格子状态不一致BUG）"""
    def __init__(self, root):
        # ========== 核心修复1：初始化网格时，确保状态正确 ==========
        self.grid = []
        for i in range(GRID_SIZE):
            row = []
            for j in range(GRID_SIZE):
                row.append(0)  # 初始状态：未清扫
            self.grid.append(row)
        
        # 生成障碍（标记为-1）
        self._generate_obstacles()
        
        # ========== 核心修复2：重新统计基础数据（确保无误差） ==========
        # 1. 总可清洁区域：非障碍的格子总数
        self.total_cleanable = 0
        # 2. 未清扫区域：非障碍 + 未清扫的格子
        self.uncleaned_cells = []
        # 3. 已清扫区域：非障碍 + 已清扫的格子
        self.cleaned_cells = []
        
        for i in range(GRID_SIZE):
            for j in range(GRID_SIZE):
                if self.grid[i][j] != -1:  # 非障碍
                    self.total_cleanable += 1
                    if self.grid[i][j] == 0:
                        self.uncleaned_cells.append((i, j))
                    else:
                        self.cleaned_cells.append((i, j))
        
        # 初始化信息素（未清扫区域初始值2.0，障碍区域0.0）
        self.pheromone = []
        for i in range(GRID_SIZE):
            pheromone_row = []
            for j in range(GRID_SIZE):
                if self.grid[i][j] == 0 and self.grid[i][j] != -1:
                    pheromone_row.append(2.0)
                else:
                    pheromone_row.append(0.0)
            self.pheromone.append(pheromone_row)
        
        # 初始化机器人
        self.robots = [CleaningRobot(i, GRID_SIZE, self.grid) for i in range(NUM_ROBOTS)]
        
        # ========== 核心修复3：首次进度计算（严格统计） ==========
        self.current_progress = self._calculate_progress()
        self.current_step = 0
        self.is_complete = False  # 仅当uncleaned_cells为空时才为True
        
        # GUI初始化
        self.root = root
        self.root.title("扫地机器人仿真系统")
        self.root.geometry(f"{GRID_SIZE*CELL_SIZE + 300}x{GRID_SIZE*CELL_SIZE + 50}")
        self.root.resizable(False, False)
        
        # 设置字体
        self.font_normal = font.Font(family="Microsoft YaHei", size=10)
        self.font_bold = font.Font(family="Microsoft YaHei", size=12, weight="bold")
        
        # 创建主容器
        main_frame = ttk.Frame(root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 1. 网格显示区域
        self.canvas = tk.Canvas(
            main_frame, 
            width=GRID_SIZE*CELL_SIZE, 
            height=GRID_SIZE*CELL_SIZE,
            bg="white",
            borderwidth=2,
            relief="groove"
        )
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 2. 右侧信息面板
        info_frame = ttk.Frame(main_frame, width=280)
        info_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        
        # 信息面板标题
        title_label = ttk.Label(info_frame, text="仿真状态监控", font=self.font_bold)
        title_label.pack(pady=(0, 10))
        
        # 进度显示
        self.progress_var = tk.StringVar(value=f"清扫进度：{self.current_progress:.2%}")
        progress_label = ttk.Label(info_frame, textvariable=self.progress_var, font=self.font_normal)
        progress_label.pack(anchor=tk.W, pady=2)
        
        # 步数显示
        self.step_var = tk.StringVar(value=f"当前步数：{self.current_step}/{SAFE_MAX_STEPS}")
        step_label = ttk.Label(info_frame, textvariable=self.step_var, font=self.font_normal)
        step_label.pack(anchor=tk.W, pady=2)
        
        # 精准的清扫统计（已清扫/总可清洁/未清扫）
        self.cleaned_count = len(self.cleaned_cells)
        self.uncleaned_count = len(self.uncleaned_cells)
        self.cleaned_var = tk.StringVar(
            value=f"已清扫：{self.cleaned_count}/{self.total_cleanable} 格 | 未清扫：{self.uncleaned_count} 格"
        )
        cleaned_label = ttk.Label(info_frame, textvariable=self.cleaned_var, font=self.font_normal)
        cleaned_label.pack(anchor=tk.W, pady=2)
        
        # 任务状态
        self.status_var = tk.StringVar(value="任务状态：运行中")
        status_label = ttk.Label(info_frame, textvariable=self.status_var, font=self.font_normal)
        status_label.pack(anchor=tk.W, pady=2)
        
        # 进度条
        self.progress_bar = ttk.Progressbar(info_frame, orient=tk.HORIZONTAL, length=260, mode='determinate')
        self.progress_bar.pack(fill=tk.X, pady=10)
        self.progress_bar['value'] = self.current_progress * 100
        
        # 机器人统计标题
        robot_title = ttk.Label(info_frame, text="机器人统计", font=self.font_bold)
        robot_title.pack(anchor=tk.W, pady=(10, 5))
        
        # 机器人状态显示（动态更新）
        self.robot_vars = []
        for i in range(NUM_ROBOTS):
            var = tk.StringVar(value=f"机器人{i}：清扫0格 | 无效移动0次")
            self.robot_vars.append(var)
            label = ttk.Label(info_frame, textvariable=var, font=self.font_normal)
            label.pack(anchor=tk.W, pady=1)
        
        # 控制按钮
        control_frame = ttk.Frame(info_frame)
        control_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=(20, 0))
        
        self.stop_btn = ttk.Button(
            control_frame, 
            text="停止仿真", 
            command=self.stop_simulation,
            state=tk.NORMAL
        )
        self.stop_btn.pack(fill=tk.X, pady=2)
        
        # 初始化网格绘制（确保初始状态正确）
        self._draw_grid()
        
        # 初始化队列更新
        self._update_queue()

    def _generate_obstacles(self):
        """生成障碍（标记为-1，确保不影响清扫统计）"""
        num_obstacles = int(GRID_SIZE * GRID_SIZE * OBSTACLE_RATIO)
        obstacle_count = 0
        while obstacle_count < num_obstacles:
            x = random.randint(0, GRID_SIZE-1)
            y = random.randint(0, GRID_SIZE-1)
            # 仅在未标记为障碍的位置生成障碍
            if self.grid[x][y] != -1:
                self.grid[x][y] = -1
                obstacle_count += 1

    def _calculate_progress(self):
        """========== 核心修复4：彻底重构进度计算逻辑 =========="""
        # 重新统计所有格子状态（确保100%准确）
        self.cleaned_cells = []
        self.uncleaned_cells = []
        
        for i in range(GRID_SIZE):
            for j in range(GRID_SIZE):
                if self.grid[i][j] != -1:  # 非障碍区域
                    if self.grid[i][j] == 1:  # 已清扫
                        self.cleaned_cells.append((i, j))
                    elif self.grid[i][j] == 0:  # 未清扫
                        self.uncleaned_cells.append((i, j))
        
        # 计算核心数据
        self.cleaned_count = len(self.cleaned_cells)
        self.uncleaned_count = len(self.uncleaned_cells)
        
        # 进度计算：已清扫 / 总可清洁区域（排除障碍）
        if self.total_cleanable == 0:
            progress = 1.0
        else:
            progress = self.cleaned_count / self.total_cleanable
        
        # 仅当未清扫区域为空时，才标记为完成
        self.is_complete = (self.uncleaned_count == 0)
        
        # 调试输出（可选，验证统计准确性）
        # print(f"调试：已清扫{self.cleaned_count} | 未清扫{self.uncleaned_count} | 总可清洁{self.total_cleanable} | 进度{progress:.4f}")
        
        return progress

    def _update_pheromone(self):
        """更新信息素（仅影响移动策略，不影响进度统计）"""
        for i in range(GRID_SIZE):
            for j in range(GRID_SIZE):
                # 信息素蒸发
                self.pheromone[i][j] *= (1 - EVAPORATION_RATE)
        
        for i in range(GRID_SIZE):
            for j in range(GRID_SIZE):
                # 已清扫区域：减少信息素（避免重复访问）
                if self.grid[i][j] == 1 and self.grid[i][j] != -1:
                    self.pheromone[i][j] = max(0, self.pheromone[i][j] - DEPOSIT_RATE)
                # 未清扫区域：增加信息素（吸引机器人）
                elif self.grid[i][j] == 0 and self.grid[i][j] != -1:
                    self.pheromone[i][j] = min(5.0, self.pheromone[i][j] + 1.0)

    def step(self):
        """单步仿真计算（确保数据同步）"""
        if self.is_complete or self.current_step >= SAFE_MAX_STEPS:
            stop_event.set()
            return
        
        # 机器人移动（深拷贝网格避免线程冲突）
        grid_copy = [row.copy() for row in self.grid]
        for robot in self.robots:
            robot.move(grid_copy, self.pheromone)
        
        # 将修改后的网格同步回主网格
        self.grid = grid_copy
        
        # 更新信息素
        self._update_pheromone()
        
        # 重新计算进度（核心：每次step都重新统计）
        self.current_progress = self._calculate_progress()
        self.current_step += 1
        
        # 组装数据放入队列（确保GUI拿到最新状态）
        robot_positions = [(r.x, r.y) for r in self.robots]
        robot_stats = [(r.id, r.cleaned_cells, r.invalid_moves) for r in self.robots]
        
        try:
            sim_queue.get_nowait()  # 清空旧数据，避免堆积
        except queue.Empty:
            pass
        
        sim_queue.put({
            'grid': [row.copy() for row in self.grid],
            'robot_pos': robot_positions,
            'robot_stats': robot_stats,
            'progress': self.current_progress,
            'step': self.current_step,
            'is_complete': self.is_complete,
            'total_cleanable': self.total_cleanable,
            'cleaned_count': self.cleaned_count,
            'uncleaned_count': self.uncleaned_count
        })

    def simulation_worker(self):
        """仿真计算子线程（确保数据安全）"""
        while not stop_event.is_set() and not self.is_complete and self.current_step < SAFE_MAX_STEPS:
            self.step()
            time.sleep(0.01)  # 适当延时，避免CPU占用过高

    def _draw_grid(self):
        """========== 核心修复5：确保格子颜色与状态完全一致 =========="""
        self.canvas.delete("all")  # 清空画布
        
        # 绘制每个格子（严格按状态设置颜色）
        for i in range(GRID_SIZE):
            for j in range(GRID_SIZE):
                x1 = j * CELL_SIZE
                y1 = i * CELL_SIZE
                x2 = x1 + CELL_SIZE
                y2 = y1 + CELL_SIZE
                
                # 严格按状态设置颜色：
                # - 障碍：深紫色（#4B0082）
                # - 未清扫：浅紫色（#E6E6FA）
                # - 已清扫：浅绿色（#90EE90）
                if self.grid[i][j] == -1:
                    color = "#4B0082"
                elif self.grid[i][j] == 1:
                    color = "#90EE90"
                else:
                    color = "#E6E6FA"
                
                # 绘制格子
                self.canvas.create_rectangle(
                    x1, y1, x2, y2,
                    fill=color,
                    outline="#CCCCCC",
                    width=1
                )
        
        # 绘制机器人（红色圆点）
        for robot in self.robots:
            # 确保机器人位置在网格内
            rx = max(0, min(robot.y * CELL_SIZE + CELL_SIZE//2, GRID_SIZE*CELL_SIZE))
            ry = max(0, min(robot.x * CELL_SIZE + CELL_SIZE//2, GRID_SIZE*CELL_SIZE))
            self.canvas.create_oval(
                rx-8, ry-8, rx+8, ry+8,
                fill="red",
                outline="black",
                width=1,
                tags=f"robot_{robot.id}"
            )

    def _update_gui(self, data):
        """更新GUI显示（确保状态同步）"""
        # 同步网格数据
        self.grid = data['grid']
        
        # 重新绘制整个网格（确保颜色与状态一致）
        self._draw_grid()
        
        # 更新文本信息（严格使用队列中的精准数据）
        self.progress_var.set(f"清扫进度：{data['progress']:.2%}")
        self.step_var.set(f"当前步数：{data['step']}/{SAFE_MAX_STEPS}")
        self.cleaned_var.set(
            f"已清扫：{data['cleaned_count']}/{data['total_cleanable']} 格 | 未清扫：{data['uncleaned_count']} 格"
        )
        
        # 更新进度条
        self.progress_bar['value'] = data['progress'] * 100
        
        # 更新任务状态
        if data['is_complete']:
            self.status_var.set("任务状态：✅ 已完成（所有区域清扫完毕）")
        elif data['step'] >= SAFE_MAX_STEPS:
            self.status_var.set(f"任务状态：⚠️ 达到最大步数（未清扫：{data['uncleaned_count']} 格）")
        elif stop_event.is_set():
            self.status_var.set(f"任务状态：❌ 已停止（未清扫：{data['uncleaned_count']} 格）")
        else:
            self.status_var.set("任务状态：🔄 运行中")
        
        # 更新机器人统计
        for robot_id, cleaned, invalid in data['robot_stats']:
            self.robot_vars[robot_id].set(f"机器人{robot_id}：清扫{cleaned}格 | 无效移动{invalid}次")
        
        # 同步本地状态
        self.current_progress = data['progress']
        self.current_step = data['step']
        self.is_complete = data['is_complete']
        self.cleaned_count = data['cleaned_count']
        self.uncleaned_count = data['uncleaned_count']

    def _update_queue(self):
        """从队列读取数据并更新GUI（主线程安全）"""
        if stop_event.is_set():
            return
        
        try:
            # 读取最新仿真数据
            data = sim_queue.get_nowait()
            # 更新GUI
            self._update_gui(data)
            
        except queue.Empty:
            # 队列为空时，使用当前状态重绘（确保界面不卡顿）
            self._draw_grid()
        
        # 继续定时更新
        if not self.is_complete and not stop_event.is_set() and self.current_step < SAFE_MAX_STEPS:
            self.root.after(REFRESH_INTERVAL, self._update_queue)
        else:
            # 仿真结束，禁用停止按钮
            self.stop_btn.config(state=tk.DISABLED)

    def stop_simulation(self):
        """停止仿真（确保状态正确）"""
        stop_event.set()
        self.status_var.set(f"任务状态：❌ 用户已停止（未清扫：{self.uncleaned_count} 格）")
        self.stop_btn.config(state=tk.DISABLED)

    def run_simulation(self):
        """启动仿真（多线程）"""
        # 启动仿真子线程
        sim_thread = threading.Thread(target=self.simulation_worker, daemon=True)
        sim_thread.start()
        
        # 启动GUI更新循环
        self.root.after(REFRESH_INTERVAL, self._update_queue)
        
        # 窗口关闭时停止仿真
        self.root.protocol("WM_DELETE_WINDOW", self.stop_simulation)
        self.root.mainloop()

# 主程序入口
if __name__ == "__main__":
    try:
        root = tk.Tk()
        sim = AntColonyCleaningSim(root)
        sim.run_simulation()
    except Exception as e:
        stop_event.set()
        print(f"\n❌ 程序异常：{e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\n👋 仿真程序已退出")