import cv2
import os
import numpy as np
import pandas as pd
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import time
from threading import Thread

# 设置中文字体支持
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]

class PersonDetectorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("人物检测系统")
        self.root.geometry("900x600")
        
        # 初始化变量
        self.input_folder = tk.StringVar()
        self.output_file = tk.StringVar()
        self.results = []
        self.is_processing = False
        
        # 创建HOG描述符和SVM检测器
        self.hog = cv2.HOGDescriptor()
        self.hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
        
        # 创建界面
        self.create_widgets()
        
    def create_widgets(self):
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 文件选择区域
        file_frame = ttk.LabelFrame(main_frame, text="文件选择", padding=10)
        file_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(file_frame, text="输入文件夹:").grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)
        ttk.Entry(file_frame, textvariable=self.input_folder, width=50).grid(row=0, column=1, padx=5, pady=5)
        ttk.Button(file_frame, text="浏览...", command=self.browse_input_folder).grid(row=0, column=2, padx=5, pady=5)
        
        ttk.Label(file_frame, text="输出文件:").grid(row=1, column=0, padx=5, pady=5, sticky=tk.W)
        ttk.Entry(file_frame, textvariable=self.output_file, width=50).grid(row=1, column=1, padx=5, pady=5)
        ttk.Button(file_frame, text="浏览...", command=self.browse_output_file).grid(row=1, column=2, padx=5, pady=5)
        
        # 按钮区域
        btn_frame = ttk.Frame(main_frame, padding=10)
        btn_frame.pack(fill=tk.X, pady=5)
        
        self.process_btn = ttk.Button(btn_frame, text="开始处理", command=self.start_processing)
        self.process_btn.pack(side=tk.LEFT, padx=5)
        
        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, length=100, mode='determinate')
        self.progress_bar.pack(fill=tk.X, pady=5)
        
        # 结果区域
        result_frame = ttk.LabelFrame(main_frame, text="处理结果", padding=10)
        result_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 创建表格
        columns = ("图片路径", "是否有人物", "人物数量", "处理时间(秒)")
        self.tree = ttk.Treeview(result_frame, columns=columns, show="headings", height=10)
        
        for col in columns:
            self.tree.heading(col, text=col)
            if col == "图片路径":
                self.tree.column(col, width=300)
            else:
                self.tree.column(col, width=100, anchor=tk.CENTER)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(result_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # 统计信息区域
        stats_frame = ttk.LabelFrame(main_frame, text="统计信息", padding=10)
        stats_frame.pack(fill=tk.X, pady=5)
        
        self.stats_label = ttk.Label(stats_frame, text="准备就绪...")
        self.stats_label.pack(anchor=tk.W)
        
        # 状态栏
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def browse_input_folder(self):
        folder_selected = filedialog.askdirectory()
        if folder_selected:
            self.input_folder.set(folder_selected)
            # 自动生成输出文件名
            if not self.output_file.get():
                default_output = os.path.join(folder_selected, "人物检测结果.csv")
                self.output_file.set(default_output)
    
    def browse_output_file(self):
        file_selected = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if file_selected:
            self.output_file.set(file_selected)
    
    def start_processing(self):
        if self.is_processing:
            return
        
        input_folder = self.input_folder.get()
        output_file = self.output_file.get()
        
        if not input_folder:
            messagebox.showerror("错误", "请选择输入文件夹")
            return
        
        if not os.path.exists(input_folder):
            messagebox.showerror("错误", f"输入文件夹不存在: {input_folder}")
            return
        
        # 清空之前的结果
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.results = []
        
        # 启动处理线程
        self.is_processing = True
        self.process_btn.config(state=tk.DISABLED)
        self.status_var.set("处理中...")
        
        Thread(target=self.process_folder, args=(input_folder, output_file), daemon=True).start()
    
    def process_folder(self, input_folder, output_file):
        try:
            # 获取所有图片文件
            image_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.webp']
            image_files = []
            
            for root, _, files in os.walk(input_folder):
                for file in files:
                    if any(file.lower().endswith(ext) for ext in image_extensions):
                        image_files.append(os.path.join(root, file))
            
            if not image_files:
                self.status_var.set("未找到图片文件")
                messagebox.showinfo("提示", f"在文件夹 {input_folder} 中未找到图片文件")
                self.is_processing = False
                self.process_btn.config(state=tk.NORMAL)
                return
            
            total_files = len(image_files)
            processed_files = 0
            
            # 处理每张图片
            for image_path in image_files:
                result = self.detect_person_in_image(image_path)
                self.results.append(result)
                
                # 更新表格
                self.root.after(0, lambda r=result: self.update_tree(r))
                
                # 更新进度条
                processed_files += 1
                progress = (processed_files / total_files) * 100
                self.root.after(0, lambda p=progress: self.progress_var.set(p))
                self.root.after(0, lambda s=f"处理中: {processed_files}/{total_files}": self.status_var.set(s))
            
            # 生成统计信息
            self.generate_statistics()
            
            # 保存结果到CSV
            if output_file:
                self.save_results_to_csv(output_file)
            
            self.status_var.set("处理完成")
            messagebox.showinfo("完成", f"处理完成!\n总图片数: {total_files}\n检测到人物的图片: {len([r for r in self.results if r['person_count'] > 0])}")
        
        except Exception as e:
            self.status_var.set(f"处理出错: {str(e)}")
            messagebox.showerror("错误", f"处理过程中出错:\n{str(e)}")
        
        finally:
            self.is_processing = False
            self.process_btn.config(state=tk.NORMAL)
    
    def detect_person_in_image(self, image_path):
        """检测图片中的人物"""
        result = {
            'image_path': image_path,
            'has_person': False,
            'person_count': 0,
            'processing_time': 0
        }
        
        start_time = time.time()
        
        try:
            # 读取图像
            image = cv2.imread(image_path)
            if image is None:
                result['error'] = "无法读取图像"
                return result
            
            # 调整图像大小以提高检测速度
            height, width = image.shape[:2]
            if max(width, height) > 800:
                scale = 800 / max(width, height)
                image = cv2.resize(image, (int(width * scale), int(height * scale)))
            
            # 检测人体
            bodies, weights = self.hog.detectMultiScale(
                image, 
                winStride=(8, 8),
                padding=(16, 16),
                scale=1.05,
                useMeanshiftGrouping=False
            )
            
            person_count = len(bodies)
            result['person_count'] = person_count
            result['has_person'] = person_count > 0
            result['processing_time'] = time.time() - start_time
            
            return result
        
        except Exception as e:
            result['error'] = str(e)
            result['processing_time'] = time.time() - start_time
            return result
    
    def update_tree(self, result):
        """更新结果表格"""
        values = (
            os.path.basename(result['image_path']),
            "是" if result['has_person'] else "否",
            result['person_count'],
            f"{result['processing_time']:.2f}"
        )
        self.tree.insert("", tk.END, values=values)
    
    def generate_statistics(self):
        """生成统计信息"""
        if not self.results:
            return
        
        total_files = len(self.results)
        person_detected = len([r for r in self.results if r['has_person']])
        total_persons = sum(r['person_count'] for r in self.results)
        
        stats_text = (f"总图片数: {total_files}, 检测到人物的图片: {person_detected} "
                     f"({person_detected/total_files*100:.2f}%), 总人物数: {total_persons}")
        
        self.stats_label.config(text=stats_text)
    
    def save_results_to_csv(self, output_file):
        """保存结果到CSV文件"""
        try:
            if not self.results:
                return
            
            # 转换为DataFrame
            df = pd.DataFrame(self.results)
            
            # 保存到CSV
            df.to_csv(output_file, index=False, encoding='utf-8-sig')
            
        except Exception as e:
            messagebox.showerror("错误", f"保存CSV文件时出错:\n{str(e)}")

def main():
    root = tk.Tk()
    app = PersonDetectorGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()    