import re
import json
# import logging
import logging
# 配置日志
logging.basicConfig(filename='parse_aomip_log.log', encoding='utf-8', level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')
# 查找关键字
search_key='saveOrUpdateAllDataByDataSourceColor'
# vo key
search_vo_key='SnapshotDataVo' 
#aveOrUpdateAomip
search_aveOrUpdateAomip_key='=====saveOrUpdateAomip159'
#wrapperFltCdIAomipFromSnapshotDataVo
#
# search_key='saveOrUpdateFadToDbByAomip saveOrUpdate fad'
# search_key='saveOrUpdateFadToDbByAomip'

#saveOrUpdateFadToDbByAomip sava new fad：
# 航班标识
# FFID='MU-2717-20250423174000-A';
FFID="CZ-6331-20250423004500-A"


"""
如果adno 有值的用这个组合快速查找
search_key='saveOrUpdateFadToDbByAomip'
FFID="ZH-9995-20250423153500-D"
"""
#
def extract_valid_json(line):
    """
    从一行文本中提取所有有效的 JSON 字符串。
    :param line: 日志文件中的一行文本
    :return: 包含所有有效 JSON 字符串的列表
    """
    json_strings = []
    # 查找行中的所有 JSON 字符串
    matches = re.findall(r'{.*?}', line)
    for match in matches:
        try:
            # 尝试解析 JSON 字符串
            json.loads(match)
            json_strings.append(match)
        except json.JSONDecodeError:
            continue
    return json_strings

def find_saveOrUpdateAomip_in_log_file(file_path, strKey1, strKey2):
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            cnts=0
            for line_number, line in enumerate(file, start=1):
                if strKey1 in line and strKey2 in line:
                    cnts+=1
                    print(f"==============输出saveOrUpdateAomip方法日志=====")
                    print(f"================ {cnts} =======================")
                    print(f"包含指定key1: {strKey1}, key2: {strKey2} 如下信息！")
                    print(f"行号: {line_number}")
                    print(f"内容: {line.strip()}")
    except FileNotFoundError:
        print(f"错误: 文件 {file_path} 未找到。")
    except Exception as e:
        print(f"错误: 发生了未知错误: {e}")



# 文本行字符串查找 Vo
def find_vo_in_log_file(file_path, strKey1, strKey2):
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            cnts=0
            for line_number, line in enumerate(file, start=1):
                if strKey1 in line and strKey2 in line:
                    cnts+=1
                    print(f"================输出到快照表====================")
                    print(f"================ {cnts} =======================")
                    print(f"包含指定key1: {strKey1}, key2: {strKey2} 如下信息！")
                    print(f"行号: {line_number}")
                    print(f"内容: {line.strip()}")
    except FileNotFoundError:
        print(f"错误: 文件 {file_path} 未找到。")
    except Exception as e:
        print(f"错误: 发生了未知错误: {e}")

#
        
# 文本行字符串查找
def find_in_log_file(file_path, strKey1, strKey2):
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            cnts=0
            for line_number, line in enumerate(file, start=1):
                if strKey1 in line and strKey2 in line:
                    cnts+=1
                    print(f"================  {cnts} =======================")
                    print(f"包含指定key1: {strKey1}, key2: {strKey2} 如下信息！")
                    print(f"行号: {line_number}")
                    print(f"内容: {line.strip()}")
    except FileNotFoundError:
        print(f"错误: 文件 {file_path} 未找到。")
    except Exception as e:
        print(f"错误: 发生了未知错误: {e}")

#
def parse_log_file(file_path):
    """
    解析日志文件，找出同时包含 "adno": "268" 和 "id": "9999" 的 JSON 字符串，
    若 JSON 中包含 flid 键则输出其值，并输出所在行号。
    :param file_path: 日志文件的路径
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            for line_number, line in enumerate(file, start=1):
                # 提取当前行中的所有有效 JSON 字符串
                json_strings = extract_valid_json(line)
                for json_string in json_strings:
                    try:
                        data = json.loads(json_string)
                        # 检查是否同时包含 "adno": "268" 和 "id": "9999"
                        if 'ffid' in data and data['ffid'] == FFID:
                            print(f"行号: {line_number}")
                            print(json_string)
                            if 'flid' in data :
                                print(f"flid 值: {data['flid']} ")
                            if 'adno' in data :
                                print(f"adno 值: {data['adno']} ")
                    except json.JSONDecodeError:
                        continue
    except FileNotFoundError:
        print(f"错误: 文件 {file_path} 未找到。")
    except Exception as e:
        print(f"发生未知错误: {e}")



# def parse_log_file(file_path):
#     """
#     解析日志文件，找出同时包含 "adno": "268" 和 "id": "9999" 的 JSON 字符串，并输出其所在行号。
#     :param file_path: 日志文件的路径
#     """
#     try:
#         with open(file_path, 'r', encoding='utf-8') as file:
#             for line_number, line in enumerate(file, start=1):
#                 # 提取当前行中的所有有效 JSON 字符串
#                 json_strings = extract_valid_json(line)
#                 for json_string in json_strings:
#                     try:
#                         data = json.loads(json_string)
#                         # 检查是否同时包含 "adno": "268" 和 "id": "9999"
#                         #if  'ffid' in data and data['ffid'] == "ET-607-20250413003000-D":
#                         if 'adno' in data and data['adno'] == "368" and 'ffid' in data and data['ffid'] == "ET-607-20250413003000-D":
#                             print(f"行号: {line_number}")
#                             print(json_string)
                
#                     except json.JSONDecodeError:
#                         continue
#     except FileNotFoundError:
#         print(f"错误: 文件 {file_path} 未找到。")
#     except Exception as e:
#         print(f"发生未知错误: {e}")

if __name__ == "__main__":
    # 日志文件路径
    file_path = 'parse_log\\info-log.2025-04-24.log'
    # file_path = 'parse_log\\info-log.2025-04-24.log'
    #  file_path = 'test.log'
    #parse_log_file(file_path)
    # find_vo_in_log_file
    find_saveOrUpdateAomip_in_log_file(file_path,search_aveOrUpdateAomip_key,FFID); # 查询VO 如果快照表无数据，走下一步
    #find_in_log_file(file_path,search_key,FFID); #查询save 到db的值
    