import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from git_repository import GitRepository
from thread_worker import ThreadWorker
from conflict_resolver import ConflictResolver

class MainWindow:
    """Git管理器主窗口"""
    
    def __init__(self, root):
        self.root = root
        self.current_repo = None
        self.current_path = tk.StringVar(value=os.getcwd())
        
        # 创建UI组件
        self._create_menu()
        self._create_toolbar()
        self._create_notebook()
        
        # 初始化线程工作器
        self.worker = ThreadWorker(self.root)
        
        # 尝试加载当前目录的仓库
        self._load_repository()
    
    def _create_menu(self):
        """创建菜单栏"""
        menubar = tk.Menu(self.root)
        
        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="打开仓库", command=self._open_repository)
        file_menu.add_command(label="初始化新仓库", command=self._init_repository)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        menubar.add_cascade(label="文件", menu=file_menu)
        
        # 操作菜单
        operation_menu = tk.Menu(menubar, tearoff=0)
        operation_menu.add_command(label="添加文件", command=self._add_files)
        operation_menu.add_command(label="提交", command=self._commit)
        operation_menu.add_separator()
        operation_menu.add_command(label="推送", command=self._push)
        operation_menu.add_command(label="拉取", command=self._pull)
        operation_menu.add_command(label="获取", command=self._fetch)
        operation_menu.add_separator()
        operation_menu.add_command(label="刷新状态", command=self._refresh_status)
        menubar.add_cascade(label="操作", menu=operation_menu)
        
        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="关于", command=self._show_about)
        menubar.add_cascade(label="帮助", menu=help_menu)
        
        self.root.config(menu=menubar)

        
    def _open_repository(self):
        """打开现有仓库"""
        try:
            self._log_output("准备打开仓库选择对话框...")
            
            directory = filedialog.askdirectory(
                initialdir=self.current_path.get(),
                title="选择Git仓库目录"
            )
            
            if not directory:
                self._log_output("用户取消了选择")
                return
                
            self._log_output(f"用户选择的目录: {directory}")
            
            # 检查目录是否存在
            if not os.path.exists(directory):
                self._log_output(f"错误: 所选目录不存在: {directory}")
                messagebox.showerror("错误", f"所选目录不存在: {directory}")
                return
                
            # 检查是否是Git仓库
            if not os.path.exists(os.path.join(directory, '.git')):
                self._log_output(f"错误: 所选目录不是有效的Git仓库: {directory}")
                messagebox.showerror("错误", f"所选目录不是有效的Git仓库: {directory}")
                return
                
            # 设置当前路径
            self.current_path.set(directory)
            self._log_output(f"当前路径已设置为: {directory}")
            
            # 加载仓库
            self._load_repository()
            
        except Exception as e:
            error_msg = f"打开仓库失败: {str(e)}"
            self._log_output(error_msg)
            messagebox.showerror("错误", error_msg)
    
    def _create_toolbar(self):
        """创建工具栏"""
        toolbar = ttk.Frame(self.root)
        toolbar.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(toolbar, text="仓库路径:").pack(side=tk.LEFT, padx=5)
        ttk.Entry(toolbar, textvariable=self.current_path, width=60).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(toolbar, text="浏览...", command=self._browse_repository).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="加载", command=self._load_repository).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="初始化", command=self._init_repository).pack(side=tk.LEFT, padx=2)
    
    def _create_notebook(self):
        """创建选项卡式视图"""
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 创建状态视图
        self.status_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.status_frame, text="状态")
        
        # 状态列表
        self.status_list = ttk.Treeview(self.status_frame, columns=("status",), show="headings")
        self.status_list.heading("#1", text="文件")
        self.status_list.heading("status", text="状态")
        self.status_list.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 创建日志视图
        self.log_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.log_frame, text="日志")
        
        # 日志列表
        self.log_list = ttk.Treeview(self.log_frame, columns=("author", "date", "message"), show="headings")
        self.log_list.heading("#1", text="提交哈希")
        self.log_list.heading("author", text="作者")
        self.log_list.heading("date", text="日期")
        self.log_list.heading("message", text="消息")
        self.log_list.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 创建输出视图
        self.output_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.output_frame, text="输出")
        
        # 输出文本框
        self.output_text = tk.Text(self.output_frame, wrap=tk.WORD, state=tk.DISABLED)
        self.output_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.output_scroll = ttk.Scrollbar(self.output_text, command=self.output_text.yview)
        self.output_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.output_text.config(yscrollcommand=self.output_scroll.set)
    
    def _browse_repository(self):
        """浏览并选择仓库路径"""
        directory = filedialog.askdirectory(
            initialdir=self.current_path.get(),
            title="选择Git仓库目录"
        )
        if directory:
            self.current_path.set(directory)
            self._load_repository()
    
    
    def _load_repository(self):
        """加载Git仓库"""
        path = self.current_path.get()
        try:
            self.current_repo = GitRepository(path)
            self._log_output(f"成功加载仓库: {path}")
            self._refresh_status()
            self._refresh_log()
        except Exception as e:
            self._log_output(f"加载仓库失败: {str(e)}")
            self.current_repo = None



    def _init_repository(self):
        """初始化新仓库"""
        try:
            path = self.current_path.get()
            
            # 检查路径是否有效
            if not path:
                self._log_output("错误: 请输入有效的目录路径")
                messagebox.showerror("错误", "请输入有效的目录路径")
                return
                
            # 确保路径是绝对路径
            if not os.path.isabs(path):
                path = os.path.abspath(path)
                self.current_path.set(path)
                
            # 检查目录是否存在
            if os.path.exists(path):
                # 检查目录是否为空
                if os.listdir(path):
                    # 目录不为空，确认用户是否要在非空目录中初始化
                    if not messagebox.askyesno(
                        "确认", 
                        "所选目录不为空。是否要在非空目录中初始化Git仓库？\n\n"
                        "警告：这可能会影响现有文件。"
                    ):
                        return
                        
                # 检查目录是否已经是Git仓库
                if os.path.exists(os.path.join(path, '.git')):
                    self._log_output(f"错误: 目录 '{path}' 已经是Git仓库")
                    messagebox.showerror("错误", f"目录 '{path}' 已经是Git仓库")
                    return
            else:
                # 目录不存在，创建它
                os.makedirs(path)
                self._log_output(f"创建目录: {path}")
                
            # 初始化仓库
            self.current_repo = GitRepository.init_repository(path)
            self._log_output(f"成功初始化仓库: {path}")
            
            # 刷新状态
            self._refresh_status()
            
        except Exception as e:
            error_msg = f"初始化仓库失败: {str(e)}"
            self._log_output(error_msg)
            messagebox.showerror("错误", error_msg)

    
    def _add_files(self):
        """添加文件到暂存区"""
        if not self.current_repo:
            self._log_output("错误: 请先加载仓库")
            return
        
        files = filedialog.askopenfilenames(
            initialdir=self.current_path.get(),
            title="选择要添加的文件"
        )
        
        if not files:
            return
        
        for file_path in files:
            rel_path = os.path.relpath(file_path, self.current_path.get())
            self.current_repo.add(rel_path)
            self._log_output(f"已添加: {rel_path}")
        
        self._refresh_status()
    
    def _commit(self):
        """提交暂存区内容"""
        if not self.current_repo:
            self._log_output("错误: 请先加载仓库")
            return
        
        # 创建提交对话框
        dialog = tk.Toplevel(self.root)
        dialog.title("提交更改")
        dialog.geometry("400x300")
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(dialog, text="提交信息:").pack(anchor=tk.W, padx=10, pady=5)
        
        message_text = tk.Text(dialog, height=10, width=50)
        message_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        button_frame = ttk.Frame(dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        commit_result = {"success": False, "message": ""}
        
        def do_commit():
            message = message_text.get(1.0, tk.END).strip()
            if not message:
                messagebox.showerror("错误", "提交信息不能为空")
                return
            
            commit_result["success"] = True
            commit_result["message"] = message
            dialog.destroy()
        
        ttk.Button(button_frame, text="提交", command=do_commit).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="取消", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)
        
        self.root.wait_window(dialog)
        
        if commit_result["success"]:
            try:
                self.current_repo.commit(message=commit_result["message"])
                self._log_output(f"提交成功: {commit_result['message'][:30]}...")
                self._refresh_status()
                self._refresh_log()
            except Exception as e:
                self._log_output(f"提交失败: {str(e)}")
    
    def _push(self):
        """推送到远程仓库"""
        if not self.current_repo:
            self._log_output("错误: 请先加载仓库")
            return
        
        # 创建远程对话框
        dialog = tk.Toplevel(self.root)
        dialog.title("推送")
        dialog.geometry("400x200")
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(dialog, text="远程名称:").pack(anchor=tk.W, padx=10, pady=5)
        remote_var = tk.StringVar(value="origin")
        ttk.Entry(dialog, textvariable=remote_var).pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(dialog, text="分支:").pack(anchor=tk.W, padx=10, pady=5)
        branch_var = tk.StringVar(value="main")
        ttk.Entry(dialog, textvariable=branch_var).pack(fill=tk.X, padx=10, pady=5)
        
        push_result = {"success": False, "remote": "", "branch": ""}
        
        def do_push():
            remote = remote_var.get()
            branch = branch_var.get()
            
            if not remote or not branch:
                messagebox.showerror("错误", "远程名称和分支不能为空")
                return
            
            push_result["success"] = True
            push_result["remote"] = remote
            push_result["branch"] = branch
            dialog.destroy()
        
        button_frame = ttk.Frame(dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(button_frame, text="推送", command=do_push).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="取消", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)
        
        self.root.wait_window(dialog)
        
        if push_result["success"]:
            def push_task():
                try:
                    self._log_output(f"正在推送到 {push_result['remote']}/{push_result['branch']}...")
                    result = self.current_repo.push(push_result['remote'], push_result['branch'])
                    self._log_output(f"推送成功: {result}")
                    self._refresh_status()
                    self._refresh_log()
                except Exception as e:
                    self._log_output(f"推送失败: {str(e)}")
            
            self.worker.run_task(push_task)
    
    def _pull(self):
        """从远程仓库拉取并合并"""
        if not self.current_repo:
            self._log_output("错误: 请先加载仓库")
            return
        
        # 创建远程对话框
        dialog = tk.Toplevel(self.root)
        dialog.title("拉取")
        dialog.geometry("400x200")
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(dialog, text="远程名称:").pack(anchor=tk.W, padx=10, pady=5)
        remote_var = tk.StringVar(value="origin")
        ttk.Entry(dialog, textvariable=remote_var).pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(dialog, text="分支:").pack(anchor=tk.W, padx=10, pady=5)
        branch_var = tk.StringVar(value="main")
        ttk.Entry(dialog, textvariable=branch_var).pack(fill=tk.X, padx=10, pady=5)
        
        pull_result = {"success": False, "remote": "", "branch": ""}
        
        def do_pull():
            remote = remote_var.get()
            branch = branch_var.get()
            
            if not remote or not branch:
                messagebox.showerror("错误", "远程名称和分支不能为空")
                return
            
            pull_result["success"] = True
            pull_result["remote"] = remote
            pull_result["branch"] = branch
            dialog.destroy()
        
        button_frame = ttk.Frame(dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(button_frame, text="拉取", command=do_pull).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="取消", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)
        
        self.root.wait_window(dialog)
        
        if pull_result["success"]:
            def pull_task():
                try:
                    self._log_output(f"正在从 {pull_result['remote']}/{pull_result['branch']} 拉取...")
                    result = self.current_repo.pull(pull_result['remote'], pull_result['branch'])
                    self._log_output(f"拉取成功: {result}")
                    
                    # 检查是否有冲突
                    merge_state = self.current_repo.get_merge_state()
                    if merge_state:
                        self._handle_merge_conflicts(merge_state)
                    else:
                        self._refresh_status()
                        self._refresh_log()
                except Exception as e:
                    self._log_output(f"拉取失败: {str(e)}")
            
            self.worker.run_task(pull_task)
    
    def _fetch(self):
        """从远程仓库获取"""
        if not self.current_repo:
            self._log_output("错误: 请先加载仓库")
            return
        
        # 创建远程对话框
        dialog = tk.Toplevel(self.root)
        dialog.title("获取")
        dialog.geometry("400x200")
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(dialog, text="远程名称:").pack(anchor=tk.W, padx=10, pady=5)
        remote_var = tk.StringVar(value="origin")
        ttk.Entry(dialog, textvariable=remote_var).pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(dialog, text="分支:").pack(anchor=tk.W, padx=10, pady=5)
        branch_var = tk.StringVar(value="main")
        ttk.Entry(dialog, textvariable=branch_var).pack(fill=tk.X, padx=10, pady=5)
        
        fetch_result = {"success": False, "remote": "", "branch": ""}
        
        def do_fetch():
            remote = remote_var.get()
            branch = branch_var.get()
            
            if not remote or not branch:
                messagebox.showerror("错误", "远程名称和分支不能为空")
                return
            
            fetch_result["success"] = True
            fetch_result["remote"] = remote
            fetch_result["branch"] = branch
            dialog.destroy()
        
        button_frame = ttk.Frame(dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(button_frame, text="获取", command=do_fetch).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="取消", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)
        
        self.root.wait_window(dialog)
        
        if fetch_result["success"]:
            def fetch_task():
                try:
                    self._log_output(f"正在从 {fetch_result['remote']}/{fetch_result['branch']} 获取...")
                    result = self.current_repo.fetch(fetch_result['remote'], fetch_result['branch'])
                    self._log_output(f"获取成功: {result}")
                    self._refresh_status()
                    self._refresh_log()
                except Exception as e:
                    self._log_output(f"获取失败: {str(e)}")
            
            self.worker.run_task(fetch_task)
    
    def _refresh_status(self):
        """刷新仓库状态"""
        if not self.current_repo:
            for item in self.status_list.get_children():
                self.status_list.delete(item)
            return
        
        # 清空当前状态
        for item in self.status_list.get_children():
            self.status_list.delete(item)
        
        status = self.current_repo.status()
        
        # 添加已暂存文件
        for path in status['staged']:
            self.status_list.insert("", tk.END, values=(path, "已暂存"))
        
        # 添加未暂存文件
        for path in status['unstaged']:
            self.status_list.insert("", tk.END, values=(path, "已修改"))
        
        # 添加未跟踪文件
        for path in status['untracked']:
            self.status_list.insert("", tk.END, values=(path, "未跟踪"))
    
    def _refresh_log(self):
        """刷新提交日志"""
        if not self.current_repo:
            for item in self.log_list.get_children():
                self.log_list.delete(item)
            return
        
        # 清空当前日志
        for item in self.log_list.get_children():
            self.log_list.delete(item)
        
        logs = self.current_repo.log()
        
        # 添加日志条目
        for log in logs:
            self.log_list.insert("", tk.END, values=(
                log['sha1'][:8],  # 显示简短哈希
                log['author'],
                log['date'],
                log['message']
            ))
    
    def _log_output(self, message):
        """在输出视图中添加日志"""
        self.output_text.config(state=tk.NORMAL)
        self.output_text.insert(tk.END, message + "\n")
        self.output_text.see(tk.END)
        self.output_text.config(state=tk.DISABLED)
    
    def _show_about(self):
        """显示关于对话框"""
        messagebox.showinfo(
            "关于",
            "高级Git管理器 v1.0\n\n"
            "一个基于Python的Git客户端，支持基本的Git操作。\n"
            "功能包括：提交、推送、拉取、获取、分支管理等。"
        )
    
    def _handle_merge_conflicts(self, merge_state):
        """处理合并冲突"""
        conflicts = merge_state["conflicts"]
        if not conflicts:
            return
        
        self._log_output(f"检测到 {len(conflicts)} 个合并冲突")
        
        # 打开冲突解决对话框
        resolver = ConflictResolver(self.root, self.current_repo, conflicts)
        
        if resolver.result:
            # 所有冲突已解决，提交合并
            def commit_merge_task():
                try:
                    self._log_output("正在提交解决后的合并...")
                    self.current_repo.commit_merge()
                    self._log_output("合并提交成功")
                    self._refresh_status()
                    self._refresh_log()
                except Exception as e:
                    self._log_output(f"合并提交失败: {str(e)}")
            
            self.worker.run_task(commit_merge_task)    