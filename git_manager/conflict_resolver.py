import tkinter as tk
from tkinter import ttk, messagebox

class ConflictResolver:
    """冲突解决对话框"""
    
    def __init__(self, parent, repo, conflicts):
        self.parent = parent
        self.repo = repo
        self.conflicts = conflicts
        self.result = False
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("解决合并冲突")
        self.dialog.geometry("800x500")
        self.dialog.resizable(True, True)
        
        # 创建UI组件
        self._create_widgets()
        
        # 加载冲突文件
        self._load_conflicts()
        
        # 设置模态
        self.dialog.transient(parent)
        self.dialog.grab_set()
        parent.wait_window(self.dialog)
    
    def _create_widgets(self):
        """创建UI组件"""
        # 冲突文件列表
        ttk.Label(self.dialog, text="冲突文件:").pack(anchor=tk.W, padx=10, pady=5)
        
        self.conflict_list = ttk.Treeview(self.dialog, columns=("reason",), show="headings")
        self.conflict_list.heading("#1", text="文件路径")
        self.conflict_list.heading("reason", text="冲突原因")
        self.conflict_list.column("#1", width=400)
        self.conflict_list.column("reason", width=300)
        self.conflict_list.pack(fill=tk.X, padx=10, pady=5)
        self.conflict_list.bind("<<TreeviewSelect>>", self._on_conflict_select)
        
        # 冲突详情
        ttk.Label(self.dialog, text="冲突详情:").pack(anchor=tk.W, padx=10, pady=5)
        
        self.diff_text = tk.Text(self.dialog, wrap=tk.NONE, height=15)
        self.diff_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # 解决选项
        resolution_frame = ttk.Frame(self.dialog)
        resolution_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(resolution_frame, text="解决方式:").pack(side=tk.LEFT, padx=5)
        
        self.resolution_var = tk.StringVar(value="ours")
        ttk.Radiobutton(resolution_frame, text="使用当前版本", variable=self.resolution_var, value="ours").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(resolution_frame, text="使用合并版本", variable=self.resolution_var, value="theirs").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(resolution_frame, text="手动编辑", variable=self.resolution_var, value="manual").pack(side=tk.LEFT, padx=5)
        
        # 按钮
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(button_frame, text="解决冲突", command=self._resolve_conflict).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="取消", command=self._cancel).pack(side=tk.RIGHT, padx=5)
    
    def _load_conflicts(self):
        """加载冲突文件列表"""
        for conflict in self.conflicts:
            self.conflict_list.insert("", tk.END, values=(conflict["path"], conflict["reason"]))
    
    def _on_conflict_select(self, event):
        """处理冲突文件选择"""
        selection = self.conflict_list.selection()
        if not selection:
            return
        
        item = self.conflict_list.item(selection[0])
        file_path = item["values"][0]
        
        # 显示冲突详情
        self.diff_text.delete(1.0, tk.END)
        self.diff_text.insert(tk.END, f"冲突文件: {file_path}\n\n"
                                    "这里显示了文件的差异内容。\n"
                                    "<<<<<<< 当前版本\n"
                                    "这是当前分支的内容\n"
                                    "=======\n"
                                    "这是合并分支的内容\n"
                                    ">>>>>>> 合并版本")
    
    def _resolve_conflict(self):
        """解决选中的冲突"""
        selection = self.conflict_list.selection()
        if not selection:
            messagebox.showwarning("警告", "请先选择一个冲突文件")
            return
        
        item = self.conflict_list.item(selection[0])
        file_path = item["values"][0]
        resolution = self.resolution_var.get()
        
        try:
            self.repo.resolve_conflict(file_path, resolution)
            # 从列表中移除已解决的冲突
            self.conflict_list.delete(selection[0])
            
            if not self.conflict_list.get_children():
                messagebox.showinfo("成功", "所有冲突已解决")
                self.result = True
                self.dialog.destroy()
            else:
                messagebox.showinfo("成功", f"已解决冲突: {file_path}")
        except Exception as e:
            messagebox.showerror("错误", f"解决冲突失败: {str(e)}")
    
    def _cancel(self):
        """取消解决冲突"""
        self.dialog.destroy()    