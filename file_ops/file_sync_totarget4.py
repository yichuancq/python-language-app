import os
import shutil
import time
import datetime
import configparser
import logging
from pathlib import Path

def setup_logger():
    """设置日志记录器"""
    log_dir = "sync_logs"
    os.makedirs(log_dir, exist_ok=True)
    
    timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    log_file = os.path.join(log_dir, f"sync_log_{timestamp}.log")
    
    logger = logging.getLogger('file_sync')
    logger.setLevel(logging.INFO)
    
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    
    formatter = logging.Formatter('%(asctime)s - %(message)s')
    file_handler.setFormatter(formatter)
    
    if logger.hasHandlers():
        logger.handlers.clear()
    logger.addHandler(file_handler)
    
    return logger

def read_config():
    """读取配置文件"""
    config = configparser.ConfigParser()
    config.read('syncCfg.ini', encoding='utf-8')
    
    source_dir = config.get('Paths', 'source_dir')
    target_dir = config.get('Paths', 'target_dir')
    days = config.getint('Sync', 'days', fallback=2)
    interval = config.getint('Sync', 'interval', fallback=10)
    target_file = config.get('Files', 'target_file', fallback='SITA_FEIFEN.txt')
    # 新增：每个文件同步后的休眠时间（秒）
    file_sleep = config.getint('Sync', 'file_sleep', fallback=5)
    
    return source_dir, target_dir, days, interval, target_file, file_sleep

def get_valid_directories(source_dir, days):
    """获取有效的日期目录并按时间排序（从早到晚）"""
    valid_dirs = []
    
    # 从当前日期的前一天开始计算
    today = datetime.datetime.now()
    start_date = today;
    # start_date = today - datetime.timedelta(days=1)
    
    # 获取往前days天的日期列表
    date_list = [(start_date - datetime.timedelta(days=i)).strftime('%Y%m%d') for i in range(days)]
    
    # 检查源目录下的子目录是否在日期列表中
    for subdir in os.listdir(source_dir):
        subdir_path = os.path.join(source_dir, subdir)
        if os.path.isdir(subdir_path) and subdir in date_list:
            try:
                datetime.datetime.strptime(subdir, '%Y%m%d')
                valid_dirs.append((subdir, subdir_path))
            except ValueError:
                continue
    
    # 按日期升序排序（旧日期在前）
    valid_dirs.sort(key=lambda x: x[0])
    return valid_dirs

def process_directory_files(directory, target_dir, target_file, file_sleep, logger):
    """处理单个目录下的所有文件"""
    files_in_dir = []
    
    for filename in os.listdir(directory):
        filepath = os.path.join(directory, filename)
        if os.path.isfile(filepath) and "syncBak" not in filepath:
            try:
                file_time = datetime.datetime.strptime(filename, "%Y%m%d%H%M%S")
                files_in_dir.append((file_time, filepath, filename))
            except ValueError:
                mtime = os.path.getmtime(filepath)
                file_time = datetime.datetime.fromtimestamp(mtime)
                files_in_dir.append((file_time, filepath, filename))
    
    # 对文件排序
    files_in_dir.sort(key=lambda x: x[0])
    
    if not files_in_dir:
        logger.info(f"目录 {directory} 中没有待处理的文件")
        print(f"目录 {directory} 中没有待处理的文件")
        return True
    
    target_filepath = os.path.join(target_dir, target_file)
    
    for file_time, filepath, filename in files_in_dir:
        # 每次处理文件前检查目标文件是否存在
        if check_target_file_exists(target_dir, target_file):
            logger.info(f"目标文件存在: {target_filepath}，跳过当前文件")
            print(f"目标文件存在: {target_filepath}，跳过当前文件")
            return False
        
        try:
            # 1. 同步文件到目标目录
            shutil.copy2(filepath, target_filepath)
            file_size = os.path.getsize(filepath)
            
            print(f"同步文件:")
            print(f"  来源路径: {filepath}")
            print(f"  文件名: {filename}")
            print(f"  目标路径: {target_filepath}")
            logger.info(f"同步成功: {filename} -> {target_filepath}, 大小: {file_size} 字节")
            
            # 2. 备份文件到syncBak目录
            backup_dir = os.path.join(directory, "syncBak")
            os.makedirs(backup_dir, exist_ok=True)
            backup_filepath = os.path.join(backup_dir, filename)
            
            shutil.copy2(filepath, backup_filepath)
            print(f"  备份路径: {backup_filepath}")
            logger.info(f"备份成功: {filename} -> {backup_filepath}") 
            
            # 3. 删除原文件（确保同步和备份都成功后）
            os.remove(filepath)
            logger.info(f"删除原文件: {filepath}")
            
            # 新增：文件同步后休眠指定时间
            print(f"文件同步完成，休眠 {file_sleep} 秒...")
            time.sleep(file_sleep)
            
        except Exception as e:
            logger.error(f"处理失败: {filename}, 错误: {str(e)}")
            print(f"处理失败: {filename}, 错误: {str(e)}")
            return False
    
    return True

