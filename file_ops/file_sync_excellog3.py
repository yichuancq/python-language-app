import os
import shutil
import json
import logging
from datetime import datetime
import time
import argparse
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter

# 配置日志
logging.basicConfig(
    filename='file_sync.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

def setup_logger():
    """配置详细的同步日志记录器"""
    logger = logging.getLogger('file_sync_detail')
    if not logger.handlers:
        file_handler = logging.FileHandler('sync_details.log', encoding='utf-8')
        formatter = logging.Formatter('%(asctime)s - %(message)s')
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger

def get_sync_history():
    """获取已同步文件的历史记录"""
    history_file = 'sync_history.xlsx'
    history = []
    
    if os.path.exists(history_file):
        try:
            wb = load_workbook(history_file)
            ws = wb.active
            
            # 从第二行开始读取数据（第一行是表头）
            for row in ws.iter_rows(min_row=2, values_only=True):
                if row[0]:  # 检查第一列是否有值
                    entry = {
                        'source_path': row[0],
                        'target_path': row[1],
                        'size': row[2],
                        'sync_time': row[3],
                        'hash': row[4],
                        'success': row[5] == '成功',
                        'error': row[6] if len(row) > 6 else None
                    }
                    history.append(entry)
        except Exception as e:
            logging.error(f"读取Excel历史记录失败: {str(e)}")
            logging.info("将创建新的Excel历史记录文件")
    
    logging.info(f"从 {history_file} 加载了 {len(history)} 条历史记录")
    return history

def save_sync_history(history):
    """保存完整的同步历史记录到Excel文件"""
    history_file = 'sync_history.xlsx'
    logging.info(f"开始保存完整同步历史记录到 {history_file}，记录数: {len(history)}")
    
    try:
        # 确保保存历史记录的目录存在
        history_dir = os.path.dirname(history_file)
        if history_dir and not os.path.exists(history_dir):
            os.makedirs(history_dir)
        
        # 创建或加载工作簿
        if os.path.exists(history_file):
            wb = load_workbook(history_file)
            ws = wb.active
        else:
            wb = Workbook()
            ws = wb.active
            # 创建表头
            headers = ['源文件路径', '目标文件路径', '文件大小(字节)', '同步时间', '文件哈希', '同步状态', '错误信息']
            ws.append(headers)
            
            # 设置表头样式
            for cell in ws[1]:
                cell.font = Font(bold=True)
                cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # 清空现有数据（从第2行开始）
        if ws.max_row > 1:
            ws.delete_rows(2, ws.max_row - 1)
        
        # 添加新数据
        for entry in history:
            row_data = [
                entry.get('source_path'),
                entry.get('target_path'),
                entry.get('size'),
                entry.get('sync_time'),
                entry.get('hash'),
                '成功' if entry.get('success') else '失败',
                entry.get('error')
            ]
            ws.append(row_data)
        
        # 自动调整列宽
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                if cell.value and len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            adjusted_width = (max_length + 2)
            ws.column_dimensions[column_letter].width = min(adjusted_width, 80)  # 限制最大宽度
        
        # 保存工作簿
        wb.save(history_file)
        logging.info(f"完整同步历史记录已保存到 {os.path.abspath(history_file)}")
        
    except Exception as e:
        logging.error(f"保存完整Excel历史记录失败: {str(e)}")
        import traceback
        logging.error(traceback.format_exc())

def save_success_history(history):
    """保存成功的同步历史记录到Excel文件"""
    success_file = 'sync_history_success.xlsx'
    logging.info(f"开始保存成功同步历史记录到 {success_file}，总记录数: {len(history)}")
    
    try:
        # 筛选出成功的记录
        success_entries = [entry for entry in history if entry.get('success')]
        logging.info(f"成功记录数量: {len(success_entries)}")
        
        if not success_entries:
            logging.info("没有成功的同步记录需要保存")
            return
        
        # 确保保存历史记录的目录存在
        history_dir = os.path.dirname(success_file)
        if history_dir and not os.path.exists(history_dir):
            os.makedirs(history_dir)
        
        # 创建或加载工作簿
        if os.path.exists(success_file):
            wb = load_workbook(success_file)
            ws = wb.active
        else:
            wb = Workbook()
            ws = wb.active
            # 创建表头
            headers = ['源文件路径', '目标文件路径', '文件大小(字节)', '同步时间', '文件哈希']
            ws.append(headers)
            
            # 设置表头样式
            for cell in ws[1]:
                cell.font = Font(bold=True)
                cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # 清空现有数据（从第2行开始）
        if ws.max_row > 1:
            ws.delete_rows(2, ws.max_row - 1)
        
        # 添加新数据（只包含成功的记录）
        for entry in success_entries:
            row_data = [
                entry.get('source_path'),
                entry.get('target_path'),
                entry.get('size'),
                entry.get('sync_time'),
                entry.get('hash')
            ]
            ws.append(row_data)
        
        # 自动调整列宽
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                if cell.value and len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            adjusted_width = (max_length + 2)
            ws.column_dimensions[column_letter].width = min(adjusted_width, 80)  # 限制最大宽度
        
        # 保存工作簿
        logging.info(f"准备保存 {len(success_entries)} 条成功记录到 {success_file}")
        wb.save(success_file)
        logging.info(f"成功同步历史记录已保存到 {os.path.abspath(success_file)}")
        
    except Exception as e:
        logging.error(f"保存成功Excel历史记录失败: {str(e)}")
        import traceback
        logging.error(traceback.format_exc())

def is_file_synchronized(file_path, file_size, history):
    """检查文件是否已同步"""
    file_hash = f"{os.path.basename(os.path.dirname(file_path))}_{os.path.getmtime(file_path)}"
    for entry in history:
        if entry.get('hash') == file_hash and entry.get('size') == file_size:
            return True
    return False

def find_all_txt_files(root_dir):
    """递归查找目录下的所有txt文件"""
    txt_files = []
    logger = setup_logger()
    
    logging.info(f"开始在 {root_dir} 中查找所有TXT文件")
    for dirpath, dirnames, filenames in os.walk(root_dir):
        for filename in filenames:
            if filename.endswith('.txt'):
                full_path = os.path.join(dirpath, filename)
                txt_files.append(full_path)
                logger.info(f"找到TXT文件: {full_path}")
    
    logging.info(f"在 {root_dir} 中找到 {len(txt_files)} 个TXT文件")
    return txt_files

def set_file_modification_time(file_path, timestamp=None):
    """设置文件的修改时间为指定时间戳或当前时间"""
    if timestamp is None:
        timestamp = datetime.now().timestamp()
    
    try:
        logging.info(f"准备设置文件 {file_path} 的修改时间为: {datetime.fromtimestamp(timestamp)}")
        os.utime(file_path, (timestamp, timestamp))
        logging.info(f"已成功设置文件 {file_path} 的修改时间")
    except Exception as e:
        logging.error(f"设置文件修改时间失败: {file_path}, 错误: {str(e)}")
        raise  # 重新抛出异常，让调用者处理

def sync_files(source_dir, target_dir, target_file_name, sleep_minutes=5):
    """同步文件从源目录到目标目录"""
    logger = setup_logger()
    history = get_sync_history()
    synced_count = 0
    skipped_count = 0
    
    # 检查目标目录是否存在，不存在则创建
    if not os.path.exists(target_dir):
        os.makedirs(target_dir)
        logging.info(f"创建目标目录: {target_dir}")
    
    # 递归查找所有txt文件
    all_txt_files = find_all_txt_files(source_dir)
    
    # 获取当前时间戳，用于统一设置所有目标文件的修改时间
    current_timestamp = datetime.now().timestamp()
    logging.info(f"当前时间戳: {current_timestamp}, 对应时间: {datetime.fromtimestamp(current_timestamp)}")
    
    for source_file_path in all_txt_files:
        file_size = os.path.getsize(source_file_path)
        
        # 检查文件是否已同步
        if is_file_synchronized(source_file_path, file_size, history):
            logging.info(f"跳过已同步文件: {source_file_path}")
            skipped_count += 1
            continue
        
        target_file_path = os.path.join(target_dir, target_file_name)
        
        # 检查目标文件是否存在
        if os.path.exists(target_file_path):
            logging.warning(f"目标文件已存在，等待下一次机会: {target_file_path}")
            skipped_count += 1
            continue
        
        logging.info(f"开始同步文件: {source_file_path} -> {target_file_path}")
        
        try:
            # 执行文件拷贝
            shutil.copy2(source_file_path, target_file_path)
            
            # 设置目标文件的修改时间为当前时间
            set_file_modification_time(target_file_path, current_timestamp)
            
            sync_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            # 记录同步历史
            folder_name = os.path.basename(os.path.dirname(source_file_path))
            file_hash = f"{folder_name}_{os.path.getmtime(source_file_path)}"
            history_entry = {
                'source_path': source_file_path,
                'target_path': target_file_path,
                'size': file_size,
                'sync_time': sync_time,
                'hash': file_hash,
                'success': True
            }
            history.append(history_entry)
            
            # 记录详细日志
            logger.info(f"同步成功: {source_file_path} -> {target_file_path}, 大小: {file_size} 字节")
            synced_count += 1
            logging.info(f"成功同步文件: {source_file_path}")
            
            # 每次成功同步后立即保存历史记录
            logging.info(f"同步成功，立即更新历史记录")
            save_sync_history(history)
            save_success_history(history)
            
            # 休眠指定时间
            if sleep_minutes > 0:
                logging.info(f"等待 {sleep_minutes} 分钟后处理下一个文件...")
                time.sleep(sleep_minutes * 60)
            
        except Exception as e:
            logging.error(f"同步失败: {source_file_path}, 错误: {str(e)}")
            # 记录失败日志
            history_entry = {
                'source_path': source_file_path,
                'target_path': target_file_path,
                'size': file_size,
                'sync_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'error': str(e),
                'success': False
            }
            history.append(history_entry)
            
            # 保存失败记录
            logging.info(f"同步失败，更新历史记录")
            save_sync_history(history)
    
    logging.info(f"同步过程完成，成功: {synced_count} 个, 跳过: {skipped_count} 个, 总历史记录: {len(history)}")
    return synced_count, skipped_count

if __name__ == "__main__":
    # 解析命令行参数
    parser = argparse.ArgumentParser(description='文件同步工具')
    parser.add_argument('--source', default=r"D:\source\sitaBackup", help='源目录路径')
    parser.add_argument('--target', default=r"D:\guanhua\sita\tempDir", help='目标目录路径')
    parser.add_argument('--filename', default="SITA_FEIFEN.txt", help='目标文件名')
    parser.add_argument('--sleep', type=int, default=5, help='每次同步后的休眠时间(分钟)')
    
    args = parser.parse_args()
    
    print(f"开始文件同步... (休眠时间: {args.sleep} 分钟)")
    print(f"源目录: {args.source}")
    print(f"目标目录: {args.target}")
    print(f"目标文件名: {args.filename}")
    
    synced, skipped = sync_files(args.source, args.target, args.filename, args.sleep)
    
    print(f"同步完成: 成功 {synced} 个, 跳过 {skipped} 个")
    print(f"详细日志请查看: sync_details.log")
    print(f"完整同步历史记录请查看: {os.path.abspath('sync_history.xlsx')}")
    print(f"成功同步历史记录请查看: {os.path.abspath('sync_history_success.xlsx')}")  


    #数据同步软件  