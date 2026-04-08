import os
import time
import shutil
import logging
from datetime import datetime
import threading

# 配置变量
SOURCE_DIR = r"D:\guanhua\zhx\zhx1\merge"
TARGET_DIR = r"D:\guanhua\zhx\zhx1\target"
TARGET_FILENAME = "MSG.txt"
SYNC_INTERVAL = 5  # 秒

# 配置日志
logging.basicConfig(
    filename='file_sync.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def get_sorted_date_folders():
    """获取按日期排序的文件夹列表"""
    folders = []
    try:
        for item in os.listdir(SOURCE_DIR):
            item_path = os.path.join(SOURCE_DIR, item)
            if os.path.isdir(item_path):
                try:
                    # 尝试将文件夹名称转换为日期
                    datetime.strptime(item, "%Y%m%d")
                    folders.append(item_path)
                except ValueError:
                    # 不是日期格式的文件夹，跳过
                    continue
        # 按日期排序
        folders.sort(key=lambda x: os.path.basename(x))
    except Exception as e:
        logging.error(f"获取源目录中的文件夹时出错: {e}")
    return folders

def check_target_file_exists():
    """检查目标文件是否存在"""
    target_file_path = os.path.join(TARGET_DIR, TARGET_FILENAME)
    return os.path.exists(target_file_path)

def sync_files():
    """同步文件的主函数"""
    try:
        logging.info("开始同步...")
        
        # 确保目标目录存在
        os.makedirs(TARGET_DIR, exist_ok=True)
        
        # 检查目标文件是否存在，存在则跳过本次同步
        if check_target_file_exists():
            logging.info(f"目标文件 {TARGET_FILENAME} 已存在，跳过本次同步")
            print(f"目标文件 {TARGET_FILENAME} 已存在，跳过本次同步")
            return
        
        # 获取按日期排序的文件夹
        date_folders = get_sorted_date_folders()
        if not date_folders:
            logging.info("未找到符合条件的日期文件夹")
            print("未找到符合条件的日期文件夹")
            return
        
        # 遍历每个日期文件夹及其子目录中的文件
        synced_files_count = 0
        for folder in date_folders:
            # 获取当前日期文件夹中的所有文件（按修改时间排序）
            folder_files = []
            for root, _, files in os.walk(folder):
                for file in files:
                    file_path = os.path.join(root, file)
                    folder_files.append(file_path)
            
            # 按文件修改时间排序（升序）
            folder_files.sort(key=lambda x: os.path.getmtime(x))
            
            # 逐个同步文件
            for file_path in folder_files:
                # 每次处理前再次检查目标文件是否存在
                if check_target_file_exists():
                    logging.info(f"发现目标文件 {TARGET_FILENAME} 已存在，终止当前同步")
                    print(f"发现目标文件 {TARGET_FILENAME} 已存在，终止当前同步")
                    return
                
                target_file_path = os.path.join(TARGET_DIR, TARGET_FILENAME)
                
                try:
                    # 直接拷贝文件到目标文件
                    shutil.copy2(file_path, target_file_path)
                    
                    synced_files_count += 1
                    logging.info(f"已同步: {file_path} -> {target_file_path}")
                    print(f"已同步: {file_path} -> {target_file_path}")
                    
                    # 文件同步成功后等待指定间隔再处理下一个
                    time.sleep(SYNC_INTERVAL)
                    
                except Exception as e:
                    logging.error(f"同步文件 {file_path} 时出错: {e}")
                    print(f"同步文件 {file_path} 时出错: {e}")
                    # 出错时等待更长时间
                    time.sleep(SYNC_INTERVAL * 2)
        
        logging.info(f"同步完成，共同步 {synced_files_count} 个文件")
        print(f"同步完成，共同步 {synced_files_count} 个文件")
        
    except Exception as e:
        logging.error(f"同步过程中发生错误: {e}")
        print(f"同步过程中发生错误: {e}")

def sync_periodically(interval):
    """使用线程实现的周期性同步函数"""
    while True:
        sync_files()
        time.sleep(interval)  # 同步周期

def main():
    """主函数"""
    logging.info("文件同步工具已启动")
    logging.info(f"源目录: {SOURCE_DIR}")
    logging.info(f"目标目录: {TARGET_DIR}")
    logging.info(f"目标文件: {TARGET_FILENAME}")
    logging.info(f"文件处理间隔: 每 {SYNC_INTERVAL} 秒")
    logging.info(f"同步检查周期: 每 {SYNC_INTERVAL} 秒")
    
    print("文件同步工具已启动")
    print(f"源目录: {SOURCE_DIR}")
    print(f"目标目录: {TARGET_DIR}")
    print(f"目标文件: {TARGET_FILENAME}")
    print(f"文件处理间隔: 每 {SYNC_INTERVAL} 秒")
    print(f"同步检查周期: 每 {SYNC_INTERVAL} 秒")
    
    # 首次同步
    sync_files()
    
    # 创建并启动同步线程
    sync_thread = threading.Thread(target=sync_periodically, args=(SYNC_INTERVAL,), daemon=True)
    sync_thread.start()
    
    # 主线程保持运行
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logging.info("文件同步工具已停止")
        print("文件同步工具已停止")

if __name__ == "__main__":
    main()

# 实现功能，可以把文件同步到指定目录
# 例如
# 已同步: D:\guanhua\zhx\zhx1\merge\20250526\MSG_backup_20250526.txt -> D:\guanhua\zhx\zhx1\target\MSG.txt
# 已同步: D:\guanhua\zhx\zhx1\merge\20250527\MSG_backup_20250527.txt -> D:\guanhua\zhx\zhx1\target\MSG.txt
# 已同步: D:\guanhua\zhx\zhx1\merge\20250528\MSG_backup_20250528.txt -> D:\guanhua\zhx\zhx1\target\MSG.txt
# 已同步: D:\guanhua\zhx\zhx1\merge\20250529\MSG_backup_20250529.txt -> D:\guanhua\zhx\zhx1\target\MSG.txt
# 已同步: D:\guanhua\zhx\zhx1\merge\20250530\MSG_backup_20250530.txt -> D:\guanhua\zhx\zhx1\target\MSG.txt
# 已同步: D:\guanhua\zhx\zhx1\merge\20250531\MSG_backup_20250531.txt -> D:\guanhua\zhx\zhx1\target\MSG.txt
# 已同步: D:\guanhua\zhx\zhx1\merge\20250601\MSG_backup_20250601.txt -> D:\guanhua\zhx\zhx1\target\MSG.txt
