import sys
import json
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QListWidget, QListWidgetItem, 
                             QTextEdit, QLineEdit, QSplitter, QFrame, QScrollArea,
                             QGroupBox, QRadioButton, QButtonGroup)
from PyQt5.QtCore import Qt, QPoint, QSize, pyqtSignal, QTimer
from PyQt5.QtGui import QColor, QPainter, QBrush, QPen, QFont, QIcon, QPixmap

class MessageBubble(QWidget):
    """聊天消息气泡组件"""
    def __init__(self, message, is_self=True, parent=None):
        super().__init__(parent)
        self.is_self = is_self
        
        # 设置布局
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 5, 10, 5)
        
        # 头像
        avatar_size = 36
        avatar = QLabel(self)
        avatar.setFixedSize(avatar_size, avatar_size)
        avatar.setStyleSheet(f"border-radius: {avatar_size//2}px; background-color: {'#07C160' if is_self else '#E5E5EA'};")
        
        # 消息内容
        message_widget = QWidget(self)
        message_layout = QVBoxLayout(message_widget)
        message_layout.setContentsMargins(0, 0, 0, 0)
        
        # 消息文本
        message_text = QLabel(message, self)
        message_text.setWordWrap(True)
        message_text.setStyleSheet(f"""
            background-color: {'#07C160' if is_self else '#FFFFFF'};
            color: {'white' if is_self else '#333333'};
            border-radius: 6px;
            padding: 8px 12px;
            max-width: 280px;
        """)
        
        message_layout.addWidget(message_text)
        
        if is_self:
            layout.addStretch()
            layout.addWidget(message_widget)
            layout.addWidget(avatar)
        else:
            layout.addWidget(avatar)
            layout.addWidget(message_widget)
            layout.addStretch()

class ContactItem(QWidget):
    """联系人列表项组件"""
    clicked = pyqtSignal(str)
    
    def __init__(self, contact_data, parent=None):
        super().__init__(parent)
        self.contact_id = contact_data['id']
        
        # 设置布局
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        
        # 头像
        avatar = QLabel(self)
        avatar.setFixedSize(48, 48)
        avatar.setStyleSheet(f"border-radius: 4px; background-color: #{contact_data['color']};")
        
        # 信息区域
        info_widget = QWidget(self)
        info_layout = QVBoxLayout(info_widget)
        info_layout.setContentsMargins(10, 0, 0, 0)
        info_layout.setSpacing(4)
        
        # 顶部布局（名称和时间）
        top_info_layout = QHBoxLayout()
        top_info_layout.setContentsMargins(0, 0, 0, 0)

        # self.setStyleSheet("""
        #     QWidget {
        #         background-color: #F7F7F7;  /* 背景色 */
        #         border-radius: 4px;
        #     }
        #     # QWidget:hover {
        #     #     background-color: #E5E5E5;  /* 鼠标悬停时的背景色 */
        #     # }
        #     # QWidget:pressed {
        #     #     background-color: #D5D5D5;  /* 鼠标按下时的背景色 */
        #     # }
        # """)

        
        # 名称
        name = QLabel(contact_data['name'], self)
        name.setStyleSheet("font-weight: 500;")
        
        # 时间
        time = QLabel(contact_data.get('time', ''), self)
        time.setStyleSheet("color: #888888; font-size: 10px;")
        
        top_info_layout.addWidget(name)
        top_info_layout.addStretch()
        top_info_layout.addWidget(time)
        
        # 底部布局（消息和未读）
        bottom_info_layout = QHBoxLayout()
        bottom_info_layout.setContentsMargins(0, 0, 0, 0)
        
        # 最后一条消息
        last_msg = QLabel(contact_data['last_message'], self)
        last_msg.setStyleSheet("color: #888888; font-size: 12px;")
        last_msg.setFixedHeight(18)
        last_msg.setWordWrap(True)
        
        # 未读消息
        unread_count = contact_data.get('unread', 0)
        if unread_count > 0:
            unread_badge = QLabel(str(unread_count), self)
            unread_badge.setStyleSheet("""
                background-color: #E64340;
                color: white;
                border-radius: 10px;
                padding: 0 4px;
                font-size: 10px;
            """)
            unread_badge.setFixedSize(20, 20)
            unread_badge.setAlignment(Qt.AlignCenter)
            bottom_info_layout.addStretch()
            bottom_info_layout.addWidget(unread_badge)
        else:
            bottom_info_layout.addStretch()
        
        info_layout.addLayout(top_info_layout)
        info_layout.addLayout(bottom_info_layout)
        info_layout.addWidget(last_msg)
        
        layout.addWidget(avatar)
        layout.addWidget(info_widget, 1)
        
        # 点击事件
        self.setCursor(Qt.PointingHandCursor)
    
    def mousePressEvent(self, event):
        self.clicked.emit(self.contact_id)
        super().mousePressEvent(event)

