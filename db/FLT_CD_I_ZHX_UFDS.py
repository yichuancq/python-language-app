import cx_Oracle
import random
from faker import Faker
from datetime import datetime, timedelta

# 数据库连接配置（需根据实际环境修改）
DB_CONFIG = {
    "user": "test",         # 数据库用户
    "password": "test", # 数据库密码
    "dsn": "test:1521/orcl",  # 数据库连接串（例如：host:port/service_name）
    "encoding": "UTF-8"         # 字符集编码
}
def generate_random_flight_data(base_data: dict, record_count: int) -> list:
    """生成模拟航班数据"""
    data_list = []
    
    for _ in range(record_count):
        # 基于基础数据生成随机数据（可自定义随机范围）
        record = {
            # "ID": f"FLT-{datetime.now().strftime('%Y%m%d%H%M%S')}-{random.randint(1000, 9999)}",150
            "ID": f"FLT-{datetime.now().strftime('%Y%m%d%H%M%S%f')[:-3]}-{random.randint(10000, 99999)}",
            "FFID": f"CZ-{random.randint(1000, 9999)}-{datetime.now().strftime('%Y%m%d%H%M%S')}-{random.choice(['A', 'B', 'C'])}",
            "FLT_DATE": datetime.now() - timedelta(days=random.randint(0, 30)),  # 近30天内的日期
            "DEP": random.choice(["CAN", "PEK", "SHA", "HGH", "CTU"]),         # 起飞机场代码
            "DEST": random.choice(["KMG", "SZX", "CKG", "WUH", "XIY"]),        # 目的地机场代码
            "ADT_COUNT": random.randint(50, 200),                               # 成人数量
            "CHD_COUNT": random.randint(0, 30),                                 # 儿童数量
            "INF_COUNT": random.randint(0, 10),                                 # 婴儿数量
            "SECURITY_COUNT": random.randint(50, 200),                          # 安检人数
            "BOARDING_COUNT": random.randint(50, 200),                          # 登机人数
            "TRANSIT_ADT_COUNT": random.randint(0, 50),                          # 过站成人数量
            "TRANSIT_CHD_COUNT": random.randint(0, 10),                          # 过站儿童数量
            "TRANSIT_INF_COUNT": random.randint(0, 5),                           # 过站婴儿数量
            "TOP_SEAT_GRADE_COUNT": random.randint(0, 20),                       # 头等舱人数
            "BUSNIESS_SEAT_GRADE_COUNT": random.randint(10, 50),                 # 商务舱人数（注意字段名是否正确，原表可能为BUSINESS）
            "ECONOMY_SEAT_GRADE_COUNT": random.randint(50, 200),                 # 经济舱人数
            "BAG_PIECE": random.randint(10, 200),                                # 行李件数
            "BAG_WEIGHT": random.randint(100, 500),                              # 行李重量
            "STATUS": random.choice(["计划", "起飞", "降落", "取消"]),            # 航班状态
            "STD": (datetime.now() + timedelta(hours=random.randint(8, 22))).strftime("%Y%m%d%H%M%S"),  # 起飞时间（当天8-22点）
            "STA": (datetime.now() + timedelta(hours=random.randint(10, 24))).strftime("%Y%m%d%H%M%S"),  # 到达时间（当天10点-次日0点）
            "SNDR": "AMDS",                                                      # 固定发送者
            "RCVR": None,                                                        # 接收者可为空
            "SEQN": str(random.randint(1, 100)),                                  # 序号
            "DDTM": (datetime(2021, 1, 1) + timedelta(days=random.randint(0, 365))).strftime("%Y%m%d%H%M%S"),  # 修复：正确格式化时间
            "TYPE": "UFDS",                                                       # 固定消息类型
            "STYP": "BOOK",                                                       # 固定子类型
            "CREATE_TIME": datetime.now() - timedelta(days=random.randint(0, 7)),  # 创建时间（近7天内）
            "UPDATE_TIME": datetime.now()                                         # 更新时间（当前时间）
        }
        data_list.append(record)
    return data_list

