import requests
import os
from PIL import Image
from io import BytesIO
from urllib.parse import urlparse, parse_qs

# 禁用requests的默认重试和重定向，避免干扰WebHDFS流程
requests.packages.urllib3.disable_warnings()
SESSION = requests.Session()
SESSION.mount('http://', requests.adapters.HTTPAdapter(max_retries=0))
SESSION.mount('https://', requests.adapters.HTTPAdapter(max_retries=0))


def download_image_from_hdfs(hdfs_img_name,
                             local_save_path,
                             webhdfs_base_url="http://10.10.10.test:14000/webhdfs/v1/mnt/photo",
                             user_name="hadoop"):
    """
    从HDFS下载图片到本地（基于WebHDFS协议）
    :param hdfs_img_name: HDFS中的图片文件名（如：20251129-ZH9997-B30CL.jpg）
    :param local_save_path: 本地保存路径（如：./downloaded.jpg）
    :param webhdfs_base_url: WebHDFS基础路径（无需包含文件名）
    :param user_name: HDFS认证用户名
    :return: 下载成功返回True，失败返回False
    """
    try:
        # 构造下载URL和参数
        download_url = f"{webhdfs_base_url}/{hdfs_img_name}"
        download_params = {"op": "OPEN", "user.name": user_name}

        # 发送下载请求（禁用自动重定向，WebHDFS OPEN可能返回307）
        resp = SESSION.get(
            download_url,
            params=download_params,
            timeout=30,
            allow_redirects=False
        )

        # 处理307重定向（OPEN操作标准流程）
        if resp.status_code == 307:
            download_url = resp.headers["Location"]
            resp = SESSION.get(download_url, timeout=30)

        if resp.status_code != 200:
            print(f"❌ 下载失败：状态码={resp.status_code}，响应={resp.text[:500]}")
            return False

        # 校验响应是否为有效图片
        if len(resp.content) < 10:  # 排除空响应
            print(f"❌ 下载失败：响应内容为空（大小={len(resp.content)}字节）")
            return False

        # 解析并保存图片
        img = Image.open(BytesIO(resp.content))
        img.save(local_save_path)
        print(f"✅ 图片下载成功！本地路径：{local_save_path}（大小={os.path.getsize(local_save_path)}字节）")
        return True

    except requests.exceptions.Timeout:
        print(f"❌ 下载超时：连接HDFS超过30秒未响应")
        return False
    except requests.exceptions.ConnectionError:
        print(f"❌ 下载失败：无法连接到WebHDFS服务（{webhdfs_base_url}）")
        return False
    except Exception as e:
        print(f"❌ 下载异常：{str(e)}")
        return False


