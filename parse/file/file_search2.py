import os
import logging
# 在sita 报文找匹配和航班号和机号，输出所在行号
# 配置日志记录
logging.basicConfig(filename='search_results.log', level=logging.INFO,
                    format='%(asctime)s - %(message)s', encoding='utf-8')

def search_files(folder_path, search_string1, search_string2):
    for root, dirs, files in os.walk(folder_path):
        for file in files:
            if file.endswith(('.txt', '.log')):
                file_path = os.path.join(root, file)
                try:
                    # 以二进制模式读取文件并忽略错误
                    with open(file_path, 'rb') as f:
                        content = f.read()
                        try:
                            text = content.decode('utf-8', errors='ignore')
                            lines = text.splitlines()
                            for line_number, line in enumerate(lines, start=1):
                                # 检查一行是否同时包含两个搜索字符串
                                if search_string1 in line and search_string2 in line:
                                    message = f"文件路径: {file_path}, 文件名称: {file}, 匹配行号: {line_number}"
                                    logging.info(message)
                                    print(message)
                        except Exception as e:
                            logging.error(f"解码文件 {file_path} 时出错: {e}")
                except Exception as e:
                    logging.error(f"读取文件 {file_path} 时出错: {e}")
#  在sita 报文找匹配和航班号和机号，输出所在行号
if __name__ == "__main__":
#  在sita 报文找匹配和航班号和机号，输出所在行号
    # 通过两个字符串去匹配，查找内容
    folder_to_search = 'C:\\Users\\yichuan\\Desktop\\报文\\20250510'

    # search_string1 = "FM9308"
    # search_string2 = "B6085" 
    search_string1 = "CZ3249"
    search_string2 = "B32L2" 
     # 替换为你实际要搜索的第二个关键字
    search_files(folder_to_search, search_string1, search_string2)
    