# def generate_random_flight_data(base_data: dict, record_count: int) -> list:
    """生成模拟航班数据"""
    fake = Faker()
    data_list = []
    
    for _ in range(record_count):
        # 基于基础数据生成随机数据（可自定义随机范围）
        record = {
            "ID": f"FLT-{datetime.now().strftime('%Y%m%d%H%M%S')}-{random.randint(1000, 9999)}",
            "FFID": f"CZ-{random.randint(1000, 9999)}-{datetime.now().strftime('%Y%m%d%H%M%S')}-{random.choice(['A', 'B', 'C'])}",
            "FLT_DATE": datetime.now() - timedelta(days=random.randint(0, 30)),  # 近30天内的日期
            "DEP": random.choice(["CAN", "PEK", "SHA", "HGH", "CTU"]),         # 起飞机场代码
            "DEST": random.choice(["KMG", "SZX", "CKG", "WUH", "XIY"]),        # 目的地机场代码
            "ADT_COUNT": random.randint(50, 200),                               # 成人数量
            "CHD_COUNT": random.randint(0, 30),                                 # 儿童数量
            "INF_COUNT": random.randint(0, 10),                                 # 婴儿数量
            "SECURITY_COUNT": random.randint(50, 200),                          # 安检人数
            "BOARDING_COUNT": random.randint(50, 200),                          # 登机人数
            "TRANSIT_ADT_COUNT": random.randint(0, 50),                          # 过站成人数量
            "TRANSIT_CHD_COUNT": random.randint(0, 10),                          # 过站儿童数量
            "TRANSIT_INF_COUNT": random.randint(0, 5),                           # 过站婴儿数量
            "TOP_SEAT_GRADE_COUNT": random.randint(0, 20),                       # 头等舱人数
            "BUSNIESS_SEAT_GRADE_COUNT": random.randint(10, 50),                 # 商务舱人数（注意字段名是否正确，原表可能为BUSINESS）
            "ECONOMY_SEAT_GRADE_COUNT": random.randint(50, 200),                 # 经济舱人数
            "BAG_PIECE": random.randint(10, 200),                                # 行李件数
            "BAG_WEIGHT": random.randint(100, 500),                              # 行李重量
            "STATUS": random.choice(["计划", "起飞", "降落", "取消"]),            # 航班状态
            "STD": (datetime.now() + timedelta(hours=random.randint(8, 22))).strftime("%Y%m%d%H%M%S"),  # 起飞时间（当天8-22点）
            "STA": (datetime.now() + timedelta(hours=random.randint(10, 24))).strftime("%Y%m%d%H%M%S"),  # 到达时间（当天10点-次日0点）
            "SNDR": "AMDS",                                                      # 固定发送者
            "RCVR": None,                                                        # 接收者可为空
            "SEQN": str(random.randint(1, 100)),                                  # 序号
            "DDTM": datetime(2021, 1, 1) + timedelta(days=random.randint(0, 365)).strftime("%Y%m%d%H%M%S"),  # 消息时间（2021年内）
            "TYPE": "UFDS",                                                       # 固定消息类型
            "STYP": "BOOK",                                                       # 固定子类型
            "CREATE_TIME": datetime.now() - timedelta(days=random.randint(0, 7)),  # 创建时间（近7天内）
            "UPDATE_TIME": datetime.now()                                         # 更新时间（当前时间）
        }
        data_list.append(record)
    return data_list

