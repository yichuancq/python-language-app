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
        
        # 按钮区域
        button_frame = ttk.Frame(self.main_frame)
        button_frame.grid(row=4, column=0, pady=10)
        
        ttk.Button(button_frame, text="解析报文", command=self.parse_message).grid(row=0, column=0, padx=5)
        ttk.Button(button_frame, text="清除", command=self.clear_all).grid(row=0, column=1, padx=5)
        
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
            
            if isinstance(parsed_data, list):
                # 处理多条航段信息
                for data in parsed_data:
                    self.result_tree.insert("", tk.END, values=(
                        data['route'],
                        data['date'],
                        data['adults'],
                        data['children'],
                        data['infants']
                    ))
                self.status_var.set(f"解析成功，共{len(parsed_data)}个航段")
            else:
                # 处理单条航段信息
                self.result_tree.insert("", tk.END, values=(
                    parsed_data['route'],
                    parsed_data['date'],
                    parsed_data['adults'],
                    parsed_data['children'],
                    parsed_data['infants']
                ))
                self.status_var.set("解析成功")
                
        except Exception as e:
            self.status_var.set(f"解析错误: {str(e)}")
    
    def clear_all(self):
        """清空输入文本框和结果表格"""
        self.message_text.delete(1.0, tk.END)
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)
        self.file_path_var.set("")
        self.status_var.set("已清空")
    
    def _parse_aviation_message(self, message):
        """解析航空报文内容"""
        # 初始化结果列表，处理多航段情况
        results = []
        
        # 提取航班基本信息
        date_match = re.search(r'/(\d{2})([A-Z]{3})(\d{2})', message)
        flight_date = '未知'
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
                flight_date = f"{year}-{month:02d}-{day}"
        
        # 机场代码映射表
        airport_map = {
            'CAN': '广州白云',
            'PEK': '北京首都',
            'SHA': '上海虹桥',
            'PVG': '上海浦东',
            'CTU': '成都双流',
            'LXA': '拉萨贡嘎',
            'KMG': '昆明长水',
            'HGH': '杭州萧山',
            'SZX': '深圳宝安',
            'CKG': '重庆江北',
            'XIY': '西安咸阳',
            'WUH': '武汉天河',
            'NKG': '南京禄口',
            'CGO': '郑州新郑',
            'TSN': '天津滨海',
            'DLC': '大连周水子',
            'CSX': '长沙黄花',
            'URC': '乌鲁木齐地窝堡',
            'SYX': '三亚凤凰国际机场',
            'TAO': '青岛流亭',
            'XMN': '厦门高崎',
            'KWE': '贵阳龙洞堡',
            'NNY': '南宁吴圩',
            'TYN': '太原武宿',
            'HAR': '哈尔滨太平',
            'FOC': '福州长乐',
            'SJW': '石家庄正定',
            'ZUH': '珠海金湾',
            'ZHA': '湛江机场',
            'LCX': '丽江三义',
            'DYG': '张家界荷花',
            'YTY': '沈阳桃仙',
            'JHG': '西双版纳嘎洒',
            'KHN': '南昌昌北',
            'MDG': '牡丹江海浪',
            'HLD': '海拉尔东山',
            'CZX': '常州奔牛',
            'WUX': '无锡硕放',
            'SHE': '沈阳桃仙',
            'NTG': '南通兴东',
            'YIW': '义乌机场',
            'HSN': '舟山普陀山',
            'XUZ': '徐州观音',
            'JMU': '佳木斯东郊',
            'HAK': '海口美兰',
            'BHY': '北海福成',
            'DAT': '大同云冈',
            'DQA': '大庆萨尔图',
            'JZH': '九寨沟黄龙',
            'KRL': '库尔勒机场',
            'KWL': '桂林两江',
            'NAO': '南充高坪',
            'NDG': '齐齐哈尔三家子',
            'PHX': '攀枝花保安营',
            'RLK': '呼伦贝尔东山',
            'RIZ': '日照山字河',
            'SHS': '喀什机场',
            'TCZ': '台州路桥',
            'TNA': '济南遥墙',
            'WNH': '温州龙湾',
            'WNZ': '温州永强',
            'WUS': '武夷山机场',
            'XIC': '西昌青山',
            'XNN': '西宁曹家堡',
            'YIN': '伊宁机场',
            'YCU': '运城张孝',
            'YIC': '宜昌三峡',
            'ZQZ': '衢州机场'
        }
        
        # 提取所有航段信息
        segment_pattern = r'\-([A-Z]{3})\.(\d+)/(\d+)/(\d+)'
        for match in re.finditer(segment_pattern, message):
            airport_code = match.group(1)
            adults = int(match.group(2))
            children = int(match.group(3))
            infants = int(match.group(4))
            
            # 构建结果字典
            results.append({
                'route': airport_map.get(airport_code, airport_code),
                'date': flight_date,
                'adults': adults,
                'children': children,
                'infants': infants
            })
        
        # 如果没有找到航段信息，返回默认结果
        if not results:
            return {
                'route': '未知',
                'date': flight_date,
                'adults': 0,
                'children': 0,
                'infants': 0
            }
        
        return results

if __name__ == "__main__":
    root = tk.Tk()
    app = AviationMessageParser(root)
    root.mainloop()    