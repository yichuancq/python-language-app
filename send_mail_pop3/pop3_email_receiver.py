
# # -*- coding: gbk -*-
# import poplib
# from email.parser import Parser
# from email.header import decode_header
# from email.utils import parseaddr
# # 邮箱配置
# email_config = {
#     "163": {
#         "pop_server": "pop.163.com",
#         "pop_port": 995,
#         "use_ssl": True
#     },
#     "qq": {
#         "pop_server": "pop.qq.com",
#         "pop_port": 465,
#         "use_ssl": False
#     }
# }

# def decode_str(s):
#     """解码邮件头中的编码字符串"""
#     value, charset = decode_header(s)[0]
#     if charset:
#         value = value.decode(charset)
#     return value

# def get_email_content(email_account, password, email_provider):
#     """接收邮件并解析内容"""
#     try:
#         # 获取邮箱配置
#         config = email_config.get(email_provider.lower())
#         if not config:
#             print(f"不支持的邮箱提供商: {email_provider}")
#             return
        
#         # 连接POP3服务器
#         if config["use_ssl"]:
#             server = poplib.POP3_SSL(config["pop_server"], config["pop_port"])
#         else:
#             server = poplib.POP3(config["pop_server"], config["pop_port"])
        
#         # 打印POP3服务器欢迎信息
#         print(server.getwelcome().decode('utf-8'))
#         #  print(server.getwelcome().decode('utf-8'))
        
#         # 登录邮箱
#         server.user(email_account)
#         server.pass_(password)
        
#         # 获取邮件数量和占用空间
#         print(f"邮件数量: {len(server.list()[1])}")
#         print(f"占用空间: {server.stat()[1]}")
        
#         # 获取最新的一封邮件
#         resp, mails, octets = server.list()
#         index = len(mails)
#         resp, lines, octets = server.retr(index)
        
#         # 解析邮件
#         # msg_content = b'\r\n'.join(lines).decode('bgk')
#         msg_content = b'\r\n'.join(lines).decode('utf-8')
#         msg = Parser().parsestr(msg_content)
        
#         # 解析邮件头
#         for header in ['From', 'To', 'Subject']:
#             value = msg.get(header, '')
#             if value:
#                 if header == 'Subject':
#                     value = decode_str(value)
#                 else:
#                     hdr, addr = parseaddr(value)
#                     name = decode_str(hdr)
#                     value = f"{name} <{addr}>"
#             print(f"{header}: {value}")
        
#         # 关闭连接
#         server.quit()
        
#     except Exception as e:
#         print(f"邮件接收失败: {str(e)}")
  
# if __name__ == "__main__":
#     # 使用示例
#     email_account = "yichuancq@qq.com"  # 你的邮箱账号
#     password = "dpklcvuhkyyzdjfc"      # 你的邮箱授权码
#     #   email_account = "your_email@example.com"  # 你的邮箱账号
#     # password = "your_authorization_code"      # 你的邮箱授权码
#     email_provider = "qq"                    # 邮箱提供商，支持163或qq

    
#     get_email_content(email_account, password, email_provider)    