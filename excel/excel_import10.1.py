import tkinter as tk
from tkinter import filedialog, ttk, Checkbutton, IntVar, Frame, Button, Label, Entry
import pandas as pd
from tkinter import messagebox
import json
import os
from datetime import datetime
import re
import logging
# 当前使用的版本
class ExcelImporter:
    def __init__(self, root):
        """初始化Excel导入器"""
        self.root = root
        self.root.title("Excel文件导入工具")
        self.root.geometry("800x600")
        self.root.resizable(True, True)
        
        # 设置中文字体支持
        self.style = ttk.Style()
        self.style.configure("Treeview", 
                             font=("SimHei", 10),
                             rowheight=25,
                             background="#FFFFFF",
                             foreground="#000000",
                             fieldbackground="#FFFFFF")
        self.style.configure("Treeview.Heading", 
                             font=("SimHei", 10, "bold"),
                             background="#E0E0E0",
                             foreground="#000000",
                             relief="flat")
        
        # 创建表格边框样式
        self.style.configure("Bordered.TFrame", borderwidth=1, relief="solid")
        
        # 配置文件路径
        self.config_file = "column_config.json"
        self.column_config = self.load_column_config()
        
        # 上次文件路径配置
        self.path_config_file = "path_config.json"
        self.path_config = self.load_path_config()
        
        # 配置日志记录
        self.setup_logging()
        
        # 当前数据和列
        self.current_df = None
        self.original_df = None  # 保存原始数据，用于搜索
        self.all_columns = []
        self.selected_columns = []
        self.search_term = ""
        self.sita_message_path = ""  # SITA报文文件路径
        self.sita_message_content = ""  # SITA报文内容
        
        # 创建UI组件
        self.create_widgets()
        
        # 记录程序启动日志
        self.log_action("程序启动")
        
    def setup_logging(self):
        """配置日志记录"""
        logging.basicConfig(
            filename='datasource.log',
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            encoding='utf-8'
        )
        # 添加控制台输出
        console = logging.StreamHandler()
        console.setLevel(logging.INFO)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        console.setFormatter(formatter)
        logging.getLogger('').addHandler(console)
    
    def log_action(self, message):
        """记录操作日志"""
        logging.info(message)
    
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
        
        # 列选择按钮
        self.column_button = ttk.Button(
            top_frame, 
            text="选择显示列", 
            command=self.show_column_dialog,
            width=15,
            state=tk.DISABLED
        )
        self.column_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # 导入SITA数据源按钮
        self.sita_button = ttk.Button(
            top_frame, 
            text="导入SITA数据源", 
            command=self.import_sita_data,
            width=15,
            state=tk.DISABLED
        )
        self.sita_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # 导入ZHX数据源按钮
        self.zhx_button = ttk.Button(
            top_frame, 
            text="导入中航信数据源", 
            command=self.import_zhx_data,
            width=15,
            state=tk.DISABLED
        )
        self.zhx_button.pack(side=tk.LEFT, padx=(0, 10)) #添加到界面
        # 导ZHX2数据源按钮
        self.zhx2_button = ttk.Button(
            top_frame, 
            text="导入中航信2数据源", 
            command=self.import_zhx2_data,
            width=15,
            state=tk.DISABLED
        )
        self.zhx2_button.pack(side=tk.LEFT, padx=(0, 10)) #添加到界面

        # 导入南航数据源按钮
        self.csair_button = ttk.Button(
            top_frame, 
            text="导入南航数据源", 
            command=self.import_csair_data,
            width=15,
            state=tk.DISABLED
        )
        self.csair_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # 打开报文按钮
        self.message_button = ttk.Button(
            top_frame, 
            text="打开报文文件", 
            command=self.open_sita_message,
            width=15
        )
        self.message_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # 导出Excel按钮
        self.export_button = ttk.Button(
            top_frame, 
            text="导出Excel", 
            command=self.export_excel,
            width=15,
            state=tk.DISABLED
        )
        self.export_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # 创建报文文件路径显示框架
        message_path_frame = ttk.Frame(self.root, padding="5")
        message_path_frame.pack(fill=tk.X)
        
        # 报文文件路径标签
        self.message_path_label = ttk.Label(
            message_path_frame, 
            text="未选择报文文件", 
            font=("SimHei", 9),
            foreground="#666666"
        )
        self.message_path_label.pack(anchor=tk.W)
        
        # 创建搜索框框架
        search_frame = ttk.Frame(self.root, padding="10")
        search_frame.pack(fill=tk.X)
        
        # FLNO搜索标签
        search_label = ttk.Label(search_frame, text="FLNO搜索:", font=("SimHei", 10))
        search_label.pack(side=tk.LEFT, padx=(0, 5))
        
        # FLNO搜索框
        self.search_entry = Entry(search_frame, font=("SimHei", 10), width=20)
        self.search_entry.pack(side=tk.LEFT, padx=(0, 5))
        
        # 搜索按钮
        self.search_button = ttk.Button(
            search_frame, 
            text="搜索", 
            command=self.search_flno,
            width=10
        )
        self.search_button.pack(side=tk.LEFT, padx=(0, 5))
        
        # 清除搜索按钮
        self.clear_button = ttk.Button(
            search_frame, 
            text="清除", 
            command=self.clear_search,
            width=10
        )
        self.clear_button.pack(side=tk.LEFT, padx=(0, 5))
        
        # 创建表格框架并添加边框
        table_frame = ttk.Frame(self.root, padding="10", style="Bordered.TFrame")
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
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
        
    def load_column_config(self):
        """加载列选择配置"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            self.log_action(f"加载列配置文件失败: {str(e)}")
        return {}
    
    def save_column_config(self):
        """保存列选择配置"""
        try:
            config = {col: col in self.selected_columns for col in self.all_columns}
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.log_action(f"保存列配置文件失败: {str(e)}")
    
    def load_path_config(self):
        """加载路径配置"""
        try:
            if os.path.exists(self.path_config_file):
                with open(self.path_config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            self.log_action(f"加载路径配置文件失败: {str(e)}")
        return {
            "main_excel_dir": "",
            "sita_data_dir": "",
            "csair_data_dir": "",
            "message_file_dir": "",
            "export_dir": ""
        }
    
    def save_path_config(self):
        """保存路径配置"""
        try:
            with open(self.path_config_file, 'w', encoding='utf-8') as f:
                json.dump(self.path_config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.log_action(f"保存路径配置文件失败: {str(e)}")
    
    def import_excel(self):
        """导入Excel文件并显示内容"""
        # 获取上次导入目录
        initial_dir = self.path_config.get("main_excel_dir", "")
        
        # 打开文件选择对话框
        file_path = filedialog.askopenfilename(
            title="选择Excel文件",
            filetypes=[("Excel files", "*.xlsx *.xls")],
            initialdir=initial_dir
        )
        
        if not file_path:
            return
        
        try:
            # 更新上次导入目录
            self.path_config["main_excel_dir"] = os.path.dirname(file_path)
            self.save_path_config()
            
            # 读取Excel文件
            self.status_bar.config(text=f"正在加载文件: {file_path}")
            self.root.update()
            
            # 使用pandas读取Excel文件
            self.current_df = pd.read_excel(file_path)
            self.original_df = self.current_df.copy()  # 保存原始数据
            
            # 检查主数据是否包含CFNO和FLNO列
            if 'CFNO' not in self.current_df.columns or 'FLNO' not in self.current_df.columns:
                messagebox.showerror("错误", "主数据中缺少CFNO或FLNO列")
                self.current_df = None
                self.original_df = None
                return
            
            # 检查是否存在表达式列
            if '表达式' not in self.current_df.columns:
                messagebox.showwarning("警告", "主数据中缺少'表达式'列，无法进行报文匹配")
            
            # 处理数据中的空格和特殊字符
            for col in self.current_df.columns:
                if self.current_df[col].dtype == 'object':
                    self.current_df[col] = self.current_df[col].astype(str).str.strip()
                    self.original_df[col] = self.original_df[col].astype(str).str.strip()
            
            # 将CFNO和FLNO列转换为字符串类型并处理前导零
            self.current_df['CFNO'] = self.current_df['CFNO'].astype(str).apply(self.process_cfno)
            self.current_df['FLNO'] = self.current_df['FLNO'].astype(str).apply(self.process_flno)
            self.original_df['CFNO'] = self.original_df['CFNO'].astype(str).apply(self.process_cfno)
            self.original_df['FLNO'] = self.original_df['FLNO'].astype(str).apply(self.process_flno)
            
            # 获取所有列名
            self.all_columns = list(self.current_df.columns)
            
            # 根据配置文件设置选中的列
            self.selected_columns = []
            for col in self.all_columns:
                if col in self.column_config and self.column_config[col]:
                    self.selected_columns.append(col)
            
            # 如果没有保存的配置或配置为空，则默认选择所有列
            if not self.selected_columns:
                self.selected_columns = self.all_columns.copy()
            
            # 更新表格显示
            self.update_table()
            
            # 启用列选择和SITA导入按钮
            self.column_button.config(state=tk.NORMAL)
            self.sita_button.config(state=tk.NORMAL)  # 启sita数据源按钮
            self.zhx_button.config(state=tk.NORMAL)  # 启用zhx数据源按钮
            self.zhx2_button.config(state=tk.NORMAL)  # 启用zhx2数据源按钮
            self.csair_button.config(state=tk.NORMAL)  # 启用南航数据源按钮
            self.export_button.config(state=tk.NORMAL)
            
            self.status_bar.config(text=f"已成功加载文件: {file_path}，共{len(self.current_df)}行数据")
            messagebox.showinfo("成功", f"文件已成功加载，共{len(self.current_df)}行数据")
            
            # 记录导入操作日志
            self.log_action(f"导入主Excel文件: {file_path}")
            
        except Exception as e:
            self.status_bar.config(text="加载文件失败")
            messagebox.showerror("错误", f"加载文件时出错: {str(e)}")
            self.log_action(f"导入主Excel文件失败: {str(e)}")
    
    def process_cfno(self, value):
        """处理CFNO值：如果首个字符是字母，则去掉首字母"""
        # 处理NaN值
        if pd.isna(value):
            return ""
            
        value = str(value).strip()
        if value and value[0].isalpha():
            return value[1:].strip()
        return value
    
    def process_flno(self, value):
        """处理FLNO值：如果以0开头且长度大于1，则去掉前导0"""
        # 处理NaN值
        if pd.isna(value):
            return ""
            
        value = str(value).strip()
        if value.startswith('0') and len(value) > 1:
            return value.lstrip('0').strip()
        return value
    
    def update_table(self):
        """根据选中的列更新表格显示"""
        if self.current_df is None:
            return
            
        # 清除现有表格内容
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        # 设置表格列
        self.tree["columns"] = self.selected_columns
        self.tree["show"] = "headings"
        
        # 设置列标题
        for col in self.selected_columns:
            self.tree.heading(col, text=col)
            # 根据内容设置列宽
            max_width = max(len(str(x)) for x in self.current_df[col])
            self.tree.column(col, width=min(max_width * 10, 300))
        
        # 添加数据行
        for index, row in self.current_df.iterrows():
            values = [row[col] for col in self.selected_columns]
            # 设置行样式标签
            tags = ()
            
            # 如果sita 数据源明细列有值，设置绿色背景
            if 'sita 数据源明细' in self.selected_columns:
                sita_col_index = self.selected_columns.index('sita 数据源明细')
                if pd.notna(values[sita_col_index]) and str(values[sita_col_index]).strip() != "":
                    tags += ('sita_row',)
            
            # 如果南航数据源明细列有值，设置蓝色背景
            if '南航数据源明细' in self.selected_columns:
                csair_col_index = self.selected_columns.index('南航数据源明细')
                if pd.notna(values[csair_col_index]) and str(values[csair_col_index]).strip() != "":
                    tags += ('csair_row',)


             # 如果zhx数据源明细列有值，设置绿色背景
            if 'ZHX数据源明细' in self.selected_columns:
                zhx_col_index = self.selected_columns.index('ZHX数据源明细')
                if pd.notna(values[zhx_col_index]) and str(values[zhx_col_index]).strip() != "":
                    tags += ('zhx_row',)


             # 如果zhx2数据源明细列有值，设置绿色背景
            if 'ZHX2数据源明细' in self.selected_columns:
                zhx2_col_index = self.selected_columns.index('ZHX2数据源明细')
                if pd.notna(values[zhx2_col_index]) and str(values[zhx2_col_index]).strip() != "":
                    tags += ('zhx2_row',)
            
            # 如果是否有sita报文列的值为"没有sita报文"，设置红色背景
            if '是否有sita报文' in self.selected_columns:
                message_col_index = self.selected_columns.index('是否有sita报文')
                if str(values[message_col_index]).strip() == "没有sita报文":
                    tags += ('no_message_row',)
            
            self.tree.insert("", "end", values=values, tags=tags)
        
        # 配置行样式
        self.tree.tag_configure('sita_row', background='#CCFFCC')    # SITA数据源匹配行 - 浅绿色
        self.tree.tag_configure('csair_row', background='#CCCCFF')  # 南航数据源匹配行 - 浅蓝色
        self.tree.tag_configure('zhx_row', background='#AFDDEC')    # ZHX数据源匹配行 - 浅青色
        self.tree.tag_configure('zhx2_row', background='#CCCCFF')   # ZHX2数据源匹配行 - 
        self.tree.tag_configure('no_message_row', background='#FFCCCC')  # 无SITA报文行 - 浅红色

        
    def show_column_dialog(self):
        """显示列选择对话框"""
        if not self.all_columns:
            return
            
        # 创建对话框
        dialog = tk.Toplevel(self.root)
        dialog.title("选择显示列")
        dialog.geometry("400x500")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 创建列选择框架
        frame = Frame(dialog)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 创建滚动条
        scrollbar = tk.Scrollbar(frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 创建画布
        canvas = tk.Canvas(frame, yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 配置滚动条
        scrollbar.config(command=canvas.yview)
        
        # 创建内部框架
        inner_frame = Frame(canvas)
        canvas.create_window((0, 0), window=inner_frame, anchor=tk.NW)
        
        # 列选择变量
        self.column_vars = {}
        
        # 添加列选择复选框
        for col in self.all_columns:
            var = IntVar(value=1 if col in self.selected_columns else 0)
            self.column_vars[col] = var
            
            chk = Checkbutton(
                inner_frame, 
                text=col, 
                variable=var,
                font=("SimHei", 10)
            )
            chk.pack(anchor=tk.W, pady=2)
        
        # 更新画布滚动区域
        def configure_canvas(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
        
        inner_frame.bind("<Configure>", configure_canvas)
        
        # 创建底部按钮框架
        button_frame = Frame(dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # 全选按钮
        def select_all():
            for var in self.column_vars.values():
                var.set(1)
        
        select_all_btn = Button(
            button_frame, 
            text="全选", 
            command=select_all,
            width=10
        )
        select_all_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # 反选按钮
        def deselect_all():
            for var in self.column_vars.values():
                var.set(0)
        
        deselect_all_btn = Button(
            button_frame, 
            text="反选", 
            command=deselect_all,
            width=10
        )
        deselect_all_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        # 确定按钮
        def on_confirm():
            # 获取选中的列
            self.selected_columns = [col for col, var in self.column_vars.items() if var.get()]
            
            # 如果没有选择任何列，默认选择第一列
            if not self.selected_columns and self.all_columns:
                self.selected_columns = [self.all_columns[0]]
            
            # 更新表格
            self.update_table()
            
            # 保存列选择配置
            self.save_column_config()
            
            # 关闭对话框
            dialog.destroy()
            
            # 记录列选择操作日志
            self.log_action(f"列选择更新: {', '.join(self.selected_columns)}")
        
        confirm_btn = Button(
            button_frame, 
            text="确定", 
            command=on_confirm,
            width=10
        )
        confirm_btn.pack(side=tk.RIGHT, padx=(5, 0))
        
        # 取消按钮
        cancel_btn = Button(
            button_frame, 
            text="取消", 
            command=dialog.destroy,
            width=10
        )
        cancel_btn.pack(side=tk.RIGHT)
    
    def import_sita_data(self):
        """导入SITA数据源并匹配数据"""
        if self.current_df is None:
            messagebox.showinfo("提示", "请先导入主Excel文件")
            return
            
        # 获取上次SITA数据源目录
        initial_dir = self.path_config.get("sita_data_dir", "")
        
        # 打开文件选择对话框
        file_path = filedialog.askopenfilename(
            title="选择SITA数据源Excel文件",
            filetypes=[("Excel files", "*.xlsx *.xls")],
            initialdir=initial_dir
        )
        
        if not file_path:
            return
        
        try:
            # 更新上次SITA数据源目录
            self.path_config["sita_data_dir"] = os.path.dirname(file_path)
            self.save_path_config()
            
            # 读取SITA数据源
            self.status_bar.config(text=f"正在加载SITA数据源: {file_path}")
            self.root.update()
            
            # 使用pandas读取SITA数据源
            sita_df = pd.read_excel(file_path)
            
            # 检查SITA数据源是否包含必要的列
            required_columns = ['CFNO', 'FLNO', 'HD', 'ADNO']
            missing_columns = [col for col in required_columns if col not in sita_df.columns]
            
            if missing_columns:
                messagebox.showerror("错误", f"SITA数据源中缺少必要的列: {', '.join(missing_columns)}")
                return
            
            # 处理数据中的空格和特殊字符
            for col in sita_df.columns:
                if sita_df[col].dtype == 'object':
                    sita_df[col] = sita_df[col].astype(str).str.strip()
            
            # 将CFNO和FLNO列转换为字符串类型并处理前导零
            sita_df['CFNO'] = sita_df['CFNO'].astype(str).apply(self.process_cfno)
            sita_df['FLNO'] = sita_df['FLNO'].astype(str).apply(self.process_flno)
            
            # 创建匹配结果字典
            match_dict = {}
            
            # 遍历SITA数据源，构建匹配字典
            for index, row in sita_df.iterrows():
                cfno = row['CFNO']
                flno = row['FLNO']
                adno = row['ADNO']
                hd = row['HD']
                
                # 使用处理后的CFNO和FLNO作为键
                key = (cfno, flno)
                
                # 如果键已存在，添加到列表中
                if key in match_dict:
                    match_dict[key].append((adno, hd))
                else:
                    match_dict[key] = [(adno, hd)]
            
            # 添加或获取sita 数据源明细列
            if 'sita 数据源明细' not in self.current_df.columns:
                self.current_df['sita 数据源明细'] = ""
                self.all_columns.append('sita 数据源明细')
                if 'sita 数据源明细' not in self.selected_columns:
                    self.selected_columns.append('sita 数据源明细')
            
            # 遍历主数据，匹配并填充sita数据
            matched_count = 0
            for index, row in self.current_df.iterrows():
                cfno = row['CFNO']
                flno = row['FLNO']
                
                key = (cfno, flno)
                
                if key in match_dict:
                    # 获取匹配的sita数据
                    sita_items = match_dict[key]
                    
                    # 构建显示字符串
                    sita_text = "; ".join([f"{adno}({hd})" for adno, hd in sita_items])
                    
                    # 填充到sita 数据源明细列
                    self.current_df.at[index, 'sita 数据源明细'] = sita_text
                    matched_count += 1
            
            # 更新原始数据
            self.original_df = self.current_df.copy()
            
            # 如果当前有搜索条件，重新应用搜索
            if self.search_term:
                self.search_flno()
            else:
                # 否则更新表格
                self.update_table()
            
            self.status_bar.config(text=f"已成功导入SITA数据源，匹配了{matched_count}条记录")
            messagebox.showinfo("成功", f"已成功导入SITA数据源，匹配了{matched_count}条记录")
            
            # 记录导入操作日志
            self.log_action(f"导入SITA数据源: {file_path}，匹配{matched_count}条记录")
            
        except Exception as e:
            self.status_bar.config(text="导入SITA数据源失败")
            messagebox.showerror("错误", f"导入SITA数据源时出错: {str(e)}")
            self.log_action(f"导入SITA数据源失败: {str(e)}")


     #导入zhx数据源
    def import_zhx_data(self):
        # 完善代码
        print("导入zhx数据源")
        """导入ZHX数据源并匹配数据"""
        if self.current_df is None:
            messagebox.showinfo("提示", "请先导入主Excel文件")
            return
            
        # 获取上次SITA数据源目录
        initial_dir = self.path_config.get("zhx_data_dir", "")
        
        # 打开文件选择对话框
        file_path = filedialog.askopenfilename(
            title="选择ZHX数据源Excel文件",
            filetypes=[("Excel files", "*.xlsx *.xls")],
            initialdir=initial_dir
        )
        
        if not file_path:
            return
        
        try:
            # 更新上次zhx数据源目录
            self.path_config["zhx_data_dir"] = os.path.dirname(file_path)
            self.save_path_config()
            
            # 读取SITA数据源
            self.status_bar.config(text=f"正在加载ZHX数据源: {file_path}")
            self.root.update()
            
            # 使用pandas读取SITA数据源
            sita_df = pd.read_excel(file_path)
            
            # 检查SITA数据源是否包含必要的列
            required_columns = ['CFNO', 'FLNO', 'HD', 'ADNO']
            missing_columns = [col for col in required_columns if col not in sita_df.columns]
            
            if missing_columns:
                messagebox.showerror("错误", f"ZHX数据源中缺少必要的列: {', '.join(missing_columns)}")
                return
            
            # 处理数据中的空格和特殊字符
            for col in sita_df.columns:
                if sita_df[col].dtype == 'object':
                    sita_df[col] = sita_df[col].astype(str).str.strip()
            
            # 将CFNO和FLNO列转换为字符串类型并处理前导零
            sita_df['CFNO'] = sita_df['CFNO'].astype(str).apply(self.process_cfno)
            sita_df['FLNO'] = sita_df['FLNO'].astype(str).apply(self.process_flno)
            
            # 创建匹配结果字典
            match_dict = {}
            
            # 遍历SITA数据源，构建匹配字典
            for index, row in sita_df.iterrows():
                cfno = row['CFNO']
                flno = row['FLNO']
                adno = row['ADNO']
                hd = row['HD']
                
                # 使用处理后的CFNO和FLNO作为键
                key = (cfno, flno)
                
                # 如果键已存在，添加到列表中
                if key in match_dict:
                    match_dict[key].append((adno, hd))
                else:
                    match_dict[key] = [(adno, hd)]
            
            # 添加或获取zhx 数据源明细列
            if 'ZHX数据源明细' not in self.current_df.columns:
                self.current_df['ZHX数据源明细'] = ""
                self.all_columns.append('ZHX数据源明细')
                if 'ZHX数据源明细' not in self.selected_columns:
                    self.selected_columns.append('ZHX数据源明细')
            
            # 遍历主数据，匹配并填充zhx数据
            matched_count = 0
            for index, row in self.current_df.iterrows():
                cfno = row['CFNO']
                flno = row['FLNO']
                
                key = (cfno, flno)
                
                if key in match_dict:
                    # 获取匹配的sita数据
                    sita_items = match_dict[key]
                    
                    # 构建显示字符串
                    sita_text = "; ".join([f"{adno}({hd})" for adno, hd in sita_items])
                    
                    # zhx 数据源明细列
                    self.current_df.at[index, 'ZHX数据源明细'] = sita_text
                    matched_count += 1
            
            # 更新原始数据
            self.original_df = self.current_df.copy()
            
            # 如果当前有搜索条件，重新应用搜索
            if self.search_term:
                self.search_flno()
            else:
                # 否则更新表格
                self.update_table()
            
            self.status_bar.config(text=f"已成功导入zhx数据源，匹配了{matched_count}条记录")
            messagebox.showinfo("成功", f"已成功导入zhx数据源，匹配了{matched_count}条记录")
            
            # 记录导入操作日志
            self.log_action(f"导入zhx数据源: {file_path}，匹配{matched_count}条记录")
            
        except Exception as e:
            self.status_bar.config(text="导入zhx数据源失败")
            messagebox.showerror("错误", f"导入zhx数据源时出错: {str(e)}")
            self.log_action(f"导入zhx数据源失败: {str(e)}")

    #导入zhx2数据源
    def import_zhx2_data(self):
             # 完善代码
        print("导入zhx2数据源")
        """导入ZHX2数据源并匹配数据"""
        if self.current_df is None:
            messagebox.showinfo("提示", "请先导入主Excel文件")
            return
            
        # 获取上次SITA数据源目录
        initial_dir = self.path_config.get("zhx2_data_dir", "")
        
        # 打开文件选择对话框
        file_path = filedialog.askopenfilename(
            title="选择ZHX2数据源Excel文件",
            filetypes=[("Excel files", "*.xlsx *.xls")],
            initialdir=initial_dir
        )
        
        if not file_path:
            return
        
        try:
            # 更新上次zhx数据源目录
            self.path_config["zhx2_data_dir"] = os.path.dirname(file_path)
            self.save_path_config()
            
            # 读取SITA数据源
            self.status_bar.config(text=f"正在加载ZHX2数据源: {file_path}")
            self.root.update()
            
            # 使用pandas读取SITA数据源
            sita_df = pd.read_excel(file_path)
            
            # 检查SITA数据源是否包含必要的列
            required_columns = ['CFNO', 'FLNO', 'HD', 'ADNO']
            missing_columns = [col for col in required_columns if col not in sita_df.columns]
            
            if missing_columns:
                messagebox.showerror("错误", f"ZHX2数据源中缺少必要的列: {', '.join(missing_columns)}")
                return
            
            # 处理数据中的空格和特殊字符
            for col in sita_df.columns:
                if sita_df[col].dtype == 'object':
                    sita_df[col] = sita_df[col].astype(str).str.strip()
            
            # 将CFNO和FLNO列转换为字符串类型并处理前导零
            sita_df['CFNO'] = sita_df['CFNO'].astype(str).apply(self.process_cfno)
            sita_df['FLNO'] = sita_df['FLNO'].astype(str).apply(self.process_flno)
            
            # 创建匹配结果字典
            match_dict = {}
            
            # 遍历SITA数据源，构建匹配字典
            for index, row in sita_df.iterrows():
                cfno = row['CFNO']
                flno = row['FLNO']
                adno = row['ADNO']
                hd = row['HD']
                
                # 使用处理后的CFNO和FLNO作为键
                key = (cfno, flno)
                
                # 如果键已存在，添加到列表中
                if key in match_dict:
                    match_dict[key].append((adno, hd))
                else:
                    match_dict[key] = [(adno, hd)]
            
            # 添加或获取zhx 数据源明细列
            if 'ZHX2数据源明细' not in self.current_df.columns:
                self.current_df['ZHX2数据源明细'] = ""
                self.all_columns.append('ZHX2数据源明细')
                if 'ZHX2数据源明细' not in self.selected_columns:
                    self.selected_columns.append('ZHX2数据源明细')
            
            # 遍历主数据，匹配并填充zhx2数据
            matched_count = 0
            for index, row in self.current_df.iterrows():
                cfno = row['CFNO']
                flno = row['FLNO']
                
                key = (cfno, flno)
                
                if key in match_dict:
                    # 获取匹配的sita数据
                    sita_items = match_dict[key]
                    
                    # 构建显示字符串
                    sita_text = "; ".join([f"{adno}({hd})" for adno, hd in sita_items])
                    
                    # zhx 数据源明细列
                    self.current_df.at[index, 'ZHX2数据源明细'] = sita_text
                    matched_count += 1
            
            # 更新原始数据
            self.original_df = self.current_df.copy()
            
            # 如果当前有搜索条件，重新应用搜索
            if self.search_term:
                self.search_flno()
            else:
                # 否则更新表格
                self.update_table()
            
            self.status_bar.config(text=f"已成功导入zhx2数据源，匹配了{matched_count}条记录")
            messagebox.showinfo("成功", f"已成功导入zhx2数据源，匹配了{matched_count}条记录")
            
            # 记录导入操作日志
            self.log_action(f"导入zhx2数据源: {file_path}，匹配{matched_count}条记录")
            
        except Exception as e:
            self.status_bar.config(text="导入zhx2数据源失败")
            messagebox.showerror("错误", f"导入zhx2数据源时出错: {str(e)}")
            self.log_action(f"导入zhx2数据源失败: {str(e)}")


    #导入南航数据源并匹配数据
    def import_csair_data(self):
        """导入南航数据源并匹配数据"""
        if self.current_df is None:
            messagebox.showinfo("提示", "请先导入主Excel文件")
            return
            
        # 获取上次南航数据源目录
        initial_dir = self.path_config.get("csair_data_dir", "")
        
        # 打开文件选择对话框
        file_path = filedialog.askopenfilename(
            title="选择南航数据源Excel文件",
            filetypes=[("Excel files", "*.xlsx *.xls")],
            initialdir=initial_dir
        )
        
        if not file_path:
            return
        
        try:
            # 更新上次南航数据源目录
            self.path_config["csair_data_dir"] = os.path.dirname(file_path)
            self.save_path_config()
            
            # 读取南航数据源
            self.status_bar.config(text=f"正在加载南航数据源: {file_path}")
            self.root.update()
            
            # 使用pandas读取南航数据源
            csair_df = pd.read_excel(file_path)
            
            # 检查南航数据源是否包含必要的列
            required_columns = ['CFNO', 'FLNO', 'HD', 'ADNO']
            missing_columns = [col for col in required_columns if col not in csair_df.columns]
            
            if missing_columns:
                messagebox.showerror("错误", f"南航数据源中缺少必要的列: {', '.join(missing_columns)}")
                return
            
            # 处理数据中的空格和特殊字符
            for col in csair_df.columns:
                if csair_df[col].dtype == 'object':
                    csair_df[col] = csair_df[col].astype(str).str.strip()
            
            # 将CFNO和FLNO列转换为字符串类型并处理前导零
            csair_df['CFNO'] = csair_df['CFNO'].astype(str).apply(self.process_cfno)
            csair_df['FLNO'] = csair_df['FLNO'].astype(str).apply(self.process_flno)
            
            # 创建匹配结果字典
            match_dict = {}
            
            # 遍历南航数据源，构建匹配字典
            for index, row in csair_df.iterrows():
                cfno = row['CFNO']
                flno = row['FLNO']
                adno = row['ADNO']
                hd = row['HD']
                
                # 使用处理后的CFNO和FLNO作为键
                key = (cfno, flno)
                
                # 如果键已存在，添加到列表中
                if key in match_dict:
                    match_dict[key].append((adno, hd))
                else:
                    match_dict[key] = [(adno, hd)]
            
            # 添加或获取南航数据源明细列
            if '南航数据源明细' not in self.current_df.columns:
                self.current_df['南航数据源明细'] = ""
                self.all_columns.append('南航数据源明细')
                if '南航数据源明细' not in self.selected_columns:
                    self.selected_columns.append('南航数据源明细')
            
            # 遍历主数据，匹配并填充南航数据
            matched_count = 0
            for index, row in self.current_df.iterrows():
                cfno = row['CFNO']
                flno = row['FLNO']
                
                key = (cfno, flno)
                
                if key in match_dict:
                    # 获取匹配的南航数据
                    csair_items = match_dict[key]
                    
                    # 构建显示字符串
                    csair_text = "; ".join([f"{adno}({hd})" for adno, hd in csair_items])
                    
                    # 填充到南航数据源明细列
                    self.current_df.at[index, '南航数据源明细'] = csair_text
                    matched_count += 1
            
            # 更新原始数据
            self.original_df = self.current_df.copy()
            
            # 如果当前有搜索条件，重新应用搜索
            if self.search_term:
                self.search_flno()
            else:
                # 否则更新表格
                self.update_table()
            
            self.status_bar.config(text=f"已成功导入南航数据源，匹配了{matched_count}条记录")
            messagebox.showinfo("成功", f"已成功导入南航数据源，匹配了{matched_count}条记录")
            
            # 记录导入操作日志
            self.log_action(f"导入南航数据源: {file_path}，匹配{matched_count}条记录")
            
        except Exception as e:
            self.status_bar.config(text="导入南航数据源失败")
            messagebox.showerror("错误", f"导入南航数据源时出错: {str(e)}")
            self.log_action(f"导入南航数据源失败: {str(e)}")
    
    def export_excel(self):
        """导出Excel文件"""
        if self.current_df is None:
            messagebox.showinfo("提示", "请先导入Excel文件")
            return
            
        try:
            # 获取上次导出目录
            initial_dir = self.path_config.get("export_dir", "")
            
            # 生成默认文件名（当前日期时间）
            default_filename = f"导出数据_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            
            # 打开文件保存对话框
            file_path = filedialog.asksaveasfilename(
                title="保存Excel文件",
                defaultextension=".xlsx",
                filetypes=[("Excel files", "*.xlsx")],
                initialdir=initial_dir,
                initialfile=default_filename
            )
            
            if not file_path:
                return
            
            # 更新上次导出目录
            self.path_config["export_dir"] = os.path.dirname(file_path)
            self.save_path_config()
            
            # 只导出当前选中的列
            export_df = self.current_df[self.selected_columns]
            
            # 导出Excel文件
            export_df.to_excel(file_path, index=False)
            
            self.status_bar.config(text=f"已成功导出文件: {file_path}")
            messagebox.showinfo("成功", f"文件已成功导出到: {file_path}")
            
            # 记录导出操作日志
            self.log_action(f"导出Excel文件: {file_path}")
            
        except Exception as e:
            self.status_bar.config(text="导出文件失败")
            messagebox.showerror("错误", f"导出文件时出错: {str(e)}")
            self.log_action(f"导出Excel文件失败: {str(e)}")
    
    def search_flno(self):
        """通过FLNO搜索表格数据"""
        if self.original_df is None:
            messagebox.showinfo("提示", "请先导入Excel文件")
            return
            
        # 获取搜索文本
        self.search_term = self.search_entry.get().strip()
        
        if not self.search_term:
            messagebox.showinfo("提示", "请输入搜索内容")
            return
            
        try:
            # 处理搜索文本（去除前导零和空格）
            processed_search_term = self.process_flno(self.search_term)
            
            if not processed_search_term:
                messagebox.showinfo("提示", "搜索内容处理后为空")
                return
                
            # 筛选匹配的行（使用向量化操作提高性能）
            filtered_df = self.original_df[self.original_df['FLNO'] == processed_search_term]
            
            if len(filtered_df) == 0:
                # 尝试模糊匹配，提供更友好的提示
                partial_matches = self.original_df[self.original_df['FLNO'].str.contains(processed_search_term, na=False)]
                
                if len(partial_matches) > 0:
                    messagebox.showinfo("提示", f"未找到完全匹配的FLNO '{self.search_term}'，但找到{len(partial_matches)}个部分匹配项")
                else:
                    messagebox.showinfo("提示", f"未找到FLNO为 '{self.search_term}' 的记录")
                return
                
            # 更新当前数据
            self.current_df = filtered_df
            
            # 更新表格
            self.update_table()
            
            self.status_bar.config(text=f"已找到 {len(filtered_df)} 条匹配记录")
            
            # 记录搜索操作日志
            self.log_action(f"搜索FLNO: {self.search_term}，找到{len(filtered_df)}条记录")
            
        except Exception as e:
            self.status_bar.config(text="搜索失败")
            messagebox.showerror("错误", f"搜索时出错: {str(e)}")
            self.log_action(f"搜索FLNO失败: {str(e)}")
    
    def clear_search(self):
        """清除搜索，恢复显示所有数据"""
        if self.original_df is not None:
            # 恢复原始数据
            self.current_df = self.original_df
            
            # 清空搜索框
            self.search_entry.delete(0, tk.END)
            self.search_term = ""
            
            # 更新表格
            self.update_table()
            
            self.status_bar.config(text=f"已显示全部 {len(self.current_df)} 条记录")
            
            # 记录清除搜索操作日志
            self.log_action("清除搜索，显示全部数据")
    
    def open_sita_message(self):
        """打开SITA报文文件"""
        # 获取上次报文文件目录
        initial_dir = self.path_config.get("message_file_dir", "")
        
        # 打开文件选择对话框
        file_path = filedialog.askopenfilename(
            title="选择SITA报文文件",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")],
            initialdir=initial_dir
        )
        
        if not file_path:
            return
            
        try:
            # 更新上次报文文件目录
            self.path_config["message_file_dir"] = os.path.dirname(file_path)
            self.save_path_config()
            
            # 读取文件内容
            with open(file_path, 'r', encoding='utf-8') as file:
                self.sita_message_content = file.read()
            
            # 更新报文文件路径显示
            self.sita_message_path = file_path
            display_path = file_path
            if len(display_path) > 60:
                display_path = "..." + display_path[-60:]
            self.message_path_label.config(text=f"当前报文文件: {display_path}")
            
            # 检查主数据是否包含表达式列
            if '表达式' not in self.current_df.columns:
                messagebox.showwarning("警告", "主数据中缺少'表达式'列，无法进行报文匹配")
                return
                
            # 执行报文匹配
            self.match_message_expression()
            
            self.status_bar.config(text=f"已成功加载报文文件: {file_path}")
            messagebox.showinfo("成功", f"已成功加载报文文件，共{len(self.sita_message_content)}个字符")
            
            # 记录打开报文操作日志
            self.log_action(f"打开报文文件: {file_path}")
            
        except Exception as e:
            self.status_bar.config(text="加载报文文件失败")
            messagebox.showerror("错误", f"加载报文文件时出错: {str(e)}")
            self.log_action(f"打开报文文件失败: {str(e)}")
    
    def match_message_expression(self):
        """使用表达式列内容匹配SITA报文"""
        if self.current_df is None or not self.sita_message_content:
            return
            
        # 添加或获取是否有sita报文列
        if '是否有sita报文' not in self.current_df.columns:
            self.current_df['是否有sita报文'] = ""
            self.all_columns.append('是否有sita报文')
            if '是否有sita报文' not in self.selected_columns:
                self.selected_columns.append('是否有sita报文')
        
        # 遍历主数据，使用表达式列内容匹配报文
        no_match_count = 0
        
        for index, row in self.current_df.iterrows():
            expression = row['表达式']
            
            # 跳过空表达式
            if pd.isna(expression) or not str(expression).strip():
                continue
                
            try:
                # 编译正则表达式
                pattern = re.compile(str(expression).strip())
                
                # 执行匹配
                match = pattern.search(self.sita_message_content)
                
                # 如果没有匹配到，标记为"没有sita报文"
                if not match:
                    self.current_df.at[index, '是否有sita报文'] = "没有sita报文"
                    no_match_count += 1
                else:
                    self.current_df.at[index, '是否有sita报文'] = ""
                    
            except re.error as e:
                # 正则表达式错误，标记为"表达式错误"
                self.current_df.at[index, '是否有sita报文'] = f"表达式错误: {str(e)}"
                no_match_count += 1
        
        # 更新原始数据
        self.original_df = self.current_df.copy()
        
        # 如果当前有搜索条件，重新应用搜索
        if self.search_term:
            self.search_flno()
        else:
            # 否则更新表格
            self.update_table()
        
        total_count = len(self.current_df)
        match_count = total_count - no_match_count
        
        self.status_bar.config(text=f"已完成匹配: {match_count}条匹配，{no_match_count}条未匹配")
        
        # 记录匹配操作日志
        self.log_action(f"执行报文匹配: {match_count}条匹配，{no_match_count}条未匹配")

if __name__ == "__main__":
    root = tk.Tk()
    app = ExcelImporter(root)
    root.mainloop()    

# 目前可以使用的版本v6.15
# 补充了zhx,zhx2数据源
# 文件路径历史记录：
# 添加了path_config.json配置文件，用于存储各种文件操作的历史路径
# 在文件选择对话框中使用上次的路径作为初始目录
# 每次成功选择文件后，自动更新对应类型的历史路径
# 操作日志记录：
# 配置了 logging 模块，将关键操作记录到datasource.log文件
# 日志文件采用 UTF-8 编码，确保中文不会乱码
# 记录的操作包括程序启动、文件导入导出、列选择更新、搜索等
# 用户体验优化：
# 为所有对话框添加了操作反馈，包括成功和失败信息
# 增强了错误处理机制，记录详细的错误信息到日志
# 优化了状态栏显示，提供更清晰的操作状态提示