import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import pandas as pd
import re
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
import threading
import queue
from message_parser import parse_flight_message  # 导入独立的解析模块

class FlightMessageParser:
    def __init__(self, root):
        self.root = root
        self.root.title("航班报文解析工具")
        self.root.geometry("1100x600")
        
        # 创建样式
        self.style = ttk.Style()
        self.style.configure("AdultZero.Treeview", background="#FFFFE0")  # 淡黄色背景
        self.style.configure("ParsingFailed.Treeview", background="#FFE4E1")  # 浅红色背景
        
        # 创建菜单栏
        self.create_menu()
        
        # 创建主框架
        main_frame = ttk.Frame(root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建线程配置框架
        config_frame = ttk.Frame(main_frame, padding="5")
        config_frame.pack(fill=tk.X)
        
        ttk.Label(config_frame, text="每个线程处理的报文数:").pack(side=tk.LEFT, padx=5)
        self.threads_var = tk.StringVar(value="50")
        ttk.Entry(config_frame, textvariable=self.threads_var, width=5).pack(side=tk.LEFT, padx=5)
        
        # 创建表格
        self.create_table(main_frame)
        
        # 创建状态栏
        status_frame = ttk.Frame(root)
        status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        ttk.Label(status_frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W).pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        self.progress_var = tk.StringVar()
        self.progress_var.set("")
        ttk.Label(status_frame, textvariable=self.progress_var, relief=tk.SUNKEN, anchor=tk.E, width=15).pack(side=tk.RIGHT)
        
        # 存储解析结果的DataFrame
        self.parsed_data = pd.DataFrame()
        self.lock = threading.Lock()  # 用于线程安全
        self.total_messages = 0
        self.processed_messages = 0
        self.ui_queue = queue.Queue()  # 用于线程间通信
        self.is_parsing = False  # 解析状态标志
        
        # 启动UI更新循环
        self.root.after(100, self.process_ui_updates)

    def create_menu(self):
        """创建菜单栏"""
        menubar = tk.Menu(self.root)
        
        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="打开文件", command=self.open_file, accelerator="Ctrl+O")
        file_menu.add_command(label="导出Excel", command=self.export_to_excel, accelerator="Ctrl+E")
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit, accelerator="Ctrl+Q")
        menubar.add_cascade(label="文件", menu=file_menu)
        
        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="关于", command=self.show_about)
        menubar.add_cascade(label="帮助", menu=help_menu)
        
        self.root.config(menu=menubar)
        
        # 绑定快捷键
        self.root.bind("<Control-o>", lambda event: self.open_file())
        self.root.bind("<Control-e>", lambda event: self.export_to_excel())
        self.root.bind("<Control-q>", lambda event: self.root.quit())

    def create_table(self, parent):
        """创建表格用于显示解析结果"""
        # 创建表格框架
        table_frame = ttk.LabelFrame(parent, text="解析结果", padding="10")
        table_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建滚动条
        scrollbar = ttk.Scrollbar(table_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 创建表格
        columns = ("报文时间", "航班号", "机号", "执飞日期", "出发地", "目的地", "成人数量", "儿童数量", "婴儿数量", "托运行李", "自理行李", "报文类型", "fexd")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", yscrollcommand=scrollbar.set)
        
        # 设置列宽和列标题
        for col in columns:
            self.tree.heading(col, text=col)
            if col == "报文类型":
                self.tree.column(col, width=80, anchor=tk.CENTER)
            elif col == "fexd":
                self.tree.column(col, width=100, anchor=tk.CENTER)
            else:
                self.tree.column(col, width=100, anchor=tk.CENTER)
        
        self.tree.pack(fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.tree.yview)
        
        # 创建按钮框架
        button_frame = ttk.Frame(parent, padding="10")
        button_frame.pack(fill=tk.X)
        
        # 添加按钮
        open_button = ttk.Button(button_frame, text="打开文件", command=self.open_file)
        open_button.pack(side=tk.LEFT, padx=5)
        
        export_button = ttk.Button(button_frame, text="导出Excel", command=self.export_to_excel)
        export_button.pack(side=tk.LEFT, padx=5)

    def open_file(self):
        """打开文件对话框并解析文件内容"""
        if self.is_parsing:
            messagebox.showinfo("提示", "正在解析文件，请等待...")
            return
            
        file_path = filedialog.askopenfilename(
            title="选择报文文件",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        
        if file_path:
            try:
                # 重置所有状态
                self.reset_state()
                
                self.status_var.set(f"正在准备解析文件: {file_path}")
                self.progress_var.set("")
                self.root.update()
                
                # 在线程中处理文件解析
                self.is_parsing = True
                threading.Thread(target=self.parse_file_in_thread, args=(file_path,), daemon=True).start()
            except Exception as e:
                messagebox.showerror("错误", f"打开文件时出错: {str(e)}")
                self.status_var.set("就绪")
                self.is_parsing = False

    def reset_state(self):
        """重置所有解析状态和数据"""
        # 清空表格和数据
        self.parsed_data = pd.DataFrame()
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 重置计数器
        self.total_messages = 0
        self.processed_messages = 0
        
        # 清空UI显示
        self.status_var.set("就绪")
        self.progress_var.set("")

    def parse_file_in_thread(self, file_path):
        """在单独线程中解析文件"""
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                content = file.read()
            
            # 使用 Message RCV 作为报文分割符
            message_separator = r'(?=Message RCV)'
            messages = [msg.strip() for msg in re.split(message_separator, content) if msg.strip()]
            
            self.total_messages = len(messages)
            self.processed_messages = 0
            
            # 更新UI
            self.ui_queue.put(("status", f"文件包含 {self.total_messages} 条报文"))
            self.ui_queue.put(("progress", f"0/{self.total_messages}"))
            
            # 获取每个线程处理的报文数
            try:
                messages_per_thread = int(self.threads_var.get())
                if messages_per_thread <= 0:
                    messages_per_thread = 50
                    self.ui_queue.put(("status", "每个线程处理的报文数必须大于0，已设置为默认值50"))
                    self.ui_queue.put(("threads_var", "50"))
            except ValueError:
                messages_per_thread = 50
                self.ui_queue.put(("status", "每个线程处理的报文数必须是整数，已设置为默认值50"))
                self.ui_queue.put(("threads_var", "50"))
            
            # 分块处理报文
            chunks = [messages[i:i+messages_per_thread] for i in range(0, len(messages), messages_per_thread)]
            
            # 计算线程数量
            num_threads = len(chunks)
            self.ui_queue.put(("status", f"将使用 {num_threads} 个线程处理"))
            
            # 使用线程池处理
            with ThreadPoolExecutor(max_workers=num_threads) as executor:
                for chunk in chunks:
                    executor.submit(self.process_message_chunk, chunk)
            
            self.ui_queue.put(("status", f"解析完成，共解析 {self.total_messages} 条报文"))
            self.ui_queue.put(("progress", f"{self.total_messages}/{self.total_messages}"))
        except Exception as e:
            self.ui_queue.put(("error", f"解析文件时出错: {str(e)}"))
        finally:
            self.ui_queue.put(("parsing_complete",))
            self.is_parsing = False

    def process_message_chunk(self, messages):
        """处理一块报文"""
        chunk_results = []
        
        for msg in messages:
            # 调用独立模块中的解析函数
            parsed_msg = parse_flight_message(msg)
            if parsed_msg:
                chunk_results.append(parsed_msg)
            
            # 更新处理进度
            with self.lock:
                self.processed_messages += 1
                
                # 每处理10条报文更新一次UI，减少UI更新频率
                if self.processed_messages % 10 == 0 or self.processed_messages == self.total_messages:
                    self.ui_queue.put(("status", f"正在解析文件: {self.processed_messages}/{self.total_messages}"))
                    self.ui_queue.put(("progress", f"{self.processed_messages}/{self.total_messages}"))
        
        # 将结果添加到主DataFrame
        if chunk_results:
            with self.lock:
                # 使用队列更新UI
                self.ui_queue.put(("add_data", chunk_results))

    def process_ui_updates(self):
        """处理UI更新队列"""
        while not self.ui_queue.empty():
            try:
                msg_type, *args = self.ui_queue.get()
                
                if msg_type == "status":
                    self.status_var.set(args[0])
                elif msg_type == "progress":
                    self.progress_var.set(args[0])
                elif msg_type == "threads_var":
                    self.threads_var.set(args[0])
                elif msg_type == "add_data":
                    new_df = pd.DataFrame(args[0])
                    self.parsed_data = pd.concat([self.parsed_data, new_df], ignore_index=True)
                    
                    # 在表格中显示新解析的数据，设置适当的标签
                    for _, row in new_df.iterrows():
                        adult_count = row['成人数量']
                        flight_number = row['航班号']
                        aircraft_number = row['机号']
                        tags = ()
                        
                        # 检查成人数量是否为0或空
                        if adult_count == 0 or adult_count == "" or pd.isna(adult_count):
                            tags += ("adult_zero",)
                        
                        # 检查航班号或机号是否未识别
                        if flight_number == "未识别" or aircraft_number == "未识别":
                            tags += ("parsing_failed",)
                        
                        self.tree.insert("", tk.END, values=list(row), tags=tags)
                    
                    # 应用标签样式
                    self.tree.tag_configure("adult_zero", background="#FFFFE0")  # 淡黄色背景
                    self.tree.tag_configure("parsing_failed", background="#FFE4E1")  # 浅红色背景
                    
                elif msg_type == "error":
                    messagebox.showerror("错误", args[0])
                elif msg_type == "parsing_complete":
                    self.status_var.set("就绪")
            except Exception as e:
                print(f"处理UI更新时出错: {str(e)}")
        
        # 继续检查队列
        self.root.after(100, self.process_ui_updates)

    def display_data_in_table(self):
        """在表格中显示解析结果"""
        # 清空表格
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 添加数据到表格，设置适当的标签
        for _, row in self.parsed_data.iterrows():
            adult_count = row['成人数量']
            flight_number = row['航班号']
            aircraft_number = row['机号']
            tags = ()
            
            # 检查成人数量是否为0或空
            if adult_count == 0 or adult_count == "" or pd.isna(adult_count):
                tags += ("adult_zero",)
            
            # 检查航班号或机号是否未识别
            if flight_number == "未识别" or aircraft_number == "未识别":
                tags += ("parsing_failed",)
            
            self.tree.insert("", tk.END, values=list(row), tags=tags)
        
        # 应用标签样式
        self.tree.tag_configure("adult_zero", background="#FFFFE0")  # 淡黄色背景
        self.tree.tag_configure("parsing_failed", background="#FFE4E1")  # 浅红色背景

    def export_to_excel(self):
        """导出解析结果到Excel文件"""
        if self.parsed_data.empty:
            messagebox.showinfo("提示", "没有数据可导出")
            return
        
        try:
            file_path = filedialog.asksaveasfilename(
                title="保存Excel文件",
                defaultextension=".xlsx",
                filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")]
            )
            
            if file_path:
                self.status_var.set(f"正在导出Excel文件: {file_path}")
                self.progress_var.set("")
                self.root.update()
                
                # 导出到Excel
                self.parsed_data.to_excel(file_path, index=False)
                
                self.status_var.set(f"导出完成: {file_path}")
                self.progress_var.set(f"{len(self.parsed_data)}/{len(self.parsed_data)}")
                messagebox.showinfo("成功", f"Excel文件已导出到: {file_path}")
        except Exception as e:
            messagebox.showerror("错误", f"导出Excel文件时出错: {str(e)}")
            self.status_var.set("就绪")
            self.progress_var.set(f"{len(self.parsed_data)}/{len(self.parsed_data)}" if not self.parsed_data.empty else "")

    def show_about(self):
        """显示关于对话框"""
        messagebox.showinfo(
            "关于",
            "航班报文解析工具 v1.0\n\n"
            "该工具用于解析特定格式的航班报文，\n"
            "提取关键信息并以表格形式展示，支持导出Excel。\n\n"
            "支持的报文类型: CPM, MVT, COR, UCM\n\n"
            "开发日期: 2025年7月"
        )

if __name__ == "__main__":
    root = tk.Tk()
    app = FlightMessageParser(root)
    root.mainloop()        