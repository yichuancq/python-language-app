# -*- coding: utf-8 -*-
"""
数据源文件拷贝
拷贝数据源备份文件给新的解析程序进行解析
sita，zhx1，zhx2 备份文件拷贝到其他目录给后续程序使用
用于测试新的解析程序功能
要求：1、比如按照目录和目录内部文件顺序从远到近按照顺序进行拷贝
2、从源目录到目标目录不能重复拷贝
3、目标目录如果存在文件就要等待删除后，再拷贝

逻辑说明：
扫描源目录，找出所有符合yyyymmdd格式的日期子目录
对这些目录按日期从早到晚排序(根据用户指定的日期范围)
对于每个日期目录，找出所有符合yyyymmddHHMMSS.txt格式的文件
对这些文件按时间从早到晚排序
按排序后的顺序逐个拷贝文件到目标目录
每次只拷贝一个文件，等待目标文件被删除后再拷贝下一个

日志控制：
新增log_retention_days参数设置日志保留天数（默认10天）
在加载记录时自动删除过期记录
当日志文件超过10MB时自动触发滚动
date:2025.06.02
use:python3.7.2
by: zhongpt
"""

import os
import re
import shutil
import threading
import time
from datetime import datetime, timedelta


class DsFileCopier:
    def __init__(self, src_base_dir, dst_dir, start_date_str, end_date_str, record_file="copied_files.log"):
        """
        初始化文件拷贝器

        :param src_base_dir: 源文件基础目录（包含按日期yyyymmdd组织的子目录）
        :param dst_dir: 目标目录（将文件拷贝为newCopy.txt）
        :param start_date_str: 开始日期字符串，格式：yyyymmdd
        :param end_date_str: 结束日期字符串，格式：yyyymmdd
        :param record_file: 记录已拷贝文件的日志文件
        """
        self.src_base_dir = os.path.normpath(src_base_dir)
        self.dst_dir = os.path.normpath(dst_dir)
        self.dst_file = os.path.join(self.dst_dir, "MSG.txt")
        #self.dst_file = os.path.join(self.dst_dir, "newCopy.txt")
        self.record_file = os.path.normpath(record_file)
        self.lock = threading.Lock()
        self.copied_files = set()
        self.log_retention_days = 10  # 日志保留天数
        
        # 解析用户指定的日期范围
        self.start_date = datetime.strptime(start_date_str, "%Y%m%d")
        self.end_date = datetime.strptime(end_date_str, "%Y%m%d")
        
        # 验证日期范围
        if self.start_date > self.end_date:
            raise ValueError("开始日期不能晚于结束日期")

        os.makedirs(self.dst_dir, exist_ok=True)
        self.load_copied_records()

    def load_copied_records(self):
        """加载并清理过期的记录文件"""
        if os.path.exists(self.record_file):
            # 读取并过滤过期记录
            current_time = datetime.now()
            threshold = current_time - timedelta(days=self.log_retention_days)
            valid_records = []

            with open(self.record_file, 'r', encoding='utf-8') as f:
                for line in f:
                    if "copy时间：" in line and "拷贝文件：" in line:
                        try:
                            time_str = line.split("copy时间：")[1].split(" ")[0]
                            record_time = datetime.strptime(time_str, "%Y-%m-%d")
                            if record_time >= threshold:
                                valid_records.append(line)
                                file_path = line.split("拷贝文件：")[1].strip()
                                self.copied_files.add(file_path)
                        except ValueError:
                            continue

            # 重写记录文件，只保留有效记录
            with open(self.record_file, 'w', encoding='utf-8') as f:
                f.writelines(valid_records)

    def save_copied_record(self, file_path):
        """保存记录并检查是否需要滚动删除"""
        record_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        record_line = f"copy时间：{record_time}  拷贝文件：{file_path}\n"

        with open(self.record_file, 'a', encoding='utf-8') as f:
            f.write(record_line)

        # 定期检查日志文件大小
        if os.path.getsize(self.record_file) > 10 * 1024 * 1024:  # 10MB
            self.rotate_log_file()

    def rotate_log_file(self):
        """滚动日志文件"""
        print("Rotating log file...")
        try:
            # 创建带时间戳的备份文件
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = f"{self.record_file}.{timestamp}.bak"
            shutil.copy2(self.record_file, backup_file)

            # 重新加载记录，自动清理旧记录
            self.copied_files.clear()
            self.load_copied_records()

            print(f"Log file rotated. Backup created at {backup_file}")
        except Exception as e:
            print(f"Error rotating log file: {e}")

    def get_sorted_files(self):
        """
        获取指定日期范围内目录下的所有源文件并按双重时间排序（目录日期从远到近，文件时间从远到新）
        使用正则表达式提取文件名中的时间戳，支持各种前缀格式

        :return: 排序后的文件路径列表
        """
        all_files = []

        # 1. 首先对目录按日期排序（从远到近）
        date_dirs = []
        for dir_name in os.listdir(self.src_base_dir):
            dir_path = os.path.join(self.src_base_dir, dir_name)
            if os.path.isdir(dir_path) and len(dir_name) == 8 and dir_name.isdigit():
                try:
                    dir_date = datetime.strptime(dir_name, "%Y%m%d")
                    # 只保留指定日期范围内的目录
                    if self.start_date <= dir_date <= self.end_date:
                        date_dirs.append((dir_date, dir_path))
                except ValueError:
                    continue

        # 按日期从早到晚排序
        date_dirs.sort(key=lambda x: x[0])

        # 2. 对每个目录中的文件按时间排序（从远到近）
        for date, dir_path in date_dirs:
            files_in_dir = []
            for file_name in os.listdir(dir_path):
                if not file_name.endswith('.txt'):
                    continue

                # 使用统一的 extract_timestamp 方法提取时间
                file_time = self.extract_timestamp(file_name)
                if file_time:
                    file_path = os.path.join(dir_path, file_name)
                    files_in_dir.append((file_time, file_path))

            # 按文件时间从早到晚排序
            files_in_dir.sort(key=lambda x: x[0])
            all_files.extend([fp for (ft, fp) in files_in_dir])

        return all_files

    def extract_timestamp(self, filename):
        """
        从文件名中提取时间戳，支持格式：
        - yyyymmddHHMMSS.txt
        - prefix_yyyymmddHHMMSS.txt
        - any_prefix_yyyymmddHHMMSS_suffix.txt
        """
        # 匹配14位连续数字（时间戳），前后可以有其他字符
        timestamp_match = re.search(r'(\d{14})', filename)
        if timestamp_match:
            try:
                return datetime.strptime(timestamp_match.group(1), "%Y%m%d%H%M%S")
            except ValueError:
                return None
        return None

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

            for file_path in all_files:
                if file_path in self.copied_files:
                    continue

                self.wait_until_destination_ready()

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
        print(f"Processing directories from {self.start_date.strftime('%Y%m%d')} to {self.end_date.strftime('%Y%m%d')}")
        while True:
            self.copy_next_file()
            time.sleep(interval)


if __name__ == "__main__":
    # 配置源目录和目标目录
    SOURCE_BASE_DIR = r"D:\source\zhx1"  # 替换为实际的源目录路径
    DESTINATION_DIR = r"D:\guanhua\zhx\zhx1\tempDir"  # 替换为实际的目标目录路径
    RECORD_FILE = r"D:\guanhua\zhx\zhx1\logs\copied_files.log"  # 记录文件路径

    # SOURCE_BASE_DIR = r"D:\guanhua\zhx\zhx1\backup"  # 替换为实际的源目录路径
    # DESTINATION_DIR = r"E:\guanhua\zhx\zhx1\tempDir"  # 替换为实际的目标目录路径
    # RECORD_FILE = r"E:\guanhua\zhx\zhx1\logs\copied_files.log"  # 记录文件路径
    
    # 配置自定义日期范围
    START_DATE = "20250501"  # 开始日期，格式：yyyymmdd
    END_DATE = "20250625"    # 结束日期，格式：yyyymmdd

    copier = DsFileCopier(SOURCE_BASE_DIR, DESTINATION_DIR, START_DATE, END_DATE, RECORD_FILE)
    copier.start()