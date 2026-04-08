import sys
import os
import requests
import json
import threading
import logging
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QLabel, QLineEdit, QPushButton, QListWidget, QListWidgetItem, 
                            QScrollBar, QSlider, QMessageBox, QFrame, QStyle, QSplitter)
from PyQt5.QtCore import Qt, QUrl, QSize
from PyQt5.QtGui import QFont, QIcon, QPixmap, QPalette, QBrush, QColor, QImage
from PyQt5.QtCore import Qt, QUrl
from PyQt5.QtGui import QFont, QIcon
import vlc

# 配置日志记录
logging.basicConfig(
    filename='radio.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

class InternetRadio(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # 设置窗口属性
        self.setWindowTitle("网络收音机")
        self.setGeometry(100, 100, 800, 600)
        self.setMinimumSize(600, 500)
        
        # 创建VLC实例和播放器
        self.vlc_instance = vlc.Instance()
        self.player = self.vlc_instance.media_player_new()
        
        # 电台数据
        self.radio_stations = []
        self.current_station = None
        self.is_playing = False
        
        # 配置文件路径
        self.config_file = "radioCfg.json"
        
        # 创建中心部件和布局
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout(self.central_widget)
        
        # 创建UI组件
        self.create_widgets()
        
        # 加载电台列表
        logging.info("应用启动，开始加载电台列表")
        self.load_radio_stations()
    
    def create_widgets(self):
        # 顶部标题栏
        title_bar = QWidget()
        title_bar.setStyleSheet("background-color: #4a7abc; color: white; padding: 10px;")
        title_layout = QHBoxLayout(title_bar)
        
        self.title_label = QLabel("网络收音机")
        self.title_label.setFont(QFont("SimHei", 16, QFont.Bold))
        title_layout.addWidget(self.title_label)
        
        title_layout.addStretch()
        
        self.refresh_button = QPushButton("刷新")
        self.refresh_button.setIcon(self.style().standardIcon(QStyle.SP_BrowserReload))
        self.refresh_button.setStyleSheet("background-color: #3a6ab8; color: white; border: none; padding: 5px 10px; border-radius: 4px;")
        self.refresh_button.clicked.connect(self.refresh_radio_list)
        title_layout.addWidget(self.refresh_button)
        
        self.main_layout.addWidget(title_bar)
        
        # 分割器
        splitter = QSplitter(Qt.Horizontal)
        
        # 左侧电台列表区域
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        # 搜索框
        search_frame = QFrame()
        search_frame.setStyleSheet("background-color: #f5f5f5; padding: 8px;")
        search_layout = QHBoxLayout(search_frame)
        search_layout.setContentsMargins(8, 0, 8, 0)
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索电台...")
        self.search_input.setStyleSheet("background-color: white; border-radius: 4px; padding: 5px; border: none;")
        search_layout.addWidget(self.search_input)
        
        self.search_button = QPushButton()
        # self.search_button.setIcon(self.style().standardIcon(QStyle.SP_LineEditClearButton))
        self.search_button.setStyleSheet("border: none; background-color: transparent;")
        self.search_button.clicked.connect(self.search_radios)
        search_layout.addWidget(self.search_button)
        
        left_layout.addWidget(search_frame)
        
        # 电台列表
        self.radio_list = QListWidget()
        self.radio_list.setSpacing(1)
        self.radio_list.setStyleSheet("QListWidget {border: none; background-color: #ffffff;} QListWidget::item {border-bottom: 1px solid #f0f0f0; padding: 8px;} QListWidget::item:selected {background-color: #e8f0fe; color: black;}")
        self.radio_list.itemClicked.connect(self.on_radio_item_clicked)
        
        left_layout.addWidget(self.radio_list)
        
        splitter.addWidget(left_widget)
        
        # 右侧播放区域
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(10, 10, 10, 10)
        
        # 播放信息
        info_frame = QFrame()
        info_frame.setStyleSheet("background-color: #f9f9f9; border-radius: 8px; padding: 15px;")
        info_layout = QVBoxLayout(info_frame)
        
        self.playing_name = QLabel("")
        self.playing_name.setFont(QFont("SimHei", 16, QFont.Bold))
        self.playing_name.setAlignment(Qt.AlignCenter)
        
        self.playing_details = QLabel("")
        self.playing_details.setFont(QFont("SimHei", 12))
        self.playing_details.setAlignment(Qt.AlignCenter)
        self.playing_details.setStyleSheet("color: #666;")
        
        info_layout.addWidget(self.playing_name)
        info_layout.addWidget(self.playing_details)
        
        right_layout.addWidget(info_frame)
        
        # 进度条
        self.progress_bar = QSlider(Qt.Horizontal)
        self.progress_bar.setRange(0, 1000)
        self.progress_bar.setValue(0)
        self.progress_bar.setStyleSheet("QSlider::groove:horizontal {border: 1px solid #bbb; background: white; height: 10px; border-radius: 4px;} QSlider::handle:horizontal {background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #eee, stop:1 #ccc); border: 1px solid #777; width: 16px; margin: -3px 0; border-radius: 4px;}")
        right_layout.addWidget(self.progress_bar)
        
        # 播放按钮组
        control_layout = QHBoxLayout()
        
        self.prev_button = QPushButton()
        self.prev_button.setIcon(self.style().standardIcon(QStyle.SP_MediaSkipBackward))
        self.prev_button.setFixedSize(40, 40)
        self.prev_button.setStyleSheet("border-radius: 20px;")
        self.prev_button.clicked.connect(self.play_previous)
        
        self.play_pause_button = QPushButton()
        self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        self.play_pause_button.setFixedSize(60, 60)
        self.play_pause_button.setStyleSheet("border-radius: 30px; background-color: #4a7abc; color: white;")
        self.play_pause_button.clicked.connect(self.toggle_play_pause)
        
        self.next_button = QPushButton()
        self.next_button.setIcon(self.style().standardIcon(QStyle.SP_MediaSkipForward))
        self.next_button.setFixedSize(40, 40)
        self.next_button.setStyleSheet("border-radius: 20px;")
        self.next_button.clicked.connect(self.play_next)
        
        control_layout.addStretch()
        control_layout.addWidget(self.prev_button)
        control_layout.addWidget(self.play_pause_button)
        control_layout.addWidget(self.next_button)
        control_layout.addStretch()
        
        right_layout.addLayout(control_layout)
        
        # 音量控制
        volume_layout = QHBoxLayout()
        
        volume_label = QLabel("音量:")
        volume_label.setFont(QFont("SimHei", 12))
        
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setMinimum(0)
        self.volume_slider.setMaximum(100)
        self.volume_slider.setValue(70)  # 默认音量70%
        self.volume_slider.valueChanged.connect(self.set_volume)
        
        volume_layout.addWidget(volume_label)
        volume_layout.addWidget(self.volume_slider)
        
        right_layout.addLayout(volume_layout)
        
        right_layout.addStretch()
        
        splitter.addWidget(right_widget)
        
        # 设置分割器初始大小
        splitter.setSizes([500, 300])
        
        self.main_layout.addWidget(splitter, 1)
        
        # 底部状态栏
        self.status_bar = self.statusBar()
        self.status_label = QLabel("就绪")
        self.status_bar.addWidget(self.status_label)
    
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
                threading.Thread(target=self._fetch_radio_stations).start()
        except Exception as e:
            logging.error(f"加载电台列表失败: {str(e)}")
            self.status_label.setText(f"配置文件加载失败: {str(e)}")
            self.status_label.setText("正在从网络加载电台列表...")
            threading.Thread(target=self._fetch_radio_stations).start()
    
    def refresh_radio_list(self):
        """刷新电台列表"""
        logging.info("用户请求刷新电台列表")
        self.status_label.setText("正在从网络加载电台列表...")
        threading.Thread(target=self._fetch_radio_stations).start()
    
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
                    reply = QMessageBox.question(
                        self, "更新可用", 
                        "检测到电台列表有更新，是否从网络获取最新电台列表？",
                        QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
                    )
                    if reply == QMessageBox.Yes:
                        logging.info("用户选择更新电台列表")
                        self._fetch_radio_stations()
        except Exception as e:
            logging.error(f"检查更新失败: {str(e)}")
    
    def _fetch_radio_stations(self):
        """从Radio Browser API加载电台列表"""
        try:
            url = "https://de1.api.radio-browser.info/json/stations/search?limit=500&order=clickcount&reverse=true"
            response = requests.get(url)
            
            if response.status_code == 200:
                self.radio_stations = json.loads(response.text)
                logging.info(f"已从网络加载 {len(self.radio_stations)} 个电台")
                self.status_label.setText(f"已从网络加载 {len(self.radio_stations)} 个电台")
                self._update_radio_list()
                
                # 保存到配置文件
                self._save_radio_stations()
            else:
                logging.error(f"加载失败: HTTP {response.status_code}")
                self.status_label.setText(f"加载失败: HTTP {response.status_code}")
                QMessageBox.critical(self, "错误", f"无法获取电台列表: HTTP {response.status_code}")
        except Exception as e:
            logging.error(f"加载失败: {str(e)}")
            self.status_label.setText(f"加载失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"无法获取电台列表: {str(e)}")
    
    def _save_radio_stations(self):
        """保存电台列表到配置文件"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.radio_stations, f, ensure_ascii=False, indent=2)
            logging.info(f"已保存 {len(self.radio_stations)} 个电台到配置文件")
            self.status_label.setText(f"已保存 {len(self.radio_stations)} 个电台到配置文件")
        except Exception as e:
            logging.error(f"配置文件保存失败: {str(e)}")
            self.status_label.setText(f"配置文件保存失败: {str(e)}")
    
    def _update_radio_list(self):
        """更新电台列表显示"""
        self.radio_list.clear()
        
        for station in self.radio_stations:
            item = QListWidgetItem()
            item.setSizeHint(QSize(0, 70))
            
            widget = QWidget()
            layout = QHBoxLayout(widget)
            layout.setContentsMargins(10, 5, 10, 5)
            
            # 电台图标
            icon_label = QLabel()
            icon_label.setFixedSize(50, 50)
            icon_label.setStyleSheet("background-color: #4a7abc; border-radius: 25px; color: white; font-size: 16px; font-weight: bold; text-align: center;")
            icon_label.setAlignment(Qt.AlignCenter)
            name = station.get("name", "")
            if name:
                icon_label.setText(name[0].upper())
            layout.addWidget(icon_label)
            
            # 电台信息
            info_layout = QVBoxLayout()
            info_layout.setContentsMargins(10, 0, 0, 0)
            
            name_label = QLabel(station.get("name", "未知电台"))
            name_label.setFont(QFont("SimHei", 12, QFont.Bold))
            
            meta_layout = QHBoxLayout()
            meta_layout.setContentsMargins(0, 0, 0, 0)
            
            country_label = QLabel(station.get("country", ""))
            country_label.setFont(QFont("SimHei", 9))
            country_label.setStyleSheet("color: #666;")
            
            language_label = QLabel(station.get("language", ""))
            language_label.setFont(QFont("SimHei", 9))
            language_label.setStyleSheet("color: #666;")
            
            codec_label = QLabel(station.get("codec", ""))
            codec_label.setFont(QFont("SimHei", 9))
            codec_label.setStyleSheet("color: #666;")
            
            meta_layout.addWidget(country_label)
            meta_layout.addWidget(QLabel("•"))
            meta_layout.addWidget(language_label)
            meta_layout.addWidget(QLabel("•"))
            meta_layout.addWidget(codec_label)
            
            info_layout.addWidget(name_label)
            info_layout.addLayout(meta_layout)
            
            layout.addLayout(info_layout, 1)
            
            # 播放按钮
            play_button = QPushButton()
            play_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
            play_button.setFixedSize(30, 30)
            play_button.setStyleSheet("border-radius: 15px; background-color: #f0f0f0;")
            play_button.clicked.connect(lambda checked, s=station: self.play_radio(s))
            layout.addWidget(play_button)
            
            self.radio_list.addItem(item)
            self.radio_list.setItemWidget(item, widget)
    
    def search_radios(self):
        """搜索电台"""
        query = self.search_input.text().strip()
        logging.info(f"用户搜索电台: {query}")
        
        if not query:
            self._update_radio_list()  # 如果搜索框为空，显示全部电台
            return
        
        self.status_label.setText(f"搜索 '{query}'...")
        threading.Thread(target=self._search_radio_stations, args=(query,)).start()
    
    def _search_radio_stations(self, query):
        try:
            url = f"https://de1.api.radio-browser.info/json/stations/search?name={query}&limit=100"
            response = requests.get(url)
            
            if response.status_code == 200:
                search_results = json.loads(response.text)
                logging.info(f"搜索 '{query}' 找到 {len(search_results)} 个结果")
                self.status_label.setText(f"找到 {len(search_results)} 个结果")
                
                # 清空现有列表并显示搜索结果
                self.radio_list.clear()
                for station in search_results:
                    item = QListWidgetItem()
                    item.setSizeHint(QSize(0, 70))
                    
                    widget = QWidget()
                    layout = QHBoxLayout(widget)
                    layout.setContentsMargins(10, 5, 10, 5)
                    
                    # 电台图标
                    icon_label = QLabel()
                    icon_label.setFixedSize(50, 50)
                    icon_label.setStyleSheet("background-color: #4a7abc; border-radius: 25px; color: white; font-size: 16px; font-weight: bold; text-align: center;")
                    icon_label.setAlignment(Qt.AlignCenter)
                    name = station.get("name", "")
                    if name:
                        icon_label.setText(name[0].upper())
                    layout.addWidget(icon_label)
                    
                    # 电台信息
                    info_layout = QVBoxLayout()
                    info_layout.setContentsMargins(10, 0, 0, 0)
                    
                    name_label = QLabel(station.get("name", "未知电台"))
                    name_label.setFont(QFont("SimHei", 12, QFont.Bold))
                    
                    meta_layout = QHBoxLayout()
                    meta_layout.setContentsMargins(0, 0, 0, 0)
                    
                    country_label = QLabel(station.get("country", ""))
                    country_label.setFont(QFont("SimHei", 9))
                    country_label.setStyleSheet("color: #666;")
                    
                    language_label = QLabel(station.get("language", ""))
                    language_label.setFont(QFont("SimHei", 9))
                    language_label.setStyleSheet("color: #666;")
                    
                    codec_label = QLabel(station.get("codec", ""))
                    codec_label.setFont(QFont("SimHei", 9))
                    codec_label.setStyleSheet("color: #666;")
                    
                    meta_layout.addWidget(country_label)
                    meta_layout.addWidget(QLabel("•"))
                    meta_layout.addWidget(language_label)
                    meta_layout.addWidget(QLabel("•"))
                    meta_layout.addWidget(codec_label)
                    
                    info_layout.addWidget(name_label)
                    info_layout.addLayout(meta_layout)
                    
                    layout.addLayout(info_layout, 1)
                    
                    # 播放按钮
                    play_button = QPushButton()
                    play_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
                    play_button.setFixedSize(30, 30)
                    play_button.setStyleSheet("border-radius: 15px; background-color: #f0f0f0;")
                    play_button.clicked.connect(lambda checked, s=station: self.play_radio(s))
                    layout.addWidget(play_button)
                    
                    self.radio_list.addItem(item)
                    self.radio_list.setItemWidget(item, widget)
            else:
                logging.error(f"搜索失败: HTTP {response.status_code}")
                self.status_label.setText(f"搜索失败: HTTP {response.status_code}")
                QMessageBox.critical(self, "错误", f"搜索失败: HTTP {response.status_code}")
        except Exception as e:
            logging.error(f"搜索失败: {str(e)}")
            self.status_label.setText(f"搜索失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"搜索失败: {str(e)}")
    
    def on_radio_item_clicked(self, item):
        """列表项点击事件"""
        widget = self.radio_list.itemWidget(item)
        if widget:
            # 获取布局中的电台信息
            info_layout = widget.layout().itemAt(1).layout()
            name_label = info_layout.itemAt(0).widget()
            station_name = name_label.text()
            
            # 查找对应的电台
            station = next(
                (s for s in self.radio_stations if s.get("name") == station_name),
                None
            )
            
            if station:
                self.play_radio(station)
    
    def play_radio(self, station=None):
        """播放指定电台"""
        if station:
            self.current_station = station
        elif not self.current_station:
            QMessageBox.information(self, "提示", "请先选择一个电台")
            return
        
        logging.info(f"用户选择播放电台: {self.current_station.get('name', '未知电台')}")
        self.status_label.setText(f"正在连接到 {self.current_station.get('name', '电台')}...")
        threading.Thread(target=self._play_radio_thread).start()
    
    def _play_radio_thread(self):
        """在后台线程中播放电台"""
        try:
            stream_url = self.current_station.get("url_resolved", self.current_station.get("url"))
            if not stream_url:
                logging.warning(f"无法获取电台播放地址: {self.current_station.get('name', '未知')}")
                self.status_label.setText("无法获取播放地址")
                return
            
            # 停止当前播放
            if self.is_playing:
                self.player.stop()
            
            # 创建新的媒体并播放
            media = self.vlc_instance.media_new(stream_url)
            self.player.set_media(media)
            self.player.audio_set_volume(self.volume_slider.value())
            
            # 异步播放
            self.player.play()
            
            # 更新UI状态
            self.is_playing = True
            self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))
            logging.info(f"正在播放: {self.current_station.get('name', '电台')}")
            self.status_label.setText(f"正在播放: {self.current_station.get('name', '电台')}")
            
            # 更新播放信息
            self.update_playing_info()
        except Exception as e:
            self.is_playing = False
            self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
            logging.error(f"播放失败: {str(e)}, 电台: {self.current_station.get('name', '未知')}")
            self.status_label.setText(f"播放失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"无法播放电台: {str(e)}")
    
    def toggle_play_pause(self):
        """切换播放/暂停状态"""
        if self.is_playing:
            logging.info(f"暂停播放: {self.current_station.get('name', '未知电台')}")
            self.player.pause()
            self.is_playing = False
            self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
            self.status_label.setText(f"已暂停: {self.current_station.get('name', '电台')}")
        elif self.current_station:
            logging.info(f"继续播放: {self.current_station.get('name', '未知电台')}")
            self.player.play()
            self.is_playing = True
            self.play_pause_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))
            self.status_label.setText(f"正在播放: {self.current_station.get('name', '电台')}")
    
    def play_previous(self):
        """播放上一个电台"""
        if not self.radio_stations:
            return
        
        if not self.current_station:
            self.play_radio(self.radio_stations[0])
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
            self.play_radio(self.radio_stations[0])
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
            self.player.audio_set_volume(int(volume))
            logging.info(f"音量调整为: {volume}%")
    
    def update_playing_info(self):
        """更新播放信息显示"""
        if not self.current_station:
            return
        
        self.playing_name.setText(self.current_station.get("name", "未知电台"))
        
        details = []
        country = self.current_station.get("country")
        language = self.current_station.get("language")
        codec = self.current_station.get("codec")
        
        if country:
            details.append(country)
        if language:
            details.append(language)
        if codec:
            details.append(f"{codec}")
        
        self.playing_details.setText(" • ".join(details))

if __name__ == "__main__":
    # 确保中文显示正常
    QApplication.setApplicationName("网络收音机")
    
    app = QApplication(sys.argv)
    
    # 设置全局字体
    font = QFont("SimHei")
    app.setFont(font)
    
    radio = InternetRadio()
    radio.show()
    
    sys.exit(app.exec_())