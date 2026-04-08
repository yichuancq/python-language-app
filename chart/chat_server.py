import socket
import threading


class ChatServer:
    def __init__(self, host='127.0.0.1', port=8888):
        self.host = host
        self.port = port
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)
        self.clients = {}
        print(f"服务器已启动，监听 {self.host}:{self.port}")

    def handle_client(self, client_socket, client_address):
        try:
            client_name = client_socket.recv(1024).decode('utf-8')
            self.clients[client_name] = client_socket
            print(f"{client_name} 已连接，地址: {client_address}")

            while True:
                data = client_socket.recv(1024)
                if not data:
                    break
                message = data.decode('utf-8')
                target_name, content = message.split(':', 1)
                if target_name in self.clients:
                    target_socket = self.clients[target_name]
                    target_socket.send(f"{client_name}:{content}".encode('utf-8'))
        except:
            pass
        finally:
            if client_name in self.clients:
                del self.clients[client_name]
            client_socket.close()
            print(f"{client_name} 已断开连接")

    def start(self):
        while True:
            client_socket, client_address = self.server_socket.accept()
            client_thread = threading.Thread(target=self.handle_client, args=(client_socket, client_address))
            client_thread.start()


if __name__ == "__main__":
    server = ChatServer()
    server.start()