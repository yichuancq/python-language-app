import sys
import os
import requests
import json
import threading
import logging
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QLabel, QPushButton, QListWidget, QListWidgetItem, 
                            QScrollBar, QSlider, QMessageBox, QFrame, QStyle, QSplitter)
from PyQt5.QtCore import Qt, QSize, QTimer, pyqtSignal, pyqtSlot, QObject, QUrl
from PyQt5.QtGui import QFont, QIcon, QPixmap, QImage
from PyQt5.QtGui import QFont, QIcon
# import vlc

def find_vlc_path():
    """查找VLC库的安装路径"""
    if sys.platform.startswith('win'):
        # Windows系统
        possible_paths = [
            r'C:\Program Files\VideoLAN\VLC',
            r'C:\Program Files (x86)\VideoLAN\VLC',
        ]
        for path in possible_paths:
            if os.path.exists(path) and os.path.exists(os.path.join(path, 'libvlc.dll')):
                return path
        return None

# 设置VLC库路径
vlc_path = find_vlc_path()
if vlc_path:
    print(f"找到VLC库路径: {vlc_path}")
    try:
        if hasattr(os, 'add_dll_directory'):
            os.add_dll_directory(vlc_path)
        else:
            os.environ['PATH'] = vlc_path + ';' + os.environ['PATH']
        import vlc
        print("VLC成功加载！")
    except Exception as e:
        print(f"加载VLC失败: {e}")
