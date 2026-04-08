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
import logging  # 添加日志模块
import imagehash  # 添加图像哈希库
import tensorflow as tf  # 添加TensorFlow库
import numpy as np  # 添加NumPy库

class ImageMatcher:
    """基于图像哈希的商品图片匹配器"""
    
    def __init__(self):
        self.logger = logging.getLogger("image_matcher")
        self.logger.info("图像匹配器初始化完成")
        
    def compute_hash(self, image_path):
        """计算图片的感知哈希值"""
        try:
            with Image.open(image_path) as img:
                # 调整图片大小以提高匹配准确性
                img = img.resize((300, 300), Image.LANCZOS)
                # 计算感知哈希
                img_hash = imagehash.phash(img)
                self.logger.debug(f"计算图片哈希: {image_path}, 哈希值: {img_hash}")
                return img_hash
        except Exception as e:
            self.logger.error(f"计算图片哈希失败: {str(e)}")
            return None
    
    def download_and_hash(self, url, temp_dir="temp_images"):
        """下载商品图片并计算哈希值"""
        os.makedirs(temp_dir, exist_ok=True)
        
        try:
            # 从URL中提取文件名
            filename = os.path.join(temp_dir, f"img_{hash(url)}.jpg")
            
            # 检查文件是否已下载
            if not os.path.exists(filename):
                # 下载图片
                response = requests.get(url, stream=True, timeout=10)
                response.raise_for_status()
                
                with open(filename, 'wb') as f:
                    for chunk in response.iter_content(1024):
                        f.write(chunk)
                
                self.logger.debug(f"下载图片成功: {url}")
            
            # 计算哈希值
            return self.compute_hash(filename)
        except Exception as e:
            self.logger.error(f"下载或处理图片失败: {url}, 错误: {str(e)}")
            return None
    
    def is_similar(self, hash1, hash2, threshold=10):
        """判断两张图片是否相似"""
        if hash1 is None or hash2 is None:
            return False
        
        # 计算汉明距离
        distance = hash1 - hash2
        self.logger.debug(f"图片哈希距离: {distance}, 阈值: {threshold}")
        
        # 距离越小越相似
        return distance <= threshold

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
        
        # 初始化日志
        self.init_logger()
        
        # 初始化图像匹配器
        self.image_matcher = ImageMatcher()
        
        # 初始化TensorFlow模型
        self.model = None
        self.class_names = [
            "手机", "笔记本电脑", "平板电脑", "智能手表", "耳机", 
            "相机", "游戏机", "显示器", "键盘", "鼠标"
        ]  # 自定义商品类别
        
        # 创建界面
        self.create_widgets()
        
        # 电商平台配置 - 添加了闲鱼平台
        self.platforms = {
            "淘宝": {"url": "https://s.taobao.com/search?q=", "color": "#FF4400"},
            "拼多多": {"url": "https://yangkeduo.com/search_result.html?search_key=", "color": "#FF3600"},
            "京东": {"url": "https://search.jd.com/Search?keyword=", "color": "#E1251B"},
            "闲鱼": {"url": "https://2.taobao.com/item_list.htm?q=", "color": "#00C7B1"}
        }
        
        # 商品信息存储
        self.product_info = {}

    def init_logger(self):
        """初始化日志配置"""
        self.logger = logging.getLogger("price_comparison")
        self.logger.setLevel(logging.DEBUG)
        
        # 创建文件处理器
        file_handler = logging.FileHandler("price_comparison.log", encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        
        # 创建控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # 创建日志格式
        formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # 添加处理器到日志
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
        
        self.logger.info("日志系统初始化完成")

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
        columns = ("平台", "商品名称", "价格", "销量", "店铺", "链接", "匹配度")
        self.tree = ttk.Treeview(self.result_frame, columns=columns, show="headings")
        
        # 设置列宽和列标题
        for col in columns:
            self.tree.heading(col, text=col)
            width = 120 if col != "商品名称" else 180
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
            self.logger.info(f"用户选择了图片: {file_path}")

    def display_image(self):
        # 显示选择的图片
        try:
            img = Image.open(self.image_path)
            # 调整图片大小以适应显示区域
            img.thumbnail((300, 300))
            self.photo = ImageTk.PhotoImage(img)
            self.image_label.config(image=self.photo)
            self.logger.debug("成功显示图片")
        except Exception as e:
            messagebox.showerror("错误", f"无法显示图片: {str(e)}")
            self.logger.error(f"显示图片失败: {str(e)}")

    def start_comparison(self):
        if not self.image_path:
            messagebox.showwarning("警告", "请先选择商品图片")
            self.logger.warning("用户未选择图片就点击了比价按钮")
            return
        
        # 清空之前的结果
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 更新状态
        self.status_var.set("正在识别商品...")
        self.search_btn.config(state=tk.DISABLED)
        
        self.logger.info("开始比价流程")
        
        # 计算用户选择图片的哈希值
        self.target_hash = self.image_matcher.compute_hash(self.image_path)
        if self.target_hash is None:
            messagebox.showerror("错误", "无法计算图片特征，请选择有效的图片")
            self.status_var.set("就绪")
            self.search_btn.config(state=tk.NORMAL)
            return
        
        # 在新线程中执行比价操作
        threading.Thread(target=self.perform_comparison, daemon=True).start()

    def perform_comparison(self):
        try:
            self.logger.info("开始商品识别")
            # 使用TensorFlow模型识别商品
            product_name = self.recognize_product_from_image()
            self.logger.info(f"商品识别完成，识别结果: {product_name}")
            
            # 更新状态
            self.root.after(0, lambda: self.status_var.set(f"已识别商品: {product_name}，正在获取价格信息..."))
            
            # 获取各平台商品信息
            for platform, info in self.platforms.items():
                self.logger.info(f"开始在{platform}上搜索商品")
                platform_info = self.search_on_platform(platform, info["url"], product_name)
                
                product_count = len(platform_info["products"])
                if product_count > 0:
                    self.logger.info(f"在{platform}上成功获取{product_count}个商品信息")
                    # 计算匹配度
                    self.calculate_similarity(platform_info)
                else:
                    self.logger.warning(f"在{platform}上未找到相关商品")
                
                self.product_info[platform] = platform_info
                
                # 在主线程中更新UI
                self.root.after(0, self.update_result_table, platform, platform_info)
                time.sleep(1)  # 避免请求过于频繁
            
            self.status_var.set("比价完成")
            self.logger.info("比价流程全部完成")
        except Exception as e:
            self.status_var.set(f"比价过程中发生错误: {str(e)}")
            self.logger.error(f"比价过程中发生异常: {str(e)}", exc_info=True)
        finally:
            self.root.after(0, lambda: self.search_btn.config(state=tk.NORMAL))

    def load_model(self):
        """加载预训练的TensorFlow模型"""
        if self.model is not None:
            return True
            
        try:
            self.logger.info("开始加载TensorFlow模型...")
            
            # 尝试从本地加载模型权重，避免在线下载
            model_dir = os.path.join(os.path.expanduser('~'), '.keras', 'models')
            model_path = os.path.join(model_dir, 'mobilenet_v2_weights_tf_dim_ordering_tf_kernels_1.0_224_no_top.h5')
            
            # 如果模型不存在，提示用户下载
            if not os.path.exists(model_path):
                message = (
                    "无法自动下载TensorFlow模型权重。\n\n"
                    "请手动下载模型文件：\n"
                    "https://storage.googleapis.com/tensorflow/keras-applications/mobilenet_v2/mobilenet_v2_weights_tf_dim_ordering_tf_kernels_1.0_224_no_top.h5\n\n"
                    "并将其保存到以下目录：\n"
                    f"{model_dir}"
                )
                self.root.after(0, lambda: messagebox.showinfo("模型下载", message))
                return False
            
            # 创建并编译模型
            base_model = tf.keras.applications.MobileNetV2(
                input_shape=(224, 224, 3),
                include_top=False,
                weights=None  # 不自动下载，使用本地权重
            )
            
            # 加载本地权重
            base_model.load_weights(model_path)
            
            # 冻结基础模型
            base_model.trainable = False
            
            # 添加自定义分类层
            global_average_layer = tf.keras.layers.GlobalAveragePooling2D()
            prediction_layer = tf.keras.layers.Dense(len(self.class_names), activation='softmax')
            
            # 构建完整模型
            inputs = tf.keras.Input(shape=(224, 224, 3))
            x = tf.keras.applications.mobilenet_v2.preprocess_input(inputs)
            x = base_model(x, training=False)
            x = global_average_layer(x)
            x = tf.keras.layers.Dropout(0.2)(x)
            outputs = prediction_layer(x)
            
            self.model = tf.keras.Model(inputs, outputs)
            
            # 编译模型
            self.model.compile(
                optimizer=tf.keras.optimizers.Adam(learning_rate=0.0001),
                loss='categorical_crossentropy',
                metrics=['accuracy']
            )
            
            self.logger.info("TensorFlow模型加载成功")
            return True
            
        except Exception as e:
            self.logger.error(f"加载TensorFlow模型失败: {str(e)}")
            return False

    def recognize_product_from_image(self):
        """使用TensorFlow模型识别商品"""
        try:
            # 加载模型
            if not self.load_model():
                return self.fallback_recognition()
                
            # 加载并预处理图片
            img = Image.open(self.image_path).convert('RGB')
            img = img.resize((224, 224))  # 调整为模型输入尺寸
            img_array = tf.keras.preprocessing.image.img_to_array(img)
            img_array = tf.expand_dims(img_array, 0)  # 添加批次维度
            
            # 预测
            predictions = self.model.predict(img_array)
            predicted_class_idx = np.argmax(predictions[0])
            confidence = predictions[0][predicted_class_idx] * 100
            
            # 获取预测的商品类别
            product_name = self.class_names[predicted_class_idx]
            
            self.logger.info(f"TensorFlow模型识别结果: {product_name}, 置信度: {confidence:.2f}%")
            
            # 显示识别结果
            self.root.after(0, lambda: messagebox.showinfo(
                "识别结果", 
                f"识别商品为: {product_name}\n置信度: {confidence:.2f}%"
            ))
            
            return product_name
            
        except Exception as e:
            self.logger.error(f"使用TensorFlow识别商品时出错: {str(e)}")
            return self.fallback_recognition()

    def fallback_recognition(self):
        """备用识别方法（从文件名提取）"""
        file_name = os.path.basename(self.image_path)
        product_name = re.sub(r'\.(jpg|jpeg|png|gif|bmp)$', '', file_name, flags=re.IGNORECASE)
        product_name = product_name.replace('_', ' ').replace('-', ' ')
        self.logger.warning(f"使用备用识别方法: {product_name}")
        
        # 显示识别结果
        self.root.after(0, lambda: messagebox.showinfo(
            "识别结果（备用方法）", 
            f"无法使用AI识别商品，使用文件名: {product_name}"
        ))
        
        return product_name

    def search_on_platform(self, platform, base_url, product_name):
        try:
            # 构建搜索URL
            search_url = base_url + requests.utils.quote(product_name)
            self.logger.debug(f"构建{platform}搜索URL: {search_url}")
            
            # 设置请求头，模拟浏览器访问
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            self.logger.info(f"向{platform}发送请求: {search_url}")
            # 发送请求
            response = requests.get(search_url, headers=headers, timeout=10)
            response.raise_for_status()
            self.logger.info(f"从{platform}获取响应，状态码: {response.status_code}")
            
            # 解析HTML内容
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 根据不同平台的页面结构提取商品信息
            if platform == "淘宝":
                products = self.parse_taobao(soup)
            elif platform == "拼多多":
                products = self.parse_pinduoduo(soup)
            elif platform == "京东":
                products = self.parse_jd(soup)
            elif platform == "闲鱼":  # 添加闲鱼平台解析
                products = self.parse_xianyu(soup)
            else:
                products = []
            
            return {
                "url": search_url,
                "products": products
            }
            
        except requests.exceptions.Timeout:
            self.logger.error(f"向{platform}发送请求超时")
            return {
                "url": search_url,
                "products": []
            }
        except requests.exceptions.HTTPError as http_err:
            self.logger.error(f"HTTP错误发生在{platform}: {http_err}")
            return {
                "url": search_url,
                "products": []
            }
        except Exception as e:
            self.logger.error(f"在{platform}上搜索时发生未知错误: {str(e)}", exc_info=True)
            return {
                "url": search_url,
                "products": []
            }

    def parse_taobao(self, soup):
        products = []
        try:
            self.logger.debug("开始解析淘宝页面")
            # 淘宝商品信息提取逻辑
            items = soup.select("div.items div.item.J_MouserOnverReq")
            self.logger.debug(f"在淘宝页面找到{len(items)}个商品项")
            
            for item in items[:5]:  # 只取前5个结果
                price_elem = item.select_one("strong")
                title_elem = item.select_one("div.row.row-2.title a")
                sales_elem = item.select_one("div.deal-cnt")
                shop_elem = item.select_one("div.shop a")
                img_elem = item.select_one("img.J_ItemPicA")
                
                price = price_elem.text.strip() if price_elem else "价格未知"
                title = title_elem.text.strip() if title_elem else "商品名称未知"
                sales = sales_elem.text.strip() if sales_elem else "销量未知"
                shop = shop_elem.text.strip() if shop_elem else "店铺未知"
                link = title_elem["href"] if title_elem and "href" in title_elem.attrs else "#"
                img_url = img_elem["src"] if img_elem and "src" in img_elem.attrs else ""
                
                if not link.startswith("http"):
                    link = "https:" + link
                
                # 处理图片URL
                if img_url and not img_url.startswith("http"):
                    img_url = "https:" + img_url
                
                products.append({
                    "title": title,
                    "price": price,
                    "sales": sales,
                    "shop": shop,
                    "link": link,
                    "image_url": img_url,
                    "similarity": "未计算"
                })
            
            self.logger.debug(f"成功解析{len(products)}个淘宝商品信息")
        except Exception as e:
            self.logger.error(f"解析淘宝页面时出错: {str(e)}", exc_info=True)
        return products

    def parse_pinduoduo(self, soup):
        products = []
        try:
            self.logger.debug("开始解析拼多多页面")
            # 拼多多商品信息提取逻辑
            items = soup.select("div.goods-item")
            self.logger.debug(f"在拼多多页面找到{len(items)}个商品项")
            
            for item in items[:5]:  # 只取前5个结果
                price_elem = item.select_one("div.goods-price")
                title_elem = item.select_one("div.goods-name")
                sales_elem = item.select_one("div.goods-sold")
                img_elem = item.select_one("img")
                
                price = price_elem.text.strip() if price_elem else "价格未知"
                title = title_elem.text.strip() if title_elem else "商品名称未知"
                sales = sales_elem.text.strip() if sales_elem else "销量未知"
                shop = "拼多多商家"  # 拼多多页面通常不直接显示店铺名称
                link = "#"  # 拼多多的链接较难直接提取
                img_url = img_elem["src"] if img_elem and "src" in img_elem.attrs else ""
                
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
                    "link": link,
                    "image_url": img_url,
                    "similarity": "未计算"
                })
            
            self.logger.debug(f"成功解析{len(products)}个拼多多商品信息")
        except Exception as e:
            self.logger.error(f"解析拼多多页面时出错: {str(e)}", exc_info=True)
        return products

    def parse_jd(self, soup):
        products = []
        try:
            self.logger.debug("开始解析京东页面")
            # 京东商品信息提取逻辑
            items = soup.select("li.gl-item")
            self.logger.debug(f"在京东页面找到{len(items)}个商品项")
            
            for item in items[:5]:  # 只取前5个结果
                price_elem = item.select_one("i.J_price")
                title_elem = item.select_one("div.p-name a em")
                sales_elem = item.select_one("div.p-commit strong")
                shop_elem = item.select_one("div.p-shop a")
                img_elem = item.select_one("img[data-lazy-img]")
                
                price = price_elem.text.strip() if price_elem else "价格未知"
                title = title_elem.text.strip() if title_elem else "商品名称未知"
                sales = sales_elem.text.strip() if sales_elem else "销量未知"
                shop = shop_elem.text.strip() if shop_elem else "店铺未知"
                link = title_elem.parent["href"] if title_elem and title_elem.parent and "href" in title_elem.parent.attrs else "#"
                img_url = img_elem["data-lazy-img"] if img_elem and "data-lazy-img" in img_elem.attrs else ""
                
                if not link.startswith("http"):
                    link = "https:" + link
                
                # 处理图片URL
                if img_url and not img_url.startswith("http"):
                    img_url = "https:" + img_url
                
                products.append({
                    "title": title,
                    "price": price,
                    "sales": sales,
                    "shop": shop,
                    "link": link,
                    "image_url": img_url,
                    "similarity": "未计算"
                })
            
            self.logger.debug(f"成功解析{len(products)}个京东商品信息")
        except Exception as e:
            self.logger.error(f"解析京东页面时出错: {str(e)}", exc_info=True)
        return products

    def parse_xianyu(self, soup):  # 添加闲鱼解析方法
        products = []
        try:
            self.logger.debug("开始解析闲鱼页面")
            # 闲鱼商品信息提取逻辑
            items = soup.select("div.items div.item.J_MouserOnverReq")
            self.logger.debug(f"在闲鱼页面找到{len(items)}个商品项")
            
            for item in items[:5]:  # 只取前5个结果
                price_elem = item.select_one("div.price strong")
                title_elem = item.select_one("div.title a")
                sales_elem = item.select_one("div.deal-cnt")
                seller_elem = item.select_one("div.seller-info span.nick")
                img_elem = item.select_one("img")
                
                price = price_elem.text.strip() if price_elem else "价格未知"
                title = title_elem.text.strip() if title_elem else "商品名称未知"
                sales = sales_elem.text.strip() if sales_elem else "销量未知"
                seller = seller_elem.text.strip() if seller_elem else "卖家未知"
                link = title_elem["href"] if title_elem and "href" in title_elem.attrs else "#"
                img_url = img_elem["src"] if img_elem and "src" in img_elem.attrs else ""
                
                if not link.startswith("http"):
                    link = "https:" + link
                
                # 处理图片URL
                if img_url and not img_url.startswith("http"):
                    img_url = "https:" + img_url
                
                products.append({
                    "title": title,
                    "price": price,
                    "sales": sales,
                    "shop": seller,  # 闲鱼显示卖家名称而非店铺
                    "link": link,
                    "image_url": img_url,
                    "similarity": "未计算"
                })
            
            self.logger.debug(f"成功解析{len(products)}个闲鱼商品信息")
        except Exception as e:
            self.logger.error(f"解析闲鱼页面时出错: {str(e)}", exc_info=True)
        return products

    def calculate_similarity(self, platform_info):
        """计算商品图片与目标图片的相似度"""
        if not platform_info["products"]:
            return
            
        self.logger.info(f"开始计算{len(platform_info['products'])}个商品图片的相似度")
        
        for product in platform_info["products"]:
            if not product["image_url"]:
                product["similarity"] = "无图片"
                continue
                
            # 下载并计算商品图片的哈希值
            product_hash = self.image_matcher.download_and_hash(product["image_url"])
            
            if product_hash:
                # 计算相似度（汉明距离越小越相似）
                distance = self.target_hash - product_hash
                similarity = max(0, 100 - (distance * 100 / 64))  # 转换为百分比
                product["similarity"] = f"{similarity:.1f}%"
                self.logger.debug(f"商品图片相似度: {product['title']}, 相似度: {product['similarity']}")
            else:
                product["similarity"] = "计算失败"

    def update_result_table(self, platform, platform_info):
        # 更新结果表格
        color = self.platforms[platform]["color"]
        
        for product in platform_info["products"]:
            # 格式化相似度显示
            similarity = product["similarity"]
            
            # 设置匹配度的颜色
            if similarity != "未计算" and similarity != "无图片" and similarity != "计算失败":
                try:
                    sim_value = float(similarity.strip('%'))
                    if sim_value >= 80:
                        similarity = f"[绿色]{similarity}[/绿色]"
                    elif sim_value >= 60:
                        similarity = f"[黄色]{similarity}[/黄色]"
                    else:
                        similarity = f"[红色]{similarity}[/红色]"
                except:
                    pass
            
            self.tree.insert(
                "", 
                tk.END, 
                values=(
                    platform, 
                    product["title"], 
                    product["price"], 
                    product["sales"], 
                    product["shop"], 
                    product["link"],
                    similarity
                ),
                tags=(platform,)
            )
        
        # 设置平台行的颜色
        self.tree.tag_configure(platform, foreground=color)
        self.logger.debug(f"已更新{platform}的商品信息到表格中")

def main():
    root = tk.Tk()
    app = PriceComparisonApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()    