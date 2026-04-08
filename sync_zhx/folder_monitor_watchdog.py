import time
import logging
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import os

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('folder_monitor.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

WATCH_FOLDER = r'D:\guanhua\sita\tempDir'

class FolderEventHandler(FileSystemEventHandler):
    def __init__(self):
        self.check_folder_status()
    
    def on_any_event(self, event):
        # 任何文件系统事件发生时检查文件夹状态
        self.check_folder_status()
    
    def check_folder_status(self):
        """检查文件夹是否为空并输出状态"""
        try:
            if not os.path.exists(WATCH_FOLDER):
                logging.warning(f"文件夹不存在: {WATCH_FOLDER}")
                return
                
            with os.scandir(WATCH_FOLDER) as entries:
                is_empty = not any(entries)
                
            if is_empty:
                logging.info(f"文件夹为空: {WATCH_FOLDER}")
                time.sleep(0.5)  # 空文件夹时休眠500ms
            else:
                logging.info(f"文件夹不为空: {WATCH_FOLDER}")
                
            logging.info("执行后续业务操作...")
            
        except Exception as e:
            logging.error(f"检查文件夹状态出错: {str(e)}")

def main():
    # 确保文件夹存在
    if not os.path.exists(WATCH_FOLDER):
        os.makedirs(WATCH_FOLDER)
        logging.info(f"创建文件夹: {WATCH_FOLDER}")
    
    event_handler = FolderEventHandler()
    observer = Observer()
    observer.schedule(event_handler, WATCH_FOLDER, recursive=False)  # 不监控子文件夹
    observer.start()
    logging.info(f"开始监控文件夹: {WATCH_FOLDER} (按Ctrl+C停止)")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
    logging.info("监控程序已停止")

if __name__ == "__main__":
    main()
    