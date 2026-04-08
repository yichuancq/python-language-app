# -*- coding: utf-8 -*-
import logging
import os
import sys
print(sys.path)  # 第一个路径通常是当前目录
import time
import configparser
from pathlib import Path
from pyarrow import hdfs

from pyarrow.lib import ArrowIOError
from requests.exceptions import HTTPError, ConnectionError, RequestException

# ===================== 全局配置 =====================
# 配置文件路径（请确保与你的 .ini 文件路径一致）
CONFIG_FILE = Path(__file__).with_name("hdfs_config.ini")
# 日志文件路径
LOG_FILE = "hdfsdemo.log"
DOWNLOAD_CHUNK_SIZE = 8 * 1024 * 1024  # 8MB，减少请求次数、提升速度
MAX_RETRY_ATTEMPTS = 5  # 最大尝试次数
RETRY_BACKOFF_SECONDS = 5  # 延迟

# ===================== 日志配置 =====================
def setup_logger():
    """配置日志：同时输出到控制台和文件 hdfsdemo.log"""
    logger = logging.getLogger("HDFSImageHandler")
    logger.setLevel(logging.INFO)
    logger.propagate = False  # 避免重复日志

    # 日志格式
    formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(funcName)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # 文件处理器（写入 hdfsdemo.log）
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    return logger

# ===================== 配置读取 =====================
def load_hdfs_config(config_path):
    """从 ini 配置文件读取 HDFS 配置"""
    config = configparser.ConfigParser()
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"配置文件不存在：{config_path}")
    
    config.read(config_path, encoding="utf-8")
    if "HDFS" not in config.sections():
        raise ValueError("配置文件中缺少 [HDFS] 节点")
    
    # 读取配置项（带默认值，防止配置缺失）
    hdfs_config = {
        "license": config.get("HDFS", "license", fallback=""),
        "hdp_url": config.get("HDFS", "hdp_url", fallback="http://localhost:50070"),
        "hdp_src": config.get("HDFS", "hdp_src", fallback="/tmp/"),
        "hdp_user": config.get("HDFS", "hdp_user", fallback="hadoop"),
        "hdp_dest": config.get("HDFS", "hdp_dest", fallback="/mnt/photo/"),
        "namenode_host": config.get("HDFS", "namenode_host", fallback="localhost"),
        "namenode_port": config.getint("HDFS", "namenode_port", fallback=9000)
    }

    # 校验核心配置
    if not hdfs_config["hdp_user"]:
        raise ValueError("配置文件中必须指定 hdp_user")
    
    # 统一路径格式（确保以 / 结尾）
    hdfs_config["hdp_src"] = hdfs_config["hdp_src"].rstrip("/") + "/"
    hdfs_config["hdp_dest"] = hdfs_config["hdp_dest"].rstrip("/") + "/"

    return hdfs_config

# ===================== HDFS 客户端 =====================
def get_hdfs_client(hdfs_config, logger):
    """创建并返回 HDFS 客户端（使用 pyarrow）"""
    try:
        # 使用 pyarrow 连接 HDFS
        # 支持两种方式：1. 通过 namenode 主机和端口（RPC方式） 2. 通过 webhdfs
        if hdfs_config.get("namenode_host") and hdfs_config.get("namenode_port"):
            client = hdfs.connect(
                host=hdfs_config["namenode_host"],
                port=hdfs_config["namenode_port"],
                user=hdfs_config["hdp_user"]
            )
        else:
            # 使用 WebHDFS 方式
            client = hdfs.connect(
                host=hdfs_config["hdp_url"].replace("http://", "").split(":")[0],
                port=int(hdfs_config["hdp_url"].split(":")[-1]),
                user=hdfs_config["hdp_user"],
                kerb_ticket=None,
                driver='libhdfs'
            )
        
        # 测试连接
        if client is None:
            raise ConnectionError("无法创建HDFS客户端连接")
        
        # 检查根目录是否存在
        if client.exists("/"):
            logger.info(f"HDFS 客户端连接成功（用户：{hdfs_config['hdp_user']}）")
            return client
        else:
            raise ConnectionError("HDFS客户端连接失败：无法访问根目录")
            
    except ArrowIOError as e:
        logger.error(f"HDFS 连接失败：{str(e)}")
        raise
    except ConnectionError as e:
        logger.error(f"HDFS 连接失败：{str(e)}")
        raise
    except Exception as e:
        logger.error(f"创建 HDFS 客户端失败：{str(e)}")
        raise

# ===================== 通用重试 =====================
def retry_operation(operation, logger, action_desc, max_attempts=MAX_RETRY_ATTEMPTS):
    """
    对网络相关操作进行简单重试，提高在 NameNode 忙/网络抖动场景下的成功率
    """
    for attempt in range(1, max_attempts + 1):
        try:
            return operation()
        except (ConnectionError, ArrowIOError, OSError) as exc:
            if attempt == max_attempts:
                logger.error(f"{action_desc}连续 {attempt} 次失败：{exc}")
                raise
            wait_seconds = RETRY_BACKOFF_SECONDS * attempt
            logger.warning(
                f"{action_desc} 第 {attempt} 次失败，将在 {wait_seconds:.1f}s 后重试：{exc}"
            )
            time.sleep(wait_seconds)

