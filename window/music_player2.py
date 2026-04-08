import sys
import json
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QPushButton, QListWidget, 
                            QListWidgetItem, QScrollArea, QSlider, QStyle,
                            QFrame, QGridLayout, QSplitter, QStackedWidget,
                            QLineEdit, QTabWidget, QMenu, QAction)
from PyQt5.QtCore import Qt, QSize, QUrl, QPoint, QTimer, pyqtSignal
from PyQt5.QtGui import QPalette, QColor, QPixmap, QIcon, QFont, QPainter, QBrush, QContextMenuEvent


# 模拟数据
mock_data = {
    "playlists": [
        {"id": 1, "title": "推荐歌单", "description": "根据你的喜好推荐", "cover": "#FF5722", "count": 20, "tracks": []},
        {"id": 2, "title": "华语金曲", "description": "经典华语歌曲", "cover": "#3F51B5", "count": 18, "tracks": []},
        {"id": 3, "title": "欧美流行", "description": "最新欧美热门歌曲", "cover": "#4CAF50", "count": 25, "tracks": []},
        {"id": 4, "title": "轻音乐", "description": "放松心情的轻音乐", "cover": "#9C27B0", "count": 15, "tracks": []},
        {"id": 5, "title": "摇滚精选", "description": "经典摇滚歌曲合集", "cover": "#F44336", "count": 30, "tracks": []}
    ],
    "daily_recommendations": [
        {"id": 101, "title": "晴天", "artist": "周杰伦", "album": "叶惠美", "duration": "4:26", "cover": "#FF9800"},
        {"id": 102, "title": "简单爱", "artist": "周杰伦", "album": "范特西", "duration": "4:53", "cover": "#2196F3"},
        {"id": 103, "title": "以父之名", "artist": "周杰伦", "album": "范特西", "duration": "4:32", "cover": "#009688"},
        {"id": 104, "title": "夜曲", "artist": "周杰伦", "album": "十一月的萧邦", "duration": "4:45", "cover": "#FF5722"},
        {"id": 105, "title": "稻香", "artist": "周杰伦", "album": "魔杰座", "duration": "4:03", "cover": "#673AB7"}
    ],
    "top_lists": [
        {"id": 201, "title": "飙升榜", "description": "热度飙升最快的歌曲", "cover": "#E91E63", "tracks": [
            {"id": 301, "title": "孤勇者", "artist": "陈奕迅", "album": "中岛美嘉", "duration": "3:45", "rank": 1, "change": "up"},
            {"id": 302, "title": "雪 Distance", "artist": "Capper/罗言", "album": "雪 Distance", "duration": "3:22", "rank": 2, "change": "up"},
            {"id": 303, "title": "凄美地", "artist": "郭顶", "album": "飞行器的执行周期", "duration": "4:18", "rank": 3, "change": "down"},
            {"id": 304, "title": "悬溺", "artist": "葛东琪", "album": "悬溺", "duration": "3:56", "rank": 4, "change": "up"},
            {"id": 305, "title": "奢香夫人", "artist": "凤凰传奇", "album": "最炫民族风", "duration": "4:02", "rank": 5, "change": "same"}
        ]},
        {"id": 202, "title": "新歌榜", "description": "最新发布的热门歌曲", "cover": "#00BCD4", "tracks": [
            {"id": 306, "title": "花海", "artist": "周杰伦", "album": "魔杰座", "duration": "4:23", "rank": 1, "change": "same"},
            {"id": 307, "title": "一路生花", "artist": "温奕心", "album": "一路生花", "duration": "3:58", "rank": 2, "change": "up"},
            {"id": 308, "title": "凄美地", "artist": "郭顶", "album": "飞行器的执行周期", "duration": "4:18", "rank": 3, "change": "up"},
            {"id": 309, "title": "雪 Distance", "artist": "Capper/罗言", "album": "雪 Distance", "duration": "3:22", "rank": 4, "change": "down"},
            {"id": 310, "title": "晴天", "artist": "周杰伦", "album": "叶惠美", "duration": "4:26", "rank": 5, "change": "up"}
        ]},
        {"id": 203, "title": "原创榜", "description": "原创音乐人作品", "cover": "#FFC107", "tracks": [
            {"id": 311, "title": "凄美地", "artist": "郭顶", "album": "飞行器的执行周期", "duration": "4:18", "rank": 1, "change": "same"},
            {"id": 312, "title": "悬溺", "artist": "葛东琪", "album": "悬溺", "duration": "3:56", "rank": 2, "change": "up"},
            {"id": 313, "title": "雪 Distance", "artist": "Capper/罗言", "album": "雪 Distance", "duration": "3:22", "rank": 3, "change": "down"},
            {"id": 314, "title": "一路生花", "artist": "温奕心", "album": "一路生花", "duration": "3:58", "rank": 4, "change": "up"},
            {"id": 315, "title": "孤勇者", "artist": "陈奕迅", "album": "中岛美嘉", "duration": "3:45", "rank": 5, "change": "up"}
        ]}
    ],
    "artists": [
        {"id": 401, "name": "周杰伦", "cover": "#FF5722", "type": "singer"},
        {"id": 402, "name": "陈奕迅", "cover": "#3F51B5", "type": "singer"},
        {"id": 403, "name": "林俊杰", "cover": "#4CAF50", "type": "singer"},
        {"id": 404, "name": "邓紫棋", "cover": "#9C27B0", "type": "singer"},
        {"id": 405, "name": "五月天", "cover": "#F44336", "type": "band"}
    ]
}


