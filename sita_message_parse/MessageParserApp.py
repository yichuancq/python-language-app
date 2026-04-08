import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox, ttk
import os
import re
from datetime import datetime

class MessageParserApp:
    def __init__(self, root):
        self.root = root
        self.root.title("报文解析辅助程序")
        self.root.geometry("1000x700")
        self.root.minsize(800, 600)
        
        # 设置中文字体支持
        self.root.option_add("*Font", "SimHei 10")
        
        # 创建主框架
        main_frame = tk.Frame(root, padx=10, pady=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建标签页控件
        self.tab_control = ttk.Notebook(main_frame)
        
        # === 报文处理标签页 ===
        self.msg_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.msg_tab, text="报文处理")
        
        # 创建剪贴板区域
        clipboard_frame = tk.LabelFrame(self.msg_tab, text="剪贴板 (报文输入区)")
        clipboard_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        self.clipboard_text = scrolledtext.ScrolledText(clipboard_frame, wrap=tk.WORD, height=15)
        self.clipboard_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 创建目录选择区域
        directory_frame = tk.LabelFrame(self.msg_tab, text="文件保存目录")
        directory_frame.pack(fill=tk.X, pady=(0, 10))
        
        dir_label = tk.Label(directory_frame, text="选择目录:")
        dir_label.grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)
        
        self.dir_var = tk.StringVar()
        self.dir_entry = tk.Entry(directory_frame, textvariable=self.dir_var, state="readonly", width=50)
        self.dir_entry.grid(row=0, column=1, padx=5, pady=5, sticky=tk.W)
        
        browse_btn = tk.Button(directory_frame, text="浏览...", command=self.browse_directory)
        browse_btn.grid(row=0, column=2, padx=5, pady=5)
        
        # 创建执行按钮区域
        button_frame = tk.Frame(self.msg_tab)
        button_frame.pack(fill=tk.X, pady=10)
        
        execute_btn = tk.Button(button_frame, text="执行报文", command=self.execute_message, 
                               bg="#4CAF50", fg="white", font=("SimHei", 12), height=1)
        execute_btn.grid(row=0, column=0, padx=5, pady=5)
        
        clear_btn = tk.Button(button_frame, text="清除", command=self.clear_clipboard, 
                             bg="#f44336", fg="white", font=("SimHei", 12), height=1)
        clear_btn.grid(row=0, column=1, padx=5, pady=5)
        
        # === 日志解析标签页 ===
        self.log_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.log_tab, text="日志解析")
        
        # 创建日志目录选择区域
        log_dir_frame = tk.LabelFrame(self.log_tab, text="日志目录")
        log_dir_frame.pack(fill=tk.X, pady=(0, 10))
        
        log_dir_label = tk.Label(log_dir_frame, text="选择日志目录:")
        log_dir_label.grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)
        
        self.log_dir_var = tk.StringVar()
        self.log_dir_entry = tk.Entry(log_dir_frame, textvariable=self.log_dir_var, state="readonly", width=50)
        self.log_dir_entry.grid(row=0, column=1, padx=5, pady=5, sticky=tk.W)
        
        browse_log_btn = tk.Button(log_dir_frame, text="浏览...", command=self.browse_log_directory)
        browse_log_btn.grid(row=0, column=2, padx=5, pady=5)
        
        parse_btn = tk.Button(log_dir_frame, text="解析日志", command=self.parse_logs, 
                             bg="#2196F3", fg="white", font=("SimHei", 12))
        parse_btn.grid(row=0, column=3, padx=5, pady=5)
        
        # 创建日志结果区域
        log_result_frame = tk.LabelFrame(self.log_tab, text="解析结果")
        log_result_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        self.log_result_text = scrolledtext.ScrolledText(log_result_frame, wrap=tk.WORD, height=15)
        self.log_result_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 日志操作按钮
        log_button_frame = tk.Frame(self.log_tab)
        log_button_frame.pack(fill=tk.X, pady=10)
        
        copy_log_btn = tk.Button(log_button_frame, text="复制结果", command=self.copy_log_results, 
                                bg="#FFC107", fg="black", font=("SimHei", 12))
        copy_log_btn.grid(row=0, column=0, padx=5, pady=5)
        
        export_log_btn = tk.Button(log_button_frame, text="导出结果", command=self.export_log_results, 
                                  bg="#9C27B0", fg="white", font=("SimHei", 12))
        export_log_btn.grid(row=0, column=1, padx=5, pady=5)
        
        clear_log_btn = tk.Button(log_button_frame, text="清空结果", command=self.clear_log_results, 
                                 bg="#f44336", fg="white", font=("SimHei", 12))
        clear_log_btn.grid(row=0, column=2, padx=5, pady=5)
        
        # 放置标签页控件
        self.tab_control.pack(expand=1, fill="both")
        
        # 状态区域
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        status_bar = tk.Label(root, textvariable=self.status_var, bd=1, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def browse_directory(self):
        """打开目录选择对话框并更新目录显示"""
        directory = filedialog.askdirectory(title="选择保存目录")
        if directory:
            self.dir_var.set(directory)
            self.status_var.set(f"已选择目录: {directory}")
    
    def execute_message(self):
        """执行报文处理：将文本内容写入指定目录的文件"""
        # 获取用户输入的文本
        message = self.clipboard_text.get("1.0", tk.END).strip()
        
        # 检查是否有内容
        if not message:
            messagebox.showwarning("警告", "报文内容不能为空！")
            return
        
        # 检查是否已选择目录
        directory = self.dir_var.get()
        if not directory:
            messagebox.showwarning("警告", "请先选择保存目录！")
            return
        
        # 构建文件路径
        file_path = os.path.join(directory, "SITA_FEIFEN.txt")
        
        try:
            # 写入文件
            with open(file_path, "w", encoding="utf-8") as file:
                file.write(message)
            
            # 显示成功消息
            messagebox.showinfo("成功", f"报文已成功保存到:\n{file_path}")
            self.status_var.set(f"操作完成: 已保存文件 {file_path}")
            
        except Exception as e:
            # 显示错误消息
            messagebox.showerror("错误", f"保存文件时出错:\n{str(e)}")
            self.status_var.set(f"错误: {str(e)}")
    
    def clear_clipboard(self):
        """清除剪贴板中的所有内容"""
        self.clipboard_text.delete("1.0", tk.END)
        self.status_var.set("已清除剪贴板内容")
    
    def browse_log_directory(self):
        """打开日志目录选择对话框并更新目录显示"""
        directory = filedialog.askdirectory(title="选择日志目录")
        if directory:
            self.log_dir_var.set(directory)
            self.status_var.set(f"已选择日志目录: {directory}")
    
    def parse_logs(self):
        """解析日志文件，提取指定格式的内容"""
        # 清空结果区域
        self.log_result_text.delete("1.0", tk.END)
        
        # 获取日志目录
        log_directory = self.log_dir_var.get()
        if not log_directory:
            messagebox.showwarning("警告", "请先选择日志目录！")
            return
        
        # 检查目录是否存在
        if not os.path.exists(log_directory):
            messagebox.showerror("错误", "所选日志目录不存在！")
            return
        
        # 定义正则表达式模式
        # 匹配时间戳和类型信息
        time_pattern = r'(\d{2}:\d{2}:\d{2}\.\d+)'  # 匹配时间格式 11:17:22.377
        type_pattern = r'\[([^\]]+)\]'  # 匹配方括号内的内容
        data_pattern = r'saveOrUpdateFltCdISitaRout new insert: (.*)'  # 匹配数据
        
        # 存储匹配结果
        matches = []
        
        # 遍历目录中的所有文件
        try:
            for filename in os.listdir(log_directory):
                file_path = os.path.join(log_directory, filename)
                
                # 只处理文件
                if os.path.isfile(file_path):
                    try:
                        # 读取文件内容
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                            # 逐行处理，提高大文件处理效率
                            for line in file:
                                line = line.strip()
                                if not line:
                                    continue
                                
                                # 查找时间戳
                                time_match = re.search(time_pattern, line)
                                time_str = time_match.group(1) if time_match else "未知时间"
                                
                                # 查找类型信息
                                type_match = re.search(type_pattern, line)
                                type_str = type_match.group(0) if type_match else "[]"
                                
                                # 查找数据
                                data_match = re.search(data_pattern, line)
                                
                                if data_match:
                                    data = data_match.group(1)
                                    # 格式化结果
                                    formatted_line = f"{time_str} {type_str} {data}"
                                    matches.append(formatted_line)
                    except Exception as e:
                        self.status_var.set(f"读取文件 {filename} 时出错: {str(e)}")
            
            # 显示匹配结果
            if matches:
                result_text = "\n".join(matches)
                self.log_result_text.insert(tk.END, result_text)
                self.status_var.set(f"解析完成，找到 {len(matches)} 条匹配记录")
            else:
                self.log_result_text.insert(tk.END, "未找到匹配的记录。")
                self.status_var.set("解析完成，未找到匹配记录")
                
        except Exception as e:
            messagebox.showerror("错误", f"解析日志时出错:\n{str(e)}")
            self.status_var.set(f"错误: {str(e)}")
    
    def copy_log_results(self):
        """复制日志解析结果到剪贴板"""
        results = self.log_result_text.get("1.0", tk.END).strip()
        if results:
            self.root.clipboard_clear()
            self.root.clipboard_append(results)
            self.status_var.set("已复制结果到剪贴板")
        else:
            messagebox.showwarning("警告", "没有可复制的结果！")
    
    def export_log_results(self):
        """导出日志解析结果到文本文件"""
        results = self.log_result_text.get("1.0", tk.END).strip()
        if not results:
            messagebox.showwarning("警告", "没有可导出的结果！")
            return
        
        # 获取保存路径
        default_filename = f"日志解析结果_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")],
            initialfile=default_filename
        )
        
        if file_path:
            try:
                with open(file_path, "w", encoding="utf-8") as file:
                    file.write(results)
                messagebox.showinfo("成功", f"结果已成功导出到:\n{file_path}")
                self.status_var.set(f"已导出结果到 {file_path}")
            except Exception as e:
                messagebox.showerror("错误", f"导出文件时出错:\n{str(e)}")
                self.status_var.set(f"错误: {str(e)}")
    
    def clear_log_results(self):
        """清空日志解析结果区域"""
        self.log_result_text.delete("1.0", tk.END)
        self.status_var.set("已清空结果区域")

if __name__ == "__main__":
    root = tk.Tk()
    app = MessageParserApp(root)
    root.mainloop()

#添加的日志解析，并把时间显示出来
#ZH-8694-20250703-B5776NTGCAN
