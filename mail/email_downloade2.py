import imaplib
import email
from email.header import decode_header
import os
import time
from datetime import datetime
import configparser


class EmailDownloader:
    
    def __init__(self, email_address, password, imap_server, download_dir=None):
        self.email_address = email_address
        self.password = password
        self.imap_server = imap_server
        self.download_dir = download_dir or os.path.join(os.getcwd(), "emails")
        self.mail = None
        
        # 确保下载目录存在
        os.makedirs(self.download_dir, exist_ok=True)
    
    def connect(self):
        """连接到IMAP服务器"""
        try:
            self.mail = imaplib.IMAP4_SSL(self.imap_server)
            self.mail.login(self.email_address, self.password)
            print(f"成功连接到 {self.imap_server}")
        except Exception as e:
            print(f"连接失败: {e}")
            raise
    
    def disconnect(self):
        """断开与IMAP服务器的连接"""
        if self.mail:
            try:
                # 尝试关闭当前选择的邮箱（如果可能）
                if hasattr(self.mail, 'state') and self.mail.state == 'SELECTED':
                    try:
                        self.mail.close()
                    except self.mail.readonly:
                        print("邮箱处于只读状态，无法执行CLOSE命令")
            except Exception as e:
                print(f"关闭邮箱时出错: {e}")
            finally:
                # 无论如何都要登出
                self.mail.logout()
                print("已断开连接")
  
    def get_mailboxes(self):
        """获取所有邮箱文件夹"""
        if not self.mail:
            raise Exception("未连接到邮箱服务器")
        
        status, mailboxes = self.mail.list()
        if status != 'OK':
            print("获取邮箱文件夹失败")
            return []
        
        # 清理邮箱名称，避免包含非法字符
        mailboxes = []
        for m in mail_data:
            try:
                # 解析邮箱名称
                parts = m.decode().split(' "/" ')
                if len(parts) >= 2:
                    mailbox_name = parts[-1].strip('"')
                    # 过滤掉可能导致问题的特殊邮箱
                    if mailbox_name and not mailbox_name.startswith('('):
                        mailboxes.append(mailbox_name)
            except:
                continue
        return mailboxes
    
    def download_emails_from_mailbox(self, mailbox):
        """从指定邮箱文件夹下载所有邮件及附件"""
        print(f"正在处理文件夹: {mailbox}")
        
        # 清理邮箱名称，移除可能的引号和特殊字符
        safe_mailbox = mailbox.replace('"', '')
        
        try:
            # 选择邮箱文件夹，使用readonly=True以只读模式打开
            status, _ = self.mail.select(safe_mailbox, readonly=True)
            if status != 'OK':
                print(f"无法选择文件夹: {mailbox}，状态: {status}")
                return
        except Exception as e:
            print(f"选择文件夹 {mailbox} 时出错: {e}")
            return
        
        # 获取所有邮件ID
        status, data = self.mail.search(None, 'ALL')
        if status != 'OK':
            print(f"无法搜索邮件: {mailbox}")
            return
        
        mail_ids = data[0].split()
        print(f"找到 {len(mail_ids)} 封邮件")
        
        # 为当前邮箱创建文件夹
        mailbox_dir = os.path.join(self.download_dir, self._sanitize_filename(mailbox))
        os.makedirs(mailbox_dir, exist_ok=True)
        
        for mail_id in mail_ids:
            status, data = self.mail.fetch(mail_id, '(RFC822)')
            if status != 'OK':
                print(f"无法获取邮件 {mail_id}")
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
            self._download_attachments(msg, email_dir)
    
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
        with open(os.path.join(email_dir, "email_content.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(content))
    
    def _download_attachments(self, msg, email_dir):
        """下载邮件附件"""
        for part in msg.walk():
            content_disposition = part.get("Content-Disposition")
            if content_disposition and "attachment" in content_disposition:
                filename = part.get_filename()
                if filename:
                    filename = self._decode_header(filename)
                    filename = self._sanitize_filename(filename)
                    
                    try:
                        filepath = os.path.join(email_dir, filename)
                        with open(filepath, "wb") as f:
                            f.write(part.get_payload(decode=True))
                        print(f"  下载附件: {filename}")
                    except Exception as e:
                        print(f"  下载附件失败: {filename}, 错误: {e}")

def read_config(config_file_path):
    config_file=config_file_path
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
    config_file_path='mail\\email_config.ini' # 邮件路径配置
    # 读取配置文件
    config = read_config(config_file_path)
    if not config:
        return
    
    # 创建下载器实例
    downloader = EmailDownloader(
        email_address=config['email_address'],
        password=config['password'],
        imap_server=config['imap_server'],
        download_dir=config.get('download_dir')
    )
    
    try:
        # 连接到邮箱
        downloader.connect()
        
        # 获取所有邮箱文件夹
        mailboxes = downloader.get_mailboxes()
        print(f"找到 {len(mailboxes)} 个邮箱文件夹")
        
        # 下载所有邮箱中的邮件
        for mailbox in mailboxes:
            downloader.download_emails_from_mailbox(mailbox)
        
    except Exception as e:
        print(f"程序运行出错: {e}")
    finally:
        # 断开连接
        downloader.disconnect()
        print(f"下载完成，文件保存在: {downloader.download_dir}")

if __name__ == "__main__":
    
    main()    