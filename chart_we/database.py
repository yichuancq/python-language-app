import sqlite3
from datetime import datetime
import logging

class DatabaseManager:
    def __init__(self, db_path):
        self.db_path = db_path
        self.connection = None
        self.cursor = None
        self.logger = logging.getLogger(__name__)
    
    def connect(self):
        """连接到数据库"""
        try:
            self.connection = sqlite3.connect(self.db_path)
            self.cursor = self.connection.cursor()
            self.logger.info(f"成功连接到数据库: {self.db_path}")
        except Exception as e:
            self.logger.error(f"数据库连接失败: {str(e)}")
            raise
    
    def disconnect(self):
        """断开数据库连接"""
        if self.connection:
            try:
                self.connection.commit()
                self.cursor.close()
                self.connection.close()
                self.connection = None
                self.cursor = None
                self.logger.info("成功断开数据库连接")
            except Exception as e:
                self.logger.error(f"断开数据库连接失败: {str(e)}")
    
    def initialize_database(self):
        """初始化数据库结构"""
        try:
            self.connect()
            
            # 创建好友表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS friends (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    is_online INTEGER NOT NULL DEFAULT 0,
                    last_message TEXT,
                    last_time TEXT
                )
            ''')
            
            # 创建消息表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    friend_id INTEGER NOT NULL,
                    sender TEXT NOT NULL,
                    content TEXT NOT NULL,
                    message_type TEXT NOT NULL,
                    time TEXT NOT NULL,
                    path TEXT,
                    size TEXT,
                    FOREIGN KEY (friend_id) REFERENCES friends (id)
                )
            ''')
            
            self.logger.info("数据库初始化完成")
            self.disconnect()
        except Exception as e:
            self.logger.error(f"数据库初始化失败: {str(e)}")
            raise
    
    def add_friend(self, name, is_online=False):
        """添加新好友"""
        try:
            self.connect()
            self.cursor.execute(
                "INSERT INTO friends (name, is_online) VALUES (?, ?)",
                (name, 1 if is_online else 0)
            )
            friend_id = self.cursor.lastrowid
            self.disconnect()
            self.logger.info(f"添加新好友: {name} (ID: {friend_id})")
            return friend_id
        except Exception as e:
            self.logger.error(f"添加好友失败: {str(e)}")
            raise
    
    def get_all_friends(self):
        """获取所有好友"""
        try:
            self.connect()
            self.cursor.execute("SELECT * FROM friends ORDER BY last_time DESC NULLS LAST")
            rows = self.cursor.fetchall()
            self.disconnect()
            
            friends = []
            for row in rows:
                friend = {
                    "id": row[0],
                    "name": row[1],
                    "is_online": bool(row[2]),
                    "last_message": row[3] if row[3] else "",
                    "last_time": row[4] if row[4] else ""
                }
                friends.append(friend)
            
            self.logger.info(f"获取了{len(friends)}个好友")
            return friends
        except Exception as e:
            self.logger.error(f"获取好友列表失败: {str(e)}")
            raise
    
    def add_message(self, friend_id, sender, content, message_type, time, path=None, size=None):
        """添加新消息"""
        try:
            self.connect()
            self.cursor.execute(
                """INSERT INTO messages 
                   (friend_id, sender, content, message_type, time, path, size) 
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (friend_id, sender, content, message_type, time, path, size)
            )
            
            # 更新好友表中的最后一条消息和时间
            self.cursor.execute(
                """UPDATE friends 
                   SET last_message = ?, last_time = ? 
                   WHERE id = ?""",
                (content if message_type == "text" else f"[{message_type}]", time, friend_id)
            )
            
            self.disconnect()
            self.logger.info(f"添加消息: {sender} -> {content} ({message_type})")
        except Exception as e:
            self.logger.error(f"添加消息失败: {str(e)}")
            raise
    
    def get_messages_by_friend_id(self, friend_id):
        """获取与指定好友的所有消息"""
        try:
            self.connect()
            self.cursor.execute(
                "SELECT * FROM messages WHERE friend_id = ? ORDER BY id",
                (friend_id,)
            )
            rows = self.cursor.fetchall()
            self.disconnect()
            
            messages = []
            for row in rows:
                message = {
                    "id": row[0],
                    "friend_id": row[1],
                    "sender": row[2],
                    "content": row[3],
                    "type": row[4],
                    "time": row[5],
                    "path": row[6],
                    "size": row[7]
                }
                messages.append(message)
            
            self.logger.info(f"获取了与好友ID {friend_id} 的{len(messages)}条消息")
            return messages
        except Exception as e:
            self.logger.error(f"获取消息失败: {str(e)}")
            raise    