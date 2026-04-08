# 我对代码进行了以下修改以解决处理 "Deleted Messages" 文件夹时的错误：
# 添加了 _escape_mailbox_name 方法，用于正确转义包含空格的邮箱名称
# 在选择邮箱前调用该方法对邮箱名称进行处理
# 保留了原有的邮箱名称清理逻辑，同时增强了对特殊字符的处理能力
# 这些修改确保了包含空格的邮箱名称（如 "Deleted Messages"）能够被正确处理，避免了 IMAP 命令参数错误。现在程序会自动为包含空格的邮箱名称添加引号，符合 IMAP 协议的要求。

import imaplib
import email
from email.header import decode_header
import os
import time
from datetime import datetime
import configparser
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import logging
from logging.handlers import RotatingFileHandler
class EmailDownloader:
    def __init__(self, email_address, password, imap_server, download_dir=None):
        self.email_address = email_address
        self.password = password
        self.imap_server = imap_server
        self.download_dir = download_dir or os.path.join(os.getcwd(), "emails")
        self.mail = None
        # 确保下载目录存在
        os.makedirs(self.download_dir, exist_ok=True)
        
        # 配置日志
        self._setup_logger()
    
    def _setup_logger(self):
        """配置日志记录器"""
        log_dir = os.path.join(os.getcwd(), "logs")
        os.makedirs(log_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = os.path.join(log_dir, f"download_{timestamp}.log")
        
        self.logger = logging.getLogger("email_downloader")
        self.logger.setLevel(logging.INFO)
        
        # 创建文件处理器
        file_handler = RotatingFileHandler(log_file, maxBytes=1024*1024, backupCount=5, encoding="utf-8")
        file_handler.setLevel(logging.INFO)
        
        # 创建控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # 创建日志格式
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # 添加处理器到日志器
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def connect(self):
        """连接到IMAP服务器"""
        try:
            self.mail = imaplib.IMAP4_SSL(self.imap_server)
            self.mail.login(self.email_address, self.password)
            self.logger.info(f"成功连接到 {self.imap_server}")
            return True
        except Exception as e:
            self.logger.error(f"连接失败: {e}")
            return False
    
    def disconnect(self):
        """断开与IMAP服务器的连接"""
        if self.mail:
            try:
                # 尝试关闭当前选择的邮箱（如果可能）
                if hasattr(self.mail, 'state') and self.mail.state == 'SELECTED':
                    try:
                        self.mail.close()
                    except self.mail.readonly:
                        self.logger.info("邮箱处于只读状态，无法执行CLOSE命令")
            except Exception as e:
                self.logger.error(f"关闭邮箱时出错: {e}")
            finally:
                # 无论如何都要登出
                self.mail.logout()
                self.logger.info("已断开连接")
    
    def get_mailboxes(self):
        """获取所有邮箱文件夹"""
        if not self.mail:
            self.logger.error("未连接到邮箱服务器")
            return []
        
        status, mailboxes = self.mail.list()
        if status != 'OK':
            self.logger.error("获取邮箱文件夹失败")
            return []
        
        # 清理邮箱名称，避免包含非法字符
        valid_mailboxes = []
        for m in mailboxes:
            try:
                # 解析邮箱名称
                parts = m.decode().split(' "/" ')
                if len(parts) >= 2:
                    mailbox_name = parts[-1].strip('"')
                    # 过滤掉可能导致问题的特殊邮箱
                    if mailbox_name and not mailbox_name.startswith('('):
                        valid_mailboxes.append(mailbox_name)
            except Exception as e:
                self.logger.warning(f"解析邮箱名称时出错: {e}")
                continue
        return valid_mailboxes
    
    def download_emails_from_mailbox(self, mailbox, progress_callback=None):
        """从指定邮箱文件夹下载所有邮件及附件"""
        self.logger.info(f"正在处理文件夹: {mailbox}")
        
        # 清理邮箱名称，移除可能的引号和特殊字符
        safe_mailbox = mailbox.replace('"', '')
        
        # 转义邮箱名称中的特殊字符
        escaped_mailbox = self._escape_mailbox_name(safe_mailbox)
        
        try:
            # 选择邮箱文件夹，使用readonly=True以只读模式打开
            status, _ = self.mail.select(escaped_mailbox, readonly=True)
            if status != 'OK':
                self.logger.error(f"无法选择文件夹: {mailbox}，状态: {status}")
                return 0, 0
            
            # 获取所有邮件ID
            status, data = self.mail.search(None, 'ALL')
            if status != 'OK':
                self.logger.error(f"无法搜索邮件: {mailbox}")
                return 0, 0
            
            mail_ids = data[0].split()
            total_emails = len(mail_ids)
            self.logger.info(f"找到 {total_emails} 封邮件")
            
            # 为当前邮箱创建文件夹
            mailbox_dir = os.path.join(self.download_dir, self._sanitize_filename(mailbox))
            os.makedirs(mailbox_dir, exist_ok=True)
            
            emails_processed = 0
            attachments_downloaded = 0
            
            for mail_id in mail_ids:
                status, data = self.mail.fetch(mail_id, '(RFC822)')
                if status != 'OK':
                    self.logger.warning(f"无法获取邮件 {mail_id}")
                    continue
                
                raw_email = data[0][1]
                msg = email.message_from_bytes(raw_email)
                
                # 解析邮件主题作为文件夹名
                subject = self._decode_header(msg["Subject"])
                if not subject:
                    subject = datetime.now().strftime("%Y%m%d_%H%M%S")
                
                # 创建邮件文件夹
                email_dir = os.path.join(mailbox_dir, self._sanitize_filename(subject))
                os.makedirs(email_dir, exist_ok=True)
                
                # 保存邮件内容
                self._save_email_content(msg, email_dir)
                
                # 下载附件
                attachments = self._download_attachments(msg, email_dir)
                attachments_downloaded += attachments
                
                emails_processed += 1
                
                # 更新进度
                if progress_callback:
                    progress_callback(emails_processed, total_emails)
            
            return emails_processed, attachments_downloaded
            
        except Exception as e:
            self.logger.error(f"处理文件夹 {mailbox} 时出错: {e}")
            return 0, 0
    
    def _escape_mailbox_name(self, mailbox):
        """转义邮箱名称中的特殊字符"""
        # 处理包含空格的邮箱名称
        if ' ' in mailbox and not (mailbox.startswith('"') and mailbox.endswith('"')):
            return f'"{mailbox}"'
        return mailbox
    
    def _decode_header(self, header):
        """解码邮件头部信息"""
        if not header:
            return ""
        
        decoded = decode_header(header)
        result = []
        for value, charset in decoded:
            if charset:
                try:
                    if isinstance(value, bytes):
                        result.append(value.decode(charset))
                    else:
                        result.append(str(value))
                except (LookupError, UnicodeDecodeError):
                    result.append(str(value))
            else:
                result.append(str(value))
        
        return " ".join(result)
    
    def _sanitize_filename(self, filename):
        """清理文件名，移除不合法字符"""
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        return filename.strip()
    
    def _save_email_content(self, msg, email_dir):
        """保存邮件内容为文本文件"""
        content = []
        content.append(f"From: {self._decode_header(msg['From'])}")
        content.append(f"To: {self._decode_header(msg['To'])}")
        content.append(f"Subject: {self._decode_header(msg['Subject'])}")
        content.append(f"Date: {self._decode_header(msg['Date'])}")
        content.append("-" * 50)
        
        # 解析邮件正文
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                content_disposition = str(part.get("Content-Disposition"))
                
                try:
                    body = part.get_payload(decode=True).decode()
                except:
                    body = ""
                
                if content_type == "text/plain" and "attachment" not in content_disposition:
                    content.append(body)
        else:
            try:
                content.append(msg.get_payload(decode=True).decode())
            except:
                content.append("无法解码邮件内容")
        
        # 保存邮件内容
        filepath = os.path.join(email_dir, "email_content.txt")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(content))
        
        self.logger.info(f"保存邮件内容: {filepath}")
    
    def _download_attachments(self, msg, email_dir):
        """下载邮件附件，处理重名文件"""
        attachments_count = 0
        for part in msg.walk():
            content_disposition = part.get("Content-Disposition")
            if content_disposition and "attachment" in content_disposition:
                filename = part.get_filename()
                if filename:
                    filename = self._decode_header(filename)
                    original_filename = self._sanitize_filename(filename)
                    filename = self._get_unique_filename(email_dir, original_filename)
                    
                    try:
                        filepath = os.path.join(email_dir, filename)
                        with open(filepath, "wb") as f:
                            content = part.get_payload(decode=True)
                            f.write(content)
                        
                        file_size = os.path.getsize(filepath)
                        self.logger.info(f"下载附件: {filename} ({self._format_size(file_size)}) 到 {email_dir}")
                        attachments_count += 1
                    except Exception as e:
                        self.logger.error(f"下载附件失败: {filename}, 错误: {e}")
        
        return attachments_count
    
    def _get_unique_filename(self, directory, original_filename):
        """生成唯一文件名，处理重名情况"""
        base, ext = os.path.splitext(original_filename)
        counter = 1
        
        while os.path.exists(os.path.join(directory, original_filename)):
            original_filename = f"{base}_{counter}{ext}"
            counter += 1
        
        return original_filename
    
    def _format_size(self, size_bytes):
        """将字节转换为人类可读的格式"""
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes/1024:.2f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            return f"{size_bytes/(1024*1024):.2f} MB"
        else:
            return f"{size_bytes/(1024*1024*1024):.2f} GB"

class EmailDownloaderGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("邮箱邮件下载工具")
        self.root.geometry("600x400")
        
        # 配置变量，默认加载'mail\\email_config.ini'
        default_config_path = 'mail\\email_config.ini'
        
        # 确保mail目录存在
        mail_dir = os.path.dirname(default_config_path)
        os.makedirs(mail_dir, exist_ok=True)
        
        self.config_file = tk.StringVar(value=default_config_path)
        self.email_address = tk.StringVar(value="")
        self.imap_server = tk.StringVar(value="")
        self.download_dir = tk.StringVar(value="")
        
        # 创建UI组件
        self._create_widgets()
        
        # 如果默认配置文件存在，尝试加载
        if os.path.exists(default_config_path):
            self._load_config()
            
        # 初始状态
        self.downloading = False
    
    def _create_widgets(self):
        """创建UI组件"""
        # 配置文件选择
        config_frame = ttk.LabelFrame(self.root, text="配置文件")
        config_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(config_frame, text="配置文件:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        ttk.Entry(config_frame, textvariable=self.config_file, width=40).grid(row=0, column=1, padx=5, pady=5)
        ttk.Button(config_frame, text="浏览", command=self._browse_config).grid(row=0, column=2, padx=5, pady=5)
        ttk.Button(config_frame, text="加载配置", command=self._load_config).grid(row=0, column=3, padx=5, pady=5)
        
        # 邮箱配置信息
        email_frame = ttk.LabelFrame(self.root, text="邮箱配置")
        email_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(email_frame, text="邮箱地址:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        ttk.Entry(email_frame, textvariable=self.email_address, state="readonly").grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(email_frame, text="IMAP服务器:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        ttk.Entry(email_frame, textvariable=self.imap_server, state="readonly").grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(email_frame, text="下载目录:").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        ttk.Entry(email_frame, textvariable=self.download_dir, state="readonly").grid(row=2, column=1, padx=5, pady=5)
        
        # 下载进度
        progress_frame = ttk.LabelFrame(self.root, text="下载进度")
        progress_frame.pack(fill="x", padx=10, pady=5)
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill="x", padx=5, pady=5)
        
        self.status_var = tk.StringVar(value="就绪")
        ttk.Label(progress_frame, textvariable=self.status_var).pack(anchor="w", padx=5, pady=5)
        
        # 下载按钮
        button_frame = ttk.Frame(self.root)
        button_frame.pack(pady=20)
        
        self.download_button = ttk.Button(button_frame, text="开始下载", command=self._start_download)
        self.download_button.pack(padx=10, pady=10)
    
    def _browse_config(self):
        """浏览并选择配置文件"""
        file_path = filedialog.askopenfilename(
            title="选择配置文件",
            filetypes=[("INI文件", "*.ini"), ("所有文件", "*.*")]
        )
        if file_path:
            self.config_file.set(file_path)
    
    def _load_config(self):
        """加载配置文件"""
        config_file = self.config_file.get()
        if not config_file or not os.path.exists(config_file):
            messagebox.showerror("错误", "请选择有效的配置文件")
            return
        
        config = read_config(config_file)
        if config:
            self.email_address.set(config['email_address'])
            self.imap_server.set(config['imap_server'])
            self.download_dir.set(config.get('download_dir', os.path.join(os.getcwd(), "emails")))
            messagebox.showinfo("成功", "配置文件加载成功")
        else:
            messagebox.showerror("错误", "配置文件加载失败")
    
    def _start_download(self):
        """开始下载邮件"""
        if self.downloading:
            return
        
        if not self.email_address.get():
            messagebox.showerror("错误", "请先加载配置文件")
            return
        
        # 创建下载器实例
        config = read_config(self.config_file.get())
        if not config:
            messagebox.showerror("错误", "配置文件无效")
            return
        
        self.downloader = EmailDownloader(
            email_address=config['email_address'],
            password=config['password'],
            imap_server=config['imap_server'],
            download_dir=config.get('download_dir')
        )
        
        # 更新UI状态
        self.downloading = True
        self.download_button.config(text="正在下载...", state="disabled")
        self.status_var.set("正在连接...")
        self.progress_var.set(0)
        
        # 开始下载（在单独的线程中执行，避免阻塞UI）
        self.root.after(100, self._run_download)
    
    def _run_download(self):
        """执行下载操作"""
        try:
            # 连接到邮箱
            if not self.downloader.connect():
                raise Exception("连接邮箱服务器失败")
            
            # 获取所有邮箱文件夹
            mailboxes = self.downloader.get_mailboxes()
            total_mailboxes = len(mailboxes)
            self.status_var.set(f"找到 {total_mailboxes} 个邮箱文件夹")
            
            total_emails = 0
            total_attachments = 0
            
            # 下载所有邮箱中的邮件
            for i, mailbox in enumerate(mailboxes):
                self.status_var.set(f"正在处理文件夹 {i+1}/{total_mailboxes}: {mailbox}")
                emails, attachments = self.downloader.download_emails_from_mailbox(
                    mailbox, 
                    lambda processed, total: self._update_progress(processed, total, i, total_mailboxes)
                )
                total_emails += emails
                total_attachments += attachments
            
            self.status_var.set(f"下载完成: {total_emails} 封邮件，{total_attachments} 个附件")
            messagebox.showinfo("完成", f"下载完成!\n共下载 {total_emails} 封邮件，{total_attachments} 个附件")
            
        except Exception as e:
            self.status_var.set(f"下载出错: {str(e)}")
            messagebox.showerror("错误", f"下载过程中出错: {str(e)}")
        finally:
            # 断开连接
            if hasattr(self, 'downloader') and self.downloader:
                self.downloader.disconnect()
            
            # 恢复UI状态
            self.downloading = False
            self.download_button.config(text="开始下载", state="normal")
            self.progress_var.set(100)
    
    def _update_progress(self, emails_processed, total_emails, current_mailbox, total_mailboxes):
        """更新进度条和状态"""
        mailbox_progress = emails_processed / max(1, total_emails)
        overall_progress = (current_mailbox + mailbox_progress) / total_mailboxes * 100
        self.progress_var.set(overall_progress)
        
        status_text = f"处理文件夹 {current_mailbox+1}/{total_mailboxes}: " \
                     f"邮件 {emails_processed}/{total_emails}"
        self.status_var.set(status_text)
        
        # 确保UI更新
        self.root.update_idletasks()

def read_config(config_file='email_config.ini'):
    """读取配置文件"""
    config = configparser.ConfigParser()
    if not os.path.exists(config_file):
        # 创建示例配置文件
        config['Email'] = {
            'provider': 'qq',
            'email': 'your_email@example.com',
            'password': 'your_password_or_app_password',
            'download_dir': 'emails'
        }
        with open(config_file, 'w') as f:
            config.write(f)
        print(f"已创建配置文件 {config_file}，请编辑该文件并填入正确的邮箱信息")
        return None
    
    config.read(config_file)
    if 'Email' not in config:
        print(f"配置文件 {config_file} 格式不正确，缺少 [Email] 部分")
        return None
    
    email_config = config['Email']
    provider = email_config.get('provider', 'qq').lower()
    email_address = email_config.get('email')
    password = email_config.get('password')
    download_dir = email_config.get('download_dir')
    
    if not email_address or not password:
        print(f"配置文件 {config_file} 中缺少必要的邮箱信息")
        return None
    
    # 根据邮箱提供商设置IMAP服务器
    IMAP_SERVERS = {
        "qq": "imap.qq.com",
        "163": "imap.163.com",
        "gmail": "imap.gmail.com"
    }
    
    if provider not in IMAP_SERVERS:
        print(f"不支持的邮箱提供商: {provider}")
        return None
    
    imap_server = IMAP_SERVERS[provider]
    
    return {
        'email_address': email_address,
        'password': password,
        'imap_server': imap_server,
        'download_dir': download_dir
    }

def main():
    root = tk.Tk()
    app = EmailDownloaderGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()        