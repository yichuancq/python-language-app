import requests
from bs4 import BeautifulSoup
import csv
import time
import random
import logging
import tkinter as tk
from tkinter import ttk
import threading

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# 窗口显示进度效果，优化
class DoubanMovieSpider:
    def __init__(self, root):
        self.base_url = 'https://movie.douban.com/top250'
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3'
        }
        self.data = []
        self.root = root
        self.root.geometry("800x600")
        self.root.title("豆瓣电影 Top250 爬虫 - 进度: 0.00%")
        self.total_pages = 10
        self.total_movies = 250
        self.movies_count = 0

        self.setup_ui()

    def setup_ui(self):
        # 创建表格框架
        tree_frame = tk.Frame(self.root)
        tree_frame.pack(pady=10, fill=tk.BOTH, expand=True)

        # 添加序号列
        self.tree = ttk.Treeview(tree_frame, columns=('index', 'title', 'rating', 'quote', 'director', 'actors', 'year', 'country',
                                                      'genre'), show='headings')
        self.tree.heading('index', text='序号')
        self.tree.heading('title', text='标题')
        self.tree.heading('rating', text='评分')
        self.tree.heading('quote', text='评价')
        self.tree.heading('director', text='导演')
        self.tree.heading('actors', text='演员')
        self.tree.heading('year', text='年份')
        self.tree.heading('country', text='国家')
        self.tree.heading('genre', text='类型')

        # 配置隔行背景色
        self.tree.tag_configure('oddrow', background='#f0f0f0')
        self.tree.tag_configure('evenrow', background='#ffffff')

        # 添加垂直滚动条
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        vsb.pack(side='right', fill='y')
        self.tree.configure(yscrollcommand=vsb.set)

        # 添加水平滚动条
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.tree.xview)
        hsb.pack(side='bottom', fill='x')
        self.tree.configure(xscrollcommand=hsb.set)

        self.tree.pack(fill=tk.BOTH, expand=True)

        # 进度条框架
        progress_frame = tk.Frame(self.root)
        progress_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=10)

        self.progress = ttk.Progressbar(progress_frame, orient="horizontal", length=780, mode="determinate")
        self.progress.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.progress_label = tk.Label(progress_frame, text="0%")
        self.progress_label.pack(side=tk.RIGHT, padx=10)

    def get_page(self, start):
        """
        获取指定页面的数据
        :param start: 页面起始偏移量
        :return: 页面的 HTML 内容
        """
        try:
            url = f'{self.base_url}?start={start}'
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            response.encoding = response.apparent_encoding
            return response.text
        except requests.RequestException as e:
            logging.error(f"请求页面 {url} 时出错: {e}")
            return None

    def parse_page(self, html):
        """
        解析页面内容，提取电影信息
        :param html: 页面的 HTML 内容
        :return: 解析得到的电影信息列表
        """
        if not html:
            return []
        soup = BeautifulSoup(html, 'html.parser')
        movie_items = soup.find_all('div', class_='item')
        movies = []
        for item in movie_items:
            try:
                title = item.find('span', class_='title').text
                rating = item.find('span', class_='rating_num').text
                quote = item.find('span', class_='inq')
                quote = quote.text if quote else '暂无评价'
                info = item.find('div', class_='bd').p.text.strip().split('\n')
                director = info[0].split(':')[1].split('/')[0].strip()
                actors = info[0].split(':')[-1].strip()
                year = info[1].split('/')[0].strip()
                country = info[1].split('/')[1].strip()
                genre = info[1].split('/')[2].strip()
                movie = {
                    'title': title,
                    'rating': rating,
                    'quote': quote,
                    'director': director,
                    'actors': actors,
                    'year': year,
                    'country': country,
                    'genre': genre
                }
                movies.append(movie)
            except (AttributeError, IndexError) as e:
                logging.error(f"解析电影信息时出错: {e}")
        return movies

    def save_to_csv(self, filename):
        """
        将爬取到的数据保存到 CSV 文件
        :param filename: 保存的 CSV 文件名
        """
        with open(filename, 'w', newline='', encoding='utf-8-sig') as csvfile:
            fieldnames = ['index', 'title', 'rating', 'quote', 'director', 'actors', 'year', 'country', 'genre']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            for index, movie in enumerate(self.data, start=1):
                movie['index'] = index
                writer.writerow(movie)
        logging.info(f"数据已保存到 {filename}")

    def insert_movie_to_tree(self, movie, index, tag):
        self.tree.insert('', 'end', values=(
            index, movie['title'], movie['rating'], movie['quote'], movie['director'], movie['actors'], movie['year'],
            movie['country'], movie['genre']), tags=(tag,))

    def update_progress(self, percentage):
        self.progress['value'] = percentage
        self.progress_label.config(text=f"{percentage:.2f}%")
        # 更新窗口标题显示进度
        self.root.title(f"豆瓣电影 Top250 爬虫 - 进度: {percentage:.2f}%")

    def run_spider(self):
        for page_num, start in enumerate(range(0, self.total_movies, 25), start=1):
            logging.info(f"正在爬取第 {page_num} 页")
            html = self.get_page(start)
            movies = self.parse_page(html)
            for movie in movies:
                self.data.append(movie)
                self.movies_count += 1
                # 根据行号设置不同的标签
                tag = 'oddrow' if self.movies_count % 2 != 0 else 'evenrow'
                # 使用 root.after 将插入操作放到主线程执行
                self.root.after(0, self.insert_movie_to_tree, movie, self.movies_count, tag)
                # 更新进度条
                progress_percentage = (self.movies_count / self.total_movies) * 100
                self.root.after(0, self.update_progress, progress_percentage)
                # 随机休眠，避免被反爬机制封禁
                time.sleep(random.uniform(0.1, 0.5))
        self.save_to_csv('douban_movie_top250.csv')

    def start(self):
        # 在新线程中运行爬虫任务
        threading.Thread(target=self.run_spider).start()


if __name__ == "__main__":
    root = tk.Tk()
    spider = DoubanMovieSpider(root)
    spider.start()
    root.mainloop()

    