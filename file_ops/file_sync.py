import os
import shutil
import json
import logging
from datetime import datetime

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
    with open('sync_history.json', 'w', encoding='utf-8') as f:
        json.dump(history, f, ensure_ascii=False, indent=2)

def is_file_synchronized(file_path, file_size, history):
    """检查文件是否已同步"""
    file_hash = f"{os.path.basename(os.path.dirname(file_path))}_{os.path.getmtime(file_path)}"
    for entry in history:
        if entry.get('hash') == file_hash and entry.get('size') == file_size:
            return True
    return False

def sync_files(source_dir, target_dir, target_file_name):
    """同步文件从源目录到目标目录"""
    logger = setup_logger()
    history = get_sync_history()
    synced_count = 0
    skipped_count = 0
    
    # 检查目标目录是否存在，不存在则创建
    if not os.path.exists(target_dir):
        os.makedirs(target_dir)
        logging.info(f"创建目标目录: {target_dir}")
    
    # 获取所有源文件夹
    source_folders = [f for f in os.listdir(source_dir) if os.path.isdir(os.path.join(source_dir, f))]
    
    for folder in source_folders:
        folder_path = os.path.join(source_dir, folder)
        # 获取文件夹下的所有txt文件
        txt_files = [f for f in os.listdir(folder_path) if f.endswith('.txt') and os.path.isfile(os.path.join(folder_path, f))]
        
        for txt_file in txt_files:
            source_file_path = os.path.join(folder_path, txt_file)
            file_size = os.path.getsize(source_file_path)
            
            # 检查文件是否已同步
            if is_file_synchronized(source_file_path, file_size, history):
                logging.info(f"跳过已同步文件: {source_file_path}")
                skipped_count += 1
                continue
            
            target_file_path = os.path.join(target_dir, target_file_name)
            
            # 检查目标文件是否存在
            if os.path.exists(target_file_path):
                logging.warning(f"目标文件已存在，跳过同步: {target_file_path}")
                skipped_count += 1
                continue
            
            try:
                # 执行文件拷贝
                shutil.copy2(source_file_path, target_file_path)
                sync_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                
                # 记录同步历史
                file_hash = f"{folder}_{os.path.getmtime(source_file_path)}"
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
    SOURCE_DIR = r"D:\source"
    TARGET_DIR = r"D:\guanhua\sita\tempDir"
    TARGET_FILE_NAME = "SITA_FEIFEN.txt"
    
    print("开始文件同步...")
    synced, skipped = sync_files(SOURCE_DIR, TARGET_DIR, TARGET_FILE_NAME)
    print(f"同步完成: 成功 {synced} 个, 跳过 {skipped} 个")
    print(f"详细日志请查看: sync_details.log")    