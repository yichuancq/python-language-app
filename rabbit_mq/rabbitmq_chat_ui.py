#  config_file_path = 'D:\\IdeaProjects\\python-language-app\\rabbit_mq\\rabbitmq_config.ini'
import pika
import tkinter as tk
from tkinter import filedialog
import os
import base64
import configparser
import threading

# MQ 消息队列实现
class ChatApp:
    def __init__(self, root):
        self.root = root
        # 读取配置文件
        config = configparser.ConfigParser()
        config_file_path = 'D:\\IdeaProjects\\python-language-app\\rabbit_mq\\rabbitmq_config.ini'
        if not os.path.exists(config_file_path):
            print(f"错误: 配置文件 {config_file_path} 不存在。")
            return
        try:
            config.read(config_file_path)
            rabbitmq_config = config['rabbitmq']
            self.queue_name = rabbitmq_config.get('queue_name')
            if not self.queue_name:
                print("错误: 配置文件中缺少 queue_name 配置。")
                return
        except KeyError:
            print("错误: 配置文件中缺少 [rabbitmq] 节。")
            return
        host = rabbitmq_config.get('host', 'localhost')
        port = int(rabbitmq_config.get('port', 5672))
        username = rabbitmq_config.get('username', 'guest')
        password = rabbitmq_config.get('password', 'guest')

        self.root.title(f"Chat - {self.queue_name}")

        # 初始化 RabbitMQ 连接
        credentials = pika.PlainCredentials(username, password)
        self.connection = pika.BlockingConnection(
            pika.ConnectionParameters(host=host, port=port, credentials=credentials)
        )
        self.channel = self.connection.channel()
        self.channel.queue_declare(queue=self.queue_name)

        # 创建 UI 组件
        self.message_listbox = tk.Listbox(root, width=50, height=20)
        self.message_listbox.pack()

        self.message_entry = tk.Entry(root, width=40)
        self.message_entry.pack(side=tk.LEFT)

        self.send_button = tk.Button(root, text="发送文字", command=self.send_text)
        self.send_button.pack(side=tk.LEFT)

        self.send_file_button = tk.Button(root, text="发送文件", command=self.send_file)
        self.send_file_button.pack(side=tk.LEFT)

        # 启动接收消息的线程
        self.receive_thread = threading.Thread(target=self.receive_messages)
        self.receive_thread.daemon = True
        self.receive_thread.start()

    def send_text(self):
        message = self.message_entry.get()
        if message:
            self.channel.basic_publish(exchange='',
                                       routing_key=self.queue_name,
                                       body=message)
            self.message_listbox.insert(tk.END, f"你: {message}")
            self.message_entry.delete(0, tk.END)

    def send_file(self):
        file_path = filedialog.askopenfilename()
        if file_path:
            file_name = os.path.basename(file_path)
            with open(file_path, 'rb') as file:
                file_content = file.read()
            encoded_content = base64.b64encode(file_content).decode('utf-8')
            message = f"FILE:{file_name}:{encoded_content}"
            self.channel.basic_publish(exchange='',
                                       routing_key=self.queue_name,
                                       body=message)
            self.message_listbox.insert(tk.END, f"你发送了文件: {file_name}")

    def receive_messages(self):
        def callback(ch, method, properties, body):
            message = body.decode('utf-8')
            if message.startswith("FILE:"):
                parts = message.split(':', 2)
                file_name = parts[1]
                encoded_content = parts[2]
                file_content = base64.b64decode(encoded_content)
                with open(file_name, 'wb') as file:
                    file.write(file_content)
                self.root.after(0, lambda: self.message_listbox.insert(tk.END, f"收到文件: {file_name}"))
            else:
                self.root.after(0, lambda: self.message_listbox.insert(tk.END, f"对方: {message}"))

        self.channel.basic_consume(queue=self.queue_name,
                                   on_message_callback=callback,
                                   auto_ack=True)
        self.channel.start_consuming()


if __name__ == "__main__":
    root = tk.Tk()
    app = ChatApp(root)
    root.mainloop()
    