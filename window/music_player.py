import sys
import json
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QPushButton, QListWidget, 
                            QListWidgetItem, QScrollArea, QSlider, QStyle,
                            QFrame, QGridLayout, QSplitter, QStackedWidget,
                            QLineEdit, QTabWidget)
from PyQt5.QtCore import Qt, QSize, QUrl, QPoint, QTimer
from PyQt5.QtGui import QPalette, QColor, QPixmap, QIcon, QFont, QPainter, QBrush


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
        self.cover = ColorBlock(self.data["cover"], QSize(120, 120))
        layout.addWidget(self.cover, alignment=Qt.AlignCenter)
        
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


class SongItem(QWidget):
    """歌曲项组件"""
    def __init__(self, song_data, show_album=True):
        super().__init__()
        self.data = song_data
        self.show_album = show_album
        self.initUI()
    
    def initUI(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 8)
        
        # 序号
        rank_label = QLabel(str(self.data.get("rank", "")))
        rank_label.setFixedWidth(30)
        rank_label.setAlignment(Qt.AlignCenter)
        if "rank" in self.data:
            if self.data["change"] == "up":
                rank_label.setStyleSheet("color: #e64340;")
            elif self.data["change"] == "down":
                rank_label.setStyleSheet("color: #00b42a;")
        layout.addWidget(rank_label)
        
        # 封面图（色块）
        if "cover" in self.data:
            cover = ColorBlock(self.data["cover"], QSize(40, 40))
            layout.addWidget(cover)
        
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
        duration_label = QLabel(self.data["duration"])
        duration_label.setFixedWidth(50)
        duration_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(duration_label)
        
        # 播放按钮
        play_btn = QPushButton()
        play_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        play_btn.setFixedSize(24, 24)
        play_btn.setStyleSheet("border: none;")
        play_btn.clicked.connect(self.play_song)
        layout.addWidget(play_btn)
    
    def play_song(self):
        print(f"播放歌曲: {self.data['title']} - {self.data['artist']}")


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
        playback_layout.addWidget(self.song_info_widget, 1)
        
        # 播放控制按钮
        control_widget = QWidget()
        control_layout = QVBoxLayout(control_widget)
        control_layout.setContentsMargins(0, 0, 0, 0)
        
        # 上一首/播放/下一首按钮
        btn_layout = QHBoxLayout()
        btn_layout.setAlignment(Qt.AlignCenter)
        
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
        """)
        progress_layout.addWidget(self.progress_bar)
        
        self.total_time_label = QLabel("00:00")
        self.total_time_label.setFixedWidth(40)
        self.total_time_label.setStyleSheet("font-size: 12px;")
        progress_layout.addWidget(self.total_time_label)
        
        control_layout.addLayout(progress_layout)
        
        playback_layout.addWidget(control_widget, 3)
        
        # 音量控制
        volume_widget = QWidget()
        volume_layout = QHBoxLayout(volume_widget)
        volume_layout.setContentsMargins(0, 0, 0, 0)
        
        volume_btn = QPushButton()
        volume_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaVolume))
        volume_btn.setFixedSize(24, 24)
        volume_btn.setStyleSheet("border: none;")
        volume_layout.addWidget(volume_btn)
        
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setFixedWidth(100)
        self.volume_slider.setFixedHeight(5)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(70)
        self.volume_slider.setStyleSheet("""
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
        """)
        volume_layout.addWidget(self.volume_slider)
        
        playback_layout.addWidget(volume_widget, 1)
        
        parent_layout.addWidget(playback_bar)
    
    def load_data(self):
        """加载模拟数据并创建内容页面"""
        # 创建推荐页面
        self.create_recommendation_page()
        
        # 创建排行榜页面
        self.create_top_lists_page()
        
        # 创建歌单页面
        self.create_playlists_page()
        
        # 创建歌手页面
        self.create_artists_page()
    
    def create_recommendation_page(self):
        """创建推荐页面"""
        recommendation_widget = QWidget()
        recommendation_layout = QVBoxLayout(recommendation_widget)
        recommendation_layout.setContentsMargins(20, 20, 20, 20)
        
        # 轮播图区域（用色块模拟）
        carousel = ColorBlock("#2196F3", QSize(960, 300))
        recommendation_layout.addWidget(carousel)
        recommendation_layout.addSpacing(20)
        
        # 每日推荐歌曲
        daily_title = QLabel("每日推荐")
        daily_title.setStyleSheet("font-size: 20px; font-weight: bold; margin-bottom: 10px;")
        recommendation_layout.addWidget(daily_title)
        
        daily_grid = QGridLayout()
        daily_grid.setSpacing(15)
        
        for i, song in enumerate(mock_data["daily_recommendations"]):
            song_item = SongItem(song)
            daily_grid.addWidget(song_item, i // 2, i % 2)
        
        daily_frame = QFrame()
        daily_frame.setLayout(daily_grid)
        daily_frame.setStyleSheet("QFrame {border: 1px solid #eee; border-radius: 5px; padding: 10px;}")
        recommendation_layout.addWidget(daily_frame)
        recommendation_layout.addSpacing(20)
        
        # 推荐歌单
        playlist_title = QLabel("推荐歌单")
        playlist_title.setStyleSheet("font-size: 20px; font-weight: bold; margin-bottom: 10px;")
        recommendation_layout.addWidget(playlist_title)
        
        playlist_scroll = QScrollArea()
        playlist_scroll.setWidgetResizable(True)
        playlist_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        playlist_widget = QWidget()
        playlist_layout = QHBoxLayout(playlist_widget)
        playlist_layout.setSpacing(20)
        
        for playlist in mock_data["playlists"]:
            playlist_item = PlaylistItem(playlist)
            playlist_layout.addWidget(playlist_item)
        
        playlist_layout.addStretch()
        playlist_scroll.setWidget(playlist_widget)
        recommendation_layout.addWidget(playlist_scroll)
        
        self.content_area.addWidget(recommendation_widget)
    
    def create_top_lists_page(self):
        """创建排行榜页面"""
        top_lists_widget = QWidget()
        top_lists_layout = QVBoxLayout(top_lists_widget)
        top_lists_layout.setContentsMargins(20, 20, 20, 20)
        
        title = QLabel("排行榜")
        title.setStyleSheet("font-size: 20px; font-weight: bold; margin-bottom: 20px;")
        top_lists_layout.addWidget(title)
        
        for rank_list in mock_data["top_lists"]:
            # 排行榜标题栏
            list_header = QWidget()
            header_layout = QHBoxLayout(list_header)
            header_layout.setContentsMargins(0, 0, 0, 0)
            
            cover = ColorBlock(rank_list["cover"], QSize(100, 100))
            header_layout.addWidget(cover)
            
            info_layout = QVBoxLayout()
            list_title = QLabel(rank_list["title"])
            list_title.setStyleSheet("font-size: 16px; font-weight: bold;")
            info_layout.addWidget(list_title)
            
            list_desc = QLabel(rank_list["description"])
            list_desc.setStyleSheet("color: #888;")
            info_layout.addWidget(list_desc)
            
            header_layout.addLayout(info_layout, 1)
            
            play_all_btn = QPushButton("播放全部")
            play_all_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
            play_all_btn.setStyleSheet("""
                QPushButton {
                    border: 1px solid #C10D0C;
                    border-radius: 3px;
                    background-color: #C10D0C;
                    color: white;
                    padding: 5px 10px;
                }
                QPushButton:hover {background-color: #E3170D;}
            """)
            header_layout.addWidget(play_all_btn)
            
            top_lists_layout.addWidget(list_header)
            top_lists_layout.addSpacing(10)
            
            # 排行榜歌曲列表
            songs_frame = QFrame()
            songs_frame.setStyleSheet("QFrame {border: 1px solid #eee; border-radius: 5px;}")
            songs_layout = QVBoxLayout(songs_frame)
            songs_layout.setContentsMargins(0, 0, 0, 0)
            
            for i, song in enumerate(rank_list["tracks"]):
                song_item = SongItem(song, show_album=False)
                songs_layout.addWidget(song_item)
                if i < len(rank_list["tracks"]) - 1:
                    line = QFrame()
                    line.setFrameShape(QFrame.HLine)
                    line.setFrameShadow(QFrame.Sunken)
                    line.setStyleSheet("color: #eee;")
                    songs_layout.addWidget(line)
            
            top_lists_layout.addWidget(songs_frame)
            top_lists_layout.addSpacing(20)
        
        self.content_area.addWidget(top_lists_widget)
    
    def create_playlists_page(self):
        """创建歌单页面"""
        playlists_widget = QWidget()
        playlists_layout = QVBoxLayout(playlists_widget)
        playlists_layout.setContentsMargins(20, 20, 20, 20)
        
        title = QLabel("推荐歌单")
        title.setStyleSheet("font-size: 20px; font-weight: bold; margin-bottom: 20px;")
        playlists_layout.addWidget(title)
        
        # 分类筛选
        tags_layout = QHBoxLayout()
        tags = ["推荐", "华语", "流行", "摇滚", "民谣", "电子", "轻音乐", "爵士", "更多"]
        for tag in tags:
            tag_btn = QPushButton(tag)
            tag_btn.setStyleSheet("""
                QPushButton {
                    border: 1px solid #ccc;
                    border-radius: 15px;
                    padding: 5px 15px;
                    background-color: white;
                }
                QPushButton:hover {border-color: #C10D0C;}
            """)
            if tag == "推荐":
                tag_btn.setStyleSheet("""
                    QPushButton {
                        border: 1px solid #C10D0C;
                        border-radius: 15px;
                        padding: 5px 15px;
                        background-color: #C10D0C;
                        color: white;
                    }
                """)
            tags_layout.addWidget(tag_btn)
        
        tags_layout.addStretch()
        playlists_layout.addLayout(tags_layout)
        playlists_layout.addSpacing(20)
        
        # 歌单网格
        playlists_grid = QGridLayout()
        playlists_grid.setSpacing(20)
        
        for i, playlist in enumerate(mock_data["playlists"]):
            playlist_item = PlaylistItem(playlist)
            playlists_grid.addWidget(playlist_item, i // 5, i % 5)
        
        playlists_layout.addLayout(playlists_grid, 1)
        
        # 加载更多按钮
        load_more_btn = QPushButton("加载更多")
        load_more_btn.setFixedHeight(40)
        load_more_btn.setStyleSheet("""
            QPushButton {
                border: 1px solid #ccc;
                border-radius: 3px;
                background-color: white;
            }
            QPushButton:hover {border-color: #999;}
        """)
        playlists_layout.addWidget(load_more_btn)
        
        self.content_area.addWidget(playlists_widget)
    
    def create_artists_page(self):
        """创建歌手页面"""
        artists_widget = QWidget()
        artists_layout = QVBoxLayout(artists_widget)
        artists_layout.setContentsMargins(20, 20, 20, 20)
        
        title = QLabel("推荐歌手")
        title.setStyleSheet("font-size: 20px; font-weight: bold; margin-bottom: 20px;")
        artists_layout.addWidget(title)
        
        # 分类筛选
        category_layout = QHBoxLayout()
        categories = ["推荐", "华语", "欧美", "日韩", "组合", "乐队"]
        for category in categories:
            cat_btn = QPushButton(category)
            cat_btn.setStyleSheet("""
                QPushButton {
                    border: none;
                    padding: 5px 15px;
                    background-color: white;
                    font-size: 14px;
                }
                QPushButton:hover {color: #C10D0C;}
            """)
            if category == "推荐":
                cat_btn.setStyleSheet("""
                    QPushButton {
                        border: none;
                        padding: 5px 15px;
                        background-color: white;
                        font-size: 14px;
                        font-weight: bold;
                        color: #C10D0C;
                    }
                """)
            category_layout.addWidget(cat_btn)
        
        category_layout.addStretch()
        artists_layout.addLayout(category_layout)
        artists_layout.addSpacing(20)
        
        # 歌手网格
        artists_grid = QGridLayout()
        artists_grid.setSpacing(20)
        
        for i, artist in enumerate(mock_data["artists"]):
            artist_item = ArtistItem(artist)
            artists_grid.addWidget(artist_item, i // 5, i % 5)
        
        artists_layout.addLayout(artists_grid, 1)
        
        # 查看更多按钮
        more_btn = QPushButton("查看更多歌手")
        more_btn.setFixedHeight(40)
        more_btn.setStyleSheet("""
            QPushButton {
                border: 1px solid #ccc;
                border-radius: 3px;
                background-color: white;
            }
            QPushButton:hover {border-color: #999;}
        """)
        artists_layout.addWidget(more_btn)
        
        self.content_area.addWidget(artists_widget)
    
    def play_song(self, song_data):
        """播放歌曲"""
        self.current_song = song_data
        self.is_playing = True
        
        # 更新播放按钮图标
        self.play_pause_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))
        
        # 更新歌曲信息
        self.song_title_label.setText(song_data["title"])
        self.song_artist_label.setText(song_data["artist"])
        
        # 更新封面
        if hasattr(self, 'current_cover'):
            self.current_cover.setParent(None)
        self.current_cover = ColorBlock(song_data["cover"], QSize(60, 60))
        song_info_layout = self.song_info_widget.layout()
        song_info_layout.insertWidget(0, self.current_cover)
        
        # 更新时间标签
        self.current_time_label.setText("00:00")
        self.total_time_label.setText(song_data["duration"])
        
        # 模拟进度条更新
        self.progress_timer = QTimer()
        self.progress_timer.timeout.connect(self.update_progress)
        self.progress_timer.start(1000)  # 每秒更新一次
    
    def update_progress(self):
        """更新进度条"""
        if self.is_playing:
            current_value = self.progress_bar.value()
            if current_value < 100:
                self.progress_bar.setValue(current_value + 1)
                
                # 更新当前时间显示
                seconds = (current_value + 1) * int(self.current_song["duration"].split(':')[1]) // 100
                minutes = seconds // 60
                seconds = seconds % 60
                self.current_time_label.setText(f"{minutes:02d}:{seconds:02d}")
            else:
                self.progress_timer.stop()
    
    def toggle_playback(self):
        """切换播放/暂停状态"""
        if self.current_song:
            self.is_playing = not self.is_playing
            if self.is_playing:
                self.play_pause_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))
                self.progress_timer.start(1000)
            else:
                self.play_pause_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
                self.progress_timer.stop()
    
    def play_previous(self):
        """播放上一首"""
        print("播放上一首")
    
    def play_next(self):
        """播放下一首"""
        print("播放下一首")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    # 设置全局样式
    app.setStyleSheet("""
        QMainWindow, QWidget {
            font-family: "Microsoft YaHei", "SimHei", "Arial";
        }
    """)
    player = MusicPlayer()
    player.show()
    sys.exit(app.exec_())    