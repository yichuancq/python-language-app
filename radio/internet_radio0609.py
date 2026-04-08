import sys
import json
import requests
import time
import random
import os
import subprocess
from PyQt5.QtWidgets import (QApplication, QMainWindow, QPushButton, QVBoxLayout, 
                            QHBoxLayout, QLabel, QListWidget, QWidget, QSlider, 
                            QStyle, QLineEdit, QComboBox, QGroupBox, QFormLayout,
                            QMessageBox, QSplitter)
from PyQt5.QtCore import Qt, QUrl, QThread, pyqtSignal, QSize
from PyQt5.QtGui import QIcon, QPalette, QColor, QFont

class StationFetcher(QThread):
    stations_fetched = pyqtSignal(list)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, config_file_path=None):
        super().__init__()
        self.config_file_path = config_file_path
    
    def run(self):
        try:
            if self.config_file_path and os.path.exists(self.config_file_path):
                # 从配置文件加载电台
                with open(self.config_file_path, 'r', encoding='utf-8') as file:
                    stations = json.load(file)
                self.stations_fetched.emit(stations)
            else:
                # 从API获取电台
                url = "https://de1.api.radio-browser.info/json/stations/search?order=clickcount&reverse=true&limit=200"
                response = requests.get(url)
                if response.status_code == 200:
                    stations = json.loads(response.text)
                    self.stations_fetched.emit(stations)
                else:
                    self.error_occurred.emit(f"HTTP错误: {response.status_code}")
        except Exception as e:
            self.error_occurred.emit(f"获取电台列表时出错: {str(e)}")

