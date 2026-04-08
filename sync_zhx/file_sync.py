import os
import shutil
import time
import re
from datetime import datetime
import argparse
import logging

def setup_logging():
    """配置日志记录"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler("file_sync.log"),
            logging.StreamHandler()
        ]
    )

# def parse_arguments():
#     """解析命令行参数"""
#     parser = argparse.ArgumentParser(description='文件同步工具')
#     parser.add_argument('--source', required=True, help='源文件目录')
#     parser.add_argument('--target', required=True, help='目标文件目录')
#     parser.add_argument('--frequency', type=int, default=1, help='同步频率(分钟)，默认1分钟')
#     return parser.parse_args()

def extract_date_from_filename(filename):
    """从文件名中提取日期信息"""
    match = re.search(r'MSG_backup_(\d{8})\.txt', filename)
    if match:
        date_str = match.group(1)
        try:
            return datetime.strptime(date_str, '%Y%m%d')
        except ValueError:
            logging.warning(f"无法解析日期: {filename}")
    return None

def get_sorted_files(source_dir):
    """获取按日期排序的文件列表"""
    files = []
    for filename in os.listdir(source_dir):
        if filename.startswith("MSG_backup_") and filename.endswith(".txt"):
            date = extract_date_from_filename(filename)
            if date:
                files.append((date, os.path.join(source_dir, filename)))
    
    # 按日期升序排序
    files.sort(key=lambda x: x[0])
    return [file_path for _, file_path in files]

def sync_files(source_dir, target_dir):
    """同步文件"""
    if not os.path.exists(source_dir):
        logging.error(f"源目录不存在: {source_dir}")
        return
    
    if not os.path.exists(target_dir):
        os.makedirs(target_dir)
        logging.info(f"创建目标目录: {target_dir}")
    
    target_file = os.path.join(target_dir, "MSG.txt")
    files_to_sync = get_sorted_files(source_dir)
    
    if not files_to_sync:
        logging.info("没有找到需要同步的文件")
        return
    
    latest_source_file = files_to_sync[-1]
    
    if os.path.exists(target_file):
        logging.info("目标文件已存在，下次同步")
        return
    
    try:
        shutil.copy2(latest_source_file, target_file)
        logging.info(f"同步成功: {latest_source_file} -> {target_file}")
    except Exception as e:
        logging.error(f"同步失败: {e}")

def main():
    setup_logging()
    # args = parse_arguments()
    frequency=1 #   同步频率
    SOURCE_BASE_DIR = r"D:\source\zhx1"  # 替换为实际的源目录路径
    DESTINATION_DIR = r"D:\guanhua\zhx\zhx1\tempDir"  # 替换为实际的目标目录路径
    logging.info(f"文件同步工具启动")
    logging.info(f"源目录: {SOURCE_BASE_DIR}")
    logging.info(f"目标目录: {DESTINATION_DIR}")
    logging.info(f"同步频率: {frequency} 分钟")
    
    try:
        while True:
            sync_files(SOURCE_BASE_DIR, DESTINATION_DIR)
            time.sleep(frequency * 60)  # 转换为秒
    except KeyboardInterrupt:
        logging.info("程序已停止")

if __name__ == "__main__":
    main()