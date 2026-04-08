# -*- coding: utf-8 -*-
"""
sita文件拷贝
拷贝sita备份文件给新的解析程序进行解析
用于测试新的解析程序功能
要求：
1、比如按照目录和目录内部文件顺序从远到近按照顺序进行拷贝
2、从源目录到目标目录不能重复拷贝
3、目标目录如果存在文件就要等待删除后，再拷贝

逻辑说明：
扫描源目录，找出所有符合yyyymmdd格式的日期子目录
对这些目录按日期从早到晚排序(默认只取5天的目录文件)
对于每个日期目录，找出所有符合yyyymmddHHMMSS.txt格式的文件
对这些文件按时间从早到晚排序
按排序后的顺序逐个拷贝文件到目标目录
每次只拷贝一个文件，等待目标文件被删除后再拷贝下一个
date:2025.06.02
use:python3.7.2
by: zhongpt
"""

import os
import shutil
import threading
import time
import configparser
from datetime import datetime, timedelta
from pathlib import Path


class SitaFileCopier:
    def __init__(self, config_file="config.ini"):
        """
        初始化文件拷贝器，从配置文件读取参数

        :param config_file: 配置文件路径
        """
        self.config_file = config_file
        self.config = self.load_config()
        
        # 基础配置
        self.src_base_dir = os.path.normpath(self.config.get("PATHS", "source_base_dir"))
        self.dst_dir = os.path.normpath(self.config.get("PATHS", "destination_dir"))
        self.dst_file = os.path.join(self.dst_dir, self.config.get("PATHS", "destination_filename"))
        
        # 获取程序运行目录
        self.app_dir = os.path.dirname(os.path.abspath(__file__))
        
        # 日志和记录配置 - 使用相对路径（相对于程序运行目录）
        self.log_dir = os.path.join("logs")  # 改为相对路径
        self.record_file = os.path.join(self.log_dir, self.config.get("LOGS", "record_file"))
        self.error_log = os.path.join(self.log_dir, self.config.get("LOGS", "error_log"))
        
        # 其他配置
        self.lock = threading.Lock()
        self.copied_files = set()  # 记录已经拷贝过的文件
        self.days_threshold = self.config.getint("SETTINGS", "days_threshold", fallback=5)
        self.check_interval = self.config.getint("SETTINGS", "check_interval", fallback=5)

        # 确保目录存在
        os.makedirs(self.dst_dir, exist_ok=True)
        os.makedirs(self.log_dir, exist_ok=True)

        # 加载已拷贝文件记录
        self.load_copied_records()

    def load_config(self):
        """加载配置文件"""
        config = configparser.ConfigParser()
        config.read(self.config_file, encoding='utf-8')
        
        # 设置默认值
        if not config.has_section("PATHS"):
            config.add_section("PATHS")
            config.set("PATHS", "source_base_dir", r"D:\source\sitaBackup")
            config.set("PATHS", "destination_dir", r"D:\guanhua\sita\tempDir")
            config.set("PATHS", "destination_filename", "SITA_FEIFEN.txt")
            
        if not config.has_section("LOGS"):
            config.add_section("LOGS")
            config.set("LOGS", "record_file", "copied_files.log")
            config.set("LOGS", "error_log", "error.log")
            
        if not config.has_section("SETTINGS"):
            config.add_section("SETTINGS")
            config.set("SETTINGS", "days_threshold", "5")
            config.set("SETTINGS", "check_interval", "5")
        
        return config

    def load_copied_records(self):
        """加载已拷贝文件记录"""
        if os.path.exists(self.record_file):
            with open(self.record_file, 'r', encoding='utf-8') as f:
                for line in f:
                    if "拷贝文件：" in line:
                        file_path = line.split("拷贝文件：")[1].strip()
                        self.copied_files.add(file_path)

    def save_copied_record(self, file_path):
        """保存已拷贝文件记录"""
        record_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        record_line = f"copy时间：{record_time}  拷贝文件：{file_path}\n"

        with open(self.record_file, 'a', encoding='utf-8') as f:
            f.write(record_line)

    def log_error(self, message):
        """记录错误日志"""
        error_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        error_line = f"{error_time} - {message}\n"

        with open(self.error_log, 'a', encoding='utf-8') as f:
            f.write(error_line)

    def log_info(self, message):
        """记录普通日志"""
        info_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        info_line = f"{info_time} - {message}\n"

        with open(self.record_file, 'a', encoding='utf-8') as f:
            f.write(info_line)

    def get_sorted_files(self):
        """
        获取5天内目录下的所有源文件并按双重时间排序（目录日期从远到近，文件时间从远到新）

        :return: 排序后的文件路径列表
        """
        all_files = []
        today = datetime.now();
        date_threshold = today - timedelta(days=self.days_threshold)
        #print(f"5 天前：{date_threshold}")
        # 1. 首先对目录按日期排序（从远到近）
        date_dirs = []
        for dir_name in os.listdir(self.src_base_dir):
            dir_path = os.path.join(self.src_base_dir, dir_name)
            if os.path.isdir(dir_path) and len(dir_name) == 8 and dir_name.isdigit():
                try:
                    dir_date = datetime.strptime(dir_name, "%Y%m%d")
                    # 只保留5天内的目录
                    if dir_date >= date_threshold:
                        date_dirs.append((dir_date, dir_path))
                except ValueError:
                    continue

        # 按日期从早到晚排序
        date_dirs.sort(key=lambda x: x[0])

        # 2. 对每个目录中的文件按时间排序（从远到近）
        for date, dir_path in date_dirs:
            files_in_dir = []
            for file_name in os.listdir(dir_path):
                if file_name.endswith('.txt') and len(file_name) >= 16 and file_name[:-4].isdigit():
                    try:
                        file_time = datetime.strptime(file_name[:-4], "%Y%m%d%H%M%S")
                        file_path = os.path.join(dir_path, file_name)
                        files_in_dir.append((file_time, file_path))
                    except ValueError:
                        continue

            # 按文件时间从早到晚排序
            files_in_dir.sort(key=lambda x: x[0])
            all_files.extend([fp for (ft, fp) in files_in_dir])

        return all_files

    def wait_until_destination_ready(self):
        """
        等待目标文件被删除（即newCopy.txt不存在）
        """
        while True:
            if not os.path.exists(self.dst_file):
                return
            time.sleep(1)  # 每秒检查一次

    def copy_next_file(self):
        """
        拷贝下一个文件到目标目录
        """
        with self.lock:
            all_files = self.get_sorted_files()
            
            # 检查源文件夹是否已经同步完成
            if not all_files:
                msg = f"源文件夹 {self.src_base_dir} 中没有符合条件的文件需要同步"
                print(msg)
                self.log_info(msg)
                return False

            for file_path in all_files:
                if file_path in self.copied_files:
                    continue

                # 检查目标文件是否存在
                if os.path.exists(self.dst_file):
                    msg = f"目标文件 {self.dst_file} 存在，等待被使用后再同步"
                    print(msg)
                    self.log_info(msg)
                    return False

                self.wait_until_destination_ready()

                # 拷贝文件
                try:
                    shutil.copy2(file_path, self.dst_file)
                    self.copied_files.add(file_path)
                    self.save_copied_record(file_path)
                    print(f"Copied {file_path} to {self.dst_file}")
                    return True
                except Exception as e:
                    error_msg = f"Error copying {file_path}: {e}"
                    print(error_msg)
                    self.log_error(error_msg)
                    return False

            # 所有符合条件的文件都已经被拷贝过
            msg = f"源文件夹 {self.src_base_dir} 中符合条件的文件已全部同步完成"
            print(msg)
            self.log_info(msg)
            return False

    def start(self):
        """
        启动文件拷贝监控
        """
        print("File copier started. Monitoring for new files...")
        print(f"Loaded {len(self.copied_files)} copied file records.")
        print(f"Only processing directories from last {self.days_threshold} days.")
        print(f"Checking for new files every {self.check_interval} seconds.")
        
        while True:
            result = self.copy_next_file()
            if not result:
                print(f"无需同步，等待下一个检查周期 ({self.check_interval} 秒)...")
            time.sleep(self.check_interval)


if __name__ == "__main__":
    # 默认使用当前目录下的config.ini
    config_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.ini")
    
    # 如果不存在配置文件，则创建一个示例配置
    if not os.path.exists(config_file):
        config = configparser.ConfigParser()
        config['PATHS'] = {
            'source_base_dir': r'D:\source\sitaBackup',
            'destination_dir': r'D:\guanhua\sita\tempDir',
            'destination_filename': 'SITA_FEIFEN.txt'
        }
        config['LOGS'] = {
            'record_file': 'copied_files.log',
            'error_log': 'error.log'
        }
        config['SETTINGS'] = {
            'days_threshold': '5',
            'check_interval': '5'
        }
        
        with open(config_file, 'w', encoding='utf-8') as f:
            config.write(f)
        
        print(f"Created example configuration file at: {config_file}")
        print("请根据实际情况修改配置文件中的参数")

    copier = SitaFileCopier(config_file)
    copier.start()