def upload_image_to_hdfs(local_img_path,
                         hdfs_img_name,
                         webhdfs_base_url="http://10.10.10.test:14000/webhdfs/v1/mnt/photo",
                         user_name="hadoop",
                         overwrite=True):
    """
    从本地上传图片到HDFS（修复空文件问题，增强校验）
    :param local_img_path: 本地图片路径
    :param hdfs_img_name: HDFS中保存的文件名
    :param webhdfs_base_url: WebHDFS基础路径
    :param user_name: HDFS认证用户名
    :param overwrite: 是否覆盖HDFS中同名文件
    :return: 上传成功返回True，失败返回False
    """
    # 1. 前置校验：本地文件存在且非空
    if not os.path.exists(local_img_path):
        print(f"❌ 上传失败：本地图片文件不存在（{local_img_path}）")
        return False
    local_file_size = os.path.getsize(local_img_path)
    if local_file_size == 0:
        print(f"❌ 上传失败：本地图片文件为空（{local_img_path}）")
        return False

    # 2. 核心请求头：仅保留必要的二进制流标识
    headers = {
        "Content-Type": "application/octet-stream",
        "Accept": "*/*",
        "Connection": "close"  # 上传完成后关闭连接，避免长连接导致的问题
    }

    try:
        # Step1：发起CREATE请求（空PUT，获取上传地址）
        create_url = f"{webhdfs_base_url}/{hdfs_img_name}"
        create_params = {
            "op": "CREATE",
            "user.name": user_name,
            "overwrite": "true" if overwrite else "false",
            "noredirect": "true"  # 强制手动处理重定向
        }

        # 关键：CREATE阶段仅发起空PUT，不带任何请求体
        create_resp = SESSION.put(
            create_url,
            params=create_params,
            headers=headers,
            data=b"",  # 显式传空字节，避免requests默认行为
            timeout=30,
            allow_redirects=False  # 禁用自动重定向
        )

        # Step2：解析CREATE响应，获取有效上传地址
        upload_url = None
        if create_resp.status_code == 307:
            # 校验Location头是否存在且有效
            if "Location" not in create_resp.headers:
                print(f"❌ 上传失败：CREATE响应无Location头（状态码={create_resp.status_code}）")
                return False
            upload_url = create_resp.headers["Location"]
            # 校验上传地址格式（必须包含DataNode地址和端口）
            parsed_url = urlparse(upload_url)
            if not parsed_url.netloc:
                print(f"❌ 上传失败：无效的Location地址（{upload_url}）")
                return False
        elif create_resp.status_code == 201:
            print(f"✅ 图片上传成功！HDFS路径：{create_url}")
            return True
        else:
            print(f"❌ 获取上传地址失败：状态码={create_resp.status_code}，响应={create_resp.text[:500]}")
            return False

        # Step3：读取本地文件并上传到DataNode（核心：确保二进制数据完整传输）
        with open(local_img_path, "rb") as f:
            # 分块上传（避免大文件内存溢出，同时确保数据完整性）
            chunk_size = 1024 * 1024  # 1MB分块
            upload_resp = SESSION.put(
                upload_url,
                data=iter(lambda: f.read(chunk_size), b""),  # 分块读取
                headers=headers,
                timeout=60,
                allow_redirects=False
            )

        # Step4：校验上传结果（201=成功，同时校验响应体）
        if upload_resp.status_code == 201:
            # 额外校验：查询HDFS文件大小，确认非空
            check_url = f"{webhdfs_base_url}/{hdfs_img_name}"
            check_params = {"op": "GETFILESTATUS", "user.name": user_name}
            check_resp = SESSION.get(check_url, params=check_params, timeout=30)
            if check_resp.status_code == 200:
                check_data = check_resp.json()
                hdfs_file_size = check_data.get("FileStatus", {}).get("length", 0)
                if hdfs_file_size == local_file_size:
                    print(f"✅ 图片上传成功！HDFS路径：{create_url}（大小={hdfs_file_size}字节）")
                    return True
                else:
                    print(f"⚠️ 上传警告：文件已创建但大小不匹配（本地={local_file_size}字节，HDFS={hdfs_file_size}字节）")
                    return False
            else:
                print(f"✅ 图片上传成功（状态码201），但无法校验HDFS文件大小（GETFILESTATUS失败：{check_resp.status_code}）")
                return True
        else:
            print(f"❌ 上传失败：状态码={upload_resp.status_code}，响应={upload_resp.text[:500]}")
            return False

    except KeyError as e:
        print(f"❌ 上传失败：响应头缺失关键字段（{e}）")
        return False
    except requests.exceptions.Timeout:
        print(f"❌ 上传超时：连接HDFS超过60秒未响应")
        return False
    except requests.exceptions.ConnectionError:
        print(f"❌ 上传失败：无法连接到WebHDFS服务（{webhdfs_base_url}）")
        return False
    except Exception as e:
        print(f"❌ 上传异常：{str(e)}")
        return False


# ---------------------- 测试用例 ----------------------
if __name__ == "__main__":
    # 配置参数
    HDFS_IMG_NAME = "20251209-MU6832-6716.jpg"
    LOCAL_SAVE_PATH = "downloaded22.jpg"
    HDFS_UPLOAD_NAME = f"UPLOAD_{HDFS_IMG_NAME}"

    # 示例1：下载图片
    print("===== 执行下载操作 =====")
    download_success = download_image_from_hdfs(
        hdfs_img_name=HDFS_IMG_NAME,
        local_save_path=LOCAL_SAVE_PATH
    )

    # 示例2：上传图片
    print("\n===== 执行上传操作 =====")
    upload_success = False
    if download_success:
        upload_success = upload_image_to_hdfs(
            local_img_path=LOCAL_SAVE_PATH,
            hdfs_img_name=HDFS_UPLOAD_NAME,
            overwrite=True
        )
    else:
        # 直接上传指定本地文件
        local_test_img = "D:\\guanhua\\test\\cdimg\\20251210-MU9742-5815.jpg"
        upload_success = upload_image_to_hdfs(
            local_img_path=local_test_img,
            hdfs_img_name="20251210-MU9742-5815.jpg"
        )

    # 结果汇总
    # local_img_path="D:\\guanhua\\test\\cdimg\\20251210-MU9742-5815.jpg",  # 替换为实际本地图片路径
    # hdfs_img_name="20251210-MU9742-5815.jpg"
    # 20251210-MU9742-5815.jpg
    print("\n===== 操作结果 =====")
    print(f"下载状态：{'成功' if download_success else '失败'}")
    print(f"上传状态：{'成功' if upload_success else '失败'}")