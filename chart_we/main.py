import tkinter as tk
from tkinter import ttk
from chat_window import ChatWindow
from database import DatabaseManager
import logging

def setup_logging():
    """配置日志记录"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler("social_chat.log", encoding="utf-8"),
            logging.StreamHandler()
        ]
    )

if __name__ == "__main__":
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("应用启动")
    
    try:
        # 初始化数据库
        db_manager = DatabaseManager("social_chat.db")
        db_manager.initialize_database()
        
        # 创建主窗口
        root = tk.Tk()
        root.title("社交聊天应用")
        

        # 设置中文字体
        default_font = ("SimHei", "WenQuanYi Micro Hei", "Heiti TC")
        
        # 创建聊天窗口
        # chat_window = ChatWindow(root, db_manager, default_font)

        # 修改后
        chat_window = ChatWindow(root, db_manager)  
        
        # 启动应用主循环
        root.mainloop()
        logger.info("应用正常退出")
    except Exception as e:
        logger.error(f"应用崩溃: {str(e)}", exc_info=True)    