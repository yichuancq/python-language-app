import sys
import os

from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QListWidget, QListWidgetItem,
                           QTextEdit, QLineEdit, QPushButton, QSplitter, QVBoxLayout, QHBoxLayout,QGraphicsObject,QLabel,QGridLayout,
                           QFileDialog, QLabel, QScrollArea, QMenu, QAction, QToolButton)
from PyQt5.QtGui import QPixmap, QFont, QColor, QBrush, QIcon, QTextDocument, QTextCursor
from PyQt5.QtCore import Qt, QSize, QTimer, QPoint, QDateTime, pyqtSignal # 添加 pyqtSignal 导入


class ContactItem(QWidget):
    """联系人列表项组件"""
    clicked = pyqtSignal(str)  # 自定义点击信号
    
    def __init__(self, contact_info, parent=None):
        super().__init__(parent)
        self.contact_id = contact_info['id']
        self.initUI(contact_info)
    
    def initUI(self, contact):
        # 创建水平布局
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 5, 10, 5)
        layout.setSpacing(10)
        
        # 头像
        avatar_label = QLabel()
        avatar_label.setFixedSize(40, 40)
        avatar_label.setStyleSheet("border-radius: 4px; background-color: #07C160; color: white; "
                                  "font-size: 18px; font-weight: bold; text-align: center;")
        avatar_label.setText(contact['name'][0])  # 使用名字首字母作为头像
        layout.addWidget(avatar_label)
        
        # 右侧信息区域
        info_layout = QVBoxLayout()
        info_layout.setContentsMargins(0, 0, 0, 0)
        info_layout.setSpacing(3)
        
        # 联系人名称
        name_label = QLabel(contact['name'])
        name_label.setStyleSheet("font-size: 14px; font-weight: 500;")
        info_layout.addWidget(name_label)
        
        # 最后一条消息预览
        # last_msg_label = QLabel(contact['last_message'] if contact['last_message'] else "")
        # last_msg_label.setStyleSheet("font-size: 12px; color: #666666;")
        # last_msg_label.setFixedHeight(18)
        # last_msg_label.setWordWrap(False)
        # last_msg_label.setEllipsis(True)
        # info_layout.addWidget(last_msg_label)
        
  
        # 最后一条消息预览
        last_msg_label = QLabel(contact['last_message'] if contact['last_message'] else "")
        last_msg_label.setStyleSheet("font-size: 12px; color: #666666; "
                                    "max-width: 180px; white-space: nowrap; "
                                    "text-overflow: ellipsis;")  # 添加文本溢出显示省略号的样式
        last_msg_label.setFixedHeight(18)
        last_msg_label.setWordWrap(False)  # 禁止换行
        last_msg_label.setTextInteractionFlags(Qt.TextSelectableByMouse)  # 使文本可选择
        info_layout.addWidget(last_msg_label)

        layout.addLayout(info_layout, 1)
        # 右侧时间和未读消息
        right_layout = QVBoxLayout()
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(5)
        
        # 时间
        time_label = QLabel(contact['time'] if contact['time'] else "")
        time_label.setStyleSheet("font-size: 11px; color: #999999;")
        time_label.setAlignment(Qt.AlignRight)
        right_layout.addWidget(time_label)
        
        # 未读消息
        if contact['unread'] > 0:
            unread_label = QLabel(str(contact['unread']))
            unread_label.setStyleSheet("background-color: #e74c3c; color: white; "
                                      "border-radius: 9px; font-size: 11px; padding: 0 4px;")
            unread_label.setAlignment(Qt.AlignCenter)
            unread_label.setFixedSize(18, 18)
            right_layout.addWidget(unread_label, 0, Qt.AlignRight)
        
        layout.addLayout(right_layout)
        
        # 设置布局
        self.setLayout(layout)
        
        # 设置鼠标样式为手型
        self.setCursor(Qt.PointingHandCursor)
    
    def mousePressEvent(self, event):
        """处理鼠标点击事件"""
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.contact_id)
            event.accept()
        else:
            super().mousePressEvent(event)

