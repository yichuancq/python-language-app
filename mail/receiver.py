import imaplib
import email
import os
import time
import logging
from datetime import datetime

# 配置日志
logging.basicConfig(
    filename='receiver.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

# 邮箱配置 - 使用腾讯邮箱
email_user = "yichuancq@qq.com"
email_pass = "dpklcvuhkyyzdjfc"  # 腾讯邮箱授权码
imap_server = "imap.qq.com"  # 腾讯邮箱的IMAP服务器

# 文件配置
target_dir = r"D:/guanhua/sita/tempDir"
target_filename = "SITA_FEIFEN.txt"
target_path = os.path.join(target_dir, target_filename)

# 同步间隔配置（秒），默认10分钟
sync_interval = 10 * 60  # 默认10分钟

def ensure_directory_exists():
    """确保目标目录存在"""
    try:
        if not os.path.exists(target_dir):
            os.makedirs(target_dir)
            logging.info(f"创建目录: {target_dir}")
    except Exception as e:
        logging.error(f"创建目录时出错: {str(e)}")
        return False
    return True

def fetch_email_attachments():
    """获取最新邮件中的附件并保存到目标目录"""
    try:
        if not ensure_directory_exists():
            return False

        # 连接到IMAP服务器
        mail = imaplib.IMAP4_SSL(imap_server)
        mail.login(email_user, email_pass)
        mail.select('INBOX')

        # 搜索邮件
        status, data = mail.search(None, 'ALL')
        mail_ids = data[0].split()

        if not mail_ids:
            logging.info("收件箱中没有邮件")
            mail.close()
            mail.logout()
            return False

        # 获取最新的邮件
        latest_mail_id = mail_ids[-1]
        status, data = mail.fetch(latest_mail_id, '(RFC822)')
        raw_email = data[0][1]

        # 解析邮件
        msg = email.message_from_bytes(raw_email)

        # 检查是否有附件
        has_attachment = False
        for part in msg.walk():
            if part.get_content_maintype() == 'multipart':
                continue
            if part.get('Content-Disposition') is None:
                continue

            filename = part.get_filename()
            if filename and filename.lower() == target_filename.lower():
                # 保存附件
                with open(target_path, 'wb') as f:
                    f.write(part.get_payload(decode=True))
                logging.info(f"已保存附件到: {target_path}")
                has_attachment = True
                break

        mail.close()
        mail.logout()
        return has_attachment

    except Exception as e:
        logging.error(f"获取邮件附件时出错: {str(e)}")
        return False

def main():
    """主函数，控制同步周期"""
    logging.info(f"邮件附件同步程序已启动，同步间隔: {sync_interval/60} 分钟")
    while True:
        try:
            # 获取附件
            result = fetch_email_attachments()
            if result:
                logging.info(f"成功同步文件: {target_path}")
            else:
                logging.info("未找到新的附件")
            
            # 等待指定时间后再次检查
            time.sleep(sync_interval)
        except KeyboardInterrupt:
            logging.info("程序被用户中断")
            break
        except Exception as e:
            logging.error(f"主循环出错: {str(e)}")
            time.sleep(60)  # 出错后等待1分钟再重试

if __name__ == "__main__":
    main()    