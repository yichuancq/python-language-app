import sys
from PyQt5.QtWidgets import QApplication
from ui_components import ColorBlock, PlaylistItem, SongItem, ArtistItem, PlaylistPanel
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, 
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
        
        # 播放列表面板
        self.playlist_panel = PlaylistPanel()
        self.playlist_panel.hide()
        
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
        
        # 歌单标签页
        playlist_tab = QWidget()
        playlist_layout = QVBoxLayout(playlist_tab)
        playlist_layout.setContentsMargins(0, 0, 0, 0)
        
        # 添加歌单按钮
        add_playlist_btn = QPushButton("创建新歌单")
        add_playlist_btn.setFixedHeight(40)
        add_playlist_btn.setStyleSheet("""
            QPushButton {border: none; text-align: left; padding-left: 20px; background-color: #f5f5f5;}
            QPushButton:hover {background-color: #eee;}
        """)
        add_playlist_btn.clicked.connect(self.show_create_playlist_dialog)
        playlist_layout.addWidget(add_playlist_btn)
        
        # 分割线
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        playlist_layout.addWidget(line)
        
        # 歌单列表
        self.playlist_list = QListWidget()
        self.playlist_list.setStyleSheet("""
            QListWidget {border: none; background-color: #f5f5f5;}
            QListWidget::item {height: 40px; padding-left: 20px;}
            QListWidget::item:selected {background-color: #e0e0e0;}
        """)
        playlist_layout.addWidget(self.playlist_list)
        
        playlist_layout.addStretch()
        sidebar_tabs.addTab(playlist_tab, "歌单")
        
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
        
        # 歌曲封面
        self.song_cover = ColorBlock("#ccc", QSize(60, 60))
        song_info_layout.addWidget(self.song_cover)
        
        # 歌曲标题和艺术家
        self.song_title = QLabel("未播放")
        self.song_title.setStyleSheet("font-weight: 500;")
        self.song_artist = QLabel("")
        self.song_artist.setStyleSheet("color: #888; font-size: 12px;")
        
        song_text_layout = QVBoxLayout()
        song_text_layout.setContentsMargins(10, 0, 0, 0)
        song_text_layout.addWidget(self.song_title)
        song_text_layout.addWidget(self.song_artist)
        
        song_info_layout.addLayout(song_text_layout)
        song_info_layout.addStretch()
        
        playback_layout.addWidget(self.song_info_widget, 1)
        
        # 播放控制按钮
        control_widget = QWidget()
        control_layout = QVBoxLayout(control_widget)
        control_layout.setContentsMargins(0, 0, 0, 0)
        
        # 上一首、播放/暂停、下一首按钮
        btn_layout = QHBoxLayout()
        btn_layout.setAlignment(Qt.AlignCenter)
        
        self.prev_btn = QPushButton()
        self.prev_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaSkipBackward))
        self.prev_btn.setFixedSize(30, 30)
        self.prev_btn.setStyleSheet("""
            QPushButton {border: none; background-color: transparent;}
            QPushButton:hover {color: #C10D0C;}
        """)
        self.prev_btn.clicked.connect(self.play_previous)
        
        self.play_pause_btn = QPushButton()
        self.play_pause_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        self.play_pause_btn.setFixedSize(40, 40)
        self.play_pause_btn.setStyleSheet("""
            QPushButton {border: none; background-color: transparent;}
            QPushButton:hover {color: #C10D0C;}
        """)
        self.play_pause_btn.clicked.connect(self.toggle_playback)
        
        self.next_btn = QPushButton()
        self.next_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaSkipForward))
        self.next_btn.setFixedSize(30, 30)
        self.next_btn.setStyleSheet("""
            QPushButton {border: none; background-color: transparent;}
            QPushButton:hover {color: #C10D0C;}
        """)
        self.next_btn.clicked.connect(self.play_next)
        
        btn_layout.addWidget(self.prev_btn)
        btn_layout.addWidget(self.play_pause_btn)
        btn_layout.addWidget(self.next_btn)
        
        # 进度条
        progress_layout = QHBoxLayout()
        
        self.current_time = QLabel("00:00")
        self.current_time.setFixedWidth(40)
        
        self.progress_bar = QSlider(Qt.Horizontal)
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        self.progress_bar.setStyleSheet("""
            QSlider::groove:horizontal {
                border: 1px solid #bbb;
                background: white;
                height: 4px;
                border-radius: 2px;
            }
            QSlider::handle:horizontal {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #eee, stop:1 #ccc);
                border: 1px solid #777;
                width: 14px;
                margin: -5px 0;
                border-radius: 7px;
            }
        """)
        self.progress_bar.sliderMoved.connect(self.set_progress)
        
        self.total_time = QLabel("00:00")
        self.total_time.setFixedWidth(40)
        
        progress_layout.addWidget(self.current_time)
        progress_layout.addWidget(self.progress_bar)
        progress_layout.addWidget(self.total_time)
        
        control_layout.addLayout(btn_layout)
        control_layout.addLayout(progress_layout)
        
        playback_layout.addWidget(control_widget, 3)
        
        # 音量控制和播放列表按钮
        volume_widget = QWidget()
        volume_layout = QHBoxLayout(volume_widget)
        volume_layout.setContentsMargins(0, 0, 0, 0)
        
        self.volume_btn = QPushButton()
        self.volume_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaVolume))
        self.volume_btn.setFixedSize(30, 30)
        self.volume_btn.setStyleSheet("""
            QPushButton {border: none; background-color: transparent;}
            QPushButton:hover {color: #C10D0C;}
        """)
        
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setMinimum(0)
        self.volume_slider.setMaximum(100)
        self.volume_slider.setValue(70)
        self.volume_slider.setFixedWidth(100)
        self.volume_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                border: 1px solid #bbb;
                background: white;
                height: 4px;
                border-radius: 2px;
            }
            QSlider::handle:horizontal {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #eee, stop:1 #ccc);
                border: 1px solid #777;
                width: 14px;
                margin: -5px 0;
                border-radius: 7px;
            }
        """)
        
        self.playlist_btn = QPushButton()
        self.playlist_btn.setIcon(self.style().standardIcon(QStyle.SP_FileDialogDetailedView))
        self.playlist_btn.setFixedSize(30, 30)
        self.playlist_btn.setStyleSheet("""
            QPushButton {border: none; background-color: transparent;}
            QPushButton:hover {color: #C10D0C;}
        """)
        self.playlist_btn.clicked.connect(self.toggle_playlist_panel)
        
        volume_layout.addWidget(self.volume_btn)
        volume_layout.addWidget(self.volume_slider)
        volume_layout.addWidget(self.playlist_btn)
        
        playback_layout.addWidget(volume_widget, 1)
        
        parent_layout.addWidget(playback_bar)
    
    def load_data(self):
        """加载模拟数据到UI"""
        # 加载推荐歌单
        self.load_recommended_playlists()
        
        # 加载每日推荐歌曲
        self.load_daily_recommendations()
        
        # 加载排行榜
        self.load_top_lists()
        
        # 加载歌手
        self.load_artists()
        
        # 加载侧边栏歌单
        self.load_sidebar_playlists()
    
    def load_recommended_playlists(self):
        """加载推荐歌单"""
        recommended_widget = QWidget()
        recommended_layout = QVBoxLayout(recommended_widget)
        recommended_layout.setContentsMargins(20, 20, 20, 20)
        
        title_label = QLabel("推荐歌单")
        title_label.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 15px;")
        recommended_layout.addWidget(title_label)
        
        # 歌单网格
        grid_layout = QGridLayout()
        grid_layout.setSpacing(20)
        
        for i, playlist in enumerate(mock_data["playlists"]):
            row = i // 5
            col = i % 5
            
            playlist_item = PlaylistItem(playlist)
            grid_layout.addWidget(playlist_item, row, col)
        
        recommended_layout.addLayout(grid_layout)
        
        self.content_area.addWidget(recommended_widget)
        self.content_area.setCurrentWidget(recommended_widget)
    
    def load_daily_recommendations(self):
        """加载每日推荐歌曲"""
        daily_widget = QWidget()
        daily_layout = QVBoxLayout(daily_widget)
        daily_layout.setContentsMargins(20, 20, 20, 20)
        
        title_label = QLabel("每日推荐")
        title_label.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 15px;")
        daily_layout.addWidget(title_label)
        
        # 歌曲列表
        self.daily_song_list = QWidget()
        self.daily_song_layout = QVBoxLayout(self.daily_song_list)
        self.daily_song_layout.setContentsMargins(0, 0, 0, 0)
        
        for song in mock_data["daily_recommendations"]:
            song_item = SongItem(song)
            song_item.song_played.connect(self.play_song)
            self.daily_song_layout.addWidget(song_item)
        
        scroll_area = QScrollArea()
        scroll_area.setWidget(self.daily_song_list)
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        daily_layout.addWidget(scroll_area)
        
        self.content_area.addWidget(daily_widget)
    
    def load_top_lists(self):
        """加载排行榜"""
        top_lists_widget = QWidget()
        top_lists_layout = QVBoxLayout(top_lists_widget)
        top_lists_layout.setContentsMargins(20, 20, 20, 20)
        
        title_label = QLabel("排行榜")
        title_label.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 15px;")
        top_lists_layout.addWidget(title_label)
        
        # 排行榜网格
        grid_layout = QGridLayout()
        grid_layout.setSpacing(20)
        
        for i, top_list in enumerate(mock_data["top_lists"]):
            row = i // 3
            col = i % 3
            
            list_widget = QWidget()
            list_layout = QVBoxLayout(list_widget)
            list_layout.setContentsMargins(0, 0, 0, 0)
            
            # 排行榜封面
            cover = ColorBlock(top_list["cover"], QSize(120, 120))
            list_layout.addWidget(cover, alignment=Qt.AlignCenter)
            
            # 排行榜标题
            title = QLabel(top_list["title"])
            title.setAlignment(Qt.AlignCenter)
            title.setStyleSheet("font-weight: bold; margin-top: 10px;")
            list_layout.addWidget(title)
            
            # 排行榜描述
            desc = QLabel(top_list["description"])
            desc.setAlignment(Qt.AlignCenter)
            desc.setStyleSheet("color: #888; font-size: 12px;")
            list_layout.addWidget(desc)
            
            # 排行榜歌曲
            songs_widget = QWidget()
            songs_layout = QVBoxLayout(songs_widget)
            songs_layout.setContentsMargins(0, 10, 0, 0)
            
            for j, song in enumerate(top_list["tracks"]):
                if j < 3:  # 只显示前3首
                    song_item = SongItem(song, show_album=False)
                    song_item.song_played.connect(self.play_song)
                    songs_layout.addWidget(song_item)
            
            list_layout.addWidget(songs_widget)
            
            grid_layout.addWidget(list_widget, row, col)
        
        top_lists_layout.addLayout(grid_layout)
        
        self.content_area.addWidget(top_lists_widget)
    
    def load_artists(self):
        """加载歌手"""
        artists_widget = QWidget()
        artists_layout = QVBoxLayout(artists_widget)
        artists_layout.setContentsMargins(20, 20, 20, 20)
        
        title_label = QLabel("推荐歌手")
        title_label.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 15px;")
        artists_layout.addWidget(title_label)
        
        # 歌手网格
        grid_layout = QGridLayout()
        grid_layout.setSpacing(20)
        
        for i, artist in enumerate(mock_data["artists"]):
            row = i // 5
            col = i % 5
            
            artist_item = ArtistItem(artist)
            grid_layout.addWidget(artist_item, row, col)
        
        artists_layout.addLayout(grid_layout)
        
        self.content_area.addWidget(artists_widget)
    
    def load_sidebar_playlists(self):
        """加载侧边栏歌单"""
        for playlist in mock_data["playlists"]:
            item = QListWidgetItem(playlist["title"])
            self.playlist_list.addItem(item)
    
    def play_song(self, song_data):
        """播放歌曲"""
        # 更新当前播放歌曲信息
        self.current_song = song_data
        
        # 更新播放控制栏信息
        self.song_title.setText(song_data["title"])
        self.song_artist.setText(song_data["artist"])
        
        # 更新进度条和时间
        self.current_time.setText("00:00")
        self.total_time.setText(song_data["duration"])
        self.progress_bar.setValue(0)
        
        # 更新播放状态
        self.is_playing = True
        self.play_pause_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))
        
        # 如果有当前播放的歌曲项，更新其状态
        if self.current_song_item:
            self.current_song_item.is_playing = False
            self.current_song_item.update_state()
        
        # 找到当前播放的歌曲项并更新其状态
        # 这部分需要根据实际情况修改，因为不清楚具体的UI结构
        # 这里假设歌曲项都在daily_song_layout中
        for i in range(self.daily_song_layout.count()):
            item = self.daily_song_layout.itemAt(i).widget()
            if isinstance(item, SongItem) and item.data["id"] == song_data["id"]:
                self.current_song_item = item
                self.current_song_item.is_playing = True
                self.current_song_item.update_state()
                break
        
        # 模拟进度更新
        self.progress_timer = QTimer()
        self.progress_timer.timeout.connect(self.update_progress)
        self.progress_timer.start(1000)  # 每秒更新一次
    
    def update_progress(self):
        """更新播放进度"""
        if not self.is_playing:
            return
        
        # 从当前时间解析秒数
        current_time = self.current_time.text()
        minutes, seconds = map(int, current_time.split(':'))
        total_seconds = minutes * 60 + seconds
        
        # 增加一秒
        total_seconds += 1
        
        # 检查是否达到总时长
        total_time = self.total_time.text()
        total_minutes, total_seconds_max = map(int, total_time.split(':'))
        total_seconds_max = total_minutes * 60 + total_seconds_max
        
        if total_seconds >= total_seconds_max:
            self.current_time.setText(total_time)
            self.progress_bar.setValue(100)
            self.progress_timer.stop()
            self.play_next()  # 播放下一首
            return
        
        # 更新当前时间显示
        new_minutes = total_seconds // 60
        new_seconds = total_seconds % 60
        self.current_time.setText(f"{new_minutes:02d}:{new_seconds:02d}")
        
        # 更新进度条
        progress = int((total_seconds / total_seconds_max) * 100)
        self.progress_bar.setValue(progress)
    
    def toggle_playback(self):
        """切换播放/暂停状态"""
        if self.current_song is None:
            # 如果没有当前歌曲，播放第一首每日推荐
            if mock_data["daily_recommendations"]:
                self.play_song(mock_data["daily_recommendations"][0])
            return
        
        self.is_playing = not self.is_playing
        
        if self.is_playing:
            self.play_pause_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))
            self.progress_timer.start(1000)
        else:
            self.play_pause_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
            self.progress_timer.stop()
    
    def play_previous(self):
        """播放上一首"""
        if not self.current_song:
            return
        
        # 找到当前歌曲在每日推荐中的索引
        index = -1
        for i, song in enumerate(mock_data["daily_recommendations"]):
            if song["id"] == self.current_song["id"]:
                index = i
                break
        
        # 计算上一首的索引
        if index > 0:
            prev_index = index - 1
            self.play_song(mock_data["daily_recommendations"][prev_index])
    
    def play_next(self):
        """播放下一首"""
        if not self.current_song:
            return
        
        # 找到当前歌曲在每日推荐中的索引
        index = -1
        for i, song in enumerate(mock_data["daily_recommendations"]):
            if song["id"] == self.current_song["id"]:
                index = i
                break
        
        # 计算下一首的索引
        if index < len(mock_data["daily_recommendations"]) - 1:
            next_index = index + 1
            self.play_song(mock_data["daily_recommendations"][next_index])
    
    def set_progress(self, value):
        """设置播放进度"""
        if not self.current_song:
            return
        
        # 获取总时长
        total_time = self.total_time.text()
        total_minutes, total_seconds = map(int, total_time.split(':'))
        total_seconds_max = total_minutes * 60 + total_seconds
        
        # 计算新的当前时间
        new_seconds = int((value / 100) * total_seconds_max)
        new_minutes = new_seconds // 60
        new_seconds %= 60
        
        # 更新当前时间显示
        self.current_time.setText(f"{new_minutes:02d}:{new_seconds:02d}")
    
    def show_create_playlist_dialog(self):
        """显示创建新歌单对话框"""
        print("显示创建新歌单对话框")
    
    def toggle_playlist_panel(self):
        """切换播放列表面板显示/隐藏"""
        if self.playlist_panel.isVisible():
            self.playlist_panel.hide()
        else:
            self.playlist_panel.show()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    player = MusicPlayer()
    player.show()
    sys.exit(app.exec_())    
