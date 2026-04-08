import re
from datetime import datetime, timedelta
import os

# 定义解析失败文件目录
FAILURE_DIR = os.path.join(os.path.dirname(__file__), '..', 'parsingfailure')
if not os.path.exists(FAILURE_DIR):
    os.makedirs(FAILURE_DIR)

# 定义支持的报文类型列表
SUPPORTED_MSG_TYPES = {'CPM', 'MVT', 'COR', 'UCM','LDM'}

def fill_missing_month_year(day_part, message_time):
    """根据报文时间填充缺失的月份和年份信息"""
    if not message_time:
        return day_part
    
    try:
        msg_date = datetime.strptime(message_time, '%Y/%m/%d %H:%M:%S')
        year = msg_date.year
        month = msg_date.month
        
        # 构建完整日期字符串，格式如 "07JUL25"
        month_abbr = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", 
                      "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"][month - 1]
        year_short = str(year)[2:]
        
        day_part = day_part.zfill(2)
        return f"{day_part}{month_abbr}{year_short}"
    except Exception as e:
        print(f"填充日期时出错: {str(e)}")
        return day_part

def remove_duplicate_ldm(lines):
    """移除报文中连续出现的多个LDM，只保留第一个"""
    result = []
    ldm_found = False
    
    for line in lines:
        stripped = line.strip()
        if stripped == "LDM":
            if not ldm_found:
                result.append(line)
                ldm_found = True
        else:
            result.append(line)
    
    return result

def parse_flight_info_primary(flight_line):
    """主解析函数，使用原始正则表达式"""
    flight_pattern = r'([A-Z]{2,3}\d+)/(\d+[A-Z]{3}\d+)\.([A-Z]\d+[A-Z]*)\.?.*'
    flight_match = re.search(flight_pattern, flight_line)
    
    if flight_match:
        return {
            'flight_number': flight_match.group(1),
            'flight_date': flight_match.group(2),
            'aircraft_number': flight_match.group(3)
        }
    return None

def parse_flight_info_alternative(flight_line):
    """备选解析函数，使用改进的正则表达式"""
    flight_pattern = r'([A-Z]{2,3}\d+)/(\d+[A-Z]{3}\d+)\.([A-Z]\d+[A-Z]*)(?:\.|$)'
    flight_match = re.search(flight_pattern, flight_line)
    
    if flight_match:
        return {
            'flight_number': flight_match.group(1),
            'flight_date': flight_match.group(2),
            'aircraft_number': flight_match.group(3)
        }
    return None

def parse_flight_info_dot_based(flight_line):
    """备选解析函数，处理第一个点和第二个点之间的机号"""
    pattern = r'^([A-Z]{2,3}\d+)/(\d+[A-Z]{3}\d+)\.([A-Z]\d+[A-Z]*)\.(.*)$'
    match = re.search(pattern, flight_line)
    
    if match:
        return {
            'flight_number': match.group(1),
            'flight_date': match.group(2),
            'aircraft_number': match.group(3)
        }
    return None

def parse_flight_info_string_based(flight_line):
    """备选解析函数，使用字符串处理而非正则表达式"""
    try:
        first_slash_index = flight_line.index('/')
        if first_slash_index == -1:
            return None
        
        flight_number = flight_line[:first_slash_index]
        remaining = flight_line[first_slash_index + 1:]
        
        first_dot_index = remaining.find('.')
        if first_dot_index == -1:
            return None
        
        flight_date = remaining[:first_dot_index]
        remaining_after_first_dot = remaining[first_dot_index + 1:]
        
        second_dot_index = remaining_after_first_dot.find('.')
        if second_dot_index == -1:
            return None
        
        aircraft_number = remaining_after_first_dot[:second_dot_index]
        
        return {
            'flight_number': flight_number,
            'flight_date': flight_date,
            'aircraft_number': aircraft_number
        }
    except ValueError:
        return None

