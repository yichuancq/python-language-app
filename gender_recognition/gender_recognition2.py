import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import cv2
import numpy as np
from PIL import Image, ImageTk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import logging
import threading
import face_recognition
from sklearn.svm import SVC
import joblib
from datetime import datetime

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class GenderRecognitionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("男女识别系统")
        self.root.geometry("1000x700")
        self.root.minsize(800, 600)
        
        # 设置中文字体
        plt.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]
        
        # 数据存储
        self.images = []  # 存储图片路径
        self.results = []  # 存储识别结果
        self.ground_truth = {}  # 存储真实标签
        
        # 性别识别模型
        self.gender_model = None
        self.model_path = "gender_model.pkl"
        
        # 创建界面
        self._create_widgets()
        
        # 检查模型是否存在并加载
        self._load_gender_model()
    
    def _create_widgets(self):
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 顶部操作区域
        top_frame = ttk.Frame(main_frame)
        top_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 选择文件夹按钮
        ttk.Button(top_frame, text="选择图片文件夹", command=self._select_directory).pack(side=tk.LEFT, padx=(0, 10))
        
        # 选择真实标签文件按钮
        ttk.Button(top_frame, text="选择真实标签文件", command=self._select_truth_file).pack(side=tk.LEFT, padx=(0, 10))
        
        # 训练模型按钮
        self.train_button = ttk.Button(top_frame, text="训练模型", command=self._train_model)
        self.train_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # 开始识别按钮
        self.start_button = ttk.Button(top_frame, text="开始识别", command=self._start_recognition_thread)
        self.start_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # 清空按钮
        ttk.Button(top_frame, text="清空", command=self._clear_all).pack(side=tk.RIGHT)
        
        # 检查模型是否可用
        if self.gender_model is None:
            self.start_button.config(state=tk.DISABLED)
            messagebox.showwarning("警告", "未找到训练好的模型，请先训练模型")
        
        # 中间结果显示区域
        middle_frame = ttk.Frame(main_frame)
        middle_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 左侧图片预览
        left_frame = ttk.LabelFrame(middle_frame, text="图片预览")
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        self.image_frame = ttk.Frame(left_frame)
        self.image_frame.pack(fill=tk.BOTH, expand=True)
        
        self.image_canvas = tk.Canvas(self.image_frame, bg="white")
        self.image_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.scrollbar_y = ttk.Scrollbar(self.image_frame, orient=tk.VERTICAL, command=self.image_canvas.yview)
        self.scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.scrollbar_x = ttk.Scrollbar(left_frame, orient=tk.HORIZONTAL, command=self.image_canvas.xview)
        self.scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.image_canvas.configure(yscrollcommand=self.scrollbar_y.set, xscrollcommand=self.scrollbar_x.set)
        
        self.preview_frame = ttk.Frame(self.image_canvas)
        self.preview_window = self.image_canvas.create_window((0, 0), window=self.preview_frame, anchor=tk.NW)
        
        self.preview_frame.bind("<Configure>", self._on_preview_configure)
        self.image_canvas.bind("<Configure>", self._on_canvas_configure)
        
        # 右侧结果和统计
        right_frame = ttk.LabelFrame(middle_frame, text="识别结果")
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        # 结果表格
        columns = ("图片", "预测结果", "置信度", "真实标签", "是否正确")
        self.result_tree = ttk.Treeview(right_frame, columns=columns, show="headings")
        
        for col in columns:
            self.result_tree.heading(col, text=col)
            width = 100 if col != "图片" else 200
            self.result_tree.column(col, width=width, anchor=tk.CENTER)
        
        scrollbar_tree = ttk.Scrollbar(right_frame, orient=tk.VERTICAL, command=self.result_tree.yview)
        self.result_tree.configure(yscrollcommand=scrollbar_tree.set)
        
        self.result_tree.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=(0, 10))
        scrollbar_tree.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 统计信息
        stats_frame = ttk.LabelFrame(right_frame, text="统计信息")
        stats_frame.pack(fill=tk.BOTH, expand=True)
        
        self.stats_label = ttk.Label(stats_frame, text="等待识别...", font=("SimHei", 12))
        self.stats_label.pack(pady=10)
        
        # 创建图表
        self.figure, self.ax = plt.subplots(figsize=(5, 3))
        self.canvas = FigureCanvasTkAgg(self.figure, master=stats_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # 底部状态栏
        self.status_bar = ttk.Label(main_frame, text="就绪", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def _on_preview_configure(self, event):
        self.image_canvas.configure(scrollregion=self.image_canvas.bbox("all"))
    
    def _on_canvas_configure(self, event):
        width = event.width
        self.image_canvas.itemconfig(self.preview_window, width=width)
    
    def _select_directory(self):
        directory = filedialog.askdirectory(title="选择图片文件夹")
        if directory:
            self.images = []
            valid_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.gif']
            for root, _, files in os.walk(directory):
                for file in files:
                    if any(file.lower().endswith(ext) for ext in valid_extensions):
                        self.images.append(os.path.join(root, file))
            
            self._update_status(f"已加载 {len(self.images)} 张图片")
            self._update_image_preview()
    
    def _select_truth_file(self):
        file_path = filedialog.askopenfilename(
            title="选择真实标签文件",
            filetypes=[("CSV文件", "*.csv"), ("文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        
        if file_path:
            try:
                self.ground_truth = {}
                with open(file_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue
                        parts = line.split(',')
                        if len(parts) >= 2:
                            image_name = parts[0].strip()
                            try:
                                label = int(parts[1].strip())
                                self.ground_truth[image_name] = label
                            except ValueError:
                                pass
                
                self._update_status(f"已加载 {len(self.ground_truth)} 条真实标签")
            except Exception as e:
                messagebox.showerror("错误", f"读取标签文件失败: {str(e)}")
    
    def _load_gender_model(self):
        """加载预训练的性别识别模型"""
        try:
            if os.path.exists(self.model_path):
                self.gender_model = joblib.load(self.model_path)
                logger.info("成功加载性别识别模型")
            else:
                logger.warning("未找到预训练的性别识别模型")
        except Exception as e:
            logger.error(f"加载模型失败: {e}")
            messagebox.showerror("错误", f"加载模型失败: {str(e)}")
    
    def _train_model(self):
        """训练性别识别模型"""
        if not self.images or not self.ground_truth:
            messagebox.showwarning("警告", "请先选择图片文件夹和真实标签文件")
            return
        
        # 过滤出有标签的图片
        labeled_images = []
        labels = []
        
        for img_path in self.images:
            img_name = os.path.basename(img_path)
            if img_name in self.ground_truth:
                labeled_images.append(img_path)
                labels.append(self.ground_truth[img_name])
        
        if not labeled_images:
            messagebox.showwarning("警告", "没有找到带标签的图片")
            return
        
        self.status_bar.config(text="正在训练模型...")
        self.root.update()
        
        try:
            # 提取人脸特征
            features = []
            valid_labels = []
            
            for i, (img_path, label) in enumerate(zip(labeled_images, labels)):
                if label not in [-1, 1]:  # 只处理男(1)女(-1)标签
                    continue
                
                try:
                    img = face_recognition.load_image_file(img_path)
                    face_locations = face_recognition.face_locations(img)
                    
                    if len(face_locations) == 1:  # 确保只有一张人脸
                        face_encoding = face_recognition.face_encodings(img, face_locations)[0]
                        features.append(face_encoding)
                        valid_labels.append(label)
                    
                    # 更新状态栏
                    self._update_status(f"特征提取中: {i+1}/{len(labeled_images)}")
                    self.root.update()
                except Exception as e:
                    logger.error(f"处理图片 {img_path} 时出错: {e}")
            
            if not features:
                messagebox.showerror("错误", "无法从图片中提取有效人脸特征")
                self._update_status("模型训练失败")
                return
            
            # 训练SVM模型
            self.gender_model = SVC(probability=True, kernel='linear')
            self.gender_model.fit(features, valid_labels)
            
            # 保存模型
            joblib.dump(self.gender_model, self.model_path)
            
            messagebox.showinfo("成功", f"模型训练完成，使用了 {len(features)} 个样本")
            self._update_status("模型训练完成")
            self.start_button.config(state=tk.NORMAL)
            
            # 计算训练集准确率
            train_accuracy = self.gender_model.score(features, valid_labels) * 100
            logger.info(f"训练集准确率: {train_accuracy:.2f}%")
            
        except Exception as e:
            logger.error(f"模型训练失败: {e}")
            messagebox.showerror("错误", f"模型训练失败: {str(e)}")
            self._update_status("模型训练失败")
    
    def _start_recognition_thread(self):
        """在单独线程中运行识别任务，避免界面卡顿"""
        if not self.images:
            messagebox.showwarning("警告", "请先选择图片文件夹")
            return
        
        if self.gender_model is None:
            messagebox.showwarning("警告", "请先训练模型")
            return
        
        self.start_button.config(state=tk.DISABLED)
        self.status_bar.config(text="正在初始化识别模型...")
        self.root.update()
        
        # 在新线程中运行识别任务
        thread = threading.Thread(target=self._start_recognition)
        thread.daemon = True
        thread.start()
    
    def _start_recognition(self):
        try:
            self.results = []
            total = len(self.images)
            
            for i, img_path in enumerate(self.images):
                try:
                    result = self._recognize_gender(img_path)
                    self.results.append(result)
                    
                    # 更新状态栏显示进度
                    self._update_status(f"识别中: {i+1}/{total}")
                except Exception as e:
                    logger.error(f"处理图片 {img_path} 时出错: {str(e)}")
                    self.results.append({"path": img_path, "gender": 0, "confidence": 0, "is_person": False})
            
            # 在主线程中更新UI
            self.root.after(0, self._update_results_table)
            self.root.after(0, self._calculate_accuracy)
            self.root.after(0, self._update_status, f"识别完成，共处理 {len(self.results)} 张图片")
        finally:
            # 恢复按钮状态
            self.root.after(0, self.start_button.config, {"state": tk.NORMAL})
    
    def _recognize_gender(self, img_path):
        """使用face_recognition库进行性别识别"""
        try:
            # 加载图片
            img = face_recognition.load_image_file(img_path)
            
            # 检测人脸位置
            face_locations = face_recognition.face_locations(img)
            
            if not face_locations:
                logger.info(f"图片 {os.path.basename(img_path)} 未检测到人脸")
                return {"path": img_path, "gender": 0, "confidence": 0, "is_person": False}
            
            # 提取人脸特征
            face_encodings = face_recognition.face_encodings(img, face_locations)
            
            if not face_encodings:
                logger.info(f"图片 {os.path.basename(img_path)} 无法提取人脸特征")
                return {"path": img_path, "gender": 0, "confidence": 0, "is_person": False}
            
            # 对第一张人脸进行性别预测
            face_encoding = face_encodings[0]
            
            # 使用训练好的模型预测性别
            gender_probs = self.gender_model.predict_proba([face_encoding])[0]
            confidence = max(gender_probs)
            gender_index = np.argmax(gender_probs)
            
            # 0代表女，1代表男
            gender_num = -1 if gender_index == 0 else 1
            
            return {
                "path": img_path,
                "gender": gender_num,
                "confidence": confidence,
                "is_person": True,
                "face_location": face_locations[0]
            }
                
        except Exception as e:
            logger.error(f"性别识别错误: {e}")
            return {"path": img_path, "gender": 0, "confidence": 0, "is_person": False}
    
    def _update_image_preview(self):
        # 清空预览区域
        for widget in self.preview_frame.winfo_children():
            widget.destroy()
        
        # 显示图片预览
        max_preview_size = 150
        images_per_row = 4
        
        for i, img_path in enumerate(self.images):
            if i >= 20:  # 限制预览数量
                break
                
            try:
                img = Image.open(img_path)
                img.thumbnail((max_preview_size, max_preview_size))
                photo = ImageTk.PhotoImage(img)
                
                frame = ttk.Frame(self.preview_frame, padding=5)
                frame.grid(row=i//images_per_row, column=i%images_per_row, padx=5, pady=5)
                
                label = ttk.Label(frame, image=photo)
                label.image = photo  # 保持引用，防止被垃圾回收
                label.pack()
                
                # 显示图片名称
                img_name = os.path.basename(img_path)
                name_label = ttk.Label(frame, text=img_name, wraplength=max_preview_size)
                name_label.pack(pady=(5, 0))
            except Exception as e:
                logger.error(f"无法加载图片: {os.path.basename(img_path)}, 错误: {str(e)}")
                ttk.Label(self.preview_frame, text=f"无法加载图片: {os.path.basename(img_path)}").grid(row=i//images_per_row, column=i%images_per_row)
    
    def _update_results_table(self):
        # 清空表格
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)
        
        # 填充表格
        for result in self.results:
            img_name = os.path.basename(result["path"])
            
            # 获取预测结果文本
            gender_map = {1: "男", -1: "女", 0: "非人物"}
            predicted_text = gender_map.get(result["gender"], "未知")
            
            # 获取置信度
            confidence = f"{result['confidence']:.2f}" if result["is_person"] else "-"
            
            # 获取真实标签
            true_label = self.ground_truth.get(img_name, None)
            true_text = gender_map.get(true_label, "未知") if true_label is not None else "未标记"
            
            # 判断预测是否正确
            is_correct = "是" if true_label == result["gender"] and true_label is not None else "否"
            if true_label is None:
                is_correct = "-"
            
            # 添加到表格
            self.result_tree.insert("", tk.END, values=(img_name, predicted_text, confidence, true_text, is_correct))
    
    def _calculate_accuracy(self):
        if not self.ground_truth:
            self.stats_label.config(text="没有可用于计算准确率的真实标签")
            self._update_chart([])
            return
        
        total = 0
        correct = 0
        gender_counts = {1: 0, -1: 0, 0: 0}
        correct_counts = {1: 0, -1: 0, 0: 0}
        
        for result in self.results:
            img_name = os.path.basename(result["path"])
            true_label = self.ground_truth.get(img_name)
            
            if true_label is not None:
                total += 1
                gender_counts[true_label] += 1
                
                if true_label == result["gender"]:
                    correct += 1
                    correct_counts[true_label] += 1
        
        accuracy = correct / total * 100 if total > 0 else 0
        
        # 准备图表数据
        gender_labels = ["男", "女", "非人物"]
        gender_values = [gender_counts.get(1, 0), gender_counts.get(-1, 0), gender_counts.get(0, 0)]
        correct_values = [correct_counts.get(1, 0), correct_counts.get(-1, 0), correct_counts.get(0, 0)]
        
        # 更新统计信息
        stats_text = (f"总图片数: {len(self.results)}\n"
                     f"已标记图片数: {total}\n"
                     f"正确预测数: {correct}\n"
                     f"准确率: {accuracy:.2f}%\n\n"
                     f"男性图片: {gender_counts.get(1, 0)}，正确识别: {correct_counts.get(1, 0)}\n"
                     f"女性图片: {gender_counts.get(-1, 0)}，正确识别: {correct_counts.get(-1, 0)}\n"
                     f"非人物图片: {gender_counts.get(0, 0)}，正确识别: {correct_counts.get(0, 0)}")
        
        self.stats_label.config(text=stats_text)
        self._update_chart(gender_labels, gender_values, correct_values)
    
    def _update_chart(self, labels, total_values, correct_values):
        self.ax.clear()
        
        if not labels or not total_values or not correct_values:
            self.ax.text(0.5, 0.5, '无数据可显示', ha='center', va='center', transform=self.ax.transAxes)
            self.canvas.draw()
            return
        
        x = np.arange(len(labels))
        width = 0.35
        
        rects1 = self.ax.bar(x - width/2, total_values, width, label='总数')
        rects2 = self.ax.bar(x + width/2, correct_values, width, label='正确识别')
        
        self.ax.set_ylabel('数量')
        self.ax.set_title('性别识别统计')
        self.ax.set_xticks(x)
        self.ax.set_xticklabels(labels)
        self.ax.legend()
        
        def autolabel(rects):
            for rect in rects:
                height = rect.get_height()
                self.ax.annotate('{}'.format(height),
                               xy=(rect.get_x() + rect.get_width() / 2, height),
                               xytext=(0, 3),  # 3 points vertical offset
                               textcoords="offset points",
                               ha='center', va='bottom')
        
        autolabel(rects1)
        autolabel(rects2)
        
        self.figure.tight_layout()
        self.canvas.draw()
    
    def _clear_all(self):
        self.images = []
        self.results = []
        self.ground_truth = {}
        
        # 清空界面
        for widget in self.preview_frame.winfo_children():
            widget.destroy()
        
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)
        
        self.stats_label.config(text="等待识别...")
        self._update_chart([])
        self._update_status("已清空所有数据")
    
    def _update_status(self, message):
        self.status_bar.config(text=message)
        self.root.update()

if __name__ == "__main__":
    root = tk.Tk()
    app = GenderRecognitionApp(root)
    root.mainloop()