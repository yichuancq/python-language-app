import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import re
import os
from PIL import Image, ImageTk

class BinaryToImageRestorer:
    def __init__(self, root):
        self.root = root
        self.root.title("二进制字符串文本 → 图片还原工具")
        self.root.geometry("900x600")
        
        # 初始化变量
        self.binary_txt_path = None  # 选中的二进制文本文件路径
        self.restored_img_path = None  # 还原后的图片路径
        self.preview_img = None  # 预览图片对象
        
        # 创建UI组件
        self._create_widgets()
    
    def _create_widgets(self):
        # 1. 顶部操作区
        top_frame = ttk.Frame(self.root, padding="10")
        top_frame.pack(fill=tk.X)
        
        # 打开二进制文本文件按钮
        self.open_btn = ttk.Button(
            top_frame, text="打开二进制字符串文本文件", command=self.open_binary_txt
        )
        self.open_btn.pack(side=tk.LEFT, padx=5)
        
        # 还原图片按钮（初始禁用）
        self.restore_btn = ttk.Button(
            top_frame, text="还原为图片", command=self.restore_to_image,
            state=tk.DISABLED
        )
        self.restore_btn.pack(side=tk.LEFT, padx=5)
        
        # 状态提示标签
        self.status_label = ttk.Label(
            top_frame, text="状态：未选择文件", foreground="#666666"
        )
        self.status_label.pack(side=tk.LEFT, padx=20)
        
        # 2. 中间显示区
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 左侧：解析信息显示框
        info_frame = ttk.LabelFrame(main_frame, text="解析信息", padding="5")
        info_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        # 解析信息文本框
        self.info_text = tk.Text(
            info_frame, 
            font=("Consolas", 9),
            wrap=tk.WORD,
            height=10
        )
        self.info_text.pack(fill=tk.BOTH, expand=True)
        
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
    
    def open_binary_txt(self):
        """打开二进制字符串文本文件（.txt）"""
        file_path = filedialog.askopenfilename(
            filetypes=[("二进制字符串文本", "*.txt"), ("所有文件", "*.*")]
        )
        if not file_path:
            return
        
        self.binary_txt_path = file_path
        # 更新状态
        self.status_label.config(
            text=f"状态：已选择文件 → {os.path.basename(file_path)}",
            foreground="#008000"
        )
        # 启用还原按钮
        self.restore_btn.config(state=tk.NORMAL)
        # 解析文件头部信息并显示
        self._parse_header_info()
    
    def _parse_header_info(self):
        """解析二进制文本文件的头部信息"""
        self.info_text.delete(1.0, tk.END)
        header_info = []
        try:
            with open(self.binary_txt_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
                # 提取头部信息（前4行）
                for line in lines[:4]:
                    line = line.strip()
                    if line:
                        header_info.append(line)
            # 显示头部信息
            self.info_text.insert(1.0, "\n".join(header_info))
            self.info_text.insert(tk.END, f"\n\n📌 解析状态：已读取文件头部信息")
        except Exception as e:
            self.info_text.insert(1.0, f"❌ 解析头部信息失败：{str(e)}")
            messagebox.warning("警告", f"解析文件头部失败：{str(e)}")
    
    def _parse_binary_string(self):
        """解析二进制字符串文本，转换为字节数据"""
        binary_bytes = []
        total_bytes = 0
        try:
            with open(self.binary_txt_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
                
                # 跳过头部信息（直到遇到分隔线）
                skip_header = True
                for line in lines:
                    line = line.strip()
                    # 找到分隔线后停止跳过
                    if line == "="*80:
                        skip_header = False
                        continue
                    if skip_header:
                        continue
                    
                    # 提取行中的二进制字符串（匹配行号后的01串）
                    # 正则匹配：[000000-000031]: 10101000 11001010 ...
                    match = re.match(r"\[\d+-\d+\]:\s*(.*)", line)
                    if match:
                        bin_str_part = match.group(1)
                        # 去除空格，按8位分割为单个字节的二进制串
                        bin_chars = bin_str_part.replace(" ", "")
                        for i in range(0, len(bin_chars), 8):
                            byte_bin = bin_chars[i:i+8]
                            if len(byte_bin) == 8:  # 确保是完整的8位
                                byte_val = int(byte_bin, 2)  # 二进制转十进制
                                binary_bytes.append(byte_val)
                                total_bytes += 1
            
            # 转换为bytes对象
            binary_data = bytes(binary_bytes)
            self.info_text.insert(tk.END, f"\n✅ 解析完成：共提取 {total_bytes} 字节数据")
            return binary_data
        except Exception as e:
            self.info_text.insert(tk.END, f"\n❌ 解析二进制数据失败：{str(e)}")
            raise Exception(f"解析失败：{str(e)}")
    
    def restore_to_image(self):
        """将解析后的字节数据还原为图片"""
        if not self.binary_txt_path:
            messagebox.warning("警告", "请先选择二进制文本文件！")
            return
        
        self.info_text.insert(tk.END, "\n\n🔄 开始还原图片...")
        try:
            # 解析二进制字符串为字节数据
            binary_data = self._parse_binary_string()
            
            # 生成还原后的图片路径（原txt文件名去掉.txt，恢复原图片名）
            txt_filename = os.path.basename(self.binary_txt_path)
            # 去掉最后的.txt后缀（如 test.png.txt → test.png）
            img_filename = re.sub(r"\.txt$", "", txt_filename)
            if not img_filename:
                img_filename = "restored_image.png"
            
            # 保存路径（与二进制文本文件同目录）
            self.restored_img_path = os.path.join(
                os.path.dirname(self.binary_txt_path),
                img_filename
            )
            
            # 写入字节数据生成图片
            with open(self.restored_img_path, "wb") as f:
                f.write(binary_data)
            
            # 更新状态和信息
            self.status_label.config(
                text=f"状态：图片已还原 → {img_filename}",
                foreground="#0000ff"
            )
            self.info_text.insert(tk.END, f"\n✅ 图片还原成功！")
            self.info_text.insert(tk.END, f"\n📁 保存路径：{self.restored_img_path}")
            
            # 预览还原后的图片
            self._preview_restored_image()
            
            messagebox.showinfo("成功", f"图片已还原！\n保存路径：{self.restored_img_path}")
        
        except Exception as e:
            self.info_text.insert(tk.END, f"\n❌ 还原图片失败：{str(e)}")
            messagebox.error("失败", f"还原图片出错：{str(e)}")
    
    def _preview_restored_image(self):
        """预览还原后的图片"""
        try:
            # 打开图片并调整预览尺寸（最大宽度/高度500）
            img = Image.open(self.restored_img_path)
            img.thumbnail((500, 500), Image.Resampling.LANCZOS)
            self.preview_img = ImageTk.PhotoImage(img)
            
            # 更新预览标签
            self.preview_label.config(image=self.preview_img, text="")
            # 保持引用（防止图片被垃圾回收）
            self.preview_label.image = self.preview_img
        
        except Exception as e:
            self.preview_label.config(
                text=f"❌ 预览图片失败：{str(e)}",
                image=""
            )
            messagebox.warning("警告", f"预览图片失败：{str(e)}")

if __name__ == "__main__":
    root = tk.Tk()
    app = BinaryToImageRestorer(root)
    root.mainloop()