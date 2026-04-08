import os
import shutil
import logging
import time
from datetime import datetime

# 配置日志
def setup_logger(log_file):
    logger = logging.getLogger('file_sync')
    logger.setLevel(logging.INFO)
    
    # 确保日志目录存在
    log_dir = os.path.dirname(log_file)
    os.makedirs(log_dir, exist_ok=True)
    
    # 创建文件处理器
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    
    # 创建格式化器并添加到处理器
    formatter = logging.Formatter('%(asctime)s - %(message)s')
    file_handler.setFormatter(formatter)
    
    # 清除所有处理器并添加文件处理器
    if logger.hasHandlers():
        logger.handlers.clear()
    logger.addHandler(file_handler)
    
    return logger

def get_file_info(file_path):
    """获取文件的基本信息"""
    if not os.path.exists(file_path):
        return None
    return {
        'size': os.path.getsize(file_path),
        'mtime': os.path.getmtime(file_path)
    }

def file_needs_sync(source_file, target_file, log_file):
    """检查文件是否需要同步"""
    # 如果目标文件不存在，需要同步
    if not os.path.exists(target_file):
        return True
    
    # 获取源文件和目标文件的信息
    source_info = get_file_info(source_file)
    target_info = get_file_info(target_file)
    
    # 如果无法获取文件信息，不进行同步
    if not source_info or not target_info:
        return False
    
    # 比较文件大小和修改时间
    return source_info['size'] != target_info['size'] or source_info['mtime'] > target_info['mtime']

def sync_file(source_file, target_dir, log_file):
    """同步单个文件"""
    logger = setup_logger(log_file)
    
    # 确保目标目录存在
    os.makedirs(target_dir, exist_ok=True)
    
    # 构建目标文件路径
    file_name = os.path.basename(source_file)
    target_file = os.path.join(target_dir, file_name)
    
    try:
        # 检查文件是否需要同步
        if not file_needs_sync(source_file, target_file, log_file):
            logger.info(f"文件无需同步: {file_name}")
            return False
        
        # 执行文件拷贝
        shutil.copy2(source_file, target_file)
        
        # 记录同步成功日志
        file_size = os.path.getsize(source_file)
        sync_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        logger.info(f"同步成功 - 文件名: {file_name}, 大小: {file_size} 字节, 时间: {sync_time}")
        return True
    except Exception as e:
        # 记录同步失败日志
        logger.error(f"同步失败 - 文件名: {file_name}, 错误: {str(e)}")
        return False

def sync_periodically(source_file, target_dir, log_file, interval_minutes=5):
    """定期同步文件"""
    interval_seconds = interval_minutes * 60
    logger = setup_logger(log_file)
    
    print(f"开始定期同步文件，间隔时间: {interval_minutes} 分钟")
    logger.info(f"开始定期同步文件，间隔时间: {interval_minutes} 分钟")
    
    try:
        while True:
            print(f"\n检查同步 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            sync_result = sync_file(source_file, target_dir, log_file)
            
            if sync_result:
                print(f"文件 {os.path.basename(source_file)} 同步成功")
            else:
                print(f"文件 {os.path.basename(source_file)} 无需同步或同步失败")
            
            # 等待下一个同步周期
            print(f"下次检查将在 {interval_minutes} 分钟后进行")
            time.sleep(interval_seconds)
            
    except KeyboardInterrupt:
        print("\n程序已被用户中断")
        logger.info("程序已被用户中断")

def main():
    # 配置源文件和目标目录
    source_file = r"d:\source\SITA_FEIFEN.txt"
    target_dir = r"D:/guanhua/sita/tempDir"
    log_file = r"logs/file_sync.log"
    
    # 设置同步间隔时间（分钟）
    sync_interval = 5  # 默认5分钟
    
    # 开始定期同步
    sync_periodically(source_file, target_dir, log_file, sync_interval)

if __name__ == "__main__":
    main()    
