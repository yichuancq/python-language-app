import sys
import requests
import json
import random
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTabWidget, QListWidget, 
                            QVBoxLayout, QHBoxLayout, QWidget, QLabel, QPushButton, 
                            QLineEdit, QMessageBox, QSplitter, QMenu, QAction, QInputDialog)
from PyQt5.QtMultimedia import QMediaPlayer, QMediaContent
from PyQt5.QtMultimediaWidgets import QVideoWidget
from PyQt5.QtCore import Qt, QUrl, QSize
from PyQt5.QtGui import QIcon, QPixmap, QPalette, QColor

class IPTVChannel:
    def __init__(self, name, url, category=None, logo=None):
        self.name = name
        self.url = url
        self.category = category
        self.logo = logo

class InternetTVApp(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # 免费IPTV API源
        self.api_urls = [
            "https://iptv-org.github.io/iptv/index.country.m3u",
            "https://iptv-org.github.io/iptv/index.category.m3u",
            "https://iptv-org.github.io/iptv/index.language.m3u"
        ]
        
        self.channels = []
        self.categories = set()
        self.favorites = set()
        
        self.init_ui()
        self.load_channels(random.choice(self.api_urls))
    
    def init_ui(self):
        self.setWindowTitle("网络电视机")
        self.setGeometry(100, 100, 1200, 800)
        
        # 创建主分割器
        main_splitter = QSplitter(Qt.Horizontal)
        
        # 左侧面板 - 频道列表
        left_panel = QWidget()
        left_layout = QVBoxLayout()
        
        # 顶部控制区
        control_layout = QHBoxLayout()
        
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("搜索频道...")
        self.search_box.textChanged.connect(self.search_channels)
        
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.clicked.connect(self.refresh_channels)
        
        self.add_fav_btn = QPushButton("添加到收藏")
        self.add_fav_btn.clicked.connect(self.add_to_favorites)
        
        self.remove_fav_btn = QPushButton("从收藏移除")
        self.remove_fav_btn.clicked.connect(self.remove_from_favorites)
        
        control_layout.addWidget(self.search_box)
        control_layout.addWidget(self.refresh_btn)
        control_layout.addWidget(self.add_fav_btn)
        control_layout.addWidget(self.remove_fav_btn)
        
        # 标签页控件 - 分类和收藏
        self.tab_widget = QTabWidget()
        
        self.category_list = QListWidget()
        self.category_list.itemDoubleClicked.connect(self.play_selected_channel)
        
        self.favorites_list = QListWidget()
        self.favorites_list.itemDoubleClicked.connect(self.play_selected_channel)
        
        self.tab_widget.addTab(self.category_list, "所有频道")
        self.tab_widget.addTab(self.favorites_list, "收藏频道")
        
        left_layout.addLayout(control_layout)
        left_layout.addWidget(self.tab_widget)
        left_panel.setLayout(left_layout)
        
        # 右侧面板 - 视频播放器
        right_panel = QWidget()
        right_layout = QVBoxLayout()
        
        # 播放器控制区
        player_control_layout = QHBoxLayout()
        
        self.current_channel_label = QLabel("选择一个频道开始播放")
        self.current_channel_label.setAlignment(Qt.AlignCenter)
        
        self.play_btn = QPushButton("播放")
        self.play_btn.clicked.connect(self.play_current_channel)
        
        self.pause_btn = QPushButton("暂停")
        self.pause_btn.clicked.connect(self.pause_current_channel)
        
        self.stop_btn = QPushButton("停止")
        self.stop_btn.clicked.connect(self.stop_current_channel)
        
        player_control_layout.addWidget(self.current_channel_label)
        player_control_layout.addWidget(self.play_btn)
        player_control_layout.addWidget(self.pause_btn)
        player_control_layout.addWidget(self.stop_btn)
        
        # 视频播放区域
        self.video_widget = QVideoWidget()
        self.video_widget.setMinimumSize(640, 480)
        
        # 媒体播放器
        self.player = QMediaPlayer(None, QMediaPlayer.VideoSurface)
        self.player.setVideoOutput(self.video_widget)
        self.player.stateChanged.connect(self.update_buttons)
        self.player.error.connect(self.handle_error)
        
        right_layout.addLayout(player_control_layout)
        right_layout.addWidget(self.video_widget)
        right_panel.setLayout(right_layout)
        
        # 添加到主分割器
        main_splitter.addWidget(left_panel)
        main_splitter.addWidget(right_panel)
        main_splitter.setSizes([400, 800])
        
        self.setCentralWidget(main_splitter)
        
        # 创建菜单栏
        self.create_menu_bar()
        
        # 加载收藏
        self.load_favorites()
    
    def create_menu_bar(self):
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu('文件')
        
        change_api_action = QAction('更改API源', self)
        change_api_action.triggered.connect(self.change_api_source)
        file_menu.addAction(change_api_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction('退出', self)
        exit_action.setShortcut('Ctrl+Q')
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 视图菜单
        view_menu = menubar.addMenu('视图')
        
        fullscreen_action = QAction('全屏', self)
        fullscreen_action.setShortcut('F11')
        fullscreen_action.triggered.connect(self.toggle_fullscreen)
        view_menu.addAction(fullscreen_action)
    
    def load_channels(self, api_url):
        try:
            response = requests.get(api_url)
            if response.status_code == 200:
                lines = response.text.splitlines()
                self.parse_m3u_lines(lines)
                self.update_channel_list()
            else:
                QMessageBox.critical(self, "错误", f"无法加载频道: HTTP {response.status_code}")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载频道时出错: {str(e)}")
    
    def parse_m3u_lines(self, lines):
        self.channels = []
        current_channel = None
        
        for line in lines:
            line = line.strip()
            if line.startswith('#EXTM3U'):
                continue
            elif line.startswith('#EXTINF:'):
                parts = line.split(',', 1)
                if len(parts) > 1:
                    info = parts[0]
                    name = parts[1]
                    
                    # 尝试提取更多信息
                    category = None
                    logo = None
                    
                    if 'tvg-category="' in info:
                        start = info.index('tvg-category="') + 13
                        end = info.index('"', start)
                        category = info[start:end]
                    
                    if 'tvg-logo="' in info:
                        start = info.index('tvg-logo="') + 10
                        end = info.index('"', start)
                        logo = info[start:end]
                    
                    current_channel = IPTVChannel(name, None, category, logo)
                    self.categories.add(category)
            elif line and current_channel:
                current_channel.url = line
                self.channels.append(current_channel)
                current_channel = None
    
    def update_channel_list(self):
        self.category_list.clear()
        
        # 按分类排序
        sorted_channels = sorted(self.channels, key=lambda x: (x.category or "", x.name))
        
        for channel in sorted_channels:
            self.category_list.addItem(f"{channel.category if channel.category else '未分类'} - {channel.name}")
        
        self.update_favorites_list()
    
    def update_favorites_list(self):
        self.favorites_list.clear()
        
        for channel in self.channels:
            if channel.name in self.favorites:
                self.favorites_list.addItem(f"{channel.category if channel.category else '未分类'} - {channel.name}")
    
    def search_channels(self, text):
        self.category_list.clear()
        
        for channel in self.channels:
            if text.lower() in channel.name.lower() or (channel.category and text.lower() in channel.category.lower()):
                self.category_list.addItem(f"{channel.category if channel.category else '未分类'} - {channel.name}")
    
    def play_selected_channel(self, item):
        channel_text = item.text()
        parts = channel_text.split(' - ', 1)
        if len(parts) > 1:
            channel_name = parts[1]
            
            for channel in self.channels:
                if channel.name == channel_name:
                    self.play_channel(channel)
                    break
    
    def play_channel(self, channel):
        self.current_channel = channel
        self.current_channel_label.setText(f"正在播放: {channel.name}")
        
        # 播放前先停止当前播放
        self.player.stop()
        
        # 设置新的媒体内容
        media_content = QMediaContent(QUrl(channel.url))
        self.player.setMedia(media_content)
        
        # 开始播放
        self.player.play()
    
    def play_current_channel(self):
        if hasattr(self, 'current_channel'):
            self.player.play()
    
    def pause_current_channel(self):
        self.player.pause()
    
    def stop_current_channel(self):
        self.player.stop()
        self.current_channel_label.setText("播放已停止")
    
    def update_buttons(self, state):
        if state == QMediaPlayer.PlayingState:
            self.play_btn.setEnabled(False)
            self.pause_btn.setEnabled(True)
            self.stop_btn.setEnabled(True)
        elif state == QMediaPlayer.PausedState:
            self.play_btn.setEnabled(True)
            self.pause_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)
        else:  # StoppedState
            self.play_btn.setEnabled(hasattr(self, 'current_channel'))
            self.pause_btn.setEnabled(False)
            self.stop_btn.setEnabled(False)
    
    def handle_error(self):
        error_message = self.player.errorString()
        QMessageBox.critical(self, "播放错误", f"无法播放频道: {error_message}")
        self.current_channel_label.setText("播放错误")
    
    def add_to_favorites(self):
        current_item = self.category_list.currentItem()
        if current_item:
            channel_text = current_item.text()
            parts = channel_text.split(' - ', 1)
            if len(parts) > 1:
                channel_name = parts[1]
                self.favorites.add(channel_name)
                self.save_favorites()
                self.update_favorites_list()
                QMessageBox.information(self, "成功", f"已将 '{channel_name}' 添加到收藏")
    
    def remove_from_favorites(self):
        current_item = self.favorites_list.currentItem()
        if current_item:
            channel_text = current_item.text()
            parts = channel_text.split(' - ', 1)
            if len(parts) > 1:
                channel_name = parts[1]
                if channel_name in self.favorites:
                    self.favorites.remove(channel_name)
                    self.save_favorites()
                    self.update_favorites_list()
                    QMessageBox.information(self, "成功", f"已将 '{channel_name}' 从收藏中移除")
    
    def save_favorites(self):
        try:
            with open('favorites.json', 'w') as f:
                json.dump(list(self.favorites), f)
        except Exception as e:
            print(f"保存收藏夹失败: {e}")
    
    def load_favorites(self):
        try:
            with open('favorites.json', 'r') as f:
                self.favorites = set(json.load(f))
        except (FileNotFoundError, json.JSONDecodeError):
            self.favorites = set()
    
    def refresh_channels(self):
        self.load_channels(random.choice(self.api_urls))
    
    def change_api_source(self):
        current_api = self.api_urls[0]  # 使用第一个API作为当前API
        new_api, ok = QInputDialog.getText(
            self, "更改API源", "请输入新的IPTV m3u列表URL:", 
            text=current_api
        )
        
        if ok and new_api:
            self.api_urls = [new_api] + self.api_urls[1:]
            self.load_channels(new_api)
    
    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # 设置应用样式
    app.setStyle("Fusion")
    
    # 设置深色主题
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(53, 53, 53))
    palette.setColor(QPalette.WindowText, Qt.white)
    palette.setColor(QPalette.Base, QColor(25, 25, 25))
    palette.setColor(QPalette.AlternateBase, QColor(53, 53, 53))
    palette.setColor(QPalette.ToolTipBase, Qt.white)
    palette.setColor(QPalette.ToolTipText, Qt.white)
    palette.setColor(QPalette.Text, Qt.white)
    palette.setColor(QPalette.Button, QColor(53, 53, 53))
    palette.setColor(QPalette.ButtonText, Qt.white)
    palette.setColor(QPalette.BrightText, Qt.red)
    palette.setColor(QPalette.Link, QColor(42, 130, 218))
    palette.setColor(QPalette.Highlight, QColor(42, 130, 218))
    palette.setColor(QPalette.HighlightedText, Qt.black)
    app.setPalette(palette)
    
    window = InternetTVApp()
    window.show()
    sys.exit(app.exec_())    