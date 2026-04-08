import sys
import cv2
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QPushButton, QLabel, 
                            QVBoxLayout, QHBoxLayout, QFileDialog, QWidget, 
                            QMessageBox, QComboBox, QGridLayout)
from PyQt5.QtGui import QPixmap, QImage
from PyQt5.QtCore import Qt
import os

class YOLOv3Detector:
    def __init__(self, weights_path, config_path, classes_path):
        self.weights_path = weights_path
        self.config_path = config_path
        self.classes_path = classes_path
        self.net = None
        self.classes = []
        self.output_layers = []
        self.load_model()
        
    def load_model(self):
        # 检查文件是否存在
        for file_path in [self.weights_path, self.config_path, self.classes_path]:
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"文件不存在: {file_path}")
        
        # 加载类别名称
        with open(self.classes_path, 'r') as f:
            self.classes = [line.strip() for line in f.readlines()]
            
        # 加载 YOLOv3 网络
        self.net = cv2.dnn.readNet(self.weights_path, self.config_path)
        
        # 获取输出层名称
        layer_names = self.net.getLayerNames()
        self.output_layers = [layer_names[i - 1] for i in self.net.getUnconnectedOutLayers()]
        
    def detect(self, img, confidence_threshold=0.5, nms_threshold=0.4):
        height, width, channels = img.shape
        
        # 预处理图像
        blob = cv2.dnn.blobFromImage(img, 0.00392, (416, 416), (0, 0, 0), True, crop=False)
        self.net.setInput(blob)
        
        # 前向传播获取检测结果
        outs = self.net.forward(self.output_layers)
        
        # 初始化检测结果列表
        class_ids = []
        confidences = []
        boxes = []
        
        # 处理检测结果
        for out in outs:
            for detection in out:
                scores = detection[5:]
                class_id = np.argmax(scores)
                confidence = scores[class_id]
                
                if confidence > confidence_threshold:
                    # 目标检测框坐标
                    center_x = int(detection[0] * width)
                    center_y = int(detection[1] * height)
                    w = int(detection[2] * width)
                    h = int(detection[3] * height)
                    
                    # 矩形框左上角坐标
                    x = int(center_x - w / 2)
                    y = int(center_y - h / 2)
                    
                    boxes.append([x, y, w, h])
                    confidences.append(float(confidence))
                    class_ids.append(class_id)
        
        # 非极大值抑制，消除重叠框
        indexes = cv2.dnn.NMSBoxes(boxes, confidences, confidence_threshold, nms_threshold)
        
        results = []
        if len(indexes) > 0:
            for i in indexes.flatten():
                x, y, w, h = boxes[i]
                label = str(self.classes[class_ids[i]])
                confidence = confidences[i]
                results.append({
                    'label': label,
                    'confidence': confidence,
                    'box': (x, y, w, h)
                })
        
        return results