else:
    try:
        import vlc
        print("VLC成功加载！")
    except Exception as e:
        print(f"自动查找VLC路径失败，且直接导入VLC失败: {e}")
        print("请确保VLC已安装，或者手动设置VLC库路径")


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
    """自定义电台列表项（含封面显示）"""
    play_requested = pyqtSignal(object)
    
    def __init__(self, station, parent=None):
        super().__init__(parent)
        self.station = station
        self.initUI()
        
    def initUI(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 10, 15, 10)
        layout.setSpacing(15)
        
        # 电台封面
        self.cover_label = QLabel()
        self.cover_label.setFixedSize(45, 45)
        self.cover_label.setStyleSheet("border-radius: 5px; background-color: #4a7abc;")
        self.cover_label.setAlignment(Qt.AlignCenter)
        
        # 尝试设置封面
        self.set_cover()
        
        layout.addWidget(self.cover_label)
        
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
    
    def set_cover(self):
        """设置电台封面"""
        try:
            favicon = self.station.get("favicon", "")
            if favicon:
                QTimer.singleShot(0, lambda: self._load_cover(favicon))
            else:
                name = self.station.get("name", "")
                if name:
                    self.cover_label.setText(name[0].upper())
                    self.cover_label.setStyleSheet("""
                        QLabel {
                            background-color: #4a7abc;
                            border-radius: 5px;
                            color: white;
                            font-size: 16px;
                            font-weight: bold;
                            text-align: center;
                        }
                    """)
        except Exception as e:
            logging.error(f"设置电台封面失败: {str(e)}")
            self._set_default_cover()
    
    def _load_cover(self, url):
        """异步加载封面图片"""
        worker = Worker(self._download_cover, url)
        worker.finished.connect(self._on_cover_loaded)
        worker.error.connect(self._set_default_cover)
        thread = threading.Thread(target=worker.run)
        thread.daemon = True
        thread.start()
    
    def _download_cover(self, url):
        """下载封面图片"""
        try:
            logging.info(f"下载列表封面: {url}")
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                return response.content
            raise Exception(f"下载失败: HTTP {response.status_code}")
        except Exception as e:
            logging.error(f"下载列表封面失败: {str(e)}")
            raise
    
    def _on_cover_loaded(self, data):
        """处理封面加载完成"""
        try:
            if data:
                pixmap = QPixmap()
                pixmap.loadFromData(data)
                if not pixmap.isNull():
                    scaled_pixmap = pixmap.scaled(
                        self.cover_label.size(), 
                        Qt.KeepAspectRatio, 
                        Qt.SmoothTransformation
                    )
                    self.cover_label.setPixmap(scaled_pixmap)
                    self.cover_label.setStyleSheet("border-radius: 5px;")
                    return
            self._set_default_cover()
        except Exception as e:
            logging.error(f"处理列表封面失败: {str(e)}")
            self._set_default_cover()
    
    def _set_default_cover(self):
        """设置默认封面（文字）"""
        name = self.station.get("name", "")
        if name:
            self.cover_label.setText(name[0].upper())
            self.cover_label.setStyleSheet("""
                QLabel {
                    background-color: #4a7abc;
                    border-radius: 5px;
                    color: white;
                    font-size: 16px;
                    font-weight: bold;
                    text-align: center;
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
    """网络收音机主窗口（含封面显示）"""
    radio_loaded = pyqtSignal(list)
    radio_error = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        
        # 窗口属性
        self.setWindowTitle("网络收音机")
        self.setGeometry(100, 100, 900, 600)
        self.setMinimumSize(700, 500)
        
        # VLC初始化
        if 'vlc' not in globals():
            self.show_vlc_error_message()
            return
        self.vlc_instance = vlc.Instance("--no-video", "--verbose=2", "--aout=auto")
        self.player = self.vlc_instance.media_player_new()
        
        # 状态数据
        self.radio_stations = []
        self.current_station = None
        self.is_playing = False
        self.config_file = "radioCfg.json"
        self.current_item_widget = None
        self.cover_cache = {}  # 封面缓存 {url: data}
        
        # UI组件
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout(self.central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        
        # 创建UI
        self.create_widgets()
        
        # 信号连接
        self.radio_loaded.connect(self._on_radio_loaded)
        self.radio_error.connect(self._on_radio_error)
        
        # 加载电台
        logging.info("应用启动，开始加载电台列表")
        self.load_radio_stations()
        
        # 音频设备日志
        self._log_audio_devices()
        
        # 进度更新定时器
        self.progress_timer = QTimer(self)
        self.progress_timer.timeout.connect(self.update_progress)
        self.progress_timer.start(1000)
    
    def show_vlc_error_message(self):
        """显示VLC加载错误"""
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Critical)
        msg.setText("无法加载VLC库")
        msg.setInformativeText("请确保已安装VLC媒体播放器，并且版本兼容。\nVLC可从https://www.videolan.org/ 免费下载。")
        msg.setWindowTitle("错误")
        msg.setStandardButtons(QMessageBox.Ok)
        msg.exec_()
    
    def _log_audio_devices(self):
        """记录音频设备信息"""
        try:
            audio_devices = []
            if self.vlc_instance:
                mod = self.vlc_instance.module_description_list()
                while mod:
                    if mod.module == "audio_output":
                        device = mod.next
                        while device:
                            audio_devices.append({
                                "device": device.device,
                                "name": device.description
                            })
                            device = device.next
                    mod = mod.next
            
            logging.info(f"可用音频设备: {len(audio_devices)}")
            for device in audio_devices:
                logging.info(f"  设备: {device['device']}, 名称: {device['name']}")
            
            if audio_devices:
                self.current_audio_device = audio_devices[0]['device']
                logging.info(f"默认音频设备: {self.current_audio_device}")
        except Exception as e:
            logging.error(f"获取音频设备信息失败: {str(e)}")
    
    def create_widgets(self):
        """创建UI组件"""
        splitter = CustomSplitter(Qt.Horizontal)
        
        # 左侧电台列表
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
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
            }
            QScrollBar::handle:vertical {
                background: #e0e0e0;
                border-radius: 4px;
            }
        """)
        self.radio_list.itemClicked.connect(self.on_radio_item_clicked)
        left_layout.addWidget(self.radio_list)
        splitter.addWidget(left_widget)
        
        # 右侧播放区域
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        self.create_album_area(right_layout)
        self.create_control_area(right_layout)
        splitter.addWidget(right_widget)
        
        # 分割器比例
        splitter.setSizes([int(self.width() * 0.3), int(self.width() * 0.7)])
        self.main_layout.addWidget(splitter, 1)
        
        # 状态栏
        self.create_status_bar()
    
    def create_album_area(self, layout):
        """创建专辑封面区域"""
        album_frame = QFrame()
        album_frame.setStyleSheet("background-color: #f8f9fa; padding: 20px;")
        album_layout = QVBoxLayout(album_frame)
        
        # 主封面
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
        
        # 主封面点击可更新（预留扩展）
        self.album_cover.mousePressEvent = lambda e: logging.info("封面被点击")
        
        album_layout.addWidget(self.album_cover, 0, Qt.AlignCenter)
        
        # 电台名称
        self.album_name = QLabel("未播放")
        self.album_name.setFont(QFont("SimHei", 14, QFont.Bold))
        self.album_name.setAlignment(Qt.AlignCenter)
        self.album_name.setStyleSheet("color: #333; margin-top: 15px;")
        
        # 电台详情
        self.album_details = QLabel("")
        self.album_details.setFont(QFont("SimHei", 10))
        self.album_details.setAlignment(Qt.AlignCenter)
        self.album_details.setStyleSheet("color: #888;")
        
        album_layout.addWidget(self.album_name)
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
        self.progress_bar = QSlider(Qt.Horizontal)
        self.progress_bar.setRange(0, 1000)
        self.total_time = QLabel("00:00")
        progress_layout.addWidget(self.current_time)
        progress_layout.addWidget(self.progress_bar, 1)
        progress_layout.addWidget(self.total_time)
        control_layout.addLayout(progress_layout)
        
        # 播放按钮
        button_layout = QHBoxLayout()
        self.prev_button = QPushButton()
        self.play_pause_button = QPushButton()
        self.next_button = QPushButton()
        
        self.prev_button.setIcon(self.style().standardIcon(QStyle.SP_MediaSkipBackward))
        self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        self.next_button.setIcon(self.style().standardIcon(QStyle.SP_MediaSkipForward))
        
        self.prev_button.setFixedSize(40, 40)
        self.play_pause_button.setFixedSize(60, 60)
        self.next_button.setFixedSize(40, 40)
        
        self.prev_button.setStyleSheet("""
            QPushButton {
                border-radius: 20px;
                background-color: transparent;
                color: #666;
            }
            QPushButton:hover { color: #4a7abc; }
        """)
        self.play_pause_button.setStyleSheet("""
            QPushButton {
                border-radius: 30px;
                background-color: #4a7abc;
                color: white;
                border: none;
            }
            QPushButton:hover { background-color: #3a6ab8; }
        """)
        self.next_button.setStyleSheet("""
            QPushButton {
                border-radius: 20px;
                background-color: transparent;
                color: #666;
            }
            QPushButton:hover { color: #4a7abc; }
        """)
        
        button_layout.addStretch()
        button_layout.addWidget(self.prev_button)
        button_layout.addWidget(self.play_pause_button)
        button_layout.addWidget(self.next_button)
        button_layout.addStretch()
        control_layout.addLayout(button_layout)
        
        # 音量控制
        volume_layout = QHBoxLayout()
        self.volume_button = QPushButton()
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_label = QLabel("70%")
        
        self.volume_button.setIcon(self.style().standardIcon(QStyle.SP_MediaVolume))
        self.volume_slider.setMinimum(0)
        self.volume_slider.setMaximum(100)
        self.volume_slider.setValue(70)
        
        self.volume_button.setStyleSheet("""
            QPushButton {
                border: none;
                background-color: transparent;
                color: #666;
            }
            QPushButton:hover { color: #4a7abc; }
        """)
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
                border-radius: 5px;
            }
        """)
        self.volume_label.setFont(QFont("SimHei", 9))
        self.volume_label.setStyleSheet("color: #888; min-width: 30px; text-align: right;")
        
        volume_layout.addStretch()
        volume_layout.addWidget(self.volume_button)
        volume_layout.addWidget(self.volume_slider, 1)
        volume_layout.addWidget(self.volume_label)
        volume_layout.addStretch()
        
        self.volume_slider.valueChanged.connect(lambda v: self.volume_label.setText(f"{v}%"))
        control_layout.addLayout(volume_layout)
        
        layout.addWidget(control_frame)
    
    def create_status_bar(self):
        """创建状态栏"""
        status_frame = QFrame()
        status_frame.setStyleSheet("background-color: #f8f9fa; height: 35px; border-top: 1px solid #e0e0e0;")
        status_layout = QHBoxLayout(status_frame)
        
        self.status_label = QLabel("就绪")
        version_label = QLabel("v1.0.0")
        
        self.status_label.setFont(QFont("SimHei", 9))
        version_label.setFont(QFont("SimHei", 9))
        self.status_label.setStyleSheet("color: #888;")
        version_label.setStyleSheet("color: #aaa;")
        
        status_layout.addWidget(self.status_label)
        status_layout.addStretch()
        status_layout.addWidget(version_label)
        self.main_layout.addWidget(status_frame)
    
    def load_radio_stations(self):
        """加载电台列表"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    self.radio_stations = json.load(f)
                logging.info(f"从配置文件加载了 {len(self.radio_stations)} 个电台")
                self.status_label.setText(f"从配置文件加载了 {len(self.radio_stations)} 个电台")
                self._update_radio_list()
                threading.Thread(target=self._check_for_updates).start()
            else:
                logging.info("配置文件不存在，从网络加载电台列表")
                self.status_label.setText("正在从网络加载电台列表...")
                threading.Thread(target=self._fetch_radio_stations_async).start()
        except Exception as e:
            logging.error(f"加载电台列表失败: {str(e)}")
            self.status_label.setText(f"配置文件加载失败: {str(e)}")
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
            url = "https://de1.api.radio-browser.info/json/stations/topvote/100"
            logging.info(f"请求电台列表: {url}")
            start_time = time.time()
            
            response = requests.get(url)
            elapsed = time.time() - start_time
            logging.info(f"请求完成，耗时: {elapsed:.2f}秒，状态码: {response.status_code}")
            
            if response.status_code == 200:
                stations = json.loads(response.text)
                logging.info(f"加载 {len(stations)} 个电台")
                if stations:
                    for i, s in enumerate(stations[:5]):
                        logging.info(f"  电台{i+1}: {s.get('name')}, URL: {s.get('url')}")
                return stations
            else:
                error_msg = f"网络请求失败: HTTP {response.status_code}"
                logging.error(error_msg)
                try:
                    logging.error(f"响应内容: {response.json()}")
                except:
                    logging.error(f"响应内容: {response.text[:500]}...")
                raise Exception(error_msg)
        except Exception as e:
            logging.error(f"获取电台列表失败: {str(e)}")
            raise
    
    def _on_radio_loaded(self, stations):
        """处理电台加载完成"""
        self.radio_stations = stations
        self.status_label.setText(f"已加载 {len(stations)} 个电台")
        self._update_radio_list()
        self._save_radio_stations()
    
    def _on_radio_error(self, error):
        """处理电台加载错误"""
        self.status_label.setText(f"获取电台列表失败: {error}")
        logging.error(f"获取电台列表失败: {error}")
    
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
        """检查电台列表更新"""
        try:
            url = "https://de1.api.radio-browser.info/json/stations/search?limit=1&order=lastchangetime&reverse=true"
            response = requests.get(url)
            if response.status_code == 200:
                latest = json.loads(response.text)[0]
                latest_time = latest.get("lastchangetime", "")
                if self.radio_stations and self.radio_stations[0].get("lastchangetime", "") < latest_time:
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
        if self.is_playing:
            self.player.stop()
            self.is_playing = False
            
        if station:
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
            logging.warning("用户尝试播放电台，但未选择电台")
            return
        
        logging.info(f"播放电台: {self.current_station.get('name', '未知电台')}")
        self.status_label.setText(f"正在连接到 {self.current_station.get('name', '电台')}...")
        
        # 更新主界面封面
        self._update_main_cover()
        
        # 播放逻辑
        worker = Worker(self._play_radio_thread)
        worker.finished.connect(lambda: logging.info("播放线程完成"))
        worker.error.connect(self._on_play_error)
        thread = threading.Thread(target=worker.run)
        thread.daemon = True
        thread.start()
    
    def _update_main_cover(self):
        """更新主播放界面封面"""
        if not self.current_station:
            return
            
        favicon = self.current_station.get("favicon", "")
        if not favicon:
            # 无封面时显示首字母
            name = self.current_station.get("name", "音乐")
            self.album_cover.setText(name[0].upper())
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
            return
            
        # 从缓存获取封面
        if favicon in self.cover_cache:
            self._set_main_cover(self.cover_cache[favicon])
            return
            
        # 异步加载封面
        worker = Worker(self._download_main_cover, favicon)
        worker.finished.connect(self._set_main_cover)
        worker.error.connect(self._set_default_main_cover)
        thread = threading.Thread(target=worker.run)
        thread.daemon = True
        thread.start()
    
    def _download_main_cover(self, url):
        """下载主界面封面"""
        try:
            logging.info(f"下载主封面: {url}")
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                self.cover_cache[url] = response.content  # 缓存封面
                return response.content
            raise Exception(f"下载失败: HTTP {response.status_code}")
        except Exception as e:
            logging.error(f"下载主封面失败: {str(e)}")
            raise
    
    def _set_main_cover(self, data):
        """设置主界面封面"""
        try:
            if not data:
                self._set_default_main_cover()
                return
                
            pixmap = QPixmap()
            pixmap.loadFromData(data)
            if pixmap.isNull():
                self._set_default_main_cover()
                return
                
            # 调整图片大小
            scaled_pixmap = pixmap.scaled(
                self.album_cover.size(), 
                Qt.KeepAspectRatio, 
                Qt.SmoothTransformation
            )
            self.album_cover.setPixmap(scaled_pixmap)
            self.album_cover.setStyleSheet("border-radius: 90px; border: 5px solid white;")
        except Exception as e:
            logging.error(f"设置主封面失败: {str(e)}")
            self._set_default_main_cover()
    
    def _set_default_main_cover(self):
        """设置主界面默认封面"""
        name = self.current_station.get("name", "音乐")
        self.album_cover.setText(name[0].upper())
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
    
    def _play_radio_thread(self):
        """播放线程"""
        try:
            stream_url = self.current_station.get("url_resolved", self.current_station.get("url"))
            if not stream_url:
                logging.warning(f"电台无播放地址: {self.current_station.get('name')}")
                raise Exception("无法获取播放地址")
            
            # 停止当前播放
            if self.player.get_state() == vlc.State.Playing:
                self.player.stop()
            
            # 创建媒体
            media = self.vlc_instance.media_new(stream_url)
            self.player.set_media(media)
            
            # 设置音频设备和音量
            if self.current_audio_device:
                self.player.audio_output_device_set(None, self.current_audio_device)
            self.player.audio_set_volume(self.volume_slider.value())
            
            # 事件监听
            self._setup_event_listeners()
            
            # 播放
            if self.player.play() == -1:
                error_msg = self._get_vlc_error_message()
                raise Exception(f"播放失败: {error_msg}")
            
            # 等待播放开始
            self._wait_for_playback_start()
            
            # 验证状态
            self.is_playing = True
            QTimer.singleShot(0, self._update_play_ui)
            
            logging.info(f"播放成功: {self.current_station.get('name')}, URL: {stream_url}")
        except Exception as e:
            raise
    
    def _setup_event_listeners(self):
        """设置VLC事件监听"""
        if self.player and self.player.event_manager():
            em = self.player.event_manager()
            try:
                state_changed = vlc.EventType.MediaPlayerStateChanged
            except:
                state_changed = 5
            try:
                error_event = vlc.EventType.MediaPlayerEncounteredError
            except:
                error_event = 10
            em.event_attach(state_changed, self._on_state_changed)
            em.event_attach(error_event, self._on_error)
    
    def _on_state_changed(self, event):
        """VLC状态变化回调"""
        state = self.player.get_state()
        logging.info(f"播放器状态: {state}")
        if state == vlc.State.Ended:
            QTimer.singleShot(0, self.play_next)
    
    def _on_error(self, event):
        """VLC错误回调"""
        error_msg = self._get_vlc_error_message()
        logging.error(f"VLC错误: {error_msg}")
        QTimer.singleShot(0, lambda: self._on_play_error(f"VLC错误: {error_msg}"))
    
    def _wait_for_playback_start(self):
        """等待播放开始"""
        max_attempts = 30
        for i in range(max_attempts):
            state = self.player.get_state()
            if state == vlc.State.Playing:
                return True
            elif state in [vlc.State.Error, vlc.State.Ended]:
                return False
            time.sleep(0.3)
        logging.warning("播放超时，未能开始播放")
        return False
    
    def _on_play_error(self, error):
        """播放错误处理"""
        logging.error(f"播放失败: {error}")
        self.status_label.setText(f"播放失败: {error}")
        if self.current_item_widget:
            self.current_item_widget.set_playing(False)
        self.is_playing = False
        self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
    
    def _update_play_ui(self):
        """更新播放UI"""
        if not self.current_station:
            return
            
        self.album_name.setText(self.current_station.get("name", "未知电台"))
        details = f"{self.current_station.get('country', '')} • {self.current_station.get('language', '')} • {self.current_station.get('codec', '')}"
        self.album_details.setText(details)
        self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))
        self.status_label.setText(f"正在播放: {self.current_station.get('name', '电台')}")
    
    def _get_vlc_error_message(self):
        """获取VLC错误信息"""
        try:
            import ctypes
            libvlc = ctypes.CDLL(self.vlc_instance.libvlc_get_module_description())
            libvlc.libvlc_errmsg.restype = ctypes.c_char_p
            error_msg = libvlc.libvlc_errmsg().decode('utf-8', errors='replace')
            return error_msg if error_msg else "未知错误"
        except Exception as e:
            return f"获取错误信息失败: {str(e)}"
    
    def toggle_play_pause(self):
        """切换播放/暂停"""
        if not self.current_station:
            logging.warning("未选择电台，无法播放")
            return
            
        if self.is_playing:
            logging.info("暂停播放")
            self.player.pause()
            self.is_playing = False
            self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
            self.status_label.setText(f"已暂停: {self.current_station.get('name')}")
            if self.current_item_widget:
                self.current_item_widget.set_playing(False)
        else:
            logging.info("继续播放")
            if self.player.get_state() == vlc.State.Paused:
                self.player.play()
            else:
                self.play_radio(self.current_station)
                return
            self.is_playing = True
            self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))
            self.status_label.setText(f"正在播放: {self.current_station.get('name')}")
            if self.current_item_widget:
                self.current_item_widget.set_playing(True)
    
    def play_previous(self):
        """播放上一个电台"""
        if not self.radio_stations:
            return
            
        if not self.current_station:
            self.play_radio(self.radio_stations[0])
            return
            
        current_index = next((i for i, s in enumerate(self.radio_stations) 
                             if s.get("stationuuid") == self.current_station.get("stationuuid")), -1)
        if current_index >= 0:
            prev_index = (current_index - 1) % len(self.radio_stations)
            self.play_radio(self.radio_stations[prev_index])
    
    def play_next(self):
        """播放下一个电台"""
        if not self.radio_stations:
            return
            
        if not self.current_station:
            self.play_radio(self.radio_stations[0])
            return
            
        current_index = next((i for i, s in enumerate(self.radio_stations) 
                             if s.get("stationuuid") == self.current_station.get("stationuuid")), -1)
        if current_index >= 0:
            next_index = (current_index + 1) % len(self.radio_stations)
            self.play_radio(self.radio_stations[next_index])
    
    def set_volume(self, volume):
        """设置音量"""
        if self.player:
            self.player.audio_set_volume(volume)
            logging.info(f"音量设置为: {volume}%")
            if volume == 0:
                self.volume_button.setIcon(self.style().standardIcon(QStyle.SP_MediaVolumeMuted))
            elif volume < 30:
                self.volume_button.setIcon(self.style().standardIcon(QStyle.SP_MediaVolumeLow))
            elif volume < 70:
                self.volume_button.setIcon(self.style().standardIcon(QStyle.SP_MediaVolumeMedium))
            else:
                self.volume_button.setIcon(self.style().standardIcon(QStyle.SP_MediaVolume))
    
    def toggle_mute(self):
        """切换静音"""
        if self.player:
            is_muted = self.player.audio_get_mute()
            self.player.audio_set_mute(not is_muted)
            logging.info(f"静音状态: {not is_muted}")
            if not is_muted:
                self.volume_button.setIcon(self.style().standardIcon(QStyle.SP_MediaVolumeMuted))
                self.volume_slider.setValue(0)
            else:
                volume = self.player.audio_get_volume()
                self.volume_button.setIcon(self.style().standardIcon(QStyle.SP_MediaVolume))
                self.volume_slider.setValue(volume)
    
    def set_progress(self, value):
        """设置播放进度"""
        if self.player and self.is_playing:
            length = self.player.get_length()
            if length > 0:
                new_time = int(length * value / 1000)
                self.player.set_time(new_time)
                logging.info(f"进度设置为: {value/10}%")
    
    def update_progress(self):
        """更新进度条"""
        if self.player and self.is_playing:
            try:
                position = self.player.get_position()
                if position >= 0:
                    self.progress_bar.setValue(int(position * 1000))
                    
                    current_time = self.player.get_time() // 1000
                    total_time = self.player.get_length() // 1000
                    
                    self.current_time.setText(f"{current_time // 60:02d}:{current_time % 60:02d}")
                    if total_time > 0:
                        self.total_time.setText(f"{total_time // 60:02d}:{total_time % 60:02d}")
            except Exception as e:
                logging.warning(f"更新进度失败: {str(e)}")
    
    def _save_radio_stations(self):
        """保存电台列表"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.radio_stations, f, ensure_ascii=False, indent=2)
            logging.info(f"保存 {len(self.radio_stations)} 个电台到配置文件")
        except Exception as e:
            logging.error(f"保存配置文件失败: {str(e)}")
    
    def closeEvent(self, event):
        """窗口关闭事件"""
        logging.info("应用关闭，释放资源")
        if self.player:
            self.player.stop()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    font = QFont("SimHei")
    app.setFont(font)
    window = InternetRadio()
    window.show()
    sys.exit(app.exec_())