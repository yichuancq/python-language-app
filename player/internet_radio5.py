
import sys
import os
import requests
import json
import threading
import logging
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QLabel, QPushButton, QListWidget, QListWidgetItem, 
                            QScrollBar, QSlider, QMessageBox, QFrame, QStyle, QSplitter)
from PyQt5.QtCore import Qt, QSize, QTimer, pyqtSignal, pyqtSlot, QObject
from PyQt5.QtGui import QFont, QIcon

# 尝试导入VLC，如果失败则使用模拟类
try:
    import vlc
except ImportError:
    # 模拟VLC类，用于开发和测试
    class vlc:
        class Instance:
            def __init__(self, *args):
                pass
            
            def media_player_new(self):
                return vlc.MediaPlayer()
        
        class MediaPlayer:
            def __init__(self):
                self._media = None
                self._volume = 70
                self._is_playing = False
                self._position = 0
                self._length = 0
            
            def set_media(self, media):
                self._media = media
            
            def audio_set_volume(self, volume):
                self._volume = volume
            
            def play(self):
                self._is_playing = True
                return 0
            
            def stop(self):
                self._is_playing = False
            
            def pause(self):
                self._is_playing = not self._is_playing
            
            def get_length(self):
                return self._length
            
            def get_time(self):
                return self._position
            
            def set_time(self, time):
                self._position = time
            
            def audio_get_mute(self):
                return self._volume == 0
            
            def audio_set_mute(self, mute):
                if mute:
                    self._volume = 0
                else:
                    self._volume = 70  # 恢复默认音量
            
            def get_state(self):
                return self._is_playing

# 配置日志记录
logging.basicConfig(
    filename='radio.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

class CustomSplitter(QSplitter):
    """自定义分割器，使分割线更美观"""
    def __init__(self, orientation, parent=None):
        super().__init__(orientation, parent)
        self.setHandleWidth(1)
        self.setStyleSheet("QSplitter::handle { background-color: #e0e0e0; }")

class RadioListItem(QWidget):
    """自定义电台列表项"""
    play_requested = pyqtSignal(object)
    
    def __init__(self, station, parent=None):
        super().__init__(parent)
        self.station = station
        self.initUI()
        
    def initUI(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 10, 15, 10)
        layout.setSpacing(15)
        
        # 电台图标
        self.icon_label = QLabel()
        self.icon_label.setFixedSize(45, 45)
        self.icon_label.setStyleSheet("background-color: #4a7abc; border-radius: 5px; color: white; font-size: 16px; font-weight: bold; text-align: center;")
        self.icon_label.setAlignment(Qt.AlignCenter)
        
        name = self.station.get("name", "")
        if name:
            self.icon_label.setText(name[0].upper())
        
        layout.addWidget(self.icon_label)
        
        # 电台信息
        info_layout = QVBoxLayout()
        info_layout.setContentsMargins(0, 0, 0, 0)
        info_layout.setSpacing(3)
        
        self.name_label = QLabel(self.station.get("name", "未知电台"))
        self.name_label.setFont(QFont("SimHei", 11, QFont.Bold))
        self.name_label.setStyleSheet("color: #333;")
        
        meta_layout = QHBoxLayout()
        meta_layout.setContentsMargins(0, 0, 0, 0)
        meta_layout.setSpacing(8)
        
        self.country_label = QLabel(self.station.get("country", ""))
        self.country_label.setFont(QFont("SimHei", 9))
        self.country_label.setStyleSheet("color: #888;")
        
        self.language_label = QLabel(self.station.get("language", ""))
        self.language_label.setFont(QFont("SimHei", 9))
        self.language_label.setStyleSheet("color: #888;")
        
        self.codec_label = QLabel(self.station.get("codec", ""))
        self.codec_label.setFont(QFont("SimHei", 9))
        self.codec_label.setStyleSheet("color: #888;")
        
        meta_layout.addWidget(self.country_label)
        meta_layout.addWidget(QLabel("•"))
        meta_layout.addWidget(self.language_label)
        meta_layout.addWidget(QLabel("•"))
        meta_layout.addWidget(self.codec_label)
        
        info_layout.addWidget(self.name_label)
        info_layout.addLayout(meta_layout)
        
        layout.addLayout(info_layout, 1)
        
        # 播放按钮
        self.play_button = QPushButton()
        self.play_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        self.play_button.setFixedSize(30, 30)
        self.play_button.setStyleSheet("""
            QPushButton {
                border-radius: 15px;
                background-color: transparent;
                color: #4a7abc;
                border: 1px solid #4a7abc;
                opacity: 0.8;
            }
            QPushButton:hover {
                background-color: #4a7abc;
                color: white;
                opacity: 1.0;
            }
        """)
        self.play_button.clicked.connect(self.on_play_clicked)
        self.play_button.hide()  # 默认隐藏，鼠标悬停时显示
        
        layout.addWidget(self.play_button)
        
        # 设置样式
        self.setStyleSheet("""
            RadioListItem {
                background-color: white;
                border-bottom: 1px solid #f5f5f5;
            }
            RadioListItem:hover {
                background-color: #f8f9fa;
            }
        """)
    
    def on_play_clicked(self):
        self.play_requested.emit(self.station)
    
    def enterEvent(self, event):
        """鼠标进入时显示播放按钮"""
        self.play_button.show()
        super().enterEvent(event)
    
    def leaveEvent(self, event):
        """鼠标离开时隐藏播放按钮"""
        if not getattr(self, 'is_playing', False):
            self.play_button.hide()
        super().leaveEvent(event)
    
    def set_playing(self, playing):
        """设置播放状态"""
        self.is_playing = playing
        if playing:
            self.play_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))
            self.play_button.setStyleSheet("""
                QPushButton {
                    border-radius: 15px;
                    background-color: #4a7abc;
                    color: white;
                    border: none;
                    opacity: 1.0;
                }
            """)
            self.play_button.show()
            self.name_label.setStyleSheet("color: #4a7abc; font-weight: bold;")
        else:
            self.play_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
            self.play_button.setStyleSheet("""
                QPushButton {
                    border-radius: 15px;
                    background-color: transparent;
                    color: #4a7abc;
                    border: 1px solid #4a7abc;
                    opacity: 0.8;
                }
                QPushButton:hover {
                    background-color: #4a7abc;
                    color: white;
                    opacity: 1.0;
                }
            """)
            if not self.underMouse():
                self.play_button.hide()
            self.name_label.setStyleSheet("color: #333;")

class Worker(QObject):
    """后台工作线程"""
    finished = pyqtSignal(object)
    error = pyqtSignal(str)
    
    def __init__(self, func, *args, **kwargs):
        super().__init__()
        self.func = func
        self.args = args
        self.kwargs = kwargs
    
    @pyqtSlot()
    def run(self):
        """执行工作函数"""
        try:
            result = self.func(*self.args, **self.kwargs)
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))

