import os
import time
import logging
import signal
import sys
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('filelistener.log', encoding='utf-8'),
        logging.StreamHandler()  # 同时输出到控制台
    ]
)

# 监听的文件夹路径 - 已设置为D:\guanhua\sita\tempDir
WATCH_FOLDER = r'D:\guanhua\sita\tempDir'  # 使用原始字符串避免转义问题

# 程序运行状态
running = True

def is_folder_empty(folder_path):
    """检查文件夹是否为空"""
    try:
        # 检查文件夹是否存在
        if not os.path.exists(folder_path):
            logging.warning(f"文件夹不存在: {folder_path}")
            return True  # 不存在的文件夹视为空
        
        # 检查文件夹是否可访问
        if not os.access(folder_path, os.R_OK):
            logging.error(f"没有访问文件夹的权限: {folder_path}")
            return True
            
        # 检查文件夹内是否有文件或子文件夹
        with os.scandir(folder_path) as entries:
            return not any(entries)
    except Exception as e:
        logging.error(f"检查文件夹时发生错误: {str(e)}")
        return True

def simulate_business_operation(folder_empty):
    """模拟业务下一步操作"""
    if folder_empty:
        logging.info("模拟文件夹为空时的业务操作...")
        # 这里可以添加实际的业务逻辑
        time.sleep(0.1)  # 模拟操作耗时
    else:
        logging.info("模拟文件夹不为空时的业务操作...")
        # 这里可以添加实际的业务逻辑
        time.sleep(0.2)  # 模拟操作耗时
    logging.info("业务操作完成")

def signal_handler(signum, frame):
    """处理程序终止信号"""
    global running
    logging.info(f"接收到终止信号 {signum}，准备退出...")
    running = False

def main():
    """主函数"""
    # 注册信号处理函数，用于优雅退出
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    logging.info(f"开始监听文件夹: {os.path.abspath(WATCH_FOLDER)}")
    logging.info("按 Ctrl+C 停止监听")
    
    # 确保监听文件夹存在
    if not os.path.exists(WATCH_FOLDER):
        try:
            os.makedirs(WATCH_FOLDER)
            logging.info(f"创建了监听文件夹: {WATCH_FOLDER}")
        except Exception as e:
            logging.error(f"创建文件夹失败: {str(e)}")
            return
    
    try:
        while running:
            # 检查文件夹是否为空
            folder_empty = is_folder_empty(WATCH_FOLDER)
            
            if folder_empty:
                logging.info(f"文件夹为空: {WATCH_FOLDER}")
                # 休眠500毫秒
                time.sleep(0.5)
            else:
                logging.info(f"文件夹不为空: {WATCH_FOLDER}")
            
            # 模拟业务操作
            simulate_business_operation(folder_empty)
            
            # 短时间休眠，避免CPU占用过高
            time.sleep(0.1)
            
    except Exception as e:
        logging.error(f"程序运行出错: {str(e)}", exc_info=True)
    finally:
        logging.info("文件夹监听程序已停止")

if __name__ == "__main__":
    main()
    