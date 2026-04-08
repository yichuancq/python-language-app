import cx_Oracle
import logging
import pandas as pd

# 手动配置日志以支持 UTF-8 编码
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler = logging.FileHandler('table_comparison.log', encoding='utf-8')
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

#fexd
fedx='20250512';

def get_table_columns(connection, table_name):
    """
    获取表的列名
    """
    try:
        cursor = connection.cursor()
        cursor.execute(f"SELECT column_name FROM all_tab_columns WHERE table_name = upper('{table_name}')")
        columns = [row[0] for row in cursor.fetchall()]
        cursor.close()
        return columns
    except cx_Oracle.Error as error:
        logger.error(f"获取表 {table_name} 列名时出错: {error}")
        return []


def compare_tables(conn1, conn2, table1_name, table2_name, ignore_columns=[], id_column='ID'):
    """
    比较两个表的字段值
    """
    columns1 = get_table_columns(conn1, table1_name)
    columns2 = get_table_columns(conn2, table2_name)

    if not columns1 or not columns2:
        logger.error(f"无法获取表 {table1_name} 或 {table2_name} 的列名，跳过比较")
        return
    # 找出共同的列并排除忽略的列
    common_columns = [col for col in set(columns1).intersection(set(columns2)) if col not in ignore_columns]
    if id_column not in common_columns:
        logger.error(f"ID 列 {id_column} 不在共同列中，跳过比较")
        return
    if not common_columns:
        logger.warning(f"表 {table1_name} 和 {table2_name} 没有共同的可比较列，跳过比较")
        return
    try:
        cursor1 = conn1.cursor()
        cursor2 = conn2.cursor()

        # 以 ID 为键构建字典存储 table1 的每行数据
        data1 = {}
        select_query1 = f"SELECT {','.join(common_columns)} FROM {table1_name} a where 1=1 and a.fexd='"+fedx+"' "
        cursor1.execute(select_query1)
        for row in cursor1.fetchall():
            row_dict = dict(zip(common_columns, row))
            data1[row_dict[id_column]] = row_dict

        # 以 ID 为键构建字典存储 table2 的每行数据
        data2 = {}
        select_query2 = f"SELECT {','.join(common_columns)} FROM {table2_name}  a where 1=1 and a.fexd='"+fedx+"' "
        cursor2.execute(select_query2)
        for row in cursor2.fetchall():
            row_dict = dict(zip(common_columns, row))
            data2[row_dict[id_column]] = row_dict

        all_ids = set(data1.keys()).union(set(data2.keys()))
        diff_records = []

        for id_value in all_ids:
            row1 = data1.get(id_value)
            row2 = data2.get(id_value)

            if row1 is None:
                logger.info(f"ID 为 {id_value} 的记录在 {table1_name} 中不存在，{table2_name} 中的记录为 {row2}")
            elif row2 is None:
                logger.info(f"ID 为 {id_value} 的记录在 {table2_name} 中不存在，{table1_name} 中的记录为 {row1}")
            else:
                for col in common_columns:
                    if col != id_column and row1[col] != row2[col]:
                        logger.info(f"ID 为 {id_value} 的记录，字段 {col} 的值不同: {table1_name} 为 {row1[col]}，{table2_name} 为 {row2[col]}")
                        diff_records.append([id_value, col, row1[col], row2[col], ''])

        # 将差异记录写入 Excel 文件
        if diff_records:
            df = pd.DataFrame(diff_records, columns=['ID', '差异字段', '正式库值', '测试库值', '备注'])
            df.to_excel('table_comparison_diff.xlsx', index=False)

        cursor1.close()
        cursor2.close()
    except cx_Oracle.Error as error:
        logger.error(f"比较表 {table1_name} 和 {table2_name} 字段值时出错: {error}")


if __name__ == "__main__":
    # 配置数据库连接信息
    dsn1 = cx_Oracle.makedsn('test', 1521, service_name='ORCL')
    dsn2 = cx_Oracle.makedsn('test', 1521, service_name='ORCL')
    try:
        # 建立数据库连接
        conn1 = cx_Oracle.connect(user='test', password='test', dsn=dsn1)
        conn2 = cx_Oracle.connect(user='test', password='test', dsn=dsn2)

        table1_name = 'FLT_CD_I_SITA_ROUT'
        table2_name = 'FLT_CD_I_SITA_ROUT_BAK'
        # 忽略字段名称
        ignore_columns = ['CREATE_TIME', 'UPDATE_TIME', 'PARENT_ID']

        id_column = 'ID'

        compare_tables(conn1, conn2, table1_name, table2_name, ignore_columns, id_column)

        # 关闭数据库连接
        conn1.close()
        conn2.close()

    except cx_Oracle.Error as error:
        logger.error(f"数据库连接错误: {error}")