class ColorBlock(QWidget):
    """色块组件，用于模拟图片"""
    def __init__(self, color, size=QSize(100, 100)):
        super().__init__()
        self.color = color
        self.size_hint = size
        self.setFixedSize(size)
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        brush = QBrush(QColor(self.color))
        painter.fillRect(self.rect(), brush)


class PlaylistItem(QWidget):
    """歌单项组件"""
    def __init__(self, playlist_data):
        super().__init__()
        self.data = playlist_data
        self.initUI()
    
    def initUI(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        # 封面图（色块）
        self.cover_container = QWidget()
        self.cover_container.setFixedSize(120, 120)
        cover_layout = QVBoxLayout(self.cover_container)
        cover_layout.setContentsMargins(0, 0, 0, 0)
        
        self.cover = ColorBlock(self.data["cover"], QSize(120, 120))
        cover_layout.addWidget(self.cover)
        
        # 播放按钮覆盖层（默认隐藏）
        self.play_overlay = QWidget()
        self.play_overlay.setFixedSize(120, 120)
        self.play_overlay.setStyleSheet("background-color: rgba(0, 0, 0, 0.5); opacity: 0;")
        play_btn = QPushButton()
        play_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        play_btn.setFixedSize(40, 40)
        play_btn.setStyleSheet("""
            QPushButton {
                border: 2px solid white;
                border-radius: 20px;
                background-color: rgba(0, 0, 0, 0.7);
                color: white;
            }
            QPushButton:hover {
                background-color: rgba(0, 0, 0, 0.9);
            }
        """)
        play_layout = QVBoxLayout(self.play_overlay)
        play_layout.setAlignment(Qt.AlignCenter)
        play_layout.addWidget(play_btn)
        
        cover_layout.addWidget(self.play_overlay)
        
        # 鼠标悬停效果
        self.cover_container.enterEvent = self.on_cover_enter
        self.cover_container.leaveEvent = self.on_cover_leave
        play_btn.clicked.connect(lambda: print(f"播放歌单: {self.data['title']}"))
        
        layout.addWidget(self.cover_container, alignment=Qt.AlignCenter)
        
        # 标题
        title_label = QLabel(self.data["title"])
        title_label.setAlignment(Qt.AlignLeft)
        title_label.setWordWrap(True)
        title_label.setMaximumWidth(120)
        title_label.setStyleSheet("font-weight: 500;")
        layout.addWidget(title_label)
        
        # 描述
        desc_label = QLabel(f"{self.data['count']}首歌 · {self.data['description']}")
        desc_label.setAlignment(Qt.AlignLeft)
        desc_label.setWordWrap(True)
        desc_label.setMaximumWidth(120)
        desc_label.setStyleSheet("color: #888; font-size: 12px;")
        layout.addWidget(desc_label)
    
    def on_cover_enter(self, event):
        """鼠标进入封面时显示播放按钮"""
        self.play_overlay.setStyleSheet("background-color: rgba(0, 0, 0, 0.5); opacity: 1; transition: opacity 0.3s;")
    
    def on_cover_leave(self, event):
        """鼠标离开封面时隐藏播放按钮"""
        self.play_overlay.setStyleSheet("background-color: rgba(0, 0, 0, 0.5); opacity: 0; transition: opacity 0.3s;")


class SongItem(QWidget):
    """歌曲项组件"""
    song_played = pyqtSignal(dict)
    
    def __init__(self, song_data, show_album=True, is_playing=False):
        super().__init__()
        self.data = song_data
        self.show_album = show_album
        self.is_playing = is_playing
        self.initUI()
    
    def initUI(self):
        self.setStyleSheet("""
            SongItem {
                padding: 8px 0;
            }
            SongItem:hover {
                background-color: #f5f5f5;
            }
        """)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 10, 0)
        
        # 序号/播放图标
        self.rank_widget = QWidget()
        self.rank_layout = QHBoxLayout(self.rank_widget)
        self.rank_layout.setContentsMargins(0, 0, 0, 0)
        self.rank_layout.setAlignment(Qt.AlignCenter)
        
        self.rank_label = QLabel(str(self.data.get("rank", "")))
        self.rank_label.setFixedWidth(30)
        self.rank_label.setAlignment(Qt.AlignCenter)
        if "rank" in self.data:
            if self.data["change"] == "up":
                self.rank_label.setStyleSheet("color: #e64340;")
            elif self.data["change"] == "down":
                self.rank_label.setStyleSheet("color: #00b42a;")
        self.rank_layout.addWidget(self.rank_label)
        
        self.play_icon = QPushButton()
        self.play_icon.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        self.play_icon.setFixedSize(20, 20)
        self.play_icon.setStyleSheet("""
            QPushButton {
                border: none;
                background-color: transparent;
                color: #C10D0C;
                opacity: 0;
            }
            QPushButton:hover {
                color: #E3170D;
            }
        """)
        self.play_icon.clicked.connect(self.play_song)
        self.rank_layout.addWidget(self.play_icon)
        
        layout.addWidget(self.rank_widget)
        
        # 封面图（色块）
        if "cover" in self.data:
            self.cover = ColorBlock(self.data["cover"], QSize(40, 40))
            layout.addWidget(self.cover)
        
        # 歌曲信息
        info_layout = QVBoxLayout()
        info_layout.setContentsMargins(8, 0, 0, 0)
        
        title_label = QLabel(self.data["title"])
        title_label.setAlignment(Qt.AlignLeft)
        title_label.setStyleSheet("font-weight: 500;")
        info_layout.addWidget(title_label)
        
        sub_info = f"{self.data['artist']}"
        if self.show_album:
            sub_info += f" - {self.data['album']}"
        sub_label = QLabel(sub_info)
        sub_label.setAlignment(Qt.AlignLeft)
        sub_label.setStyleSheet("color: #888; font-size: 12px;")
        info_layout.addWidget(sub_label)
        
        layout.addLayout(info_layout, 1)
        
        # 时长
        self.duration_label = QLabel(self.data["duration"])
        self.duration_label.setFixedWidth(50)
        self.duration_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.duration_label)
        
        # 操作按钮
        self.operation_buttons = QWidget()
        self.operation_layout = QHBoxLayout(self.operation_buttons)
        self.operation_layout.setContentsMargins(0, 0, 0, 0)
        self.operation_layout.setSpacing(5)
        
        self.like_btn = QPushButton()
        self.like_btn.setIcon(self.style().standardIcon(QStyle.SP_HeartOutline))
        self.like_btn.setFixedSize(20, 20)
        self.like_btn.setStyleSheet("""
            QPushButton {
                border: none;
                background-color: transparent;
                color: #888;
                opacity: 0;
            }
            QPushButton:hover {
                color: #C10D0C;
            }
        """)
        self.like_btn.clicked.connect(lambda: print(f"喜欢歌曲: {self.data['title']}"))
        self.operation_layout.addWidget(self.like_btn)
        
        self.add_btn = QPushButton()
        self.add_btn.setIcon(self.style().standardIcon(QStyle.SP_DialogApplyButton))
        self.add_btn.setFixedSize(20, 20)
        self.add_btn.setStyleSheet("""
            QPushButton {
                border: none;
                background-color: transparent;
                color: #888;
                opacity: 0;
            }
            QPushButton:hover {
                color: #333;
            }
        """)
        self.add_btn.clicked.connect(lambda: print(f"添加歌曲: {self.data['title']}"))
        self.operation_layout.addWidget(self.add_btn)
        
        self.more_btn = QPushButton()
        self.more_btn.setIcon(self.style().standardIcon(QStyle.SP_TitleBarMenuButton))
        self.more_btn.setFixedSize(20, 20)
        self.more_btn.setStyleSheet("""
            QPushButton {
                border: none;
                background-color: transparent;
                color: #888;
                opacity: 0;
            }
            QPushButton:hover {
                color: #333;
            }
        """)
        self.more_btn.clicked.connect(self.show_menu)
        self.operation_layout.addWidget(self.more_btn)
        
        layout.addWidget(self.operation_buttons)
        
        # 设置初始状态
        self.update_state()
    
    def update_state(self):
        """更新歌曲项状态"""
        if self.is_playing:
            self.rank_label.hide()
            self.play_icon.show()
            self.play_icon.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))
            self.setStyleSheet("""
                SongItem {
                    padding: 8px 0;
                    background-color: #f0f0f0;
                }
            """)
        else:
            self.rank_label.show()
            self.play_icon.hide()
            self.setStyleSheet("""
                SongItem {
                    padding: 8px 0;
                }
                SongItem:hover {
                    background-color: #f5f5f5;
                }
            """)
    
    def enterEvent(self, event):
        """鼠标进入时显示操作按钮"""
        if not self.is_playing:
            self.rank_label.hide()
            self.play_icon.show()
        
        self.like_btn.setStyleSheet("""
            QPushButton {
                border: none;
                background-color: transparent;
                color: #888;
                opacity: 1;
            }
            QPushButton:hover {
                color: #C10D0C;
            }
        """)
        
        self.add_btn.setStyleSheet("""
            QPushButton {
                border: none;
                background-color: transparent;
                color: #888;
                opacity: 1;
            }
            QPushButton:hover {
                color: #333;
            }
        """)
        
        self.more_btn.setStyleSheet("""
            QPushButton {
                border: none;
                background-color: transparent;
                color: #888;
                opacity: 1;
            }
            QPushButton:hover {
                color: #333;
            }
        """)
    
    def leaveEvent(self, event):
        """鼠标离开时隐藏操作按钮"""
        if not self.is_playing:
            self.rank_label.show()
            self.play_icon.hide()
        
        self.like_btn.setStyleSheet("""
            QPushButton {
                border: none;
                background-color: transparent;
                color: #888;
                opacity: 0;
            }
            QPushButton:hover {
                color: #C10D0C;
            }
        """)
        
        self.add_btn.setStyleSheet("""
            QPushButton {
                border: none;
                background-color: transparent;
                color: #888;
                opacity: 0;
            }
            QPushButton:hover {
                color: #333;
            }
        """)
        
        self.more_btn.setStyleSheet("""
            QPushButton {
                border: none;
                background-color: transparent;
                color: #888;
                opacity: 0;
            }
            QPushButton:hover {
                color: #333;
            }
        """)
    
    def play_song(self):
        """播放歌曲"""
        self.song_played.emit(self.data)
    
    def show_menu(self):
        """显示右键菜单"""
        menu = QMenu(self)
        
        play_action = QAction("播放", self)
        play_action.triggered.connect(self.play_song)
        
        add_action = QAction("添加到歌单", self)
        add_action.triggered.connect(lambda: print(f"添加到歌单: {self.data['title']}"))
        
        like_action = QAction("喜欢", self)
        like_action.triggered.connect(lambda: print(f"喜欢歌曲: {self.data['title']}"))
        
        download_action = QAction("下载", self)
        download_action.triggered.connect(lambda: print(f"下载歌曲: {self.data['title']}"))
        
        menu.addAction(play_action)
        menu.addAction(add_action)
        menu.addAction(like_action)
        menu.addSeparator()
        menu.addAction(download_action)
        
        menu.exec_(self.more_btn.mapToGlobal(QPoint(0, 0)))


