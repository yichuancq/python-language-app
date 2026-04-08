# -*- coding: utf-8 -*-
"""
HDFS 图片文件下载工具（只读操作）
针对 2.2MB JPG 文件的快速准确下载优化

优化方案：
1. 跳过预查询（stat）：直接使用 client.download()，减少一次网络请求
2. client.download() 内部会自动处理文件存在性检查和完整性保证
3. 如果文件不存在，download 会抛出 404 错误，直接捕获处理
4. 下载后只做基本完整性检查（文件大小 > 0，JPG 应该 > 100KB）
5. 使用临时文件 + 原子替换，确保下载过程的原子性
"""

import argparse
import logging
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

import configparser
from hdfs import InsecureClient
from requests.exceptions import ConnectionError, HTTPError, RequestException

# ===================== 全局配置 =====================
CONFIG_FILE = os.environ.get("HDFS_CONFIG", r"D:\python-language-app\hdfs\hdfs_config.ini")
LOG_FILE = os.environ.get("HDFS_LOG", "hdfs_download.log")

# 网络与传输（针对 2.2MB 文件优化）
REQUEST_TIMEOUT = int(os.environ.get("HDFS_TIMEOUT", 120))  # 2.2MB 文件，120秒超时
MAX_RETRIES = int(os.environ.get("HDFS_RETRIES", 5))  # 重试次数
INITIAL_RETRY_DELAY = float(os.environ.get("HDFS_RETRY_DELAY", 2))
RETRY_BACKOFF = float(os.environ.get("HDFS_BACKOFF", 1.5))
DOWNLOAD_CHUNK_SIZE = int(os.environ.get("HDFS_CHUNK_BYTES", 4 * 1024 * 1024))  # 4MB 块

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
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(formatter)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger


LOGGER = setup_logger()


# ===================== 通用工具 =====================
def retryable(action_desc: str, max_retries: int = MAX_RETRIES):
    """装饰器：对不可靠操作提供重试。"""

    def decorator(func):
        def wrapper(*args, **kwargs):
            attempt = 1
            delay = INITIAL_RETRY_DELAY
            while True:
                try:
                    return func(*args, **kwargs)
                except (HTTPError, ConnectionError, RequestException, OSError) as exc:
                    if attempt >= max_retries:
                        LOGGER.error("%s 失败（第 %s 次，放弃）：%s", action_desc, attempt, exc)
                        raise
                    LOGGER.warning(
                        "%s 失败（第 %s 次），%.1f 秒后重试：%s",
                        action_desc,
                        attempt,
                        delay,
                        exc,
                    )
                    time.sleep(delay)
                    attempt += 1
                    delay *= RETRY_BACKOFF

        return wrapper

    return decorator


# ===================== 配置数据结构 =====================
@dataclass
class HDFSConfig:
    hdp_url: str
    hdp_user: str
    hdp_dest: str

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


