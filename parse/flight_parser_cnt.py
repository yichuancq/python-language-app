# import logging
import logging

# 配置日志
logging.basicConfig(filename='flight_info.log', encoding='utf-8', level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')
# 文件路径
file_path = 'parse\\sita_message.txt'
# 用于存储航班号和飞机号组合的出现次数
flight_aircraft_count = {}
# 用于存储出现次数为 2 次的组合
count_two_combinations = []

try:
    with open(file_path, 'r', encoding='utf-8') as file:
        text = file.read()
    # 以分割线分割文本
    blocks = text.split('-------------------------------------------------------------------------------')

    for block in blocks:
        lines = block.splitlines()
        for i, line in enumerate(lines):
            if line.strip() in ["LDM", "CPM"]:
                try:
                    next_line = lines[i + 1]
                    flight_number = next_line.split('/')[0]
                    # 提取航空公司代码和数字部分
                    airline_code = ''.join(filter(str.isalpha, flight_number))
                    flight_digits = ''.join(filter(str.isdigit, flight_number))
                    # 如果数字部分是3位，在前面加0
                    if len(flight_digits) == 3:
                        flight_digits = f"0{flight_digits}"
                    flight_number = airline_code + flight_digits

                    aircraft_number = next_line.split('.')[1]
                    # print(f"航班号: {flight_number}")
                    # print(f"机号: {aircraft_number}")
                    # # 写入日志
                    #logging.info(f"航班号: {flight_number}, 机号: {aircraft_number}")

                    # 组合航班号和飞机号
                    flight_aircraft_key = f"{flight_number}-{aircraft_number}"

                    # 统计航班号和飞机号组合出现次数
                    if flight_aircraft_key in flight_aircraft_count:
                        flight_aircraft_count[flight_aircraft_key] += 1
                    else:
                        flight_aircraft_count[flight_aircraft_key] = 1

                    # 检查是否出现 2 次
                    if flight_aircraft_count[flight_aircraft_key] == 2:
                        count_two_combinations.append(flight_aircraft_key)
                    elif flight_aircraft_count[flight_aircraft_key] > 2:
                        if flight_aircraft_key in count_two_combinations:
                            count_two_combinations.remove(flight_aircraft_key)

                except IndexError:
                    print(f"错误：在块 {blocks.index(block)} 中未找到 {line.strip()} 下一行的有效报文内容。")
                    logging.error(f"错误：在块 {blocks.index(block)} 中未找到 {line.strip()} 下一行的有效报文内容。")
                except Exception as e:
                    print(f"错误：在块 {blocks.index(block)} 中解析 {line.strip()} 报文时发生未知错误：{e}")
                    logging.error(f"错误：在块 {blocks.index(block)} 中解析 {line.strip()} 报文时发生未知错误：{e}")
                break

    # 输出统计结果（除出现 2 次的组合）
    print("\n航班号和飞机号组合统计结果（除出现 2 次的组合）：")
    for flight_aircraft_key, count in flight_aircraft_count.items():
        if count != 2:
            flight_num, aircraft_num = flight_aircraft_key.split('-')
           # print(f"航班号 {flight_num} - 机号 {aircraft_num} 出现次数: {count}")
            logging.info(f"航班号 {flight_num} - 机号 {aircraft_num} 出现次数: {count}")

    # 输出出现 2 次的组合
    if count_two_combinations:
        print("\n航班号和飞机号组合统计结果（出现 2 次的组合）：")
        for flight_aircraft_key in count_two_combinations:
            flight_num, aircraft_num = flight_aircraft_key.split('-')
            print(f"航班号 {flight_num} - 机号 {aircraft_num} 出现次数: 2")
            logging.info(f"航班号 {flight_num} - 机号 {aircraft_num} 出现次数: 2")

except FileNotFoundError:
    print("错误：未找到sita_message.txt文件，请检查文件路径和文件名是否正确。")
    logging.error("未找到sita_message.txt文件，请检查文件路径和文件名是否正确。")
except Exception as e:
    print(f"发生未知错误：{e}")
    logging.error(f"发生未知错误：{e}")
    
# # 配置日志
# logging.basicConfig(filename='flight_info.log', encoding='utf-8', level=logging.INFO,
#                     format='%(asctime)s - %(levelname)s - %(message)s')
# # 文件路径
# file_path = 'parse\\sita_message.txt'
# # 用于存储航班号和飞机号组合的出现次数
# flight_aircraft_count = {}

# try:
#     with open(file_path, 'r', encoding='utf-8') as file:
#         text = file.read()
#     # 以分割线分割文本
#     blocks = text.split('-------------------------------------------------------------------------------')

#     for block in blocks:
#         lines = block.splitlines()
#         for i, line in enumerate(lines):
#             if line.strip() in ["LDM", "CPM"]:
#                 try:
#                     next_line = lines[i + 1]
#                     flight_number = next_line.split('/')[0]
#                     # 提取航空公司代码和数字部分
#                     airline_code = ''.join(filter(str.isalpha, flight_number))
#                     flight_digits = ''.join(filter(str.isdigit, flight_number))
#                     # 如果数字部分是3位，在前面加0
#                     if len(flight_digits) == 3:
#                         flight_digits = f"0{flight_digits}"
#                     flight_number = airline_code + flight_digits

#                     aircraft_number = next_line.split('.')[1]
#                     # print(f"航班号: {flight_number}")
#                     # print(f"机号: {aircraft_number}")
#                     # 写入日志
#                     #logging.info(f"航班号: {flight_number}, 机号: {aircraft_number}")
#                     # 组合航班号和飞机号
#                     flight_aircraft_key = f"{flight_number}-{aircraft_number}"
#                     # 统计航班号和飞机号组合出现次数
#                     if flight_aircraft_key in flight_aircraft_count:
#                         flight_aircraft_count[flight_aircraft_key] += 1
#                     else:
#                         flight_aircraft_count[flight_aircraft_key] = 1
#                 except IndexError:
#                     print(f"错误：在块 {blocks.index(block)} 中未找到 {line.strip()} 下一行的有效报文内容。")
#                     logging.error(f"错误：在块 {blocks.index(block)} 中未找到 {line.strip()} 下一行的有效报文内容。")
#                 except Exception as e:
#                     print(f"错误：在块 {blocks.index(block)} 中解析 {line.strip()} 报文时发生未知错误：{e}")
#                     logging.error(f"错误：在块 {blocks.index(block)} 中解析 {line.strip()} 报文时发生未知错误：{e}")
#                 break

#     # 输出统计结果
#     print("\n航班号和飞机号组合统计结果：")
#     for flight_aircraft_key, count in flight_aircraft_count.items():
#         flight_num, aircraft_num = flight_aircraft_key.split('-')
#         print(f"航班号 {flight_num} - 机号 {aircraft_num} 出现次数: {count}")

#     # 记录统计结果到日志
#     logging.info("\n航班号和飞机号组合统计结果：")
#     for flight_aircraft_key, count in flight_aircraft_count.items():
#         flight_num, aircraft_num = flight_aircraft_key.split('-')
#         logging.info(f"航班号 {flight_num} - 机号 {aircraft_num} 出现次数: {count}")

# except FileNotFoundError:
#     print("错误：未找到sita_message.txt文件，请检查文件路径和文件名是否正确。")
#     logging.error("未找到sita_message.txt文件，请检查文件路径和文件名是否正确。")
# except Exception as e:
#     print(f"发生未知错误：{e}")
#     logging.error(f"发生未知错误：{e}")