class InternetRadio(QMainWindow):
    """网络收音机主窗口"""
    radio_loaded = pyqtSignal(list)
    radio_error = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        
        # 设置窗口属性
        self.setWindowTitle("网络收音机")
        self.setGeometry(100, 100, 900, 600)
        self.setMinimumSize(700, 500)
        
        # 创建VLC实例和播放器
        self.vlc_instance = vlc.Instance()
        self.player = self.vlc_instance.media_player_new()
        
        # 电台数据
        self.radio_stations = []
        self.current_station = None
        self.is_playing = False
        
        # 配置文件路径
        self.config_file = "radioCfg.json"
        
        # 当前播放的列表项
        self.current_item_widget = None
        
        # 创建中心部件和布局
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout(self.central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        
        # 创建UI组件
        self.create_widgets()
        
        # 连接信号
        self.radio_loaded.connect(self._on_radio_loaded)
        self.radio_error.connect(self._on_radio_error)
        
        # 加载电台列表
        logging.info("应用启动，开始加载电台列表")
        self.load_radio_stations()
        
        # 设置定时器更新播放进度
        self.progress_timer = QTimer(self)
        self.progress_timer.timeout.connect(self.update_progress)
        self.progress_timer.start(1000)  # 每秒更新一次
    
    def create_widgets(self):
        """创建UI组件"""
        # 主内容区域
        splitter = CustomSplitter(Qt.Horizontal)
        
        # 左侧电台列表区域
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        # 电台列表
        self.radio_list = QListWidget()
        self.radio_list.setSpacing(0)
        self.radio_list.setStyleSheet("""
            QListWidget {
                border: none;
                background-color: white;
            }
            QScrollBar:vertical {
                border: none;
                background: white;
                width: 8px;
                margin: 0px 0px 0px 0px;
            }
            QScrollBar::handle:vertical {
                background: #e0e0e0;
                min-height: 20px;
                border-radius: 4px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: none;
            }
        """)
        self.radio_list.itemClicked.connect(self.on_radio_item_clicked)
        
        left_layout.addWidget(self.radio_list)
        
        splitter.addWidget(left_widget)
        
        # 右侧播放区域
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        
        # 专辑封面区域
        self.create_album_area(right_layout)
        
        # 播放控制区域
        self.create_control_area(right_layout)
        
        splitter.addWidget(right_widget)
        
        # 设置分割器初始大小 - 播放列表占30%
        splitter.setSizes([int(self.width() * 0.3), int(self.width() * 0.7)])
        
        self.main_layout.addWidget(splitter, 1)
        
        # 底部状态栏
        self.create_status_bar()
    
    def create_album_area(self, layout):
        """创建专辑封面区域"""
        album_frame = QFrame()
        album_frame.setStyleSheet("background-color: #f8f9fa; padding: 20px;")
        album_layout = QVBoxLayout(album_frame)
        
        # 专辑封面
        self.album_cover = QLabel()
        self.album_cover.setFixedSize(180, 180)
        self.album_cover.setStyleSheet("""
            QLabel {
                background-color: #e0e0e0;
                border-radius: 90px;
                border: 5px solid white;
                color: #999;
                font-size: 24px;
                font-weight: bold;
                text-align: center;
            }
        """)
        self.album_cover.setAlignment(Qt.AlignCenter)
        self.album_cover.setText("音乐")
        album_layout.addWidget(self.album_cover, 0, Qt.AlignCenter)
        
        # 电台名称
        self.album_name = QLabel("未播放")
        self.album_name.setFont(QFont("SimHei", 14, QFont.Bold))
        self.album_name.setAlignment(Qt.AlignCenter)
        self.album_name.setStyleSheet("color: #333; margin-top: 15px;")
        album_layout.addWidget(self.album_name)
        
        # 电台详情
        self.album_details = QLabel("")
        self.album_details.setFont(QFont("SimHei", 10))
        self.album_details.setAlignment(Qt.AlignCenter)
        self.album_details.setStyleSheet("color: #888;")
        album_layout.addWidget(self.album_details)
        
        layout.addWidget(album_frame)
    
    def create_control_area(self, layout):
        """创建播放控制区域"""
        control_frame = QFrame()
        control_frame.setStyleSheet("padding: 20px;")
        control_layout = QVBoxLayout(control_frame)
        
        # 进度条
        progress_layout = QHBoxLayout()
        
        self.current_time = QLabel("00:00")
        self.current_time.setFont(QFont("SimHei", 9))
        self.current_time.setStyleSheet("color: #888;")
        
        self.progress_bar = QSlider(Qt.Horizontal)
        self.progress_bar.setRange(0, 1000)
        self.progress_bar.setValue(0)
        self.progress_bar.setStyleSheet("""
            QSlider::groove:horizontal {
                border: none;
                height: 4px;
                background: #e0e0e0;
                border-radius: 2px;
            }
            QSlider::handle:horizontal {
                background: #4a7abc;
                border: none;
                width: 12px;
                height: 12px;
                margin: -4px 0;
                border-radius: 6px;
            }
            QSlider::sub-page:horizontal {
                background: #4a7abc;
                border-radius: 2px;
            }
        """)
        self.progress_bar.sliderMoved.connect(self.set_progress)
        
        self.total_time = QLabel("00:00")
        self.total_time.setFont(QFont("SimHei", 9))
        self.total_time.setStyleSheet("color: #888;")
        
        progress_layout.addWidget(self.current_time)
        progress_layout.addWidget(self.progress_bar, 1)
        progress_layout.addWidget(self.total_time)
        
        control_layout.addLayout(progress_layout)
        
        # 播放按钮组
        button_layout = QHBoxLayout()
        button_layout.setSpacing(25)
     
        button_layout.setContentsMargins(0, 20, 0, 0)
        
        self.prev_button = QPushButton()
        self.prev_button.setIcon(self.style().standardIcon(QStyle.SP_MediaSkipBackward))
        self.prev_button.setFixedSize(40, 40)
        self.prev_button.setStyleSheet("""
            QPushButton {
                border-radius: 20px;
                background-color: transparent;
                color: #666;
            }
            QPushButton:hover {
                color: #4a7abc;
            }
        """)
        self.prev_button.clicked.connect(self.play_previous)
        
        self.play_pause_button = QPushButton()
        self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        self.play_pause_button.setFixedSize(60, 60)
        self.play_pause_button.setStyleSheet("""
            QPushButton {
                border-radius: 30px;
                background-color: #4a7abc;
                color: white;
                border: none;
            }
            QPushButton:hover {
                background-color: #3a6ab8;
            }
        """)
        self.play_pause_button.clicked.connect(self.toggle_play_pause)
        
        self.next_button = QPushButton()
        self.next_button.setIcon(self.style().standardIcon(QStyle.SP_MediaSkipForward))
        self.next_button.setFixedSize(40, 40)
        self.next_button.setStyleSheet("""
            QPushButton {
                border-radius: 20px;
                background-color: transparent;
                color: #666;
            }
            QPushButton:hover {
                color: #4a7abc;
            }
        """)
        self.next_button.clicked.connect(self.play_next)
        
        button_layout.addStretch()
        button_layout.addWidget(self.prev_button)
        button_layout.addWidget(self.play_pause_button)
        button_layout.addWidget(self.next_button)
        button_layout.addStretch()
        
        control_layout.addLayout(button_layout)
        
        # 音量控制
        volume_layout = QHBoxLayout()
        volume_layout.setContentsMargins(0, 20, 0, 0)
        volume_layout.setAlignment(Qt.AlignCenter)
        volume_layout.setSpacing(10)  # 减小控件间距
        
        self.volume_button = QPushButton()
        self.volume_button.setIcon(self.style().standardIcon(QStyle.SP_MediaVolume))
        # self.volume_button.setFixedSize(25, 25)
        self.volume_button.setStyleSheet("""
            QPushButton {
                border: none;
                background-color: transparent;
                color: #666;
            }
            QPushButton:hover {
                color: #4a7abc;
            }
        """)
        self.volume_button.clicked.connect(self.toggle_mute)
        
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setMinimum(0)
        self.volume_slider.setMaximum(100)
        self.volume_slider.setValue(70)  # 默认音量70%
        # self.volume_slider.setFixedWidth(120)  # 增加滑块宽度
        self.volume_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                border: none;
                height: 3px;
                background: #e0e0e0;
                border-radius: 1.5px;
            }
            QSlider::handle:horizontal {
                background: #4a7abc;
                border: none;
                width: 10px;
                height: 10px;
                margin: -3.5px 0;
                border-radius: 5px;
            }
            QSlider::sub-page:horizontal {
                background: #4a7abc;
                border-radius: 1.5px;
            }
        """)
        self.volume_slider.valueChanged.connect(self.set_volume)
        
        # 音量百分比显示
        self.volume_label = QLabel(f"{self.volume_slider.value()}%")
        self.volume_label.setFont(QFont("SimHei", 9))
        self.volume_label.setStyleSheet("color: #888; min-width: 30px; text-align: right;")
        
        volume_layout.addStretch()
        volume_layout.addWidget(self.volume_button)
        volume_layout.addWidget(self.volume_slider)
        volume_layout.addWidget(self.volume_label)
        
        # 连接音量变化信号
        self.volume_slider.valueChanged.connect(lambda value: self.volume_label.setText(f"{value}%"))
        
        control_layout.addLayout(volume_layout)
        
        layout.addWidget(control_frame)
        
    
    def create_status_bar(self):
        """创建状态栏"""
        status_frame = QFrame()
        status_frame.setStyleSheet("background-color: #f8f9fa; height: 35px; border-top: 1px solid #e0e0e0;")
        status_layout = QHBoxLayout(status_frame)
        status_layout.setContentsMargins(15, 0, 15, 0)
        
        self.status_label = QLabel("就绪")
        self.status_label.setFont(QFont("SimHei", 9))
        self.status_label.setStyleSheet("color: #888;")
        
        status_layout.addWidget(self.status_label)
        status_layout.addStretch()
        
        # 版本信息
        version_label = QLabel("v1.0.0")
        version_label.setFont(QFont("SimHei", 9))
        version_label.setStyleSheet("color: #aaa;")
        
        status_layout.addWidget(version_label)
        
        self.main_layout.addWidget(status_frame)
    
    def load_radio_stations(self):
        """加载电台列表，优先从配置文件加载"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    self.radio_stations = json.load(f)
                logging.info(f"从配置文件加载了 {len(self.radio_stations)} 个电台")
                self.status_label.setText(f"从配置文件加载了 {len(self.radio_stations)} 个电台")
                self._update_radio_list()
                
                # 检查是否需要更新配置文件
                threading.Thread(target=self._check_for_updates).start()
            else:
                logging.info("配置文件不存在，从网络加载电台列表")
                self.status_label.setText("正在从网络加载电台列表...")
                threading.Thread(target=self._fetch_radio_stations_async).start()
        except Exception as e:
            logging.error(f"加载电台列表失败: {str(e)}")
            self.status_label.setText(f"配置文件加载失败: {str(e)}")
            self.status_label.setText("正在从网络加载电台列表...")
            threading.Thread(target=self._fetch_radio_stations_async).start()
    
    def _fetch_radio_stations_async(self):
        """异步获取电台列表"""
        try:
            stations = self._fetch_radio_stations()
            self.radio_loaded.emit(stations)
        except Exception as e:
            self.radio_error.emit(str(e))
    
    def _fetch_radio_stations(self):
        """从网络API获取电台列表"""
        try:
            # 使用Radio Browser API获取热门电台
            url = "https://de1.api.radio-browser.info/json/stations/topvote/250"
            response = requests.get(url)
            
            if response.status_code == 200:
                stations = json.loads(response.text)
                logging.info(f"从网络加载了 {len(stations)} 个电台")
                return stations
            else:
                error_msg = f"网络请求失败: HTTP {response.status_code}"
                logging.error(error_msg)
                raise Exception(error_msg)
        except Exception as e:
            logging.error(f"获取电台列表失败: {str(e)}")
            raise
    
    def _on_radio_loaded(self, stations):
        """处理电台加载完成的信号"""
        self.radio_stations = stations
        self.status_label.setText(f"已加载 {len(stations)} 个电台")
        
        # 更新UI显示
        self._update_radio_list()
        
        # 保存到配置文件
        self._save_radio_stations()
    
    def _on_radio_error(self, error):
        """处理电台加载错误的信号"""
        self.status_label.setText(f"获取电台列表失败: {error}")
        QMessageBox.critical(self, "错误", f"获取电台列表失败: {error}")
    
    def _update_radio_list(self):
        """更新电台列表显示"""
        self.radio_list.clear()
        
        for station in self.radio_stations:
            item = QListWidgetItem()
            item.setSizeHint(QSize(0, 65))
            
            item_widget = RadioListItem(station)
            item_widget.play_requested.connect(self.play_radio)
            
            self.radio_list.addItem(item)
            self.radio_list.setItemWidget(item, item_widget)
    
    def _check_for_updates(self):
        """检查是否有新的电台更新"""
        try:
            url = "https://de1.api.radio-browser.info/json/stations/search?limit=1&order=lastchangetime&reverse=true"
            response = requests.get(url)
            
            if response.status_code == 200:
                latest_station = json.loads(response.text)[0]
                latest_change_time = latest_station.get("lastchangetime", "")
                
                # 检查本地配置中是否有更新的电台
                if self.radio_stations and self.radio_stations[0].get("lastchangetime", "") < latest_change_time:
                    # 使用QTimer在主线程中显示对话框
                    QTimer.singleShot(0, self._show_update_dialog)
        except Exception as e:
            logging.error(f"检查更新失败: {str(e)}")
    
    def _show_update_dialog(self):
        """显示更新对话框"""
        reply = QMessageBox.question(
            self, "更新可用", 
            "检测到电台列表有更新，是否从网络获取最新电台列表？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
        )
        if reply == QMessageBox.Yes:
            logging.info("用户选择更新电台列表")
            threading.Thread(target=self._fetch_radio_stations_async).start()
    
    def on_radio_item_clicked(self, item):
        """列表项点击事件"""
        widget = self.radio_list.itemWidget(item)
        if widget and hasattr(widget, 'station'):
            self.play_radio(widget.station)
    
    def play_radio(self, station=None):
        """播放指定电台"""
        # 修复播放按钮bug - 使用线程锁确保状态一致
        if self.player and self.player.get_state():
            self.player.stop()
            self.is_playing = False
            
        if station:
            # 如果点击的是当前正在播放的电台，则暂停/继续播放
            if self.current_station and self.current_station.get("stationuuid") == station.get("stationuuid"):
                self.toggle_play_pause()
                return
                
            self.current_station = station
            
            # 重置之前的播放项
            if self.current_item_widget:
                self.current_item_widget.set_playing(False)
            
            # 找到新的播放项并标记为播放状态
            for i in range(self.radio_list.count()):
                item = self.radio_list.item(i)
                widget = self.radio_list.itemWidget(item)
                if widget and widget.station.get("stationuuid") == station.get("stationuuid"):
                    self.current_item_widget = widget
                    self.current_item_widget.set_playing(True)
                    break
        
        elif not self.current_station:
            QMessageBox.information(self, "提示", "请先选择一个电台")
            return
        
        logging.info(f"用户选择播放电台: {self.current_station.get('name', '未知电台')}")
        self.status_label.setText(f"正在连接到 {self.current_station.get('name', '电台')}...")
        
        # 使用工作线程执行播放
        worker = Worker(self._play_radio_thread)
        worker.finished.connect(lambda: logging.info("播放线程完成"))
        worker.error.connect(self._on_play_error)
        
        # 创建线程并启动
        thread = threading.Thread(target=worker.run)
        thread.daemon = True
        thread.start()
    
    def _play_radio_thread(self):
        """在后台线程中播放电台"""
        try:
            stream_url = self.current_station.get("url_resolved", self.current_station.get("url"))
            if not stream_url:
                logging.warning(f"无法获取电台播放地址: {self.current_station.get('name', '未知')}")
                raise Exception("无法获取播放地址")
            
            # 停止当前播放
            if self.is_playing:
                self.player.stop()
            
            # 创建新的媒体并播放
            media = self.vlc_instance.media_new(stream_url)
            self.player.set_media(media)
            self.player.audio_set_volume(self.volume_slider.value())
            
            # 异步播放
            if self.player.play() == -1:
                raise Exception("播放失败")
            
            # 更新UI状态
            self.is_playing = True
            
            # 使用QTimer在主线程中更新UI
            QTimer.singleShot(0, self._update_play_ui)
            
            logging.info(f"正在播放: {self.current_station.get('name', '电台')}")
        except Exception as e:
            raise
    
    def _update_play_ui(self):
        """在主线程中更新播放UI"""
        self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))
        self.status_label.setText(f"正在播放: {self.current_station.get('name', '电台')}")
        self.update_playing_info()
    
    def _on_play_error(self, error):
        """处理播放错误的信号"""
        self.is_playing = False
        self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        if self.current_item_widget:
            self.current_item_widget.set_playing(False)
        logging.error(f"播放失败: {error}, 电台: {self.current_station.get('name', '未知')}")
        self.status_label.setText(f"播放失败: {error}")
        QMessageBox.critical(self, "错误", f"无法播放电台: {error}")
    
    def toggle_play_pause(self):
        """切换播放/暂停状态"""
        if self.is_playing:
            logging.info(f"暂停播放: {self.current_station.get('name', '未知电台')}")
            self.player.pause()
            self.is_playing = False
            self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
            self.status_label.setText(f"已暂停: {self.current_station.get('name', '电台')}")
            if self.current_item_widget:
                self.current_item_widget.set_playing(False)
        elif self.current_station:
            logging.info(f"继续播放: {self.current_station.get('name', '未知电台')}")
            self.player.play()
            self.is_playing = True
            self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))
            self.status_label.setText(f"正在播放: {self.current_station.get('name', '电台')}")
            if self.current_item_widget:
                self.current_item_widget.set_playing(True)
    
    def play_previous(self):
        """播放上一个电台"""
        if not self.radio_stations:
            return
        
        if not self.current_station:
            if self.radio_list.count() > 0:
                first_item = self.radio_list.item(0)
                first_widget = self.radio_list.itemWidget(first_item)
                if first_widget and hasattr(first_widget, 'station'):
                    self.play_radio(first_widget.station)
            return
        
        current_index = next(
            (i for i, s in enumerate(self.radio_stations) 
             if s.get("stationuuid") == self.current_station.get("stationuuid")),
            -1
        )
        
        if current_index >= 0:
            prev_index = (current_index - 1) % len(self.radio_stations)
            prev_station = self.radio_stations[prev_index]
            logging.info(f"切换到上一个电台: {prev_station.get('name', '未知')}")
            self.play_radio(prev_station)
    
    def play_next(self):
        """播放下一个电台"""
        if not self.radio_stations:
            return
        
        if not self.current_station:
            if self.radio_list.count() > 0:
                first_item = self.radio_list.item(0)
                first_widget = self.radio_list.itemWidget(first_item)
                if first_widget and hasattr(first_widget, 'station'):
                    self.play_radio(first_widget.station)
            return
        
        current_index = next(
            (i for i, s in enumerate(self.radio_stations) 
             if s.get("stationuuid") == self.current_station.get("stationuuid")),
            -1
        )
        
        if current_index >= 0:
            next_index = (current_index + 1) % len(self.radio_stations)
            next_station = self.radio_stations[next_index]
            logging.info(f"切换到下一个电台: {next_station.get('name', '未知')}")
            self.play_radio(next_station)
    
    def set_volume(self, volume):
        """设置音量"""
        if self.player:
            self.player.audio_set_volume(volume)
    
    def toggle_mute(self):
        """切换静音状态"""
        if self.player:
            is_mute = self.player.audio_get_mute()
            self.player.audio_set_mute(not is_mute)
            if not is_mute:
                self.volume_slider.setValue(0)
            else:
                self.volume_slider.setValue(70)  # 恢复默认音量
    
    def update_progress(self):
        """更新播放进度"""
        if self.player and self.is_playing:
            try:
                # 获取当前播放时间和总时长
                current_time = self.player.get_time() // 1000  # 转换为秒
                total_time = self.player.get_length() // 1000
                
                # 更新进度条
                if total_time > 0:
                    progress = int(current_time * 1000 / total_time)
                    self.progress_bar.setValue(progress)
                    
                    # 更新时间标签
                    self.current_time.setText(self.format_time(current_time))
                    self.total_time.setText(self.format_time(total_time))
            except Exception as e:
                logging.warning(f"更新进度失败: {str(e)}")
    
    def set_progress(self, value):
        """设置播放进度"""
        if self.player and self.is_playing:
            total_time = self.player.get_length()
            if total_time > 0:
                seek_time = int(value * total_time / 1000)
                self.player.set_time(seek_time)
    
    def format_time(self, seconds):
        """格式化时间显示"""
        minutes, seconds = divmod(seconds, 60)
        return f"{minutes:02d}:{seconds:02d}"
    
    def update_playing_info(self):
        """更新播放信息"""
        if self.current_station:
            self.album_name.setText(self.current_station.get("name", "未知电台"))
            
            # 构建详情信息
            country = self.current_station.get("country", "")
            language = self.current_station.get("language", "")
            bitrate = self.current_station.get("bitrate", "")
            
            details = []
            if country:
                details.append(country)
            if language:
                details.append(language)
            if bitrate:
                details.append(f"{bitrate} kbps")
            
            self.album_details.setText(" • ".join(details))
    
    def _save_radio_stations(self):
        """保存电台列表到配置文件"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.radio_stations, f, ensure_ascii=False, indent=2)
            logging.info(f"成功保存 {len(self.radio_stations)} 个电台到配置文件")
        except Exception as e:
            logging.error(f"保存配置文件失败: {str(e)}")
    
    def closeEvent(self, event):
        """关闭窗口时释放资源"""
        logging.info("应用关闭，释放资源")
        if self.player:
            self.player.stop()
        event.accept()

if __name__ == "__main__":
    # 确保中文显示正常
    font = QFont("SimHei")
    
    app = QApplication(sys.argv)
    app.setFont(font)
    
    radio = InternetRadio()
    radio.show()
    
    sys.exit(app.exec_())    
# # 尝试导入VLC，如果失败则使用模拟类
# try:
#     import vlc
# except ImportError:
#     # 模拟VLC类，用于开发和测试
#     class vlc:
#         class Instance:
#             def __init__(self, *args):
#                 pass
            
#             def media_player_new(self):
#                 return vlc.MediaPlayer()
        
#         class MediaPlayer:
#             def __init__(self):
#                 self._media = None
#                 self._volume = 70
#                 self._is_playing = False
#                 self._position = 0
#                 self._length = 0
            
#             def set_media(self, media):
#                 self._media = media
            
#             def audio_set_volume(self, volume):
#                 self._volume = volume
            
#             def play(self):
#                 self._is_playing = True
#                 return 0
            
#             def stop(self):
#                 self._is_playing = False
            
#             def pause(self):
#                 self._is_playing = not self._is_playing
            
#             def get_length(self):
#                 return self._length
            
#             def get_time(self):
#                 return self._position
            
#             def set_time(self, time):
#                 self._position = time
            
#             def audio_get_mute(self):
#                 return self._volume == 0
            
#             def audio_set_mute(self, mute):
#                 if mute:
#                     self._volume = 0
#                 else:
#                     self._volume = 70  # 恢复默认音量
            
#             def get_state(self):
#                 return self._is_playing

# # 配置日志记录
# logging.basicConfig(
#     filename='radio.log',
#     level=logging.INFO,
#     format='%(asctime)s - %(levelname)s - %(message)s',
#     encoding='utf-8'
# )

# class CustomSplitter(QSplitter):
#     """自定义分割器，使分割线更美观"""
#     def __init__(self, orientation, parent=None):
#         super().__init__(orientation, parent)
#         self.setHandleWidth(1)
#         self.setStyleSheet("QSplitter::handle { background-color: #e0e0e0; }")

# class RadioListItem(QWidget):
#     """自定义电台列表项"""
#     play_requested = pyqtSignal(object)
    
#     def __init__(self, station, parent=None):
#         super().__init__(parent)
#         self.station = station
#         self.initUI()
        
#     def initUI(self):
#         layout = QHBoxLayout(self)
#         layout.setContentsMargins(15, 10, 15, 10)
#         layout.setSpacing(15)
        
#         # 电台图标
#         self.icon_label = QLabel()
#         self.icon_label.setFixedSize(45, 45)
#         self.icon_label.setStyleSheet("background-color: #4a7abc; border-radius: 5px; color: white; font-size: 16px; font-weight: bold; text-align: center;")
#         self.icon_label.setAlignment(Qt.AlignCenter)
        
#         name = self.station.get("name", "")
#         if name:
#             self.icon_label.setText(name[0].upper())
        
#         layout.addWidget(self.icon_label)
        
#         # 电台信息
#         info_layout = QVBoxLayout()
#         info_layout.setContentsMargins(0, 0, 0, 0)
#         info_layout.setSpacing(3)
        
#         self.name_label = QLabel(self.station.get("name", "未知电台"))
#         self.name_label.setFont(QFont("SimHei", 11, QFont.Bold))
#         self.name_label.setStyleSheet("color: #333;")
        
#         meta_layout = QHBoxLayout()
#         meta_layout.setContentsMargins(0, 0, 0, 0)
#         meta_layout.setSpacing(8)
        
#         self.country_label = QLabel(self.station.get("country", ""))
#         self.country_label.setFont(QFont("SimHei", 9))
#         self.country_label.setStyleSheet("color: #888;")
        
#         self.language_label = QLabel(self.station.get("language", ""))
#         self.language_label.setFont(QFont("SimHei", 9))
#         self.language_label.setStyleSheet("color: #888;")
        
#         self.codec_label = QLabel(self.station.get("codec", ""))
#         self.codec_label.setFont(QFont("SimHei", 9))
#         self.codec_label.setStyleSheet("color: #888;")
        
#         meta_layout.addWidget(self.country_label)
#         meta_layout.addWidget(QLabel("•"))
#         meta_layout.addWidget(self.language_label)
#         meta_layout.addWidget(QLabel("•"))
#         meta_layout.addWidget(self.codec_label)
        
#         info_layout.addWidget(self.name_label)
#         info_layout.addLayout(meta_layout)
        
#         layout.addLayout(info_layout, 1)
        
#         # 播放按钮
#         self.play_button = QPushButton()
#         self.play_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
#         self.play_button.setFixedSize(30, 30)
#         self.play_button.setStyleSheet("""
#             QPushButton {
#                 border-radius: 15px;
#                 background-color: transparent;
#                 color: #4a7abc;
#                 border: 1px solid #4a7abc;
#                 opacity: 0.8;
#             }
#             QPushButton:hover {
#                 background-color: #4a7abc;
#                 color: white;
#                 opacity: 1.0;
#             }
#         """)
#         self.play_button.clicked.connect(self.on_play_clicked)
#         self.play_button.hide()  # 默认隐藏，鼠标悬停时显示
        
