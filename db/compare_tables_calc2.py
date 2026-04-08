import cx_Oracle
import logging
from openpyxl import Workbook

# 配置日志
logging.basicConfig(
    filename='comparison.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# 数据库连接信息
username = 'test'
password = 'test'
# 使用服务名示例
dsn = cx_Oracle.makedsn(host='test', port=1521, service_name='orcl')
# 表名
table1 = 'FLT_CD_I_SITA_OLD'
table2 = 'FLT_CD_I_SITA_0412'
# 关联字段
join_key = 'ID'
# 忽略字段集合
ignore_columns = {'CREATE_TIME', 'UPDATE_TIME'}  # 替换为实际要忽略的字段

try:
    logging.info("开始连接数据库...")
    # 连接数据库
    connection = cx_Oracle.connect(username, password, dsn)
    cursor = connection.cursor()
    logging.info("数据库连接成功。")

    try:
        # 获取两个表的列名
        logging.info("开始获取表的列名...")
        cursor.execute(f"SELECT column_name FROM all_tab_columns WHERE table_name = '{table1}'")
        columns1 = [row[0] for row in cursor.fetchall()]
        cursor.execute(f"SELECT column_name FROM all_tab_columns WHERE table_name = '{table2}'")
        columns2 = [row[0] for row in cursor.fetchall()]
        logging.info("表的列名获取成功。")

        # 找出两个表相同的列名，排除忽略字段
        common_columns = [col for col in columns1 if col in columns2 and col != join_key and col not in ignore_columns]
        logging.info(f"找到 {len(common_columns)} 个相同的列名（排除忽略字段）。")

        # 构建 SQL 查询语句
        select_columns = ', '.join([f"t1.{col} AS {col}_1, t2.{col} AS {col}_2" for col in common_columns])
        # 构建 WHERE 子句，排除 table1 为空的字段
        where_clauses = []
        for col in common_columns:
            where_clauses.append(f"(t1.{col} IS NOT NULL AND t1.{col} != t2.{col})")
        where_clause_str = ' OR '.join(where_clauses)

        sql = f"""
        SELECT t1.{join_key}, {select_columns}
        FROM {table1} t1
        FULL OUTER JOIN {table2} t2 ON t1.{join_key} = t2.{join_key}
        WHERE {where_clause_str}
        """
        logging.info("SQL 查询语句构建成功。")

        # 执行查询
        logging.info("开始执行 SQL 查询...")
        cursor.execute(sql)
        results = cursor.fetchall()
        logging.info(f"查询完成，共获取到 {len(results)} 条记录。")

        # 统计相同和不同的条目
        total_count = len(results)
        diff_count = 0
        diff_field_count = {col: 0 for col in common_columns}  # 初始化差异字段计数字典

        for row in results:
            row_data = [str(value) if value is not None else 'None' for value in row]
            for i in range(1, len(row_data), 2):  # 跳过 ID 列
                if row_data[i] != row_data[i + 1]:
                    diff_count += 1
                    id_value = row_data[0]
                    field_name = common_columns[(i - 1) // 2]
                    original_value = row_data[i]
                    compare_value = row_data[i + 1]
                    logging.info(f"差异字段 ID: {id_value}, 字段名: {field_name}, 原始值: {original_value}, 对比值: {compare_value}")
                    diff_field_count[field_name] += 1  # 对应字段差异数量加 1

        same_count = total_count - diff_count
        if total_count > 0:
            diff_rate = diff_count / total_count
        else:
            diff_rate = 0

        logging.info(f"相同条目数量: {same_count}, 不同条目数量: {diff_count}, 差异率: {diff_rate:.2%}")

        # 对差异字段按差异数量排序
        sorted_diff_fields = sorted(diff_field_count.items(), key=lambda item: item[1], reverse=True)

        # 将排序后的差异字段信息写入日志
        logging.info("差异字段按差异数量排序结果：")
        for field, count in sorted_diff_fields:
            logging.info(f"字段名: {field}, 差异数量: {count}")

        # 创建 Excel 工作簿和工作表
        wb = Workbook()
        ws = wb.active
        # 写入表头
        header = [join_key] + [f"{col}_1" for col in common_columns] + [f"{col}_2" for col in common_columns]
        ws.append(header)
        # 写入数据
        for row in results:
            row_data = [str(value) if value is not None else 'None' for value in row]
            ws.append(row_data)

        # 保存 Excel 文件
        wb.save('differences.xlsx')
        logging.info("结果已成功存入 differences.xlsx 文件。")
    except cx_Oracle.Error as e:
        error, = e.args
        logging.error(f"执行 SQL 操作时发生错误: {error.message}")
    except Exception as e:
        logging.error(f"发生未知错误: {e}")
except cx_Oracle.Error as e:
    error, = e.args
    logging.error(f"数据库连接错误: {error.message}")
finally:
    try:
        if cursor:
            cursor.close()
            logging.info("游标已关闭。")
        if connection:
            connection.close()
            logging.info("数据库连接已关闭。")
    except Exception as e:
        logging.error(f"关闭连接时发生错误: {e}")

    