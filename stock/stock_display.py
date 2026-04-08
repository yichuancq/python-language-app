import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import datetime
import threading
import time
import json
import random
from functools import lru_cache
import os

# 设置中文字体支持
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]

class StockApp:
    def __init__(self, root):
        self.root = root
        self.root.title("全球大企业股票数据显示应用")
        self.root.geometry("1200x800")
        
        # 初始化变量
        self.current_page = 1
        self.items_per_page = 10
        self.total_pages = 5  # 50个公司，每页10个
        self.selected_symbol = "AAPL"  # 默认选择苹果公司
        self.time_series_var = tk.StringVar(value="日线")
        self.plot_type_var = tk.StringVar(value="折线图")
        self.is_fetching = False
        
        # 创建全球前50大企业股票列表 (代码, 名称, 交易所)
        self.large_cap_companies = [
            ("AAPL", "苹果公司", "NASDAQ"),
            ("MSFT", "微软", "NASDAQ"),
            ("AMZN", "亚马逊", "NASDAQ"),
            ("GOOGL", "谷歌A类股", "NASDAQ"),
            ("GOOG", "谷歌C类股", "NASDAQ"),
            ("TSLA", "特斯拉", "NASDAQ"),
            ("META", "Meta Platforms", "NASDAQ"),
            ("BRK-A", "伯克希尔哈撒韦A类股", "NYSE"),
            ("BRK-B", "伯克希尔哈撒韦B类股", "NYSE"),
            ("NVDA", "英伟达", "NASDAQ"),
            ("TSM", "台积电", "NYSE"),
            ("V", "Visa", "NYSE"),
            ("JPM", "摩根大通", "NYSE"),
            ("UNH", "联合健康集团", "NYSE"),
            ("MA", "万事达卡", "NYSE"),
            ("PG", "宝洁", "NYSE"),
            ("XOM", "埃克森美孚", "NYSE"),
            ("HD", "家得宝", "NYSE"),
            ("BAC", "美国银行", "NYSE"),
            ("PFE", "辉瑞制药", "NYSE"),
            ("DIS", "迪士尼", "NYSE"),
            ("ADBE", "Adobe", "NASDAQ"),
            ("NFLX", "奈飞", "NASDAQ"),
            ("CRM", "Salesforce", "NYSE"),
            ("CMCSA", "康卡斯特", "NASDAQ"),
            ("INTC", "英特尔", "NASDAQ"),
            ("PEP", "百事可乐", "NASDAQ"),
            ("KO", "可口可乐", "NYSE"),
            ("NKE", "耐克", "NYSE"),
            ("ABBV", "艾伯维", "NYSE"),
            ("TMO", "赛默飞世尔科技", "NYSE"),
            ("AVGO", "博通公司", "NASDAQ"),
            ("CSCO", "思科系统", "NASDAQ"),
            ("MCD", "麦当劳", "NYSE"),
            ("ORCL", "甲骨文", "NYSE"),
            ("BMY", "百时美施贵宝", "NYSE"),
            ("LLY", "礼来制药", "NYSE"),
            ("AMGN", "安进公司", "NASDAQ"),
            ("HON", "霍尼韦尔国际", "NASDAQ"),
            ("UNP", "联合太平洋", "NYSE"),
            ("RTX", "雷神技术", "NYSE"),
            ("IBM", "国际商业机器", "NYSE"),
            ("WMT", "沃尔玛", "NYSE"),
            ("JNJ", "强生", "NYSE"),
            ("MRK", "默克公司", "NYSE"),
            ("ABT", "雅培公司", "NYSE"),
            ("GS", "高盛集团", "NYSE"),
            ("CAT", "卡特彼勒", "NYSE"),
            ("MMM", "3M公司", "NYSE"),
            ("CVX", "雪佛龙", "NYSE"),
        ]
        
        # 检查并创建模拟数据
        if not os.path.exists("stock.json"):
            self.generate_mock_data()
        
        # 加载模拟数据
        self.stock_data = self.load_stock_data()
        
        # 创建UI组件
        self.create_widgets()
        
        # 初始加载
        self.update_company_table()
        self.fetch_stock_data()
    
    def generate_mock_data(self):
        """生成模拟股票数据并保存到JSON文件"""
        mock_data = {}
        
        # 获取最近90天的日期
        dates = [(datetime.datetime.now() - datetime.timedelta(days=i)).strftime('%Y%m%d') for i in range(90)]
        
        for symbol, name, exchange in self.large_cap_companies:
            # 为每个公司生成随机价格数据
            base_price = random.uniform(50, 300)
            price_changes = [random.uniform(-5, 5) for _ in range(len(dates))]
            
            company_data = []
            prev_close = base_price
            
            for i, date in enumerate(dates):
                # 计算当日价格
                change = price_changes[i]
                close = round(prev_close + change, 2)
                open_price = round(prev_close * random.uniform(0.98, 1.02), 2)
                high = round(max(open_price, close) * random.uniform(1, 1.03), 2)
                low = round(min(open_price, close) * random.uniform(0.97, 1), 2)
                
                company_data.append({
                    "trade_date": date,
                    "open": open_price,
                    "high": high,
                    "low": low,
                    "close": close,
                    "pre_close": prev_close,
                    "change": close - prev_close,
                    "pct_chg": round((close - prev_close) / prev_close * 100, 2)
                })
                
                prev_close = close
            
            mock_data[symbol] = company_data
        
        # 保存到JSON文件
        with open("stock.json", "w", encoding="utf-8") as f:
            json.dump(mock_data, f, ensure_ascii=False, indent=2)
    
    def load_stock_data(self):
        """从JSON文件加载股票数据"""
        try:
            with open("stock.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            messagebox.showerror("错误", f"加载数据失败: {str(e)}")
            return {}
    
    def create_widgets(self):
        # 创建顶部框架 - 用于控制
        top_frame = ttk.Frame(self.root, padding="10")
        top_frame.pack(fill=tk.X)
        
        # 分页控制
        ttk.Label(top_frame, text="公司列表分页:").grid(row=0, column=0, padx=5, pady=5)
        self.prev_button = ttk.Button(top_frame, text="上一页", command=self.prev_page)
        self.prev_button.grid(row=0, column=1, padx=5, pady=5)
        
        self.page_label = ttk.Label(top_frame, text=f"第 {self.current_page} 页 / 共 {self.total_pages} 页")
        self.page_label.grid(row=0, column=2, padx=5, pady=5)
        
        self.next_button = ttk.Button(top_frame, text="下一页", command=self.next_page)
        self.next_button.grid(row=0, column=3, padx=5, pady=5)
        
        # 时间序列选择
        ttk.Label(top_frame, text="时间序列:").grid(row=0, column=4, padx=5, pady=5)
        time_series_options = ["日线", "周线", "月线"]
        ttk.Combobox(top_frame, textvariable=self.time_series_var, values=time_series_options, width=10).grid(row=0, column=5, padx=5, pady=5)
        
        # 图表类型选择
        ttk.Label(top_frame, text="图表类型:").grid(row=0, column=6, padx=5, pady=5)
        plot_type_options = ["折线图", "柱状图"]
        ttk.Combobox(top_frame, textvariable=self.plot_type_var, values=plot_type_options, width=10).grid(row=0, column=7, padx=5, pady=5)
        
        # 刷新模拟数据按钮
        self.refresh_button = ttk.Button(top_frame, text="刷新模拟数据", command=self.refresh_mock_data)
        self.refresh_button.grid(row=0, column=8, padx=10, pady=5)
        
        # 创建分割框架
        split_frame = ttk.Frame(self.root)
        split_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 创建左侧框架 - 用于显示公司列表
        left_frame = ttk.LabelFrame(split_frame, text="全球前50大企业", padding="10")
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 创建公司表格
        columns = ("代码", "名称", "交易所", "最新价格", "涨跌幅(%)")
        self.company_table = ttk.Treeview(left_frame, columns=columns, show="headings", height=20)
        
        for col in columns:
            self.company_table.heading(col, text=col)
            if col == "名称":
                self.company_table.column(col, width=150, anchor=tk.W)
            else:
                self.company_table.column(col, width=100, anchor=tk.CENTER)
        
        # 绑定选择事件
        self.company_table.bind("<<TreeviewSelect>>", self.on_company_select)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(left_frame, orient=tk.VERTICAL, command=self.company_table.yview)
        self.company_table.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.company_table.pack(fill=tk.BOTH, expand=True)
        
        # 创建右侧框架 - 用于显示股票数据和图表
        right_frame = ttk.LabelFrame(split_frame, text="股票详情", padding="10")
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        
        # 创建股票信息框架
        info_frame = ttk.Frame(right_frame)
        info_frame.pack(fill=tk.X)
        
        # 显示当前选中的公司
        self.selected_company_var = tk.StringVar(value="当前选择: 苹果公司 (AAPL)")
        ttk.Label(info_frame, textvariable=self.selected_company_var, font=("SimHei", 12, "bold")).pack(anchor=tk.W, pady=(0, 10))
        
        # 创建股票数据表格
        columns = ("日期", "开盘价", "最高价", "最低价", "收盘价", "涨跌幅(%)")
        self.stock_table = ttk.Treeview(right_frame, columns=columns, show="headings", height=10)
        
        for col in columns:
            self.stock_table.heading(col, text=col)
            self.stock_table.column(col, width=100, anchor=tk.CENTER)
        
        self.stock_table.pack(fill=tk.BOTH, expand=True)
        
        # 创建图表区域
        chart_frame = ttk.Frame(right_frame, padding="10")
        chart_frame.pack(fill=tk.BOTH, expand=True)
        
        self.figure, self.ax = plt.subplots(figsize=(8, 4))
        self.canvas = FigureCanvasTkAgg(self.figure, master=chart_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # 创建状态栏
        self.status_var = tk.StringVar(value="就绪")
        ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W).pack(side=tk.BOTTOM, fill=tk.X)
    
    def update_company_table(self):
        """更新公司表格显示"""
        # 清空表格
        for item in self.company_table.get_children():
            self.company_table.delete(item)
        
        # 计算当前页显示的公司
        start_idx = (self.current_page - 1) * self.items_per_page
        end_idx = min(start_idx + self.items_per_page, len(self.large_cap_companies))
        
        # 填充表格数据
        for symbol, name, exchange in self.large_cap_companies[start_idx:end_idx]:
            # 获取最新价格信息
            if symbol in self.stock_data and self.stock_data[symbol]:
                latest_data = self.stock_data[symbol][-1]
                latest_price = latest_data['close']
                pct_chg = latest_data['pct_chg']
                
                # 根据涨跌幅设置颜色
                tag = "up" if pct_chg > 0 else "down" if pct_chg < 0 else ""
                
                # 高亮显示当前选中的公司
                if symbol == self.selected_symbol:
                    tag = "selected"
                
                self.company_table.insert("", tk.END, values=(symbol, name, exchange, latest_price, pct_chg), tags=(tag,))
            else:
                self.company_table.insert("", tk.END, values=(symbol, name, exchange, "N/A", "N/A"))
        
        # 设置涨跌颜色
        self.company_table.tag_configure("up", foreground="red")  # 上涨红色
        self.company_table.tag_configure("down", foreground="green")  # 下跌绿色
        self.company_table.tag_configure("selected", background="#a6c9e2")  # 选中项背景色
        
        # 更新页码显示
        self.page_label.config(text=f"第 {self.current_page} 页 / 共 {self.total_pages} 页")
        
        # 禁用/启用分页按钮
        self.prev_button.config(state=tk.NORMAL if self.current_page > 1 else tk.DISABLED)
        self.next_button.config(state=tk.NORMAL if self.current_page < self.total_pages else tk.DISABLED)
    
    def prev_page(self):
        """上一页"""
        if self.current_page > 1:
            self.current_page -= 1
            self.update_company_table()
    
    def next_page(self):
        """下一页"""
        if self.current_page < self.total_pages:
            self.current_page += 1
            self.update_company_table()
    
    def on_company_select(self, event):
        """处理公司选择事件"""
        selected_items = self.company_table.selection()
        if not selected_items:
            return
        
        item = selected_items[0]
        symbol = self.company_table.item(item, "values")[0]
        
        if symbol != self.selected_symbol:
            self.selected_symbol = symbol
            self.update_company_table()  # 刷新表格以高亮显示选中项
            self.fetch_stock_data()
    
    def refresh_mock_data(self):
        """刷新模拟数据"""
        self.is_fetching = True
        self.refresh_button.config(state=tk.DISABLED)
        self.status_var.set("正在生成新的模拟数据...")
        self.root.update()
        
        threading.Thread(target=self._refresh_mock_data, daemon=True).start()
    
    def _refresh_mock_data(self):
        try:
            self.generate_mock_data()
            self.stock_data = self.load_stock_data()
            self.root.after(0, lambda: messagebox.showinfo("成功", "模拟数据已刷新"))
            self.root.after(0, lambda: self.update_company_table())
            self.root.after(0, lambda: self.fetch_stock_data())
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("错误", f"生成模拟数据失败: {str(e)}"))
        finally:
            self.root.after(0, lambda: setattr(self, 'is_fetching', False))
            self.root.after(0, lambda: self.refresh_button.config(state=tk.NORMAL))
    
    def fetch_stock_data(self):
        """获取并显示股票数据"""
        if self.is_fetching:
            return
        
        self.is_fetching = True
        self.status_var.set(f"正在加载 {self.selected_symbol} 数据...")
        self.root.update()
        
        threading.Thread(target=self._fetch_and_display, daemon=True).start()
    
    def _fetch_and_display(self):
        try:
            # 从模拟数据中获取股票数据
            if self.selected_symbol not in self.stock_data:
                self.root.after(0, lambda: messagebox.showerror("错误", f"未找到股票 {self.selected_symbol} 的数据"))
                self.root.after(0, lambda: self.status_var.set(f"错误: 未找到数据"))
                return
            
            # 获取股票名称
            stock_name = next((name for code, name, exchange in self.large_cap_companies if code == self.selected_symbol), self.selected_symbol)
            self.root.after(0, lambda: self.selected_company_var.set(f"当前选择: {stock_name} ({self.selected_symbol})"))
            
            # 获取该股票的所有数据
            all_data = self.stock_data[self.selected_symbol]
            
            # 根据时间序列筛选数据
            time_series = self.time_series_var.get()
            if time_series == "日线":
                data = all_data
            elif time_series == "周线":
                # 简单处理：每5个交易日取一个
                data = all_data[::5]
            else:  # 月线
                # 简单处理：每20个交易日取一个
                data = all_data[::20]
            
            if not data:
                self.root.after(0, lambda: messagebox.showerror("错误", f"未找到股票 {self.selected_symbol} 的{time_series}数据"))
                self.root.after(0, lambda: self.status_var.set(f"错误: 未找到数据"))
                return
            
            # 提取日期和收盘价
            dates = [item['trade_date'] for item in data]
            close_prices = [item['close'] for item in data]
            
            # 格式化日期
            dates = [date[:4] + '-' + date[4:6] + '-' + date[6:] for date in dates]
            
            # 更新UI
            self.root.after(0, lambda: self.update_chart(dates, close_prices, stock_name, time_series))
            self.root.after(0, lambda: self.update_stock_table(data))
            self.root.after(0, lambda: self.status_var.set(f"数据更新于: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"))
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("错误", f"发生未知错误: {str(e)}"))
            self.root.after(0, lambda: self.status_var.set(f"错误: {str(e)}"))
        finally:
            self.root.after(0, lambda: setattr(self, 'is_fetching', False))
    
    def update_chart(self, dates, prices, symbol, title):
        """更新图表显示"""
        self.ax.clear()
        
        # 限制显示的日期数量，避免过于拥挤
        if len(dates) > 30:
            step = len(dates) // 30
            dates = dates[::step]
            prices = prices[::step]
        
        if self.plot_type_var.get() == "折线图":
            self.ax.plot(dates, prices, 'b-', linewidth=2)
        else:  # 柱状图
            self.ax.bar(dates, prices, color='blue')
        
        self.ax.set_title(f"{symbol} {title}")
        self.ax.set_xlabel("日期")
        self.ax.set_ylabel("价格")
        self.ax.tick_params(axis='x', rotation=45)
        
        self.figure.tight_layout()
        self.canvas.draw()
    
    def update_stock_table(self, data):
        """更新股票表格显示"""
        # 清空表格
        for item in self.stock_table.get_children():
            self.stock_table.delete(item)
        
        # 填充表格数据
        for item in data:
            date = item['trade_date']
            date = f"{date[:4]}-{date[4:6]}-{date[6:]}"
            open_price = item['open']
            high = item['high']
            low = item['low']
            close = item['close']
            pct_chg = item['pct_chg']
            
            # 根据涨跌幅设置颜色
            tag = "up" if pct_chg > 0 else "down" if pct_chg < 0 else ""
            
            self.stock_table.insert("", tk.END, values=(date, open_price, high, low, close, pct_chg), tags=(tag,))
        
        # 设置涨跌颜色
        self.stock_table.tag_configure("up", foreground="red")  # 上涨红色
        self.stock_table.tag_configure("down", foreground="green")  # 下跌绿色

if __name__ == "__main__":
    root = tk.Tk()
    app = StockApp(root)
    root.mainloop()    