import tkinter as tk
from tkinter import scrolledtext, messagebox, ttk
import requests
from bs4 import BeautifulSoup
import re
import logging
import datetime
import os
from urllib.parse import urlparse
import threading
import webbrowser

class ProductScraperApp:
    def __init__(self, root):
        self.root = root
        self.root.title("商品信息抓取工具")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)
        
        # 设置中文字体支持
        self.root.option_add("*Font", "SimHei 10")
        
        # 配置日志
        self.setup_logging()
        
        # 创建界面
        self.create_widgets()
        
        self.logger.info("应用已启动")
        
    def setup_logging(self):
        """配置日志记录"""
        # 创建日志目录
        if not os.path.exists("logs"):
            os.makedirs("logs")
            
        # 获取当前日期作为日志文件名
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        log_file = f"logs/{today}_scraper.log"
        
        # 配置日志
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(levelname)s - %(message)s",
            handlers=[
                logging.FileHandler(log_file, encoding="utf-8"),
                logging.StreamHandler()
            ]
        )
        
        self.logger = logging.getLogger("ProductScraper")
        
    def create_widgets(self):
        """创建界面组件"""
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # URL输入部分
        url_frame = ttk.LabelFrame(main_frame, text="商品链接", padding="10")
        url_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(url_frame, text="请输入商品链接:").grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)
        
        self.url_entry = ttk.Entry(url_frame, width=70)
        self.url_entry.grid(row=0, column=1, padx=5, pady=5, sticky=tk.EW)
        self.url_entry.insert(0, "https://2.taobao.com/item.htm?id=xxxx")
        
        self.scrape_button = ttk.Button(url_frame, text="开始抓取", command=self.start_scrape)
        self.scrape_button.grid(row=0, column=2, padx=5, pady=5)
        
        # 商品信息展示部分
        info_frame = ttk.LabelFrame(main_frame, text="商品信息", padding="10")
        info_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 创建表格布局
        grid_frame = ttk.Frame(info_frame)
        grid_frame.pack(fill=tk.BOTH, expand=True)
        
        # 商品信息字段
        fields = ["商品名称:", "型号:", "价格:", "所在区域:", "链接:"]
        self.info_vars = {field: tk.StringVar() for field in fields}
        
        for i, field in enumerate(fields):
            ttk.Label(grid_frame, text=field).grid(row=i, column=0, padx=5, pady=5, sticky=tk.W)
            value_label = ttk.Label(grid_frame, textvariable=self.info_vars[field], wraplength=600, anchor=tk.W)
            value_label.grid(row=i, column=1, padx=5, pady=5, sticky=tk.W)
        
        # 日志部分
        log_frame = ttk.LabelFrame(main_frame, text="操作日志", padding="10")
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, height=10)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # 状态栏
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # 配置列和行的权重，使界面可伸缩
        url_frame.columnconfigure(1, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)
        info_frame.columnconfigure(1, weight=1)
        
    def start_scrape(self):
        """开始抓取商品信息"""
        url = self.url_entry.get().strip()
        
        if not url:
            messagebox.showerror("错误", "请输入商品链接")
            return
            
        # 检查URL格式
        if not url.startswith(('http://', 'https://')):
            messagebox.showerror("错误", "无效的URL格式")
            return
            
        # 在新线程中执行抓取，避免UI卡顿
        self.status_var.set("正在抓取...")
        self.scrape_button.config(state=tk.DISABLED)
        threading.Thread(target=self.scrape_product, args=(url,), daemon=True).start()
        
    def scrape_product(self, url):
        """抓取商品信息"""
        try:
            self.log("开始抓取商品信息: " + url)
            self.logger.info(f"开始抓取: {url}")
            
            # 设置请求头，模拟浏览器访问
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.8,en;q=0.6',
                'Connection': 'keep-alive',
            }
            
            # 发送请求
            response = requests.get(url, headers=headers, timeout=10)
            
            # 检查响应状态
            if response.status_code != 200:
                error_msg = f"请求失败，状态码: {response.status_code}"
                self.log(error_msg)
                self.logger.error(error_msg)
                self.root.after(0, lambda: messagebox.showerror("错误", error_msg))
                return
                
            # 解析HTML内容
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 根据不同平台使用不同的解析策略
            domain = urlparse(url).netloc
            
            if '2.taobao.com' in domain or 'fish.jd.com' in domain:  # 咸鱼
                product_info = self.parse_xianyu(soup)
            elif 'item.taobao.com' in domain or 'detail.tmall.com' in domain:  # 淘宝/天猫
                product_info = self.parse_taobao(soup)
            else:
                # 默认解析策略
                product_info = self.parse_general(soup)
            
            # 显示商品信息
            self.root.after(0, lambda: self.display_product_info(product_info))
            
            # 保存日志
            self.save_product_info(product_info, url)
            
            self.log("商品信息抓取完成")
            self.logger.info("商品信息抓取完成")
            
        except Exception as e:
            error_msg = f"抓取过程中发生错误: {str(e)}"
            self.log(error_msg)
            self.logger.error(error_msg, exc_info=True)
            self.root.after(0, lambda: messagebox.showerror("错误", error_msg))
            
        finally:
            self.root.after(0, lambda: self.scrape_button.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.status_var.set("就绪"))
    
    def parse_xianyu(self, soup):
        """解析咸鱼商品页面"""
        try:
            title = soup.find('h1', class_='detail-title').text.strip() if soup.find('h1', class_='detail-title') else "未找到商品名称"
            price = soup.find('span', class_='price-now').text.strip() if soup.find('span', class_='price-now') else "未找到价格信息"
            location = soup.find('span', class_='item-area-text').text.strip() if soup.find('span', class_='item-area-text') else "未找到区域信息"
            
            # 尝试从详情中提取型号
            model = "未找到型号信息"
            detail_div = soup.find('div', class_='detail-bd')
            if detail_div:
                # 尝试从详情文本中提取型号信息
                detail_text = detail_div.get_text()
                # 使用正则表达式匹配可能的型号信息
                model_patterns = [
                    r'型号[:：]\s*([^\n，。]+)',
                    r'规格[:：]\s*([^\n，。]+)',
                    r'版本[:：]\s*([^\n，。]+)'
                ]
                
                for pattern in model_patterns:
                    match = re.search(pattern, detail_text)
                    if match:
                        model = match.group(1).strip()
                        break
            
            return {
                'title': title,
                'model': model,
                'price': price,
                'location': location
            }
        except Exception as e:
            self.logger.error(f"解析咸鱼页面时出错: {str(e)}", exc_info=True)
            return {
                'title': "解析错误",
                'model': "解析错误",
                'price': "解析错误",
                'location': "解析错误"
            }
    
    def parse_taobao(self, soup):
        """解析淘宝/天猫商品页面"""
        try:
            title = soup.find('h1', class_='tb-main-title').text.strip() if soup.find('h1', class_='tb-main-title') else "未找到商品名称"
            price = soup.find('span', class_='tb-rmb-num').text.strip() if soup.find('span', class_='tb-rmb-num') else "未找到价格信息"
            location = soup.find('div', class_='tb-item-location').text.strip() if soup.find('div', class_='tb-item-location') else "未找到区域信息"
            
            # 淘宝商品型号信息通常在规格参数中，需要进一步解析
            model = "未找到型号信息"
            props = soup.find('div', id='J_AttrList')
            if props:
                # 查找包含"型号"或"规格"的属性
                for prop in props.find_all('li'):
                    prop_text = prop.text.strip()
                    if '型号' in prop_text or '规格' in prop_text:
                        model = prop_text.split('：')[-1].strip()
                        break
            
            return {
                'title': title,
                'model': model,
                'price': price,
                'location': location
            }
        except Exception as e:
            self.logger.error(f"解析淘宝/天猫页面时出错: {str(e)}", exc_info=True)
            return {
                'title': "解析错误",
                'model': "解析错误",
                'price': "解析错误",
                'location': "解析错误"
            }
    
    def parse_general(self, soup):
        """通用解析策略"""
        try:
            # 尝试使用通用选择器提取信息
            title = soup.find('title').text.strip() if soup.find('title') else "未找到商品名称"
            
            # 尝试查找价格元素
            price_elements = soup.find_all(['span', 'div'], class_=re.compile(r'price|prc|value'))
            price = "未找到价格信息"
            if price_elements:
                for elem in price_elements:
                    if re.search(r'\d+', elem.text):
                        price = elem.text.strip()
                        break
            
            # 尝试查找位置信息
            location_elements = soup.find_all(['span', 'div'], class_=re.compile(r'location|area|address'))
            location = "未找到区域信息"
            if location_elements:
                location = location_elements[0].text.strip()
            
            # 型号信息
            model = "未找到型号信息"
            
            return {
                'title': title,
                'model': model,
                'price': price,
                'location': location
            }
        except Exception as e:
            self.logger.error(f"通用解析时出错: {str(e)}", exc_info=True)
            return {
                'title': "解析错误",
                'model': "解析错误",
                'price': "解析错误",
                'location': "解析错误"
            }
    
    def display_product_info(self, product_info):
        """在界面上显示商品信息"""
        self.info_vars["商品名称:"].set(product_info.get('title', '未知'))
        self.info_vars["型号:"].set(product_info.get('model', '未知'))
        self.info_vars["价格:"].set(product_info.get('price', '未知'))
        self.info_vars["所在区域:"].set(product_info.get('location', '未知'))
        self.info_vars["链接:"].set(self.url_entry.get())
    
    def save_product_info(self, product_info, url):
        """保存商品信息到日志文件"""
        try:
            # 创建数据目录
            if not os.path.exists("data"):
                os.makedirs("data")
                
            # 获取当前时间
            now = datetime.datetime.now()
            timestamp = now.strftime("%Y-%m-%d %H:%M:%S")
            
            # 写入CSV文件
            csv_file = "data/products.csv"
            file_exists = os.path.exists(csv_file)
            
            with open(csv_file, 'a', encoding='utf-8-sig', newline='') as f:
                import csv
                writer = csv.writer(f)
                
                # 如果文件不存在，写入标题行
                if not file_exists:
                    writer.writerow(["时间", "标题", "型号", "价格", "区域", "链接"])
                
                # 写入商品信息
                writer.writerow([
                    timestamp,
                    product_info.get('title', '未知'),
                    product_info.get('model', '未知'),
                    product_info.get('price', '未知'),
                    product_info.get('location', '未知'),
                    url
                ])
                
            self.log(f"商品信息已保存到 {csv_file}")
            self.logger.info(f"商品信息已保存到 {csv_file}")
            
        except Exception as e:
            self.log(f"保存商品信息时出错: {str(e)}")
            self.logger.error(f"保存商品信息时出错: {str(e)}", exc_info=True)
    
    def log(self, message):
        """在日志文本框中添加消息"""
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)

if __name__ == "__main__":
    root = tk.Tk()
    app = ProductScraperApp(root)
    root.mainloop()    