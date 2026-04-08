import socket
import threading
import sqlite3
import logging
import os
import datetime
from PIL import Image
import io

# 配置日志
logging.basicConfig(
    filename='wechat.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

class Server:
    def __init__(self, host='127.0.0.1', port=9999):
        self.host = host
        self.port = port
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.clients = {}  # username -> socket
        self.lock = threading.Lock()
        self.init_db()

    def init_db(self):
        """初始化数据库"""
        try:
            conn = sqlite3.connect('wechat.db')
            c = conn.cursor()
            c.execute('''CREATE TABLE IF NOT EXISTS messages
                         (id INTEGER PRIMARY KEY AUTOINCREMENT,
                          sender TEXT,
                          receiver TEXT,
                          content BLOB,
                          timestamp TEXT,
                          type TEXT)''')
            c.execute('''CREATE TABLE IF NOT EXISTS user_friends
                         (user TEXT,
                          friend TEXT,
                          PRIMARY KEY (user, friend))''')
            
            # 添加一些测试用户和好友关系
            test_users = ['user1', 'user2', 'user3']
            for user in test_users:
                c.execute('INSERT OR IGNORE INTO user_friends VALUES (?, ?)', (user, 'user2'))
                c.execute('INSERT OR IGNORE INTO user_friends VALUES (?, ?)', (user, 'user3'))
            
            conn.commit()
            conn.close()
            logging.info("数据库初始化成功")
        except Exception as e:
            logging.error(f"数据库初始化失败: {e}")

    def broadcast_online_users(self):
        """广播在线用户列表"""
        online_users = ','.join(self.clients.keys())
        for client in self.clients.values():
            try:
                client.sendall(f'ONLINE|{online_users}'.encode('utf-8'))
            except:
                pass

    def handle_client(self, client_socket, username):
        """处理客户端连接"""
        try:
            # 发送好友列表
            friends = []
            conn = sqlite3.connect('wechat.db')
            c = conn.cursor()
            c.execute('SELECT friend FROM user_friends WHERE user = ?', (username,))
            friends = [row[0] for row in c.fetchall()]
            conn.close()
            
            client_socket.sendall(f'FRIENDS|{",".join(friends)}'.encode('utf-8'))
            
            # 广播新用户上线
            self.broadcast_online_users()
            
            while True:
                try:
                    # 接收消息头
                    header = client_socket.recv(1024).decode('utf-8', errors='ignore')
                    if not header:
                        break
                        
                    parts = header.strip().split('|', 2)
                    if len(parts) < 3:
                        break
                        
                    msg_type, receiver, remaining = parts[0], parts[1], parts[2]
                    
                    # 解析内容长度
                    if '|' in remaining:
                        content_len_part, _ = remaining.split('|', 1)
                        content_length = int(content_len_part)
                    else:
                        content_length = int(remaining)
                    
                    # 根据消息类型处理
                    if msg_type == 'TEXT':
                        # 接收文本消息
                        content = client_socket.recv(content_length).decode('utf-8', errors='ignore')
                        
                        # 保存消息到数据库
                        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        conn = sqlite3.connect('wechat.db')
                        c = conn.cursor()
                        c.execute('INSERT INTO messages (sender, receiver, content, timestamp, type) VALUES (?, ?, ?, ?, ?)',
                                 (username, receiver, content, timestamp, msg_type))
                        conn.commit()
                        conn.close()
                        
                        # 转发给接收者
                        if receiver in self.clients:
                            target_socket = self.clients[receiver]
                            header = f'TEXT|{username}|{len(content)}'.encode('utf-8')
                            target_socket.sendall(header)
                            target_socket.sendall(content.encode('utf-8'))
                    
                    elif msg_type == 'IMAGE' or msg_type == 'FILE':
                        # 接收文件名
                        filename = client_socket.recv(1024).decode('utf-8', errors='ignore')
                        
                        # 接收文件内容
                        content = b''
                        remaining = content_length
                        while remaining > 0:
                            chunk = client_socket.recv(min(4096, remaining))
                            if not chunk:
                                break
                            content += chunk
                            remaining -= len(chunk)
                        
                        # 保存消息到数据库
                        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        conn = sqlite3.connect('wechat.db')
                        c = conn.cursor()
                        c.execute('INSERT INTO messages (sender, receiver, content, timestamp, type) VALUES (?, ?, ?, ?, ?)',
                                 (username, receiver, content, timestamp, msg_type))
                        conn.commit()
                        conn.close()
                        
                        # 转发给接收者
                        if receiver in self.clients:
                            target_socket = self.clients[receiver]
                            header = f'{msg_type}|{username}|{len(content)}'.encode('utf-8')
                            target_socket.sendall(header)
                            target_socket.sendall(filename.encode('utf-8'))
                            target_socket.sendall(content)
                    
                except Exception as e:
                    logging.error(f"处理消息错误: {e}")
                    break
                    
        except Exception as e:
            logging.error(f"客户端处理错误: {e}")
        finally:
            # 从客户端列表中移除
            with self.lock:
                if username in self.clients and self.clients[username] == client_socket:
                    del self.clients[username]
            
            # 广播用户下线
            self.broadcast_online_users()
            
            try:
                client_socket.close()
                logging.info(f"用户 {username} 已断开连接")
            except:
                pass

    def start(self):
        """启动服务器"""
        try:
            self.server_socket.listen(5)
            logging.info(f"服务器启动在 {self.host}:{self.port}")
            
            while True:
                client_socket, addr = self.server_socket.accept()
                try:
                    # 接收用户名
                    username = client_socket.recv(1024).decode('utf-8', errors='ignore').strip()
                    
                    with self.lock:
                        if username in self.clients:
                            client_socket.sendall('USERNAME_EXISTS'.encode('utf-8'))
                            client_socket.close()
                            continue
                        self.clients[username] = client_socket
                    
                    logging.info(f"用户 {username} 已连接")
                    client_socket.sendall('CONNECT_SUCCESS'.encode('utf-8'))
                    
                    # 启动客户端处理线程
                    thread = threading.Thread(target=self.handle_client, args=(client_socket, username))
                    thread.daemon = True
                    thread.start()
                    
                except Exception as e:
                    logging.error(f"接受连接错误: {e}")
                    client_socket.close()
        except Exception as e:
            logging.error(f"服务器启动错误: {e}")
        finally:
            self.server_socket.close()

if __name__ == '__main__':
    server = Server()
    server.start()