class MessageBubble(QWidget):
    """消息气泡组件"""
    def __init__(self, message_data, is_self, parent=None):
        super().__init__(parent)
        self.message_data = message_data
        self.is_self = is_self
        self.initUI()
    
    def initUI(self):
        # 创建主布局
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 5, 0, 5)
        
        # 对方消息居左，自己的消息居右
        if self.is_self:
            main_layout.addStretch()
        else:
            # 对方头像
            avatar_label = QLabel()
            avatar_label.setFixedSize(36, 36)
            avatar_label.setStyleSheet("border-radius: 4px; background-color: #07C160; color: white; "
                                      "font-size: 16px; font-weight: bold; text-align: center;")
            avatar_label.setText("友")  # 对方头像标识
            main_layout.addWidget(avatar_label)
            main_layout.addSpacing(8)
        
        # 创建消息内容布局
        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(0, 0, 0, 0)
        
        # 消息内容
        if self.message_data['type'] == 'text':
            # 文本消息
            message_label = QLabel(self.message_data['content'])
            message_label.setWordWrap(True)
            message_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            
            # 设置气泡样式
            if self.is_self:
                message_label.setStyleSheet("background-color: #95EC69; color: #333333; "
                                          "border-radius: 6px; padding: 6px 10px;")
            else:
                message_label.setStyleSheet("background-color: white; color: #333333; "
                                          "border-radius: 6px; padding: 6px 10px;")
            
            content_layout.addWidget(message_label)
        elif self.message_data['type'] == 'image':
            # 图片消息
            image_label = QLabel()
            image_label.setAlignment(Qt.AlignCenter)
            
            # 尝试加载图片
            try:
                pixmap = QPixmap(self.message_data['content'])
                if not pixmap.isNull():
                    # 缩放图片以适应聊天窗口
                    max_width = 200
                    if pixmap.width() > max_width:
                        pixmap = pixmap.scaledToWidth(max_width, Qt.SmoothTransformation)
                    image_label.setPixmap(pixmap)
                    image_label.setFixedSize(pixmap.size())
                else:
                    image_label.setText("图片加载失败")
            except Exception as e:
                image_label.setText(f"图片加载错误: {str(e)}")
            
            # 设置气泡样式
            if self.is_self:
                image_label.setStyleSheet("background-color: #95EC69; border-radius: 6px; padding: 4px;")
            else:
                image_label.setStyleSheet("background-color: white; border-radius: 6px; padding: 4px;")
            
            content_layout.addWidget(image_label)
        elif self.message_data['type'] == 'file':
            # 文件消息
            file_widget = QWidget()
            file_layout = QHBoxLayout(file_widget)
            file_layout.setContentsMargins(6, 6, 6, 6)
            
            # 文件图标
            file_icon = QLabel("📎")
            file_icon.setStyleSheet("font-size: 24px;")
            file_layout.addWidget(file_icon)
            
            # 文件信息
            file_info = QLabel(f"{self.message_data['content']}\n文件")
            file_info.setStyleSheet("font-size: 12px;")
            file_layout.addWidget(file_info)
            
            # 设置气泡样式
            if self.is_self:
                file_widget.setStyleSheet("background-color: #95EC69; color: #333333; "
                                         "border-radius: 6px;")
            else:
                file_widget.setStyleSheet("background-color: white; color: #333333; "
                                         "border-radius: 6px;")
            
            content_layout.addWidget(file_widget)
        
        # 添加上下文时间（只在需要时显示）
        time_label = QLabel(self.message_data['time'])
        time_label.setStyleSheet("font-size: 10px; color: #999999; margin-bottom: 2px;")
        time_label.setAlignment(Qt.AlignCenter)
        content_layout.addWidget(time_label)
        
        main_layout.addLayout(content_layout)
        
        # 对方消息居左，自己的消息居右
        if self.is_self:
            main_layout.addSpacing(8)
            # 自己的头像
            avatar_label = QLabel()
            avatar_label.setFixedSize(36, 36)
            avatar_label.setStyleSheet("border-radius: 4px; background-color: #07C160; color: white; "
                                      "font-size: 16px; font-weight: bold; text-align: center;")
            avatar_label.setText("我")  # 自己头像标识
            main_layout.addWidget(avatar_label)
        else:
            main_layout.addStretch()
        
        # 设置布局
        self.setLayout(main_layout)

