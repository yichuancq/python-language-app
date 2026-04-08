import tkinter as tk
from tkinter import ttk, messagebox
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import configparser
import logging
from datetime import datetime
import os
from threading import Thread
# 测试发送邮件，邮件内容从文件指定
class EmailSenderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("邮件发送程序")
        self.root.geometry("800x600")
        self.root.configure(bg="#f0f0f0")
        
        # 设置中文字体
        self.style = ttk.Style()
        self.style.configure("TLabel", font=("SimHei", 10))
        self.style.configure("TButton", font=("SimHei", 10))
        
        # 配置变量
        self.smtp_config = {}
        self.content_config = {}
        
        # 创建主框架
        main_frame = ttk.Frame(root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建标签页控件
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.BOTH, expand=True)
        
        # 配置信息标签页
        config_frame = ttk.Frame(notebook)
        notebook.add(config_frame, text="配置信息")
        
        # 发送内容标签页
        content_frame = ttk.Frame(notebook)
        notebook.add(content_frame, text="发送内容")
        
        # 发送设置标签页
        settings_frame = ttk.Frame(notebook)
        notebook.add(settings_frame, text="发送设置")
        
        # 配置信息区域
        self.create_config_section(config_frame)
        
        # 发送内容区域
        self.create_content_section(content_frame)
        
        # 发送设置区域
        self.create_settings_section(settings_frame)
        
        # 加载配置
        self.load_config()
        
    def create_config_section(self, parent):
        # SMTP配置信息框架
        smtp_frame = ttk.LabelFrame(parent, text="SMTP配置信息", padding="10")
        smtp_frame.pack(fill=tk.X, pady=5)
        
        # 创建SMTP配置信息的标签和文本框
        self.smtp_widgets = {}
        fields = ["SMTP服务器", "SMTP端口", "发件人邮箱", "发件人名称", "邮箱密码", "收件人邮箱"]
        for i, field in enumerate(fields):
            frame = ttk.Frame(smtp_frame)
            frame.pack(fill=tk.X, pady=2)
            
            ttk.Label(frame, text=f"{field}:", width=15).pack(side=tk.LEFT, padx=5)
            
            if field == "收件人邮箱":
                entry = ttk.Entry(frame, width=50)
                entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
                self.smtp_widgets[field] = entry
                ttk.Label(frame, text="(多个邮箱用逗号分隔)").pack(side=tk.LEFT, padx=5)
            else:
                entry = ttk.Entry(frame, width=50)
                entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
                self.smtp_widgets[field] = entry
        
        # SMTP选项
        options_frame = ttk.LabelFrame(smtp_frame, text="SMTP选项", padding="10")
        options_frame.pack(fill=tk.X, pady=5)
        
        # SMTP SSL选项
        ssl_frame = ttk.Frame(options_frame)
        ssl_frame.pack(fill=tk.X, pady=2)
        
        self.use_ssl_var = tk.BooleanVar(value=True)  # 默认启用SSL
        ttk.Checkbutton(ssl_frame, text="使用SSL连接", variable=self.use_ssl_var).pack(side=tk.LEFT)
        
        # SMTP Auth选项
        auth_frame = ttk.Frame(options_frame)
        auth_frame.pack(fill=tk.X, pady=2)
        
        self.use_auth_var = tk.BooleanVar(value=True)  # 默认启用Auth
        ttk.Checkbutton(auth_frame, text="使用SMTP认证", variable=self.use_auth_var).pack(side=tk.LEFT)
        
        # 加载SMTP配置按钮
        btn_frame = ttk.Frame(smtp_frame)
        btn_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(btn_frame, text="加载SMTP配置", command=self.load_smtp_config).pack(side=tk.LEFT)
        
    def create_content_section(self, parent):
        # 发送内容框架
        content_frame = ttk.LabelFrame(parent, text="发送内容", padding="10")
        content_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 主题
        ttk.Label(content_frame, text="主题:").pack(anchor=tk.W)
        self.subject_entry = ttk.Entry(content_frame, width=70)
        self.subject_entry.pack(fill=tk.X, pady=2)
        
        # 内容
        ttk.Label(content_frame, text="邮件内容:").pack(anchor=tk.W, pady=5)
        self.content_text = tk.Text(content_frame, height=15, wrap=tk.WORD)
        self.content_text.pack(fill=tk.BOTH, expand=True, pady=2)
        
        # 加载内容配置按钮
        btn_frame = ttk.Frame(content_frame)
        btn_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(btn_frame, text="加载内容配置", command=self.load_content_config).pack(side=tk.LEFT)
        
    def create_settings_section(self, parent):
        # 发送设置框架
        settings_frame = ttk.LabelFrame(parent, text="发送设置", padding="10")
        settings_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 日志文件路径
        ttk.Label(settings_frame, text="日志文件路径:").pack(anchor=tk.W, pady=5)
        self.log_path_var = tk.StringVar(value="logs/")
        ttk.Entry(settings_frame, textvariable=self.log_path_var, width=70).pack(fill=tk.X, pady=2)
        
        # 发送按钮
        btn_frame = ttk.Frame(settings_frame)
        btn_frame.pack(fill=tk.X, pady=20)
        
        ttk.Button(btn_frame, text="发送邮件", command=self.send_email).pack(side=tk.LEFT, padx=20)
        ttk.Button(btn_frame, text="退出", command=root.destroy).pack(side=tk.LEFT)
    
    def load_config(self):
        self.load_smtp_config()
        self.load_content_config()
    
    def load_smtp_config(self):
        try:
            config = configparser.ConfigParser()
            config.read('stmp_cfg.txt', encoding='utf-8')
            
            if 'SMTP' in config:
                smtp_config = config['SMTP']
                self.smtp_widgets["SMTP服务器"].delete(0, tk.END)
                self.smtp_widgets["SMTP服务器"].insert(0, smtp_config.get('server', ''))
                
                self.smtp_widgets["SMTP端口"].delete(0, tk.END)
                self.smtp_widgets["SMTP端口"].insert(0, smtp_config.get('port', ''))
                
                self.smtp_widgets["发件人邮箱"].delete(0, tk.END)
                self.smtp_widgets["发件人邮箱"].insert(0, smtp_config.get('sender', ''))
                
                self.smtp_widgets["发件人名称"].delete(0, tk.END)
                self.smtp_widgets["发件人名称"].insert(0, smtp_config.get('sender_name', ''))
                
                self.smtp_widgets["邮箱密码"].delete(0, tk.END)
                self.smtp_widgets["邮箱密码"].insert(0, smtp_config.get('password', ''))
                
                self.smtp_widgets["收件人邮箱"].delete(0, tk.END)
                self.smtp_widgets["收件人邮箱"].insert(0, smtp_config.get('recipients', ''))
                
                # 加载SSL和Auth选项
                self.use_ssl_var.set(smtp_config.getboolean('use_ssl', True))
                self.use_auth_var.set(smtp_config.getboolean('use_auth', True))
                
                messagebox.showinfo("成功", "SMTP配置加载成功")
            else:
                messagebox.showerror("错误", "配置文件中未找到SMTP部分")
        except Exception as e:
            messagebox.showerror("错误", f"加载SMTP配置失败: {str(e)}")
    
    def load_content_config(self):
        try:
            with open('content_cfg.txt', 'r', encoding='utf-8') as file:
                lines = file.readlines()
                
                if lines:
                    # 第一行为主题
                    self.subject_entry.delete(0, tk.END)
                    self.subject_entry.insert(0, lines[0].strip())
                    
                    # 剩余行为邮件内容
                    content = ''.join(lines[1:])
                    self.content_text.delete(1.0, tk.END)
                    self.content_text.insert(tk.END, content)
                    print("内容配置加载成功")
                    #messagebox.showinfo("成功", "内容配置加载成功")
                else:
                    messagebox.showerror("错误", "内容配置文件为空")
        except Exception as e:
            messagebox.showerror("错误", f"加载内容配置失败: {str(e)}")
    
    def get_smtp_config(self):
        recipients_text = self.smtp_widgets["收件人邮箱"].get()
        recipients = [r.strip() for r in recipients_text.split(',') if r.strip()]
        
        return {
            "server": self.smtp_widgets["SMTP服务器"].get(),
            "port": int(self.smtp_widgets["SMTP端口"].get()),
            "sender": self.smtp_widgets["发件人邮箱"].get(),
            "sender_name": self.smtp_widgets["发件人名称"].get(),
            "password": self.smtp_widgets["邮箱密码"].get(),
            "recipients": recipients,
            "use_ssl": self.use_ssl_var.get(),
            "use_auth": self.use_auth_var.get()
        }
    
    def get_content_config(self):
        return {
            "subject": self.subject_entry.get(),
            "content": self.content_text.get(1.0, tk.END)
        }
    
    def setup_logger(self, log_file):
        # 创建日志目录
        log_dir = os.path.dirname(log_file)
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        # 创建日志器
        logger = logging.getLogger(f"email_sender_{datetime.now().strftime('%Y%m%d%H%M%S')}")
        logger.setLevel(logging.INFO)
        
        # 清空旧的处理器
        if logger.hasHandlers():
            logger.handlers.clear()
        
        # 创建文件处理器
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        
        # 创建格式化器并添加到处理器
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        
        # 将处理器添加到日志器
        logger.addHandler(file_handler)
        
        return logger
    
    def send_email(self):
        # 获取配置
        smtp_config = self.get_smtp_config()
        content_config = self.get_content_config()
        
        # 验证配置
        if not self.validate_smtp_config(smtp_config):
            return
        
        if not content_config["subject"] or not content_config["content"].strip():
            messagebox.showerror("错误", "邮件主题和内容不能为空")
            return
        
        # 创建日志文件
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        log_file = os.path.join(self.log_path_var.get(), f"email_log_{timestamp}.txt")
        logger = self.setup_logger(log_file)
        
        # 记录配置信息
        logger.info("===== 邮件发送配置 =====")
        logger.info(f"SMTP服务器: {smtp_config['server']}:{smtp_config['port']}")
        logger.info(f"发件人: {smtp_config['sender_name']} <{smtp_config['sender']}>")
        logger.info(f"主题: {content_config['subject']}")
        logger.info(f"收件人数量: {len(smtp_config['recipients'])}")
        logger.info(f"SSL连接: {smtp_config['use_ssl']}")
        logger.info(f"SMTP认证: {smtp_config['use_auth']}")
        logger.info("=======================")
        
        # 显示确认对话框
        if messagebox.askyesno("确认", f"确认要发送邮件吗？\n\n收件人数量: {len(smtp_config['recipients'])}"):
            # 在新线程中发送邮件
            Thread(target=self.send_task, args=(smtp_config, content_config, logger), daemon=True).start()
            messagebox.showinfo("成功", f"邮件发送任务已启动\n日志文件: {log_file}")
    
    def validate_smtp_config(self, smtp_config):
        if not smtp_config["server"] or not smtp_config["port"] or not smtp_config["sender"]:
            messagebox.showerror("错误", "SMTP服务器、端口和发件人邮箱为必填项")
            return False
        
        if smtp_config["use_auth"] and not smtp_config["password"]:
            messagebox.showerror("错误", "启用SMTP认证时需要提供邮箱密码")
            return False
        
        if not smtp_config["recipients"]:
            messagebox.showerror("错误", "收件人列表不能为空")
            return False
        
        return True
    
    def send_task(self, smtp_config, content_config, logger):
        logger.info("邮件发送开始")
        
        success_count = 0
        fail_count = 0
        
        # 遍历所有收件人发送邮件
        for recipient in smtp_config["recipients"]:
            if self.send_single_email(smtp_config, recipient, content_config["subject"], content_config["content"], logger):
                success_count += 1
            else:
                fail_count += 1
        
        logger.info(f"邮件发送完成 - 成功: {success_count}, 失败: {fail_count}")
        
        # 使用after方法在主线程中显示消息框
        if fail_count == 0:
            self.root.after(0, lambda: messagebox.showinfo("成功", f"邮件已成功发送到所有收件人"))
        else:
            self.root.after(0, lambda: messagebox.showerror("部分失败", f"邮件发送完成\n成功: {success_count}, 失败: {fail_count}"))
    
    def send_single_email(self, smtp_config, recipient, subject, content, logger):
        try:
            # 创建邮件对象
            msg = MIMEMultipart()
            msg['From'] = f"{smtp_config['sender_name']} <{smtp_config['sender']}>"
            msg['To'] = recipient
            msg['Subject'] = subject
            
            # 添加邮件内容
            msg.attach(MIMEText(content, 'plain', 'utf-8'))
            
            # 连接SMTP服务器
            if smtp_config["use_ssl"]:
                server = smtplib.SMTP_SSL(smtp_config["server"], smtp_config["port"])
                logger.info(f"使用SSL连接到SMTP服务器: {smtp_config['server']}:{smtp_config['port']}")
            else:
                server = smtplib.SMTP(smtp_config["server"], smtp_config["port"])
                logger.info(f"使用普通连接到SMTP服务器: {smtp_config['server']}:{smtp_config['port']}")
            
            # 登录SMTP服务器
            if smtp_config["use_auth"]:
                server.login(smtp_config["sender"], smtp_config["password"])
                logger.info(f"已登录SMTP服务器: {smtp_config['sender']}")
            
            # 发送邮件
            server.sendmail(smtp_config["sender"], recipient, msg.as_string())
            server.quit()
            
            logger.info(f"成功发送邮件到: {recipient}")
            return True
        except Exception as e:
            logger.error(f"发送邮件到 {recipient} 失败: {str(e)}")
            return False

if __name__ == "__main__":
    root = tk.Tk()
    app = EmailSenderApp(root)
    root.mainloop()    