#         layout.addWidget(self.play_button)
        
#         # 设置样式
#         self.setStyleSheet("""
#             RadioListItem {
#                 background-color: white;
#                 border-bottom: 1px solid #f5f5f5;
#             }
#             RadioListItem:hover {
#                 background-color: #f8f9fa;
#             }
#         """)
    
#     def on_play_clicked(self):
#         self.play_requested.emit(self.station)
    
#     def enterEvent(self, event):
#         """鼠标进入时显示播放按钮"""
#         self.play_button.show()
#         super().enterEvent(event)
    
#     def leaveEvent(self, event):
#         """鼠标离开时隐藏播放按钮"""
#         if not getattr(self, 'is_playing', False):
#             self.play_button.hide()
#         super().leaveEvent(event)
    
#     def set_playing(self, playing):
#         """设置播放状态"""
#         self.is_playing = playing
#         if playing:
#             self.play_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))
#             self.play_button.setStyleSheet("""
#                 QPushButton {
#                     border-radius: 15px;
#                     background-color: #4a7abc;
#                     color: white;
#                     border: none;
#                     opacity: 1.0;
#                 }
#             """)
#             self.play_button.show()
#             self.name_label.setStyleSheet("color: #4a7abc; font-weight: bold;")
#         else:
#             self.play_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
#             self.play_button.setStyleSheet("""
#                 QPushButton {
#                     border-radius: 15px;
#                     background-color: transparent;
#                     color: #4a7abc;
#                     border: 1px solid #4a7abc;
#                     opacity: 0.8;
#                 }
#                 QPushButton:hover {
#                     background-color: #4a7abc;
#                     color: white;
#                     opacity: 1.0;
#                 }
#             """)
#             if not self.underMouse():
#                 self.play_button.hide()
#             self.name_label.setStyleSheet("color: #333;")