def parse_flight_info_ldm_slash_based(flight_line):
    """解析LDM/NH8489/07JUL25/JA601F格式的航班信息（非正则方式）"""
    try:
        # 检查是否以LDM/开头
        if not flight_line.startswith("LDM/"):
            return None
            
        # 移除开头的LDM/
        content = flight_line[4:].strip()
        
        # 按/分割内容
        parts = content.split('/')
        
        # 至少需要包含航班号、日期、机号三部分
        if len(parts) < 3:
            return None
            
        # 提取关键信息
        flight_number = parts[0].strip()
        flight_date = parts[1].strip()
        aircraft_number = parts[2].strip()
        
        # 验证提取的信息格式是否合理
        if (len(flight_number) < 3 or 
            not any(c.isalpha() for c in flight_number) or 
            not any(c.isdigit() for c in flight_number)):
            return None
            
        if len(flight_date) != 7:  # 07JUL25格式长度为7
            return None
            
        if len(aircraft_number) < 4:  # 机号通常至少4位
            return None
            
        return {
            'flight_number': flight_number,
            'flight_date': flight_date,
            'aircraft_number': aircraft_number
        }
    except Exception as e:
        print(f"LDM斜杠格式解析出错: {str(e)}")
        return None

def parse_flight_message(message):
    """解析单个航班报文"""
    try:
        # 提取报文时间
        time_match = re.search(r'Message RCV (\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2})', message)
        message_time = time_match.group(1) if time_match else ""
        
        # 提取报文类型
        msg_type_match = re.search(r'Message Text:\s*\n\s*([A-Z]+)', message)
        message_type = msg_type_match.group(1) if msg_type_match else "未识别"
        
        # 移除连续的LDM行
        lines = message.split('\n')
        cleaned_lines = remove_duplicate_ldm(lines)
        cleaned_message = '\n'.join(cleaned_lines)
        lines = cleaned_message.split('\n')
        
        # 提取航班信息
        flight_number = "未识别"
        flight_date = "未识别"
        aircraft_number = "未识别"
        
        # 找到LDM所在行
        ldm_index = -1
        for i, line in enumerate(lines):
            stripped_line = line.strip()
            if stripped_line == "LDM" or stripped_line.startswith("LDM/"):
                ldm_index = i
                break
        
        if ldm_index != -1:
            # 处理两种情况：LDM单独一行 或 LDM/...在同一行
            current_line = lines[ldm_index].strip()
            
            # 情况1：LDM和信息在同一行（如LDM/NH8489/07JUL25/JA601F）
            if current_line.startswith("LDM/"):
                flight_info = parse_flight_info_ldm_slash_based(current_line)
                if flight_info:
                    flight_number = flight_info['flight_number']
                    flight_date = flight_info['flight_date']
                    aircraft_number = flight_info['aircraft_number']
            
            # 情况2：LDM单独一行，信息在后续行
            else:
                # 找到下一个非空行
                flight_line = None
                for line in lines[ldm_index+1:]:
                    if line.strip():
                        flight_line = line.strip()
                        break
                
                if flight_line:
                    # 尝试所有解析方法，按优先级排序
                    flight_info = None
                    
                    # 1. 主解析方法
                    flight_info = parse_flight_info_primary(flight_line)
                    
                    # 2. 备选解析方法
                    if not flight_info:
                        flight_info = parse_flight_info_alternative(flight_line)
                    
                    # 3. 点之间的机号解析方法
                    if not flight_info:
                        flight_info = parse_flight_info_dot_based(flight_line)
                    
                    # 4. 字符串处理方法
                    if not flight_info:
                        flight_info = parse_flight_info_string_based(flight_line)
                    
                    # 5. LDM斜杠格式解析（新增）
                    if not flight_info:
                        flight_info = parse_flight_info_ldm_slash_based(flight_line)
                    
                    if flight_info:
                        flight_number = flight_info['flight_number']
                        flight_date = flight_info['flight_date']
                        aircraft_number = flight_info['aircraft_number']
                    else:
                        # 备用模式
                        alt_pattern = r'([A-Z]{2,3}\d+)/(\d+)([A-Z]{3}\d+)?\.([A-Z]\d+[A-Z]*)(?:\.|$)'
                        alt_match = re.search(alt_pattern, flight_line)
                        
                        if alt_match:
                            flight_number = alt_match.group(1)
                            day_part = alt_match.group(2)
                            month_year_part = alt_match.group(3)
                            
                            if month_year_part:
                                flight_date = day_part + month_year_part
                            else:
                                flight_date = fill_missing_month_year(day_part, message_time)
                            
                            aircraft_number = alt_match.group(4)
        
        # 后备解析（未找到LDM时）
        if flight_number == "未识别":
            flight_pattern = r'([A-Z]{2,3}\d+)/(\d+[A-Z]{3}\d+)\.([A-Z]\d+[A-Z]*)\.[^.\n]*\.'
            flight_match = re.search(flight_pattern, message)
            
            if flight_match:
                flight_number = flight_match.group(1)
                flight_date = flight_match.group(2)
                aircraft_number = flight_match.group(3)
            else:
                alt_flight_pattern = r'([A-Z]{2,3}\d+)/(\d+)([A-Z]{3}\d+)?\s*\.\s*([A-Z]\d+[A-Z]*)\.[^.\n]*'
                alt_flight_match = re.search(alt_flight_pattern, message)
                
                if alt_flight_match:
                    flight_number = alt_flight_match.group(1)
                    day_part = alt_flight_match.group(2)
                    month_year_part = alt_flight_match.group(3)
                    
                    if month_year_part:
                        flight_date = day_part + month_year_part
                    else:
                        flight_date = fill_missing_month_year(day_part, message_time)
                    
                    aircraft_number = alt_flight_match.group(4)
        
        # 提取出发地和目的地
        from_match = re.search(r'From\s+STX\s+(\w+)', message)
        departure = from_match.group(1) if from_match else ""
        
        # 提取目的地和乘客数量
        to_match = re.search(r'-([A-Z]{3})\.(\d+)/(\d+)/(\d+)', message)
        destination = to_match.group(1) if to_match else ""
        adult_count = to_match.group(2) if to_match else ""
        child_count = to_match.group(3) if to_match else ""
        infant_count = to_match.group(4) if to_match else ""
        
        # 提取行李信息
        baggage_match = re.search(r'BAG\s*(\d+)\s*TRA\s*(\d+)/\d+/\d+/\d+/(\d+)', message)
        if not baggage_match:
            baggage_match = re.search(r'BAG\s*(\d+)\s*BAGP\s*(\d+)', message)
            checked_baggage = baggage_match.group(1) if baggage_match else ""
            carry_on_baggage = baggage_match.group(2) if baggage_match else ""
        else:
            checked_baggage = baggage_match.group(1) if baggage_match else ""
            carry_on_baggage = baggage_match.group(3) if baggage_match else ""
        
        # 转换成人数量为整数
        try:
            adult_count = int(adult_count) if adult_count else 0
        except ValueError:
            adult_count = 0
        
        # 计算fexd列的值
        fexd = ""
        if message_time:
            try:
                dt = datetime.strptime(message_time, '%Y/%m/%d %H:%M:%S')
                new_dt = dt + timedelta(hours=8)
                fexd = new_dt.strftime('%Y%m%d')
            except Exception as e:
                print(f"计算fexd时出错: {str(e)}")

        # 处理解析失败的报文
        if flight_number == "未识别" and aircraft_number == "未识别":
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
            msg_type_dir = os.path.join(FAILURE_DIR, message_type)
            if not os.path.exists(msg_type_dir):
                os.makedirs(msg_type_dir)
            file_path = os.path.join(msg_type_dir, f'{timestamp}.txt')
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(message)
            print(f"已将无法识别的{message_type}报文写入: {file_path}")

        # 处理不支持的报文类型
        if message_type not in SUPPORTED_MSG_TYPES:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
            unsupported_dir = os.path.join(FAILURE_DIR, 'unsupported')
            if not os.path.exists(unsupported_dir):
                os.makedirs(unsupported_dir)
            file_path = os.path.join(unsupported_dir, f'{timestamp}_{message_type}.txt')
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(message)
            print(f"已将不支持的{message_type}报文写入: {file_path}")

        return {
            "报文时间": message_time,
            "航班号": flight_number,
            "机号": aircraft_number,
            "执飞日期": flight_date,
            "出发地": departure,
            "目的地": destination,
            "成人数量": adult_count,
            "儿童数量": child_count,
            "婴儿数量": infant_count,
            "托运行李": checked_baggage,
            "自理行李": carry_on_baggage,
            "报文类型": message_type,
            "fexd": fexd
        }
    except Exception as e:
        print(f"解析报文时出错: {str(e)}")
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f_error')
        error_dir = os.path.join(FAILURE_DIR, 'error')
        if not os.path.exists(error_dir):
            os.makedirs(error_dir)
        file_path = os.path.join(error_dir, f'{timestamp}.txt')
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(message)
        print(f"已将异常报文写入: {file_path}")
        return None