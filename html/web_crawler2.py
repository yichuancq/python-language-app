import requests
from bs4 import BeautifulSoup
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import threading
import re
import os
from datetime import datetime
import random
import time

class WebCrawler:
    def __init__(self, base_url, min_delay=1, max_delay=5):
        self.base_url = base_url
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3'}
        self.data = []
        self.page_contents = {}  # 存储每个页面的原始内容
        self.logs = []  # 存储爬取日志
        self.min_delay = min_delay  # 最小延时(秒)
        self.max_delay = max_delay  # 最大延时(秒)
        
    def fetch_page(self, page_num):
        try:
            # 随机延时，模拟人类浏览行为
            delay = random.uniform(self.min_delay, self.max_delay)
            self.logs.append(f"等待 {delay:.2f} 秒后请求页面 {page_num}")
            time.sleep(delay)
            
            url = f"{self.base_url}/{page_num}"
            self.logs.append(f"正在请求页面: {url}")
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            self.page_contents[page_num] = response.text
            self.logs.append(f"页面 {page_num} 请求成功，状态码: {response.status_code}")
            
            # 记录请求的URL和响应状态
            self.log_to_file(f"URL: {url}, Status: {response.status_code}")
            
            return response.text
        except requests.exceptions.RequestException as e:
            error_msg = f"Error fetching page {page_num}: {e}"
            self.logs.append(error_msg)
            self.log_to_file(error_msg)
            print(error_msg)
            return None

    def parse_page(self, html_content, page_num=None):
        if not html_content:
            return []
        soup = BeautifulSoup(html_content, 'html.parser')
        items = []
        
        # 查找所有文章卡片容器
        post_card_containers = soup.select('div.post-card-container')
        self.logs.append(f"在页面 {page_num} 上找到 {len(post_card_containers)} 个文章卡片")
        self.log_to_file(f"Page {page_num}: Found {len(post_card_containers)} post cards")
        
        for i, container in enumerate(post_card_containers):
            try:
                # 提取文章标题
                title_element = container.select_one('h2.post-card-title')
                title = title_element.text.strip() if title_element else "No title"
                
                # 提取文章链接
                link_element = title_element.select_one('a') if title_element else None
                link = link_element['href'] if link_element and 'href' in link_element.attrs else "#"
                
                # 提取文章日期
                date_element = container.select_one('time')
                date = date_element.text.strip() if date_element else "No date"
                
                # 提取文章内容
                content_element = container.select_one('div.post-card-excerpt')
                content = content_element.text.strip() if content_element else "No content"
                
                items.append({
                    'title': title,
                    'link': link,
                    'date': date,
                    'content': content
                })
                
                self.logs.append(f"成功解析文章 {i+1}/{len(post_card_containers)}: {title}")
                
                # 记录提取的内容到日志文件
                self.log_to_file(f"Page {page_num}, Item {i+1}:")
                self.log_to_file(f"  Title: {title}")
                self.log_to_file(f"  Link: {link}")
                self.log_to_file(f"  Date: {date}")
                self.log_to_file(f"  Content: {content[:50]}...")
                
            except (AttributeError, KeyError) as e:
                error_msg = f"Error parsing article {i+1}/{len(post_card_containers)} on page {page_num}: {e}"
                self.logs.append(error_msg)
                self.log_to_file(error_msg)
                print(error_msg)
        
        return items

    def log_to_file(self, message):
        """将消息写入日志文件"""
        try:
            log_filename = "crawler_log.txt"
            with open(log_filename, 'a', encoding='utf-8') as f:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                f.write(f"[{timestamp}] {message}\n")
        except Exception as e:
            print(f"Error writing to log file: {e}")

    def crawl(self, start_page, end_page, callback=None):
        self.data = []
        self.page_contents = {}
        self.logs = []
        self.logs.append(f"开始爬取，范围: 第 {start_page} 页 到 第 {end_page} 页")
        self.log_to_file(f"开始爬取，范围: 第 {start_page} 页 到 第 {end_page} 页")
        
        for page in range(start_page, end_page + 1):
            html = self.fetch_page(page)
            page_items = self.parse_page(html, page)
            self.data.extend(page_items)
            if callback:
                callback(page, len(page_items))
        
        self.logs.append(f"爬取完成，共获取 {len(self.data)} 条数据")
        self.log_to_file(f"爬取完成，共获取 {len(self.data)} 条数据")
        return self.data

    # 其他方法保持不变...    
    def save_to_file(self, filename=None):
        if not self.data:
            self.logs.append("No data to save")
            print("No data to save")
            return False
        if not filename:
            filename = f"crawled_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(f"爬取日志 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"爬取范围: 第 {self.get_min_page()} 页 到 第 {self.get_max_page()} 页\n")
                f.write(f"总数据量: {len(self.data)} 条\n")
                f.write("=" * 50 + "\n\n")
                
                for log in self.logs:
                    f.write(f"{log}\n")
                
                f.write("\n" + "=" * 50 + "\n\n")
                f.write("爬取数据内容:\n\n")
                
                for item in self.data:
                    f.write(f"Title: {item['title']}\n")
                    f.write(f"Date: {item['date']}\n")
                    f.write(f"Link: {item['link']}\n")
                    f.write(f"Content: {item['content']}\n")
                    f.write("-" * 50 + "\n")
            self.logs.append(f"Data saved to {filename}")
            print(f"Data saved to {filename}")
            return True
        except Exception as e:
            error_msg = f"Error saving file: {e}"
            self.logs.append(error_msg)
            print(error_msg)
            return False
    
    def save_page_contents(self, directory=None):
        if not self.page_contents:
            self.logs.append("No page contents to save")
            print("No page contents to save")
            return False
            
        if not directory:
            directory = f"page_contents_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
        if not os.path.exists(directory):
            os.makedirs(directory)
            
        try:
            for page_num, content in self.page_contents.items():
                filename = os.path.join(directory, f"page_{page_num}.html")
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(content)
            self.logs.append(f"Saved {len(self.page_contents)} page contents to directory: {directory}")
            print(f"Saved {len(self.page_contents)} page contents to directory: {directory}")
            return True
        except Exception as e:
            error_msg = f"Error saving page contents: {e}"
            self.logs.append(error_msg)
            print(error_msg)
            return False
    
    def get_min_page(self):
        return min(self.page_contents.keys()) if self.page_contents else 0
        
    def get_max_page(self):
        return max(self.page_contents.keys()) if self.page_contents else 0