def batch_insert_flight_data(record_count: int):
    """批量插入数据到Oracle数据库"""
    connection = None
    try:
        # 建立数据库连接
        connection = cx_Oracle.connect(**DB_CONFIG)
        cursor = connection.cursor()
        
        # 生成模拟数据（可替换为实际数据生成逻辑）
        base_data = {
            # 可传入基础数据模板（如示例中的VALUES）
            "ID": "a746cdbb4d604dccb5348ca0c7aa3d61",
            "FFID": "CZ-9448-20250406191000-D"
        }
        data_list = generate_random_flight_data(base_data, record_count)
        
        # 定义插入语句（与表结构字段顺序一致）
        insert_sql = """
        INSERT INTO SHUJUGLB.FLT_CD_I_ZHX_UFDS (
            ID, FFID, FLT_DATE, DEP, DEST, ADT_COUNT, CHD_COUNT, INF_COUNT,
            SECURITY_COUNT, BOARDING_COUNT, TRANSIT_ADT_COUNT, TRANSIT_CHD_COUNT,
            TRANSIT_INF_COUNT, TOP_SEAT_GRADE_COUNT, BUSNIESS_SEAT_GRADE_COUNT,
            ECONOMY_SEAT_GRADE_COUNT, BAG_PIECE, BAG_WEIGHT, STATUS, STD, STA,
            SNDR, RCVR, SEQN, DDTM, "TYPE", STYP, CREATE_TIME, UPDATE_TIME
        ) VALUES (
            :ID, :FFID, :FLT_DATE, :DEP, :DEST, :ADT_COUNT, :CHD_COUNT, :INF_COUNT,
            :SECURITY_COUNT, :BOARDING_COUNT, :TRANSIT_ADT_COUNT, :TRANSIT_CHD_COUNT,
            :TRANSIT_INF_COUNT, :TOP_SEAT_GRADE_COUNT, :BUSNIESS_SEAT_GRADE_COUNT,
            :ECONOMY_SEAT_GRADE_COUNT, :BAG_PIECE, :BAG_WEIGHT, :STATUS, :STD, :STA,
            :SNDR, :RCVR, :SEQN, :DDTM, :TYPE, :STYP, :CREATE_TIME, :UPDATE_TIME
        )
        """
        
        # 准备批量插入的参数列表（注意Oracle的日期格式处理）
        batch_params = []
        for record in data_list:
            params = {
                "ID": record["ID"],
                "FFID": record["FFID"],
                "FLT_DATE": record["FLT_DATE"],  # datetime类型直接传入
                "DEP": record["DEP"],
                "DEST": record["DEST"],
                "ADT_COUNT": record["ADT_COUNT"],
                "CHD_COUNT": record["CHD_COUNT"],
                "INF_COUNT": record["INF_COUNT"],
                "SECURITY_COUNT": record["SECURITY_COUNT"],
                "BOARDING_COUNT": record["BOARDING_COUNT"],
                "TRANSIT_ADT_COUNT": record["TRANSIT_ADT_COUNT"],
                "TRANSIT_CHD_COUNT": record["TRANSIT_CHD_COUNT"],
                "TRANSIT_INF_COUNT": record["TRANSIT_INF_COUNT"],
                "TOP_SEAT_GRADE_COUNT": record["TOP_SEAT_GRADE_COUNT"],
                "BUSNIESS_SEAT_GRADE_COUNT": record["BUSNIESS_SEAT_GRADE_COUNT"],  # 注意字段名是否正确
                "ECONOMY_SEAT_GRADE_COUNT": record["ECONOMY_SEAT_GRADE_COUNT"],
                "BAG_PIECE": record["BAG_PIECE"],
                "BAG_WEIGHT": record["BAG_WEIGHT"],
                "STATUS": record["STATUS"],
                "STD": record["STD"],
                "STA": record["STA"],
                "SNDR": record["SNDR"],
                "RCVR": record["RCVR"],
                "SEQN": record["SEQN"],
                "DDTM": record["DDTM"],
                "TYPE": record["TYPE"],
                "STYP": record["STYP"],
                "CREATE_TIME": record["CREATE_TIME"],  # datetime类型直接传入
                "UPDATE_TIME": record["UPDATE_TIME"]   # datetime类型直接传入
            }
            batch_params.append(params)
        
        # 执行批量插入（使用executemany提升性能）
        cursor.executemany(insert_sql, batch_params)
        connection.commit()
        print(f"成功插入 {record_count} 条数据")
    
    except cx_Oracle.Error as error:
        connection.rollback()
        print(f"数据库操作失败: {error}")
    finally:
        if connection:
            cursor.close()
            connection.close()
            print("数据库连接已关闭")

if __name__ == "__main__":
    # 用户自定义插入数量
    user_count = int(input("请输入要插入的记录数: "))
    batch_insert_flight_data(user_count)