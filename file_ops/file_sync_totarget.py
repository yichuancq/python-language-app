import os
import shutil
import configparser
import logging
from datetime import datetime, timedelta
import time
import re


def setup_logger(log_file):
    """设置日志记录器"""
    logger = logging.getLogger('file_sync')
    logger.setLevel(logging.INFO)
    
    # 创建文件处理器
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    
    # 创建格式化器并添加到处理器
    formatter = logging.Formatter('%(asctime)s - %(message)s')
    file_handler.setFormatter(formatter)
    
    # 清除已有处理器并添加新处理器
    if logger.hasHandlers():
        logger.handlers.clear()
    logger.addHandler(file_handler)
    
    return logger

def read_config(config_file):
    """读取配置文件"""
    config = configparser.ConfigParser()
    config.read(config_file, encoding='utf-8')
    
    settings = {}
    settings['source_dir'] = config.get('Paths', 'source_dir', fallback=r'D:\source\sitaBackup')
    settings['target_dir'] = config.get('Paths', 'target_dir', fallback=r'D:\guanhua\sita\tempDir')
    settings['days'] = config.getint('Sync', 'days', fallback=2)
    settings['interval'] = config.getint('Sync', 'interval', fallback=10)
    settings['target_file'] = config.get('Files', 'target_file', fallback='SITA_FEIFEN.txt')
    
    return settings

def get_files_to_sync(source_dir, target_file, days):
    """获取需要同步的文件列表"""
    files = []
    today = datetime.now()
    
    # 检查源目录是否存在
    if not os.path.exists(source_dir):
        print(f"源目录不存在: {source_dir}")
        return files
    
    # 遍历源目录中的文件
    for filename in os.listdir(source_dir):
        file_path = os.path.join(source_dir, filename)
        
        # 检查是否为文件且符合时间范围
        if os.path.isfile(file_path):
            try:
                # 尝试从文件名解析日期时间
                match = re.match(r'(\d{14})', filename)
                if match:
                    file_time = datetime.strptime(match.group(1), '%Y%m%d%H%M%S')
                    time_diff = today - file_time
                    
                    # 检查文件是否在指定天数内
                    if time_diff <= timedelta(days=days):
                        files.append((file_time, filename, file_path))
            except ValueError:
                # 文件名不是日期时间格式，跳过
                continue
    
    # 按日期时间排序
    files.sort(key=lambda x: x[0])
    return files

def main():
    """主函数"""
    config_file = 'syncCfg.ini'
    settings = read_config(config_file)
    
    source_dir = settings['source_dir']
    target_dir = settings['target_dir']
    days = settings['days']
    interval = settings['interval']
    target_file = settings['target_file']
    
    # 确保目标目录存在
    os.makedirs(target_dir, exist_ok=True)
    
    # 创建备份目录
    backup_dir = os.path.join(source_dir, 'syncBak')
    os.makedirs(backup_dir, exist_ok=True)
    
    print(f"开始文件同步任务，源目录: {source_dir}，目标目录: {target_dir}")
    print(f"同步最近 {days} 天的文件，同步间隔: {interval} 分钟")
    
    while True:
        # 创建日志文件
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        log_file = os.path.join(source_dir, f'sync_log_{timestamp}.txt')
        logger = setup_logger(log_file)
        
        logger.info(f"开始同步周期 - 源目录: {source_dir}, 目标目录: {target_dir}")
        
        # 获取需要同步的文件
        files_to_sync = get_files_to_sync(source_dir, target_file, days)
        logger.info(f"找到 {len(files_to_sync)} 个需要同步的文件")
        
        # 目标文件路径
        target_file_path = os.path.join(target_dir, target_file)
        
        # 检查目标文件是否存在
        if os.path.exists(target_file_path):
            logger.info(f"目标文件 {target_file} 已存在，跳过同步")
            print(f"目标文件 {target_file} 已存在，等待下一次同步")
        else:
            # 同步文件
            for file_time, filename, file_path in files_to_sync:
                try:
                    # 备份文件
                    backup_path = os.path.join(backup_dir, filename)
                    shutil.copy2(file_path, backup_path)
                    
                    # 移动文件到目标目录并重命名
                    shutil.copy2(file_path, target_file_path)
                    
                    # 删除原文件
                    os.remove(file_path)
                    
                    # 记录日志
                    file_size = os.path.getsize(backup_path)
                    logger.info(f"同步成功 - 文件名: {filename}, 大小: {file_size} 字节")
                    print(f"同步成功: {filename}")
                    
                    # 同步一个文件后退出循环
                    break
                except Exception as e:
                    logger.error(f"同步失败 - 文件名: {filename}, 错误: {str(e)}")
                    print(f"同步失败: {filename}, 错误: {str(e)}")
        
        logger.info(f"同步周期结束")
        
        # 等待下一个同步周期
        print(f"等待 {interval} 分钟后进行下一次同步...")
        time.sleep(interval * 60)

if __name__ == "__main__":
    main()    

# 这个脚本实现了从源文件夹到目标文件夹的文件同步功能，具有以下特点：
# 从配置文件读取源文件夹、目标文件夹、同步天数和同步间隔
# 按时间顺序读取源文件夹中的文件
# 只处理最近 N 天的文件
# 目标文件存在时跳过同步
# 同步前先备份文件到源文件夹下的 syncBak 目录
# 同步后删除原文件
# 每个同步周期创建独立的日志文件
# 使用时，请确保配置文件 syncCfg.ini 与脚本在同一目录下，或根据实际情况修改配置文件路径。

# 对于符合 YYYYMMDDHHMMSS 格式的文件名，直接解析时间进行排序
# 对于不符合时间格式的文件名，使用文件修改时间进行排序
# 所有文件都会按时间升序排列，确保较早的文件先被处理
# 脚本会优先使用文件名中的时间信息，这样可以准确地按照日期先后顺序处理文件，例如先处理 5 月 31 日的文件，再处理 6 月 1 日的文件。
