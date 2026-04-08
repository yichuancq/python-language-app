# ==================== 前置依赖校验 ====================
try:
    import requests
except ImportError:
    print("❌ 未安装requests库，请执行：pip install requests")
    input("按回车键退出...")
    exit(1)

import os
import json
import logging
import shutil
from urllib.parse import urlparse
from tkinter import (
    Tk, Frame, Label, Entry, Button, Scrollbar,
    StringVar, IntVar, filedialog, messagebox, ttk
)
from tkinter.constants import END, RIGHT, Y, BOTH, LEFT, TOP, X, BOTTOM
from threading import Thread
import time
import stat

# ==================== 全局配置 ====================
# WebHDFS配置
WEBHDFS_BASE_URL = "http://10.10.10.test:14000/webhdfs/v1/mnt/photo"
HDFS_USER = "hadoop"
# 路径记忆配置
CONFIG_FILE = "upload_config.json"
# 日志配置
LOG_FILE = "upload.log"
# 备份目录（相对于选中的图片目录）
BAK_DIR_NAME = "bak"
# 上传成功记录文件
TRANSFER_RECORD = "transfer.txt"

# ==================== 日志初始化 ====================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler()
    ]
)

# ==================== 工具函数 ====================
def format_file_size(size_bytes):
    """格式化文件大小（字节转KB/MB）"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.2f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.2f} MB"

def write_transfer_record(file_name):
    """将成功上传的文件名写入transfer.txt"""
    try:
        # 追加模式，避免覆盖已有记录
        with open(TRANSFER_RECORD, "a", encoding="utf-8") as f:
            f.write(f"{file_name}\n")
        logging.info(f"已记录上传成功文件到transfer.txt: {file_name}")
    except Exception as e:
        logging.error(f"写入transfer.txt失败: {file_name}, {e}")
        messagebox.warning("警告", f"记录上传文件失败: {e}")

# ==================== WebHDFS上传核心函数 ====================
def upload_single_image(local_img_path, hdfs_img_name, overwrite=True):
    """
    单张图片上传到HDFS（核心上传逻辑）
    :param local_img_path: 本地图片路径
    :param hdfs_img_name: HDFS保存的文件名
    :param overwrite: 是否覆盖
    :return: (是否成功, 错误信息)
    """
    # 前置校验
    if not os.path.exists(local_img_path):
        err_msg = f"本地文件不存在: {local_img_path}"
        logging.error(err_msg)
        return False, err_msg
    local_file_size = os.path.getsize(local_img_path)
    if local_file_size == 0:
        err_msg = f"本地文件为空: {local_img_path}"
        logging.error(err_msg)
        return False, err_msg

    # 初始化Session（禁用重试和自动重定向）
    session = requests.Session()
    session.mount('http://', requests.adapters.HTTPAdapter(max_retries=0))
    session.mount('https://', requests.adapters.HTTPAdapter(max_retries=0))
    headers = {
        "Content-Type": "application/octet-stream",
        "Accept": "*/*",
        "Connection": "close"
    }

    try:
        # Step1: 发起CREATE请求获取上传地址
        create_url = f"{WEBHDFS_BASE_URL}/{hdfs_img_name}"
        create_params = {
            "op": "CREATE",
            "user.name": HDFS_USER,
            "overwrite": "true" if overwrite else "false",
            "noredirect": "true"
        }
        create_resp = session.put(
            create_url, params=create_params, headers=headers,
            data=b"", timeout=30, allow_redirects=False
        )

        # 解析上传地址
        upload_url = None
        if create_resp.status_code == 307:
            if "Location" not in create_resp.headers:
                err_msg = f"CREATE响应无Location头: {create_resp.status_code}"
                logging.error(err_msg)
                return False, err_msg
            upload_url = create_resp.headers["Location"]
            parsed_url = urlparse(upload_url)
            if not parsed_url.netloc:
                err_msg = f"无效的Location地址: {upload_url}"
                logging.error(err_msg)
                return False, err_msg
        elif create_resp.status_code == 201:
            logging.info(f"图片已存在且覆盖成功: {hdfs_img_name}")
            return True, "上传成功（直接创建）"
        else:
            err_msg = f"获取上传地址失败: {create_resp.status_code}, {create_resp.text[:500]}"
            logging.error(err_msg)
            return False, err_msg

        # Step2: 分块上传文件
        chunk_size = 1024 * 1024  # 1MB分块
        with open(local_img_path, "rb") as f:
            upload_resp = session.put(
                upload_url,
                data=iter(lambda: f.read(chunk_size), b""),
                headers=headers, timeout=60, allow_redirects=False
            )

        # Step3: 校验上传结果
        if upload_resp.status_code == 201:
            # 校验HDFS文件大小
            check_url = f"{WEBHDFS_BASE_URL}/{hdfs_img_name}"
            check_params = {"op": "GETFILESTATUS", "user.name": HDFS_USER}
            check_resp = session.get(check_url, params=check_params, timeout=30)
            if check_resp.status_code == 200:
                check_data = check_resp.json()
                hdfs_file_size = check_data.get("FileStatus", {}).get("length", 0)
                if hdfs_file_size == local_file_size:
                    logging.info(f"上传成功: {local_img_path} -> {hdfs_img_name} (大小: {hdfs_file_size}字节)")
                    return True, f"上传成功（大小: {hdfs_file_size}字节）"
                else:
                    err_msg = f"文件大小不匹配: 本地{local_file_size}字节 vs HDFS{hdfs_file_size}字节"
                    logging.error(err_msg)
                    return False, err_msg
            else:
                logging.warning(f"上传成功但无法校验大小: {hdfs_img_name}")
                return True, "上传成功（未校验大小）"
        else:
            err_msg = f"上传失败: {upload_resp.status_code}, {upload_resp.text[:500]}"
            logging.error(err_msg)
            return False, err_msg

    except Exception as e:
        err_msg = f"上传异常: {str(e)}"
        logging.error(err_msg)
        return False, err_msg

# ==================== 批量上传逻辑 ====================
class ImageUploaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("HDFS图片批量上传工具")
        self.root.geometry("1000x700")
        self.root.resizable(True, True)

        # 初始化变量
        self.img_dir = StringVar()  # 图片目录
        self.total_count = IntVar(value=0)  # 总图片数
        self.current_count = IntVar(value=0)  # 当前上传数
        self.upload_progress = IntVar(value=0)  # 上传进度(%)
        self.img_data = []  # 图片详细数据: [(文件名, 大小, 路径, 状态), ...]
        self.is_uploading = False  # 是否正在上传

        # 加载配置（记忆上次路径）
        self.load_config()

        # 创建UI界面
        self.create_ui()

    def load_config(self):
        """加载配置文件（记忆路径）"""
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    config = json.load(f)
                    self.img_dir.set(config.get("last_dir", ""))
                    # 自动加载上次路径的图片列表
                    if self.img_dir.get() and os.path.exists(self.img_dir.get()):
                        self.load_img_list(self.img_dir.get())
            except Exception as e:
                logging.warning(f"加载配置失败: {e}")

    def save_config(self):
        """保存配置文件（记忆路径）"""
        try:
            config = {"last_dir": self.img_dir.get()}
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logging.warning(f"保存配置失败: {e}")

    def create_ui(self):
        """创建UI界面"""
        # 1. 路径选择区域
        frame_path = Frame(self.root)
        frame_path.pack(fill=X, padx=10, pady=10)

        Label(frame_path, text="图片目录:").pack(side=LEFT, padx=5)
        Entry(frame_path, textvariable=self.img_dir, width=70).pack(side=LEFT, padx=5)
        Button(frame_path, text="选择目录", command=self.select_dir).pack(side=LEFT, padx=5)

        # 2. 进度显示区域
        frame_progress = Frame(self.root)
        frame_progress.pack(fill=X, padx=10, pady=5)

        # 数量显示: x/n
        Label(frame_progress, text="上传进度:").pack(side=LEFT, padx=5)
        self.label_count = Label(frame_progress, text="0/0")
        self.label_count.pack(side=LEFT, padx=5)

        # 进度条
        self.progress_bar = ttk.Progressbar(
            frame_progress, variable=self.upload_progress, maximum=100
        )
        self.progress_bar.pack(side=LEFT, fill=X, expand=True, padx=10)

        # 百分比显示
        self.label_percent = Label(frame_progress, text="0%")
        self.label_percent.pack(side=LEFT, padx=5)

        # 3. 图片表格区域
        frame_table = Frame(self.root)
        frame_table.pack(fill=BOTH, expand=True, padx=10, pady=5)

        # 创建表格
        self.tree = ttk.Treeview(frame_table, columns=("name", "size", "path", "status"), show="headings")
        # 设置列标题
        self.tree.heading("name", text="图片名称")
        self.tree.heading("size", text="文件大小")
        self.tree.heading("path", text="绝对路径")
        self.tree.heading("status", text="上传状态")
        # 设置列宽度
        self.tree.column("name", width=200)
        self.tree.column("size", width=100, anchor="center")
        self.tree.column("path", width=500)
        self.tree.column("status", width=100, anchor="center")

        # 滚动条
        scroll_y = Scrollbar(frame_table, orient="vertical", command=self.tree.yview)
        scroll_y.pack(side=RIGHT, fill=Y)
        self.tree.configure(yscrollcommand=scroll_y.set)
        self.tree.pack(fill=BOTH, expand=True)

        # 4. 操作按钮区域
        frame_btn = Frame(self.root)
        frame_btn.pack(fill=X, padx=10, pady=10)

        self.btn_upload = Button(
            frame_btn, text="开始上传", command=self.start_upload, width=15
        )
        self.btn_upload.pack(side=LEFT, padx=10)

        Button(
            frame_btn, text="清空列表", command=self.clear_list, width=15
        ).pack(side=LEFT, padx=10)

        Button(
            frame_btn, text="退出", command=self.root.quit, width=15
        ).pack(side=LEFT, padx=10)

        # 初始化状态
        self.update_count_label()
        self.update_percent_label()

    def select_dir(self):
        """选择图片目录"""
        if self.is_uploading:
            messagebox.showwarning("提示", "正在上传中，无法选择目录！")
            return

        dir_path = filedialog.askdirectory(title="选择图片目录")
        if dir_path:
            self.img_dir.set(dir_path)
            self.save_config()  # 保存路径
            self.load_img_list(dir_path)  # 加载图片列表

    def load_img_list(self, dir_path):
        """加载指定目录下的图片文件（带详细信息）"""
        self.clear_list()
        img_ext = (".jpg", ".jpeg", ".png", ".bmp", ".gif")
        try:
            for file_name in os.listdir(dir_path):
                if file_name.lower().endswith(img_ext):
                    file_path = os.path.join(dir_path, file_name)
                    file_size = os.path.getsize(file_path)
                    # 存储图片详细数据
                    self.img_data.append({
                        "name": file_name,
                        "size": file_size,
                        "path": file_path,
                        "status": "待上传"
                    })
                    # 插入表格
                    self.tree.insert("", END, values=(
                        file_name,
                        format_file_size(file_size),
                        file_path,
                        "待上传"
                    ))
            self.total_count.set(len(self.img_data))
            self.update_count_label()
            logging.info(f"加载目录 {dir_path} 下的图片，共 {len(self.img_data)} 张")
        except Exception as e:
            messagebox.showerror("错误", f"加载图片列表失败: {e}")
            logging.error(f"加载图片列表失败: {e}")

    def clear_list(self):
        """清空图片列表和表格"""
        if self.is_uploading:
            messagebox.showwarning("提示", "正在上传中，无法清空列表！")
            return

        self.img_data.clear()
        # 清空表格
        for item in self.tree.get_children():
            self.tree.delete(item)
        # 重置计数和进度
        self.total_count.set(0)
        self.current_count.set(0)
        self.upload_progress.set(0)
        self.update_count_label()
        self.update_percent_label()

    def update_count_label(self):
        """更新数量显示标签"""
        self.label_count.config(text=f"{self.current_count.get()}/{self.total_count.get()}")

    def update_percent_label(self):
        """更新百分比标签"""
        self.label_percent.config(text=f"{self.upload_progress.get()}%")

    def update_upload_status(self, index, status):
        """更新表格中指定行的上传状态"""
        try:
            # 获取表格行ID
            item_id = self.tree.get_children()[index]
            # 获取该行原有数据
            old_values = self.tree.item(item_id, "values")
            # 更新状态列
            new_values = (old_values[0], old_values[1], old_values[2], status)
            self.tree.item(item_id, values=new_values)
            # 更新内存中的状态
            self.img_data[index]["status"] = status
            # 强制刷新UI
            self.root.update_idletasks()
        except IndexError:
            logging.warning(f"更新状态失败: 索引{index}超出范围")
        except Exception as e:
            logging.error(f"更新状态失败: {e}")

    def move_to_bak(self, file_path):
        """将成功上传的文件移动到bak目录"""
        try:
            dir_path = os.path.dirname(file_path)
            bak_dir = os.path.join(dir_path, BAK_DIR_NAME)
            if not os.path.exists(bak_dir):
                os.makedirs(bak_dir)
            # 移动文件
            shutil.move(file_path, os.path.join(bak_dir, os.path.basename(file_path)))
            logging.info(f"文件已移动到备份目录: {file_path} -> {bak_dir}")
        except Exception as e:
            logging.error(f"移动文件到备份目录失败: {file_path}, {e}")
            messagebox.warning("警告", f"移动文件失败: {e}")

    def upload_worker(self):
        """上传线程（避免UI卡死）"""
        self.is_uploading = True
        self.btn_upload.config(text="上传中...", state="disabled")
        total = self.total_count.get()
        if total == 0:
            messagebox.showinfo("提示", "没有待上传的图片！")
            self.is_uploading = False
            self.btn_upload.config(text="开始上传", state="normal")
            return

        # 遍历上传
        success_count = 0
        for idx, img_info in enumerate(self.img_data):
            if not self.is_uploading:  # 支持中断
                break

            file_path = img_info["path"]
            file_name = img_info["name"]
            
            # 更新状态为"上传中"
            self.update_upload_status(idx, "上传中")
            
            # 执行上传
            success, msg = upload_single_image(file_path, file_name)
            
            # 更新计数
            self.current_count.set(idx + 1)
            # 更新进度
            percent = int((idx + 1) / total * 100)
            self.upload_progress.set(percent)
            # 更新UI计数和百分比
            self.update_count_label()
            self.update_percent_label()

            if success:
                success_count += 1
                # 更新状态为"上传成功"
                self.update_upload_status(idx, "上传成功")
                # 移动到备份目录
                self.move_to_bak(file_path)
                # 记录到transfer.txt
                write_transfer_record(file_name)
                logging.info(f"第{idx+1}张上传成功: {file_name} - {msg}")
            else:
                # 更新状态为"上传失败"
                self.update_upload_status(idx, f"失败: {msg[:20]}")
                logging.error(f"第{idx+1}张上传失败: {file_name} - {msg}")

        # 上传完成
        self.is_uploading = False
        self.btn_upload.config(text="开始上传", state="normal")
        messagebox.showinfo("完成", f"批量上传结束！成功: {success_count} / 总: {total}")
        logging.info(f"批量上传结束，成功 {success_count} 张，总计 {total} 张")

    def start_upload(self):
        """开始批量上传（启动线程）"""
        if self.is_uploading:
            return

        if not self.img_data:
            messagebox.showwarning("提示", "请先选择图片目录并加载图片！")
            return

        # 重置计数和进度
        self.current_count.set(0)
        self.upload_progress.set(0)
        self.update_count_label()
        self.update_percent_label()

        # 启动上传线程
        upload_thread = Thread(target=self.upload_worker, daemon=True)
        upload_thread.start()

# ==================== 程序入口 ====================
if __name__ == "__main__":
    root = Tk()
    app = ImageUploaderApp(root)
    root.mainloop()