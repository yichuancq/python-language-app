# -*- coding: utf-8 -*-
"""
HDFS 图片文件下载工具（Python 3.7 兼容版）
针对 2.2MB JPG 文件的快速准确下载优化
- 完全兼容 Python 3.7
- 支持从文件读取图片名称（按行解析，一行一个文件名）
- 保留原子替换、重试机制、完整性校验等核心特性
- 增强DataNode连接稳定性：自动重试、客户端重建、优化超时配置
- 新增：文件读取容错、空行过滤、文件名格式校验、编码兼容
"""

import logging
import os
import sys
import time
from pathlib import Path
from typing import List, Optional, Tuple, Dict
import re

import configparser
from hdfs import InsecureClient
from requests.exceptions import ConnectionError, HTTPError, RequestException
try:
    from urllib3.exceptions import NewConnectionError, MaxRetryError, TimeoutError as Urllib3TimeoutError
except ImportError:
    # Python 3.7 兼容：如果urllib3版本较旧，定义占位符
    NewConnectionError = ConnectionError
    MaxRetryError = ConnectionError
    Urllib3TimeoutError = ConnectionError

# ===================== 核心配置变量（直接修改这里即可）=====================
# 1. 图片名称列表文件路径（一行一个文件名，支持相对路径/绝对路径）
# 示例：Windows绝对路径 r"D:\python-language-app\hdfsDemo\image_names.txt"
# 示例：相对路径 "./image_names.txt"（当前代码目录下）
IMAGE_NAMES_FILE = r"D:\python-language-app\hdfsDemo\image_names.txt"

# 2. 本地输出目录（下载后的文件保存位置）
LOCAL_OUTPUT_DIR = r"D:\python-language-app\hdfsDemo\downloaded_images"  # Windows 路径示例
# LOCAL_OUTPUT_DIR = "./downloads"  # 相对路径示例（当前目录下的 downloads 文件夹）

# 3. 是否覆盖已存在的本地文件（True=覆盖，False=跳过）
OVERWRITE_EXISTING = False

# 4. 文件名格式校验规则（可选，默认匹配 "日期-标识-标识.jpg" 格式）
# 正则说明：^(\d{8})-([\w-]+)-([\w-]+)\.jpg$
# - 开头8位数字（日期，如20251101）
# - 中间两段由字母、数字、横线、下划线组成的标识
# - 结尾为.jpg后缀（不区分大小写）
FILENAME_PATTERN = re.compile(r'^(\d{8})-([\w-]+)-([\w-]+)\.jpg$', re.IGNORECASE)

# ===================== 全局配置（无需修改，如需调整可根据需求修改）=====================
CONFIG_FILE = os.environ.get("HDFS_CONFIG", r"D:\python-language-app\hdfsDemo\hdfs_config.ini")
LOG_FILE = os.environ.get("HDFS_LOG", r"D:\python-language-app\hdfsDemo\hdfs_download.log")

# 网络与传输（针对 2.2MB 文件优化，增强DataNode连接稳定性）
REQUEST_TIMEOUT = int(os.environ.get("HDFS_TIMEOUT", 180))  # 增加到180秒，应对慢速DataNode
CONNECT_TIMEOUT = int(os.environ.get("HDFS_CONNECT_TIMEOUT", 60))  # 连接超时60秒
READ_TIMEOUT = int(os.environ.get("HDFS_READ_TIMEOUT", 60))  # 读取超时150秒
MAX_RETRIES = int(os.environ.get("HDFS_RETRIES", 4))  # 增加重试次数到4次
INITIAL_RETRY_DELAY = float(os.environ.get("HDFS_RETRY_DELAY", 3))  # 初始延迟增加到3秒
RETRY_BACKOFF = float(os.environ.get("HDFS_BACKOFF", 1.3))  # 降低退避系数，避免延迟过长
MAX_RETRY_DELAY = float(os.environ.get("HDFS_MAX_RETRY_DELAY", 30))  # 最大重试延迟30秒
DOWNLOAD_CHUNK_SIZE = int(os.environ.get("HDFS_CHUNK_BYTES", 512 * 1024))  # 减小到512KB，降低单次请求负担

