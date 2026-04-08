import os
import shutil
import json
import logging
from datetime import datetime
import time
import argparse

# 配置日志
logging.basicConfig(
    filename='file_sync.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

def setup_logger():
    """配置详细的同步日志记录器"""
    logger = logging.getLogger('file_sync_detail')
    if not logger.handlers:
        file_handler = logging.FileHandler('sync_details.log', encoding='utf-8')
        formatter = logging.Formatter('%(asctime)s - %(message)s')
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger

def get_sync_history():
    """获取已同步文件的历史记录"""
    history_file = 'sync_history.json'
    if os.path.exists(history_file):
        with open(history_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_sync_history(history):
    """保存同步历史记录"""
    history_file = 'sync_history.json'
    try:
        # 确保保存历史记录的目录存在
        history_dir = os.path.dirname(history_file)
        if history_dir and not os.path.exists(history_dir):
            os.makedirs(history_dir)
            
        with open(history_file, 'w', encoding='utf-8') as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
        logging.info("同步历史记录已保存")
    except Exception as e:
        logging.error(f"保存同步历史失败: {str(e)}")

def is_file_synchronized(file_path, file_size, history):
    """检查文件是否已同步"""
    file_hash = f"{os.path.basename(os.path.dirname(file_path))}_{os.path.getmtime(file_path)}"
    for entry in history:
        if entry.get('hash') == file_hash and entry.get('size') == file_size:
            return True
    return False

def find_all_txt_files(root_dir):
    """递归查找目录下的所有txt文件"""
    txt_files = []
    logger = setup_logger()
    
    for dirpath, dirnames, filenames in os.walk(root_dir):
        for filename in filenames:
            if filename.endswith('.txt'):
                full_path = os.path.join(dirpath, filename)
                txt_files.append(full_path)
                logger.info(f"找到TXT文件: {full_path}")
    
    return txt_files

def sync_files(source_dir, target_dir, target_file_name, sleep_minutes=5):
    """同步文件从源目录到目标目录"""
    logger = setup_logger()
    history = get_sync_history()
    synced_count = 0
    skipped_count = 0
    first_run = True  # 标记是否为首次运行
    
    # 检查目标目录是否存在，不存在则创建
    if not os.path.exists(target_dir):
        os.makedirs(target_dir)
        logging.info(f"创建目标目录: {target_dir}")
    
    # 递归查找所有txt文件
    logging.info(f"开始在 {source_dir} 中查找所有TXT文件...")
    all_txt_files = find_all_txt_files(source_dir)
    logging.info(f"找到 {len(all_txt_files)} 个TXT文件")
    
    for source_file_path in all_txt_files:
        file_size = os.path.getsize(source_file_path)
        
        # 检查文件是否已同步
        if is_file_synchronized(source_file_path, file_size, history):
            logging.info(f"跳过已同步文件: {source_file_path}")
            skipped_count += 1
            continue
        
        target_file_path = os.path.join(target_dir, target_file_name)
        
        # 检查目标文件是否存在
        if os.path.exists(target_file_path):
            logging.warning(f"目标文件已存在，等待下一次机会: {target_file_path}")
            skipped_count += 1
            
            # 非首次运行时等待指定时间
            if not first_run:
                logging.info(f"等待 {sleep_minutes} 分钟后继续...")
                time.sleep(sleep_minutes * 60)
            else:
                first_run = False  # 标记首次运行已结束
            continue
        
        try:
            # 执行文件拷贝
            shutil.copy2(source_file_path, target_file_path)
            sync_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            # 记录同步历史
            folder_name = os.path.basename(os.path.dirname(source_file_path))
            file_hash = f"{folder_name}_{os.path.getmtime(source_file_path)}"
            history_entry = {
                'source_path': source_file_path,
                'target_path': target_file_path,
                'size': file_size,
                'sync_time': sync_time,
                'hash': file_hash,
                'success': True
            }
            history.append(history_entry)
            
            # 记录详细日志
            logger.info(f"同步成功: {source_file_path} -> {target_file_path}, 大小: {file_size} 字节")
            synced_count += 1
            logging.info(f"成功同步文件: {source_file_path}")
            
            # 首次运行不休眠，之后每次同步后休眠
            if not first_run:
                logging.info(f"等待 {sleep_minutes} 分钟后处理下一个文件...")
                time.sleep(sleep_minutes * 60)
            else:
                first_run = False  # 标记首次运行已结束
            
        except Exception as e:
            logging.error(f"同步失败: {source_file_path}, 错误: {str(e)}")
            # 记录失败日志
            history_entry = {
                'source_path': source_file_path,
                'target_path': target_file_path,
                'size': file_size,
                'sync_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'error': str(e),
                'success': False
            }
            history.append(history_entry)
    
    # 保存同步历史
    save_sync_history(history)
    
    logging.info(f"同步完成: 成功 {synced_count} 个, 跳过 {skipped_count} 个")
    return synced_count, skipped_count

if __name__ == "__main__":
    # 解析命令行参数
    parser = argparse.ArgumentParser(description='文件同步工具')
    parser.add_argument('--source', default=r"D:\source", help='源目录路径')
    parser.add_argument('--target', default=r"D:\guanhua\sita\tempDir", help='目标目录路径')
    parser.add_argument('--filename', default="SITA_FEIFEN.txt", help='目标文件名')
    parser.add_argument('--sleep', type=int, default=1, help='每次同步后的休眠时间(分钟)')
    
    args = parser.parse_args()
    
    print(f"开始文件同步... (休眠时间: {args.sleep} 分钟)")
    synced, skipped = sync_files(args.source, args.target, args.filename, args.sleep)
    print(f"同步完成: 成功 {synced} 个, 跳过 {skipped} 个")
    print(f"详细日志请查看: sync_details.log")        