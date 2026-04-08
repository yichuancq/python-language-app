import sys
import pika
import configparser
import logging
import threading
import time
from datetime import datetime
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, font
import queue

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    filename='rabbitmq_client.log'
)

class QueueHandler(logging.Handler):
    """将日志消息放入队列的处理器"""
    def __init__(self, log_queue):
        super().__init__()
        self.log_queue = log_queue

    def emit(self, record):
        self.log_queue.put(self.format(record))

class RabbitMQClient:
    """RabbitMQ客户端，处理消息的发送和接收"""
    def __init__(self, config_file="rabbitmq.ini"):
        self.config_file = config_file
        self.config = self.load_config()
        self.connection = None
        self.channel = None
        self.receive_thread = None
        self.is_receiving = False
        
    def load_config(self):
        """从配置文件加载RabbitMQ配置"""
        config = configparser.ConfigParser()
        config.read(self.config_file)
        
        # 设置默认值
        if 'rabbitmq' not in config:
            config['rabbitmq'] = {
                'host': 'localhost',
                'port': '5672',
                'virtual_host': '/gh-host',
                'username': 'gh',
                'password': 'gh123',
                'queue_name': 'guanhua25',
                'exchange_name': 'topic.gh.zhxmsg',
                'exchange_type': 'topic',
                'routing_key': 'msg'
            }
            self.save_config(config)
            
        return config['rabbitmq']
    
    def save_config(self, config=None):
        """保存配置到文件"""
        if config is None:
            config = configparser.ConfigParser()
            config['rabbitmq'] = self.config
            
        with open(self.config_file, 'w') as f:
            config.write(f)
    
    def connect(self):
        """连接到RabbitMQ服务器"""
        try:
            credentials = pika.PlainCredentials(
                self.config['username'], 
                self.config['password']
            )
            parameters = pika.ConnectionParameters(
                host=self.config['host'],
                port=int(self.config['port']),
                virtual_host=self.config['virtual_host'],
                credentials=credentials,
                heartbeat=600,
                blocked_connection_timeout=300
            )
            
            self.connection = pika.BlockingConnection(parameters)
            self.channel = self.connection.channel()
            
            # 声明交换机
            self.channel.exchange_declare(
                exchange=self.config['exchange_name'],
                exchange_type=self.config['exchange_type'],
                durable=True
            )
            
            # 声明队列
            self.channel.queue_declare(
                queue=self.config['queue_name'],
                durable=True
            )
            
            # 绑定队列到交换机
            self.channel.queue_bind(
                exchange=self.config['exchange_name'],
                queue=self.config['queue_name'],
                routing_key=self.config['routing_key']
            )
            
            logging.info("成功连接到RabbitMQ服务器")
            return True
        except Exception as e:
            logging.error(f"连接失败: {str(e)}")
            return False
    
    def disconnect(self):
        """断开与RabbitMQ服务器的连接"""
        self.is_receiving = False
        
        if self.receive_thread and self.receive_thread.is_alive():
            self.receive_thread.join(timeout=2.0)
            
        if self.connection and self.connection.is_open:
            self.connection.close()
            logging.info("已断开与RabbitMQ服务器的连接")
    
    def send_message(self, message):
        """发送消息到RabbitMQ"""
        try:
            if not self.connection or not self.connection.is_open:
                if not self.connect():
                    return False
            
            self.channel.basic_publish(
                exchange=self.config['exchange_name'],
                routing_key=self.config['routing_key'],
                body=message.encode('utf-8'),
                properties=pika.BasicProperties(
                    delivery_mode=2,  # 持久化消息
                )
            )
            
            logging.info(f"发送消息: {message}")
            return True
        except Exception as e:
            logging.error(f"发送消息失败: {str(e)}")
            return False
    
    def start_receiving(self, callback):
        """开始接收消息"""
        if self.is_receiving:
            return
            
        self.is_receiving = True
        self.receive_thread = threading.Thread(target=self._receive_messages, args=(callback,))
        self.receive_thread.daemon = True
        self.receive_thread.start()
    
    def _receive_messages(self, callback):
        """消息接收线程函数"""
        try:
            if not self.connection or not self.connection.is_open:
                if not self.connect():
                    return
            
            # 设置消费者
            self.channel.basic_consume(
                queue=self.config['queue_name'],
                on_message_callback=callback,
                auto_ack=True
            )
            
            logging.info("开始接收消息...")
            
            # 开始消费消息
            while self.is_receiving and self.connection.is_open:
                try:
                    self.connection.process_data_events(time_limit=1)  # 每秒检查一次
                except Exception as e:
                    if self.is_receiving:
                        logging.error(f"接收消息时发生错误: {str(e)}")
                        time.sleep(1)  # 等待并重试
            
            logging.info("停止接收消息")
        except Exception as e:
            logging.error(f"接收线程异常: {str(e)}")

