# -*- coding: utf-8 -*-
import poplib
import socket
from email.parser import Parser
from email.header import decode_header
from email.utils import parseaddr

# 邮箱配置
email_config = {
    "163": {
        "pop_server": "pop.163.com",
        "pop_port": 995,
        "use_ssl": True
    },
    "qq": {
        "pop_server": "pop.qq.com",
        "pop_port": 995,
        "use_ssl": True
    }
}
def decode_str(s):
    """解码邮件头中的编码字符串"""
    value, charset = decode_header(s)[0]
    if charset:
        value = value.decode(charset, errors='replace')
    return value

def get_email_content(email_account, password, email_provider):
    """接收邮件并解析内容"""
    print(f"尝试连接 {email_provider} 邮箱的POP3服务器...")
    server = None
    
    try:
        # 获取邮箱配置
        config = email_config.get(email_provider.lower())
        if not config:
            raise ValueError(f"不支持的邮箱提供商: {email_provider}")
        
        # 连接POP3服务器
        if config["use_ssl"]:
            print(f"正在通过SSL连接到 {config['pop_server']}:{config['pop_port']}...")
            server = poplib.POP3_SSL(config["pop_server"], config["pop_port"])
        else:
            print(f"正在连接到 {config['pop_server']}:{config['pop_port']}...")
            server = poplib.POP3(config["pop_server"], config["pop_port"])
        
        # 设置超时时间（秒）
        server.sock.settimeout(30)
        
        # 打印POP3服务器欢迎信息
        print(f"服务器响应: {server.getwelcome().decode('utf-8', errors='replace')}")
        
        # 登录邮箱
        print("正在登录邮箱...")
        server.user(email_account)
        server.pass_(password)
        print("登录成功!")
        
        # 获取邮件数量和占用空间
        msg_count, msg_size = server.stat()
        print(f"邮件数量: {msg_count}")
        print(f"占用空间: {msg_size} 字节")
        
        if msg_count == 0:
            print("邮箱中没有邮件")
            return
        
        # 获取最新的一封邮件
        print("正在获取最新邮件...")
        resp, mails, octets = server.list()
        index = len(mails)
        resp, lines, octets = server.retr(index)
        
        # 解析邮件
        print("正在解析邮件内容...")
        msg_content = b'\r\n'.join(lines).decode('utf-8', errors='replace')
        msg = Parser().parsestr(msg_content)
        
        # 解析邮件头
        print("\n=== 邮件信息 ===")
        for header in ['From', 'To', 'Subject', 'Date']:
            value = msg.get(header, '')
            if value:
                if header == 'Subject':
                    value = decode_str(value)
                else:
                    hdr, addr = parseaddr(value)
                    name = decode_str(hdr)
                    value = f"{name} <{addr}>"
            print(f"{header}: {value}")
        
        print("\n邮件接收成功!")
        
    except poplib.error_proto as e:
        print(f"POP3协议错误: {e}")
        if "AUTH" in str(e):
            print("提示: 授权失败，请检查邮箱账号和授权码是否正确。")
        elif "EOF" in str(e):
            print("提示: 连接意外关闭。可能原因:")
            print("  1. 网络不稳定或超时")
            print("  2. 服务器拒绝连接（如授权失败、IP被封锁）")
            print("  3. SSL/TLS配置错误")
    except socket.error as e:
        print(f"网络连接错误: {e}")
        print(f"提示: 请检查网络连接和POP3服务器地址（{email_provider}的POP3服务器是否正确）。")
    except UnicodeDecodeError as e:
        print(f"解码错误: {e}")
        print("提示: 邮件内容可能使用了非UTF-8编码，尝试其他编码（如GBK）。")
    except Exception as e:
        print(f"未知错误: {e}")
    finally:
        # 确保关闭连接
        if server:
            try:
                server.quit()
                print("已关闭与服务器的连接")
            except:
                print("关闭连接时发生错误")

if __name__ == "__main__":
    # 使用示例 - 请替换为实际信息
   # email_account = "yichuancq@qq.com"  # 你的邮箱账号
    #password = "dpklcvuhkyyzdjfc"      # 你的邮箱授权码
    email_account = "f13603054278@163.com"  # 你的邮箱账号
    password = "FAMQdq9zRJyzJsMx"      # 你的邮箱授权码
    # email_account = "your_email@example.com"  # 你的邮箱账号
    # password = "your_authorization_code"      # 你的邮箱授权码
    email_provider = "163"                    # 邮箱提供商，支持163或qq
    
    print("=" * 50)
    print(f"邮箱接收工具 - 尝试接收 {email_account} 的邮件")
    print("=" * 50)
    
    get_email_content(email_account, password, email_provider)    