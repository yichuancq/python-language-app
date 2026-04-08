import cx_Oracle
import logging

# 配置日志记录
logging.basicConfig(filename='table_comparison.log', level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')
# 表名
prod_table = 'FLT_CD_I_SITA_ROUT'
test_table = 'FLT_CD_I_SITA_ROUT_0412'
# 指定的 ID
specified_id = 'ZH-8694-20250401-B1973WUH'  # 可根据实际情况修改

# specified_id = 'CZ-6161-20250401-B327H'  # 可根据实际情况修改
# # 表名
# prod_table = 'FLT_CD_I_SITA_OLD'
# test_table = 'FLT_CD_I_SITA_0412'

# 忽略字段列表
ignore_fields = ['CREATE_TIME','UPDATE_TIME']

def get_columns(connection, table_name):
    """获取表的列名"""
    cursor = connection.cursor()
    cursor.execute(f"SELECT column_name FROM all_tab_columns WHERE table_name = '{table_name.upper()}'")
    columns = [row[0] for row in cursor.fetchall()]
    return columns

# 比较表数据
def compare_tables():
    try:
        # 连接到正式库和测试库
        prod_conn = cx_Oracle.connect(**prod_db_config)
        test_conn = cx_Oracle.connect(**test_db_config)

        # 获取表的列名
        prod_columns = get_columns(prod_conn, prod_table)
        test_columns = get_columns(test_conn, test_table)

        # 过滤掉忽略字段
        columns_to_compare = [col for col in prod_columns if col not in ignore_fields and col in test_columns]

        # 统计正式库不为空的有效字段数量和差异字段数量
        valid_fields_count = 0
        diff_fields_count = 0

        # 获取正式库表的指定 ID 记录
        prod_cursor = prod_conn.cursor()
        prod_query = f"SELECT {','.join(columns_to_compare)} FROM {prod_table} WHERE ID = :id"
        prod_cursor.execute(prod_query, id=specified_id)
        prod_rows = prod_cursor.fetchall()

        # 获取测试库表的指定 ID 记录
        test_cursor = test_conn.cursor()
        test_query = f"SELECT {','.join(columns_to_compare)} FROM {test_table} WHERE ID = :id"
        test_cursor.execute(test_query, id=specified_id)
        test_rows = test_cursor.fetchall()

        # 比较记录
        for prod_row, test_row in zip(prod_rows, test_rows):
            for col_index, col_name in enumerate(columns_to_compare):
                prod_value = prod_row[col_index]
                test_value = test_row[col_index]
                # 仅处理正式库字段不为空的情况
                if prod_value is not None and prod_value != '':
                    valid_fields_count += 1
                    print(f"  字段 {col_name}: 正式库值={prod_value}, 测试库值={test_value}")
                    logging.info(f"  字段 {col_name}: 正式库值={prod_value}, 测试库值={test_value}")
                    if prod_value != test_value:
                        logging.info(f"记录中，列 {col_name} 不匹配: 正式库值={prod_value}, 测试库值={test_value}")
                        diff_fields_count += 1

        # 统计差异率
        if valid_fields_count > 0:
            diff_rate = diff_fields_count / valid_fields_count
            print(f"正式库有效字段数: {valid_fields_count}, 差异字段数: {diff_fields_count}, 差异率: {diff_rate * 100:.2f}%")
            logging.info(f"正式库有效字段数: {valid_fields_count}, 差异字段数: {diff_fields_count}, 差异率: {diff_rate * 100:.2f}%")
        else:
            logging.info("未找到正式库的有效字段进行比较。")
         # 关闭连接
        prod_cursor.close()
        test_cursor.close()
        prod_conn.close()
        test_conn.close()

    except cx_Oracle.Error as e:
        logging.error(f"数据库错误: {e}")
    except Exception as e:
        logging.error(f"发生未知错误: {e}")

def create_dsn(host, port, sid):
    """
    创建 DSN 字符串
    :param host: 数据库主机名
    :param port: 数据库端口号
    :param sid: 数据库 SID
    :return: DSN 字符串
    """
    try:
        return cx_Oracle.makedsn(host, port, sid=sid)
    except Exception as e:
        logging.error(f"创建 DSN 时出错: {e}")
        return None


# 数据库连接信息
prod_host = 'test'
prod_port = 1521
prod_sid = 'orcl'
prod_user = 'test'
prod_password = 'test'

test_host = 'test'
test_port = 1521
test_sid = 'orcl'
test_user = 'test'
test_password = 'test'

prod_dsn = create_dsn(prod_host, prod_port, prod_sid)
test_dsn = create_dsn(test_host, test_port, test_sid)

if not prod_dsn or not test_dsn:
    logging.error("无法创建有效的 DSN，程序终止。")
    exit(1)

prod_db_config = {
    'user': prod_user,
    'password': prod_password,
    'dsn': prod_dsn
}

test_db_config = {
    'user': test_user,
    'password': test_password,
    'dsn': test_dsn
}

if __name__ == "__main__":
    compare_tables()
    