import cv2
import time
import logging
import datetime
import os
import requests
from pathlib import Path
from ultralytics import YOLO
import numpy as np

# 配置日志
logging.basicConfig(
    filename='motion_detection.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

def download_model(model_url, model_path):
    """下载YOLO模型文件"""
    try:
        logging.info(f"开始下载模型: {model_url}")
        print(f"开始下载模型文件: {Path(model_path).name}")
        
        # 创建保存目录
        os.makedirs(os.path.dirname(model_path), exist_ok=True)
        
        # 下载文件
        response = requests.get(model_url, stream=True)
        response.raise_for_status()
        
        with open(model_path, 'wb') as f:
            total_size = int(response.headers.get('content-length', 0))
            block_size = 1024  # 1 KB
            downloaded_size = 0
            
            for data in response.iter_content(block_size):
                f.write(data)
                downloaded_size += len(data)
                progress = int(100 * downloaded_size / total_size)
                print(f"\r下载进度: {progress}%", end="")
        
        print("\n模型下载完成")
        logging.info("模型下载完成")
        return True
        
    except Exception as e:
        logging.error(f"模型下载失败: {str(e)}")
        print(f"模型下载失败: {str(e)}")
        return False

def detect_motion():
    # 模型配置
    model_name = "yolov8n.pt"
    model_path = os.path.join(os.path.expanduser("~"), ".cache", "ultralytics", "models", model_name)
    model_url = f"https://github.com/ultralytics/assets/releases/download/v0.0.0/{model_name}"
    
    # 检查模型文件是否存在
    if not os.path.exists(model_path):
        logging.info(f"未找到模型文件: {model_path}")
        print(f"未找到模型文件: {Path(model_path).name}")
        
        # 下载模型
        if not download_model(model_url, model_path):
            logging.error("无法继续，缺少模型文件")
            print("无法继续，缺少模型文件")
            return
    else:
        logging.info(f"使用已存在的模型文件: {model_path}")
        print(f"使用已存在的模型文件: {Path(model_path).name}")
    
    # 初始化摄像头
    cap = cv2.VideoCapture(0)
    
    # 检查摄像头是否成功打开
    if not cap.isOpened():
        logging.error("无法打开摄像头")
        print("无法打开摄像头")
        return
    
    # 加载YOLOv8模型
    model = YOLO(model_path)
    
    # 定义要检测的目标类别（0:人, 15:猫, 16:狗）
    target_classes = [0, 15, 16]
    class_names = ["person", "cat", "dog"]
    
    # 初始化参数
    frame_count = 0
    motion_start_time = None
    motion_detected = False
    
    logging.info("开始监控")
    print("开始监控... 按 'q' 退出")
    
    # 跟踪上一帧的检测结果
    prev_detections = []
    
    while True:
        ret, frame = cap.read()
        
        if not ret:
            logging.warning("无法获取帧，退出")
            print("无法获取帧，退出")
            break
        
        frame_count += 1
        
        # 调整帧大小以提高处理速度
        frame = cv2.resize(frame, (640, 480))
        
        # 使用YOLOv8进行目标检测
        results = model(frame, classes=target_classes, conf=0.5)
        
        # 获取检测结果
        detections = []
        current_motion = False
        
        for result in results:
            boxes = result.boxes.cpu().numpy()
            for box in boxes:
                x1, y1, x2, y2 = box.xyxy[0].astype(int)
                # 修复：从numpy数组中提取单个元素
                cls = int(box.cls.item())
                # 修复：从numpy数组中提取单个元素
                conf = float(box.conf.item())
                
                # 绘制红色边界框
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                
                # 添加类别标签
                label = f"{class_names[cls]}: {conf:.2f}"
                cv2.putText(frame, label, (x1, y1 - 10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
                
                detections.append((cls, (x1, y1, x2, y2)))
                current_motion = True
        
        # 比较当前帧和前一帧的检测结果，判断是否有显著移动
        if prev_detections and detections:
            # 简单的移动判断：比较相同类别的边界框中心距离
            for prev_cls, prev_box in prev_detections:
                for cls, box in detections:
                    if cls == prev_cls:
                        prev_center = ((prev_box[0] + prev_box[2]) // 2, 
                                      (prev_box[1] + prev_box[3]) // 2)
                        curr_center = ((box[0] + box[2]) // 2, 
                                      (box[1] + box[3]) // 2)
                        distance = np.sqrt((curr_center[0] - prev_center[0])**2 + 
                                          (curr_center[1] - prev_center[1])**2)
                        
                        # 如果移动距离超过阈值，认为有显著移动
                        if distance > 10:
                            current_motion = True
        
        # 更新上一帧的检测结果
        prev_detections = detections
        
        # 记录运动状态变化
        if current_motion and not motion_detected:
            motion_start_time = datetime.datetime.now()
            motion_detected = True
            logging.info("检测到运动开始")
            
        if not current_motion and motion_detected:
            motion_end_time = datetime.datetime.now()
            duration = (motion_end_time - motion_start_time).total_seconds()
            logging.info(f"运动结束，持续时间: {duration:.2f}秒")
            motion_detected = False
        
        # 显示当前帧
        cv2.imshow('YOLOv8 目标检测', frame)
        
        # 按 'q' 键退出循环
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    # 释放资源
    cap.release()
    cv2.destroyAllWindows()
    logging.info("监控已停止")

if __name__ == "__main__":
    detect_motion()    