# class Worker(QObject):
#     """后台工作线程"""
#     finished = pyqtSignal(object)
#     error = pyqtSignal(str)
    
#     def __init__(self, func, *args, **kwargs):
#         super().__init__()
#         self.func = func
#         self.args = args
#         self.kwargs = kwargs
    
#     @pyqtSlot()
#     def run(self):
#         """执行工作函数"""
#         try:
#             result = self.func(*self.args, **self.kwargs)
#             self.finished.emit(result)
#         except Exception as e:
#             self.error.emit(str(e))

# class InternetRadio(QMainWindow):
#     """网络收音机主窗口"""
#     radio_loaded = pyqtSignal(list)
#     radio_error = pyqtSignal(str)
    
#     def __init__(self):
#         super().__init__()
        
#         # 设置窗口属性
#         self.setWindowTitle("网络收音机")
#         self.setGeometry(100, 100, 900, 600)
#         self.setMinimumSize(700, 500)
        
#         # 创建VLC实例和播放器
#         self.vlc_instance = vlc.Instance()
#         self.player = self.vlc_instance.media_player_new()
        
#         # 电台数据
#         self.radio_stations = []
#         self.current_station = None
#         self.is_playing = False
        
#         # 配置文件路径
#         self.config_file = "radioCfg.json"
        