class InternetRadio(QMainWindow):
    def __init__(self, config_file_path=None):
        super().__init__()
        
        # 设置中文字体
        font = QFont()
        font.setFamily("SimHei")
        font.setPointSize(10)
        self.setFont(font)
        
        self.setWindowTitle("网络收音机 (VLC播放)")
        self.setMinimumSize(800, 600)
        
        # 配置文件路径
        self.config_file_path = config_file_path
        
        # 电台列表
        self.stations = []
        self.current_station_index = -1
        self.current_process = None
        
        # 创建UI
        self.setup_ui()
        
        # 获取电台列表
        self.fetch_stations()
        
    def setup_ui(self):
        # 创建主布局
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # 顶部标题
        title_label = QLabel("网络收音机")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 24px; font-weight: bold; margin: 10px 0;")
        main_layout.addWidget(title_label)
        
        # 分割器
        splitter = QSplitter(Qt.Vertical)
        
        # 电台信息面板
        info_group = QGroupBox("当前电台")
        info_layout = QFormLayout()
        
        self.station_name_label = QLabel("未选择电台")
        self.station_name_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        
        self.station_genre_label = QLabel("类型: -")
        self.station_country_label = QLabel("国家: -")
        self.station_codec_label = QLabel("编码: -")
        self.station_bitrate_label = QLabel("比特率: -")
        
        info_layout.addRow("名称:", self.station_name_label)
        info_layout.addRow("类型:", self.station_genre_label)
        info_layout.addRow("国家:", self.station_country_label)
        info_layout.addRow("编码:", self.station_codec_label)
        info_layout.addRow("比特率:", self.station_bitrate_label)
        
        info_group.setLayout(info_layout)
        splitter.addWidget(info_group)
        
        # 电台列表
        list_group = QGroupBox("电台列表")
        list_layout = QVBoxLayout()
        
        # 搜索框和过滤
        search_layout = QHBoxLayout()
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索电台...")
        self.search_input.textChanged.connect(self.filter_stations)
        
        self.genre_filter = QComboBox()
        self.genre_filter.addItem("所有类型")
        self.genre_filter.currentTextChanged.connect(self.filter_stations)
        
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(self.genre_filter)
        
        self.station_list = QListWidget()
        self.station_list.itemDoubleClicked.connect(self.play_selected_station)
        
        list_layout.addLayout(search_layout)
        list_layout.addWidget(self.station_list)
        
        list_group.setLayout(list_layout)
        splitter.addWidget(list_group)
        
        # 控制按钮
        control_group = QGroupBox("播放控制")
        control_layout = QVBoxLayout()
        
        # 播放控制按钮
        button_layout = QHBoxLayout()
        
        self.prev_button = QPushButton("上一个")
        self.prev_button.setIcon(self.style().standardIcon(QStyle.SP_MediaSkipBackward))
        self.prev_button.clicked.connect(self.play_previous_station)
        
        self.play_button = QPushButton("播放")
        self.play_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        self.play_button.clicked.connect(self.toggle_playback)
        
        self.next_button = QPushButton("下一个")
        self.next_button.setIcon(self.style().standardIcon(QStyle.SP_MediaSkipForward))
        self.next_button.clicked.connect(self.play_next_station)
        
        self.random_button = QPushButton("随机播放")
        self.random_button.setIcon(self.style().standardIcon(QStyle.SP_BrowserReload))
        self.random_button.clicked.connect(self.play_random_station)
        
        button_layout.addWidget(self.prev_button)
        button_layout.addWidget(self.play_button)
        button_layout.addWidget(self.next_button)
        button_layout.addWidget(self.random_button)
        
        # 状态标签
        self.status_label = QLabel("就绪")
        self.status_label.setAlignment(Qt.AlignCenter)
        
        # 播放器信息
        self.player_info_label = QLabel("使用VLC媒体播放器")
        self.player_info_label.setAlignment(Qt.AlignCenter)
        self.player_info_label.setStyleSheet("color: #888; font-size: 10px;")
        
        # 数据源标签
        self.source_label = QLabel("")
        self.source_label.setAlignment(Qt.AlignCenter)
        self.source_label.setStyleSheet("color: #888; font-size: 10px;")
        
        control_layout.addLayout(button_layout)
        control_layout.addWidget(self.status_label)
        control_layout.addWidget(self.player_info_label)
        control_layout.addWidget(self.source_label)
        
        control_group.setLayout(control_layout)
        splitter.addWidget(control_group)
        
        # 添加分割器到主布局
        main_layout.addWidget(splitter)
        
        # 设置分割器初始大小
        splitter.setSizes([100, 300, 100])
    
    def fetch_stations(self):
        self.status_label.setText("正在获取电台列表...")
        self.fetcher = StationFetcher(self.config_file_path)
        self.fetcher.stations_fetched.connect(self.populate_stations)
        self.fetcher.error_occurred.connect(self.show_error)
        self.fetcher.start()
    
    def populate_stations(self, stations):
        self.stations = stations
        self.station_list.clear()
        
        # 收集所有流派
        genres = set()
        for station in stations:
            genre = station.get("tags", "")
            if genre:
                genres.update([g.strip() for g in genre.split(",")])
        
        # 添加流派到过滤下拉框
        self.genre_filter.clear()
        self.genre_filter.addItem("所有类型")
        for genre in sorted(genres):
            self.genre_filter.addItem(genre)
        
        # 填充电台列表
        for station in stations:
            name = station.get("name", "未知电台")
            self.station_list.addItem(name)
        
        # 更新数据源标签
        if self.config_file_path and os.path.exists(self.config_file_path):
            self.source_label.setText(f"数据源: {self.config_file_path}")
        else:
            self.source_label.setText("数据源: 在线API")
        
        self.status_label.setText(f"已加载 {len(stations)} 个电台")
    
    def show_error(self, message):
        self.status_label.setText("加载失败")
        QMessageBox.critical(self, "错误", message)
    
    def filter_stations(self):
        search_text = self.search_input.text().lower()
        selected_genre = self.genre_filter.currentText()
        
        self.station_list.clear()
        
        for station in self.stations:
            name = station.get("name", "").lower()
            tags = station.get("tags", "").lower()
            country = station.get("country", "").lower()
            
            # 检查搜索文本
            if search_text and search_text not in name and search_text not in tags and search_text not in country:
                continue
            
            # 检查流派过滤
            if selected_genre != "所有类型" and selected_genre.lower() not in tags:
                continue
            
            self.station_list.addItem(station.get("name", "未知电台"))
    
    def play_selected_station(self):
        selected_items = self.station_list.selectedItems()
        if not selected_items:
            return
            
        selected_text = selected_items[0].text()
        for i, station in enumerate(self.stations):
            if station.get("name") == selected_text:
                self.current_station_index = i
                self.play_station(i)
                break
    
    def play_station(self, index):
        if 0 <= index < len(self.stations):
            station = self.stations[index]
            url = station.get("url", "")
            
            if not url:
                self.status_label.setText("错误: 无播放URL")
                return
                
            # 更新电台信息显示
            self.station_name_label.setText(station.get("name", "未知电台"))
            self.station_genre_label.setText(f"类型: {station.get('tags', '-')}")
            self.station_country_label.setText(f"国家: {station.get('country', '-')}")
            self.station_codec_label.setText(f"编码: {station.get('codec', '-')}")
            self.station_bitrate_label.setText(f"比特率: {station.get('bitrate', '-')} kbps")
            
            # 停止当前播放
            self.stop_playback()
            
            # 使用VLC播放器打开URL
            try:
                # 检查VLC是否安装
                vlc_path = self.find_vlc_path()
                if not vlc_path:
                    self.status_label.setText("错误: 未找到VLC播放器，请确保已安装并添加到PATH")
                    QMessageBox.warning(self, "播放器未找到", "请安装VLC媒体播放器并确保其可在系统路径中访问。")
                    return
                
                # 使用VLC播放
                self.current_process = subprocess.Popen([vlc_path, url, "--no-video-title-show", "--qt-start-minimized"])
                self.status_label.setText(f"正在使用VLC播放: {station.get('name', '未知电台')}")
                self.play_button.setText("停止")
                self.play_button.setIcon(self.style().standardIcon(QStyle.SP_MediaStop))
            except Exception as e:
                self.status_label.setText(f"播放错误: {str(e)}")
    
    def find_vlc_path(self):
        """查找VLC播放器的可执行文件路径"""
        try:
            # 尝试直接运行vlc命令（假设已在PATH中）
            subprocess.run(["vlc", "--version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
            return "vlc"
        except (subprocess.CalledProcessError, FileNotFoundError):
            # Windows默认安装位置
            if os.name == 'nt':
                common_paths = [
                    r"C:\Program Files\VideoLAN\VLC\vlc.exe",
                    r"C:\Program Files (x86)\VideoLAN\VLC\vlc.exe"
                ]
                for path in common_paths:
                    if os.path.exists(path):
                        return path
            return None
    
    def toggle_playback(self):
        if self.current_process is not None:
            self.stop_playback()
            self.status_label.setText("已停止播放")
            self.play_button.setText("播放")
            self.play_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        else:
            if self.current_station_index >= 0:
                self.play_station(self.current_station_index)
            else:
                self.play_selected_station()
    
    def stop_playback(self):
        if self.current_process is not None:
            try:
                self.current_process.terminate()
                self.current_process.wait(timeout=2)  # 等待2秒让VLC关闭
            except Exception as e:
                print(f"无法终止VLC进程: {str(e)}")
            finally:
                self.current_process = None
    
    def play_previous_station(self):
        if not self.stations:
            return
            
        self.current_station_index = (self.current_station_index - 1) % len(self.stations)
        self.play_station(self.current_station_index)
        self.station_list.setCurrentRow(self.current_station_index)
    
    def play_next_station(self):
        if not self.stations:
            return
            
        self.current_station_index = (self.current_station_index + 1) % len(self.stations)
        self.play_station(self.current_station_index)
        self.station_list.setCurrentRow(self.current_station_index)
    
    def play_random_station(self):
        if not self.stations:
            return
            
        self.current_station_index = random.randint(0, len(self.stations) - 1)
        self.play_station(self.current_station_index)
        self.station_list.setCurrentRow(self.current_station_index)

if __name__ == "__main__":
    # 配置文件路径
    CONFIG_FILE_PATH = r"d:\radioCfg.txt"
    
    # 启用高DPI支持
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    
    app = QApplication(sys.argv)
    
    # 设置应用样式
    app.setStyle("Fusion")
    
    # 设置深色调色板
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
    
    # 设置样式表
    app.setStyleSheet("""
        QToolTip { 
            color: #ffffff; 
            background-color: #2a82da; 
            border: 1px solid white; 
        }
    """)
    
    radio = InternetRadio(CONFIG_FILE_PATH)
    radio.show()
    sys.exit(app.exec_())