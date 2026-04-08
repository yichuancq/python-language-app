# -*- coding: utf-8 -*-
import logging
import os
from datetime import datetime
from hdfs import InsecureClient
from requests.exceptions import HTTPError, RequestException

# HDFS配置（直接使用你提供的参数）
HDFS_CONFIG = {
    'license': 'iTKlXuZ/HtJmnPcAsOlww5WxLaQK8NS65OtzYaT6oOH+8GlwlivCa488x7c4rWishGri6T/D5UQFxM5sBgZdXtrpuYKVrTO5kJllYshn7tOKaN94bgacpyI28mQPxMFEnwL6myEHMm+cOtNpgL1xcTPVmLggvwTqTTLW4zklgZiflkJBQjOw4oFGsGlry65UFSScUICnA7BrV5ONp9YgR7TcZSaeeFk5jsuoT/NZKkWuZaZ6+3D+cJuNTyAEX5cOnFJxYRfEOx9HeYvPxhRQuUq9KHuL0dlrg0SaBlfNn0QVTijLpLnjF4I3oywW4BLSFV2PM8AuXhHGQykMBUe13nSih7PHPlWi6exyCTdXiCSFtVCkVnv1Z6O7LgQgBkfI3lfe0WZAZMSD9bCBsBoom9GsM/jKoDqULKF8MQu0sWLDOHcRQZw2RGEPzZVtlDNnO7gmMaVSukDq3yCaYK8PRBxHtP+Tff/ft5L8ZLSGk4fEUImE20bYwz+s4jhxbzqXAA==',
    'hdp_url': 'http://10.10.10.test:50070',
    'hdp_src': '/temp/',
    'hdp_user': 'hadoop',
    'hdp_dest': '/mnt/photo/'
}

def setup_logger():
    """配置日志记录器"""
    logger = logging.getLogger('hdfs_operations')
    logger.setLevel(logging.INFO)
    
    # 控制台处理器
    console_handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    console_handler.setFormatter(formatter)
    
    if not logger.handlers:
        logger.addHandler(console_handler)
    
    return logger

def get_hdfs_client(config):
    """获取HDFS客户端连接"""
    try:
        client = InsecureClient(config['hdp_url'], user=config['hdp_user'])
        return client
    except Exception as e:
        raise Exception(f"创建HDFS客户端失败: {str(e)}")

def upload_image(client, local_file_path, hdfs_dir, logger):
    """
    上传本地图片到HDFS
    
    Args:
        client: HDFS客户端对象
        local_file_path: 本地图片文件路径
        hdfs_dir: HDFS目标目录
        logger: 日志对象
    
    Returns:
        tuple: (success, message, status_code)
    """
    try:
        if not os.path.exists(local_file_path):
            logger.error(f"本地文件不存在: {local_file_path}")
            return False, "本地文件不存在", 404
        
        # 获取文件名
        file_name = os.path.basename(local_file_path)
        hdfs_full_path = f"{hdfs_dir.rstrip('/')}/{file_name}"
        
        logger.info(f"开始上传文件: {local_file_path} -> {hdfs_full_path}")
        
        # 上传文件
        client.upload(hdfs_full_path, local_file_path, overwrite=True)
        
        # 验证上传是否成功
        if client.status(hdfs_full_path, strict=False):
            logger.info(f"文件上传成功: {hdfs_full_path}")
            return True, f"文件上传成功: {hdfs_full_path}", 200
        else:
            logger.error(f"文件上传后验证失败: {hdfs_full_path}")
            return False, "文件上传后验证失败", 500
            
    except HTTPError as e:
        status_code = e.response.status_code if hasattr(e, 'response') else None
        error_msg = f"HTTP上传失败 - 状态码: {status_code}, 错误: {str(e)}"
        logger.error(error_msg)
        return False, error_msg, status_code
        
    except Exception as e:
        error_msg = f"上传文件出错: {str(e)}"
        logger.error(error_msg)
        return False, error_msg, None