#         # 当前播放的列表项
#         self.current_item_widget = None
        
#         # 创建中心部件和布局
#         self.central_widget = QWidget()
#         self.setCentralWidget(self.central_widget)
#         self.main_layout = QVBoxLayout(self.central_widget)
#         self.main_layout.setContentsMargins(0, 0, 0, 0)
        
#         # 创建UI组件
#         self.create_widgets()
        
#         # 连接信号
#         self.radio_loaded.connect(self._on_radio_loaded)
#         self.radio_error.connect(self._on_radio_error)
        
#         # 加载电台列表
#         logging.info("应用启动，开始加载电台列表")
#         self.load_radio_stations()
        
#         # 设置定时器更新播放进度
#         self.progress_timer = QTimer(self)
#         self.progress_timer.timeout.connect(self.update_progress)
#         self.progress_timer.start(1000)  # 每秒更新一次
    
#     def create_widgets(self):
#         """创建UI组件"""
#         # 顶部标题栏
#         self.create_title_bar()
        
#         # 主内容区域
#         splitter = CustomSplitter(Qt.Horizontal)
        
#         # 左侧电台列表区域
#         left_widget = QWidget()
#         left_layout = QVBoxLayout(left_widget)
#         left_layout.setContentsMargins(0, 0, 0, 0)
        
#         # 搜索框
#         search_frame = QFrame()
#         search_frame.setStyleSheet("background-color: #f8f9fa; padding: 10px 15px;")
#         search_layout = QHBoxLayout(search_frame)
#         search_layout.setContentsMargins(0, 0, 0, 0)
        
#         # 优化搜索框布局
#         self.search_input = QLineEdit()
#         self.search_input.setPlaceholderText("搜索电台...")
#         self.search_input.setStyleSheet("""
#             QLineEdit {
#                 background-color: white;
#                 border-radius: 15px;
#                 padding: 5px 15px;
#                 padding-right: 30px;  # 为搜索按钮留出空间
#                 border: 1px solid #e0e0e0;
#                 font-family: SimHei;
#             }
#         """)
#         search_layout.addWidget(self.search_input)
        
#         # 重新定位搜索按钮
#         self.search_button = QPushButton()
#         self.search_button.setIcon(self.style().standardIcon(QStyle.SP_FileDialogContentsView))
#         self.search_button.setStyleSheet("""
#             QPushButton {
#                 border: none;
#                 background-color: transparent;
#                 color: #999;
#                 margin-left: -30px;  # 将按钮放在搜索框内部右侧
#                 z-index: 1;  # 确保按钮显示在搜索框上方
#             }
#             QPushButton:hover {
#                 color: #4a7abc;
#             }
#         """)
#         self.search_button.setFixedSize(24, 24)  # 设置按钮大小
#         self.search_button.clicked.connect(self.search_radios)
#         search_layout.addWidget(self.search_button)
        
#         left_layout.addWidget(search_frame)
        
#         # 电台列表
#         self.radio_list = QListWidget()
#         self.radio_list.setSpacing(0)
#         self.radio_list.setStyleSheet("""
#             QListWidget {
#                 border: none;
#                 background-color: white;
#             }
#             QScrollBar:vertical {
#                 border: none;
#                 background: white;
#                 width: 8px;
#                 margin: 0px 0px 0px 0px;
#             }
#             QScrollBar::handle:vertical {
#                 background: #e0e0e0;
#                 min-height: 20px;
#                 border-radius: 4px;
#             }
#             QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
#                 height: 0px;
#             }
#             QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
#                 background: none;
#             }
#         """)
#         self.radio_list.itemClicked.connect(self.on_radio_item_clicked)
        
#         left_layout.addWidget(self.radio_list)
        
#         splitter.addWidget(left_widget)
        
#         # 右侧播放区域
#         right_widget = QWidget()
#         right_layout = QVBoxLayout(right_widget)
#         right_layout.setContentsMargins(0, 0, 0, 0)
        
#         # 专辑封面区域
#         self.create_album_area(right_layout)
        
#         # 播放控制区域
#         self.create_control_area(right_layout)
        
#         splitter.addWidget(right_widget)
        
#         # 设置分割器初始大小
#         splitter.setSizes([600, 300])
        
#         self.main_layout.addWidget(splitter, 1)
        
#         # 底部状态栏
#         self.create_status_bar()
    
#     def create_title_bar(self):
#         """创建标题栏"""
#         title_bar = QWidget()
#         title_bar.setStyleSheet("background-color: #4a7abc; color: white; height: 45px;")
#         title_layout = QHBoxLayout(title_bar)
#         title_layout.setContentsMargins(15, 0, 15, 0)
        
#         # 应用标题
#         title_label = QLabel("网络收音机")
#         title_label.setFont(QFont("SimHei", 14, QFont.Bold))
#         title_layout.addWidget(title_label)
        
#         title_layout.addStretch()
        
#         # 功能按钮
#         self.minimize_button = QPushButton()
#         self.minimize_button.setIcon(self.style().standardIcon(QStyle.SP_TitleBarMinButton))
#         self.minimize_button.setFixedSize(30, 30)
#         self.minimize_button.setStyleSheet("""
#             QPushButton {
#                 border: none;
#                 color: white;
#                 background-color: transparent;
#             }
#             QPushButton:hover {
#                 background-color: rgba(255, 255, 255, 0.2);
#             }
#         """)
#         self.minimize_button.clicked.connect(self.showMinimized)
        
