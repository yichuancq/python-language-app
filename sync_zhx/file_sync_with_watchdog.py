# -*- coding: utf-8 -*-
"""
文件监听与同步程序
监听目标文件夹，当为空时从源目录同步文件
结合watchdog实现实时监听，确保文件按顺序同步且不重复
"""

import os
import re
import shutil
import threading
import time
from datetime import datetime, timedelta
import cx_Oracle
from typing import Optional
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('file_sync.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)


class OracleConnectionPool:
    """Oracle数据库连接池管理"""

    def __init__(self, user: str, password: str, dsn: str, min_connections: int = 1, max_connections: int = 5):
        self.pool = cx_Oracle.SessionPool(
            user=user,
            password=password,
            dsn=dsn,
            min=min_connections,
            max=max_connections,
            increment=1,
            threaded=True,
            encoding="UTF-8"
        )

    def get_connection(self):
        """从连接池获取连接"""
        return self.pool.acquire()

    def release_connection(self, conn):
        """释放连接回连接池"""
        self.pool.release(conn)

    def close(self):
        """关闭连接池"""
        self.pool.close()


class FileSyncHandler(FileSystemEventHandler):
    """文件系统事件处理器，用于监听目标文件夹变化"""
    
    def __init__(self, copier):
        self.copier = copier
        self.lock = threading.Lock()
        # 初始检查一次
        self.check_and_sync()
    
    def on_any_event(self, event):
        """当有任何文件系统事件时触发"""
        # 过滤掉临时文件事件
        if event.is_directory or os.path.basename(event.src_path) == self.copier.dst_filename:
            with self.lock:
                self.check_and_sync()
    
    def check_and_sync(self):
        """检查目标文件夹是否为空并同步文件"""
        try:
            # 检查目标文件夹是否存在
            if not os.path.exists(self.copier.dst_dir):
                os.makedirs(self.copier.dst_dir)
                logging.info(f"创建目标文件夹: {self.copier.dst_dir}")
            
            # 检查目标文件是否存在
            if not os.path.exists(self.copier.dst_file):
                logging.info("目标文件不存在，准备同步新文件...")
                # 尝试拷贝下一个文件
                success = self.copier.copy_next_file()
                if not success:
                    logging.info("没有可同步的新文件")
            else:
                logging.info(f"目标文件存在: {self.copier.dst_file}，等待删除后再同步")
                
        except Exception as e:
            logging.error(f"检查和同步文件时出错: {str(e)}")


class DsFileCopier:
    def __init__(self, src_base_dir: str, dst_dir: str, dst_filename: str,
                 db_pool: OracleConnectionPool):
        """
        初始化文件拷贝器
        
        :param src_base_dir: 源文件基础目录
        :param dst_dir: 目标目录
        :param dst_filename: 目标文件名（如newCopy.txt）
        :param db_pool: Oracle连接池实例
        """
        self.src_base_dir = os.path.normpath(src_base_dir)
        self.dst_dir = os.path.normpath(dst_dir)
        self.dst_filename = dst_filename
        self.dst_file = os.path.join(self.dst_dir, self.dst_filename)
        self.lock = threading.Lock()
        self.copied_files = set()
        self.days_threshold = 30  # 处理5天内的目录
        # self.days_threshold = 5  # 处理5天内的目录
        self.log_retention_days = 10  # 日志保留天数
        self.db_pool = db_pool

        os.makedirs(self.dst_dir, exist_ok=True)
        self.load_copied_records()

    def execute_sql(self, sql: str, params: Optional[dict] = None, fetch: bool = False):
        """执行SQL语句"""
        conn = None
        cursor = None
        try:
            conn = self.db_pool.get_connection()
            cursor = conn.cursor()

            if params:
                cursor.execute(sql, params)
            else:
                cursor.execute(sql)

            if fetch:
                columns = [col[0] for col in cursor.description]
                return [dict(zip(columns, row)) for row in cursor]
            else:
                conn.commit()
                return cursor.rowcount

        except Exception as e:
            if conn:
                conn.rollback()
            raise e
        finally:
            if cursor:
                cursor.close()
            if conn:
                self.db_pool.release_connection(conn)

    def load_copied_records(self):
        """从数据库加载已拷贝记录"""
        threshold = datetime.now() - timedelta(days=self.log_retention_days)

        try:
            # 清理过期记录
            delete_sql = """
            DELETE FROM DS_FILE_COPY_LOGS 
            WHERE COPY_TIME < :threshold
            """
            self.execute_sql(delete_sql, {'threshold': threshold})

            # 加载有效记录
            select_sql = """
            SELECT SOURCE_FILE_PATH FROM DS_FILE_COPY_LOGS
            WHERE COPY_TIME >= :threshold
            AND STATUS = '1'
            """
            records = self.execute_sql(select_sql, {'threshold': threshold}, fetch=True)

            self.copied_files.clear()
            if records:
                self.copied_files = {record['SOURCE_FILE_PATH'] for record in records}

            logging.info(f"已加载 {len(self.copied_files)} 条文件拷贝记录")

        except Exception as e:
            logging.error(f"加载已拷贝记录失败: {e}")

    def save_copied_record(self, source_file_path: str, status: str = '1', error_message: Optional[str] = None):
        """保存记录到数据库"""
        try:
            insert_sql = """
            INSERT INTO DS_FILE_COPY_LOGS (
                ID, SOURCE_DIR, SOURCE_FILE_PATH, 
                DEST_FILE_PATH, COPY_TIME, STATUS, ERROR_MESSAGE
            ) VALUES (
                'FCL'||LPAD(SEQ_FILE_COPY_LOGS.NEXTVAL, 10, '0'),
                :source_dir, :source_file_path, 
                :dest_file_path, CURRENT_TIMESTAMP, :status, :error_message
            )
            """

            params = {
                'source_dir': os.path.dirname(source_file_path),
                'source_file_path': source_file_path,
                'dest_file_path': self.dst_file,
                'status': status,
                'error_message': error_message[:4000] if error_message else None
            }

            self.execute_sql(insert_sql, params)

            if status == '1':
                self.copied_files.add(source_file_path)

        except Exception as e:
            logging.error(f"保存拷贝记录失败: {e}")

    def get_sorted_files(self) -> list:
        """获取待拷贝文件列表（按时间排序）"""
        all_files = []
        date_threshold = datetime.now() - timedelta(days=self.days_threshold)

        # 1. 按目录日期排序（从早到晚）
        date_dirs = []
        for dir_name in os.listdir(self.src_base_dir):
            dir_path = os.path.join(self.src_base_dir, dir_name)
            if os.path.isdir(dir_path) and len(dir_name) == 8 and dir_name.isdigit():
                try:
                    dir_date = datetime.strptime(dir_name, "%Y%m%d")
                    if dir_date >= date_threshold:
                        date_dirs.append((dir_date, dir_path))
                except ValueError:
                    continue

        date_dirs.sort(key=lambda x: x[0])

        # 2. 按文件时间排序（从早到晚）
        for date, dir_path in date_dirs:
            files_in_dir = []
            for file_name in os.listdir(dir_path):
                if not file_name.endswith('.txt'):
                    continue

                file_time = self.extract_timestamp(file_name)
                if file_time:
                    file_path = os.path.join(dir_path, file_name)
                    files_in_dir.append((file_time, file_path))

            files_in_dir.sort(key=lambda x: x[0])
            all_files.extend([fp for (ft, fp) in files_in_dir])

        return all_files

    @staticmethod
    def extract_timestamp(filename: str) -> Optional[datetime]:
        """从文件名提取时间戳"""
        timestamp_match = re.search(r'(\d{14})', filename)
        if timestamp_match:
            try:
                return datetime.strptime(timestamp_match.group(1), "%Y%m%d%H%M%S")
            except ValueError:
                return None
        return None

    def wait_until_destination_ready(self):
        """等待目标文件可用"""
        while os.path.exists(self.dst_file):
            time.sleep(1)

    def copy_next_file(self) -> bool:
        """执行单个文件拷贝"""
        with self.lock:
            for file_path in self.get_sorted_files():
                if file_path in self.copied_files:
                    continue

                try:
                    shutil.copy2(file_path, self.dst_file)
                    self.save_copied_record(file_path)
                    logging.info(f"成功拷贝: {file_path} -> {self.dst_file}")
                    return True
                except Exception as e:
                    error_msg = str(e)
                    self.save_copied_record(file_path, '0', error_msg)
                    logging.error(f"拷贝失败: {file_path} - {error_msg}")
                    return False

            return False  # 无新文件可拷贝

    def start_watchdog(self):
        """启动watchdog监听"""
        logging.info(f"文件同步服务启动，配置如下:")
        logging.info(f"- 源目录: {self.src_base_dir}")
        logging.info(f"- 目标文件: {self.dst_file}")
        logging.info(f"- 保留天数: {self.log_retention_days}天")
        logging.info(f"- 时间阈值: {self.days_threshold}天内的文件")

        # 创建事件处理器和观察者
        event_handler = FileSyncHandler(self)
        observer = Observer()
        observer.schedule(event_handler, self.dst_dir, recursive=False)
        
        try:
            observer.start()
            logging.info(f"开始监听目标文件夹: {self.dst_dir} (按Ctrl+C停止)")
            
            # 保持主线程运行
            while True:
                time.sleep(0.2)
        except KeyboardInterrupt:
            logging.info("\n服务被用户中断")
            observer.stop()
        finally:
            observer.join()
            self.db_pool.close()
            logging.info("数据库连接池已关闭")


if __name__ == "__main__":
    # 配置源目录和目标目录
    SOURCE_DIR = r"D:\source\sitaBackup"  # 替换为实际的源目录路径
    DEST_DIR = r"D:\guanhua\sita\tempDir"  # 替换为实际的目标目录路径
    DEST_FILENAME = "SITA_FEIFEN.txt"  # 目标文件名

    # Oracle数据库配置
    DB_USER = "test"
    DB_PASSWORD = "test"
    DB_DSN = "test:1521/orcl"

    # 初始化连接池
    db_pool = OracleConnectionPool(DB_USER, DB_PASSWORD, DB_DSN)
    
    # 创建拷贝器并启动监听
    copier = DsFileCopier(
        src_base_dir=SOURCE_DIR,
        dst_dir=DEST_DIR,
        dst_filename=DEST_FILENAME,
        db_pool=db_pool
    )
    copier.start_watchdog()
    