class ArtistItem(QWidget):
    """歌手项组件"""
    def __init__(self, artist_data):
        super().__init__()
        self.data = artist_data
        self.initUI()
    
    def initUI(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        # 封面图（色块）
        self.cover = ColorBlock(self.data["cover"], QSize(100, 100))
        self.cover.setStyleSheet("border-radius: 50px;")
        layout.addWidget(self.cover, alignment=Qt.AlignCenter)
        
        # 标题
        title_label = QLabel(self.data["name"])
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-weight: 500;")
        layout.addWidget(title_label)
        
        # 类型
        type_label = QLabel("歌手" if self.data["type"] == "singer" else "乐队")
        type_label.setAlignment(Qt.AlignCenter)
        type_label.setStyleSheet("color: #888; font-size: 12px;")
        layout.addWidget(type_label)


class MusicPlayer(QMainWindow):
    """网易音乐界面主窗口"""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("网易云音乐")
        self.setMinimumSize(1000, 700)
        
        # 当前播放歌曲
        self.current_song = None
        self.is_playing = False
        self.current_song_item = None
        
        # 初始化UI
        self.initUI()
        self.load_data()
    
    def initUI(self):
        # 主布局
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 顶部导航栏
        self.create_navigation_bar(main_layout)
        
        # 主体内容区域
        content_splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(content_splitter)
        
        # 左侧边栏
        self.create_sidebar(content_splitter)
        
        # 右侧内容区域
        self.content_area = QStackedWidget()
        content_splitter.addWidget(self.content_area)
        content_splitter.setSizes([200, 800])  # 初始大小比例
        
        # 底部播放控制栏
        self.create_playback_bar(main_layout)
    
    def create_navigation_bar(self, parent_layout):
        """创建顶部导航栏"""
        nav_bar = QWidget()
        nav_bar.setStyleSheet("background-color: #242424; color: white;")
        nav_bar.setFixedHeight(60)
        
        nav_layout = QHBoxLayout(nav_bar)
        nav_layout.setContentsMargins(20, 0, 20, 0)
        
        # 网易云音乐Logo
        logo_label = QLabel("网易云音乐")
        logo_label.setStyleSheet("font-size: 20px; font-weight: bold;")
        nav_layout.addWidget(logo_label)
        
        # 主导航按钮
        nav_buttons = ["发现音乐", "我的音乐", "朋友", "商城", "音乐人", "下载客户端"]
        for text in nav_buttons:
            btn = QPushButton(text)
            btn.setFixedHeight(60)
            btn.setStyleSheet("""
                QPushButton {border: none; padding: 0 15px; font-size: 14px;}
                QPushButton:hover {background-color: #000;}
                QPushButton:pressed {background-color: #333;}
            """)
            if text == "发现音乐":
                btn.setStyleSheet("""
                    QPushButton {border: none; padding: 0 15px; font-size: 14px; background-color: #000;}
                """)
            nav_layout.addWidget(btn)
        
        # 搜索框
        search_box = QLineEdit()
        search_box.setPlaceholderText("搜索歌曲、歌手、专辑")
        search_box.setFixedSize(200, 30)
        search_box.setStyleSheet("""
            QLineEdit {
                border-radius: 15px;
                padding-left: 15px;
                padding-right: 15px;
                background-color: #fff;
                color: #333;
                font-size: 12px;
            }
        """)
        nav_layout.addWidget(search_box)
        
        # 登录按钮
        login_btn = QPushButton("登录")
        login_btn.setFixedHeight(30)
        login_btn.setStyleSheet("""
            QPushButton {border: 1px solid #888; border-radius: 15px; padding: 0 15px; font-size: 12px;}
            QPushButton:hover {border-color: #fff;}
        """)
        nav_layout.addWidget(login_btn)
        
        nav_layout.addStretch()
        parent_layout.addWidget(nav_bar)
    
    def create_sidebar(self, parent_widget):
        """创建左侧边栏"""
        sidebar = QWidget()
        sidebar.setStyleSheet("background-color: #f5f5f5;")
        
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        
        # 侧边栏标签页
        sidebar_tabs = QTabWidget()
        sidebar_tabs.setStyleSheet("""
            QTabWidget::pane {border: none;}
            QTabBar::tab {height: 40px; width: 100px; text-align: center;}
            QTabBar::tab:selected {background-color: #fff; font-weight: bold;}
        """)
        sidebar_layout.addWidget(sidebar_tabs)
        
        # 我的音乐标签页
        my_music_tab = QWidget()
        my_music_layout = QVBoxLayout(my_music_tab)
        my_music_layout.setContentsMargins(0, 0, 0, 0)
        
        my_music_items = ["本地音乐", "下载管理", "我的收藏", "最近播放"]
        for item in my_music_items:
            btn = QPushButton(item)
            btn.setFixedHeight(40)
            btn.setStyleSheet("""
                QPushButton {border: none; text-align: left; padding-left: 20px; background-color: #f5f5f5;}
                QPushButton:hover {background-color: #eee;}
            """)
            my_music_layout.addWidget(btn)
        
        my_music_layout.addStretch()
        sidebar_tabs.addTab(my_music_tab, "我的音乐")
        
        # 发现标签页
        discover_tab = QWidget()
        discover_layout = QVBoxLayout(discover_tab)
        discover_layout.setContentsMargins(0, 0, 0, 0)
        
        discover_items = ["推荐", "排行榜", "歌单", "主播电台", "歌手", "新碟上架"]
        for item in discover_items:
            btn = QPushButton(item)
            btn.setFixedHeight(40)
            btn.setStyleSheet("""
                QPushButton {border: none; text-align: left; padding-left: 20px; background-color: #f5f5f5;}
                QPushButton:hover {background-color: #eee;}
            """)
            if item == "推荐":
                btn.setStyleSheet("""
                    QPushButton {border-left: 3px solid #C10D0C; text-align: left; padding-left: 17px; 
                                 background-color: #fff; font-weight: bold;}
                """)
            discover_layout.addWidget(btn)
        
        discover_layout.addStretch()
        sidebar_tabs.addTab(discover_tab, "发现")
        
        parent_widget.addWidget(sidebar)
    
    def create_playback_bar(self, parent_layout):
        """创建底部播放控制栏"""
        playback_bar = QWidget()
        playback_bar.setStyleSheet("background-color: #f8f8f8; border-top: 1px solid #e0e0e0;")
        playback_bar.setFixedHeight(80)
        
        playback_layout = QHBoxLayout(playback_bar)
        playback_layout.setContentsMargins(20, 10, 20, 10)
        
        # 当前播放歌曲信息
        self.song_info_widget = QWidget()
        song_info_layout = QHBoxLayout(self.song_info_widget)
        song_info_layout.setContentsMargins(0, 0, 0, 0)
        
        # 当前播放歌曲封面
        self.current_cover = ColorBlock("#FF5722", QSize(60, 60))
        song_info_layout.addWidget(self.current_cover)
        
        # 当前播放歌曲文本信息
        self.song_title_label = QLabel("未播放歌曲")
        self.song_title_label.setStyleSheet("font-weight: 500;")
        
        self.song_artist_label = QLabel("")
        self.song_artist_label.setStyleSheet("color: #888; font-size: 12px;")
        
        song_text_layout = QVBoxLayout()
        song_text_layout.setContentsMargins(10, 0, 0, 0)
        song_text_layout.addWidget(self.song_title_label)
        song_text_layout.addWidget(self.song_artist_label)
        
        song_info_layout.addLayout(song_text_layout)
        
        # 操作按钮
        song_ops_layout = QVBoxLayout()
        song_ops_layout.setContentsMargins(10, 0, 0, 0)
        
        self.like_btn = QPushButton()
        self.like_btn.setIcon(self.style().standardIcon(QStyle.SP_HeartOutline))
        self.like_btn.setFixedSize(20, 20)
        self.like_btn.setStyleSheet("""
            QPushButton {
                border: none;
                background-color: transparent;
                color: #888;
            }
            QPushButton:hover {
                color: #C10D0C;
            }
        """)
        self.like_btn.clicked.connect(lambda: print("喜欢当前歌曲"))
        
        self.add_btn = QPushButton()
        self.add_btn.setIcon(self.style().standardIcon(QStyle.SP_DialogApplyButton))
        self.add_btn.setFixedSize(20, 20)
        self.add_btn.setStyleSheet("""
            QPushButton {
                border: none;
                background-color: transparent;
                color: #888;
            }
            QPushButton:hover {
                color: #333;
            }
        """)
        self.add_btn.clicked.connect(lambda: print("添加到歌单"))
        
        ops_buttons_layout = QHBoxLayout()
        ops_buttons_layout.addWidget(self.like_btn)
        ops_buttons_layout.addWidget(self.add_btn)
        ops_buttons_layout.addStretch()
        
        song_ops_layout.addLayout(ops_buttons_layout)
        song_ops_layout.addStretch()
        
        song_info_layout.addLayout(song_ops_layout)
        
        playback_layout.addWidget(self.song_info_widget, 1)
        
        # 播放控制按钮
        control_widget = QWidget()
        control_layout = QVBoxLayout(control_widget)
        control_layout.setContentsMargins(0, 0, 0, 0)
        
        # 上一首/播放/下一首按钮
        btn_layout = QHBoxLayout()
        btn_layout.setAlignment(Qt.AlignCenter)
        
        self.loop_btn = QPushButton()
        self.loop_btn.setIcon(self.style().standardIcon(QStyle.SP_BrowserReload))
        self.loop_btn.setFixedSize(30, 30)
        self.loop_btn.setStyleSheet("border: none;")
        self.loop_btn.clicked.connect(lambda: print("切换播放模式"))
        btn_layout.addWidget(self.loop_btn)
        
        prev_btn = QPushButton()
        prev_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaSkipBackward))
        prev_btn.setFixedSize(30, 30)
        prev_btn.setStyleSheet("border: none;")
        prev_btn.clicked.connect(self.play_previous)
        btn_layout.addWidget(prev_btn)
        
        self.play_pause_btn = QPushButton()
        self.play_pause_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        self.play_pause_btn.setFixedSize(40, 40)
        self.play_pause_btn.setStyleSheet("border: none;")
        self.play_pause_btn.clicked.connect(self.toggle_playback)
        btn_layout.addWidget(self.play_pause_btn)
        
        next_btn = QPushButton()
        next_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaSkipForward))
        next_btn.setFixedSize(30, 30)
        next_btn.setStyleSheet("border: none;")
        next_btn.clicked.connect(self.play_next)
        btn_layout.addWidget(next_btn)
        
        self.random_btn = QPushButton()
        self.random_btn.setIcon(self.style().standardIcon(QStyle.SP_FileDialogStart))
        self.random_btn.setFixedSize(30, 30)
        self.random_btn.setStyleSheet("border: none;")
        self.random_btn.clicked.connect(lambda: print("随机播放"))
        btn_layout.addWidget(self.random_btn)
        
        control_layout.addLayout(btn_layout)
        
        # 进度条
        progress_layout = QHBoxLayout()
        
        self.current_time_label = QLabel("00:00")
        self.current_time_label.setFixedWidth(40)
        self.current_time_label.setStyleSheet("font-size: 12px;")
        progress_layout.addWidget(self.current_time_label)
        
        self.progress_bar = QSlider(Qt.Horizontal)
        self.progress_bar.setFixedHeight(5)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setStyleSheet("""
            QSlider::groove:horizontal {
                border: 1px solid #bbb;
                background: white;
                height: 5px;
                border-radius: 2px;
            }
            QSlider::handle:horizontal {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #eee, stop:1 #ccc);
                border: 1px solid #777;
                width: 13px;
                margin: -4px 0;
                border-radius: 6px;
            }
            QSlider::handle:horizontal:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #f5f5f5, stop:1 #e0e0e0);
            }
        """)
        progress_layout.addWidget(self.progress_bar)
        
        self.total_time_label = QLabel("00:00")
        self.total_time_label.setFixedWidth(40)
        self.total_time_label.setStyleSheet("font-size: 12px;")
        progress_layout.addWidget(self.total_time_label)
        
        control_layout.addLayout(progress_layout)
        
        playback_layout.addWidget(control_widget, 3)
        
        # 音量控制