# ===================== 日志配置 =====================
def setup_logger() -> logging.Logger:
    logger = logging.getLogger("HDFSDownloader")
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)

    formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    
    # 确保日志目录存在（Python 3.7 兼容写法）
    log_path = Path(LOG_FILE)
    log_dir = log_path.parent
    if not log_dir.exists():
        log_dir.mkdir(parents=True)
    
    file_handler = logging.FileHandler(str(log_path), encoding="utf-8")
    file_handler.setFormatter(formatter)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger


LOGGER = setup_logger()


# ===================== 通用工具 =====================
def retryable(action_desc: str, max_retries: int = MAX_RETRIES):
    """
    装饰器：对不可靠操作提供重试。
    """

    def decorator(func):
        def wrapper(*args, **kwargs):
            attempt = 1
            delay = INITIAL_RETRY_DELAY
            while True:
                try:
                    return func(*args, **kwargs)
                except (HTTPError, ConnectionError, RequestException, OSError, 
                        NewConnectionError, MaxRetryError, Urllib3TimeoutError) as exc:
                    if attempt >= max_retries:
                        LOGGER.error("%s 失败（第 %s 次，放弃）：%s", action_desc, attempt, exc)
                        raise
                    
                    # 提取错误信息中的DataNode信息（如果有）
                    error_str = str(exc)
                    datanode_info = ""
                    if "host='" in error_str:
                        try:
                            start = error_str.find("host='") + 6
                            end = error_str.find("'", start)
                            if end > start:
                                datanode_info = f" (DataNode: {error_str[start:end]})"
                        except:
                            pass
                    
                    LOGGER.warning(
                        "%s 失败（第 %s/%s 次）%s，%.1f 秒后重试：%s",
                        action_desc,
                        attempt,
                        max_retries,
                        datanode_info,
                        delay,
                        str(exc)[:200],  # 限制错误信息长度
                    )
                    
                    time.sleep(delay)
                    attempt += 1
                    # 使用指数退避，但限制最大延迟
                    delay = min(delay * RETRY_BACKOFF, MAX_RETRY_DELAY)

        return wrapper

    return decorator


# ===================== 兼容性工具函数 =====================
def safe_unlink(path: Path):
    """兼容 Python 3.7 的文件删除函数（替代 missing_ok=True）"""
    try:
        if path.exists():
            path.unlink()
    except Exception as e:
        LOGGER.warning(f"删除文件失败：{path} - {e}")


def mkdir_parents(path: Path):
    """兼容 Python 3.7 的目录创建函数"""
    if not path.exists():
        path.mkdir(parents=True)


# ===================== 配置类（替代 dataclass，兼容 Python 3.7）=====================
class HDFSConfig:
    def __init__(self, hdp_url: str, hdp_user: str, hdp_dest: str):
        self.hdp_url = hdp_url
        self.hdp_user = hdp_user
        self.hdp_dest = hdp_dest

    @classmethod
    def from_ini(cls, path: str) -> "HDFSConfig":
        parser = configparser.ConfigParser()
        if not os.path.exists(path):
            raise FileNotFoundError(f"配置文件不存在：{path}")
        parser.read(path, encoding="utf-8")
        if "HDFS" not in parser:
            raise ValueError("配置文件缺少 [HDFS] 节点")
        hdp_url = parser.get("HDFS", "hdp_url", fallback="http://localhost:50070")
        hdp_user = parser.get("HDFS", "hdp_user", fallback="hadoop")
        hdp_dest = parser.get("HDFS", "hdp_dest", fallback="/mnt/photo/")

        def normalize(path_value: str) -> str:
            return path_value.rstrip("/") + "/"

        return cls(
            hdp_url=hdp_url,
            hdp_user=hdp_user,
            hdp_dest=normalize(hdp_dest),
        )