def check_target_file_exists(target_dir, target_file):
    """检查目标文件是否存在"""
    target_filepath = os.path.join(target_dir, target_file)
    return os.path.exists(target_filepath)

def sync_files():
    """同步文件主函数"""
    source_dir, target_dir, days, interval, target_file, file_sleep = read_config()
    logger = setup_logger()
    os.makedirs(target_dir, exist_ok=True)
    
    # 先检查目标文件是否存在
    if check_target_file_exists(target_dir, target_file):
        logger.info(f"目标文件存在: {os.path.join(target_dir, target_file)}，等待下一个周期")
        print(f"目标文件存在: {os.path.join(target_dir, target_file)}，等待下一个周期")
        return
    
    logger.info(f"开始同步 - 源目录: {source_dir}, 目标目录: {target_dir}")
    print(f"开始同步 - 源目录: {source_dir}, 目标目录: {target_dir}")
    
    # 获取有效的日期目录
    valid_dirs = get_valid_directories(source_dir, days)
    
    if not valid_dirs:
        logger.info(f"源目录 {source_dir} 下没有符合条件的日期目录")
        print(f"源目录 {source_dir} 下没有符合条件的日期目录")
        return
    
    # 处理每个日期目录
    for date_str, dir_path in valid_dirs:
        logger.info(f"处理日期目录: {dir_path} ({date_str})")
        print(f"\n处理日期目录: {dir_path} ({date_str})")
        
        directory_processed = process_directory_files(dir_path, target_dir, target_file, file_sleep, logger)
        
        if not directory_processed:
            logger.info(f"目录 {dir_path} 未完全处理，等待下一次同步")
            print(f"目录 {dir_path} 未完全处理，等待下一次同步")
            return
        
        # 检查目录是否为空，如果为空则删除
        if not os.listdir(dir_path):
            os.rmdir(dir_path)
            logger.info(f"删除空目录: {dir_path}")
            print(f"删除空目录: {dir_path}")
    
    logger.info("所有目录处理完成")
    print("所有目录处理完成")

if __name__ == "__main__":
    source_dir, target_dir, interval, _, target_file, file_sleep = read_config()
    
    print(f"文件同步服务已启动")
    print(f"源目录: {source_dir}")
    print(f"同步间隔: {interval} 分钟")
    # print(f"文件同步后休眠: {file_sleep} 秒")

    while True:
        try:
            time.sleep(interval * 60)
            print(f"================= start ===========>>>>>")   
            sync_files()
            print(f"\n等待下一个同步周期 ({interval} 分钟)...")
            print(f"================= end ===========>>>>>")

        except KeyboardInterrupt:
            print("\n服务已停止")
            break
        except Exception as e:
            print(f"发生错误: {str(e)}")
            # time.sleep(interval * 60)