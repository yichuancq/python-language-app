import tkinter as tk
from tkinter import filedialog, messagebox
import paramiko
import pandas as pd
import logging
from datetime import datetime
import configparser

# 配置日志记录
logging.basicConfig(filename='file_sync.log', level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')

# 全局变量用于存储表格数据
data = []

# 读取配置文件
config = configparser.ConfigParser()
#D:\IdeaProjects\python-language-app\ftp\config.ini
config.read('ftp\config.ini')
# config.read('config.ini')

try:
    server = config.get('server', 'address')
    port = config.getint('server', 'port')
    user = config.get('server', 'username')
    password = config.get('server', 'password')
    local_dir = config.get('paths', 'local_dir')
    remote_dir = config.get('paths', 'remote_dir')
except (configparser.NoSectionError, configparser.NoOptionError):
    logging.error("配置文件读取错误，请检查 config.ini 文件")
    messagebox.showerror("错误", "配置文件读取错误，请检查 config.ini 文件")


def sync_files():
    try:
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(server, port, user, password)
        sftp = ssh.open_sftp()

        def sync_recursive(local_path, remote_path):
            try:
                for item in sftp.listdir_attr(remote_path):
                    remote_item_path = f"{remote_path}/{item.filename}"
                    local_item_path = f"{local_path}/{item.filename}"

                    if item.st_mode & 0o40000:  # 是目录
                        if not pd.io.common.is_dir(local_item_path):
                            pd.io.common.makedirs(local_item_path)
                        sync_recursive(local_item_path, remote_item_path)
                    else:  # 是文件
                        sftp.get(remote_item_path, local_item_path)
                        sync_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        data.append([item.filename, local_item_path, sync_time, "成功"])
                        logging.info(f"同步文件 {item.filename} 到 {local_item_path} 成功")
            except Exception as e:
                logging.error(f"同步文件时出错: {e}")
                messagebox.showerror("错误", f"同步文件时出错: {e}")

        sync_recursive(local_dir, remote_dir)
        update_table()
        sftp.close()
        ssh.close()
    except Exception as e:
        logging.error(f"连接服务器时出错: {e}")
        messagebox.showerror("错误", f"连接服务器时出错: {e}")


def select_local_dir():
    global local_dir
    local_dir = filedialog.askdirectory()
    local_dir_entry.delete(0, tk.END)
    local_dir_entry.insert(0, local_dir)


def update_table():
    df = pd.DataFrame(data, columns=["文件名称", "路径", "同步时间", "同步状态"])
    for widget in table_frame.winfo_children():
        widget.destroy()
    for i, col in enumerate(df.columns):
        tk.Label(table_frame, text=col, borderwidth=1, relief="solid", width=20).grid(row=0, column=i)
    for r, row in df.iterrows():
        for c, value in enumerate(row):
            tk.Label(table_frame, text=value, borderwidth=1, relief="solid", width=20).grid(row=r + 1, column=c)


# 创建主窗口
root = tk.Tk()
root.title("文件同步工具")

# 服务器信息输入框
tk.Label(root, text="服务器地址:").grid(row=0, column=0)
server_entry = tk.Entry(root)
server_entry.insert(0, server)
server_entry.grid(row=0, column=1)

tk.Label(root, text="端口:").grid(row=1, column=0)
port_entry = tk.Entry(root)
port_entry.insert(0, str(port))
port_entry.grid(row=1, column=1)

tk.Label(root, text="用户名:").grid(row=2, column=0)
user_entry = tk.Entry(root)
user_entry.insert(0, user)
user_entry.grid(row=2, column=1)

tk.Label(root, text="密码:").grid(row=3, column=0)
password_entry = tk.Entry(root, show="*")
password_entry.insert(0, password)
password_entry.grid(row=3, column=1)

# 本地和远程目录选择
tk.Label(root, text="本地目录:").grid(row=4, column=0)
local_dir_entry = tk.Entry(root)
local_dir_entry.insert(0, local_dir)
local_dir_entry.grid(row=4, column=1)
tk.Button(root, text="选择本地目录", command=select_local_dir).grid(row=4, column=2)

tk.Label(root, text="远程目录:").grid(row=5, column=0)
remote_dir_entry = tk.Entry(root)
remote_dir_entry.insert(0, remote_dir)
remote_dir_entry.grid(row=5, column=1)

# 同步按钮
sync_button = tk.Button(root, text="开始同步", command=sync_files)
sync_button.grid(row=6, column=0, columnspan=3)

# 表格框架
table_frame = tk.Frame(root)
table_frame.grid(row=7, column=0, columnspan=3)

root.mainloop()
    