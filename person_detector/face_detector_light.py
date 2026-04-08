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
import requests
from pathlib import Path

# 设置中文字体支持
plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]

class MultiObjectDetectorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("多目标检测系统")
        self.root.geometry("1000x700")
        
        # 初始化变量
        self.input_folder = tk.StringVar()
        self.output_file = tk.StringVar()
        self.results = []
        self.is_processing = False
        self.detection_classes = ["背景", "人", "自行车", "汽车", "摩托车", "飞机", "公共汽车", 
                                  "火车", "卡车", "船", "交通灯", "消防栓", "未知", "停车标志", 
                                  "停车计时器", "长凳", "鸟", "猫", "狗", "马", "羊", "牛", "象", 
                                  "熊", "斑马", "长颈鹿", "未知", "背包", "雨伞", "未知", "未知", 
                                  "手提包", "领带", "行李箱", "飞盘", "滑雪板", "滑雪板", "运动球", 
                                  "风筝", "棒球棒", "棒球手套", "滑板", "冲浪板", "网球拍", "瓶子", 
                                  "未知", "酒杯", "杯子", "叉子", "刀", "勺子", "碗", "香蕉", "苹果", 
                                  "三明治", "橙子", "西兰花", "胡萝卜", "热狗", "披萨", "甜甜圈", "蛋糕", 
                                  "椅子", "沙发", "盆栽植物", "床", "未知", "餐桌", "未知", "未知", "厕所", 
                                  "未知", "电视", "笔记本电脑", "鼠标", "遥控器", "键盘", "手机", "微波炉", 
                                  "烤箱", "烤面包机", "水槽", "冰箱", "未知", "书", "时钟", "花瓶", "剪刀", 
                                  "泰迪熊", "吹风机", "牙刷"]
        
        # 模型文件路径
        self.prototxt_path = os.path.join("person_detector\\model\\deploy.prototxt")
        self.caffemodel_path = os.path.join("person_detector\\model\\res10_300x300_ssd_iter_140000.caffemodel")
        
        # 模型下载URL
        self.prototxt_url = "https://raw.githubusercontent.com/chuanqi305/MobileNet-SSD/master/deploy.prototxt"
        self.caffemodel_url = "https://github.com/chuanqi305/MobileNet-SSD/raw/master/MobileNetSSD_deploy.caffemodel"
        
        # 初始化模型
        self.detection_net = self.initialize_model()
        if self.detection_net is None:
            messagebox.showerror("错误", "模型初始化失败，请检查网络连接")
            self.root.destroy()
            return
        
        # 初始化人脸检测器
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        
        # 创建界面
        self.create_widgets()
        
    def initialize_model(self):
        """初始化多目标检测模型"""
        # 检查本地模型是否存在
        if os.path.exists(self.prototxt_path) and os.path.exists(self.caffemodel_path):
            print(f"使用本地模型: {self.caffemodel_path}")
        else:
            print("未找到本地模型，准备下载...")
            # 创建模型目录
            os.makedirs(self.model_dir, exist_ok=True)
            
            # 下载模型文件
            if not os.path.exists(self.prototxt_path):
                print(f"下载模型配置文件: {Path(self.prototxt_path).name}")
                try:
                    response = requests.get(self.prototxt_url)
                    with open(self.prototxt_path, 'w') as f:
                        f.write(response.text)
                except Exception as e:
                    print(f"下载失败: {e}")
                    return None
                    
            if not os.path.exists(self.caffemodel_path):
                print(f"下载模型权重文件: {Path(self.caffemodel_path).name} (约23MB)")
                try:
                    response = requests.get(self.caffemodel_url, stream=True)
                    with open(self.caffemodel_path, 'wb') as f:
                        for chunk in response.iter_content(chunk_size=1024):
                            if chunk:
                                f.write(chunk)
                except Exception as e:
                    print(f"下载失败: {e}")
                    return None
        
        # 加载模型
        try:
            detection_net = cv2.dnn.readNet(self.prototxt_path, self.caffemodel_path)
            # 设置为CPU后端
            detection_net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
            detection_net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)
            print("模型加载成功")
            return detection_net
        except Exception as e:
            print(f"模型加载失败: {e}")
            return None
    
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
        
        # 检测类别选择
        class_frame = ttk.LabelFrame(main_frame, text="检测类别", padding=10)
        class_frame.pack(fill=tk.X, pady=5)
        
        self.selected_classes = {
            "人脸(Haar)": tk.BooleanVar(value=True),
            "人(SSD)": tk.BooleanVar(value=True),
            "自行车": tk.BooleanVar(value=False),
            "汽车": tk.BooleanVar(value=False),
            "摩托车": tk.BooleanVar(value=False),
            "公交车": tk.BooleanVar(value=False),
            "狗": tk.BooleanVar(value=False),
            "猫": tk.BooleanVar(value=False),
            "其他": tk.BooleanVar(value=False)
        }
        
        row, col = 0, 0
        for label, var in self.selected_classes.items():
            ttk.Checkbutton(class_frame, text=label, variable=var).grid(row=row, column=col, padx=10, pady=5, sticky=tk.W)
            col += 1
            if col > 2:
                col = 0
                row += 1
        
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
        columns = ("图片路径", "目标类别", "数量", "处理时间(秒)")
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
                default_output = os.path.join(folder_selected, "多目标检测结果.csv")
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
        
        # 获取用户选择的检测类别
        self.active_classes = []
        for class_name, var in self.selected_classes.items():
            if var.get():
                if class_name == "其他":
                    # 添加除了已选择的具体类别之外的所有类别
                    for c in self.detection_classes[1:]:  # 跳过背景
                        if c not in ["人", "自行车", "汽车", "摩托车", "公交车", "狗", "猫"]:
                            self.active_classes.append(c)
                elif class_name == "人脸(Haar)":
                    # 特殊处理人脸检测
                    self.active_classes.append("人脸(Haar)")
                else:
                    # 处理其他SSD类别
                    actual_class = class_name.replace("(SSD)", "")
                    self.active_classes.append(actual_class)
        
        if not self.active_classes:
            messagebox.showinfo("提示", "请至少选择一个检测类别")
            return
        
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
                result = self.detect_objects_in_image(image_path)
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
            messagebox.showinfo("完成", f"处理完成!\n总图片数: {total_files}")
        
        except Exception as e:
            self.status_var.set(f"处理出错: {str(e)}")
            messagebox.showerror("错误", f"处理过程中出错:\n{str(e)}")
        
        finally:
            self.is_processing = False
            self.process_btn.config(state=tk.NORMAL)
    
    def detect_objects_in_image(self, image_path):
        """检测图片中的目标物体"""
        result = {
            'image_path': image_path,
            'detections': {},
            'processing_time': 0
        }
        
        start_time = time.time()
        
        try:
            # 读取图像
            image = cv2.imread(image_path)
            if image is None:
                result['error'] = "无法读取图像"
                return result
            
            # 获取图像尺寸
            height, width = image.shape[:2]
            
            # 初始化检测结果
            detections = {}
            
            # 使用Haar级联检测人脸（如果选择）
            if "人脸(Haar)" in self.active_classes:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
                faces = self.face_cascade.detectMultiScale(
                    gray,
                    scaleFactor=1.1,
                    minNeighbors=5,
                    minSize=(30, 30),
                    flags=cv2.CASCADE_SCALE_IMAGE
                )
                detections["人脸(Haar)"] = len(faces)
                
                # 在图像上绘制人脸框
                for (x, y, w, h) in faces:
                    cv2.rectangle(image, (x, y), (x+w, y+h), (0, 255, 0), 2)
            
            # 使用SSD检测其他目标（如果选择）
            ssd_classes = [c for c in self.active_classes if c != "人脸(Haar)"]
            if ssd_classes:
                # 准备输入数据
                blob = cv2.dnn.blobFromImage(
                    cv2.resize(image, (300, 300)), 
                    0.007843, 
                    (300, 300), 
                    127.5, 
                    False
                )
                
                # 设置输入并前向传播
                self.detection_net.setInput(blob)
                ssd_detections = self.detection_net.forward()
                
                # 解析检测结果
                for i in range(ssd_detections.shape[2]):
                    confidence = ssd_detections[0, 0, i, 2]
                    if confidence > 0.5:  # 置信度阈值
                        class_id = int(ssd_detections[0, 0, i, 1])
                        class_name = self.detection_classes[class_id]
                        
                        # 检查是否是用户选择的类别
                        if class_name in ssd_classes or (class_name != "背景" and "其他" in self.active_classes):
                            # 更新检测结果
                            display_name = f"{class_name}(SSD)" if class_name == "人" else class_name
                            if display_name not in detections:
                                detections[display_name] = 0
                            detections[display_name] += 1
                            
                            # 在图像上绘制边界框
                            box = ssd_detections[0, 0, i, 3:7] * np.array([width, height, width, height])
                            (startX, startY, endX, endY) = box.astype("int")
                            cv2.rectangle(image, (startX, startY), (endX, endY), (255, 0, 0), 2)
            
            # 保存结果
            result['detections'] = detections
            
            # 保存带标记的图像
            output_path = image_path.replace('.', '_检测.')
            cv2.imwrite(output_path, image)
            
            result['processing_time'] = time.time() - start_time
            
            return result
        
        except Exception as e:
            result['error'] = str(e)
            result['processing_time'] = time.time() - start_time
            return result
    
    def update_tree(self, result):
        """更新结果表格"""
        image_name = os.path.basename(result['image_path'])
        
        # 如果没有检测到任何目标，添加一条记录
        if not result['detections']:
            values = (
                image_name,
                "无检测",
                0,
                f"{result['processing_time']:.2f}"
            )
            self.tree.insert("", tk.END, values=values)
            return
            
        # 为每个检测结果添加记录
        for class_name, count in result['detections'].items():
            values = (
                image_name,
                class_name,
                count,
                f"{result['processing_time']:.2f}"
            )
            self.tree.insert("", tk.END, values=values)
    
    def generate_statistics(self):
        """生成统计信息"""
        if not self.results:
            return
        
        total_files = len(self.results)
        detected_files = len([r for r in self.results if any(r['detections'].values())])
        
        # 统计各类别的总数
        class_counts = {}
        for result in self.results:
            for class_name, count in result['detections'].items():
                class_counts[class_name] = class_counts.get(class_name, 0) + count
        
        # 生成统计文本
        stats_text = f"总图片数: {total_files}, 检测到目标的图片: {detected_files} ({detected_files/total_files*100:.2f}%)"
        
        if class_counts:
            stats_text += "\n目标统计: "
            for class_name, count in sorted(class_counts.items(), key=lambda x: x[1], reverse=True):
                stats_text += f"{class_name}({count}), "
            stats_text = stats_text.rstrip(", ")
        
        self.stats_label.config(text=stats_text)
    
    def save_results_to_csv(self, output_file):
        """保存结果到CSV文件"""
        try:
            if not self.results:
                return
            
            # 转换结果为DataFrame
            rows = []
            for result in self.results:
                image_path = result['image_path']
                for class_name, count in result['detections'].items():
                    rows.append({
                        '图片路径': image_path,
                        '目标类别': class_name,
                        '数量': count,
                        '处理时间(秒)': result['processing_time']
                    })
            
            if not rows:
                return
                
            df = pd.DataFrame(rows)
            
            # 保存到CSV
            df.to_csv(output_file, index=False, encoding='utf-8-sig')
            
        except Exception as e:
            messagebox.showerror("错误", f"保存CSV文件时出错:\n{str(e)}")

def main():
    root = tk.Tk()
    app = MultiObjectDetectorGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()    
