import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import requests
from PIL import Image, ImageTk
import io
import json
import threading
import time
from bs4 import BeautifulSoup
import re
import os

class PriceComparisonApp:
    def __init__(self, root):
        self.root = root
        self.root.title("电商比价软件")
        self.root.geometry("900x600")
        self.root.minsize(800, 500)
        
        # 设置中文字体
        self.font = ('SimHei', 10)
        
        # 商品图片路径
        self.image_path = None
        
        # 创建界面
        self.create_widgets()
        
        # 电商平台配置
        self.platforms = {
            "淘宝": {"url": "https://s.taobao.com/search?q=", "color": "#FF4400"},
            "拼多多": {"url": "https://yangkeduo.com/search_result.html?search_key=", "color": "#FF3600"},
            "京东": {"url": "https://search.jd.com/Search?keyword=", "color": "#E1251B"}
        }
        
        # 商品信息存储
        self.product_info = {}

    def create_widgets(self):
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 顶部图片选择区域
        top_frame = ttk.Frame(main_frame)
        top_frame.pack(fill=tk.X, pady=10)
        
        # 图片显示区域
        self.image_frame = ttk.LabelFrame(top_frame, text="商品图片", padding="10")
        self.image_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        self.image_label = ttk.Label(self.image_frame, text="点击下方按钮选择商品图片", anchor="center")
        self.image_label.pack(fill=tk.BOTH, expand=True)
        
        # 按钮区域
        btn_frame = ttk.Frame(top_frame)
        btn_frame.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.select_btn = ttk.Button(btn_frame, text="选择图片", command=self.select_image)
        self.select_btn.pack(pady=5, fill=tk.X)
        
        self.search_btn = ttk.Button(btn_frame, text="开始比价", command=self.start_comparison, state=tk.DISABLED)
        self.search_btn.pack(pady=5, fill=tk.X)
        
        # 结果显示区域
        self.result_frame = ttk.LabelFrame(main_frame, text="比价结果", padding="10")
        self.result_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # 创建表格
        columns = ("平台", "商品名称", "价格", "销量", "店铺", "链接")
        self.tree = ttk.Treeview(self.result_frame, columns=columns, show="headings")
        
        # 设置列宽和列标题
        for col in columns:
            self.tree.heading(col, text=col)
            width = 120 if col != "商品名称" else 200
            self.tree.column(col, width=width, anchor="center")
        
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # 状态栏
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        self.status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def select_image(self):
        # 打开文件选择对话框
        file_path = filedialog.askopenfilename(
            title="选择商品图片",
            filetypes=[("图片文件", "*.jpg;*.jpeg;*.png;*.gif;*.bmp")]
        )
        
        if file_path:
            self.image_path = file_path
            self.display_image()
            self.search_btn.config(state=tk.NORMAL)

    def display_image(self):
        # 显示选择的图片
        try:
            img = Image.open(self.image_path)
            # 调整图片大小以适应显示区域
            img.thumbnail((300, 300))
            self.photo = ImageTk.PhotoImage(img)
            self.image_label.config(image=self.photo)
        except Exception as e:
            messagebox.showerror("错误", f"无法显示图片: {str(e)}")

    def start_comparison(self):
        if not self.image_path:
            messagebox.showwarning("警告", "请先选择商品图片")
            return
        
        # 清空之前的结果
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 更新状态
        self.status_var.set("正在识别商品并获取价格信息...")
        self.search_btn.config(state=tk.DISABLED)
        
        # 在新线程中执行比价操作
        threading.Thread(target=self.perform_comparison, daemon=True).start()

    def perform_comparison(self):
        try:
            # 模拟图片识别获取商品名称
            # 实际应用中应使用图像识别API，如百度AI、腾讯云等
            product_name = self.recognize_product_from_image()
            
            # 获取各平台商品信息
            for platform, info in self.platforms.items():
                platform_info = self.search_on_platform(platform, info["url"], product_name)
                self.product_info[platform] = platform_info
                
                # 在主线程中更新UI
                self.root.after(0, self.update_result_table, platform, platform_info)
                time.sleep(1)  # 避免请求过于频繁
            
            self.status_var.set("比价完成")
        except Exception as e:
            self.status_var.set(f"比价过程中发生错误: {str(e)}")
        finally:
            self.root.after(0, lambda: self.search_btn.config(state=tk.NORMAL))

    def recognize_product_from_image(self):
        # 模拟图片识别，返回商品名称
        # 实际应用中应调用图像识别API
        file_name = os.path.basename(self.image_path)
        # 简单从文件名提取商品名称，实际应用中使用AI识别
        product_name = re.sub(r'\.(jpg|jpeg|png|gif|bmp)$', '', file_name, flags=re.IGNORECASE)
        product_name = product_name.replace('_', ' ').replace('-', ' ')
        
        # 显示识别结果
        self.root.after(0, lambda: messagebox.showinfo("识别结果", f"识别商品为: {product_name}"))
        return product_name

    def search_on_platform(self, platform, base_url, product_name):
        try:
            # 构建搜索URL
            search_url = base_url + requests.utils.quote(product_name)
            
            # 设置请求头，模拟浏览器访问
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            # 发送请求
            response = requests.get(search_url, headers=headers, timeout=10)
            response.raise_for_status()
            
            # 解析HTML内容
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 根据不同平台的页面结构提取商品信息
            if platform == "淘宝":
                products = self.parse_taobao(soup)
            elif platform == "拼多多":
                products = self.parse_pinduoduo(soup)
            elif platform == "京东":
                products = self.parse_jd(soup)
            else:
                products = []
            
            return {
                "url": search_url,
                "products": products
            }
            
        except Exception as e:
            print(f"在{platform}上搜索时出错: {str(e)}")
            return {
                "url": search_url,
                "products": []
            }

    def parse_taobao(self, soup):
        products = []
        try:
            # 淘宝商品信息提取逻辑
            items = soup.select("div.items div.item.J_MouserOnverReq")
            for item in items[:5]:  # 只取前5个结果
                price_elem = item.select_one("strong")
                title_elem = item.select_one("div.row.row-2.title a")
                sales_elem = item.select_one("div.deal-cnt")
                shop_elem = item.select_one("div.shop a")
                
                price = price_elem.text.strip() if price_elem else "价格未知"
                title = title_elem.text.strip() if title_elem else "商品名称未知"
                sales = sales_elem.text.strip() if sales_elem else "销量未知"
                shop = shop_elem.text.strip() if shop_elem else "店铺未知"
                link = title_elem["href"] if title_elem and "href" in title_elem.attrs else "#"
                
                if not link.startswith("http"):
                    link = "https:" + link
                    
                products.append({
                    "title": title,
                    "price": price,
                    "sales": sales,
                    "shop": shop,
                    "link": link
                })
        except Exception as e:
            print(f"解析淘宝页面时出错: {str(e)}")
        return products

    def parse_pinduoduo(self, soup):
        products = []
        try:
            # 拼多多商品信息提取逻辑
            items = soup.select("div.goods-item")
            for item in items[:5]:  # 只取前5个结果
                price_elem = item.select_one("div.goods-price")
                title_elem = item.select_one("div.goods-name")
                sales_elem = item.select_one("div.goods-sold")
                
                price = price_elem.text.strip() if price_elem else "价格未知"
                title = title_elem.text.strip() if title_elem else "商品名称未知"
                sales = sales_elem.text.strip() if sales_elem else "销量未知"
                shop = "拼多多商家"  # 拼多多页面通常不直接显示店铺名称
                link = "#"  # 拼多多的链接较难直接提取
                
                # 处理价格格式
                price = re.sub(r'[^\d.]', '', price)
                if price:
                    price = f"¥{price}"
                else:
                    price = "价格未知"
                    
                products.append({
                    "title": title,
                    "price": price,
                    "sales": sales,
                    "shop": shop,
                    "link": link
                })
        except Exception as e:
            print(f"解析拼多多页面时出错: {str(e)}")
        return products

    def parse_jd(self, soup):
        products = []
        try:
            # 京东商品信息提取逻辑
            items = soup.select("li.gl-item")
            for item in items[:5]:  # 只取前5个结果
                price_elem = item.select_one("i.J_price")
                title_elem = item.select_one("div.p-name a em")
                sales_elem = item.select_one("div.p-commit strong")
                shop_elem = item.select_one("div.p-shop a")
                
                price = price_elem.text.strip() if price_elem else "价格未知"
                title = title_elem.text.strip() if title_elem else "商品名称未知"
                sales = sales_elem.text.strip() if sales_elem else "销量未知"
                shop = shop_elem.text.strip() if shop_elem else "店铺未知"
                link = title_elem.parent["href"] if title_elem and title_elem.parent and "href" in title_elem.parent.attrs else "#"
                
                if not link.startswith("http"):
                    link = "https:" + link
                    
                products.append({
                    "title": title,
                    "price": price,
                    "sales": sales,
                    "shop": shop,
                    "link": link
                })
        except Exception as e:
            print(f"解析京东页面时出错: {str(e)}")
        return products

    def update_result_table(self, platform, platform_info):
        # 更新结果表格
        color = self.platforms[platform]["color"]
        
        for product in platform_info["products"]:
            self.tree.insert(
                "", 
                tk.END, 
                values=(
                    platform, 
                    product["title"], 
                    product["price"], 
                    product["sales"], 
                    product["shop"], 
                    product["link"]
                ),
                tags=(platform,)
            )
        
        # 设置平台行的颜色
        self.tree.tag_configure(platform, foreground=color)

def main():
    root = tk.Tk()
    app = PriceComparisonApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()    