import sys
import os
import requests
import json
import threading
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QLabel, QLineEdit, QPushButton, QTreeWidget, QTreeWidgetItem, 
                            QScrollBar, QSlider, QMessageBox, QFrame, QStyle)
from PyQt5.QtCore import Qt, QUrl
from PyQt5.QtGui import QFont, QIcon
import vlc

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
        self.load_radio_stations()
    
    def create_widgets(self):
        # 标题
        title_label = QLabel("网络收音机")
        title_font = QFont("SimHei", 16, QFont.Bold)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        self.main_layout.addWidget(title_label)
        
        # 分割线
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        self.main_layout.addWidget(line)
        
        # 搜索框
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("输入电台名称搜索...")
        self.search_button = QPushButton("搜索")
        # self.search_button.setIcon(self.style().standardIcon(QStyle.SP_LineEditClearButton))
        self.search_button.clicked.connect(self.search_radios)
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(self.search_button)
        self.main_layout.addLayout(search_layout)
        
        # 电台列表
        list_label = QLabel("电台列表")
        list_font = QFont("SimHei", 12, QFont.Bold)
        list_label.setFont(list_font)
        self.main_layout.addWidget(list_label)
        
        self.radio_tree = QTreeWidget()
        self.radio_tree.setColumnCount(4)
        self.radio_tree.setHeaderLabels(["电台名称", "国家", "语言", "编码"])
        self.radio_tree.setSortingEnabled(True)
        self.radio_tree.sortByColumn(0, Qt.AscendingOrder)
        self.radio_tree.itemDoubleClicked.connect(self.play_selected_radio)
        
        # 设置列宽
        self.radio_tree.setColumnWidth(0, 300)
        self.radio_tree.setColumnWidth(1, 120)
        self.radio_tree.setColumnWidth(2, 120)
        self.radio_tree.setColumnWidth(3, 120)
        
        # 添加滚动条
        scrollbar = QScrollBar(Qt.Vertical)
        self.radio_tree.setVerticalScrollBar(scrollbar)
        
        self.main_layout.addWidget(self.radio_tree)
        
        # 控制区域
        control_layout = QHBoxLayout()
        
        # 播放/停止按钮
        self.play_button = QPushButton("播放")
        self.play_button.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        self.play_button.clicked.connect(self.play_radio)
        
        self.stop_button = QPushButton("停止")
        self.stop_button.setIcon(self.style().standardIcon(QStyle.SP_MediaStop))
        self.stop_button.clicked.connect(self.stop_radio)
        self.stop_button.setEnabled(False)
        
        # 音量控制
        volume_label = QLabel("音量:")
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setMinimum(0)
        self.volume_slider.setMaximum(100)
        self.volume_slider.setValue(70)  # 默认音量70%
        self.volume_slider.valueChanged.connect(self.set_volume)
        
        # 状态标签
        self.status_label = QLabel("就绪")
        
        # 添加到控制布局
        control_layout.addWidget(self.play_button)
        control_layout.addWidget(self.stop_button)
        control_layout.addWidget(volume_label)
        control_layout.addWidget(self.volume_slider)
        control_layout.addStretch()
        control_layout.addWidget(self.status_label)
        
        self.main_layout.addLayout(control_layout)
    
    def load_radio_stations(self):
        """加载电台列表，优先从配置文件加载"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    self.radio_stations = json.load(f)
                self.status_label.setText(f"从配置文件加载了 {len(self.radio_stations)} 个电台")
                self._update_radio_list()
                
                # 检查是否需要更新配置文件
                threading.Thread(target=self._check_for_updates).start()
            except Exception as e:
                self.status_label.setText(f"配置文件加载失败: {str(e)}")
                self.status_label.setText("正在从网络加载电台列表...")
                threading.Thread(target=self._fetch_radio_stations).start()
        else:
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
                        self._fetch_radio_stations()
        except Exception as e:
            # 静默处理更新检查错误
            pass
    
    def _fetch_radio_stations(self):
        """从Radio Browser API加载电台列表"""
        try:
            url = "https://de1.api.radio-browser.info/json/stations/search?limit=500&order=clickcount&reverse=true"
            response = requests.get(url)
            
            if response.status_code == 200:
                self.radio_stations = json.loads(response.text)
                self.status_label.setText(f"已从网络加载 {len(self.radio_stations)} 个电台")
                self._update_radio_list()
                
                # 保存到配置文件
                self._save_radio_stations()
            else:
                self.status_label.setText(f"加载失败: HTTP {response.status_code}")
                QMessageBox.critical(self, "错误", f"无法获取电台列表: HTTP {response.status_code}")
        except Exception as e:
            self.status_label.setText(f"加载失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"无法获取电台列表: {str(e)}")
    
    def _save_radio_stations(self):
        """保存电台列表到配置文件"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.radio_stations, f, ensure_ascii=False, indent=2)
            self.status_label.setText(f"已保存 {len(self.radio_stations)} 个电台到配置文件")
        except Exception as e:
            self.status_label.setText(f"配置文件保存失败: {str(e)}")
    
    def _update_radio_list(self):
        # 清空现有列表
        self.radio_tree.clear()
        
        # 添加电台到列表
        for station in self.radio_stations:
            item = QTreeWidgetItem(self.radio_tree)
            item.setText(0, station.get("name", ""))
            item.setText(1, station.get("country", ""))
            item.setText(2, station.get("language", ""))
            item.setText(3, station.get("codec", ""))
            item.setData(0, Qt.UserRole, station)  # 存储完整的电台数据
    
    def search_radios(self):
        """搜索电台"""
        query = self.search_input.text().strip()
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
                self.status_label.setText(f"找到 {len(search_results)} 个结果")
                
                # 清空现有列表并显示搜索结果
                self.radio_tree.clear()
                for station in search_results:
                    item = QTreeWidgetItem(self.radio_tree)
                    item.setText(0, station.get("name", ""))
                    item.setText(1, station.get("country", ""))
                    item.setText(2, station.get("language", ""))
                    item.setText(3, station.get("codec", ""))
                    item.setData(0, Qt.UserRole, station)
            else:
                self.status_label.setText(f"搜索失败: HTTP {response.status_code}")
                QMessageBox.critical(self, "错误", f"搜索失败: HTTP {response.status_code}")
        except Exception as e:
            self.status_label.setText(f"搜索失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"搜索失败: {str(e)}")
    
    def play_selected_radio(self, item, column):
        """播放选中的电台"""
        if item:
            self.current_station = item.data(0, Qt.UserRole)
            self.play_radio()
    
    def play_radio(self):
        """播放当前选中的电台"""
        if not self.current_station:
            QMessageBox.information(self, "提示", "请先选择一个电台")
            return
        
        self.status_label.setText(f"正在连接到 {self.current_station.get('name', '电台')}...")
        threading.Thread(target=self._play_radio_thread).start()
    
    def _play_radio_thread(self):
        try:
            stream_url = self.current_station.get("url_resolved", self.current_station.get("url"))
            if not stream_url:
                self.status_label.setText("无法获取播放地址")
                return
            
            # 停止当前播放
            if self.is_playing:
                self.player.stop()
            
            # 创建新的媒体并播放
            media = self.vlc_instance.media_new(stream_url)
            self.player.set_media(media)
            self.player.audio_set_volume(self.volume_slider.value())
            self.player.play()
            
            # 更新UI状态
            self.is_playing = True
            self.play_button.setEnabled(False)
            self.stop_button.setEnabled(True)
            self.status_label.setText(f"正在播放: {self.current_station.get('name', '电台')}")
        except Exception as e:
            self.is_playing = False
            self.play_button.setEnabled(True)
            self.stop_button.setEnabled(False)
            self.status_label.setText(f"播放失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"无法播放电台: {str(e)}")
    
    def stop_radio(self):
        """停止播放"""
        if self.is_playing:
            self.player.stop()
            self.is_playing = False
            self.play_button.setEnabled(True)
            self.stop_button.setEnabled(False)
            self.status_label.setText("已停止")
    
    def set_volume(self, volume):
        """设置音量"""
        if self.player:
            self.player.audio_set_volume(int(volume))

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