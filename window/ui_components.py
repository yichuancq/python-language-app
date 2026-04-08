import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QLabel, QPushButton, QListWidget, 
                            QListWidgetItem, QScrollArea, QSlider, QStyle,
                            QFrame, QGridLayout, QSplitter, QStackedWidget,
                            QLineEdit, QTabWidget, QMenu, QAction)
from PyQt5.QtCore import Qt, QSize, QUrl, QPoint, QTimer, pyqtSignal
from PyQt5.QtGui import QPalette, QColor, QPixmap, QIcon, QFont, QPainter, QBrush, QContextMenuEvent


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
        # self.like_btn.setIcon(self.style().standardIcon(QStyle.SP_HeartOutline))
        # 修改为
        try:
            # 尝试使用SP_HeartOutline（适用于较新版本的PyQt5）
            self.like_btn.setIcon(self.style().standardIcon(QStyle.SP_HeartOutline))
        except AttributeError:
            # 使用替代图标（适用于较旧版本的PyQt5）
            self.like_btn.setIcon(self.style().standardIcon(QStyle.SP_DialogYesButton))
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


class PlaylistPanel(QWidget):
    """播放列表面板"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background-color: white; border: 1px solid #e0e0e0;")
        self.setFixedWidth(300)
        self.initUI()
    
    def initUI(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 标题栏
        title_bar = QWidget()
        title_bar.setStyleSheet("background-color: #f5f5f5; padding: 10px;")
        title_layout = QHBoxLayout(title_bar)
        title_layout.setContentsMargins(10, 0, 10, 0)
        
        title_label = QLabel("播放列表")
        title_label.setStyleSheet("font-weight: bold;")
        title_layout.addWidget(title_label)
        
        clear_btn = QPushButton("清空")
        clear_btn.setStyleSheet("border: none; background-color: transparent; color: #888;")
        clear_btn.clicked.connect(lambda: print("清空播放列表"))
        title_layout.addWidget(clear_btn)
        
        close_btn = QPushButton("×")
        close_btn.setFixedSize(20, 20)
        close_btn.setStyleSheet("border: none; background-color: transparent;")
        close_btn.clicked.connect(self.hide)
        title_layout.addWidget(close_btn)
        
        layout.addWidget(title_bar)
        
        # 列表区域
        self.playlist_widget = QWidget()
        self.playlist_layout = QVBoxLayout(self.playlist_widget)
        self.playlist_layout.setContentsMargins(10, 10, 10, 10)
        
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(self.playlist_widget)
        
        layout.addWidget(scroll_area, 1)
        
        # 底部控制栏
        bottom_bar = QWidget()
        bottom_bar.setStyleSheet("background-color: #f5f5f5; padding: 10px;")
        bottom_layout = QHBoxLayout(bottom_bar)
        bottom_layout.setContentsMargins(10, 0, 10, 0)
        
        play_mode_btn = QPushButton("顺序播放")
        play_mode_btn.setStyleSheet("border: none; background-color: transparent; color: #888;")
        play_mode_btn.clicked.connect(lambda: print("切换播放模式"))
        bottom_layout.addWidget(play_mode_btn)
        
        bottom_layout.addStretch()
        
        self.show()
    
    def add_song(self, song_data):
        """添加歌曲到播放列表"""
        song_item = QWidget()
        song_item.setStyleSheet("border-bottom: 1px solid #eee; padding: 5px 0;")
        
        song_layout = QHBoxLayout(song_item)
        song_layout.setContentsMargins(0, 0, 0, 0)
        
        title_label = QLabel(song_data["title"])
        title_label.setFixedWidth(150)
        title_label.setStyleSheet("font-size: 14px;")
        song_layout.addWidget(title_label)
        
        artist_label = QLabel(song_data["artist"])
        artist_label.setFixedWidth(80)
        artist_label.setStyleSheet("color: #888; font-size: 12px;")
        song_layout.addWidget(artist_label)
        
        duration_label = QLabel(song_data["duration"])
        duration_label.setFixedWidth(40)
        duration_label.setStyleSheet("color: #888; font-size: 12px;")
        song_layout.addWidget(duration_label)
        
        self.playlist_layout.addWidget(song_item)    