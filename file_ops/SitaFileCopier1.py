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
from datetime import datetime, timedelta


class SitaFileCopier:
    def __init__(self, src_base_dir, dst_dir, record_file="copied_files.log"):
        """
        初始化文件拷贝器

        :param src_base_dir: 源文件基础目录（包含按日期yyyymmdd组织的子目录）
        :param dst_dir: 目标目录（将文件拷贝为SITA_FEIFEN.txt）
        :param record_file: 记录已拷贝文件的日志文件
        """
        self.src_base_dir = os.path.normpath(src_base_dir)
        self.dst_dir = os.path.normpath(dst_dir)
        self.dst_file = os.path.join(self.dst_dir, "SITA_FEIFEN.txt")
        self.record_file = os.path.normpath(record_file)
        self.lock = threading.Lock()
        self.copied_files = set()  # 记录已经拷贝过的文件
        self.days_threshold = 2  # 只处理2天内的目录

        # 确保目标目录存在
        os.makedirs(self.dst_dir, exist_ok=True)

        # 加载已拷贝文件记录
        self.load_copied_records()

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

    def get_sorted_files(self):
        """
        获取5天内目录下的所有源文件并按双重时间排序（目录日期从远到近，文件时间从远到新）

        :return: 排序后的文件路径列表
        """
        all_files = []
        today = datetime.now()
        date_threshold = today - timedelta(days=self.days_threshold)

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
        等待目标文件被删除（即SITA_FEIFEN.txt不存在）
        """
        while True:
            if not os.path.exists(self.dst_file):
                return
            print(f"目标文件 {self.dst_file} 存在，等待下次同步...")
            return False

    def copy_next_file(self):
        """
        拷贝下一个文件到目标目录
        """
        with self.lock:
            all_files = self.get_sorted_files()

            for file_path in all_files:
                if file_path in self.copied_files:
                    continue

                # 检查目标文件是否存在
                if os.path.exists(self.dst_file):
                    print(f"目标文件 {self.dst_file} 存在，等待使用后再拷贝...")
                    return False

                # 拷贝文件
                try:
                    shutil.copy2(file_path, self.dst_file)
                    self.copied_files.add(file_path)
                    self.save_copied_record(file_path)
                    print(f"Copied {file_path} to {self.dst_file}")
                    return True
                except Exception as e:
                    print(f"Error copying {file_path}: {e}")
                    return False

            return False  # 没有新文件可拷贝

    def start(self, interval=5):
        """
        启动文件拷贝监控

        :param interval: 检查间隔（秒）
        """
        print("File copier started. Monitoring for new files...")
        print(f"Loaded {len(self.copied_files)} copied file records.")
        print(f"Only processing directories from last {self.days_threshold} days.")
        while True:
            result = self.copy_next_file()
            if not result:
                print(f"没有可拷贝的文件或目标文件存在，等待{interval}秒后再次检查...")
            time.sleep(interval)


if __name__ == "__main__":
    # 配置源目录和目标目录
    SOURCE_BASE_DIR = r"D:\guanhua\sita and zhx jobs app\sita jpb\sitaBackup"  # 替换为实际的源目录路径
    DESTINATION_DIR = r"D:\guanhua\sita\tempDir"  # 替换为实际的目标目录路径
    RECORD_FILE = r"D:\guanhua\file_sync\logs\copied_files.log"  # 记录文件路径

    copier = SitaFileCopier(SOURCE_BASE_DIR, DESTINATION_DIR, RECORD_FILE)
    copier.start()