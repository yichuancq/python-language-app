import tkinter as tk
from tkinter import messagebox
import threading
import webbrowser
import os
from flask import Flask, request, jsonify
from webview import create_window, start

# Flask后端应用
app = Flask(__name__)
users = {
    "admin": "password",
    "user": "123456"
}

# 登录API
@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    if username in users and users[username] == password:
        return jsonify({"success": True, "message": "登录成功"})
    else:
        return jsonify({"success": False, "message": "用户名或密码错误"})

# 提供HTML文件
@app.route('/')
def index():
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>用户登录</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #f4f4f9;
            margin: 0;
            display: flex;
            justify-content: center;
            align-items: center;
            height: 100vh;
        }
        .login-container {
            background-color: #ffffff;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 0 20px rgba(0, 0, 0, 0.1);
            width: 350px;
            max-width: 90%;
        }
        .login-title {
            text-align: center;
            color: #333;
            margin-bottom: 25px;
        }
        .form-group {
            margin-bottom: 18px;
        }
        .form-group label {
            display: block;
            margin-bottom: 8px;
            color: #666;
            font-size: 14px;
        }
        .form-group input {
            width: 100%;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 4px;
            box-sizing: border-box;
            font-size: 14px;
        }
        .form-group input:focus {
            outline: none;
            border-color: #4a90e2;
            box-shadow: 0 0 0 2px rgba(74, 144, 226, 0.2);
        }
        .login-button {
            width: 100%;
            padding: 12px;
            background-color: #4a90e2;
            color: white;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 16px;
            transition: background-color 0.3s;
        }
        .login-button:hover {
            background-color: #3a7bd5;
        }
        .error-message {
            color: #e74c3c;
            margin-top: 15px;
            text-align: center;
            font-size: 14px;
        }
    </style>
</head>
<body>
    <div class="login-container">
        <h2 class="login-title">用户登录</h2>
        <form id="loginForm">
            <div class="form-group">
                <label for="username">用户名</label>
                <input type="text" id="username" required>
            </div>
            <div class="form-group">
                <label for="password">密码</label>
                <input type="password" id="password" required>
            </div>
            <button type="button" class="login-button" onclick="handleLogin()">登录</button>
        </form>
        <div id="errorMessage" class="error-message"></div>
    </div>

    <script>
        async function handleLogin() {
            const username = document.getElementById('username').value;
            const password = document.getElementById('password').value;
            
            try {
                const response = await fetch('/api/login', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({ username, password })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    alert('登录成功');
                    window.external.notify('login_success');
                } else {
                    document.getElementById('errorMessage').textContent = data.message;
                }
            } catch (error) {
                document.getElementById('errorMessage').textContent = '登录请求失败';
                console.error('Error:', error);
            }
        }
    </script>
</body>
</html>"""

# Tkinter主窗口类
class LoginApp:
    def __init__(self, root):
        self.root = root
        self.root.title("用户登录")
        self.root.geometry("400x300")
        self.root.resizable(False, False)
        
        # 创建界面元素
        self.create_widgets()
        
        # 启动Flask服务器
        self.start_flask_server()
        
    def create_widgets(self):
        # 标题
        title_label = tk.Label(self.root, text="用户登录系统", font=("Arial", 16, "bold"))
        title_label.pack(pady=20)
        
        # 状态标签
        self.status_label = tk.Label(self.root, text="正在加载登录界面...", fg="blue")
        self.status_label.pack(pady=10)
        
        # 按钮区域
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=20)
        
        # 打开浏览器按钮
        self.browser_button = tk.Button(button_frame, text="在浏览器中打开", command=self.open_in_browser)
        self.browser_button.pack(side=tk.LEFT, padx=10)
        
        # 退出按钮
        self.exit_button = tk.Button(button_frame, text="退出", command=self.root.destroy)
        self.exit_button.pack(side=tk.LEFT, padx=10)
        
    def start_flask_server(self):
        # 在单独的线程中启动Flask服务器
        self.server_thread = threading.Thread(target=app.run, kwargs={'host': '127.0.0.1', 'port': 5000, 'debug': False})
        self.server_thread.daemon = True
        self.server_thread.start()
        
        # 延迟后显示WebView
        self.root.after(1000, self.show_webview)
    
    def show_webview(self):
        # 更新状态
        self.status_label.config(text="登录界面已加载，点击下方按钮打开")
        
    def open_in_browser(self):
        webbrowser.open('http://127.0.0.1:5000')

# 使用webview创建应用窗口
def run_webview_app():
    window = create_window("用户登录", "http://127.0.0.1:5000")
    start()

if __name__ == "__main__":
    # 提供两种启动方式的选择
    print("请选择启动方式：")
    print("1. 使用WebView窗口")
    print("2. 使用Tkinter界面")
    choice = input("请输入数字选择 (1/2): ")
    
    if choice == "1":
        # 启动Flask服务器
        server_thread = threading.Thread(target=app.run, kwargs={'host': '127.0.0.1', 'port': 5000, 'debug': False})
        server_thread.daemon = True
        server_thread.start()
        
        # 启动WebView应用
        run_webview_app()
    else:
        # 创建Tkinter主窗口
        root = tk.Tk()
        app = LoginApp(root)
        root.mainloop()    