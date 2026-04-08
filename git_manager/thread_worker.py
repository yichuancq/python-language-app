import threading
import tkinter as tk
from tkinter import messagebox

class ThreadWorker:
    """用于在后台线程执行任务的工具类"""
    
    def __init__(self, root: tk.Tk):
        """初始化线程工作器"""
        self.root = root
    
    def run_task(self, task: callable, on_complete: callable = None) -> None:
        """
        在后台线程执行任务
        
        参数:
            task: 要执行的任务函数
            on_complete: 任务完成后要执行的回调函数
        """
        def thread_target():
            try:
                task()
            except Exception as e:
                # 在主线程显示错误消息
                self.root.after(0, lambda: messagebox.showerror("错误", str(e)))
            finally:
                if on_complete:
                    self.root.after(0, on_complete)
        
        thread = threading.Thread(target=thread_target)
        thread.daemon = True
        thread.start()    