# ===================== 核心功能：文件上传 =====================
def upload_image_to_hdfs(client, local_image_path, hdfs_dest_dir, logger):
    """
    本地图片上传到 HDFS
    :param client: HDFS 客户端对象
    :param local_image_path: 本地图片路径（绝对路径或相对路径）
    :param hdfs_dest_dir: HDFS 目标目录（从配置文件读取）
    :param logger: 日志对象
    :return: tuple: (success: bool, message: str)
    """
    # 1. 校验本地文件
    local_path = Path(local_image_path).resolve()
    if not local_path.exists():
        msg = f"本地文件不存在：{local_path}"
        logger.error(msg)
        return False, msg
    if not local_path.is_file():
        msg = f"不是有效文件：{local_path}"
        logger.error(msg)
        return False, msg

    # 2. 构造 HDFS 路径
    file_name = local_path.name
    hdfs_full_path = f"{hdfs_dest_dir}{file_name}"

    try:
        # 3. 确保目标目录存在
        if not client.exists(hdfs_dest_dir):
            client.mkdir(hdfs_dest_dir)
            logger.info(f"创建HDFS目录：{hdfs_dest_dir}")
        
        # 4. 上传文件
        file_size = local_path.stat().st_size / 1024  # 本地文件大小（KB）
        logger.info(f"开始上传：本地文件={local_path}（大小：{file_size:.2f}KB）→ HDFS路径={hdfs_full_path}")
        
        def _upload_once():
            with client.open(hdfs_full_path, 'wb') as f:
                with open(local_path, 'rb') as local_file:
                    while True:
                        chunk = local_file.read(DOWNLOAD_CHUNK_SIZE)
                        if not chunk:
                            break
                        f.write(chunk)
        
        retry_operation(
            operation=_upload_once,
            logger=logger,
            action_desc=f"上传 {local_path}",
            max_attempts=MAX_RETRY_ATTEMPTS,
        )

        # 5. 校验上传结果
        if client.exists(hdfs_full_path):
            hdfs_file_size = client.info(hdfs_full_path)['size'] / 1024
            msg = (
                f"上传成功！"
                f"本地文件：{local_path}（{file_size:.2f}KB）→ "
                f"HDFS路径：{hdfs_full_path}（{hdfs_file_size:.2f}KB）"
            )
            logger.info(msg)
            return True, msg
        else:
            msg = f"上传失败：文件未在HDFS中创建"
            logger.error(msg)
            return False, msg

    except ArrowIOError as e:
        msg = f"上传失败：{str(e)}"
        logger.error(msg)
        return False, msg
    except Exception as e:
        msg = f"上传失败：{str(e)}"
        logger.error(msg)
        return False, msg

# ===================== 核心功能：文件下载 =====================
def download_image_from_hdfs(
    client,
    hdfs_file_name,
    hdfs_src_dir,
    local_save_dir,
    logger,
    chunk_size=DOWNLOAD_CHUNK_SIZE,
    max_retries=MAX_RETRY_ATTEMPTS,
):
    """
    从 HDFS 下载图片到本地
    :param client: HDFS 客户端对象
    :param hdfs_file_name: HDFS 中的文件名（如：20251126-MU5232-9921.jpg）
    :param hdfs_src_dir: HDFS 源目录（从配置文件读取）
    :param local_save_dir: 本地保存目录
    :param logger: 日志对象
    :param chunk_size: 单次流式读取字节数
    :param max_retries: 最大重试次数
    :return: tuple: (success: bool, message: str)
    """
    # 1. 构造路径
    hdfs_full_path = f"{hdfs_src_dir}{hdfs_file_name}"
    local_save_path = Path(local_save_dir).resolve() / hdfs_file_name

    # 2. 确保本地保存目录存在
    local_save_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        # 3. 校验 HDFS 文件是否存在 + 获取文件信息
        logger.info(f"开始下载：HDFS路径={hdfs_full_path} → 本地保存={local_save_path}")
        
        if not client.exists(hdfs_full_path):
            msg = f"下载失败：HDFS 文件不存在：{hdfs_full_path}"
            logger.error(msg)
            return False, msg
            
        file_info = client.info(hdfs_full_path)
        expected_size = file_info['size']

        tmp_path = local_save_path.with_suffix(local_save_path.suffix + ".part")

        def _download_once():
            if tmp_path.exists():
                tmp_path.unlink()
                
            with client.open(hdfs_full_path, 'rb') as f:
                with open(tmp_path, 'wb') as local_file:
                    while True:
                        chunk = f.read(chunk_size)
                        if not chunk:
                            break
                        local_file.write(chunk)
            
            tmp_path.replace(local_save_path)

        retry_operation(
            operation=_download_once,
            logger=logger,
            action_desc=f"下载 {hdfs_full_path}",
            max_attempts=max_retries,
        )

        # 4. 校验下载结果
        if local_save_path.exists() and local_save_path.stat().st_size == expected_size:
            msg = (
                f"下载成功！"
                f"HDFS文件：{hdfs_full_path}（大小：{expected_size/1024:.2f}KB）→ "
                f"本地保存：{local_save_path}（大小：{local_save_path.stat().st_size/1024:.2f}KB）"
            )
            logger.info(msg)
            return True, msg
        else:
            msg = f"下载失败：文件校验不通过（本地文件大小与HDFS不一致）"
            logger.error(msg)
            if local_save_path.exists():
                local_save_path.unlink()  # 删除损坏文件
            return False, msg

    except ArrowIOError as e:
        msg = f"下载失败：{str(e)}"
        logger.error(msg)
        return False, msg
    except Exception as e:
        msg = f"下载失败：{str(e)}"
        logger.error(msg)
        return False, msg