class EmojiPicker(QWidget):
    """表情包选择器（限制20个表情）"""
    emoji_selected = pyqtSignal(str)  # 选中表情时发出信号
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.Popup)  # 设置为弹出窗口
        self.setStyleSheet("background-color: white; border: 1px solid #E0E0E0; "
                          "border-radius: 4px; padding: 5px;")
        self.initUI()
    
    def initUI(self):
        # 创建表情网格布局（4x5网格，共20个表情）
        layout = QGridLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)
        
        # 常用表情列表（限制20个）
        emojis = [
            "😀", "😃", "😄", "😁", "😆", 
            "😊", "😇", "🙂", "🙃", "😉", 
            "😍", "🥰", "😘", "😗", "😙", 
            "😚", "😋", "😛", "😝", "😜"
        ]
        
        # 添加表情按钮
        row = 0
        col = 0
        for emoji in emojis:
            btn = QPushButton(emoji)
            btn.setFixedSize(30, 30)
            btn.setStyleSheet("QPushButton {border: none; font-size: 16px;}"
                             "QPushButton:hover {background-color: #f0f0f0; border-radius: 4px;}")
            btn.clicked.connect(lambda checked, e=emoji: self.on_emoji_clicked(e))
            layout.addWidget(btn, row, col)
            
            # 更新行列索引
            col += 1
            if col >= 5:  # 每行5个表情
                col = 0
                row += 1
        
        # 设置布局
        self.setLayout(layout)
    
    def on_emoji_clicked(self, emoji):
        """处理表情点击事件"""
        self.emoji_selected.emit(emoji)
        self.hide()

class ChatWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        # 聊天数据
        self.chat_data = {
            "张三": [],
            "李四": [],
            "王五": [],
            "微信团队": []
        }
        self.current_contact = None
        self.emoji_picker = None
        self.initUI()
    
    def initUI(self):
        # 设置窗口标题和大小
        self.setWindowTitle('微信')
        self.resize(900, 600)
        
        # 创建主窗口部件和布局
        central_widget = QWidget()
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        
        # 左侧好友列表
        self.contact_list = QListWidget()
        self.contact_list.setFixedWidth(280)
        self.contact_list.setStyleSheet("""
            QListWidget {
                background-color: #f5f5f5;
                border: none;
                border-right: 1px solid #e0e0e0;
            }
            QListWidget::item {
                padding: 0px;
                border-bottom: 1px solid #f0f0f0;
            }
            QListWidget::item:hover {
                background-color: #e8e8e8;
            }
            QListWidget::item:selected {
                background-color: #d9d9d9;
            }
            QScrollBar:vertical {
                border: none;
                width: 8px;
                background: #f5f5f5;
            }
            QScrollBar::handle:vertical {
                background: #c1c1c1;
                min-height: 20px;
                border-radius: 4px;
            }
        """)
        self.setup_contacts()
        splitter.addWidget(self.contact_list)
        
        # 右侧聊天窗口
        self.chat_widget = QWidget()
        chat_layout = QVBoxLayout(self.chat_widget)
        chat_layout.setContentsMargins(0, 0, 0, 0)
        chat_layout.setSpacing(0)
        
        # 聊天头部（显示当前联系人）
        self.chat_header = QLabel("选择一个联系人开始聊天")
        self.chat_header.setFixedHeight(40)
        self.chat_header.setAlignment(Qt.AlignCenter)
        self.chat_header.setStyleSheet("background-color: white; font-size: 16px; "
                                      "font-weight: 500; border-bottom: 1px solid #e0e0e0;")
        chat_layout.addWidget(self.chat_header)
        
        # 聊天历史记录区域（使用QScrollArea替代QTextEdit）
        self.chat_history_area = QScrollArea()
        self.chat_history_area.setWidgetResizable(True)
        self.chat_history_area.setStyleSheet("background-color: #ebebeb; border: none;")
        
        self.chat_history_widget = QWidget()
        self.chat_history_layout = QVBoxLayout(self.chat_history_widget)
        self.chat_history_layout.setAlignment(Qt.AlignTop)
        self.chat_history_layout.setContentsMargins(10, 10, 10, 10)
        self.chat_history_layout.setSpacing(10)
        
        self.chat_history_area.setWidget(self.chat_history_widget)
        chat_layout.addWidget(self.chat_history_area)
        
        # 聊天工具栏（表情包、图片和文件按钮）
        toolbar = QWidget()
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(5, 5, 5, 5)
        toolbar.setStyleSheet("background-color: #f5f5f5;")
        
        # 表情包按钮
        self.emoji_btn = QPushButton("😊")
        self.emoji_btn.setMaximumWidth(40)
        self.emoji_btn.clicked.connect(self.show_emoji_picker)
        toolbar_layout.addWidget(self.emoji_btn)
        
        self.file_btn = QPushButton("📎")
        self.file_btn.setMaximumWidth(40)
        self.file_btn.clicked.connect(self.send_file)
        toolbar_layout.addWidget(self.file_btn)
        
        self.picture_btn = QPushButton("🖼️")
        self.picture_btn.setMaximumWidth(40)
        self.picture_btn.clicked.connect(self.send_picture)
        toolbar_layout.addWidget(self.picture_btn)
        
        toolbar_layout.addStretch()
        chat_layout.addWidget(toolbar)
        
        # 消息输入区域
        input_layout = QHBoxLayout()
        
        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText("输入消息...")
        self.message_input.setMinimumHeight(35)
        self.message_input.returnPressed.connect(self.send_message)
        input_layout.addWidget(self.message_input)
        
        self.send_btn = QPushButton("发送")
        self.send_btn.setMinimumHeight(35)
        self.send_btn.setMinimumWidth(80)
        self.send_btn.clicked.connect(self.send_message)
        input_layout.addWidget(self.send_btn)
        
        chat_layout.addLayout(input_layout)
        
        splitter.addWidget(self.chat_widget)
        splitter.setSizes([280, 620])
        
        main_layout.addWidget(splitter)
        self.setCentralWidget(central_widget)
        
        # 设置窗口样式
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }
            QLineEdit {
                padding: 5px;
                border: 1px solid #ddd;
                border-radius: 3px;
            }
            QPushButton {
                padding: 5px 10px;
                background-color: #f5f5f5;
                border: 1px solid #ddd;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #e8e8e8;
            }
            QPushButton:pressed {
                background-color: #d9d9d9;
            }
        """)
        
        # 初始化表情包选择器
        self.emoji_picker = EmojiPicker(self)
        self.emoji_picker.emoji_selected.connect(self.insert_emoji)
    
    def setup_contacts(self):
        # 添加一些测试联系人
        contacts = [
            {"id": "张三", "name": "张三", "last_message": "你好，最近怎么样？", "time": "09:42", "unread": 2},
            {"id": "李四", "name": "李四", "last_message": "明天一起吃饭吗？", "time": "昨天", "unread": 1},
            {"id": "王五", "name": "王五", "last_message": "收到，谢谢！", "time": "周一", "unread": 0},
            {"id": "微信团队", "name": "微信团队", "last_message": "欢迎使用微信！", "time": "2023-01-01", "unread": 0},
        ]
        
        for contact in contacts:
            item = QListWidgetItem()
            contact_widget = ContactItem(contact)
            contact_widget.clicked.connect(self.select_contact)
            
            item.setSizeHint(contact_widget.sizeHint())
            self.contact_list.addItem(item)
            self.contact_list.setItemWidget(item, contact_widget)
    
    def select_contact(self, contact_id):
        """选择联系人并显示聊天历史"""
        self.current_contact = contact_id
        self.chat_header.setText(contact_id)
        
        # 更新联系人列表中的选中状态
        for i in range(self.contact_list.count()):
            item = self.contact_list.item(i)
            widget = self.contact_list.itemWidget(item)
            if widget and hasattr(widget, 'contact_id') and widget.contact_id == contact_id:
                self.contact_list.setCurrentRow(i)
        
        # 清空并重新加载聊天历史
        self.clear_chat_history()
        self.load_chat_history()
    
    def clear_chat_history(self):
        """清空聊天历史区域"""
        while self.chat_history_layout.count():
            item = self.chat_history_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
    
    def load_chat_history(self):
        """加载当前联系人的聊天历史"""
        if not self.current_contact:
            return
            
        messages = self.chat_data.get(self.current_contact, [])
        for message in messages:
            self.add_message_to_history(message, message['sender'] == 'self')
    
    def add_message_to_history(self, message, is_self):
        """添加消息到聊天历史"""
        bubble = MessageBubble(message, is_self)
        self.chat_history_layout.addWidget(bubble)
        
        # 滚动到底部
        QTimer.singleShot(100, self.scroll_to_bottom)
    
    def scroll_to_bottom(self):
        """滚动到聊天历史底部"""
        scroll_bar = self.chat_history_area.verticalScrollBar()
        scroll_bar.setValue(scroll_bar.maximum())
    
    def show_emoji_picker(self):
        """显示表情包选择器"""
        if self.emoji_picker:
            # 计算表情包选择器的位置
            pos = self.emoji_btn.mapToGlobal(QPoint(0, 0))
            pos.setY(pos.y() - self.emoji_picker.height())
            self.emoji_picker.move(pos)
            self.emoji_picker.show()
    
    def insert_emoji(self, emoji):
        """插入表情到输入框"""
        current_text = self.message_input.text()
        cursor_pos = self.message_input.cursorPosition()
        new_text = current_text[:cursor_pos] + emoji + current_text[cursor_pos:]
        self.message_input.setText(new_text)
        self.message_input.setCursorPosition(cursor_pos + 1)
    
    def send_message(self):
        """发送消息"""
        message_text = self.message_input.text().strip()
        if not message_text or not self.current_contact:
            return
            
        # 创建消息对象
        message = {
            "sender": "self",
            "type": "text",
            "content": message_text,
            "time": QDateTime.currentDateTime().toString("hh:mm")
        }
        
        # 添加到聊天数据
        self.chat_data[self.current_contact].append(message)
        
        # 添加到聊天历史显示
        self.add_message_to_history(message, True)
        
        # 清空输入框
        self.message_input.clear()
        
        # 模拟对方回复
        QTimer.singleShot(1000, self.simulate_reply)
    
    def simulate_reply(self):
        """模拟对方回复"""
        if not self.current_contact:
            return
            
        replies = [
            "好的，我知道了",
            "谢谢！",
            "稍后回复你",
            "没问题",
            "哈哈，有意思",
            "我需要考虑一下",
            "可以的，什么时候？",
            "收到，我会处理的"
        ]
        
        import random
        reply_text = random.choice(replies)
        
        # 创建回复消息对象
        message = {
            "sender": "other",
            "type": "text",
            "content": reply_text,
            "time": QDateTime.currentDateTime().toString("hh:mm")
        }
        
        # 添加到聊天数据
        self.chat_data[self.current_contact].append(message)
        
        # 添加到聊天历史显示
        self.add_message_to_history(message, False)
    
    def send_file(self):
        """发送文件"""
        if not self.current_contact:
            return
            
        file_path, _ = QFileDialog.getOpenFileName(self, "选择文件", "", "所有文件 (*)")
        if file_path:
            filename = os.path.basename(file_path)
            
            # 创建文件消息对象
            message = {
                "sender": "self",
                "type": "file",
                "content": filename,
                "time": QDateTime.currentDateTime().toString("hh:mm")
            }
            
            # 添加到聊天数据
            self.chat_data[self.current_contact].append(message)
            
            # 添加到聊天历史显示
            self.add_message_to_history(message, True)
            
            # 模拟对方回复
            QTimer.singleShot(1000, lambda: self.simulate_reply_file(filename))
    
    def simulate_reply_file(self, filename):
        """模拟对方回复文件接收"""
        if not self.current_contact:
            return
            
        # 创建回复消息对象
        message = {
            "sender": "other",
            "type": "text",
            "content": f"我收到了你的文件: {filename}",
            "time": QDateTime.currentDateTime().toString("hh:mm")
        }
        
        # 添加到聊天数据
        self.chat_data[self.current_contact].append(message)
        
        # 添加到聊天历史显示
        self.add_message_to_history(message, False)
    
    def send_picture(self):
        """发送图片"""
        if not self.current_contact:
            return
            
        file_path, _ = QFileDialog.getOpenFileName(self, "选择图片", "", "图片文件 (*.png *.jpg *.jpeg *.gif)")
        if file_path:
            # 创建图片消息对象
            message = {
                "sender": "self",
                "type": "image",
                "content": file_path,
                "time": QDateTime.currentDateTime().toString("hh:mm")
            }
            
            # 添加到聊天数据
            self.chat_data[self.current_contact].append(message)
            
            # 添加到聊天历史显示
            self.add_message_to_history(message, True)
            
            # 模拟对方回复
            QTimer.singleShot(1000, lambda: self.simulate_reply_picture(file_path))
    
    def simulate_reply_picture(self, file_path):
        """模拟对方回复图片接收"""
        if not self.current_contact:
            return
            
        filename = os.path.basename(file_path)
        
        # 创建回复消息对象
        message = {
            "sender": "other",
            "type": "text",
            "content": f"我收到了你的图片: {filename}",
            "time": QDateTime.currentDateTime().toString("hh:mm")
        }
        
        # 添加到聊天数据
        self.chat_data[self.current_contact].append(message)
        
        # 添加到聊天历史显示
        self.add_message_to_history(message, False)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = ChatWindow()
    window.show()
    sys.exit(app.exec_())