# ===================== 文件名读取与校验工具 =====================
def read_and_validate_image_names(file_path: str) -> List[str]:
    """
    从文件读取图片名称，按行解析并进行校验
    :param file_path: 图片名称列表文件路径
    :return: 过滤后的有效文件名列表
    """
    valid_names = []
    invalid_lines = []
    empty_lines = 0

    # 解析文件路径（支持相对路径转绝对路径）
    file_path = Path(file_path)
    if not file_path.is_absolute():
        try:
            # 相对于当前代码文件所在目录
            current_dir = Path(__file__).parent.resolve()
            file_path = current_dir / file_path
        except NameError:
            # 交互式环境下使用当前工作目录
            file_path = Path.cwd() / file_path

    file_path = file_path.resolve()
    LOGGER.info(f"开始读取图片名称文件：{file_path}")

    # 检查文件是否存在
    if not file_path.exists():
        raise FileNotFoundError(f"图片名称文件不存在：{file_path}")
    if not file_path.is_file():
        raise IsADirectoryError(f"指定路径不是文件：{file_path}")

    # 读取文件（兼容不同编码）
    encodings = ["utf-8", "gbk", "gb2312", "latin-1"]  # 常见编码优先级
    lines = []
    for encoding in encodings:
        try:
            with open(file_path, "r", encoding=encoding) as f:
                lines = f.readlines()
            LOGGER.info(f"成功读取文件（编码：{encoding}），共 {len(lines)} 行")
            break
        except UnicodeDecodeError:
            continue
        except Exception as e:
            LOGGER.error(f"读取文件失败（编码：{encoding}）：{e}")
            raise

    # 解析并校验每一行
    for line_num, line in enumerate(lines, 1):
        # 去除首尾空白字符（空格、制表符、换行符）
        file_name = line.strip()
        
        # 跳过空行
        if not file_name:
            empty_lines += 1
            continue
        
        # 校验文件名格式
        if FILENAME_PATTERN.match(file_name):
            valid_names.append(file_name)
            LOGGER.debug(f"行 {line_num}：有效文件名 - {file_name}")
        else:
            invalid_lines.append((line_num, file_name))
            LOGGER.warning(f"行 {line_num}：无效文件名格式 - {file_name}（跳过）")

    # 输出统计信息
    LOGGER.info(f"文件读取完成：")
    LOGGER.info(f"  总行数：{len(lines)}")
    LOGGER.info(f"  空行：{empty_lines}")
    LOGGER.info(f"  无效格式行：{len(invalid_lines)}")
    LOGGER.info(f"  有效文件名数：{len(valid_names)}")

    if invalid_lines:
        LOGGER.warning(f"无效格式示例：{[item[1] for item in invalid_lines[:3]]}")  # 显示前3个无效示例

    if not valid_names:
        raise ValueError("未找到有效文件名，请检查文件内容格式（一行一个，如：20251101-9C7395-B32KR.jpg）")

    return valid_names


# ===================== HDFS 客户端层 =====================
class HDFSClientManager:
    def __init__(self, cfg: HDFSConfig):
        self._cfg = cfg
        self._client = None
        self._create_client()
        self._verify_connection()

    def _create_client(self):
        """创建HDFS客户端（兼容旧版 hdfs 库和 Python 3.7）"""
        # 尝试设置更详细的超时配置
        # 注意：旧版hdfs库可能只支持timeout参数，不支持connect_timeout和read_timeout
        try:
            # 优先尝试使用timeout参数（兼容性最好）
            self._client = InsecureClient(
                url=self._cfg.hdp_url,
                user=self._cfg.hdp_user,
                root="/webhdfs/v1",
                timeout=REQUEST_TIMEOUT  # 总超时时间
            )
        except Exception as e:
            LOGGER.warning(f"创建HDFS客户端时出现警告：{e}，使用默认配置")
            self._client = InsecureClient(
                url=self._cfg.hdp_url,
                user=self._cfg.hdp_user,
                root="/webhdfs/v1"
            )
        
        # 尝试设置底层session的超时（如果支持）
        if hasattr(self._client, '_session') and self._client._session:
            try:
                # requests库的session配置
                self._client._session.timeout = REQUEST_TIMEOUT
            except:
                pass

    def _recreate_client(self):
        """重新创建客户端（用于在重试时强制NameNode重新分配DataNode）"""
        LOGGER.info("重新创建HDFS客户端连接...")
        try:
            if self._client:
                # 尝试关闭旧连接
                if hasattr(self._client, '_session') and self._client._session:
                    try:
                        self._client._session.close()
                    except:
                        pass
        except:
            pass
        self._create_client()

    @retryable("验证 HDFS 连接", max_retries=3)
    def _verify_connection(self):
        self._client.status("/")
        LOGGER.info("HDFS 连接成功：%s（用户：%s，目录：%s）",
                   self._cfg.hdp_url, self._cfg.hdp_user, self._cfg.hdp_dest)

    @property
    def client(self) -> InsecureClient:
        return self._client

    @retryable("查询文件信息")
    def stat(self, path: str) -> dict:
        return self._client.status(path)


