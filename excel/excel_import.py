import tkinter as tk
from tkinter import filedialog, ttk
import pandas as pd
from tkinter import messagebox

class ExcelImporter:
    def __init__(self, root):
        """初始化Excel导入器"""
        self.root = root
        self.root.title("Excel文件导入工具")
        self.root.geometry("800x600")
        self.root.resizable(True, True)
        
        # 设置中文字体支持
        self.style = ttk.Style()
        self.style.configure("Treeview", font=("SimHei", 10))
        self.style.configure("Treeview.Heading", font=("SimHei", 10, "bold"))
        
        # 创建UI组件
        self.create_widgets()
        
    def create_widgets(self):
        """创建UI组件"""
        # 创建顶部框架用于放置按钮
        top_frame = ttk.Frame(self.root, padding="10")
        top_frame.pack(fill=tk.X)
        
        # 导入Excel按钮
        self.import_button = ttk.Button(
            top_frame, 
            text="导入Excel文件", 
            command=self.import_excel,
            width=20
        )
        self.import_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # 创建表格框架
        table_frame = ttk.Frame(self.root, padding="10")
        table_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建滚动条
        self.tree_scroll = ttk.Scrollbar(table_frame)
        self.tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 创建表格
        self.tree = ttk.Treeview(table_frame, yscrollcommand=self.tree_scroll.set)
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # 配置滚动条
        self.tree_scroll.config(command=self.tree.yview)
        
        # 创建底部状态栏
        self.status_bar = ttk.Label(self.root, text="就绪", anchor=tk.W, padding="10")
        self.status_bar.pack(fill=tk.X, side=tk.BOTTOM)
        
    def import_excel(self):
        """导入Excel文件并显示内容"""
        # 打开文件选择对话框
        file_path = filedialog.askopenfilename(
            title="选择Excel文件",
            filetypes=[("Excel files", "*.xlsx *.xls")]
        )
        
        if not file_path:
            return
        
        try:
            # 读取Excel文件
            self.status_bar.config(text=f"正在加载文件: {file_path}")
            self.root.update()
            
            # 使用pandas读取Excel文件
            df = pd.read_excel(file_path)
            
            # 清除现有表格内容
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            # 设置表格列
            columns = list(df.columns)
            self.tree["columns"] = columns
            self.tree["show"] = "headings"
            
            # 设置列标题
            for col in columns:
                self.tree.heading(col, text=col)
                # 根据内容设置列宽
                max_width = max(len(str(x)) for x in df[col])
                self.tree.column(col, width=min(max_width * 10, 300))
            
            # 添加数据行
            for index, row in df.iterrows():
                self.tree.insert("", "end", values=list(row))
            
            self.status_bar.config(text=f"已成功加载文件: {file_path}，共{len(df)}行数据")
            messagebox.showinfo("成功", f"文件已成功加载，共{len(df)}行数据")
            
        except Exception as e:
            self.status_bar.config(text="加载文件失败")
            messagebox.showerror("错误", f"加载文件时出错: {str(e)}")

if __name__ == "__main__":
    root = tk.Tk()
    app = ExcelImporter(root)
    root.mainloop()    