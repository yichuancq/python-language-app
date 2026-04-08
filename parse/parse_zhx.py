import tkinter as tk
from tkinter import filedialog, scrolledtext, ttk
import re
from datetime import datetime

class AviationMessageParser:
    def __init__(self, root):
        self.root = root
        self.root.title("航空报文解析工具")
        self.root.geometry("900x600")
        self.root.minsize(800, 500)
        
        # 设置中文字体支持
        self.root.option_add("*Font", "SimHei 10")
        
        # 创建主框架
        self.main_frame = ttk.Frame(root, padding="10")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        ttk.Label(self.main_frame, text="航空报文解析工具", font=("SimHei", 16, "bold")).grid(
            row=0, column=0, columnspan=2, pady=10
        )
        
        # 文件路径和打开文件按钮
        file_frame = ttk.Frame(self.main_frame)
        file_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        self.file_path_var = tk.StringVar()
        ttk.Label(file_frame, text="文件路径:").grid(row=0, column=0, padx=5)
        ttk.Entry(file_frame, textvariable=self.file_path_var, width=60).grid(
            row=0, column=1, padx=5, sticky=(tk.W, tk.E)
        )
        ttk.Button(file_frame, text="打开文件", command=self.open_file).grid(row=0, column=2, padx=5)
        
        file_frame.columnconfigure(1, weight=1)
        
        # 报文输入区域
        ttk.Label(self.main_frame, text="报文内容:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.message_text = scrolledtext.ScrolledText(self.main_frame, width=50, height=15)
        self.message_text.grid(row=3, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        # 解析按钮
        ttk.Button(self.main_frame, text="解析报文", command=self.parse_message).grid(
            row=4, column=0, pady=10
        )
        
        # 解析结果区域
        ttk.Label(self.main_frame, text="解析结果:").grid(row=2, column=1, sticky=tk.W, pady=5)
        
        # 创建表格
        columns = ("航线", "日期", "成人", "儿童", "婴儿")
        self.result_tree = ttk.Treeview(self.main_frame, columns=columns, show="headings")
        
        for col in columns:
            self.result_tree.heading(col, text=col)
            self.result_tree.column(col, width=100, anchor=tk.CENTER)
        
        self.result_tree.grid(row=3, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(self.main_frame, orient=tk.VERTICAL, command=self.result_tree.yview)
        self.result_tree.configure(yscroll=scrollbar.set)
        scrollbar.grid(row=3, column=2, sticky=(tk.N, tk.S))
        
        # 状态区域
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        ttk.Label(self.main_frame, textvariable=self.status_var).grid(
            row=4, column=1, sticky=tk.W, pady=10
        )
        
        # 设置网格权重，使文本区域和表格可以拉伸
        self.main_frame.columnconfigure(0, weight=1)
        self.main_frame.columnconfigure(1, weight=1)
        self.main_frame.rowconfigure(3, weight=1)
        
    def open_file(self):
        """打开文件对话框并读取文件内容"""
        file_path = filedialog.askopenfilename(
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        if file_path:
            self.file_path_var.set(file_path)
            try:
                with open(file_path, 'r', encoding='utf-8') as file:
                    content = file.read()
                    self.message_text.delete(1.0, tk.END)
                    self.message_text.insert(tk.END, content)
                self.status_var.set(f"已加载文件: {file_path}")
            except Exception as e:
                self.status_var.set(f"读取文件错误: {str(e)}")
    
    def parse_message(self):
        """解析航空报文"""
        message = self.message_text.get(1.0, tk.END).strip()
        if not message:
            self.status_var.set("请输入报文内容或打开文件")
            return
        
        try:
            # 清空表格
            for item in self.result_tree.get_children():
                self.result_tree.delete(item)
                
            # 解析报文
            parsed_data = self._parse_aviation_message(message)
            
            if parsed_data:
                # 添加解析结果到表格
                self.result_tree.insert("", tk.END, values=(
                    parsed_data['route'],
                    parsed_data['date'],
                    parsed_data['adults'],
                    parsed_data['children'],
                    parsed_data['infants']
                ))
                self.status_var.set("解析成功")
            else:
                self.status_var.set("未能解析报文，请检查格式")
                
        except Exception as e:
            self.status_var.set(f"解析错误: {str(e)}")
    
    def _parse_aviation_message(self, message):
        """解析航空报文内容"""
        # 初始化结果字典
        result = {
            'route': '未知',
            'date': '未知',
            'adults': 0,
            'children': 0,
            'infants': 0
        }
        
        # 提取日期信息
        date_match = re.search(r'/(\d{2})([A-Z]{3})(\d{2})', message)
        if date_match:
            day, month_str, year = date_match.groups()
            month_map = {
                'JAN': 1, 'FEB': 2, 'MAR': 3, 'APR': 4,
                'MAY': 5, 'JUN': 6, 'JUL': 7, 'AUG': 8,
                'SEP': 9, 'OCT': 10, 'NOV': 11, 'DEC': 12
            }
            if month_str in month_map:
                month = month_map[month_str]
                year = 2000 + int(year)  # 假设年份为2000+
                result['date'] = f"{year}-{month:02d}-{day}"
        
        # 提取航线信息 (假设格式为 -CAN 或类似)
        route_match = re.search(r'-(CAN|PEK|SHA|CTU|LXA|KMG)', message)
        if route_match:
            airport_code = route_match.group(1)
            airport_map = {
                'CAN': '广州白云',
                'PEK': '北京首都',
                'SHA': '上海虹桥',
                'CTU': '成都双流',
                'LXA': '拉萨贡嘎',
                'KMG': '昆明长水'
            }
            result['route'] = airport_map.get(airport_code, airport_code)
        
        # 提取乘客信息 (-CAN.157/2/0 格式)
        pax_match = re.search(r'-([A-Z]{3})\.(\d+)/(\d+)/(\d+)', message)
        if pax_match:
            result['adults'] = int(pax_match.group(2))
            result['children'] = int(pax_match.group(3))
            result['infants'] = int(pax_match.group(4))
        
        return result

if __name__ == "__main__":
    root = tk.Tk()
    app = AviationMessageParser(root)
    root.mainloop()    