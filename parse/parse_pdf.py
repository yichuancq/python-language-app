import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox
import fitz  # PyMuPDF库，用于处理PDF文件
import os
from datetime import datetime

class PDFTextExtractor:
    def __init__(self, root):
        self.root = root
        self.root.title("PDF文本提取器")
        self.root.geometry("900x600")
        self.root.minsize(800, 500)
        
        # 设置中文字体支持
        self.font_family = ("SimHei", "WenQuanYi Micro Hei", "Heiti TC", "Arial")
        
        # 创建UI组件
        self.create_widgets()
        
        # 绑定事件
        self.bind_events()

    def create_widgets(self):
        # 创建顶部框架 - 用于放置按钮
        top_frame = tk.Frame(self.root, padx=10, pady=10)
        top_frame.pack(fill=tk.X)
        
        # 打开文件按钮
        self.open_btn = tk.Button(top_frame, text="打开PDF文件", command=self.open_pdf, 
                                  font=(self.font_family[0], 10), bg="#4CAF50", fg="white",
                                  padx=15, pady=5)
        self.open_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # 提取文本按钮
        self.extract_btn = tk.Button(top_frame, text="提取文本", command=self.extract_text, 
                                     font=(self.font_family[0], 10), bg="#2196F3", fg="white",
                                     padx=15, pady=5, state=tk.DISABLED)
        self.extract_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # 保存文本按钮
        self.save_btn = tk.Button(top_frame, text="保存文本", command=self.save_text, 
                                  font=(self.font_family[0], 10), bg="#FF9800", fg="white",
                                  padx=15, pady=5, state=tk.DISABLED)
        self.save_btn.pack(side=tk.LEFT)
        
        # 创建文件信息标签
        self.file_info = tk.Label(top_frame, text="未选择文件", font=(self.font_family[0], 9), fg="gray")
        self.file_info.pack(side=tk.RIGHT, padx=10)
        
        # 创建中间框架 - 用于放置进度条
        progress_frame = tk.Frame(self.root, padx=10)
        progress_frame.pack(fill=tk.X)
        
        # 进度条
        self.progress_var = tk.StringVar()
        self.progress_var.set("准备就绪")
        self.progress_label = tk.Label(progress_frame, textvariable=self.progress_var, 
                                      font=(self.font_family[0], 9), fg="#666666", anchor=tk.W)
        self.progress_label.pack(fill=tk.X)
        
        # 创建底部框架 - 用于放置文本显示区域
        bottom_frame = tk.Frame(self.root, padx=10, pady=10)
        bottom_frame.pack(fill=tk.BOTH, expand=True)
        
        # 文本显示区域
        self.text_area = scrolledtext.ScrolledText(bottom_frame, wrap=tk.WORD, 
                                                   font=(self.font_family[0], 10))
        self.text_area.pack(fill=tk.BOTH, expand=True)
        
        # 状态栏
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        self.status_bar = tk.Label(self.root, textvariable=self.status_var, bd=1, relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def bind_events(self):
        # 绑定窗口关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def open_pdf(self):
        """打开PDF文件对话框并选择文件"""
        file_path = filedialog.askopenfilename(
            defaultextension=".pdf",
            filetypes=[("PDF文件", "*.pdf"), ("所有文件", "*.*")]
        )
        
        if file_path:
            self.current_file = file_path
            self.file_info.config(text=f"已选择: {os.path.basename(file_path)}")
            self.extract_btn.config(state=tk.NORMAL)
            self.status_var.set(f"已选择文件: {os.path.basename(file_path)}")
            self.text_area.delete(1.0, tk.END)
            self.text_area.insert(tk.END, f"文件: {os.path.basename(file_path)}\n\n")
            self.text_area.insert(tk.END, "点击'提取文本'按钮开始解析PDF内容...\n")

    def extract_text(self):
        """从PDF文件中提取文本"""
        if not hasattr(self, 'current_file'):
            messagebox.showwarning("警告", "请先选择一个PDF文件")
            return
        
        self.text_area.delete(1.0, tk.END)
        self.progress_var.set("正在提取文本...")
        self.root.update()
        
        try:
            with fitz.open(self.current_file) as doc:
                total_pages = len(doc)
                extracted_text = []
                
                for page_num in range(total_pages):
                    page = doc.load_page(page_num)
                    text = page.get_text()
                    extracted_text.append(f"第 {page_num + 1} 页\n\n{text}\n\n")
                    
                    # 更新进度
                    progress = f"正在提取第 {page_num + 1}/{total_pages} 页"
                    self.progress_var.set(progress)
                    self.root.update()
                
                # 显示提取的文本
                full_text = "".join(extracted_text)
                self.text_area.insert(tk.END, full_text)
                
                # 更新状态
                self.progress_var.set(f"文本提取完成，共 {total_pages} 页")
                self.save_btn.config(state=tk.NORMAL)
                self.status_var.set(f"已成功提取 {total_pages} 页文本")
                
        except Exception as e:
            self.text_area.insert(tk.END, f"提取文本时出错: {str(e)}")
            self.progress_var.set("提取文本失败")
            self.status_var.set(f"错误: {str(e)}")

    def save_text(self):
        """保存提取的文本到文件"""
        if not self.text_area.get(1.0, tk.END).strip():
            messagebox.showwarning("警告", "没有可保存的文本")
            return
        
        default_filename = f"PDF文本_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")],
            initialfile=default_filename
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as file:
                    file.write(self.text_area.get(1.0, tk.END))
                messagebox.showinfo("成功", f"文本已成功保存到: {file_path}")
                self.status_var.set(f"文本已保存到: {os.path.basename(file_path)}")
            except Exception as e:
                messagebox.showerror("错误", f"保存文件时出错: {str(e)}")
                self.status_var.set(f"保存文件错误: {str(e)}")

    def on_closing(self):
        """处理窗口关闭事件"""
        if messagebox.askokcancel("退出", "确定要退出程序吗?"):
            self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = PDFTextExtractor(root)
    root.mainloop()    