import numpy as np
import random
import matplotlib.pyplot as plt
from collections import deque
import time
import pygame

# 游戏环境类
class SnakeEnv:
    def __init__(self, width=10, height=10):
        self.width = width
        self.height = height
        self.reset()
    
    def reset(self):
        # 初始化蛇的位置和方向
        self.snake = deque([(self.width//2, self.height//2)])
        self.direction = random.choice([(0,1), (0,-1), (1,0), (-1,0)])  # 上下左右
        self.directions = [(0,1), (0,-1), (1,0), (-1,0)]
        
        # 生成食物
        self.generate_food()
        
        # 游戏状态
        self.done = False
        self.reward = 0
        self.score = 0
        self.steps = 0
        self.max_steps = self.width * self.height * 10
        
        return self.get_state()
    
    def generate_food(self):
        while True:
            food = (random.randint(0, self.width-1), random.randint(0, self.height-1))
            if food not in self.snake:
                self.food = food
                break
    
    def step(self, action):
        # 根据action改变方向
        if action == 0:  # 保持当前方向
            pass
        elif action == 1:  # 向左转
            idx = self.directions.index(self.direction)
            self.direction = self.directions[(idx+1) % 4]
        elif action == 2:  # 向右转
            idx = self.directions.index(self.direction)
            self.direction = self.directions[(idx-1) % 4]
        
        # 计算新的头部位置
        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])
        
        # 检查是否撞墙
        if (new_head[0] < 0 or new_head[0] >= self.width or
            new_head[1] < 0 or new_head[1] >= self.height):
            self.done = True
            self.reward = -100
            return self.get_state(), self.reward, self.done, self.score
        
        # 检查是否撞到自己
        if new_head in self.snake:
            self.done = True
            self.reward = -100
            return self.get_state(), self.reward, self.done, self.score
        
        # 检查是否吃到食物
        if new_head == self.food:
            self.snake.appendleft(new_head)
            self.score += 1
            self.reward = 100
            self.generate_food()
            self.steps = 0
        else:
            self.snake.appendleft(new_head)
            self.snake.pop()
            self.reward = -0.1  # 惩罚每一步的延迟
            self.steps += 1
        
        # 检查是否超时
        if self.steps > self.max_steps:
            self.done = True
        
        return self.get_state(), self.reward, self.done, self.score
    
    def get_state(self):
        head = self.snake[0]
        
        # 计算食物的相对位置
        food_dir = (
            1 if self.food[0] > head[0] else -1 if self.food[0] < head[0] else 0,
            1 if self.food[1] > head[1] else -1 if self.food[1] < head[1] else 0
        )
        
        # 检测四个方向的障碍物
        obstacles = [0, 0, 0, 0]  # 上右下左
        for i, (dx, dy) in enumerate(self.directions):
            x, y = head[0] + dx, head[1] + dy
            if x < 0 or x >= self.width or y < 0 or y >= self.height or (x, y) in self.snake:
                obstacles[i] = 1
        
        # 简化状态：食物方向和障碍物
        state = (
            food_dir[0], food_dir[1],
            obstacles[0], obstacles[1], obstacles[2], obstacles[3]
        )
        
        return state
    
    def render(self):
        # 简单文本渲染
        grid = [[0 for _ in range(self.width)] for _ in range(self.height)]
        for x, y in self.snake:
            grid[y][x] = 1
        x, y = self.food
        grid[y][x] = 2
        
        for row in grid:
            print(''.join(['■' if cell == 1 else '★' if cell == 2 else '□' for cell in row]))
        print(f"Score: {self.score}")
        print()

# Q-learning智能体
class QLearningAgent:
    def __init__(self, state_size, action_size):
        self.state_size = state_size
        self.action_size = action_size
        self.q_table = {}
        self.epsilon = 1.0  # 探索率
        self.epsilon_min = 0.01
        self.epsilon_decay = 0.995
        self.gamma = 0.95  # 折扣因子
        self.alpha = 0.1   # 学习率
    
    def get_action(self, state):
        # ε-贪婪策略
        if np.random.uniform(0, 1) < self.epsilon:
            return random.randrange(self.action_size)
        
        state_key = str(state)
        if state_key not in self.q_table:
            self.q_table[state_key] = [0] * self.action_size
        
        return np.argmax(self.q_table[state_key])
    
    def update(self, state, action, reward, next_state, done):
        state_key = str(state)
        next_state_key = str(next_state)
        
        # 初始化Q值
        if state_key not in self.q_table:
            self.q_table[state_key] = [0] * self.action_size
        if next_state_key not in self.q_table:
            self.q_table[next_state_key] = [0] * self.action_size
        
        # Q-learning更新公式
        current_q = self.q_table[state_key][action]
        max_next_q = max(self.q_table[next_state_key])
        
        new_q = current_q + self.alpha * (reward + self.gamma * max_next_q - current_q)
        self.q_table[state_key][action] = new_q
        
        # 衰减探索率
        if self.epsilon > self.epsilon_min:
            self.epsilon *= self.epsilon_decay

# 训练函数
def train_agent(env, agent, episodes=1000):
    scores = []
    avg_scores = []
    
    for episode in range(episodes):
        state = env.reset()
        total_reward = 0
        done = False
        
        while not done:
            action = agent.get_action(state)
            next_state, reward, done, score = env.step(action)
            agent.update(state, action, reward, next_state, done)
            state = next_state
            total_reward += reward
        
        scores.append(score)
        avg_score = np.mean(scores[-100:]) if len(scores) >= 100 else np.mean(scores)
        avg_scores.append(avg_score)
        
        if episode % 100 == 0:
            print(f"Episode: {episode}, Score: {score}, Avg Score: {avg_score:.2f}, Epsilon: {agent.epsilon:.2f}")
    
    return scores, avg_scores

# 可视化函数
def visualize_training(scores, avg_scores):
    plt.figure(figsize=(10, 5))
    plt.plot(scores, alpha=0.5, label='Score')
    plt.plot(avg_scores, label='Avg Score')
    plt.title('Training Performance')
    plt.xlabel('Episode')
    plt.ylabel('Score')
    plt.legend()
    plt.grid(True)
    plt.show()

# 使用训练好的智能体玩游戏
def play_game(env, agent, render=True):
    state = env.reset()
    done = False
    score = 0
    
    while not done:
        action = agent.get_action(state)
        next_state, _, done, score = env.step(action)
        state = next_state
        
        if render:
            env.render()
            time.sleep(0.1)  # 减慢速度以便观察
    
    return score

# 使用PyGame可视化游戏
def pygame_visualization(env, agent):
    pygame.init()
    cell_size = 40
    screen_width = env.width * cell_size
    screen_height = env.height * cell_size
    screen = pygame.display.set_mode((screen_width, screen_height))
    pygame.display.set_caption("贪吃蛇AI")
    
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 36)
    
    state = env.reset()
    done = False
    
    while not done:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                done = True
        
        action = agent.get_action(state)
        next_state, _, done, score = env.step(action)
        state = next_state
        
        # 绘制游戏
        screen.fill((0, 0, 0))
        
        # 绘制食物
        pygame.draw.rect(screen, (255, 0, 0), 
                        (env.food[0] * cell_size, env.food[1] * cell_size, 
                         cell_size, cell_size))
        
        # 绘制蛇
        for i, (x, y) in enumerate(env.snake):
            color = (0, 255, 0) if i == 0 else (0, 200, 0)  # 头部颜色不同
            pygame.draw.rect(screen, color, 
                            (x * cell_size, y * cell_size, 
                             cell_size, cell_size))
            pygame.draw.rect(screen, (0, 0, 0), 
                            (x * cell_size, y * cell_size, 
                             cell_size, cell_size), 1)
        
        # 显示分数
        text = font.render(f"Score: {score}", True, (255, 255, 255))
        screen.blit(text, (10, 10))
        
        pygame.display.flip()
        clock.tick(5)  # 游戏速度
    
    pygame.quit()

# 主函数
if __name__ == "__main__":
    env = SnakeEnv(width=10, height=10)
    agent = QLearningAgent(state_size=6, action_size=3)  # 6个状态特征，3个动作
    
    # 训练智能体
    scores, avg_scores = train_agent(env, agent, episodes=1000)
    
    # 可视化训练结果
    # visualize_training(scores, avg_scores)
    
    # 测试智能体
    test_score = play_game(env, agent, render=False)
    print(f"测试得分: {test_score}")
    
    # 使用PyGame可视化（取消注释以运行）
    pygame_visualization(env, agent)    