def read_image(client, hdfs_file_path, logger, read_bytes=3145728):
    """
    从HDFS读取图片文件内容
    
    Args:
        client: HDFS客户端对象
        hdfs_file_path: HDFS图片文件路径
        logger: 日志对象
        read_bytes: 读取的字节数，默认1024
    
    Returns:
        tuple: (success, data/content, message, status_code)
    """
    try:
        logger.info(f"开始读取文件: {hdfs_file_path}")
        
        # 检查文件是否存在
        if not client.status(hdfs_file_path, strict=False):
            logger.error(f"HDFS文件不存在: {hdfs_file_path}")
            return False, None, "文件不存在", 404
        
        # 读取文件内容
        with client.read(hdfs_file_path) as reader:
            data = reader.read(read_bytes)
        
        logger.info(f"成功读取文件前{len(data)}字节: {hdfs_file_path}")
        return True, data, f"成功读取{len(data)}字节", 200
            
    except HTTPError as e:
        status_code = e.response.status_code if hasattr(e, 'response') else None
        error_msg = f"HTTP读取失败 - 状态码: {status_code}, 错误: {str(e)}"
        logger.error(error_msg)
        return False, None, error_msg, status_code
        
    except Exception as e:
        error_msg = f"读取文件出错: {str(e)}"
        logger.error(error_msg)
        return False, None, error_msg, None

def main():
    # 初始化日志
    logger = setup_logger()
    logger.info("===== HDFS图片操作程序启动 =====")
    
    try:
        # 获取HDFS客户端
        client = get_hdfs_client(HDFS_CONFIG)
        logger.info("HDFS客户端连接成功")
        
        #示例1: 上传本地图片
        # local_image_path = "C:\\Users\\Administrator\\Downloads\\20251122-MU2078-1317.jpg"
        # local_image_path = "D:\\guanhua\\test\\cdimg\\20250701-CA1382-6633.jpg"
        #20250701-HU7361-1103.jpg
        local_image_path = "D:\\guanhua\\test\\cdimg\\20250701-HU7361-1103.jpg"
        # 替换为你的本地图片路径
        # local_image_path = "test_image.jpg"  # 替换为你的本地图片路径

        if os.path.exists(local_image_path):
            success, msg, code = upload_image(client, local_image_path, HDFS_CONFIG['hdp_dest'], logger)
            logger.info(f"上传结果: {msg} (状态码: {code})")
        else:
            logger.warning(f"跳过上传示例，本地测试文件不存在: {local_image_path}")
    
         
        # 示例2: 读取HDFS中的图片
        # /mnt/photo/20251126-MU5232-9921.jpg
        # fileName='20251126-MU5232-9921.jpg'
        # downLoadFileName='download_'+fileName;  # 保存下载的文件名称
        # # hdfs_image_path = f"{HDFS_CONFIG['hdp_dest']}CA1380.jpg"  # 替换为实际存在的图片路径
        # hdfs_image_path = f"{HDFS_CONFIG['hdp_dest']}{fileName}"  # 替换为实际存在的图片路径
        # success, content, msg, code = read_image(client, hdfs_image_path, logger)
        # if success:
        #     logger.info(f"读取结果: {msg} (状态码: {code})")
        #     # 如果需要保存读取的内容到本地
        #     with open({downLoadFileName}, "wb") as f:
        #         f.write(content)
        # else:
        #     logger.error(f"读取失败: {msg} (状态码: {code})")
        
            
    except Exception as e:
        logger.error(f"程序执行错误: {str(e)}")
    finally:
        logger.info("===== 程序结束 =====")

if __name__ == "__main__":
    main()

# 运行结果
#  PS D:\python-language-app> & C:/Users/Administrator/AppData/Local/Programs/Python/Python37/python.exe d:/python-language-app/hdfs/hdfs_image_witeandread.py
# 2025-11-27 13:04:38,924 - INFO - ===== HDFS图片操作程序启动 =====
# 2025-11-27 13:04:38,925 - INFO - HDFS客户端连接成功
# 2025-11-27 13:04:38,925 - INFO - 开始读取文件: /mnt/photo/20251126-MU5232-9921.jpg
# 2025-11-27 13:04:39,106 - INFO - 成功读取文件前2271666字节: /mnt/photo/20251126-MU5232-9921.jpg
# 2025-11-27 13:04:39,107 - INFO - 读取结果: 成功读取2271666字节 (状态码: 200)
# 2025-11-27 13:04:39,109 - INFO - ===== 程序结束 =====