# ===================== 辅助功能：查询 HDFS 文件信息 =====================
def query_hdfs_file_info(client, hdfs_file_name, hdfs_dir, logger):
    """
    查询 HDFS 中文件的信息（是否存在、大小、路径）
    :param client: HDFS 客户端对象
    :param hdfs_file_name: 文件名
    :param hdfs_dir: HDFS 目录
    :param logger: 日志对象
    :return: dict: 文件信息（不存在则返回空）
    """
    hdfs_full_path = f"{hdfs_dir}{hdfs_file_name}"
    try:
        if not client.exists(hdfs_full_path):
            logger.info(f"文件不存在：{hdfs_full_path}")
            return {"file_exists": False, "hdfs_path": hdfs_full_path}
            
        file_info = client.info(hdfs_full_path)
        result = {
            "file_exists": True,
            "hdfs_path": hdfs_full_path,
            "file_size_kb": round(file_info["size"] / 1024, 2),
            "file_size_mb": round(file_info["size"] / 1024 / 1024, 2),
            "modification_time": file_info.get("last_modified", 0),
            "owner": file_info.get("owner", ""),
            "group": file_info.get("group", ""),
            "permissions": file_info.get("permissions", "")
        }
        logger.info(f"文件查询成功：{result}")
        return result
        
    except ArrowIOError as e:
        logger.error(f"查询文件信息失败：{str(e)}")
        return {"file_exists": False, "hdfs_path": hdfs_full_path, "error": str(e)}
    except Exception as e:
        logger.error(f"查询文件信息失败：{str(e)}")
        return {"file_exists": False, "hdfs_path": hdfs_full_path, "error": str(e)}

# ===================== 主函数（示例调用） =====================
def main():
    # 1. 初始化日志
    logger = setup_logger()
    logger.info("=" * 50)
    logger.info("HDFS 图片上传下载程序启动 (使用 pyarrow)")
    logger.info("=" * 50)

    try:
        # 2. 读取配置文件
        hdfs_config = load_hdfs_config(CONFIG_FILE)
        logger.info(f"配置文件加载成功：{CONFIG_FILE}")
        logger.info(f"当前配置：{hdfs_config}")

        # 3. 创建 HDFS 客户端
        hdfs_client = get_hdfs_client(hdfs_config, logger)

        # ---------------------- 示例1：上传图片 ----------------------
        # local_image = "test_upload.jpg"  # 替换为你的本地图片路径（绝对/相对路径）
        # if os.path.exists(local_image):
        #     upload_success, upload_msg = upload_image_to_hdfs(
        #         client=hdfs_client,
        #         local_image_path=local_image,
        #         hdfs_dest_dir=hdfs_config["hdp_dest"],
        #         logger=logger
        #     )
        #     logger.info(f"上传结果：{upload_msg}")
        # else:
        #     logger.warning(f"跳过上传示例：本地图片不存在 → {local_image}")

        # ---------------------- 示例2：查询文件信息 ----------------------
        # target_file = "20251125-ZH9987-7750.jpg"
        target_file = "20251125-MU9768-B30ES.jpg"  # 要查询/下载的文件名
        file_info = query_hdfs_file_info(
            client=hdfs_client,
            hdfs_file_name=target_file,
            hdfs_dir=hdfs_config["hdp_dest"],
            logger=logger
        )
        logger.info(f"文件信息查询结果：{file_info}")

        # ---------------------- 示例3：下载图片 ----------------------
        if file_info["file_exists"]:
            download_success, download_msg = download_image_from_hdfs(
                client=hdfs_client,
                hdfs_file_name=target_file,
                hdfs_src_dir=hdfs_config["hdp_dest"],
                local_save_dir="./downloaded_images",  # 本地保存目录（自动创建）
                logger=logger
            )
            logger.info(f"下载结果：{download_msg}")
        else:
            logger.warning(f"跳过下载示例：HDFS 文件不存在 → {file_info['hdfs_path']}")

    except Exception as e:
        logger.error(f"程序执行失败：{str(e)}", exc_info=True)
    finally:
        logger.info("=" * 50)
        logger.info("HDFS 图片上传下载程序结束")
        logger.info("=" * 50)

if __name__ == "__main__":
    main()