import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import requests
import os
from urllib.parse import urlparse
import threading
import datetime

class WebpageDownloaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("网页下载与商品信息提取工具")
        self.root.geometry("800x600")
        self.root.minsize(600, 500)
        
        # 设置下载目录
        self.download_dir = "download"
        self.ensure_directory_exists(self.download_dir)
        
        self.create_widgets()
        
    def ensure_directory_exists(self, directory):
        """确保目录存在，不存在则创建"""
        if not os.path.exists(directory):
            os.makedirs(directory)
            
    def create_widgets(self):
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # URL输入部分
        url_frame = ttk.LabelFrame(main_frame, text="网页URL", padding="10")
        url_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(url_frame, text="URL:").pack(side=tk.LEFT, padx=(0, 10))
        self.url_entry = ttk.Entry(url_frame, width=60)
        self.url_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.url_entry.insert(0, "https://example.com")
        
        download_btn = ttk.Button(url_frame, text="下载网页", command=self.download_webpage)
        download_btn.pack(side=tk.RIGHT, padx=(10, 0))
        
        # 提取按钮
        extract_frame = ttk.Frame(main_frame)
        extract_frame.pack(fill=tk.X, pady=(0, 10))
        
        extract_btn = ttk.Button(extract_frame, text="提取商品信息", command=self.extract_product_info, state=tk.DISABLED)
        extract_btn.pack(side=tk.RIGHT)
        self.extract_btn = extract_btn
        
        # 状态显示部分
        status_frame = ttk.LabelFrame(main_frame, text="状态", padding="10")
        status_frame.pack(fill=tk.BOTH, expand=True)
        
        self.status_text = scrolledtext.ScrolledText(status_frame, wrap=tk.WORD, height=10)
        self.status_text.pack(fill=tk.BOTH, expand=True)
        self.status_text.config(state=tk.DISABLED)
        
        # 底部状态栏
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
    def update_status(self, message):
        """更新状态文本框"""
        self.status_text.config(state=tk.NORMAL)
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        self.status_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.status_text.see(tk.END)
        self.status_text.config(state=tk.DISABLED)
        
    def update_status_bar(self, message):
        """更新状态栏"""
        self.status_var.set(message)
        
    def download_webpage(self):
        """下载网页内容"""
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showerror("错误", "请输入URL")
            return
            
        # 在新线程中执行下载操作，避免界面卡顿
        threading.Thread(target=self._download_webpage_thread, args=(url,), daemon=True).start()
        
    def _download_webpage_thread(self, url):
        """在单独线程中执行网页下载"""
        try:
            self.update_status_bar("正在下载网页...")
            self.update_status(f"开始下载: {url}")
            
            # 解析URL获取文件名
            parsed_url = urlparse(url)
            domain = parsed_url.netloc
            path = parsed_url.path
            
            # 生成文件名
            if not path or path == "/":
                filename = "index.html"
            else:
                filename = os.path.basename(path)
                if not filename or "." not in filename:
                    filename = "index.html"
            
            # 添加域名作为子目录
            domain_dir = os.path.join(self.download_dir, domain.replace(":", "_"))
            self.ensure_directory_exists(domain_dir)
            
            file_path = os.path.join(domain_dir, filename)
            
            # 发送HTTP请求
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()  # 检查请求是否成功
            
            # 保存网页内容
            with open(file_path, "w", encoding="utf-8") as file:
                file.write(response.text)
                
            self.update_status(f"下载完成，已保存到: {file_path}")
            self.update_status_bar("下载完成")
            
            # 启用提取按钮
            self.root.after(0, lambda: self.extract_btn.config(state=tk.NORMAL))
            
            # 保存最后下载的文件路径
            self.last_downloaded_file = file_path
            
        except requests.exceptions.RequestException as e:
            self.update_status(f"下载失败: {str(e)}")
            self.update_status_bar("下载失败")
            self.root.after(0, lambda: messagebox.showerror("错误", f"下载失败: {str(e)}"))
        except Exception as e:
            self.update_status(f"发生错误: {str(e)}")
            self.update_status_bar("发生错误")
            self.root.after(0, lambda: messagebox.showerror("错误", f"发生错误: {str(e)}"))
            
    def extract_product_info(self):
        """提取商品信息（占位函数）"""
        if not hasattr(self, 'last_downloaded_file'):
            messagebox.showerror("错误", "请先下载网页")
            return
            
        messagebox.showinfo("提示", "商品信息提取功能尚未实现\n\n网页已下载到:\n" + self.last_downloaded_file)
        # 实际实现中，这里应该调用网页解析代码来提取商品信息

if __name__ == "__main__":
    root = tk.Tk()
    app = WebpageDownloaderApp(root)
    root.mainloop()    