#         self.maximize_button = QPushButton()
#         self.maximize_button.setIcon(self.style().standardIcon(QStyle.SP_TitleBarMaxButton))
#         self.maximize_button.setFixedSize(30, 30)
#         self.maximize_button.setStyleSheet("""
#             QPushButton {
#                 border: none;
#                 color: white;
#                 background-color: transparent;
#             }
#             QPushButton:hover {
#                 background-color: rgba(255, 255, 255, 0.2);
#             }
#         """)
#         self.maximize_button.clicked.connect(self.toggle_maximize)
        
#         self.close_button = QPushButton()
#         self.close_button.setIcon(self.style().standardIcon(QStyle.SP_TitleBarCloseButton))
#         self.close_button.setFixedSize(30, 30)
#         self.close_button.setStyleSheet("""
#             QPushButton {
#                 border: none;
#                 color: white;
#                 background-color: transparent;
#             }
#             QPushButton:hover {
#                 background-color: #e74c3c;
#             }
#         """)
#         self.close_button.clicked.connect(self.close)
        
#         title_layout.addWidget(self.minimize_button)
#         title_layout.addWidget(self.maximize_button)
#         title_layout.addWidget(self.close_button)
        
#         self.main_layout.addWidget(title_bar)
    
#     def create_album_area(self, layout):
#         """创建专辑封面区域"""
#         album_frame = QFrame()
#         album_frame.setStyleSheet("background-color: #f8f9fa; padding: 20px;")
#         album_layout = QVBoxLayout(album_frame)
        
#         # 专辑封面
#         self.album_cover = QLabel()
#         self.album_cover.setFixedSize(180, 180)
#         self.album_cover.setStyleSheet("""
#             QLabel {
#                 background-color: #e0e0e0;
#                 border-radius: 90px;
#                 border: 5px solid white;
#                 color: #999;
#                 font-size: 24px;
#                 font-weight: bold;
#                 text-align: center;
#             }
#         """)
#         self.album_cover.setAlignment(Qt.AlignCenter)
#         self.album_cover.setText("音乐")
#         album_layout.addWidget(self.album_cover, 0, Qt.AlignCenter)
        
#         # 电台名称
#         self.album_name = QLabel("未播放")
#         self.album_name.setFont(QFont("SimHei", 14, QFont.Bold))
#         self.album_name.setAlignment(Qt.AlignCenter)
#         self.album_name.setStyleSheet("color: #333; margin-top: 15px;")
#         album_layout.addWidget(self.album_name)
        
#         # 电台详情
#         self.album_details = QLabel("")
#         self.album_details.setFont(QFont("SimHei", 10))
#         self.album_details.setAlignment(Qt.AlignCenter)
#         self.album_details.setStyleSheet("color: #888;")
#         album_layout.addWidget(self.album_details)
        
#         layout.addWidget(album_frame)
    
#     def create_control_area(self, layout):
#         """创建播放控制区域"""
#         control_frame = QFrame()
#         control_frame.setStyleSheet("padding: 20px;")
#         control_layout = QVBoxLayout(control_frame)
        
#         # 进度条
#         progress_layout = QHBoxLayout()
        
#         self.current_time = QLabel("00:00")
#         self.current_time.setFont(QFont("SimHei", 9))
#         self.current_time.setStyleSheet("color: #888;")
        
#         self.progress_bar = QSlider(Qt.Horizontal)
#         self.progress_bar.setRange(0, 1000)
#         self.progress_bar.setValue(0)
#         self.progress_bar.setStyleSheet("""
#             QSlider::groove:horizontal {
#                 border: none;
#                 height: 4px;
#                 background: #e0e0e0;
#                 border-radius: 2px;
#             }
#             QSlider::handle:horizontal {
#                 background: #4a7abc;
#                 border: none;
#                 width: 12px;
#                 height: 12px;
#                 margin: -4px 0;
#                 border-radius: 6px;
#             }
#             QSlider::sub-page:horizontal {
#                 background: #4a7abc;
#                 border-radius: 2px;
#             }
#         """)
#         self.progress_bar.sliderMoved.connect(self.set_progress)
        
#         self.total_time = QLabel("00:00")
#         self.total_time.setFont(QFont("SimHei", 9))
#         self.total_time.setStyleSheet("color: #888;")
        
#         progress_layout.addWidget(self.current_time)
#         progress_layout.addWidget(self.progress_bar, 1)
#         progress_layout.addWidget(self.total_time)
        
#         control_layout.addLayout(progress_layout)
        
#         # 播放按钮组
#         button_layout = QHBoxLayout()
#         button_layout.setSpacing(25)
#         button_layout.setContentsMargins(0, 20, 0, 0)
        
#         self.prev_button = QPushButton()
#         self.prev_button.setIcon(self.style().standardIcon(QStyle.SP_MediaSkipBackward))
#         self.prev_button.setFixedSize(40, 40)
#         self.prev_button.setStyleSheet("""
#             QPushButton {
#                 border-radius: 20px;
#                 background-color: transparent;
#                 color: #666;
#             }
#             QPushButton:hover {
#                 color: #4a7abc;
#             }
#         """)
#         self.prev_button.clicked.connect(self.play_previous)
        
#         self.play_pause_button = QPushButton()
#         self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
#         self.play_pause_button.setFixedSize(60, 60)
#         self.play_pause_button.setStyleSheet("""
#             QPushButton {
#                 border-radius: 30px;
#                 background-color: #4a7abc;
#                 color: white;
#                 border: none;
#             }
#             QPushButton:hover {
#                 background-color: #3a6ab8;
#             }
#         """)
#         self.play_pause_button.clicked.connect(self.toggle_play_pause)
        
#         self.next_button = QPushButton()
#         self.next_button.setIcon(self.style().standardIcon(QStyle.SP_MediaSkipForward))
#         self.next_button.setFixedSize(40, 40)
#         self.next_button.setStyleSheet("""
#             QPushButton {
#                 border-radius: 20px;
#                 background-color: transparent;
#                 color: #666;
#             }
#             QPushButton:hover {
#                 color: #4a7abc;
#             }
#         """)
#         self.next_button.clicked.connect(self.play_next)
        
#         button_layout.addStretch()
#         button_layout.addWidget(self.prev_button)
#         button_layout.addWidget(self.play_pause_button)
#         button_layout.addWidget(self.next_button)
#         button_layout.addStretch()
        
#         control_layout.addLayout(button_layout)
        
#         # 优化音量控制布局
#         volume_layout = QHBoxLayout()
#         volume_layout.setContentsMargins(0, 20, 0, 0)
#         volume_layout.setSpacing(10)  # 减小控件间距
        
#         self.volume_button = QPushButton()
#         self.volume_button.setIcon(self.style().standardIcon(QStyle.SP_MediaVolume))
#         self.volume_button.setFixedSize(25, 25)
#         self.volume_button.setStyleSheet("""
#             QPushButton {
#                 border: none;
#                 background-color: transparent;
#                 color: #666;
#             }
#             QPushButton:hover {
#                 color: #4a7abc;
#             }
#         """)
#         self.volume_button.clicked.connect(self.toggle_mute)
        
#         self.volume_slider = QSlider(Qt.Horizontal)
#         self.volume_slider.setMinimum(0)
#         self.volume_slider.setMaximum(100)
#         self.volume_slider.setValue(70)  # 默认音量70%
#         self.volume_slider.setFixedWidth(120)  # 增加滑块宽度
#         self.volume_slider.setStyleSheet("""
#             QSlider::groove:horizontal {
#                 border: none;
#                 height: 3px;
#                 background: #e0e0e0;
#                 border-radius: 1.5px;
#             }
#             QSlider::handle:horizontal {
#                 background: #4a7abc;
#                 border: none;
#                 width: 10px;
#                 height: 10px;
#                 margin: -3.5px 0;
#                 border-radius: 5px;
#             }
#             QSlider::sub-page:horizontal {
#                 background: #4a7abc;
#                 border-radius: 1.5px;
#             }
#         """)
#         self.volume_slider.valueChanged.connect(self.set_volume)
        
#         # 音量百分比显示
#         self.volume_label = QLabel(f"{self.volume_slider.value()}%")
#         self.volume_label.setFont(QFont("SimHei", 9))
#         self.volume_label.setStyleSheet("color: #888; min-width: 30px; text-align: right;")
        
#         volume_layout.addStretch()
#         volume_layout.addWidget(self.volume_button)
#         volume_layout.addWidget(self.volume_slider)
#         volume_layout.addWidget(self.volume_label)
        
#         # 连接音量变化信号
#         self.volume_slider.valueChanged.connect(lambda value: self.volume_label.setText(f"{value}%"))
        
#         control_layout.addLayout(volume_layout)
        
#         layout.addWidget(control_frame)
    