class WeChatApp(QWidget):
    """微信风格聊天应用主窗口"""
    def __init__(self):
        super().__init__()
        
        # 设置无边框窗口
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        # 窗口属性
        self.radius = 10
        self.dragging = False
        self.drag_position = QPoint()
        
        # 当前选中的联系人
        self.current_contact = None
        
        # 模拟数据
        self.contacts = self.load_contacts()
        self.chat_history = self.load_chat_history()
        
        # 初始化UI
        self.initUI()
    
    def initUI(self):
        # 设置窗口大小
        self.setGeometry(300, 300, 900, 800)
        self.setWindowTitle('微信风格聊天应用')
        
        # 创建主布局
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # 创建内容区域
        content_widget = QWidget(self)
        content_widget.setStyleSheet(f"""
            background-color: #FFFFFF; 
            border-radius: {self.radius}px;
        """)
        
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        
        # 顶部区域 - 放置关闭按钮
        top_bar = QWidget(self)
        top_bar.setStyleSheet(f"background-color: #F7F7F7; border-radius: {self.radius}px {self.radius}px 0 0;")
        top_bar.setFixedHeight(40)
        
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(15, 0, 10, 0)
        
        # 窗口标题
        title_label = QLabel("微信", self)
        title_label.setStyleSheet("font-size: 14px; font-weight: 500;")
        
        # 关闭按钮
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
        
        # 主内容区域 - 使用QSplitter分割
        splitter = QSplitter(Qt.Horizontal, self)
        splitter.setStyleSheet("QSplitter::handle {background-color: #E5E5E5; width: 2px;}")
        
        # 左侧联系人列表
        self.contacts_widget = QWidget(self)
        self.contacts_widget.setStyleSheet("background-color: #F7F7F7;")
        
        contacts_layout = QVBoxLayout(self.contacts_widget)
        contacts_layout.setContentsMargins(0, 0, 0, 0)
        
        # 顶部标签页
        tabs_widget = QWidget(self)
        tabs_widget.setStyleSheet("background-color: #F0F0F0;")
        
        tabs_layout = QHBoxLayout(tabs_widget)
        tabs_layout.setContentsMargins(0, 0, 0, 0)
        
        # 标签按钮
        self.tab_contacts = QPushButton("联系人", self)
        self.tab_contacts.setStyleSheet("""
            QPushButton {background-color: #F0F0F0; border: none; padding: 10px; 
                         font-weight: 500; color: #07C160;}
            QPushButton:hover {background-color: #E5E5E5;
                                        }
        """)
        self.tab_contacts.setCheckable(True)
        self.tab_contacts.setChecked(True)
        
        self.tab_chats = QPushButton("聊天", self)
        self.tab_chats.setStyleSheet("""
            QPushButton {background-color: #F0F0F0; border: none; padding: 10px; 
                         font-weight: 500; color: #333333;}
            QPushButton:hover {background-color: #E5E5E5;}
        """)
        self.tab_chats.setCheckable(True)
        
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
        
        # 搜索框
        search_widget = QWidget(self)
        search_widget.setStyleSheet("background-color: #F0F0F0; padding: 8px;")
        
        search_layout = QHBoxLayout(search_widget)
        search_layout.setContentsMargins(5, 0, 5, 0)
        
        search_icon = QLabel("🔍", self)
        search_icon.setStyleSheet("color: #999999;")
        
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
        
        # 联系人列表
        self.contacts_list = QListWidget(self)
        self.contacts_list.setStyleSheet("""
            QListWidget {border: none; background-color: #F7F7F7;}
            QListWidget::item {background-color: #F7F7F7;}
            # QListWidget::item:selected {background-color: #E5E5E5;}
        """)
        self.contacts_list.setSpacing(1)
        
        # 自定义滚动条样式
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
        
        # 加载联系人
        self.load_contacts_list()
        
        contacts_layout.addWidget(tabs_widget)
        contacts_layout.addWidget(search_widget)
        contacts_layout.addWidget(self.contacts_list, 1)
        
        # 右侧聊天区域
        self.chat_widget = QWidget(self)
        
        chat_layout = QVBoxLayout(self.chat_widget)
        chat_layout.setContentsMargins(0, 0, 0, 0)
        
        # 聊天头部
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
        
        self.chat_title = QLabel("选择一个联系人开始聊天", self)
        self.chat_title.setStyleSheet("font-size: 14px; font-weight: 500;")
        
        header_layout.addWidget(self.chat_title)
        header_layout.addStretch()
        
        # 聊天内容区域
        self.chat_area = QScrollArea(self)
        self.chat_area.setWidgetResizable(True)
        self.chat_area.setStyleSheet("QScrollArea {border: none; background-color: #FFFFFF;}")
        
        self.chat_content = QWidget(self)
        self.chat_content.setStyleSheet("background-color: #FFFFFF;")
        self.chat_content_layout = QVBoxLayout(self.chat_content)
        self.chat_content_layout.setContentsMargins(15, 15, 15, 15)
        self.chat_content_layout.setSpacing(10)
        self.chat_content_layout.addStretch()
        
        self.chat_area.setWidget(self.chat_content)
        
        # 聊天输入区域
        self.input_area = QWidget(self)
        self.input_area.setStyleSheet("""
            background-color: #F7F7F7;
            border-left: 1px solid #E5E5E5;
            border-top: 1px solid #E5E5E5;
        """)
        
        input_layout = QVBoxLayout(self.input_area)
        input_layout.setContentsMargins(10, 5, 10, 10)
        input_layout.setSpacing(5)
        
        # 工具栏
        tools_layout = QHBoxLayout()
        tools_layout.setContentsMargins(0, 0, 0, 0)
        
        tool_buttons = ["📎", "📷", "🎵", "😀"]
        for tool in tool_buttons:
            btn = QPushButton(tool, self)
            btn.setStyleSheet("""
                QPushButton {background-color: transparent; border: none; font-size: 16px;}
                QPushButton:hover {color: #07C160;}
            """)
            tools_layout.addWidget(btn)
        
        tools_layout.addStretch()
        
        # 输入框和发送按钮
        bottom_layout = QHBoxLayout()
        bottom_layout.setContentsMargins(0, 0, 0, 0)
        #  bottom_layout.setContentsMargins(0, 0, 0, 0)
        
        self.message_input = QTextEdit(self)
        self.message_input.setPlaceholderText("输入消息...")
        self.message_input.setStyleSheet("""
            QTextEdit {background-color: white;
                                          border-radius: 10px; 
                       padding: 6px; font-size: 14px;}
        """)
        self.message_input.setFixedHeight(60)
        
        self.send_button = QPushButton("发送", self)
        self.send_button.setStyleSheet("""
            QPushButton {background-color: #07C160; color: white; 
                         border-radius: 4px; padding: 6px 12px;}
            QPushButton:hover {background-color: #06B058;}
            QPushButton:pressed {background-color: #059E4F;}
        """)
        self.send_button.setFixedSize(60, 30)
        self.send_button.clicked.connect(self.send_message)
        
        bottom_layout.addWidget(self.message_input, 1)
        bottom_layout.addSpacing(10)
        bottom_layout.addWidget(self.send_button)
        
        input_layout.addLayout(tools_layout)
        input_layout.addLayout(bottom_layout)
        
        chat_layout.addWidget(self.chat_header)
        chat_layout.addWidget(self.chat_area, 1)
        chat_layout.addWidget(self.input_area)
        
        # 添加到分割器
        splitter.addWidget(self.contacts_widget)
        splitter.addWidget(self.chat_widget)
        
        # 设置分割器初始大小
        splitter.setSizes([300, 700])
        
        content_layout.addWidget(top_bar)
        content_layout.addWidget(splitter, 1)
        
        main_layout.addWidget(content_widget, 1)
    
    def load_contacts(self):
        """加载模拟的联系人数据"""
        return [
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
        ]
    
    def load_chat_history(self):
        """加载模拟的聊天记录"""
        return {
            "1": [
                {"sender": "self", "message": "你好"},
                {"sender": "other", "message": "文件传输助手不会发送消息"}
            ],
            "2": [
                {"sender": "other", "message": "明天下午开会"},
                {"sender": "self", "message": "好的，我知道了"},
                {"sender": "other", "message": "记得准备好资料"}
            ],
            "3": [
                {"sender": "self", "message": "项目进展顺利"},
                {"sender": "other", "message": "那就好，下周要验收了"},
                {"sender": "self", "message": "我会尽快完成剩余部分"}
            ]
        }
    
    def load_contacts_list(self):
        """加载联系人列表"""
        self.contacts_list.clear()
        
        # 添加分组（示例：按首字母）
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
            'W': ['文件传输助手', '王五', '王六'],
            'X': ['小明', '小红'],
            'Y': [],
            'Z': ['张三', '李四', '赵六', '小刚', '小李', '小张']
        }
        
        # 按分组添加联系人
        for group, names in groups.items():
            group_contacts = [contact for contact in self.contacts if contact['name'] in names]
            
            if group_contacts:
                # 添加分组标题
                group_item = QListWidgetItem(self.contacts_list)
                group_item.setFlags(group_item.flags() & ~Qt.ItemIsSelectable)
                group_item.setSizeHint(QSize(0, 24))
                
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
                    item.setSizeHint(QSize(0, 64))
                    
                    contact_widget = ContactItem(contact)
                    contact_widget.clicked.connect(self.on_contact_selected)
                    
                    self.contacts_list.addItem(item)
                    self.contacts_list.setItemWidget(item, contact_widget)
    
    def filter_contacts(self, text):
        """根据搜索文本过滤联系人"""
        if not text:
            self.load_contacts_list()
            return
            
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
        """处理联系人选择事件"""
        self.current_contact = contact_id
        
        # 更新聊天标题
        for contact in self.contacts:
            if contact['id'] == contact_id:
                self.chat_title.setText(contact['name'])
                # 重置未读消息
                contact['unread'] = 0
                break
        
        # 刷新联系人列表
        self.load_contacts_list()
        
        # 清空并加载聊天记录
        self.clear_chat_messages()
        self.load_chat_messages(contact_id)
    
    def clear_chat_messages(self):
        """清空聊天区域"""
        # 移除所有现有消息
        while self.chat_content_layout.count() > 0:
            item = self.chat_content_layout.takeAt(0)
            widget = item.widget()
            if widget:
                self.chat_content_layout.removeWidget(widget)
                widget.deleteLater()
        self.chat_content_layout.addStretch()
    
    def load_chat_messages(self, contact_id):
        """加载指定联系人的聊天记录"""
        if contact_id in self.chat_history:
            for message in self.chat_history[contact_id]:
                is_self = message['sender'] == 'self'
                bubble = MessageBubble(message['message'], is_self)
                self.chat_content_layout.insertWidget(self.chat_content_layout.count()-1, bubble)
    
    def send_message(self):
        """发送消息"""
        if not self.current_contact:
            return
            
        message = self.message_input.toPlainText().strip()
        if not message:
            return
            
        # 添加到聊天区域
        bubble = MessageBubble(message, True)
        self.chat_content_layout.insertWidget(self.chat_content_layout.count()-1, bubble)
        
        # 保存到聊天历史
        if self.current_contact not in self.chat_history:
            self.chat_history[self.current_contact] = []
        self.chat_history[self.current_contact].append({"sender": "self", "message": message})
        
        # 更新联系人列表中的最后一条消息
        for contact in self.contacts:
            if contact['id'] == self.current_contact:
                contact['last_message'] = message
                contact['time'] = "刚刚"
                break
        
        # 清空输入框
        self.message_input.clear()
        
        # 模拟回复
        self.simulate_response()
    
    def simulate_response(self):
        """模拟对方回复"""
        responses = [
            "好的，我知道了",
            "明白了",
            "没问题",
            "等一下，我看看",
            "好的，稍后回复你",
            "收到，谢谢"
        ]
        
        import random
        response = random.choice(responses)
        
        # 延迟回复
        QTimer.singleShot(1000, lambda: self.add_response(response))
    
    def add_response(self, message):
        """添加对方回复"""
        if not self.current_contact:
            return
            
        # 添加到聊天区域
        bubble = MessageBubble(message, False)
        self.chat_content_layout.insertWidget(self.chat_content_layout.count()-1, bubble)
        
        # 保存到聊天历史
        self.chat_history[self.current_contact].append({"sender": "other", "message": message})
        
        # 更新联系人列表中的最后一条消息
        for contact in self.contacts:
            if contact['id'] == self.current_contact:
                contact['last_message'] = message
                contact['time'] = "刚刚"
                # 如果当前没有选中此联系人，增加未读计数
                if contact['id'] != self.current_contact:
                    contact['unread'] += 1
                break
        
        # 刷新联系人列表
        self.load_contacts_list()
    
    def mousePressEvent(self, event):
        """鼠标按下事件 - 开始拖动窗口"""
        if event.button() == Qt.LeftButton and event.y() <= 40:  # 只允许在标题栏区域拖动
            self.dragging = True
            self.drag_position = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()
    
    def mouseMoveEvent(self, event):
        """鼠标移动事件 - 拖动窗口"""
        if event.buttons() & Qt.LeftButton and self.dragging:
            self.move(event.globalPos() - self.drag_position)
            event.accept()
    
    def mouseReleaseEvent(self, event):
        """鼠标释放事件 - 停止拖动窗口"""
        self.dragging = False
        event.accept()
    
    def paintEvent(self, event):
        """绘制窗口 - 设置圆角"""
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
    
    window = WeChatApp()
    window.show()
    
    sys.exit(app.exec_())