class CrawlerUI:
    def __init__(self, root, base_url):
        self.root = root
        self.root.title("网站爬虫")
        self.root.geometry("800x600")
        self.root.minsize(600, 500)
        
        self.base_url = base_url
        self.crawler = WebCrawler(base_url)
        self.is_crawling = False
        self.save_directory = ""
        
        self.create_widgets()
        
    def create_widgets(self):
        # 创建顶部框架 - 输入区域
        input_frame = ttk.Frame(self.root, padding="10")
        input_frame.pack(fill=tk.X)
        
        ttk.Label(input_frame, text="起始页:").grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)
        self.start_page_var = tk.StringVar(value="1")
        ttk.Entry(input_frame, textvariable=self.start_page_var, width=5).grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(input_frame, text="结束页:").grid(row=0, column=2, padx=5, pady=5, sticky=tk.W)
        self.end_page_var = tk.StringVar(value="5")
        ttk.Entry(input_frame, textvariable=self.end_page_var, width=5).grid(row=0, column=3, padx=5, pady=5)
        
        # ttk.Label(input_frame, text="保存目录:").grid(row=0, column=4, padx=5, pady=5, sticky=tk.W)
        # self.save_dir_var = tk.StringVar(value="")
        # ttk.Entry(input_frame, textvariable=self.save_dir_var, width=20).grid(row=0, column=5, padx=5, pady=5)
        # ttk.Button(input_frame, text="浏览...", command=self.browse_directory).grid(row=0, column=6, padx=5, pady=5)
        
        self.crawl_button = ttk.Button(input_frame, text="开始爬取", command=self.start_crawling)
        self.crawl_button.grid(row=0, column=7, padx=10, pady=5)
        
        # self.save_button = ttk.Button(input_frame, text="保存数据", command=self.save_data, state=tk.DISABLED)
        # self.save_button.grid(row=0, column=8, padx=5, pady=5)
        
        # self.save_pages_button = ttk.Button(input_frame, text="保存页面内容", command=self.save_page_contents, state=tk.DISABLED)
        # self.save_pages_button.grid(row=1, column=0, columnspan=9, sticky=tk.W+tk.E, padx=5, pady=5)
        
        # 创建进度条
        progress_frame = ttk.Frame(self.root, padding="10")
        progress_frame.pack(fill=tk.X)
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, length=100, mode='determinate')
        self.progress_bar.pack(fill=tk.X)
        
        self.status_var = tk.StringVar(value="就绪")
        ttk.Label(progress_frame, textvariable=self.status_var).pack(anchor=tk.W)
        
        # 创建结果显示区域
        result_frame = ttk.Frame(self.root, padding="10")
        result_frame.pack(fill=tk.BOTH, expand=True)
        
        self.result_text = scrolledtext.ScrolledText(result_frame, wrap=tk.WORD, width=80, height=20)
        self.result_text.pack(fill=tk.BOTH, expand=True)
        
        # 创建状态栏
        status_frame = ttk.Frame(self.root, padding="5")
        status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.counter_var = tk.StringVar(value="找到 0 条数据")
        ttk.Label(status_frame, textvariable=self.counter_var).pack(side=tk.LEFT)
        
    def browse_directory(self):
        directory = filedialog.askdirectory()
        if directory:
            self.save_dir_var.set(directory)
            self.save_directory = directory
            
    def start_crawling(self):
        if self.is_crawling:
            return
            
        try:
            start_page = int(self.start_page_var.get())
            end_page = int(self.end_page_var.get())
            if start_page < 1 or end_page < start_page:
                messagebox.showerror("输入错误", "请输入有效的页码范围")
                return
        except ValueError:
            messagebox.showerror("输入错误", "页码必须是整数")
            return
            
        self.is_crawling = True
        self.crawl_button.config(state=tk.DISABLED)
        # self.save_button.config(state=tk.DISABLED)
        # self.save_pages_button.config(state=tk.DISABLED)
        self.result_text.delete(1.0, tk.END)
        self.progress_var.set(0)
        total_pages = end_page - start_page + 1
        self.status_var.set(f"正在爬取页面 0/{total_pages}")
        self.counter_var.set(f"找到 0 条数据")
        
        # 在新线程中执行爬取任务
        crawl_thread = threading.Thread(target=self._crawl_task, args=(start_page, end_page))
        crawl_thread.daemon = True
        crawl_thread.start()
        
    def _crawl_task(self, start_page, end_page):
        total_pages = end_page - start_page + 1
        current_page = 0
        total_items = 0
        
        def update_status(page_num, items_count):
            nonlocal current_page, total_items
            current_page += 1
            total_items += items_count
            self.progress_var.set(100 * current_page / total_pages)
            self.status_var.set(f"正在爬取页面 {current_page}/{total_pages}")
            self.counter_var.set(f"找到 {total_items} 条数据")
            
            # 在结果文本框中显示更详细的日志
            self.result_text.insert(tk.END, f"页面 {page_num} 已爬取，找到 {items_count} 条数据\n")
            for log in self.crawler.logs[-items_count-2:]:  # 显示最近的几条日志
                self.result_text.insert(tk.END, f"[日志] {log}\n")
            self.result_text.insert(tk.END, "-" * 50 + "\n")
            self.result_text.see(tk.END)
            
        try:
            self.crawler.crawl(start_page, end_page, update_status)
            
            # 显示所有日志
            self.result_text.insert(tk.END, "\n=== 爬取完成 ===\n")
            self.result_text.insert(tk.END, f"爬取范围: 第 {start_page} 页 到 第 {end_page} 页\n")
            self.result_text.insert(tk.END, f"总数据量: {len(self.crawler.data)} 条\n")
            self.result_text.insert(tk.END, "=" * 50 + "\n\n")
            
            for log in self.crawler.logs:
                self.result_text.insert(tk.END, f"[日志] {log}\n")
            
            self.status_var.set("爬取完成")
        except Exception as e:
            self.result_text.insert(tk.END, f"\n爬取过程中出错: {str(e)}\n")
            self.status_var.set("爬取出错")
        finally:
            self.is_crawling = False
            self.crawl_button.config(state=tk.NORMAL)
            if self.crawler.data:
                self.save_button.config(state=tk.NORMAL)
                self.save_pages_button.config(state=tk.NORMAL)
    
    def save_data(self):
        if not self.crawler.data:
            messagebox.showinfo("保存数据", "没有数据可保存")
            return
            
        directory = self.save_directory
        if not directory:
            directory = filedialog.askdirectory()
            if not directory:
                return
            self.save_directory = directory
            
        filename = os.path.join(directory, f"crawled_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
        if self.crawler.save_to_file(filename):
            messagebox.showinfo("保存数据", f"数据已保存到 {filename}")
        else:
            messagebox.showerror("保存数据", "保存数据时出错")
            
    def save_page_contents(self):
        if not self.crawler.page_contents:
            messagebox.showinfo("保存页面内容", "没有页面内容可保存")
            return
            
        directory = self.save_directory
        if not directory:
            directory = filedialog.askdirectory()
            if not directory:
                return
            self.save_directory = directory
            
        page_dir = os.path.join(directory, f"page_contents_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
        if self.crawler.save_page_contents(page_dir):
            messagebox.showinfo("保存页面内容", f"页面内容已保存到 {page_dir}")
        else:
            messagebox.showerror("保存页面内容", "保存页面内容时出错")

if __name__ == "__main__":

    
    root = tk.Tk()
    # 注意：请将此URL替换为实际有效的URL
    base_url = "https://d3gbed2ley04jq.icdktuj.xyz/category/xazd"
    # base_url = "https://example.com/category/xazd"
    app = CrawlerUI(root, base_url)
    root.mainloop()    