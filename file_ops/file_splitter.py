import re
import os
from datetime import datetime
import shutil

class LineBasedSplitter:
    # 分隔符定义
    SEPARATOR = "-------------------------------------------------------------------------------"
    # 输出目录
    #D:\IdeaProjects\parse-report-file\split_files
    OUTPUT_DIR = "D:\IdeaProjects\parse-report-file\split_files/"
    # 用于匹配Message RCV时间的正则表达式
    RCV_TIME_PATTERN = re.compile(r"Message RCV (\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2})")
    # 日期格式
    INPUT_DATE_FORMAT = "%Y/%m/%d %H:%M:%S"
    OUTPUT_DATE_FORMAT = "%Y%m%d%H%M%S"
    
    class MessageContent:
        """存储报文内容的内部类"""
        def __init__(self):
            self.lines = []
            
        def add_line(self, line):
            self.lines.append(line)
            
        def get_lines(self):
            return self.lines
            
        def extract_timestamp(self):
            """从报文中提取时间戳"""
            for line in self.lines:
                match = LineBasedSplitter.RCV_TIME_PATTERN.search(line)
                if match:
                    try:
                        # 解析时间并转换格式
                        date_str = match.group(1)
                        date_obj = datetime.strptime(date_str, LineBasedSplitter.INPUT_DATE_FORMAT)
                        return date_obj.strftime(LineBasedSplitter.OUTPUT_DATE_FORMAT)
                    except ValueError as e:
                        print(f"解析时间戳失败: {e}")
                        return None
            return None
    
    @classmethod
    def split_file(cls, input_file_path):
        """分割文件的主方法"""
        # 创建输出目录，如果存在则先清空
        if os.path.exists(cls.OUTPUT_DIR):
            shutil.rmtree(cls.OUTPUT_DIR)
        os.makedirs(cls.OUTPUT_DIR, exist_ok=True)
        
        # 处理报文
        try:
            with open(input_file_path, 'r', encoding='utf-8') as reader:
                cls.process_messages(reader)
        except IOError as e:
            raise RuntimeError(f"读取输入文件时发生错误: {str(e)}") from e
            
        print(f"所有报文处理完成，输出目录：{os.path.abspath(cls.OUTPUT_DIR)}")
    
    @classmethod
    def process_messages(cls, reader):
        """处理报文内容"""
        messages = []
        current_message = None
        in_message = False
        line_number = 0
        
        # 逐行读取文件
        for line in reader:
            line_number += 1
            trimmed_line = line.strip()
            
            # 检查是否是分隔符
            if trimmed_line == cls.SEPARATOR:
                if not in_message:
                    # 开始新报文
                    current_message = cls.MessageContent()
                    current_message.add_line(line.rstrip('\n'))  # 保留原始行，去除自动添加的换行符
                    in_message = True
                else:
                    # 结束当前报文
                    current_message.add_line(line.rstrip('\n'))
                    messages.append(current_message)
                    
                    # 立即处理刚完成的报文
                    try:
                        cls.save_message(current_message, len(messages))
                    except Exception as e:
                        print(f"处理报文 {len(messages)} 时出错: {str(e)}")
                    
                    in_message = False
                    current_message = None
            elif in_message and current_message is not None:
                # 添加报文内容行
                current_message.add_line(line.rstrip('\n'))
        
        # 处理最后一个未闭合的报文
        if in_message and current_message is not None:
            current_message.add_line(cls.SEPARATOR)  # 补全结束分隔符
            messages.append(current_message)
            try:
                cls.save_message(current_message, len(messages))
            except Exception as e:
                print(f"处理最后一个报文时出错: {str(e)}")
            print("注意：最后一个报文缺少结束分隔符，已自动补全")
        
        print(f"共处理 {len(messages)} 个报文")
    
    @classmethod
    def save_message(cls, message, file_number):
        """保存报文到文件"""
        # 提取时间戳，如果提取失败则使用当前时间
        timestamp = message.extract_timestamp()
        if timestamp is None:
            timestamp = datetime.now().strftime(cls.OUTPUT_DATE_FORMAT)
            print(f"警告：报文 {file_number} 未找到有效时间戳，使用当前时间 {timestamp}")
        
        # 构建文件名：message_序号_时间戳.txt
        output_filename = f"message_{file_number}_{timestamp}.txt"
        output_path = os.path.join(cls.OUTPUT_DIR, output_filename)
        
        # 写入文件
        with open(output_path, 'w', encoding='utf-8') as writer:
            for line in message.get_lines():
                writer.write(line + '\n')
        
        # 输出处理信息
        print(f"完成文件: {output_path}, 行数: {len(message.get_lines())}")


# 使用示例
if __name__ == "__main__":
    import sys
    input_file ="C:\\Users\\yichuan\\Downloads\\每天查询报文组\\SITA_FEIFEN.txt";
    try:
        LineBasedSplitter.split_file(input_file)
    except Exception as e:
        print(f"处理过程中发生错误: {str(e)}")
        sys.exit(1)
    