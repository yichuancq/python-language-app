import sys
import json
import os
import sqlite3
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QListWidget, QListWidgetItem, 
                             QTextEdit, QLineEdit, QSplitter, QFrame, QScrollArea,
                             QGroupBox, QRadioButton, QButtonGroup, QFileDialog,
                             QDialog, QGridLayout, QSizePolicy, QMessageBox, QMenu,
                             QAction)
from PyQt5.QtCore import Qt, QPoint, QSize, pyqtSignal, QTimer, QUrl
from PyQt5.QtGui import (QColor, QPainter, QBrush, QPen, QFont, QIcon, QPixmap, 
                         QTextDocument, QTextCursor, QTextImageFormat, QImage, 
                         QTextCharFormat)

# 自定义图片标签，支持右键菜单
class SaveableImageLabel(QLabel):
    def __init__(self, image_path, parent=None):
        super().__init__(parent)
        self.image_path = image_path
        
    def contextMenuEvent(self, event):
        # 创建右键菜单
        menu = QMenu(self)
        
        # 添加另存为菜单项
        save_action = QAction("另存为", self)
        save_action.triggered.connect(self.save_image)
        menu.addAction(save_action)
        
        # 显示菜单
        menu.exec_(event.globalPos())
    
    def save_image(self):
        # 获取图片文件名
        file_name = os.path.basename(self.image_path)
        
        # 打开文件保存对话框
        options = QFileDialog.Options()
        save_path, _ = QFileDialog.getSaveFileName(
            self, "保存图片", file_name, "图片文件 (*.png *.jpg *.jpeg *.bmp *.gif);;所有文件 (*)", options=options
        )
        
        if save_path:
            try:
                # 复制图片到新位置
                from shutil import copy2
                copy2(self.image_path, save_path)
                QMessageBox.information(self, "保存成功", f"图片已成功保存到: {save_path}")
            except Exception as e:
                QMessageBox.critical(self, "保存失败", f"保存图片时出错: {str(e)}")

