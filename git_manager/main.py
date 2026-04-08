import tkinter as tk
from git_manager_gui import MainWindow

def main():
    """程序入口点"""
    root = tk.Tk()
    root.title("高级Git管理器")
    root.geometry("1000x650")
    
    # 加载自定义样式
    try:
        root.tk.call('source', 'resources/styles.tcl')
    except Exception as e:
        print(f"未能加载自定义样式: {str(e)}，使用默认样式")
    
    app = MainWindow(root)
    root.mainloop()

if __name__ == "__main__":
    main()    