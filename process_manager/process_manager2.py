import tkinter as tk
from tkinter import ttk, messagebox, font
import psutil
import time
import threading
from datetime import datetime

class ProcessManager:
    def __init__(self, root):
        self.root = root
        self.root.title("进程管理器")
        self.root.geometry("900x600")
        self.root.minsize(800, 500)
        
        # 设置中文字体
        self.default_font = font.nametofont("TkDefaultFont")
        self.default_font.configure(family="SimHei", size=10)
        self.root.option_add("*Font", self.default_font)
        
        # 创建主框架
        self.main_frame = ttk.Frame(root, padding="10")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建顶部信息面板
        self.info_frame = ttk.LabelFrame(self.main_frame, text="系统信息", padding="10")
        self.info_frame.pack(fill=tk.X, pady=(0, 10))
        
        # CPU信息
        self.cpu_frame = ttk.Frame(self.info_frame)
        self.cpu_frame.pack(side=tk.LEFT, padx=(0, 20))
        
        self.cpu_label = ttk.Label(self.cpu_frame, text="CPU使用率:")
        self.cpu_label.pack(anchor=tk.W)
        
        self.cpu_percent = ttk.Label(self.cpu_frame, text="0%", font=("SimHei", 14, "bold"))
        self.cpu_percent.pack(anchor=tk.W)
        
        self.cpu_bar = ttk.Progressbar(self.cpu_frame, orient=tk.HORIZONTAL, length=150, mode='determinate')
        self.cpu_bar.pack(fill=tk.X, pady=(5, 0))
        
        # 内存信息
        self.memory_frame = ttk.Frame(self.info_frame)
        self.memory_frame.pack(side=tk.LEFT, padx=(0, 20))
        
        self.memory_label = ttk.Label(self.memory_frame, text="内存使用率:")
        self.memory_label.pack(anchor=tk.W)
        
        self.memory_percent = ttk.Label(self.memory_frame, text="0%", font=("SimHei", 14, "bold"))
        self.memory_percent.pack(anchor=tk.W)
        
        self.memory_bar = ttk.Progressbar(self.memory_frame, orient=tk.HORIZONTAL, length=150, mode='determinate')
        self.memory_bar.pack(fill=tk.X, pady=(5, 0))
        
        # 更新时间
        self.time_frame = ttk.Frame(self.info_frame)
        self.time_frame.pack(side=tk.RIGHT)
        
        self.update_time = ttk.Label(self.time_frame, text="最后更新: --:--:--")
        self.update_time.pack(anchor=tk.E)
        
        # 创建进程列表框架
        self.process_frame = ttk.LabelFrame(self.main_frame, text="进程列表", padding="10")
        self.process_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建进程表格
        columns = ("pid", "name", "cpu", "memory", "status", "username", "create_time")
        self.process_tree = ttk.Treeview(self.process_frame, columns=columns, show="headings")
        
        # 设置列标题
        self.process_tree.heading("pid", text="PID")
        self.process_tree.heading("name", text="名称")
        self.process_tree.heading("cpu", text="CPU (%)")
        self.process_tree.heading("memory", text="内存 (%)")
        self.process_tree.heading("status", text="状态")
        self.process_tree.heading("username", text="用户名")
        self.process_tree.heading("create_time", text="创建时间")
        
        # 设置列宽
        self.process_tree.column("pid", width=80, anchor=tk.CENTER)
        self.process_tree.column("name", width=200)
        self.process_tree.column("cpu", width=80, anchor=tk.CENTER)
        self.process_tree.column("memory", width=80, anchor=tk.CENTER)
        self.process_tree.column("status", width=80, anchor=tk.CENTER)
        self.process_tree.column("username", width=120)
        self.process_tree.column("create_time", width=150, anchor=tk.CENTER)
        
        # 添加滚动条
        self.scrollbar = ttk.Scrollbar(self.process_frame, orient=tk.VERTICAL, command=self.process_tree.yview)
        self.process_tree.configure(yscroll=self.scrollbar.set)
        
        # 放置表格和滚动条
        self.process_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 创建底部按钮框架
        self.button_frame = ttk.Frame(self.main_frame)
        self.button_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.refresh_button = ttk.Button(self.button_frame, text="刷新", command=self.refresh_processes)
        self.refresh_button.pack(side=tk.LEFT, padx=(0, 10))
        
        self.end_process_button = ttk.Button(self.button_frame, text="结束进程", command=self.end_process)
        self.end_process_button.pack(side=tk.LEFT)
        
        self.search_frame = ttk.Frame(self.button_frame)
        self.search_frame.pack(side=tk.RIGHT)
        
        self.search_label = ttk.Label(self.search_frame, text="搜索:")
        self.search_label.pack(side=tk.LEFT)
        
        self.search_entry = ttk.Entry(self.search_frame, width=20)
        self.search_entry.pack(side=tk.LEFT, padx=(5, 10))
        self.search_entry.bind("<Return>", lambda event: self.search_processes())
        
        self.search_button = ttk.Button(self.search_frame, text="查找", command=self.search_processes)
        self.search_button.pack(side=tk.LEFT)
        
        # 用于停止更新线程的标志
        self.stop_event = threading.Event()
        self.update_lock = threading.Lock()
        
        # 启动更新线程
        self.update_thread = threading.Thread(target=self.update_system_info, daemon=True)
        self.update_thread.start()
        
        # 初始加载进程
        self.refresh_processes()
    
    def update_system_info(self):
        """持续更新系统信息的线程函数"""
        while not self.stop_event.is_set():
            try:
                # 更新CPU使用率
                cpu_percent = psutil.cpu_percent(interval=1)
                self.root.after(0, lambda p=cpu_percent: self.update_cpu_info(p))
                
                # 更新内存使用率
                memory = psutil.virtual_memory()
                memory_percent = memory.percent
                self.root.after(0, lambda p=memory_percent: self.update_memory_info(p))
                
                # 更新时间
                current_time = datetime.now().strftime("%H:%M:%S")
                self.root.after(0, lambda t=current_time: self.update_time_label(t))
                
                # 每5秒更新一次进程列表，减少UI更新频率
                if int(time.time()) % 5 == 0:
                    self.refresh_processes_async()
                
                # 休眠一段时间
                time.sleep(1)
            except Exception as e:
                print(f"更新系统信息时出错: {e}")
    
    def update_cpu_info(self, percent):
        """在主线程中更新CPU信息"""
        self.cpu_percent.config(text=f"{percent}%")
        self.cpu_bar["value"] = percent
    
    def update_memory_info(self, percent):
        """在主线程中更新内存信息"""
        self.memory_percent.config(text=f"{percent}%")
        self.memory_bar["value"] = percent
    
    def update_time_label(self, time_str):
        """在主线程中更新时间标签"""
        self.update_time.config(text=f"最后更新: {time_str}")
    
    def refresh_processes_async(self):
        """异步刷新进程列表"""
        if not hasattr(self, 'refresh_thread') or not self.refresh_thread.is_alive():
            self.refresh_thread = threading.Thread(target=self._refresh_processes_thread, daemon=True)
            self.refresh_thread.start()
    
    def _refresh_processes_thread(self):
        """在后台线程中获取进程列表"""
        try:
            # 获取搜索关键词
            search_term = self.search_entry.get().lower()
            
            # 获取所有进程信息
            processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 'status', 'username', 'create_time']):
                if self.stop_event.is_set():
                    return
                try:
                    info = proc.info
                    
                    # 检查搜索条件
                    if search_term and search_term not in str(info['name']).lower() and search_term not in str(info['pid']):
                        continue
                    
                    # 格式化创建时间
                    create_time = datetime.fromtimestamp(info['create_time']).strftime("%Y-%m-%d %H:%M:%S") if info['create_time'] else ""
                    
                    processes.append((
                        info['pid'],
                        info['name'],
                        f"{info['cpu_percent']:.1f}" if info['cpu_percent'] is not None else "0.0",
                        f"{info['memory_percent']:.1f}" if info['memory_percent'] is not None else "0.0",
                        info['status'].capitalize() if info['status'] else "",
                        info['username'] if info['username'] else "",
                        create_time
                    ))
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    pass
            
            # 在主线程中更新UI
            self.root.after(0, lambda p=processes: self._update_process_tree(p))
        except Exception as e:
            print(f"刷新进程列表时出错: {e}")
    
    def _update_process_tree(self, processes):
        """在主线程中更新进程树"""
        with self.update_lock:
            # 清空现有项
            for item in self.process_tree.get_children():
                self.process_tree.delete(item)
            
            # 添加新项
            for proc in processes:
                self.process_tree.insert("", tk.END, values=proc)
    
    def refresh_processes(self):
        """同步刷新进程列表（用于按钮点击）"""
        self.refresh_processes_async()
    
    def search_processes(self):
        """搜索进程"""
        self.refresh_processes()
    
    def end_process(self):
        """结束选中的进程"""
        selected_items = self.process_tree.selection()
        if not selected_items:
            messagebox.showwarning("警告", "请先选择要结束的进程！")
            return
        
        # 获取选中的进程PID
        pids = []
        for item in selected_items:
            pid = int(self.process_tree.item(item, "values")[0])
            pids.append(pid)
        
        # 确认对话框
        if len(pids) == 1:
            confirm = messagebox.askyesno("确认", f"确定要结束进程 {pids[0]} 吗？")
        else:
            confirm = messagebox.askyesno("确认", f"确定要结束选中的 {len(pids)} 个进程吗？")
        
        if not confirm:
            return
        
        # 在单独的线程中结束进程
        threading.Thread(target=self._end_processes_thread, args=(pids,), daemon=True).start()
    
    def _end_processes_thread(self, pids):
        """在后台线程中结束进程"""
        for pid in pids:
            try:
                process = psutil.Process(pid)
                process.terminate()  # 尝试优雅地终止进程
                # 如果进程在1秒内没有终止，则强制杀死
                try:
                    process.wait(timeout=1)
                except psutil.TimeoutExpired:
                    process.kill()
                self.root.after(0, lambda msg=f"进程 {pid} 已成功结束！": messagebox.showinfo("成功", msg))
            except psutil.NoSuchProcess:
                self.root.after(0, lambda msg=f"进程 {pid} 不存在或已结束！": messagebox.showwarning("警告", msg))
            except psutil.AccessDenied:
                self.root.after(0, lambda msg=f"没有权限结束进程 {pid}！": messagebox.showerror("错误", msg))
            except Exception as e:
                self.root.after(0, lambda msg=f"结束进程 {pid} 时出错: {str(e)}": messagebox.showerror("错误", msg))
        
        # 刷新进程列表
        self.root.after(0, self.refresh_processes)
    
    def on_close(self):
        """关闭应用程序时调用"""
        self.stop_event.set()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = ProcessManager(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()    