class LogHandler:
    """日志处理类，用于将日志显示在Tkinter界面上"""
    def __init__(self, log_widget):
        self.log_widget = log_widget
        self.log_queue = queue.Queue()
        self.handler = QueueHandler(self.log_queue)
        self.formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        self.handler.setFormatter(self.formatter)
        logging.getLogger().addHandler(self.handler)
        
        # 开始轮询日志队列
        self.poll_log_queue()
    
    def poll_log_queue(self):
        """轮询日志队列，更新UI"""
        while not self.log_queue.empty():
            try:
                record = self.log_queue.get(block=False)
                self.log_widget.configure(state='normal')
                self.log_widget.insert(tk.END, record + '\n')
                self.log_widget.configure(state='disabled')
                self.log_widget.yview(tk.END)
            except queue.Empty:
                pass
        
        # 每100ms检查一次队列
        self.log_widget.after(100, self.poll_log_queue)

class MainApplication(tk.Tk):
    """主应用类"""
    def __init__(self):
        super().__init__()
        
        self.title("RabbitMQ消息测试工具")
        self.geometry("800x600")
        
        # 设置中文字体
        default_font = font.nametofont("TkDefaultFont")
        default_font.configure(family="SimHei", size=10)
        self.option_add("*Font", default_font)
        
        self.rabbitmq_client = RabbitMQClient()
        self.create_widgets()
        
        # 加载配置到UI
        self.load_config_to_ui()
        
        # 连接到RabbitMQ
        self.connect_to_rabbitmq()
        
        # 状态栏更新
        self.update_status("就绪")
    
    def create_widgets(self):
        """创建界面组件"""
        # 创建主框架
        main_frame = ttk.Frame(self, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建标签页控件
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.BOTH, expand=True)
        
        # 创建发送消息标签页
        send_tab = ttk.Frame(notebook)
        notebook.add(send_tab, text="发送消息")
        
        # 消息输入框
        ttk.Label(send_tab, text="消息内容:").pack(anchor=tk.W, pady=(5, 0))
        self.msg_input = scrolledtext.ScrolledText(send_tab, wrap=tk.WORD, height=5)
        self.msg_input.pack(fill=tk.X, pady=(0, 10))
        self.msg_input.insert(tk.END, "请输入要发送的消息...")
        
        # 发送按钮
        self.send_btn = ttk.Button(send_tab, text="发送消息", command=self.send_message)
        self.send_btn.pack(anchor=tk.E)
        
        # 创建接收消息标签页
        receive_tab = ttk.Frame(notebook)
        notebook.add(receive_tab, text="接收消息")
        
        # 接收消息文本框
        ttk.Label(receive_tab, text="接收到的消息:").pack(anchor=tk.W, pady=(5, 0))
        self.receive_text = scrolledtext.ScrolledText(receive_tab, wrap=tk.WORD, state='disabled')
        self.receive_text.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 接收控制按钮
        btn_frame = ttk.Frame(receive_tab)
        btn_frame.pack(fill=tk.X)
        
        self.start_receive_btn = ttk.Button(btn_frame, text="开始接收", command=self.start_receiving)
        self.start_receive_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.stop_receive_btn = ttk.Button(btn_frame, text="停止接收", command=self.stop_receiving, state=tk.DISABLED)
        self.stop_receive_btn.pack(side=tk.LEFT)
        
        # 创建配置标签页
        config_tab = ttk.Frame(notebook)
        notebook.add(config_tab, text="配置")
        
        # 创建配置项输入框
        config_items = [
            ("主机:", "host"), ("端口:", "port"), 
            ("虚拟主机:", "virtual_host"), ("用户名:", "username"),
            ("密码:", "password"), ("队列名称:", "queue_name"),
            ("交换机名称:", "exchange_name"), ("交换机类型:", "exchange_type"),
            ("路由键:", "routing_key")
        ]
        
        self.config_inputs = {}
        
        for label_text, key in config_items:
            frame = ttk.Frame(config_tab)
            frame.pack(fill=tk.X, pady=2)
            
            ttk.Label(frame, text=label_text, width=12).pack(side=tk.LEFT, padx=(0, 5))
            self.config_inputs[key] = ttk.Entry(frame)
            self.config_inputs[key].pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # 配置按钮
        config_btn_frame = ttk.Frame(config_tab)
        config_btn_frame.pack(fill=tk.X, pady=10)
        
        self.save_config_btn = ttk.Button(config_btn_frame, text="保存配置", command=self.save_config)
        self.save_config_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.apply_config_btn = ttk.Button(config_btn_frame, text="应用配置", command=self.apply_config)
        self.apply_config_btn.pack(side=tk.LEFT)
        
        # 创建日志标签页
        log_tab = ttk.Frame(notebook)
        notebook.add(log_tab, text="日志")
        
        ttk.Label(log_tab, text="日志信息:").pack(anchor=tk.W, pady=(5, 0))
        self.log_text = scrolledtext.ScrolledText(log_tab, wrap=tk.WORD, state='disabled')
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # 初始化日志处理
        self.log_handler = LogHandler(self.log_text)
        
        # 创建状态栏
        self.status_var = tk.StringVar()
        self.status_bar = ttk.Label(self, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def update_status(self, message):
        """更新状态栏消息"""
        self.status_var.set(message)
        self.update_idletasks()
    
    def load_config_to_ui(self):
        """从配置加载到UI"""
        for key, input_field in self.config_inputs.items():
            input_field.delete(0, tk.END)
            input_field.insert(0, self.rabbitmq_client.config.get(key, ''))
    
    def save_config(self):
        """保存配置到文件"""
        for key, input_field in self.config_inputs.items():
            self.rabbitmq_client.config[key] = input_field.get()
        
        self.rabbitmq_client.save_config()
        messagebox.showinfo("成功", "配置已保存")
        logging.info("配置已保存")
    
    def apply_config(self):
        """应用配置"""
        # 停止接收
        self.stop_receiving()
        
        # 断开当前连接
        self.rabbitmq_client.disconnect()
        
        # 加载新配置
        for key, input_field in self.config_inputs.items():
            self.rabbitmq_client.config[key] = input_field.get()
        
        # 连接到RabbitMQ
        if self.connect_to_rabbitmq():
            messagebox.showinfo("成功", "配置已应用")
            logging.info("配置已应用")
        else:
            messagebox.showerror("错误", "应用配置失败，请检查配置项")
    
    def connect_to_rabbitmq(self):
        """连接到RabbitMQ"""
        self.update_status("正在连接到RabbitMQ...")
        
        if self.rabbitmq_client.connect():
            self.update_status("已连接到RabbitMQ")
            return True
        else:
            self.update_status("连接RabbitMQ失败")
            return False
    
    def send_message(self):
        """发送消息"""
        message = self.msg_input.get("1.0", tk.END).strip()
        
        if not message or message == "请输入要发送的消息...":
            messagebox.showwarning("警告", "消息内容不能为空")
            return
        
        if self.rabbitmq_client.send_message(message):
            self.msg_input.delete("1.0", tk.END)
            self.msg_input.insert(tk.END, "请输入要发送的消息...")
            self.update_status("消息发送成功")
        else:
            self.update_status("消息发送失败")
    
    def start_receiving(self):
        """开始接收消息"""
        if not self.rabbitmq_client.is_receiving:
            self.rabbitmq_client.start_receiving(self.message_callback)
            self.start_receive_btn.config(state=tk.DISABLED)
            self.stop_receive_btn.config(state=tk.NORMAL)
            self.update_status("正在接收消息...")
    
    def stop_receiving(self):
        """停止接收消息"""
        if self.rabbitmq_client.is_receiving:
            self.rabbitmq_client.is_receiving = False
            self.start_receive_btn.config(state=tk.NORMAL)
            self.stop_receive_btn.config(state=tk.DISABLED)
            self.update_status("已停止接收消息")
    
    def message_callback(self, ch, method, properties, body):
        """消息回调函数"""
        try:
            # 确保在主线程中更新UI
            self.after(0, self._update_receive_text, body)
        except Exception as e:
            logging.error(f"处理接收到的消息时出错: {str(e)}")
    
    def _update_receive_text(self, body):
        """更新接收文本框"""
        self.receive_text.configure(state='normal')
        self.receive_text.insert(tk.END, f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {body.decode('utf-8')}\n")
        self.receive_text.configure(state='disabled')
        self.receive_text.yview(tk.END)
    
    def on_closing(self):
        """窗口关闭时调用"""
        self.stop_receiving()
        self.rabbitmq_client.disconnect()
        self.destroy()

if __name__ == "__main__":
    app = MainApplication()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()    