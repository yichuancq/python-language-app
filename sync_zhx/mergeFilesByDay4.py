# -*- coding: utf-8 -*-
"""
把业务小文件合并为大文件
将backup目录下按日期归档的小文件按照生成时间顺序合并成按天的大文件

说明：
1、对每个业务类型的文件列表按照时间戳进行排序，确保文件按生成时间顺序处理
2、为每个业务类型创建一个按天的大文件(格式: xxxx_YYYYMMDD.txt)
3、按时间顺序读取小文件内容并追加到大文件中
4、确保每个小文件内容保持原样，并在文件间添加必要的换行符
5、合并后的文件存放到指定的DESTINATION_DIR目录
6、支持从配置文件读取目录路径，若无配置文件则创建默认配置

date:2025.06.25
use:python3.7.2
by: zhongpt
"""

import os
import re
from datetime import datetime
import chardet
import configparser

def detect_file_encoding(file_path):
    """检测文件编码"""
    with open(file_path, 'rb') as f:
        raw_data = f.read(1024)
    result = chardet.detect(raw_data)
    return result['encoding']

def merge_backup_files(backup_dir, destination_dir):
    """
    合并备份目录下的小文件为按天的大文件，并将结果存放到指定目录

    参数:
        backup_dir (str): 备份目录路径
        destination_dir (str): 合并后文件存放目录
    """
    # 确保目标目录存在
    os.makedirs(destination_dir, exist_ok=True)
    
    # 遍历备份目录下的所有日期目录
    for date_dir in os.listdir(backup_dir):
        date_dir_path = os.path.join(backup_dir, date_dir)

        # 确保是目录且目录名是8位数字(YYYYMMDD格式)
        if not os.path.isdir(date_dir_path) or not re.match(r'^\d{8}$', date_dir):
            continue

        print(f"正在处理日期目录: {date_dir}")

        # 用于存储不同业务类型的文件列表 {业务类型: [文件信息]}
        file_groups = {}

        # 遍历日期目录下的所有小文件
        for filename in os.listdir(date_dir_path):
            file_path = os.path.join(date_dir_path, filename)

            # 跳过非文件项
            if not os.path.isfile(file_path):
                continue

            # 解析文件名格式: xxxx_YYYYMMDDHHMMSS.txt
            match = re.match(r'^(.+?)_(\d{14})\.txt$', filename)
            if not match:
                continue

            biz_type = match.group(1)  # 业务类型
            file_time_str = match.group(2)  # 文件时间戳

            try:
                # 解析文件时间
                file_time = datetime.strptime(file_time_str, '%Y%m%d%H%M%S')
            except ValueError:
                continue

            # 按业务类型分组存储文件信息
            if biz_type not in file_groups:
                file_groups[biz_type] = []
            file_groups[biz_type].append({
                'path': file_path,
                'time': file_time
            })

        # 为当前日期创建目标子目录
        date_destination_dir = os.path.join(destination_dir, date_dir)
        os.makedirs(date_destination_dir, exist_ok=True)
        
        # 对每个业务类型的文件按时间排序并合并
        for biz_type, files in file_groups.items():
            # 按文件时间排序
            files.sort(key=lambda x: x['time'])

            # 准备输出大文件路径
            output_filename = f"{biz_type}_{date_dir}.txt"
            output_path = os.path.join(date_destination_dir, output_filename)

            print(f"正在合并业务类型 {biz_type} 的文件到 {output_filename}")

            # 按顺序读取小文件内容并写入大文件
            with open(output_path, 'w', encoding='utf-8') as outfile:
                for file_info in files:
                    try:
                        # 检测文件编码
                        encoding = detect_file_encoding(file_info['path'])
                        if not encoding:
                            encoding = 'gbk'  # 默认使用GBK编码

                        print(f"读取文件 {os.path.basename(file_info['path'])} 使用编码: {encoding}")

                        with open(file_info['path'], 'r', encoding=encoding, errors='replace') as infile:
                            # 读取小文件内容并写入大文件
                            content = infile.read()
                            outfile.write(content)
                            # 确保文件末尾有换行(如果原文件没有)
                            if not content.endswith('\n'):
                                outfile.write('\n')
                    except IOError as e:
                        print(f"无法读取文件 {file_info['path']}: {e}")
                    except UnicodeDecodeError as e:
                        print(f"解码文件 {file_info['path']} 失败: {e}")
                        # 尝试使用备用编码
                        try:
                            with open(file_info['path'], 'r', encoding='gbk', errors='replace') as infile:
                                content = infile.read()
                                outfile.write(content)
                                if not content.endswith('\n'):
                                    outfile.write('\n')
                            print(f"使用GBK编码成功读取文件 {os.path.basename(file_info['path'])}")
                        except Exception as ex:
                            print(f"使用备用编码读取文件 {file_info['path']} 仍失败: {ex}")

            print(f"已完成合并 {len(files)} 个小文件到 {output_filename}")

def read_config(config_path):
    """
    读取配置文件中的目录路径，若无配置文件则创建默认配置
    
    返回:
        tuple: (backup_directory, destination_dir)
    """
    config = configparser.ConfigParser()
    
    # 检查配置文件是否存在
    if os.path.exists(config_path):
        try:
            config.read(config_path, encoding='utf-8')
            if 'Paths' in config:
                backup_directory = config['Paths'].get('backup_directory', '')
                destination_dir = config['Paths'].get('destination_dir', '')
                
                # 验证路径是否有效
                if backup_directory and destination_dir:
                    return backup_directory, destination_dir
                else:
                    print("配置文件中的路径不完整，将使用默认值")
        except Exception as e:
            print(f"读取配置文件失败: {e}")
    
    # 创建默认配置
    config['Paths'] = {
        'backup_directory': r"D:\guanhua\zhx\zhx1\backup",
        'destination_dir': r"D:\guanhua\zhx\zhx1\merge"
    }
    
    # 确保配置文件所在目录存在
    config_dir = os.path.dirname(config_path)
    os.makedirs(config_dir, exist_ok=True)
    
    # 写入配置文件
    with open(config_path, 'w', encoding='utf-8') as f:
        config.write(f)
    print(f"已创建默认配置文件: {config_path}")
    
    return (config['Paths']['backup_directory'], 
            config['Paths']['destination_dir'])

if __name__ == '__main__':
    CONFIG_PATH = r"D:\guanhua\zhx\zhx1\pathCfg.ini"
    
    # 读取配置文件获取目录路径
    backup_directory, DESTINATION_DIR = read_config(CONFIG_PATH)
    
    print(f"备份目录: {backup_directory}")
    print(f"合并目录: {DESTINATION_DIR}")
    
    merge_backup_files(backup_directory, DESTINATION_DIR)
    print("所有文件合并完成")

# 主要修改内容：
# 新增了read_config函数，用于读取配置文件并返回目录路径
# 实现了配置文件不存在时创建默认配置的功能
# 使用configparser模块处理 INI 格式配置文件
# 增加了配置文件读取失败时的错误处理
# 在主程序中调用read_config函数获取目录路径
# 完善了注释，增加了配置文件相关说明
# 程序现在会优先从配置文件中读取备份目录和合并目录的路径，如果配置文件不存在或格式错误，会创建默认配置文件并使用默认路径。这样可以更灵活地管理目录配置，而不需要修改代码。