import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import re
import os
from PIL import Image, ImageTk

class BinaryToImageRestorer:
    def __init__(self, root):
        self.root = root
        self.root.title("二进制字符串文本 → 图片还原工具（一键还原）")
        self.root.geometry("900x700")
        
        # 初始化变量
        self.binary_txt_path = None  # 选中的二进制文本文件路径
        self.restored_img_path = None  # 还原后的图片路径
        self.preview_img = None  # 预览图片对象
        self.total_lines = 0  # 文本文件总行数（用于计算进度）
        
        # 创建UI组件
        self._create_widgets()
    
    def _create_widgets(self):
        # 1. 顶部操作区（合并为单个一键还原按钮）
        top_frame = ttk.Frame(self.root, padding="10")
        top_frame.pack(fill=tk.X)
        
        # 一键还原按钮（核心操作按钮）
        self.onekey_btn = ttk.Button(
            top_frame, text="选择二进制文件并一键还原图片", 
            command=self.onekey_restore,  # 绑定一键还原函数
            style="Accent.TButton"  # 突出显示按钮
        )
        self.onekey_btn.pack(side=tk.LEFT, padx=5, pady=5)
        
        # 状态提示标签
        self.status_label = ttk.Label(
            top_frame, text="状态：等待选择文件", foreground="#666666"
        )
        self.status_label.pack(side=tk.LEFT, padx=20)
        
        # 2. 进度条区域
        progress_frame = ttk.Frame(self.root, padding="0 0 10 10")
        progress_frame.pack(fill=tk.X, padx=10)
        
        # 进度标签
        self.progress_label = ttk.Label(progress_frame, text="进度：0%")
        self.progress_label.pack(side=tk.LEFT)
        
        # 进度条（0-100）
        self.progress_bar = ttk.Progressbar(
            progress_frame,
            orient=tk.HORIZONTAL,
            length=800,
            mode='determinate'
        )
        self.progress_bar.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        
        # 3. 中间显示区
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 左侧：解析信息显示框
        info_frame = ttk.LabelFrame(main_frame, text="解析&还原日志", padding="5")
        info_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        # 解析信息文本框（带滚动条）
        info_scroll = ttk.Scrollbar(info_frame)
        info_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.info_text = tk.Text(
            info_frame, 
            font=("Consolas", 9),
            wrap=tk.WORD,
            yscrollcommand=info_scroll.set
        )
        self.info_text.pack(fill=tk.BOTH, expand=True)
        info_scroll.config(command=self.info_text.yview)
        
        # 文本标签样式配置
        self.info_text.tag_configure("info", foreground="#0066cc")    # 普通信息-蓝色
        self.info_text.tag_configure("success", foreground="#008000") # 成功-绿色
        self.info_text.tag_configure("warning", foreground="#ff8800") # 警告-橙色
        self.info_text.tag_configure("error", foreground="#ff0000")   # 错误-红色
        self.info_text.tag_configure("progress", foreground="#8800ff")# 进度-紫色
        
        # 右侧：图片预览区
        preview_frame = ttk.LabelFrame(main_frame, text="图片预览", padding="5")
        preview_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5)
        
        # 预览画布（带滚动条）
        preview_canvas = tk.Canvas(preview_frame)
        v_scroll = ttk.Scrollbar(preview_frame, orient=tk.VERTICAL, command=preview_canvas.yview)
        h_scroll = ttk.Scrollbar(preview_frame, orient=tk.HORIZONTAL, command=preview_canvas.xview)
        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        h_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        preview_canvas.pack(fill=tk.BOTH, expand=True)
        preview_canvas.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)
        
        # 预览容器
        self.preview_container = ttk.Frame(preview_canvas)
        preview_canvas.create_window((0, 0), window=self.preview_container, anchor="nw")
        
        # 预览图片标签
        self.preview_label = ttk.Label(self.preview_container, text="还原后图片将显示在此处")
        self.preview_label.pack(pady=20)
        
        # 绑定滚动区域
        self.preview_container.bind("<Configure>", lambda e: preview_canvas.configure(
            scrollregion=preview_canvas.bbox("all")
        ))
    
    def _log(self, text, tag="info"):
        """日志输出（带样式）"""
        self.info_text.insert(tk.END, f"{text}\n", tag)
        self.info_text.see(tk.END)  # 自动滚动到最后一行
        self.root.update_idletasks()  # 实时刷新界面
    
    def _update_progress(self, value, text):
        """更新进度条和进度标签"""
        self.progress_bar['value'] = value
        self.progress_label.config(text=f"进度：{value}% - {text}")
        self.root.update_idletasks()  # 实时刷新
    
    def _reset_state(self):
        """重置所有状态（每次操作前清空）"""
        # 重置进度
        self.progress_bar['value'] = 0
        self.progress_label.config(text="进度：0%")
        # 清空日志
        self.info_text.delete(1.0, tk.END)
        # 重置预览
        self.preview_label.config(text="还原后图片将显示在此处", image="")
        if self.preview_img:
            self.preview_img = None
        # 重置变量
        self.binary_txt_path = None
        self.restored_img_path = None
        self.total_lines = 0
        # 重置状态标签
        self.status_label.config(text="状态：等待选择文件", foreground="#666666")
    
    def _parse_header_info(self):
        """解析二进制文本文件的头部信息"""
        self._log("\n🔍 开始解析文件头部信息...", "progress")
        try:
            with open(self.binary_txt_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
                # 提取头部信息（前4行）
                header_info = []
                for line in lines[:4]:
                    line = line.strip()
                    if line:
                        header_info.append(line)
            # 显示头部信息
            for info in header_info:
                self._log(f"ℹ️ {info}", "info")
            self._log("✅ 头部信息解析完成", "success")
        except Exception as e:
            self._log(f"❌ 解析头部信息失败：{str(e)}", "error")
            raise Exception(f"解析文件头部失败：{str(e)}")
    
    def _parse_binary_string(self):
        """解析二进制字符串文本，转换为字节数据"""
        self._log("\n🔧 开始解析二进制字符串...", "progress")
        self._update_progress(30, "解析二进制字符串")
        
        binary_bytes = []
        total_bytes = 0
        processed_lines = 0
        
        try:
            with open(self.binary_txt_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
                
                # 跳过头部信息（直到遇到分隔线）
                skip_header = True
                for line in lines:
                    processed_lines += 1
                    # 计算当前进度（30%-80% 分配给解析）
                    progress = 30 + int((processed_lines / self.total_lines) * 50)
                    self._update_progress(min(progress, 80), "解析中")
                    
                    line = line.strip()
                    # 找到分隔线后停止跳过
                    if line == "="*80:
                        skip_header = False
                        self._log("📌 找到数据分隔线，开始提取二进制数据", "progress")
                        continue
                    if skip_header:
                        continue
                    
                    # 提取行中的二进制字符串
                    match = re.match(r"\[\d+-\d+\]:\s*(.*)", line)
                    if match:
                        bin_str_part = match.group(1)
                        # 去除空格，按8位分割
                        bin_chars = bin_str_part.replace(" ", "")
                        for i in range(0, len(bin_chars), 8):
                            byte_bin = bin_chars[i:i+8]
                            if len(byte_bin) == 8:
                                byte_val = int(byte_bin, 2)
                                binary_bytes.append(byte_val)
                                total_bytes += 1
            
            # 转换为bytes对象
            binary_data = bytes(binary_bytes)
            self._update_progress(80, "二进制数据解析完成")
            self._log(f"✅ 解析完成：共提取 {total_bytes} 字节数据", "success")
            return binary_data
        except Exception as e:
            self._log(f"❌ 解析二进制数据失败：{str(e)}", "error")
            self._update_progress(0, "解析失败")
            raise Exception(f"解析失败：{str(e)}")
    
    def _preview_restored_image(self):
        """预览还原后的图片"""
        self._log("🔍 开始预览还原后的图片...", "progress")
        try:
            # 打开图片并调整预览尺寸
            img = Image.open(self.restored_img_path)
            self._log(f"📐 图片原始尺寸：{img.width}x{img.height}", "info")
            
            # 缩放预览图（最大宽度/高度500）
            img.thumbnail((500, 500), Image.Resampling.LANCZOS)
            self.preview_img = ImageTk.PhotoImage(img)
            
            # 更新预览标签
            self.preview_label.config(image=self.preview_img, text="")
            self.preview_label.image = self.preview_img  # 保持引用
            self._log("✅ 图片预览成功", "success")
        except Exception as e:
            self.preview_label.config(
                text=f"❌ 预览图片失败：{str(e)}",
                image=""
            )
            self._log(f"⚠️ 预览图片失败：{str(e)}", "warning")
    
    def onekey_restore(self):
        """一键还原主函数：选择文件 → 解析 → 还原 → 预览 全流程"""
        # 第一步：重置状态
        self._reset_state()
        
        # 第二步：选择二进制文本文件
        self._log("📤 请选择要还原的二进制字符串文本文件...", "progress")
        file_path = filedialog.askopenfilename(
            filetypes=[("二进制字符串文本", "*.txt"), ("所有文件", "*.*")],
            title="选择二进制字符串文本文件"
        )
        if not file_path:
            self._log("❌ 用户取消了文件选择", "warning")
            self.status_label.config(text="状态：取消选择", foreground="#ff8800")
            return
        
        self.binary_txt_path = file_path
        self.status_label.config(
            text=f"状态：已选择文件 → {os.path.basename(file_path)}",
            foreground="#008000"
        )
        self._log(f"📁 选中文件：{file_path}", "info")
        
        try:
            # 第三步：读取文件基础信息（进度10%）
            self._update_progress(10, "读取文件信息")
            with open(self.binary_txt_path, "r", encoding="utf-8") as f:
                self.total_lines = len(f.readlines())
            self._log(f"📏 文件总行数：{self.total_lines}", "info")
            
            # 第四步：解析文件头部（进度20%）
            self._parse_header_info()
            self._update_progress(20, "文件头部解析完成")
            
            # 第五步：解析二进制字符串（进度30%-80%）
            binary_data = self._parse_binary_string()
            
            # 第六步：生成保存路径（进度85%）
            self._update_progress(85, "生成图片保存路径")
            txt_filename = os.path.basename(self.binary_txt_path)
            img_filename = re.sub(r"\.txt$", "", txt_filename)
            if not img_filename:
                img_filename = "restored_image.png"
            self.restored_img_path = os.path.join(
                os.path.dirname(self.binary_txt_path),
                img_filename
            )
            self._log(f"\n💾 还原图片保存路径：{self.restored_img_path}", "info")
            
            # 第七步：写入图片文件（进度90%）
            self._update_progress(90, "写入图片数据")
            with open(self.restored_img_path, "wb") as f:
                f.write(binary_data)
            self._log(f"✅ 图片数据写入完成", "success")
            
            # 第八步：预览图片（进度95%）
            self._update_progress(95, "预览还原图片")
            self._preview_restored_image()
            
            # 第九步：完成（进度100%）
            self._update_progress(100, "还原完成")
            self.status_label.config(
                text=f"状态：图片还原成功 → {img_filename}",
                foreground="#0000ff"
            )
            self._log(f"\n🎉 图片还原成功！", "success")
            self._log(f"📁 最终保存路径：{self.restored_img_path}", "success")
            
            # 弹窗提示最终结果
            messagebox.showinfo(
                "一键还原成功",
                f"图片已成功还原！\n\n源文件：{os.path.basename(file_path)}\n还原后图片：{img_filename}\n保存路径：{self.restored_img_path}"
            )
        
        except Exception as e:
            # 异常处理
            self._log(f"\n❌ 还原流程失败：{str(e)}", "error")
            self.status_label.config(text=f"状态：还原失败", foreground="#ff0000")
            self._update_progress(0, "还原失败")
            messagebox.error(
                "还原失败",
                f"图片还原过程中出错：\n{str(e)}\n\n请检查文件格式是否正确！"
            )

if __name__ == "__main__":
    # 美化按钮样式（可选）
    root = tk.Tk()
    style = ttk.Style(root)
    style.configure("Accent.TButton", font=("微软雅黑", 10, "bold"), padding=6)
    
    app = BinaryToImageRestorer(root)
    root.mainloop()