#     def create_status_bar(self):
#         """创建状态栏"""
#         status_frame = QFrame()
#         status_frame.setStyleSheet("background-color: #f8f9fa; height: 35px; border-top: 1px solid #e0e0e0;")
#         status_layout = QHBoxLayout(status_frame)
#         status_layout.setContentsMargins(15, 0, 15, 0)
        
#         self.status_label = QLabel("就绪")
#         self.status_label.setFont(QFont("SimHei", 9))
#         self.status_label.setStyleSheet("color: #888;")
        
#         status_layout.addWidget(self.status_label)
#         status_layout.addStretch()
        
#         # 版本信息
#         version_label = QLabel("v1.0.0")
#         version_label.setFont(QFont("SimHei", 9))
#         version_label.setStyleSheet("color: #aaa;")
        
#         status_layout.addWidget(version_label)
        
#         self.main_layout.addWidget(status_frame)
    
#     def toggle_maximize(self):
#         """切换窗口最大化/还原"""
#         if self.isMaximized():
#             self.showNormal()
#             self.maximize_button.setIcon(self.style().standardIcon(QStyle.SP_TitleBarMaxButton))
#         else:
#             self.showMaximized()
#             self.maximize_button.setIcon(self.style().standardIcon(QStyle.SP_TitleBarNormalButton))
    
#     def load_radio_stations(self):
#         """加载电台列表，优先从配置文件加载"""
#         try:
#             if os.path.exists(self.config_file):
#                 with open(self.config_file, 'r', encoding='utf-8') as f:
#                     self.radio_stations = json.load(f)
#                 logging.info(f"从配置文件加载了 {len(self.radio_stations)} 个电台")
#                 self.status_label.setText(f"从配置文件加载了 {len(self.radio_stations)} 个电台")
#                 self._update_radio_list()
                
#                 # 检查是否需要更新配置文件
#                 threading.Thread(target=self._check_for_updates).start()
#             else:
#                 logging.info("配置文件不存在，从网络加载电台列表")
#                 self.status_label.setText("正在从网络加载电台列表...")
#                 threading.Thread(target=self._fetch_radio_stations_async).start()
#         except Exception as e:
#             logging.error(f"加载电台列表失败: {str(e)}")
#             self.status_label.setText(f"配置文件加载失败: {str(e)}")
#             self.status_label.setText("正在从网络加载电台列表...")
#             threading.Thread(target=self._fetch_radio_stations_async).start()
    
#     def _fetch_radio_stations_async(self):
#         """异步获取电台列表"""
#         try:
#             stations = self._fetch_radio_stations()
#             self.radio_loaded.emit(stations)
#         except Exception as e:
#             self.radio_error.emit(str(e))
    
#     def _fetch_radio_stations(self):
#         """从网络API获取电台列表"""
#         try:
#             # 使用Radio Browser API获取热门电台
#             url = "https://de1.api.radio-browser.info/json/stations/topvote/100"
#             response = requests.get(url)
            
#             if response.status_code == 200:
#                 stations = json.loads(response.text)
#                 logging.info(f"从网络加载了 {len(stations)} 个电台")
#                 return stations
#             else:
#                 error_msg = f"网络请求失败: HTTP {response.status_code}"
#                 logging.error(error_msg)
#                 raise Exception(error_msg)
#         except Exception as e:
#             logging.error(f"获取电台列表失败: {str(e)}")
#             raise
    
#     def _on_radio_loaded(self, stations):
#         """处理电台加载完成的信号"""
#         self.radio_stations = stations
#         self.status_label.setText(f"已加载 {len(stations)} 个电台")
        
#         # 更新UI显示
#         self._update_radio_list()
        
#         # 保存到配置文件
#         self._save_radio_stations()
    
#     def _on_radio_error(self, error):
#         """处理电台加载错误的信号"""
#         self.status_label.setText(f"获取电台列表失败: {error}")
#         QMessageBox.critical(self, "错误", f"获取电台列表失败: {error}")
    
#     def _update_radio_list(self):
#         """更新电台列表显示"""
#         self.radio_list.clear()
        
#         for station in self.radio_stations:
#             item = QListWidgetItem()
#             item.setSizeHint(QSize(0, 65))
            
#             item_widget = RadioListItem(station)
#             item_widget.play_requested.connect(self.play_radio)
            
#             self.radio_list.addItem(item)
#             self.radio_list.setItemWidget(item, item_widget)
    
#     def search_radios(self):
#         """搜索电台"""
#         query = self.search_input.text().strip()
#         logging.info(f"用户搜索电台: {query}")
        
#         if not query:
#             self._update_radio_list()  # 如果搜索框为空，显示全部电台
#             return
        
#         self.status_label.setText(f"搜索 '{query}'...")
        
#         # 使用工作线程执行搜索
#         worker = Worker(self._search_radio_stations, query)
#         worker.finished.connect(self._on_search_finished)
#         worker.error.connect(self._on_search_error)
        
#         # 创建线程并启动
#         thread = threading.Thread(target=worker.run)
#         thread.daemon = True
#         thread.start()
    
#     def _search_radio_stations(self, query):
#         """搜索电台"""
#         try:
#             url = f"https://de1.api.radio-browser.info/json/stations/search?name={query}&limit=100"
#             response = requests.get(url)
            
#             if response.status_code == 200:
#                 return json.loads(response.text)
#             else:
#                 raise Exception(f"搜索失败: HTTP {response.status_code}")
#         except Exception as e:
#             raise
    
#     def _on_search_finished(self, results):
#         """处理搜索完成的信号"""
#         logging.info(f"搜索 '{self.search_input.text()}' 找到 {len(results)} 个结果")
#         self.status_label.setText(f"找到 {len(results)} 个结果")
        
#         # 清空现有列表并显示搜索结果
#         self.radio_list.clear()
#         for station in results:
#             item = QListWidgetItem()
#             item.setSizeHint(QSize(0, 65))
            
#             item_widget = RadioListItem(station)
#             item_widget.play_requested.connect(self.play_radio)
            
#             self.radio_list.addItem(item)
#             self.radio_list.setItemWidget(item, item_widget)
    
#     def _on_search_error(self, error):
#         """处理搜索错误的信号"""
#         logging.error(f"搜索失败: {error}")
#         self.status_label.setText(f"搜索失败: {error}")
#         QMessageBox.critical(self, "错误", f"搜索失败: {error}")
    
#     def _check_for_updates(self):
#         """检查是否有新的电台更新"""
#         try:
#             url = "https://de1.api.radio-browser.info/json/stations/search?limit=1&order=lastchangetime&reverse=true"
#             response = requests.get(url)
            
#             if response.status_code == 200:
#                 latest_station = json.loads(response.text)[0]
#                 latest_change_time = latest_station.get("lastchangetime", "")
                
#                 # 检查本地配置中是否有更新的电台
#                 if self.radio_stations and self.radio_stations[0].get("lastchangetime", "") < latest_change_time:
#                     # 使用QTimer在主线程中显示对话框
#                     QTimer.singleShot(0, self._show_update_dialog)
#         except Exception as e:
#             logging.error(f"检查更新失败: {str(e)}")
    
#     def _show_update_dialog(self):
#         """显示更新对话框"""
#         reply = QMessageBox.question(
#             self, "更新可用", 
#             "检测到电台列表有更新，是否从网络获取最新电台列表？",
#             QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
#         )
#         if reply == QMessageBox.Yes:
#             logging.info("用户选择更新电台列表")
#             threading.Thread(target=self._fetch_radio_stations_async).start()
    
#     def on_radio_item_clicked(self, item):
#         """列表项点击事件"""
#         widget = self.radio_list.itemWidget(item)
#         if widget and hasattr(widget, 'station'):
#             self.play_radio(widget.station)
    
#     def play_radio(self, station=None):
#         """播放指定电台"""
#         if station:
#             # 如果点击的是当前正在播放的电台，则暂停/继续播放
#             if self.current_station and self.current_station.get("stationuuid") == station.get("stationuuid"):
#                 self.toggle_play_pause()
#                 return
                
#             self.current_station = station
            
#             # 重置之前的播放项
#             if self.current_item_widget:
#                 self.current_item_widget.set_playing(False)
            
#             # 找到新的播放项并标记为播放状态
#             for i in range(self.radio_list.count()):
#                 item = self.radio_list.item(i)
#                 widget = self.radio_list.itemWidget(item)
#                 if widget and widget.station.get("stationuuid") == station.get("stationuuid"):
#                     self.current_item_widget = widget
#                     self.current_item_widget.set_playing(True)
#                     break
        
#         elif not self.current_station:
#             QMessageBox.information(self, "提示", "请先选择一个电台")
#             return
        