# 表情包 加载比较合理
class MessageBubble(QWidget):
    """聊天消息气泡组件 - 用于显示单条消息，区分自己和对方的消息样式"""
    def __init__(self, message_data, is_self=True, parent=None):
        super().__init__(parent)
        self.is_self = is_self
        self.message_data = message_data
        
        # 设置消息气泡的整体布局
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 5, 10, 5)
        
        # 创建头像区域 - 圆形设计，自己和对方使用不同颜色
        avatar_size = 36
        avatar = QLabel(self)
        avatar.setFixedSize(avatar_size, avatar_size)
        avatar.setStyleSheet(f"border-radius: {avatar_size//2}px; background-color: {'#07C160' if is_self else '#E5E5EA'};")
        
        # 创建消息内容区域
        message_widget = QWidget(self)
        message_layout = QVBoxLayout(message_widget)
        message_layout.setContentsMargins(0, 0, 0, 0)
        
        # 根据消息类型显示不同内容
        message_type = message_data.get('type', 'text')
        
        if message_type == 'text':
            # 文本消息
            message_text = QLabel(message_data['content'], self)
            message_text.setWordWrap(True)
            message_text.setStyleSheet(f"""
                background-color: {'#07C160' if is_self else '#FFFFFF'};
                color: {'white' if is_self else '#333333'};
                border-radius: 6px;
                padding: 8px 12px;
                max-width: 280px;
            """)
            message_layout.addWidget(message_text)
        
        elif message_type == 'image':
            # 图片消息
            image_path = message_data['content']
            
            # 使用自定义的可保存图片标签
            image_label = SaveableImageLabel(image_path, self)
            
            # 加载图片并调整大小
            pixmap = QPixmap(image_path)
            if not pixmap.isNull():
                # 限制图片最大尺寸
                max_width = 240
                max_height = 200
                
                if pixmap.width() > max_width or pixmap.height() > max_height:
                    pixmap = pixmap.scaled(max_width, max_height, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                
                image_label.setPixmap(pixmap)
                image_label.setStyleSheet(f"""
                    background-color: {'#07C160' if is_self else '#FFFFFF'};
                    border-radius: 6px;
                    padding: 4px;
                """)
                image_label.setFixedSize(pixmap.size())
                message_layout.addWidget(image_label)
            else:
                # 图片加载失败
                error_label = QLabel("图片加载失败", self)
                error_label.setStyleSheet(f"""
                    background-color: {'#07C160' if is_self else '#FFFFFF'};
                    color: {'white' if is_self else '#333333'};
                    border-radius: 6px;
                    padding: 8px 12px;
                """)
                message_layout.addWidget(error_label)
        
        elif message_type == 'emoji':
            # 表情消息
            emoji_text = QLabel(message_data['content'], self)
            emoji_text.setStyleSheet(f"""
                background-color: {'#07C160' if is_self else '#FFFFFF'};
                color: {'white' if is_self else '#333333'};
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 24px;  # 表情符号更大
            """)
            message_layout.addWidget(emoji_text)
        
        # 根据消息发送者调整布局 - 自己的消息靠右显示，对方的靠左显示
        if is_self:
            layout.addStretch()  # 自己的消息：左侧拉伸，使消息靠右
            layout.addWidget(message_widget)
            layout.addWidget(avatar)
        else:
            layout.addWidget(avatar)
            layout.addWidget(message_widget)
            layout.addStretch()  # 对方的消息：右侧拉伸，使消息靠左

class ContactItem(QWidget):
    """联系人列表项组件 - 用于显示联系人信息，包括头像、名称、最后一条消息等"""
    clicked = pyqtSignal(str)  # 定义点击信号，传递联系人ID
    
    def __init__(self, contact_data, parent=None):
        super().__init__(parent)
        self.contact_id = contact_data['id']
        
        # 设置联系人项的整体布局
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        
        # 创建头像区域 - 方形设计，使用联系人数据中的颜色
        avatar = QLabel(self)
        avatar.setFixedSize(48, 48)
        avatar.setStyleSheet(f"border-radius: 4px; background-color: #{contact_data['color']};")
        
        # 创建信息区域
        info_widget = QWidget(self)
        info_layout = QVBoxLayout(info_widget)
        info_layout.setContentsMargins(10, 0, 0, 0)
        info_layout.setSpacing(4)
        
        # 顶部布局 - 包含联系人名称和最后消息时间
        top_info_layout = QHBoxLayout()
        top_info_layout.setContentsMargins(0, 0, 0, 0)

        # 创建联系人名称标签 - 设置字体加粗
        name = QLabel(contact_data['name'], self)
        name.setStyleSheet("font-weight: 500;")
        
        # 创建最后消息时间标签 - 设置较小的字体和灰色
        time = QLabel(contact_data.get('time', ''), self)
        time.setStyleSheet("color: #888888; font-size: 10px;")
        
        top_info_layout.addWidget(name)
        top_info_layout.addStretch()  # 拉伸使时间靠右对齐
        top_info_layout.addWidget(time)
        
        # 底部布局 - 包含最后一条消息和未读消息计数
        bottom_info_layout = QHBoxLayout()
        bottom_info_layout.setContentsMargins(0, 0, 0, 0)
        
        # 创建最后一条消息标签 - 设置较小的字体和灰色
        last_msg = QLabel(contact_data['last_message'], self)
        last_msg.setStyleSheet("color: #888888; font-size: 12px;")
        last_msg.setFixedHeight(18)  # 固定高度，防止内容过多导致布局混乱
        last_msg.setWordWrap(True)  # 允许文本换行
        
        # 创建未读消息计数标签 - 如果有未读消息才显示
        unread_count = contact_data.get('unread', 0)
        if unread_count > 0:
            unread_badge = QLabel(str(unread_count), self)
            unread_badge.setStyleSheet("""
                background-color: #E64340;  # 红色背景
                color: white;  # 白色文字
                border-radius: 10px;  # 圆形设计
                padding: 0 4px;
                font-size: 10px;
            """)
            unread_badge.setFixedSize(20, 20)  # 固定大小
            unread_badge.setAlignment(Qt.AlignCenter)  # 文字居中
            bottom_info_layout.addStretch()  # 拉伸使未读计数靠右对齐
            bottom_info_layout.addWidget(unread_badge)
        else:
            bottom_info_layout.addStretch()
        
        # 组装信息区域布局
        info_layout.addLayout(top_info_layout)
        info_layout.addLayout(bottom_info_layout)
        info_layout.addWidget(last_msg)
        
        # 组装整个联系人项布局
        layout.addWidget(avatar)
        layout.addWidget(info_widget, 1)
        
        # 设置鼠标样式为手型，提示可点击
        self.setCursor(Qt.PointingHandCursor)
    
    def mousePressEvent(self, event):
        """处理鼠标点击事件，发出点击信号并传递联系人ID"""
        self.clicked.emit(self.contact_id)
        super().mousePressEvent(event)

class EmojiPicker(QDialog):
    """表情包选择器 - 显示多种表情供用户选择"""
    emoji_selected = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("选择表情")
        self.setWindowFlags(Qt.Popup)  # 设置为弹出窗口
        self.setStyleSheet("background-color: white; border-radius: 8px;")
        
        # 创建主布局
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # 创建表情区域
        emoji_grid = QGridLayout()
        emoji_grid.setSpacing(5)
        
        # 常用表情列表
        emojis = [
            "😀", "😃", "😄", "😁", "😆", "😅", "😂", "🤣", "😊", "😇",
            "🙂", "🙃", "😉", "😌", "😍", "🥰", "😘", "😗", "😙", "😚",
            "😋", "😛", "😝", "😜", "🤪", "🤨", "🧐", "🤓", "😎", "🤩",
            "🥳", "😏", "😒", "😞", "😔", "😟", "😕", "🙁", "☹️", "😣",
            "😖", "😫", "😩", "🥺", "😢", "😭", "😤", "😠", "😡", "🤯",
            "😳", "🥵", "🥶", "😱", "😨", "😰", "😥", "😓", "🤗", "🤔",
            "🤭", "🤫", "🤥", "😶", "😐", "😑", "😒", "🙄", "😮", "😲",
            "🥱", "😴", "🤤", "😪", "😵", "🤐", "🥴", "🤢", "🤮", "🤧",
            "😷", "🤒", "🤕", "🤑", "🤠", "😈", "👿", "👹", "👺", "💀",
            "☠️", "👻", "👽", "👾", "🤖", "🎃", "😺", "😸", "😹", "😻"
        ]
        
        # 添加表情按钮
        row = 0
        col = 0
        for emoji in emojis:
            btn = QPushButton(emoji, self)
            btn.setStyleSheet("""
                QPushButton {background-color: transparent; border: none; font-size: 20px;}
                QPushButton:hover {background-color: #E5E5E5; border-radius: 4px;}
            """)
            btn.setFixedSize(32, 32)
            btn.clicked.connect(lambda checked, e=emoji: self.select_emoji(e))
            emoji_grid.addWidget(btn, row, col)
            
            col += 1
            if col >= 10:  # 每行10个表情
                col = 0
                row += 1
        
        # 添加布局
        layout.addLayout(emoji_grid)
    
    def select_emoji(self, emoji):
        """选择表情并发出信号"""
        self.emoji_selected.emit(emoji)
        self.close()

class DatabaseManager:
    """数据库管理类 - 负责与SQLite数据库交互"""
    def __init__(self, db_path="wechat_data.db"):
        self.db_path = db_path
        self.conn = None
        self.cursor = None
        self.connect()
        
        # 检查并创建表
        self.create_tables()
        
        # 如果没有联系人数据，创建模拟数据
        if not self.has_contacts():
            self.create_demo_data()
    
    def connect(self):
        """连接到数据库"""
        try:
            self.conn = sqlite3.connect(self.db_path)
            self.cursor = self.conn.cursor()
            print(f"成功连接到数据库: {self.db_path}")
        except Exception as e:
            print(f"数据库连接错误: {e}")
    
    def disconnect(self):
        """断开数据库连接"""
        if self.conn:
            self.conn.close()
            print("数据库连接已关闭")
    
    def create_tables(self):
        """创建联系人表和聊天记录表"""
        try:
            # 创建联系人表
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS contacts (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    last_message TEXT,
                    color TEXT,
                    time TEXT,
                    unread INTEGER DEFAULT 0
                )
            """)
            
            # 创建聊天记录表
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    contact_id TEXT NOT NULL,
                    sender TEXT NOT NULL,
                    message_type TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (contact_id) REFERENCES contacts (id)
                )
            """)
            
            self.conn.commit()
        except Exception as e:
            print(f"创建表错误: {e}")
    
    def has_contacts(self):
        """检查是否有联系人数据"""
        try:
            self.cursor.execute("SELECT COUNT(*) FROM contacts")
            count = self.cursor.fetchone()[0]
            return count > 0
        except Exception as e:
            print(f"检查联系人数据错误: {e}")
            return False
    
    def create_demo_data(self):
        """创建模拟数据"""
        print("创建模拟数据...")
        
        # 联系人数据 - 增加到20个用户
        contacts = [
            {"id": "1", "name": "文件传输助手", "last_message": "你好，这是文件传输助手", "color": "CCCCCC", "time": "昨天", "unread": 0},
            {"id": "2", "name": "张三", "last_message": "明天下午开会", "color": "4285F4", "time": "12:30", "unread": 2},
            {"id": "3", "name": "李四", "last_message": "项目进度如何？", "color": "EA4335", "time": "今天", "unread": 1},
            {"id": "4", "name": "王五", "last_message": "周末一起吃饭吧", "color": "FBBC05", "time": "昨天", "unread": 0},
            {"id": "5", "name": "赵六", "last_message": "好的，明白了", "color": "34A853", "time": "周一", "unread": 0},
            {"id": "6", "name": "小明", "last_message": "发我一下资料", "color": "4285F4", "time": "上周", "unread": 0},
            {"id": "7", "name": "小红", "last_message": "谢谢", "color": "EA4335", "time": "上周", "unread": 0},
            {"id": "8", "name": "小刚", "last_message": "什么时候交报告？", "color": "FBBC05", "time": "上周", "unread": 3},
            {"id": "9", "name": "小李", "last_message": "我到了", "color": "34A853", "time": "上周", "unread": 0},
            {"id": "10", "name": "小张", "last_message": "好的", "color": "4285F4", "time": "上周", "unread": 0},
            {"id": "11", "name": "小陈", "last_message": "下午一起打球吗？", "color": "EA4335", "time": "昨天", "unread": 0},
            {"id": "12", "name": "小杨", "last_message": "项目文档准备好了", "color": "FBBC05", "time": "昨天", "unread": 1},
            {"id": "13", "name": "小吴", "last_message": "周末有空吗？", "color": "34A853", "time": "周一", "unread": 0},
            {"id": "14", "name": "小赵", "last_message": "需要帮忙吗？", "color": "4285F4", "time": "周一", "unread": 0},
            {"id": "15", "name": "小钱", "last_message": "好的，知道了", "color": "EA4335", "time": "周二", "unread": 0},
            {"id": "16", "name": "小孙", "last_message": "谢谢", "color": "FBBC05", "time": "周二", "unread": 0},
            {"id": "17", "name": "小周", "last_message": "明天见", "color": "34A853", "time": "周三", "unread": 0},
            {"id": "18", "name": "小吴", "last_message": "收到", "color": "4285F4", "time": "周三", "unread": 0},
            {"id": "19", "name": "小郑", "last_message": "再见", "color": "EA4335", "time": "周四", "unread": 0},
            {"id": "20", "name": "小王", "last_message": "好的", "color": "FBBC05", "time": "周四", "unread": 0},
        ]
        
        # 插入联系人数据
        for contact in contacts:
            self.add_contact(contact)
        
        # 创建一些初始聊天记录
        self.create_initial_chat_history()
    
    def create_initial_chat_history(self):
        """创建初始聊天记录"""
        # 文件传输助手的聊天记录
        self.add_chat_message("1", "self", "text", "你好")
        self.add_chat_message("1", "other", "text", "文件传输助手不会发送消息")
        
        # 张三的聊天记录
        self.add_chat_message("2", "other", "text", "明天下午开会")
        self.add_chat_message("2", "self", "text", "好的，我知道了")
        self.add_chat_message("2", "other", "text", "记得准备好资料")
        
        # 李四的聊天记录
        self.add_chat_message("3", "self", "text", "项目进展顺利")
        self.add_chat_message("3", "other", "text", "那就好，下周要验收了")
        self.add_chat_message("3", "self", "text", "我会尽快完成剩余部分")
    
    def add_contact(self, contact_data):
        """添加联系人"""
        try:
            self.cursor.execute(
                """
                INSERT INTO contacts (id, name, last_message, color, time, unread)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (contact_data['id'], contact_data['name'], contact_data['last_message'], 
                 contact_data['color'], contact_data['time'], contact_data.get('unread', 0))
            )
            self.conn.commit()
        except Exception as e:
            print(f"添加联系人错误: {e}")
    
    def get_contacts(self):
        """获取所有联系人"""
        try:
            self.cursor.execute("SELECT * FROM contacts")
            rows = self.cursor.fetchall()
            
            contacts = []
            for row in rows:
                contact = {
                    'id': row[0],
                    'name': row[1],
                    'last_message': row[2],
                    'color': row[3],
                    'time': row[4],
                    'unread': row[5]
                }
                contacts.append(contact)
            
            return contacts
        except Exception as e:
            print(f"获取联系人错误: {e}")
            return []
    
    def update_contact(self, contact_id, **kwargs):
        """更新联系人信息"""
        try:
            if not kwargs:
                return
                
            set_clause = ", ".join([f"{key} = ?" for key in kwargs])
            values = list(kwargs.values()) + [contact_id]
            
            self.cursor.execute(
                f"UPDATE contacts SET {set_clause} WHERE id = ?",
                values
            )
            self.conn.commit()
        except Exception as e:
            print(f"更新联系人错误: {e}")
    
    def add_chat_message(self, contact_id, sender, message_type, content):
        """添加聊天消息"""
        try:
            self.cursor.execute(
                """
                INSERT INTO chat_messages (contact_id, sender, message_type, content)
                VALUES (?, ?, ?, ?)
                """,
                (contact_id, sender, message_type, content)
            )
            self.conn.commit()
        except Exception as e:
            print(f"添加聊天消息错误: {e}")
    
    def get_chat_messages(self, contact_id):
        """获取指定联系人的聊天记录"""
        try:
            self.cursor.execute(
                """
                SELECT sender, message_type, content FROM chat_messages
                WHERE contact_id = ?
                ORDER BY timestamp ASC
                """,
                (contact_id,)
            )
            rows = self.cursor.fetchall()
            
            messages = []
            for row in rows:
                message = {
                    'sender': row[0],
                    'type': row[1],
                    'content': row[2]
                }
                messages.append(message)
            
            return messages
        except Exception as e:
            print(f"获取聊天记录错误: {e}")
            return []

class WeChatApp(QWidget):
    """微信风格聊天应用主窗口 - 实现整个聊天应用的界面和功能"""
    def __init__(self):
        super().__init__()
        
        # 初始化数据库管理器
        self.db_manager = DatabaseManager()
        
        # 设置无边框窗口 - 自定义窗口外观
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        # 窗口属性 - 圆角半径和拖动相关变量
        self.radius = 10
        self.dragging = False
        self.drag_position = QPoint()
        
        # 当前选中的联系人ID
        self.current_contact = None
        
        # 表情包选择器
        self.emoji_picker = EmojiPicker(self)
        self.emoji_picker.emoji_selected.connect(self.insert_emoji)
        
        # 加载联系人列表
        self.contacts = self.db_manager.get_contacts()
        
        # 聊天历史将在选择联系人时动态加载
        self.chat_history = {}
        
        # 初始化用户界面
        self.initUI()
    
    def initUI(self):
        """初始化用户界面 - 设置窗口大小、标题和主要布局"""
        # 设置窗口大小和标题
        self.setGeometry(300, 300, 900, 800)
        self.setWindowTitle('微信风格聊天应用')
        
        # 创建主布局
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # 创建内容区域 - 设置白色背景和圆角
        content_widget = QWidget(self)
        content_widget.setStyleSheet(f"""
            background-color: #FFFFFF; 
            border-radius: {self.radius}px;
        """)
        
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        
        # 顶部区域 - 放置窗口标题和关闭按钮
        top_bar = QWidget(self)
        top_bar.setStyleSheet(f"background-color: #F7F7F7; border-radius: {self.radius}px {self.radius}px 0 0;")
        top_bar.setFixedHeight(40)
        
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(15, 0, 10, 0)
        
        # 窗口标题标签
        title_label = QLabel("微信", self)
        title_label.setStyleSheet("font-size: 14px; font-weight: 500;")
        
        # 关闭按钮 - 设置圆形样式和悬停效果
        close_button = QPushButton("×", self)
        close_button.setStyleSheet("""
            QPushButton {background-color: #F7F7F7; color: #333333; border: none; 
                         font-size: 16px; font-weight: bold; border-radius: 8px;}
            QPushButton:hover {background-color: #e74c3c; color: white;}
        """)
        close_button.setFixedSize(20, 20)
        close_button.clicked.connect(self.close)
        
        top_layout.addWidget(title_label)
        top_layout.addStretch()
        top_layout.addWidget(close_button)
        
        # 主内容区域 - 使用QSplitter分割为左侧联系人和右侧聊天区域
        splitter = QSplitter(Qt.Horizontal, self)
        splitter.setStyleSheet("QSplitter::handle {background-color: #E5E5E5; width: 2px;}")
        
        # 左侧联系人列表区域
        self.contacts_widget = QWidget(self)
        self.contacts_widget.setStyleSheet("background-color: #F7F7F7;")
        
        contacts_layout = QVBoxLayout(self.contacts_widget)
        contacts_layout.setContentsMargins(0, 0, 0, 0)
        
        # 顶部标签页 - 联系人、聊天、收藏
        tabs_widget = QWidget(self)
        tabs_widget.setStyleSheet("background-color: #F0F0F0;")
        
        tabs_layout = QHBoxLayout(tabs_widget)
        tabs_layout.setContentsMargins(0, 0, 0, 0)
        
        # 联系人标签按钮 - 设置当前选中状态和绿色文字
        self.tab_contacts = QPushButton("联系人", self)
        self.tab_contacts.setStyleSheet("""
            QPushButton {background-color: #F0F0F0; border: none; padding: 10px; 
                         font-weight: 500; color: #07C160;}
            QPushButton:hover {background-color: #E5E5E5;
                                        }
        """)
        self.tab_contacts.setCheckable(True)
        self.tab_contacts.setChecked(True)
        
        # 聊天标签按钮
        self.tab_chats = QPushButton("聊天", self)
        self.tab_chats.setStyleSheet("""
            QPushButton {background-color: #F0F0F0; border: none; padding: 10px; 
                         font-weight: 500; color: #333333;}
            QPushButton:hover {background-color: #E5E5E5;}
        """)
        self.tab_chats.setCheckable(True)
        
        # 收藏标签按钮
        self.tab_favorites = QPushButton("收藏", self)
        self.tab_favorites.setStyleSheet("""
            QPushButton {background-color: #F0F0F0; border: none; padding: 10px; 
                         font-weight: 500; color: #333333;}
            QPushButton:hover {background-color: #E5E5E5;}
        """)
        self.tab_favorites.setCheckable(True)
        
        tabs_layout.addWidget(self.tab_contacts)
        tabs_layout.addWidget(self.tab_chats)
        tabs_layout.addWidget(self.tab_favorites)
        
        # 搜索框区域
        search_widget = QWidget(self)
        search_widget.setStyleSheet("background-color: #F0F0F0; padding: 8px;")
        
        search_layout = QHBoxLayout(search_widget)
        search_layout.setContentsMargins(5, 0, 5, 0)
        
        # 搜索图标
        search_icon = QLabel("🔍", self)
        search_icon.setStyleSheet("color: #999999;")
        
        # 搜索输入框 - 设置圆角和内边距
        self.search_input = QLineEdit(self)
        self.search_input.setPlaceholderText("搜索")
        self.search_input.setStyleSheet("""
            background-color: #FFFFFF;
            border-radius: 4px;
            padding: 4px 8px;
            border: none;
        """)
        self.search_input.textChanged.connect(self.filter_contacts)
        
        search_layout.addWidget(search_icon)
        search_layout.addWidget(self.search_input)
        
        # 联系人列表 - 设置背景色和项目间距
        self.contacts_list = QListWidget(self)
        self.contacts_list.setStyleSheet("""
            QListWidget {border: none; background-color: #F7F7F7;}
            QListWidget::item {background-color: #F7F7F7;}
            # QListWidget::item:selected {background-color: #E5E5E5;}
        """)
        self.contacts_list.setSpacing(1)
        
        # 自定义滚动条样式 - 设置窄宽度和灰色滑块
        scrollbar_style = """
            QScrollBar:vertical {
                border: none;
                background: #F0F0F0;
                width: 6px;
                margin: 0px 0px 0px 0px;
            }
            QScrollBar::handle:vertical {
                background: #C0C0C0;
                min-height: 20px;
                border-radius: 3px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: none;
            }
        """
        self.contacts_list.verticalScrollBar().setStyleSheet(scrollbar_style)
        
        # 加载联系人列表
        self.load_contacts_list()
        
        # 组装左侧联系人区域布局
        contacts_layout.addWidget(tabs_widget)
        contacts_layout.addWidget(search_widget)
        contacts_layout.addWidget(self.contacts_list, 1)
        
        # 右侧聊天区域
        self.chat_widget = QWidget(self)
        
        chat_layout = QVBoxLayout(self.chat_widget)
        chat_layout.setContentsMargins(0, 0, 0, 0)
        
        # 聊天头部 - 显示当前选中的联系人名称
        self.chat_header = QWidget(self)
        self.chat_header.setStyleSheet("""
            background-color: #F7F7F7;
            border-left: 0px solid #E5E5E5;  /* 左边的间隔 */
            border-bottom: 1px solid #E5E5E5;
            border-radius: 0px;  /* 将圆角改为直角 */
        """)
        self.chat_header.setFixedHeight(40)
        
        header_layout = QHBoxLayout(self.chat_header)
        header_layout.setContentsMargins(15, 0, 0, 0)
        
        # 聊天标题标签 - 初始显示"选择一个联系人开始聊天"
        self.chat_title = QLabel("选择一个联系人开始聊天", self)
        self.chat_title.setStyleSheet("font-size: 14px; font-weight: 500;")
        
        header_layout.addWidget(self.chat_title)
        header_layout.addStretch()
        
        # 聊天内容区域 - 使用滚动区域显示多条消息
        self.chat_area = QScrollArea(self)
        self.chat_area.setWidgetResizable(True)
        self.chat_area.setStyleSheet("QScrollArea {border: none; background-color: #FFFFFF;}")
        
        # 消息容器
        self.chat_content = QWidget(self)
        self.chat_content.setStyleSheet("background-color: #FFFFFF;")
        self.chat_content_layout = QVBoxLayout(self.chat_content)
        self.chat_content_layout.setContentsMargins(15, 15, 15, 15)
        self.chat_content_layout.setSpacing(10)
        self.chat_content_layout.addStretch()  # 添加拉伸，使消息显示在顶部
        
        self.chat_area.setWidget(self.chat_content)
        
        # 聊天输入区域 - 包含工具栏和消息输入框
        self.input_area = QWidget(self)
        self.input_area.setStyleSheet("""
            background-color: #F7F7F7;
            border-left: 1px solid #E5E5E5;
            border-top: 1px solid #E5E5E5;
            border-radius: 0px;  /*设置聊天窗口输入区域的外边框是否圆角，0 不显示圆角*/
        """)
        
        input_layout = QVBoxLayout(self.input_area)
        input_layout.setContentsMargins(10, 5, 10, 10)
        input_layout.setSpacing(5)
        
        # 工具栏 - 包含文件、图片、语音和表情按钮
        tools_layout = QHBoxLayout()
        tools_layout.setContentsMargins(0, 0, 0, 0)
        
        # 文件按钮
        file_btn = QPushButton("📎", self)
        file_btn.setStyleSheet("""
            QPushButton {background-color: transparent; border: none; font-size: 16px;}
            QPushButton:hover {color: #07C160;}  # 鼠标悬停时变为绿色
        """)
        file_btn.clicked.connect(self.send_file)
        tools_layout.addWidget(file_btn)
        
        # 图片按钮
        image_btn = QPushButton("📷", self)
        image_btn.setStyleSheet("""
            QPushButton {background-color: transparent; border: none; font-size: 16px;}
            QPushButton:hover {color: #07C160;}  # 鼠标悬停时变为绿色
        """)
        image_btn.clicked.connect(self.send_image)
        tools_layout.addWidget(image_btn)
        
        # 语音按钮
        voice_btn = QPushButton("🎵", self)
        voice_btn.setStyleSheet("""
            QPushButton {background-color: transparent; border: none; font-size: 16px;}
            QPushButton:hover {color: #07C160;}  # 鼠标悬停时变为绿色
        """)
        tools_layout.addWidget(voice_btn)
        
        # 表情按钮
        emoji_btn = QPushButton("😀", self)
        emoji_btn.setStyleSheet("""
            QPushButton {background-color: transparent; border: none; font-size: 16px;}
            QPushButton:hover {color: #07C160;}  # 鼠标悬停时变为绿色
        """)
        emoji_btn.clicked.connect(self.show_emoji_picker)
        tools_layout.addWidget(emoji_btn)
        
        tools_layout.addStretch()
        
        # 底部布局 - 包含消息输入框和发送按钮
        bottom_layout = QHBoxLayout()
        bottom_layout.setContentsMargins(0, 0, 0, 0)
        
        # 消息输入框 - 设置圆角和内边距
        self.message_input = QTextEdit(self)
        self.message_input.setPlaceholderText("输入消息...")
        self.message_input.setStyleSheet("""
            QTextEdit {background-color: white;
                                          border-radius: 4px; 
                       padding: 6px; font-size: 14px;}
        """)
        self.message_input.setFixedHeight(60)
        
        # 发送按钮 - 设置绿色背景和圆角
        self.send_button = QPushButton("发送", self)
        self.send_button.setStyleSheet("""
            QPushButton {background-color: #07C160; color: white; 
                         border-radius: 4px; padding: 6px 12px;}
            QPushButton:hover {background-color: #06B058;}  # 悬停时颜色变深
            QPushButton:pressed {background-color: #059E4F;}  # 按下时颜色更深
        """)
        self.send_button.setFixedSize(60, 30)
        self.send_button.clicked.connect(self.send_message)
        
        bottom_layout.addWidget(self.message_input, 1)
        bottom_layout.addSpacing(10)
        bottom_layout.addWidget(self.send_button)
        
        # 组装聊天输入区域布局
        input_layout.addLayout(tools_layout)
        input_layout.addLayout(bottom_layout)
        
        # 组装右侧聊天区域布局
        chat_layout.addWidget(self.chat_header)
        chat_layout.addWidget(self.chat_area, 1)
        chat_layout.addWidget(self.input_area)
        
        # 将左右两侧添加到分割器
        splitter.addWidget(self.contacts_widget)
        splitter.addWidget(self.chat_widget)
        
        # 设置分割器初始大小
        splitter.setSizes([300, 700])
        
        # 组装整个内容区域布局
        content_layout.addWidget(top_bar)
        content_layout.addWidget(splitter, 1)
        
        main_layout.addWidget(content_widget, 1)
    
    def load_contacts_list(self):
        """加载联系人列表 - 将联系人数据显示在列表中，并按首字母分组"""
        self.contacts_list.clear()
        
        # 从数据库重新加载联系人数据
        self.contacts = self.db_manager.get_contacts()
        
        # 定义分组 - 按首字母分类
        groups = {
            'A': [],
            'B': [],
            'C': [],
            'D': [],
            'E': [],
            'F': [],
            'G': [],
            'H': [],
            'I': [],
            'J': [],
            'K': [],
            'L': [],
            'M': [],
            'N': [],
            'O': [],
            'P': [],
            'Q': [],
            'R': [],
            'S': [],
            'T': [],
            'U': [],
            'V': [],
            'W': ['文件传输助手', '王五', '王六', '小陈', '小吴', '小王'],
            'X': ['小明', '小红', '小杨', '小孙'],
            'Y': [],
            'Z': ['张三', '李四', '赵六', '小刚', '小李', '小张', '小赵', '小钱', '小周', '小郑']
        }
        
        # 按分组添加联系人
        for group, names in groups.items():
            group_contacts = [contact for contact in self.contacts if contact['name'] in names]
            
            if group_contacts:
                # 添加分组标题
                group_item = QListWidgetItem(self.contacts_list)
                group_item.setFlags(group_item.flags() & ~Qt.ItemIsSelectable)  # 不可选择
                group_item.setSizeHint(QSize(0, 24))  # 设置高度
                
                group_widget = QWidget(self)
                group_widget.setStyleSheet("background-color: #E5E5E5;")
                
                group_layout = QHBoxLayout(group_widget)
                group_layout.setContentsMargins(10, 0, 0, 0)
                
                group_label = QLabel(group, self)
                group_label.setStyleSheet("color: #666666; font-size: 12px; font-weight: 500;")
                
                group_layout.addWidget(group_label)
                
                self.contacts_list.addItem(group_item)
                self.contacts_list.setItemWidget(group_item, group_widget)
                
                # 添加分组内联系人
                for contact in group_contacts:
                    item = QListWidgetItem(self.contacts_list)
                    item.setSizeHint(QSize(0, 64))  # 设置高度
                    
                    contact_widget = ContactItem(contact)
                    contact_widget.clicked.connect(self.on_contact_selected)
                    
                    self.contacts_list.addItem(item)
                    self.contacts_list.setItemWidget(item, contact_widget)
    
    def filter_contacts(self, text):
        """根据搜索文本过滤联系人 - 实时更新联系人列表"""
        if not text:
            self.load_contacts_list()  # 如果搜索框为空，加载全部联系人
            return
            
        # 过滤匹配的联系人
        filtered_contacts = [contact for contact in self.contacts 
                            if text.lower() in contact['name'].lower()]
        
        self.contacts_list.clear()
        
        # 添加过滤后的联系人
        for contact in filtered_contacts:
            item = QListWidgetItem(self.contacts_list)
            item.setSizeHint(QSize(0, 64))
            
            contact_widget = ContactItem(contact)
            contact_widget.clicked.connect(self.on_contact_selected)
            
            self.contacts_list.addItem(item)
            self.contacts_list.setItemWidget(item, contact_widget)
    
    def on_contact_selected(self, contact_id):
        """处理联系人选择事件 - 更新聊天标题，重置未读消息，加载聊天记录"""
        self.current_contact = contact_id
        
        # 更新聊天标题
        for contact in self.contacts:
            if contact['id'] == contact_id:
                self.chat_title.setText(contact['name'])
                # 重置未读消息
                if contact['unread'] > 0:
                    self.db_manager.update_contact(contact_id, unread=0)
                break
        
        # 刷新联系人列表
        self.load_contacts_list()
        
        # 清空并加载聊天记录
        self.clear_chat_messages()
        self.load_chat_messages(contact_id)
    
    def clear_chat_messages(self):
        """清空聊天区域 - 移除所有现有消息"""
        while self.chat_content_layout.count() > 0:
            item = self.chat_content_layout.takeAt(0)
            widget = item.widget()
            if widget:
                self.chat_content_layout.removeWidget(widget)
                widget.deleteLater()
        self.chat_content_layout.addStretch()
    
    def load_chat_messages(self, contact_id):
        """加载指定联系人的聊天记录 - 将消息添加到聊天区域"""
        # 从数据库加载聊天记录
        messages = self.db_manager.get_chat_messages(contact_id)
        
        # 保存到内存中的聊天历史
        self.chat_history[contact_id] = messages
        
        # 显示聊天记录
        for message in messages:
            is_self = message['sender'] == 'self'
            bubble = MessageBubble(message, is_self)
            self.chat_content_layout.insertWidget(self.chat_content_layout.count()-1, bubble)
    
    def send_message(self):
        """发送消息 - 将用户输入的消息添加到聊天区域并保存到历史记录"""
        if not self.current_contact:
            return
            
        message = self.message_input.toPlainText().strip()
        if not message:
            return
            
        # 创建消息数据
        message_data = {
            'type': 'text',
            'content': message
        }
        
        # 添加到聊天区域
        bubble = MessageBubble(message_data, True)
        self.chat_content_layout.insertWidget(self.chat_content_layout.count()-1, bubble)
        
        # 保存到聊天历史
        if self.current_contact not in self.chat_history:
            self.chat_history[self.current_contact] = []
        self.chat_history[self.current_contact].append({
            'sender': 'self',
            'type': 'text',
            'content': message
        })
        
        # 保存到数据库
        self.db_manager.add_chat_message(self.current_contact, 'self', 'text', message)
        
        # 更新联系人列表中的最后一条消息
        last_message_time = "刚刚"
        for contact in self.contacts:
            if contact['id'] == self.current_contact:
                contact['last_message'] = message
                contact['time'] = last_message_time
                # 更新数据库中的联系人信息
                self.db_manager.update_contact(contact['id'], last_message=message, time=last_message_time)
                break
        
        # 清空输入框
        self.message_input.clear()
        
        # 模拟回复
        self.simulate_response()
    
    def send_image(self):
        """发送图片 - 打开文件选择对话框，选择图片并发送"""
        if not self.current_contact:
            return
            
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择图片", "", "图片文件 (*.png *.jpg *.jpeg *.bmp *.gif);;所有文件 (*)", options=options
        )
        
        if file_path:
            # 创建消息数据
            message_data = {
                'type': 'image',
                'content': file_path
            }
            
            # 添加到聊天区域
            bubble = MessageBubble(message_data, True)
            self.chat_content_layout.insertWidget(self.chat_content_layout.count()-1, bubble)
            
            # 保存到聊天历史
            if self.current_contact not in self.chat_history:
                self.chat_history[self.current_contact] = []
            self.chat_history[self.current_contact].append({
                'sender': 'self',
                'type': 'image',
                'content': file_path
            })
            
            # 保存到数据库
            self.db_manager.add_chat_message(self.current_contact, 'self', 'image', file_path)
            
            # 更新联系人列表中的最后一条消息
            last_message_time = "刚刚"
            for contact in self.contacts:
                if contact['id'] == self.current_contact:
                    contact['last_message'] = "[图片]"
                    contact['time'] = last_message_time
                    # 更新数据库中的联系人信息
                    self.db_manager.update_contact(contact['id'], last_message="[图片]", time=last_message_time)
                    break
            
            # 模拟回复
            self.simulate_response()
    
    def send_file(self):
        """发送文件 - 打开文件选择对话框，选择文件并发送"""
        if not self.current_contact:
            return
            
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择文件", "", "所有文件 (*)", options=options
        )
        
        if file_path:
            # 显示文件发送提示
            file_name = os.path.basename(file_path)
            file_size = os.path.getsize(file_path) / (1024 * 1024)  # MB
            
            # 这里简化处理，实际应用中可能需要实现文件传输功能
            QMessageBox.information(self, "文件发送", f"准备发送文件: {file_name} ({file_size:.2f} MB)\n\n"
                                                "注意: 本示例中仅模拟文件发送，实际应用中需要实现文件传输功能。")
    
    def show_emoji_picker(self):
        """显示表情包选择器"""
        # 计算表情选择器的位置，使其显示在表情按钮下方
        button_pos = self.sender().mapToGlobal(QPoint(0, 0))
        self.emoji_picker.move(button_pos.x(), button_pos.y() - self.emoji_picker.height())
        self.emoji_picker.show()
    
    def insert_emoji(self, emoji):
        """插入选择的表情到输入框"""
        # 获取当前光标位置
        cursor = self.message_input.textCursor()
        
        # 插入表情
        cursor.insertText(emoji)
        
        # 设置新的光标位置
        self.message_input.setTextCursor(cursor)
    
    def simulate_response(self):
        """模拟对方回复 - 随机选择一条回复并延迟显示"""
        responses = [
            {"type": "text", "content": "好的，我知道了"},
            {"type": "text", "content": "明白了"},
            {"type": "text", "content": "没问题"},
            {"type": "text", "content": "等一下，我看看"},
            {"type": "text", "content": "好的，稍后回复你"},
            {"type": "text", "content": "收到，谢谢"},
            {"type": "emoji", "content": "👍"},
            {"type": "emoji", "content": "😊"},
            {"type": "emoji", "content": "🤔"}
        ]
        
        import random
        response = random.choice(responses)
        
        # 延迟1秒回复
        QTimer.singleShot(1000, lambda: self.add_response(response))
    
    def add_response(self, message_data):
        """添加对方回复 - 将模拟的回复添加到聊天区域并保存到历史记录"""
        if not self.current_contact:
            return
            
        # 添加到聊天区域
        bubble = MessageBubble(message_data, False)
        self.chat_content_layout.insertWidget(self.chat_content_layout.count()-1, bubble)
        
        # 保存到聊天历史
        self.chat_history[self.current_contact].append({
            'sender': 'other',
            'type': message_data['type'],
            'content': message_data['content']
        })
        
        # 保存到数据库
        self.db_manager.add_chat_message(self.current_contact, 'other', message_data['type'], message_data['content'])
        
        # 更新联系人列表中的最后一条消息
        last_message = message_data['content']
        last_message_time = "刚刚"
        
        if message_data['type'] == 'image':
            last_message = "[图片]"
        elif message_data['type'] == 'emoji':
            last_message = message_data['content']
            
        for contact in self.contacts:
            if contact['id'] == self.current_contact:
                contact['last_message'] = last_message
                contact['time'] = last_message_time
                # 如果当前没有选中此联系人，增加未读计数
                if contact['id'] != self.current_contact:
                    contact['unread'] += 1
                    self.db_manager.update_contact(contact['id'], unread=contact['unread'])
                # 更新数据库中的联系人信息
                self.db_manager.update_contact(contact['id'], last_message=last_message, time=last_message_time)
                break
        
        # 刷新联系人列表
        self.load_contacts_list()
    
    def mousePressEvent(self, event):
        """鼠标按下事件 - 开始拖动窗口（无边框窗口拖动功能）"""
        if event.button() == Qt.LeftButton and event.y() <= 40:  # 只允许在标题栏区域拖动
            self.dragging = True
            self.drag_position = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()
    
    def mouseMoveEvent(self, event):
        """鼠标移动事件 - 拖动窗口（无边框窗口拖动功能）"""
        if event.buttons() & Qt.LeftButton and self.dragging:
            self.move(event.globalPos() - self.drag_position)
            event.accept()
    
    def mouseReleaseEvent(self, event):
        """鼠标释放事件 - 停止拖动窗口（无边框窗口拖动功能）"""
        self.dragging = False
        event.accept()
    
    def paintEvent(self, event):
        """绘制窗口 - 设置窗口圆角（无边框窗口圆角效果）"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # 创建圆角矩形路径
        rect = self.rect()
        painter.setPen(QPen(QColor("#FFFFFF"), 2))
        painter.setBrush(QBrush(QColor(0, 0, 0, 0)))  # 透明背景
        painter.drawRoundedRect(rect, self.radius, self.radius)

if __name__ == "__main__":
    # 确保可以正确显示中文
    import matplotlib
    matplotlib.use('Agg')
    
    app = QApplication(sys.argv)
    
    # 设置全局字体，确保中文正常显示
    font = app.font()
    font.setFamily("SimHei")
    app.setFont(font)
    
    # 导入QTimer用于模拟延迟回复
    from PyQt5.QtCore import QTimer
    
    # 创建并显示应用窗口
    window = WeChatApp()
    window.show()
    
    # 进入应用主循环
    sys.exit(app.exec_())

# 主要修改内容：
# 创建了自定义的 SaveableImageLabel 类，继承自 QLabel，专门用于处理图片消息
# 在 SaveableImageLabel 中实现了 contextMenuEvent 方法，当右键点击时显示菜单
# 添加了 "另存为" 菜单项，并实现了 save_image 方法来处理保存操作
# 修改了 MessageBubble 类，在显示图片消息时使用自定义的 SaveableImageLabel
# 这样，当你在聊天窗口中右键点击图片时，会弹出包含 "另存为" 选项的菜单，选择后可以将图片保存到本地指定位置。