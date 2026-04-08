import tkinter as tk
from tkinter import messagebox
import copy
import random
import time

class GoGame:
    def __init__(self, master, board_size=19):
        self.master = master
        self.master.title("围棋人机对弈")
        self.board_size = board_size
        self.cell_size = 30
        self.board = [[0 for _ in range(board_size)] for _ in range(board_size)]
        self.current_player = 1  # 1: 人类(黑棋), 2: AI(白棋)
        self.game_over = False
        self.last_move = None
        self.scores = {"black": 0, "white": 0}
        self.move_history = []
        self.pass_count = 0
        
        # 创建UI组件
        self.create_widgets()
        
        # 初始化棋盘
        self.draw_board()
        
        # 绑定鼠标点击事件
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        
        # 开始游戏
        self.status_label.config(text="游戏开始 - 你执黑先行")
        self.update_player_display()

    def create_widgets(self):
        """创建UI组件"""
        # 主框架
        main_frame = tk.Frame(self.master)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 棋盘框架
        canvas_frame = tk.Frame(main_frame)
        canvas_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 画布
        canvas_width = self.cell_size * (self.board_size + 1)
        canvas_height = self.cell_size * (self.board_size + 1)
        self.canvas = tk.Canvas(
            canvas_frame, width=canvas_width, height=canvas_height, bg="#E8C197"
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # 滚动条
        scrollbar_x = tk.Scrollbar(canvas_frame, orient="horizontal", command=self.canvas.xview)
        scrollbar_x.pack(side="bottom", fill="x")
        scrollbar_y = tk.Scrollbar(canvas_frame, orient="vertical", command=self.canvas.yview)
        scrollbar_y.pack(side="right", fill="y")
        self.canvas.configure(xscrollcommand=scrollbar_x.set, yscrollcommand=scrollbar_y.set)
        self.canvas.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        
        # 信息框架
        info_frame = tk.Frame(main_frame, width=250, padx=10)
        info_frame.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 当前玩家标签
        self.player_label = tk.Label(
            info_frame, text="当前玩家: 黑棋(你)", font=("Arial", 14, "bold"), fg="black"
        )
        self.player_label.pack(pady=10)
        
        # 分数显示
        self.score_label = tk.Label(
            info_frame, text="黑棋(你): 0  白棋(AI): 0", font=("Arial", 12)
        )
        self.score_label.pack(pady=5)
        
        # 操作按钮
        button_frame = tk.Frame(info_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        self.restart_button = tk.Button(
            button_frame, text="重新开始", command=self.restart_game, width=12
        )
        self.restart_button.pack(side=tk.LEFT, padx=5)
        
        self.pass_button = tk.Button(
            button_frame, text="跳过回合", command=self.pass_move, width=12
        )
        self.pass_button.pack(side=tk.LEFT, padx=5)
        
        # 状态标签
        self.status_label = tk.Label(
            info_frame, text="准备开始游戏", font=("Arial", 10), wraplength=200
        )
        self.status_label.pack(pady=10, fill=tk.X)
        
        # 日志文本框
        self.log_frame = tk.LabelFrame(info_frame, text="游戏日志", font=("Arial", 10))
        self.log_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        self.log_text = tk.Text(self.log_frame, height=10, width=30, font=("Arial", 10))
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_text.config(state=tk.DISABLED)

    def draw_board(self):
        """绘制棋盘和棋子"""
        self.canvas.delete("all")
        
        # 绘制网格线
        for i in range(self.board_size):
            y = self.cell_size * (i + 1)
            self.canvas.create_line(
                self.cell_size, y, self.cell_size * self.board_size, y, width=1, fill="black"
            )
            x = self.cell_size * (i + 1)
            self.canvas.create_line(
                x, self.cell_size, x, self.cell_size * self.board_size, width=1, fill="black"
            )
        
        # 绘制星位
        star_points = [(3, 3), (3, self.board_size-4), (self.board_size-4, 3), (self.board_size-4, self.board_size-4)]
        if self.board_size >= 9:
            star_points.append((self.board_size//2, self.board_size//2))
        for x, y in star_points:
            if 0 <= x < self.board_size and 0 <= y < self.board_size:
                self.canvas.create_oval(
                    self.cell_size * (x + 1) - 4, self.cell_size * (y + 1) - 4,
                    self.cell_size * (x + 1) + 4, self.cell_size * (y + 1) + 4,
                    fill="black"
                )
        
        # 绘制棋子
        for row in range(self.board_size):
            for col in range(self.board_size):
                if self.board[row][col] != 0:
                    self.draw_stone(row, col, self.board[row][col])

    def draw_stone(self, row, col, player):
        """绘制单个棋子"""
        x = self.cell_size * (col + 1)
        y = self.cell_size * (row + 1)
        color = "black" if player == 1 else "white"
        outline = "black" if color == "white" else ""
        self.canvas.create_oval(
            x - self.cell_size/2 + 2, y - self.cell_size/2 + 2,
            x + self.cell_size/2 - 2, y + self.cell_size/2 - 2,
            fill=color, outline=outline, width=1, tags=f"stone_{row}_{col}"
        )

    def on_canvas_click(self, event):
        """处理棋盘点击事件"""
        if self.game_over or self.current_player == 2:  # 游戏结束或AI回合
            return
            
        # 计算落子位置
        col = round((event.x - self.cell_size) / self.cell_size)
        row = round((event.y - self.cell_size) / self.cell_size)
        
        # 检查坐标是否在棋盘范围内
        if 0 <= col < self.board_size and 0 <= row < self.board_size:
            # 检查该位置是否已有棋子
            if self.board[row][col] == 0:
                # 检查是否为合法落子
                if self.is_valid_move(row, col):
                    self.place_stone(row, col)
                    self.log_move(row, col, self.current_player, is_ai=False)
                    
                    # 检查游戏是否结束
                    if self.pass_count >= 2:
                        self.end_game()
                    else:
                        # AI回合
                        self.master.after(500, self.ai_make_move)
                else:
                    messagebox.showwarning("警告", "这是一个不合法的落子！")
            else:
                messagebox.showwarning("警告", "该位置已有棋子！")

    def ai_make_move(self):
        """AI落子"""
        if self.game_over or self.current_player == 1:  # 游戏结束或人类回合
            return
            
        self.status_label.config(text="AI思考中...")
        self.master.update()
        time.sleep(0.5)  # 思考延迟，增加真实感
        
        # 简单AI：优先选择能提子的位置，其次随机选择
        valid_moves = []
        capture_moves = []
        
        for row in range(self.board_size):
            for col in range(self.board_size):
                if self.board[row][col] == 0 and self.is_valid_move(row, col):
                    # 检查是否能提子
                    temp_board = copy.deepcopy(self.board)
                    temp_board[row][col] = 2  # AI是白棋
                    if self.can_capture(row, col, 1, temp_board):  # 检查能否提黑棋
                        capture_moves.append((row, col))
                    else:
                        valid_moves.append((row, col))
        
        # 如果有能提子的位置，优先选择
        if capture_moves:
            row, col = random.choice(capture_moves)
        elif valid_moves:
            row, col = random.choice(valid_moves)
        else:
            # 没有合法位置，pass
            self.pass_move()
            self.log_move(None, None, self.current_player, is_ai=True, is_pass=True)
            return
            
        self.place_stone(row, col)
        self.log_move(row, col, self.current_player, is_ai=True)
        
        # 检查游戏是否结束
        if self.pass_count >= 2:
            self.end_game()

    def place_stone(self, row, col):
        """在指定位置落子"""
        # 记录历史
        self.move_history.append(copy.deepcopy(self.board))
        
        # 放置棋子
        self.board[row][col] = self.current_player
        self.last_move = (row, col)
        self.draw_stone(row, col, self.current_player)
        
        # 提掉对方无气的棋子
        captured = self.remove_dead_stones(3 - self.current_player)
        
        # 检查劫争
        self.check_ko()
        
        # 更新分数
        self.calculate_score()
        
        # 重置连续pass计数
        self.pass_count = 0
        
        # 切换玩家
        self.current_player = 3 - self.current_player
        self.update_player_display()

    def pass_move(self):
        """玩家放弃回合"""
        # 记录历史
        self.move_history.append(copy.deepcopy(self.board))
        
        player_text = "黑棋(你)" if self.current_player == 1 else "白棋(AI)"
        self.status_label.config(text=f"{player_text} 放弃回合")
        self.log(f"{player_text} 放弃回合")
        
        # 增加连续pass计数
        self.pass_count += 1
        
        # 切换玩家
        self.current_player = 3 - self.current_player
        self.update_player_display()
        
        # 如果轮到AI，让AI落子
        if self.current_player == 2 and not self.game_over:
            self.master.after(500, self.ai_make_move)

    def is_valid_move(self, row, col, player=None):
        """检查落子是否合法"""
        if player is None:
            player = self.current_player
            
        # 检查位置是否在棋盘内且为空
        if not (0 <= row < self.board_size and 0 <= col < self.board_size):
            return False
        if self.board[row][col] != 0:
            return False
            
        # 临时放置棋子，检查是否有气
        temp_board = copy.deepcopy(self.board)
        temp_board[row][col] = player
        
        # 检查自身是否有气
        if not self.has_liberty(row, col, player, temp_board):
            # 检查是否能提掉对方棋子
            if not self.can_capture(row, col, 3 - player, temp_board):
                return False  # 禁入点
        
        # 检查劫争
        if self.last_move and self.check_ko_move(row, col, player):
            return False
            
        return True

    def has_liberty(self, row, col, player, board=None):
        """检查棋子或棋链是否有气"""
        if board is None:
            board = self.board
            
        if board[row][col] != player:
            return False
            
        visited = set()
        queue = [(row, col)]
        visited.add((row, col))
        
        while queue:
            r, c = queue.pop(0)
            # 检查四个方向
            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nr, nc = r + dr, c + dc
                if 0 <= nr < self.board_size and 0 <= nc < self.board_size:
                    if board[nr][nc] == 0:
                        return True  # 有气
                    if board[nr][nc] == player and (nr, nc) not in visited:
                        visited.add((nr, nc))
                        queue.append((nr, nc))
        return False

    def can_capture(self, row, col, opponent, board=None):
        """检查落子后是否能提掉对方棋子"""
        if board is None:
            board = self.board
            
        # 临时放置棋子
        temp_board = copy.deepcopy(board)
        temp_board[row][col] = self.current_player
        
        # 检查四个方向的对方棋子是否无气
        captured = False
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = row + dr, col + dc
            if 0 <= nr < self.board_size and 0 <= nc < self.board_size:
                if temp_board[nr][nc] == opponent:
                    if not self.has_liberty(nr, nc, opponent, temp_board):
                        captured = True
        return captured

    def remove_dead_stones(self, player, board=None):
        """移除无气的对方棋子"""
        if board is None:
            board = self.board
            
        dead_stones = []
        board_copy = copy.deepcopy(board)
        
        for row in range(self.board_size):
            for col in range(self.board_size):
                if board_copy[row][col] == player and not self.has_liberty(row, col, player, board_copy):
                    group = self.find_stone_group(row, col, player, board_copy)
                    dead_stones.extend(group)
        
        # 移除死棋
        for row, col in dead_stones:
            if board is self.board:  # 只在操作实际棋盘时更新UI
                self.board[row][col] = 0
                self.canvas.delete(f"stone_{row}_{col}")
        
        if dead_stones and board is self.board:
            self.draw_board()  # 重绘棋盘
        return len(dead_stones)

    def find_stone_group(self, row, col, player, board):
        """找到相连的同色棋子组"""
        group = []
        visited = set()
        queue = [(row, col)]
        visited.add((row, col))
        
        while queue:
            r, c = queue.pop(0)
            group.append((r, c))
            # 检查四个方向
            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nr, nc = r + dr, c + dc
                if 0 <= nr < self.board_size and 0 <= nc < self.board_size:
                    if board[nr][nc] == player and (nr, nc) not in visited:
                        visited.add((nr, nc))
                        queue.append((nr, nc))
        return group

    def check_ko_move(self, row, col, player):
        """检查是否违反劫争规则"""
        if not self.last_move:
            return False
            
        # 简化的劫争判断：防止立即反提同一子
        last_row, last_col = self.last_move
        
        # 临时放置棋子
        temp_board = copy.deepcopy(self.board)
        temp_board[row][col] = player
        
        # 检查是否能提子
        if self.can_capture(row, col, 3 - player, temp_board):
            # 如果提子后棋盘状态与上一步相同，则是劫争
            temp_board_after_capture = copy.deepcopy(temp_board)
            self.remove_dead_stones(3 - player, temp_board_after_capture)
            
            # 检查是否与两步前的状态相同
            if len(self.move_history) >= 2 and temp_board_after_capture == self.move_history[-2]:
                return True
                
        return False

    def check_ko(self):
        """检查并处理劫争"""
        # 简化实现，依赖check_ko_move
        pass

    def calculate_score(self):
        """计算双方分数"""
        # 标记活棋
        black_live = self.mark_live_stones(1)
        white_live = self.mark_live_stones(2)
        
        # 计算活棋数量
        self.scores["black"] = len(black_live)
        self.scores["white"] = len(white_live)
        
        # 计算目数（简化）
        black_territory = self.calculate_territory(1, black_live)
        white_territory = self.calculate_territory(2, white_live)
        
        self.scores["black"] += black_territory
        self.scores["white"] += white_territory
        
        # 更新分数显示
        self.score_label.config(text=f"黑棋(你): {self.scores['black']}  白棋(AI): {self.scores['white']}")

    def mark_live_stones(self, player):
        """标记活棋"""
        live_stones = set()
        board_copy = copy.deepcopy(self.board)
        
        for row in range(self.board_size):
            for col in range(self.board_size):
                if board_copy[row][col] == player and (row, col) not in live_stones:
                    if self.has_liberty(row, col, player, board_copy):
                        group = self.find_stone_group(row, col, player, board_copy)
                        live_stones.update(group)
        return live_stones

    def calculate_territory(self, player, live_stones):
        """计算目数（简化）"""
        territory = 0
        visited = set()
        
        for row in range(self.board_size):
            for col in range(self.board_size):
                if self.board[row][col] == 0 and (row, col) not in visited:
                    if self.is_territory(row, col, player, live_stones):
                        territory += 1
                        self.flood_fill(row, col, visited)
        return territory

    def is_territory(self, row, col, player, live_stones):
        """检查空点是否属于某方的目"""
        queue = [(row, col)]
        visited = set([(row, col)])
        is_territory = True
        
        while queue:
            r, c = queue.pop(0)
            # 检查四个方向
            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nr, nc = r + dr, c + dc
                if 0 <= nr < self.board_size and 0 <= nc < self.board_size:
                    if self.board[nr][nc] == 0 and (nr, nc) not in visited:
                        visited.add((nr, nc))
                        queue.append((nr, nc))
                    elif self.board[nr][nc] == 3 - player:  # 对方棋子
                        is_territory = False
                        break
            if not is_territory:
                break
                
        return is_territory

    def flood_fill(self, row, col, visited):
        """填充已计算的区域"""
        queue = [(row, col)]
        visited.add((row, col))
        
        while queue:
            r, c = queue.pop(0)
            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nr, nc = r + dr, c + dc
                if 0 <= nr < self.board_size and 0 <= nc < self.board_size:
                    if self.board[nr][nc] == 0 and (nr, nc) not in visited:
                        visited.add((nr, nc))
                        queue.append((nr, nc))

    def update_player_display(self):
        """更新当前玩家显示"""
        player_text = "黑棋(你)" if self.current_player == 1 else "白棋(AI)"
        player_color = "black" if self.current_player == 1 else "white"
        self.player_label.config(text=f"当前玩家: {player_text}", fg=player_color)

    def end_game(self):
        """结束游戏并计算胜负"""
        self.game_over = True
        self.status_label.config(text="游戏结束")
        
        # 最终计算分数
        self.calculate_score()
        
        # 应用贴目（黑贴3.75子）
        black_score = self.scores["black"]
        white_score = self.scores["white"] + 3.75  # 黑贴3.75子
        
        result = "平局！"
        if black_score > white_score:
            result = "恭喜，你赢了！"
        elif white_score > black_score:
            result = "AI获胜！"
            
        messagebox.showinfo("游戏结束", f"最终比分：\n黑棋(你): {black_score:.2f}\n白棋(AI): {white_score:.2f}\n\n{result}")
        self.status_label.config(text=f"游戏结束 - {result}")
        self.log(f"游戏结束 - {result}")

    def restart_game(self):
        """重新开始游戏"""
        self.board = [[0 for _ in range(self.board_size)] for _ in range(self.board_size)]
        self.current_player = 1
        self.game_over = False
        self.last_move = None
        self.scores = {"black": 0, "white": 0}
        self.move_history = []
        self.pass_count = 0
        
        self.draw_board()
        self.update_player_display()
        self.score_label.config(text="黑棋(你): 0  白棋(AI): 0")
        self.status_label.config(text="游戏开始 - 你执黑先行")
        
        # 清空日志
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)

    def log(self, message):
        """添加日志"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def log_move(self, row, col, player, is_ai=False, is_pass=False):
        """记录落子日志"""
        player_text = "黑棋(你)" if player == 1 else "白棋(AI)"
        if is_pass:
            message = f"{player_text} 放弃回合"
        else:
            # 转换为棋盘坐标（如A1, B2等）
            col_letter = chr(65 + col)  # A, B, C...
            row_number = row + 1
            message = f"{player_text} 在 {col_letter}{row_number} 落子"
        
        self.log(message)
        self.status_label.config(text=message)

if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("900x600")
    game = GoGame(root)
    root.mainloop()    