class ClothingDetectorApp(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # 模型文件路径（需要提前下载）
        self.weights_path = 'yolov3.weights'
        self.config_path = 'yolov3.cfg'
        self.classes_path = 'coco.names'
        
        # 服装类别列表（COCO数据集中的相关类别）
        self.clothing_classes = ['person', 'backpack', 'umbrella', 'handbag', 'tie', 'suitcase', 
                                'frisbee', 'skis', 'snowboard', 'sports ball', 'kite', 'baseball bat', 
                                'baseball glove', 'skateboard', 'surfboard', 'tennis racket', 
                                'bottle', 'wine glass', 'cup', 'fork', 'knife', 'spoon', 'bowl', 
                                'banana', 'apple', 'sandwich', 'orange', 'broccoli', 'carrot', 
                                'hot dog', 'pizza', 'donut', 'cake']
        
        self.detector = None
        self.current_image = None
        self.detection_results = []
        
        self.init_ui()
        
    def init_ui(self):
        # 设置窗口标题和大小
        self.setWindowTitle('YOLOv3 服装检测应用')
        self.setGeometry(100, 100, 1200, 800)
        
        # 创建主布局
        main_layout = QHBoxLayout()
        
        # 左侧控制面板布局
        control_layout = QVBoxLayout()
        
        # 模型加载部分
        model_group = QVBoxLayout()
        model_label = QLabel('模型设置')
        model_label.setStyleSheet('font-weight: bold')
        model_group.addWidget(model_label)
        
        weights_label = QLabel('权重文件:')
        self.weights_edit = QLabel(self.weights_path)
        weights_btn = QPushButton('浏览...')
        weights_btn.clicked.connect(self.browse_weights)
        
        config_label = QLabel('配置文件:')
        self.config_edit = QLabel(self.config_path)
        config_btn = QPushButton('浏览...')
        config_btn.clicked.connect(self.browse_config)
        
        classes_label = QLabel('类别文件:')
        self.classes_edit = QLabel(self.classes_path)
        classes_btn = QPushButton('浏览...')
        classes_btn.clicked.connect(self.browse_classes)
        
        load_btn = QPushButton('加载模型')
        load_btn.clicked.connect(self.load_model)
        
        model_layout = QGridLayout()
        model_layout.addWidget(weights_label, 0, 0)
        model_layout.addWidget(self.weights_edit, 0, 1)
        model_layout.addWidget(weights_btn, 0, 2)
        model_layout.addWidget(config_label, 1, 0)
        model_layout.addWidget(self.config_edit, 1, 1)
        model_layout.addWidget(config_btn, 1, 2)
        model_layout.addWidget(classes_label, 2, 0)
        model_layout.addWidget(self.classes_edit, 2, 1)
        model_layout.addWidget(classes_btn, 2, 2)
        model_layout.addWidget(load_btn, 3, 0, 1, 3)
        
        model_group.addLayout(model_layout)
        control_layout.addLayout(model_group)
        
        # 图像操作部分
        image_group = QVBoxLayout()
        image_label = QLabel('图像操作')
        image_label.setStyleSheet('font-weight: bold')
        image_group.addWidget(image_label)
        
        # 显式保存按钮引用
        self.load_image_btn = QPushButton('加载图像')
        self.load_image_btn.clicked.connect(self.load_image)
        
        self.detect_btn = QPushButton('检测服装')
        self.detect_btn.clicked.connect(self.detect_clothing)
        self.detect_btn.setEnabled(False)  # 初始禁用，直到加载模型和图像
        
        self.save_btn = QPushButton('保存结果')
        self.save_btn.clicked.connect(self.save_result)
        self.save_btn.setEnabled(False)  # 初始禁用，直到有检测结果
        
        # 置信度阈值选择
        threshold_label = QLabel('置信度阈值:')
        self.threshold_combo = QComboBox()
        for i in range(5, 10):
            self.threshold_combo.addItem(f'{i/10:.1f}', i/10)
        self.threshold_combo.setCurrentIndex(2)  # 默认0.7
        
        image_layout = QVBoxLayout()
        image_layout.addWidget(self.load_image_btn)
        image_layout.addWidget(threshold_label)
        image_layout.addWidget(self.threshold_combo)
        image_layout.addWidget(self.detect_btn)
        image_layout.addWidget(self.save_btn)
        
        image_group.addLayout(image_layout)
        control_layout.addLayout(image_group)
        
        # 检测结果统计
        results_group = QVBoxLayout()
        results_label = QLabel('检测结果统计')
        results_label.setStyleSheet('font-weight: bold')
        results_group.addWidget(results_label)
        
        self.results_text = QLabel('未检测到服装')
        self.results_text.setWordWrap(True)
        self.results_text.setAlignment(Qt.AlignTop)
        self.results_text.setMinimumHeight(200)
        self.results_text.setFrameStyle(1)  # 边框样式
        
        results_group.addWidget(self.results_text)
        control_layout.addLayout(results_group)
        
        control_layout.addStretch()
        
        # 将控制面板添加到主布局
        control_widget = QWidget()
        control_widget.setLayout(control_layout)
        control_widget.setMinimumWidth(300)
        main_layout.addWidget(control_widget)
        
        # 右侧图像显示区域
        self.image_label = QLabel('请加载图像')
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet('border: 1px solid #cccccc; background-color: #f0f0f0;')
        main_layout.addWidget(self.image_label, 1)
        
        # 设置中央窗口
        central_widget = QWidget()
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)
        
        # 状态栏
        self.statusBar().showMessage('就绪')
        
        # 初始化模型加载状态
        self.model_loaded = False
    
    def browse_weights(self):
        file_path, _ = QFileDialog.getOpenFileName(self, '选择权重文件', '', 'Weights Files (*.weights)')
        if file_path:
            self.weights_path = file_path
            self.weights_edit.setText(file_path)
    
    def browse_config(self):
        file_path, _ = QFileDialog.getOpenFileName(self, '选择配置文件', '', 'Config Files (*.cfg)')
        if file_path:
            self.config_path = file_path
            self.config_edit.setText(file_path)
    
    def browse_classes(self):
        file_path, _ = QFileDialog.getOpenFileName(self, '选择类别文件', '', 'Text Files (*.names)')
        if file_path:
            self.classes_path = file_path
            self.classes_edit.setText(file_path)
    
    def load_model(self):
        # 检查所有模型文件是否存在
        for file_path, file_type in [(self.weights_path, '权重文件'), 
                                     (self.config_path, '配置文件'), 
                                     (self.classes_path, '类别文件')]:
            if not os.path.exists(file_path):
                QMessageBox.critical(self, '错误', f'找不到{file_type}: {file_path}')
                return
        
        try:
            self.statusBar().showMessage('加载模型中...')
            self.detector = YOLOv3Detector(self.weights_path, self.config_path, self.classes_path)
            self.model_loaded = True
            self.statusBar().showMessage('模型加载成功')
            QMessageBox.information(self, '成功', '模型加载成功！')
            
            # 启用检测按钮（如果已加载图像）
            if self.current_image is not None:
                self.detect_btn.setEnabled(True)
        except Exception as e:
            self.statusBar().showMessage('模型加载失败')
            QMessageBox.critical(self, '错误', f'模型加载失败: {str(e)}')
    
    def load_image(self):
        file_path, _ = QFileDialog.getOpenFileName(self, '选择图像文件', '', 'Image Files (*.png *.jpg *.jpeg)')
        if file_path:
            if not os.path.exists(file_path):
                QMessageBox.critical(self, '错误', f'文件不存在: {file_path}')
                return
                
            try:
                # 尝试使用Pillow加载图像，提供更好的错误处理
                from PIL import Image
                pil_img = Image.open(file_path)
                
                # 验证图像文件完整性
                pil_img.verify()
                pil_img = Image.open(file_path)  # 验证后需要重新打开
                
                # 转换为OpenCV格式
                self.current_image = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
                
                # 显示图像
                self.display_image(self.current_image)
                self.statusBar().showMessage(f'已加载图像: {os.path.basename(file_path)}')
                self.results_text.setText('未检测到服装')
                
                # 启用检测按钮（如果已加载模型）
                if self.model_loaded:
                    self.detect_btn.setEnabled(True)
                    
                # 禁用保存按钮
                self.save_btn.setEnabled(False)
                
            except Exception as e:
                QMessageBox.critical(self, '错误', f'加载图像失败: {str(e)}')
    
    def detect_clothing(self):
        if self.current_image is None or self.detector is None:
            return
        
        try:
            self.statusBar().showMessage('正在检测服装...')
            
            # 获取当前置信度阈值
            confidence_threshold = self.threshold_combo.currentData()
            
            # 执行检测
            self.detection_results = self.detector.detect(self.current_image, confidence_threshold)
            
            # 筛选出服装相关类别
            clothing_results = [res for res in self.detection_results 
                               if res['label'] in self.clothing_classes]
            
            # 绘制检测结果
            result_image = self.draw_detection_results(self.current_image.copy(), clothing_results)
            
            # 显示结果图像
            self.display_image(result_image)
            
            # 更新结果统计
            self.update_results_text(clothing_results)
            
            # 启用保存按钮
            self.save_btn.setEnabled(True)
            
            self.statusBar().showMessage(f'检测完成，发现 {len(clothing_results)} 个服装对象')
            
        except Exception as e:
            QMessageBox.critical(self, '错误', f'检测失败: {str(e)}')
            self.statusBar().showMessage('检测失败')
    
    def draw_detection_results(self, img, results):
        # 定义不同类别的颜色
        colors = np.random.uniform(0, 255, size=(len(self.clothing_classes), 3))
        
        for result in results:
            label = result['label']
            confidence = result['confidence']
            x, y, w, h = result['box']
            
            # 获取类别索引
            class_index = self.clothing_classes.index(label)
            
            # 获取颜色
            color = colors[class_index]
            
            # 绘制边界框
            cv2.rectangle(img, (x, y), (x + w, y + h), color, 2)
            
            # 绘制标签和置信度
            label_text = f'{label}: {confidence:.2f}'
            cv2.putText(img, label_text, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        
        return img
    
    def update_results_text(self, results):
        if not results:
            self.results_text.setText('未检测到服装')
            return
        
        # 统计各类别的数量
        class_counts = {}
        for result in results:
            label = result['label']
            class_counts[label] = class_counts.get(label, 0) + 1
        
        # 生成统计文本
        text = "检测结果统计:\n"
        for label, count in class_counts.items():
            text += f"- {label}: {count}个\n"
        
        text += f"\n总计: {len(results)}个服装对象"
        
        self.results_text.setText(text)
    
    def display_image(self, img):
        # 将OpenCV的BGR格式转换为RGB
        rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        # 获取图像尺寸
        height, width, channel = rgb_img.shape
        bytes_per_line = 3 * width
        
        # 创建QImage对象
        q_img = QImage(rgb_img.data, width, height, bytes_per_line, QImage.Format_RGB888)
        
        # 调整图像大小以适应显示区域
        max_width = self.image_label.width()
        max_height = self.image_label.height()
        
        scaled_img = q_img.scaled(max_width, max_height, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        
        # 显示图像
        self.image_label.setPixmap(QPixmap.fromImage(scaled_img))
    
    def save_result(self):
        if self.current_image is None or not self.detection_results:
            return
        
        file_path, _ = QFileDialog.getSaveFileName(self, '保存结果图像', '', 'Image Files (*.png *.jpg *.jpeg)')
        if file_path:
            try:
                # 绘制检测结果
                result_image = self.draw_detection_results(self.current_image.copy(), self.detection_results)
                
                # 保存图像
                cv2.imwrite(file_path, result_image)
                
                self.statusBar().showMessage(f'结果已保存至: {file_path}')
                QMessageBox.information(self, '成功', '结果保存成功！')
            except Exception as e:
                QMessageBox.critical(self, '错误', f'保存失败: {str(e)}')
                self.statusBar().showMessage('保存失败')

def main():
    # 确保中文显示正常
    import matplotlib
    matplotlib.use('Agg')
    
    app = QApplication(sys.argv)
    window = ClothingDetectorApp()
    window.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()    
# 主要修改内容：
# 修复了按钮引用问题，使用显式的实例变量保存按钮引用
# 增强了文件存在性检查和错误处理
# 使用 Pillow 库替代 OpenCV 直接加载图像，提供更好的错误信息
# 改进了 UI 初始化流程，确保控件正确初始化
# 使用说明与之前相同，但现在程序应该能够正确加载图像并执行服装检测。如果遇到任何问题，请提供具体的错误信息以便进一步诊断。