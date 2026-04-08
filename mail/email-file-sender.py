import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
import time
import os
import logging
from datetime import datetime

# 配置日志
logging.basicConfig(
    filename='sender.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

# 邮箱配置 - 使用腾讯邮箱
sender_email = "yichuancq@qq.com"
sender_password = "dpklcvuhkyyzdjfc"  # 腾讯邮箱授权码
receiver_email = "yichuancq@qq.com"  # 接收邮箱，可以与发送邮箱相同
smtp_server = "smtp.qq.com"  # 腾讯邮箱的SMTP服务器
smtp_port = 465  # SSL端口

# 文件配置
source_file = r"d:\source\SITA_FEIFEN.txt"

# 发送间隔配置（秒），默认5分钟
send_interval = 5 * 60  # 默认5分钟
try:
    # 尝试从配置文件读取自定义间隔
    with open('config.txt', 'r') as f:
        custom_interval = f.read().strip()
        if custom_interval:
            send_interval = int(custom_interval) * 60
            logging.info(f"使用自定义发送间隔: {custom_interval} 分钟")
except Exception as e:
    logging.info(f"使用默认发送间隔: 5 分钟")

def send_email_with_attachment():
    """发送带附件的邮件"""
    try:
        # 检查文件是否存在
        if not os.path.exists(source_file):
            logging.error(f"源文件不存在: {source_file}")
            return False

        # 创建邮件对象
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = receiver_email
        msg['Subject'] = f"文件同步 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

        # 添加邮件正文
        body = "这是一份自动发送的文件同步邮件，请勿回复。"
        msg.attach(MIMEText(body, 'plain'))

        # 添加附件
        with open(source_file, "rb") as file:
            part = MIMEApplication(file.read(), Name=os.path.basename(source_file))
        part['Content-Disposition'] = f'attachment; filename="{os.path.basename(source_file)}"'
        msg.attach(part)

        # 连接SMTP服务器并发送邮件
        with smtplib.SMTP_SSL(smtp_server, smtp_port) as server:
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, receiver_email, msg.as_string())

        logging.info(f"文件 {source_file} 已成功发送到邮箱 {receiver_email}")
        return True

    except Exception as e:
        logging.error(f"发送邮件时出错: {str(e)}")
        return False

def main():
    """主函数，控制发送周期"""
    logging.info(f"文件同步程序已启动，发送间隔: {send_interval/60} 分钟")
    while True:
        try:
            # 发送邮件
            send_email_with_attachment()
            # 等待指定时间后再次发送
            time.sleep(send_interval)
        except KeyboardInterrupt:
            logging.info("程序被用户中断")
            break
        except Exception as e:
            logging.error(f"主循环出错: {str(e)}")
            time.sleep(60)  # 出错后等待1分钟再重试

if __name__ == "__main__":
    main()    