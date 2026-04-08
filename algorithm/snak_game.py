import tkinter as tk
import random
import time
from datetime import datetime, timedelta

class SnakeGame:
    def __init__(self, master):
        self.master = master
        self.master.title("贪吃蛇")
        self.master.geometry("600x750")  # 增加窗口高度
        self.master.resizable(False, False)
        
        # 设置中文字体
        self.font_family = ("SimHei", "WenQuanYi Micro Hei", "Heiti TC")
        
        # 游戏参数
        self.width = 600  # 游戏区域宽度
        self.height = 600  # 游戏区域高度
        self.grid_size = 20  # 网格大小
        self.speed = 150  # 初始速度（毫秒）
        self.score = 0  # 分数
        self.game_over = False
        self.paused = False
        self.auto_mode = False  # 自动模式开关
        self.game_start_time = None  # 游戏开始时间
        self.game_duration = 0  # 游戏持续时间
        self.game_records = []  # 游戏记录列表
        
        # 颜色定义
        self.bg_color = "#000000"  # 背景色
        self.head_color = "#00CC00"  # 蛇头颜色
        self.food_color = "#FF0000"  # 食物颜色
        self.text_color = "#FFFFFF"  # 文字颜色
        
        # 随机颜色列表（蛇身可能的颜色）
        self.snake_colors = [
            "#FF5733", "#FFC300", "#DAF7A6", "#C70039", "#900C3F", 
            "#581845", "#FFC300", "#DAF7A6", "#FF5733", "#C70039",
            "#900C3F", "#581845", "#FF5733", "#C70039", "#900C3F"
        ]
        
        # 创建游戏界面
        self.create_widgets()
        
        # 初始化游戏
        self.reset_game()
        
        # 绑定键盘事件
        self.master.bind("<KeyPress>", self.key_press)
    
    def create_widgets(self):
        # 创建菜单栏
        self.menu_bar = tk.Menu(self.master)
        self.game_menu = tk.Menu(self.menu_bar, tearoff=0)
        self.game_menu.add_command(label="开始", command=self.start_game)
        self.game_menu.add_command(label="暂停", command=self.pause_game)
        self.game_menu.add_command(label="重置", command=self.reset_game)
        self.game_menu.add_separator()
        self.game_menu.add_command(label="自动模式", command=self.toggle_auto_mode)
        self.game_menu.add_separator()
        self.game_menu.add_command(label="查看记录", command=self.show_records)
        self.game_menu.add_separator()
        self.game_menu.add_command(label="退出", command=self.master.destroy)
        self.menu_bar.add_cascade(label="游戏", menu=self.game_menu)
        self.master.config(menu=self.menu_bar)
        
        # 创建顶部信息栏
        self.info_frame = tk.Frame(self.master, bg=self.bg_color, height=50)
        self.info_frame.pack(fill=tk.X)
        
        # 分数显示
        self.score_label = tk.Label(
            self.info_frame, 
            text="分数: 0", 
            font=(self.font_family[0], 16),
            bg=self.bg_color,
            fg=self.text_color
        )
        self.score_label.pack(side=tk.LEFT, padx=20, pady=10)
        
        # 等级显示
        self.level_label = tk.Label(
            self.info_frame, 
            text="等级: 1", 
            font=(self.font_family[0], 16),
            bg=self.bg_color,
            fg=self.text_color
        )
        self.level_label.pack(side=tk.RIGHT, padx=20, pady=10)
        
        # 创建游戏画布
        self.canvas = tk.Canvas(
            self.master, 
            width=self.width, 
            height=self.height, 
            bg=self.bg_color,
            highlightthickness=0
        )
        self.canvas.pack(pady=(10, 5))  # 调整画布的上下边距
        
        # 创建控制按钮框架
        self.control_frame = tk.Frame(self.master, bg=self.bg_color)
        self.control_frame.pack(fill=tk.X, pady=10)
        
        # 开始/暂停按钮
        self.start_pause_button = tk.Button(
            self.control_frame, 
            text="开始", 
            font=(self.font_family[0], 12),
            command=self.toggle_start_pause,
            bg="#4CAF50",
            fg="white",
            width=10
        )
        self.start_pause_button.pack(side=tk.LEFT, padx=10)
        
        # 自动模式按钮
        self.auto_button = tk.Button(
            self.control_frame, 
            text="自动模式", 
            font=(self.font_family[0], 12),
            command=self.toggle_auto_mode,
            bg="#2196F3",
            fg="white",
            width=10
        )
        self.auto_button.pack(side=tk.LEFT, padx=10)
        
        # 查看记录按钮
        self.records_button = tk.Button(
            self.control_frame, 
            text="查看记录", 
            font=(self.font_family[0], 12),
            command=self.show_records,
            bg="#9C27B0",
            fg="white",
            width=10
        )
        self.records_button.pack(side=tk.LEFT, padx=10)
        
        # 重置按钮
        self.reset_button = tk.Button(
            self.control_frame, 
            text="重置", 
            font=(self.font_family[0], 12),
            command=self.reset_game,
            bg="#F44336",
            fg="white",
            width=10
        )
        self.reset_button.pack(side=tk.RIGHT, padx=10)
    
    def reset_game(self):
        # 重置游戏状态
        self.snake = [(100, 100), (80, 100), (60, 100)]  # 蛇的初始位置
        
        # 初始化蛇身颜色列表
        self.snake_segment_colors = [
            self.head_color,  # 蛇头颜色
            random.choice(self.snake_colors),  # 第一节身体
            random.choice(self.snake_colors)   # 第二节身体
        ]
        
        self.direction = "Right"  # 初始方向
        self.next_direction = "Right"  # 下一个方向，防止反向移动
        self.food = self.create_food()  # 创建食物
        self.score = 0  # 重置分数
        self.speed = 150  # 重置速度
        self.game_over = False
        self.paused = False
        self.auto_mode = False
        self.auto_button.config(bg="#2196F3")
        self.game_start_time = None
        self.game_duration = 0
        
        # 更新UI
        self.score_label.config(text=f"分数: {self.score}")
        self.level_label.config(text=f"等级: {self.get_level()}")
        
        # 清空画布并绘制游戏元素
        self.canvas.delete("all")
        self.draw_snake()
        self.draw_food()
        
        # 更新按钮状态
        self.update_start_pause_button()
    
    def create_food(self):
        # 创建食物，确保不与蛇身重叠
        while True:
            x = random.randint(1, (self.width - self.grid_size) // self.grid_size) * self.grid_size
            y = random.randint(1, (self.height - self.grid_size) // self.grid_size) * self.grid_size
            
            # 检查食物是否与蛇身重叠
            if (x, y) not in self.snake:
                return (x, y)
    
    def draw_snake(self):
        # 绘制蛇
        self.canvas.delete("snake")
        
        # 绘制蛇头
        head_x, head_y = self.snake[0]
        self.canvas.create_rectangle(
            head_x, head_y, 
            head_x + self.grid_size, head_y + self.grid_size,
            fill=self.head_color,
            outline="",
            tags="snake"
        )
        
        # 绘制蛇身，每段使用不同颜色
        for i, segment in enumerate(self.snake[1:]):
            x, y = segment
            color = self.snake_segment_colors[i + 1]  # i+1 因为跳过了头部
            self.canvas.create_rectangle(
                x, y, 
                x + self.grid_size, y + self.grid_size,
                fill=color,
                outline="",
                tags="snake"
            )
    
    def draw_food(self):
        # 绘制食物
        self.canvas.delete("food")
        x, y = self.food
        self.canvas.create_oval(
            x, y, 
            x + self.grid_size, y + self.grid_size,
            fill=self.food_color,
            outline="",
            tags="food"
        )
    
    def move_snake(self):
        # 移动蛇
        if self.game_over or self.paused:
            return
        
        # 如果游戏刚开始，记录开始时间
        if self.game_start_time is None:
            self.game_start_time = time.time()
        
        # 如果是自动模式，计算最佳移动方向
        if self.auto_mode:
            self.auto_move()
        
        # 更新方向
        self.direction = self.next_direction
        
        # 获取蛇头位置
        head_x, head_y = self.snake[0]
        
        # 根据方向移动蛇头
        if self.direction == "Up":
            head_y -= self.grid_size
        elif self.direction == "Down":
            head_y += self.grid_size
        elif self.direction == "Left":
            head_x -= self.grid_size
        elif self.direction == "Right":
            head_x += self.grid_size
        
        # 检查是否撞到边界
        if (head_x < 0 or head_x >= self.width or 
            head_y < 0 or head_y >= self.height):
            self.game_over = True
            self.record_game_result()
            self.game_over_screen()
            return
        
        # 检查是否撞到自己
        if (head_x, head_y) in self.snake:
            self.game_over = True
            self.record_game_result()
            self.game_over_screen()
            return
        
        # 将新的头部添加到蛇身
        self.snake.insert(0, (head_x, head_y))
        # 为新的身体部分添加随机颜色
        self.snake_segment_colors.insert(1, random.choice(self.snake_colors))
        
        # 检查是否吃到食物
        if (head_x, head_y) == self.food:
            # 吃到食物，增加分数，生成新食物
            self.score += 10
            self.score_label.config(text=f"分数: {self.score}")
            self.level_label.config(text=f"等级: {self.get_level()}")
            self.food = self.create_food()
            self.draw_food()
            
            # 每得50分，速度增加
            if self.score % 50 == 0 and self.speed > 50:
                self.speed -= 10
        else:
            # 没吃到食物，移除尾部
            self.snake.pop()
            self.snake_segment_colors.pop()
        
        # 绘制更新后的蛇
        self.draw_snake()
        
        # 继续移动
        self.master.after(self.speed, self.move_snake)
    
    def get_level(self):
        # 根据分数计算等级
        return min(10, (self.score // 50) + 1)
    
    def record_game_result(self):
        # 记录游戏结果到文件
        if self.game_start_time:
            end_time = time.time()
            self.game_duration = end_time - self.game_start_time
            
            # 添加到记录列表
            record = {
                'score': self.score,
                'duration': self.game_duration,
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'level': self.get_level()
            }
            self.game_records.append(record)
            
            # 按分数排序记录
            self.game_records.sort(key=lambda x: x['score'], reverse=True)
            
            # 写入日志文件
            self.write_to_log(record)
    
    def write_to_log(self, record):
        # 将游戏记录写入日志文件
        try:
            with open('game.log', 'a', encoding='utf-8') as log_file:
                # 格式化记录为CSV格式
                log_line = f"{record['timestamp']},{record['score']},{self.format_duration(record['duration'])},{record['level']}\n"
                log_file.write(log_line)
        except Exception as e:
            print(f"记录日志失败: {e}")
    
    def format_duration(self, seconds):
        # 格式化游戏时长
        if seconds < 60:
            return f"{seconds:.1f}秒"
        else:
            minutes = seconds // 60
            remaining_seconds = seconds % 60
            return f"{int(minutes)}分{remaining_seconds:.1f}秒"
    
    def game_over_screen(self):
        # 显示游戏结束画面
        self.canvas.delete("all")
        self.canvas.create_text(
            self.width // 2, 
            self.height // 2 - 60, 
            text="游戏结束",
            font=(self.font_family[0], 36),
            fill=self.text_color
        )
        self.canvas.create_text(
            self.width // 2, 
            self.height // 2 - 10, 
            text=f"最终分数: {self.score}",
            font=(self.font_family[0], 24),
            fill=self.text_color
        )
        self.canvas.create_text(
            self.width // 2, 
            self.height // 2 + 30, 
            text=f"游戏时长: {self.format_duration(self.game_duration)}",
            font=(self.font_family[0], 24),
            fill=self.text_color
        )
        self.canvas.create_text(
            self.width // 2, 
            self.height // 2 + 70, 
            text="按开始按钮重新开始",
            font=(self.font_family[0], 16),
            fill=self.text_color
        )
        
        # 显示最高分
        if self.game_records:
            high_score = max(record['score'] for record in self.game_records)
            self.canvas.create_text(
                self.width // 2, 
                self.height // 2 + 110, 
                text=f"历史最高分: {high_score}",
                font=(self.font_family[0], 16),
                fill="#FFD700"  # 金色
            )
        
        # 更新按钮状态
        self.game_active = False
        self.update_start_pause_button()
        self.auto_mode = False
        self.auto_button.config(bg="#2196F3")
    
    def show_records(self):
        # 创建记录窗口
        records_window = tk.Toplevel(self.master)
        records_window.title("游戏记录")
        records_window.geometry("500x400")
        records_window.resizable(False, False)
        
        # 设置窗口位置，使其在主窗口旁边
        x = self.master.winfo_x() + self.master.winfo_width() + 10
        y = self.master.winfo_y()
        records_window.geometry(f"+{x}+{y}")
        
        # 创建标题
        title_label = tk.Label(
            records_window, 
            text="游戏记录", 
            font=(self.font_family[0], 20, "bold"),
            pady=10
        )
        title_label.pack()
        
        # 创建记录列表框架
        frame = tk.Frame(records_window)
        frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # 创建滚动条
        scrollbar = tk.Scrollbar(frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 创建列表框
        listbox = tk.Listbox(
            frame, 
            yscrollcommand=scrollbar.set, 
            font=(self.font_family[0], 12),
            selectbackground="#a6a6a6",
            width=50,
            height=15
        )
        listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=listbox.yview)
        
        # 添加记录到列表框
        if not self.game_records:
            listbox.insert(tk.END, "暂无游戏记录")
        else:
            listbox.insert(tk.END, "序号\t分数\t时长\t\t等级\t时间")
            listbox.insert(tk.END, "-----------------------------------------------------------")
            for i, record in enumerate(self.game_records, 1):
                duration_str = self.format_duration(record['duration'])
                listbox.insert(tk.END, f"{i}\t{record['score']}\t{duration_str}\t{record['level']}\t{record['timestamp']}")
        
        # 高亮显示最高分记录
        if self.game_records:
            high_score = max(record['score'] for record in self.game_records)
            for i, record in enumerate(self.game_records, 1):
                if record['score'] == high_score:
                    listbox.itemconfig(i+1, fg="#FFD700")  # 金色
        
        # 创建关闭按钮
        close_button = tk.Button(
            records_window, 
            text="关闭", 
            font=(self.font_family[0], 12),
            command=records_window.destroy,
            bg="#F44336",
            fg="white",
            width=10,
            pady=5
        )
        close_button.pack(pady=10)
    
    def toggle_start_pause(self):
        if self.game_over:
            self.reset_game()
            self.start_game()
        elif self.paused:
            self.paused = False
            self.canvas.delete("all")
            self.draw_snake()
            self.draw_food()
            if hasattr(self, 'game_active') and self.game_active:
                self.move_snake()
            self.update_start_pause_button()
        else:
            self.paused = True
            self.canvas.create_rectangle(
                self.width // 2 - 100, 
                self.height // 2 - 50, 
                self.width // 2 + 100, 
                self.height // 2 + 50,
                fill="black",
                outline="white",
                width=2
            )
            self.canvas.create_text(
                self.width // 2, 
                self.height // 2, 
                text="游戏暂停",
                font=(self.font_family[0], 24),
                fill=self.text_color
            )
            self.update_start_pause_button()
    
    def update_start_pause_button(self):
        if self.game_over:
            self.start_pause_button.config(text="开始", bg="#4CAF50")
        elif self.paused:
            self.start_pause_button.config(text="继续", bg="#FFC107")
        else:
            self.start_pause_button.config(text="暂停", bg="#FFC107")
    
    def start_game(self):
        # 开始游戏
        if self.game_over:
            self.reset_game()
        
        if not hasattr(self, 'game_active') or not self.game_active:
            self.game_active = True
            self.update_start_pause_button()
            self.move_snake()
    
    def pause_game(self):
        # 暂停/继续游戏
        if self.game_over:
            return
        
        self.paused = not self.paused
        self.update_start_pause_button()
        
        if self.paused:
            self.canvas.create_rectangle(
                self.width // 2 - 100, 
                self.height // 2 - 50, 
                self.width // 2 + 100, 
                self.height // 2 + 50,
                fill="black",
                outline="white",
                width=2
            )
            self.canvas.create_text(
                self.width // 2, 
                self.height // 2, 
                text="游戏暂停",
                font=(self.font_family[0], 24),
                fill=self.text_color
            )
        else:
            self.canvas.delete("all")
            self.draw_snake()
            self.draw_food()
            if hasattr(self, 'game_active') and self.game_active:
                self.move_snake()
    
    def toggle_auto_mode(self):
        # 切换自动模式
        if self.game_over:
            return
        
        self.auto_mode = not self.auto_mode
        
        if self.auto_mode:
            self.auto_button.config(bg="#4CAF50")  # 绿色表示开启
            if not hasattr(self, 'game_active') or not self.game_active:
                self.start_game()
        else:
            self.auto_button.config(bg="#2196F3")  # 蓝色表示关闭
    
    def auto_move(self):
        # 使用A*算法计算到食物的最佳路径
        path = self.find_path_astar(self.snake[0], self.food)
        
        if path and len(path) > 1:
            # 获取下一步的方向
            next_pos = path[1]
            head_x, head_y = self.snake[0]
            
            if next_pos[0] < head_x:
                self.next_direction = "Left"
            elif next_pos[0] > head_x:
                self.next_direction = "Right"
            elif next_pos[1] < head_y:
                self.next_direction = "Up"
            elif next_pos[1] > head_y:
                self.next_direction = "Down"
        else:
            # 如果找不到路径，尝试随机安全移动
            self.random_safe_move()
    
    def find_path_astar(self, start, goal):
        # A*寻路算法实现
        open_set = {start}
        closed_set = set()
        g_score = {start: 0}
        f_score = {start: self.heuristic(start, goal)}
        came_from = {}
        
        while open_set:
            # 选择f值最小的节点
            current = min(open_set, key=lambda pos: f_score[pos])
            
            if current == goal:
                # 重建路径
                path = [current]
                while current in came_from:
                    current = came_from[current]
                    path.append(current)
                path.reverse()
                return path
            
            open_set.remove(current)
            closed_set.add(current)
            
            # 获取所有可能的移动方向
            for dx, dy in [(-self.grid_size, 0), (self.grid_size, 0), (0, -self.grid_size), (0, self.grid_size)]:
                neighbor = (current[0] + dx, current[1] + dy)
                
                # 检查是否超出边界
                if (neighbor[0] < 0 or neighbor[0] >= self.width or 
                    neighbor[1] < 0 or neighbor[1] >= self.height):
                    continue
                
                # 检查是否与蛇身碰撞(忽略尾部，因为蛇在移动)
                if neighbor in self.snake[1:-1]:
                    continue
                
                tentative_g_score = g_score[current] + 1
                
                if neighbor in closed_set and tentative_g_score >= g_score.get(neighbor, float('inf')):
                    continue
                
                if tentative_g_score < g_score.get(neighbor, float('inf')):
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g_score
                    f_score[neighbor] = tentative_g_score + self.heuristic(neighbor, goal)
                    
                    if neighbor not in open_set:
                        open_set.add(neighbor)
        
        return None  # 没有找到路径
    
    def heuristic(self, a, b):
        # 曼哈顿距离作为启发式函数
        return abs(a[0] - b[0]) + abs(a[1] - b[1])
    
    def random_safe_move(self):
        # 在没有找到路径时，尝试随机安全移动
        possible_directions = []
        
        # 检查各个方向是否安全
        head_x, head_y = self.snake[0]
        
        # 上
        if (self.direction != "Down" and 
            head_y - self.grid_size >= 0 and 
            (head_x, head_y - self.grid_size) not in self.snake[1:]):
            possible_directions.append("Up")
        
        # 下
        if (self.direction != "Up" and 
            head_y + self.grid_size < self.height and 
            (head_x, head_y + self.grid_size) not in self.snake[1:]):
            possible_directions.append("Down")
        
        # 左
        if (self.direction != "Right" and 
            head_x - self.grid_size >= 0 and 
            (head_x - self.grid_size, head_y) not in self.snake[1:]):
            possible_directions.append("Left")
        
        # 右
        if (self.direction != "Left" and 
            head_x + self.grid_size < self.width and 
            (head_x + self.grid_size, head_y) not in self.snake[1:]):
            possible_directions.append("Right")
        
        # 如果有安全方向，随机选择一个
        if possible_directions:
            self.next_direction = random.choice(possible_directions)
        else:
            # 如果没有安全方向，只能冒险选择
            if "Up" not in self.direction and head_y - self.grid_size >= 0:
                self.next_direction = "Up"
            elif "Down" not in self.direction and head_y + self.grid_size < self.height:
                self.next_direction = "Down"
            elif "Left" not in self.direction and head_x - self.grid_size >= 0:
                self.next_direction = "Left"
            else:
                self.next_direction = "Right"
    
    def key_press(self, event):
        # 处理键盘事件
        key = event.keysym
        
        # 如果不是自动模式，允许用户控制
        if not self.auto_mode:
            # 防止180度转向
            if (key == "Up" and self.direction != "Down") or \
               (key == "Down" and self.direction != "Up") or \
               (key == "Left" and self.direction != "Right") or \
               (key == "Right" and self.direction != "Left"):
                self.next_direction = key
        
        # 暂停/继续游戏
        if key == "p" or key == "P":
            self.pause_game()
        
        # 切换自动模式
        if key == "a" or key == "A":
            self.toggle_auto_mode()
        
        # 查看记录
        if key == "l" or key == "L":
            self.show_records()
        
        # 重新开始游戏
        if key == "r" or key == "R" and self.game_over:
            self.reset_game()
            self.start_game()

if __name__ == "__main__":
    root = tk.Tk()
    game = SnakeGame(root)
    root.mainloop()    