# ===================== 下载服务层 =====================
class DownloadService:
    def __init__(self, client_mgr: HDFSClientManager, cfg: HDFSConfig):
        self.client_mgr = client_mgr
        self.cfg = cfg

    def _build_hdfs_path(self, file_name: str) -> str:
        """构建 HDFS 完整路径"""
        return f"{self.cfg.hdp_dest.rstrip('/')}/{file_name}"

    def download_single(
        self, file_name: str, dest_dir: str, overwrite: bool = False
    ) -> Tuple[bool, str, dict]:
        """
        下载单个文件（优化版本）
        返回: (成功标志, 消息, 统计信息)
        """
        hdfs_path = self._build_hdfs_path(file_name)
        local_dir = Path(dest_dir).resolve()
        
        # Python 3.7 兼容的目录创建
        mkdir_parents(local_dir)
        
        local_path = local_dir / file_name
        temp_path = local_dir / f".{file_name}.part"

        stats = {
            "file_name": file_name,
            "hdfs_path": hdfs_path,
            "start_time": time.time(),
            "size_bytes": 0,
            "download_time": 0,
        }

        # 检查本地文件
        if local_path.exists() and not overwrite:
            existing_size = local_path.stat().st_size
            LOGGER.info("跳过：%s（本地已存在，大小：%d 字节）", file_name, existing_size)
            return True, f"跳过：本地已存在（{existing_size} 字节）", stats

        # 直接下载（不预先查询，减少网络请求和失败点）
        LOGGER.info("开始下载：%s -> %s（块大小：%d KB）", 
                   hdfs_path, str(temp_path), DOWNLOAD_CHUNK_SIZE // 1024)
        download_start = time.time()

        # 使用带客户端重建的重试装饰器
        download_attempt = [0]  # 使用列表来在闭包中修改计数器
        
        @retryable(f"下载 {file_name}", max_retries=MAX_RETRIES)
        def _do_download():
            download_attempt[0] += 1
            attempt_num = download_attempt[0]
            
            # 从第2次重试开始，重新创建客户端以尝试不同的DataNode
            if attempt_num > 1:
                LOGGER.info("第 %d 次尝试：重新创建HDFS客户端，尝试连接新的DataNode", attempt_num)
                try:
                    self.client_mgr._recreate_client()
                except Exception as e:
                    LOGGER.warning("重新创建客户端时出现警告：%s", e)
            
            # 每次重试前清理可能存在的临时文件
            if temp_path.exists():
                try:
                    temp_path.unlink()
                except:
                    pass
            
            # 下载文件（旧版 hdfs 库不支持timeout参数，已在客户端初始化时设置）
            self.client_mgr.client.download(
                hdfs_path,
                str(temp_path),
                overwrite=True,
                n_threads=1,  # 单线程下载，更稳定
                temp_dir=str(local_dir),
                chunk_size=DOWNLOAD_CHUNK_SIZE,
            )

        try:
            _do_download()
            download_time = time.time() - download_start
            stats["download_time"] = download_time
        except (HTTPError, ConnectionError, RequestException, 
                NewConnectionError, MaxRetryError, Urllib3TimeoutError) as exc:
            # 处理文件不存在的情况（使用兼容的删除函数）
            safe_unlink(temp_path)
            if hasattr(exc, 'response') and exc.response is not None and exc.response.status_code == 404:
                LOGGER.error("文件不存在：%s", hdfs_path)
                return False, "HDFS 未找到文件", stats
            
            # 提取DataNode信息用于错误报告
            error_msg = str(exc)
            if "host='" in error_msg:
                try:
                    start = error_msg.find("host='") + 6
                    end = error_msg.find("'", start)
                    if end > start:
                        datanode = error_msg[start:end]
                        LOGGER.error("下载失败（DataNode连接超时：%s）：%s - %s", 
                                   datanode, file_name, error_msg[:300])
                        return False, f"DataNode连接失败：{datanode}", stats
                except:
                    pass
            
            LOGGER.error("下载失败（网络错误）：%s - %s", file_name, error_msg[:300])
            return False, f"下载失败：{error_msg[:200]}", stats
        except Exception as exc:
            # 使用兼容的删除函数
            safe_unlink(temp_path)
            error_msg = str(exc)
            LOGGER.error("下载失败（未知异常）：%s - %s", file_name, error_msg[:300])
            return False, f"下载异常：{error_msg[:200]}", stats

        # 验证下载结果
        if not temp_path.exists():
            LOGGER.error("下载后文件不存在：%s", temp_path)
            return False, "下载后文件不存在", stats

        actual_size = temp_path.stat().st_size
        stats["size_bytes"] = actual_size
        
        # 基本完整性检查：文件大小应该 > 0（对于 2.2MB 的 JPG，应该 > 1MB）
        if actual_size == 0:
            safe_unlink(temp_path)
            LOGGER.error("下载文件为空：%s", file_name)
            return False, "下载文件为空", stats
        
        # 对于 JPG 文件，检查最小合理大小（至少应该 > 100KB）
        if actual_size < 100 * 1024:
            LOGGER.warning("文件大小异常小：%s（%d 字节），可能不完整", file_name, actual_size)

        # 原子替换
        temp_path.replace(local_path)
        total_time = time.time() - stats["start_time"]
        speed_mbps = (actual_size / 1024 / 1024) / download_time if download_time > 0 else 0

        LOGGER.info(
            "下载成功：%s | 大小=%d 字节 | 耗时=%.2f 秒 | 速度=%.2f MB/s",
            file_name, actual_size, total_time, speed_mbps
        )

        return True, f"下载成功（{actual_size} 字节，{total_time:.2f}秒，{speed_mbps:.2f} MB/s）", stats


# ===================== 主执行函数 =====================
def main():
    # 获取当前代码文件所在目录的绝对路径（修复相对路径问题）
    try:
        CURRENT_DIR = Path(__file__).parent.resolve()
    except NameError:
        # 如果 __file__ 未定义（如交互式环境），使用当前工作目录
        CURRENT_DIR = Path.cwd()
    
    global CONFIG_FILE
    if not os.path.isabs(CONFIG_FILE):
        CONFIG_FILE = str(CURRENT_DIR / CONFIG_FILE)

    # 读取并验证图片名称列表
    try:
        DOWNLOAD_FILE_NAMES = read_and_validate_image_names(IMAGE_NAMES_FILE)
    except Exception as exc:
        LOGGER.error("读取图片名称文件失败：%s", exc)
        sys.exit(1)

    # 验证配置
    if not DOWNLOAD_FILE_NAMES:
        LOGGER.error("错误：未找到有效文件名！")
        sys.exit(1)

    # 加载 HDFS 配置
    try:
        cfg = HDFSConfig.from_ini(CONFIG_FILE)
    except Exception as exc:
        LOGGER.error("加载 HDFS 配置失败：%s", exc)
        sys.exit(1)

    # 初始化客户端和服务
    client_mgr = HDFSClientManager(cfg)
    service = DownloadService(client_mgr, cfg)

    # 执行批量下载
    success_count = 0
    failed_count = 0
    total_files = len(DOWNLOAD_FILE_NAMES)

    LOGGER.info("=" * 60)
    LOGGER.info(f"开始下载任务：总计 {total_files} 个文件")
    LOGGER.info(f"本地输出目录：{LOCAL_OUTPUT_DIR}")
    LOGGER.info(f"是否覆盖已存在文件：{OVERWRITE_EXISTING}")
    LOGGER.info("=" * 60)

    for file_name in DOWNLOAD_FILE_NAMES:
        file_name = file_name.strip()
        if not file_name:
            LOGGER.warning("跳过空文件名")
            continue

        success, message, stats = service.download_single(
            file_name=file_name,
            dest_dir=LOCAL_OUTPUT_DIR,
            overwrite=OVERWRITE_EXISTING,
        )
        if success:
            success_count += 1
        else:
            failed_count += 1
            LOGGER.error("[失败] %s: %s", file_name, message)
        LOGGER.info("-" * 40)

    # 最终统计
    LOGGER.info("=" * 60)
    LOGGER.info("下载任务完成！")
    LOGGER.info(f"总计：{total_files} 个 | 成功：{success_count} 个 | 失败：{failed_count} 个")
    LOGGER.info("=" * 60)

    sys.exit(0 if failed_count == 0 else 1)


if __name__ == "__main__":
    main()