# ===================== HDFS 客户端层 =====================
class HDFSClientManager:
    def __init__(self, cfg: HDFSConfig):
        self._cfg = cfg
        self._client = InsecureClient(
            url=cfg.hdp_url,
            user=cfg.hdp_user,
            root="/webhdfs/v1",
        )
        self._verify_connection()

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
        local_dir.mkdir(parents=True, exist_ok=True)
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
        # client.download() 内部会处理文件存在性检查，如果文件不存在会抛出 404
        LOGGER.info("开始下载：%s -> %s", hdfs_path, temp_path)
        download_start = time.time()

        @retryable(f"下载 {file_name}", max_retries=MAX_RETRIES)
        def _do_download():
            self.client_mgr.client.download(
                hdfs_path,
                str(temp_path),
                overwrite=True,
                n_threads=1,
                temp_dir=str(local_dir),
                chunk_size=DOWNLOAD_CHUNK_SIZE,
                timeout=REQUEST_TIMEOUT,
            )

        try:
            _do_download()
            download_time = time.time() - download_start
            stats["download_time"] = download_time
        except HTTPError as exc:
            # 处理文件不存在的情况
            temp_path.unlink(missing_ok=True)
            if exc.response is not None and exc.response.status_code == 404:
                LOGGER.error("文件不存在：%s", hdfs_path)
                return False, "HDFS 未找到文件", stats
            LOGGER.error("下载失败（HTTP错误）：%s - %s", file_name, exc)
            return False, f"下载失败：{str(exc)}", stats
        except Exception as exc:
            temp_path.unlink(missing_ok=True)
            LOGGER.error("下载失败：%s - %s", file_name, exc)
            return False, f"下载异常：{str(exc)}", stats

        # 验证下载结果
        if not temp_path.exists():
            LOGGER.error("下载后文件不存在：%s", temp_path)
            return False, "下载后文件不存在", stats

        actual_size = temp_path.stat().st_size
        stats["size_bytes"] = actual_size
        
        # 基本完整性检查：文件大小应该 > 0（对于 2.2MB 的 JPG，应该 > 1MB）
        if actual_size == 0:
            temp_path.unlink(missing_ok=True)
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


# ===================== CLI 层 =====================
def load_file_list(file_path: str) -> List[str]:
    """从文件读取文件名列表（每行一个文件名）"""
    file_list = []
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                file_list.append(line)
    return file_list


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="HDFS 图片文件下载工具（只读操作）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  # 下载单个文件
  python hdfsdownV1.py IMG001.jpg --output ./downloads

  # 下载多个文件
  python hdfsdownV1.py IMG001.jpg IMG002.jpg --output ./downloads

  # 从文件列表下载
  python hdfsdownV1.py --file-list files.txt --output ./downloads
        """,
    )

    parser.add_argument(
        "--file-list",
        type=str,
        help="包含文件名的文本文件（每行一个文件名，支持 # 注释）",
    )
    parser.add_argument(
        "file_names",
        nargs="*",
        help="要下载的文件名（可指定多个）",
    )
    parser.add_argument(
        "--output",
        default="downloaded_images",
        help="本地保存目录（默认：downloaded_images）",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="已存在时覆盖（默认：跳过已存在的文件）",
    )

    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None):
    args = parse_args(argv)

    # 加载文件列表
    if args.file_list:
        if not os.path.exists(args.file_list):
            LOGGER.error("文件列表不存在：%s", args.file_list)
            sys.exit(1)
        file_names = load_file_list(args.file_list)
        LOGGER.info("从文件列表加载：%d 个文件", len(file_names))
    elif args.file_names:
        file_names = args.file_names
    else:
        LOGGER.error("请指定 --file-list 或直接提供文件名")
        parser = argparse.ArgumentParser()
        parser.print_help()
        sys.exit(1)

    if not file_names:
        LOGGER.error("没有要下载的文件")
        sys.exit(1)

    # 加载配置
    try:
        cfg = HDFSConfig.from_ini(CONFIG_FILE)
    except Exception as exc:
        LOGGER.error("加载配置失败：%s", exc)
        sys.exit(1)

    # 执行下载
    client_mgr = HDFSClientManager(cfg)
    service = DownloadService(client_mgr, cfg)

    success_count = 0
    failed_count = 0

    for file_name in file_names:
        success, message, stats = service.download_single(
            file_name,
            dest_dir=args.output,
            overwrite=args.overwrite,
        )
        if success:
            success_count += 1
        else:
            failed_count += 1
            LOGGER.error("[失败] %s: %s", file_name, message)

    # 最终统计
    LOGGER.info("=" * 60)
    LOGGER.info("下载完成：总计=%d，成功=%d，失败=%d", 
               len(file_names), success_count, failed_count)
    LOGGER.info("=" * 60)

    sys.exit(0 if failed_count == 0 else 1)


if __name__ == "__main__":
    main()