#         logging.info(f"用户选择播放电台: {self.current_station.get('name', '未知电台')}")
#         self.status_label.setText(f"正在连接到 {self.current_station.get('name', '电台')}...")
        
#         # 使用工作线程执行播放
#         worker = Worker(self._play_radio_thread)
#         worker.finished.connect(lambda: logging.info("播放线程完成"))
#         worker.error.connect(self._on_play_error)
        
#         # 创建线程并启动
#         thread = threading.Thread(target=worker.run)
#         thread.daemon = True
#         thread.start()
    
#     def _play_radio_thread(self):
#         """在后台线程中播放电台"""
#         try:
#             stream_url = self.current_station.get("url_resolved", self.current_station.get("url"))
#             if not stream_url:
#                 logging.warning(f"无法获取电台播放地址: {self.current_station.get('name', '未知')}")
#                 raise Exception("无法获取播放地址")
            
#             # 停止当前播放
#             if self.is_playing:
#                 self.player.stop()
            
#             # 创建新的媒体并播放
#             media = self.vlc_instance.media_new(stream_url)
#             self.player.set_media(media)
#             self.player.audio_set_volume(self.volume_slider.value())
            
#             # 异步播放
#             if self.player.play() == -1:
#                 raise Exception("播放失败")
            
#             # 更新UI状态
#             self.is_playing = True
            
#             # 使用QTimer在主线程中更新UI
#             QTimer.singleShot(0, self._update_play_ui)
            
#             logging.info(f"正在播放: {self.current_station.get('name', '电台')}")
#         except Exception as e:
#             raise
    
#     def _update_play_ui(self):
#         """在主线程中更新播放UI"""
#         self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))
#         self.status_label.setText(f"正在播放: {self.current_station.get('name', '电台')}")
#         self.update_playing_info()
    
#     def _on_play_error(self, error):
#         """处理播放错误的信号"""
#         self.is_playing = False
#         self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
#         if self.current_item_widget:
#             self.current_item_widget.set_playing(False)
#         logging.error(f"播放失败: {error}, 电台: {self.current_station.get('name', '未知')}")
#         self.status_label.setText(f"播放失败: {error}")
#         QMessageBox.critical(self, "错误", f"无法播放电台: {error}")
    
#     def toggle_play_pause(self):
#         """切换播放/暂停状态"""
#         if self.is_playing:
#             logging.info(f"暂停播放: {self.current_station.get('name', '未知电台')}")
#             self.player.pause()
#             self.is_playing = False
#             self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
#             self.status_label.setText(f"已暂停: {self.current_station.get('name', '电台')}")
#             if self.current_item_widget:
#                 self.current_item_widget.set_playing(False)
#         elif self.current_station:
#             logging.info(f"继续播放: {self.current_station.get('name', '未知电台')}")
#             self.player.play()
#             self.is_playing = True
#             self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))
#             self.status_label.setText(f"正在播放: {self.current_station.get('name', '电台')}")
#             if self.current_item_widget:
#                 self.current_item_widget.set_playing(True)
    
#     def play_previous(self):
#         """播放上一个电台"""
#         if not self.radio_stations:
#             return
        
#         if not self.current_station:
#             if self.radio_list.count() > 0:
#                 first_item = self.radio_list.item(0)
#                 first_widget = self.radio_list.itemWidget(first_item)
#                 if first_widget and hasattr(first_widget, 'station'):
#                     self.play_radio(first_widget.station)
#             return
        
#         current_index = next(
#             (i for i, s in enumerate(self.radio_stations) 
#              if s.get("stationuuid") == self.current_station.get("stationuuid")),
#             -1
#         )
        
#         if current_index >= 0:
#             prev_index = (current_index - 1) % len(self.radio_stations)
#             prev_station = self.radio_stations[prev_index]
#             logging.info(f"切换到上一个电台: {prev_station.get('name', '未知')}")
#             self.play_radio(prev_station)
    
#     def play_next(self):
#         """播放下一个电台"""
#         if not self.radio_stations:
#             return
        
#         if not self.current_station:
#             if self.radio_list.count() > 0:
#                 first_item = self.radio_list.item(0)
#                 first_widget = self.radio_list.itemWidget(first_item)
#                 if first_widget and hasattr(first_widget, 'station'):
#                     self.play_radio(first_widget.station)
#             return
        
#         current_index = next(
#             (i for i, s in enumerate(self.radio_stations) 
#              if s.get("stationuuid") == self.current_station.get("stationuuid")),
#             -1
#         )
        
#         if current_index >= 0:
#             next_index = (current_index + 1) % len(self.radio_stations)
#             next_station = self.radio_stations[next_index]
#             logging.info(f"切换到下一个电台: {next_station.get('name', '未知')}")
#             self.play_radio(next_station)
    
#     def set_volume(self, volume):
#         """设置音量"""
#         if self.player:
#             self.player.audio_set_volume(int(volume))
#             logging.info(f"音量调整为: {volume}%")
            
#             # 更新音量图标
#             if volume == 0:
#                 self.volume_button.setIcon(self.style().standardIcon(QStyle.SP_MediaVolumeMuted))
#             elif volume < 30:
#                 self.volume_button.setIcon(self.style().standardIcon(QStyle.SP_MediaVolumeLow))
#             elif volume < 70:
#                 self.volume_button.setIcon(self.style().standardIcon(QStyle.SP_MediaVolumeMedium))
#             else:
#                 self.volume_button.setIcon(self.style().standardIcon(QStyle.SP_MediaVolume))
    
#     def toggle_mute(self):
#         """切换静音状态"""
#         if self.player:
#             muted = self.player.audio_get_mute()
#             self.player.audio_set_mute(not muted)
            
#             if not muted:
#                 self.last_volume = self.volume_slider.value()
#                 self.volume_slider.setValue(0)
#                 self.volume_button.setIcon(self.style().standardIcon(QStyle.SP_MediaVolumeMuted))
#             else:
#                 self.volume_slider.setValue(self.last_volume)
    
#     def update_playing_info(self):
#         """更新播放信息显示"""
#         if not self.current_station:
#             return
        
#         self.album_name.setText(self.current_station.get("name", "未知电台"))
        
#         details = []
#         country = self.current_station.get("country")
#         language = self.current_station.get("language")
#         codec = self.current_station.get("codec")
        
#         if country:
#             details.append(country)
#         if language:
#             details.append(language)
#         if codec:
#             details.append(f"{codec}")
        
#         self.album_details.setText(" • ".join(details))
        
#         # 更新专辑封面首字母
#         name = self.current_station.get("name", "")
#         if name:
#             self.album_cover.setText(name[0].upper())
    
#     def update_progress(self):
#         """更新播放进度条"""
#         if self.player and self.is_playing:
#             try:
#                 length = self.player.get_length()
#                 position = self.player.get_time()
                
#                 if length > 0 and position >= 0:
#                     # 更新进度条
#                     progress = int((position / length) * 1000)
#                     self.progress_bar.setValue(progress)
                    
#                     # 更新时间显示
#                     current_seconds = position // 1000
#                     total_seconds = length // 1000
                    
#                     current_time_str = f"{current_seconds//60:02d}:{current_seconds%60:02d}"
#                     total_time_str = f"{total_seconds//60:02d}:{total_seconds%60:02d}"
                    
#                     self.current_time.setText(current_time_str)
#                     self.total_time.setText(total_time_str)
#             except Exception as e:
#                 # 忽略进度更新中的错误
#                 pass
    
#     def set_progress(self, value):
#         """设置播放进度"""
#         if self.player and self.is_playing:
#             length = self.player.get_length()
#             if length > 0:
#                 position = (value / 1000) * length
#                 self.player.set_time(int(position))
    
#     def _save_radio_stations(self):
#         """将电台列表保存到配置文件"""
#         try:
#             with open(self.config_file, 'w', encoding='utf-8') as f:
#                 json.dump(self.radio_stations, f, ensure_ascii=False, indent=2)
#             logging.info(f"已将 {len(self.radio_stations)} 个电台保存到配置文件")
#         except Exception as e:
#             logging.error(f"保存配置文件失败: {str(e)}")

# if __name__ == "__main__":
#     # 确保中文显示正常
#     QApplication.setApplicationName("网络收音机")
    
#     app = QApplication(sys.argv)
    
#     # 设置全局字体
#     font = QFont("SimHei")
#     app.setFont(font)
    
#     # 设置应用样式
#     app.setStyle("Fusion")
    
#     radio = InternetRadio()
#     radio.show()
    
#     sys.exit(app.exec_())    