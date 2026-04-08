import os
import time
import logging

# 配置日志记录
logging.basicConfig(filename='split_text.log', level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')

# 定义全局分隔符
SEPARATOR = "-------------------------------------------------------------------------------"
# 分割文件的大小
# file_split_size=20
# 分割文件的大小
file_split_size=2000
# file_split_size=500

#分割并保存
def split_and_save_text(input_dir, output_prefix, separator=SEPARATOR):
    # 构建完整的输入文件路径
    input_file_path = os.path.join(input_dir, "input.txt")
    # 读取文件内容
    try:
        with open(input_file_path, 'r', encoding='utf-8') as file:
            lines = file.readlines()
    except FileNotFoundError:
        logging.error(f"错误: 文件 {input_file_path} 未找到。")
        return
    except Exception as e:
        logging.error(f"错误: 读取文件时发生未知错误: {e}")
        return

    current_folder_index = 0
    current_text = []
    separator_count = 0
    folder_count = 0
    file_count = 0

    for line in lines:
        if line.strip() == separator:
            current_text.append(line)  # 将分隔符添加到当前文本块
            separator_count += 1
            if separator_count % file_split_size == 0:
                # 创建新文件夹，使用输出前缀
                folder_name = os.path.join(output_prefix, f"folder_{current_folder_index}")
                os.makedirs(folder_name, exist_ok=True)
                folder_count += 1

                # 生成文件名，以 SITA_FEIFEN 开头，以当前系统时间戳结尾
                timestamp = str(int(time.time()))
                file_name = f"SITA_FEIFEN_{timestamp}.txt"
                file_path = os.path.join(folder_name, file_name)

                # 保存文本到文件
                try:
                    with open(file_path, 'w', encoding='utf-8') as output_file:
                        output_file.writelines(current_text)
                    file_size = os.path.getsize(file_path)
                    with open(file_path, 'r', encoding='utf-8') as f:
                        line_count = len(f.readlines())
                    logging.info(f"文件 {file_path} 已保存，字节大小: {file_size}，行数: {line_count}")
                    file_count += 1
                except Exception as e:
                    logging.error(f"错误: 保存文件 {file_path} 时发生未知错误: {e}")

                # 重置变量
                current_text = []
                current_folder_index += 1
        else:
            current_text.append(line)

    # 处理最后一部分文本
    if current_text:
        # 创建新文件夹，使用输出前缀
        folder_name = os.path.join(output_prefix, f"folder_{current_folder_index}")
        os.makedirs(folder_name, exist_ok=True)
        folder_count += 1
        # 生成文件名，以 SITA_FEIFEN 开头，以当前系统时间戳结尾
        timestamp = str(int(time.time()))
        file_name = f"SITA_FEIFEN_{timestamp}.txt"
        file_path = os.path.join(folder_name, file_name)
        try:
            with open(file_path, 'w', encoding='utf-8') as output_file:
                output_file.writelines(current_text)
            file_size = os.path.getsize(file_path)
            with open(file_path, 'r', encoding='utf-8') as f:
                line_count = len(f.readlines())
            logging.info(f"文件 {file_path} 已保存，字节大小: {file_size}，行数: {line_count}")
            file_count += 1
        except Exception as e:
            logging.error(f"错误: 保存文件 {file_path} 时发生未知错误: {e}")

    logging.info(f"总共创建了 {folder_count} 个文件夹和 {file_count} 个文件。")

if __name__ == "__main__":
    # 当前这个设置的是相对路，也可以写绝对路径
    input_dir = r"file_ops"  # 自定义读取目录
    output_prefix = r"file_ops\sita"  # 自定义存放文件的前缀目录
    split_and_save_text(input_dir, output_prefix)
    