import cv2
import numpy as np
import os
import requests
import logging
import datetime
from pathlib import Path
# 修复：修正导入语句中的拼写错误
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.image import img_to_array

# 配置日志
logging.basicConfig(
    filename='emotion_detection.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

def download_model(model_url, model_path):
    """下载模型文件"""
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

def detect_emotions():
    # 模型配置
    # D:\IdeaProjects\python-language-app\model.h5
    emotion_model_name = "D:\IdeaProjects\python-language-app\model.h5"
    #  emotion_model_name = "emotion_model.h5"
    face_cascade_name = "D:\IdeaProjects\python-language-app\haarcascade_frontalface_default.xml"
    
    # 模型保存路径
    model_dir = os.path.join(os.path.expanduser("~"), ".cache", "emotion_detector")
    emotion_model_path = os.path.join(model_dir, emotion_model_name)
    face_cascade_path = os.path.join(model_dir, face_cascade_name)
    
    # 更新后的模型下载URL
    emotion_model_url = "https://github.com/muxspace/facial_expressions/raw/master/model/facial_expression_model_weights.h5"
    face_cascade_url = "https://github.com/opencv/opencv/raw/master/data/haarcascades/haarcascade_frontalface_default.xml"
    
    # 检查并下载人脸检测模型
    if not os.path.exists(face_cascade_path):
        logging.info(f"未找到人脸检测模型: {face_cascade_path}")
        print(f"未找到人脸检测模型: {Path(face_cascade_path).name}")
        if not download_model(face_cascade_url, face_cascade_path):
            logging.error("无法继续，缺少人脸检测模型")
            print("无法继续，缺少人脸检测模型")
            return
    else:
        logging.info(f"使用已存在的人脸检测模型: {face_cascade_path}")
        print(f"使用已存在的人脸检测模型: {Path(face_cascade_path).name}")
    
    # 检查并下载情绪识别模型
    if not os.path.exists(emotion_model_path):
        logging.info(f"未找到情绪识别模型: {emotion_model_path}")
        print(f"未找到情绪识别模型: {Path(emotion_model_path).name}")
        if not download_model(emotion_model_url, emotion_model_path):
            # 提供备选方案
            print("\n备选方案:")
            print("1. 手动下载模型文件:")
            print(f"   {emotion_model_url}")
            print(f"2. 将下载的文件保存到: {emotion_model_path}")
            print("3. 重新运行程序")
            logging.error("无法继续，缺少情绪识别模型")
            return
    else:
        logging.info(f"使用已存在的情绪识别模型: {emotion_model_path}")
        print(f"使用已存在的情绪识别模型: {Path(emotion_model_path).name}")
    
    # 加载模型
    try:
        face_cascade = cv2.CascadeClassifier(face_cascade_path)
        # 修复：使用兼容方式加载模型
        emotion_model = load_model(emotion_model_path, compile=False)
    except Exception as e:
        logging.error(f"模型加载失败: {str(e)}")
        print(f"模型加载失败: {str(e)}")
        return
    
    # 表情标签
    emotion_labels = ['Angry', 'Disgust', 'Fear', 'Happy', 'Sad', 'Surprise', 'Neutral']
    
    # 初始化摄像头
    cap = cv2.VideoCapture(0)
    
    # 检查摄像头是否成功打开
    if not cap.isOpened():
        logging.error("无法打开摄像头")
        print("无法打开摄像头")
        return
    
    logging.info("开始表情识别")
    print("开始表情识别... 按 'q' 退出")
    
    while True:
        ret, frame = cap.read()
        
        if not ret:
            logging.warning("无法获取帧，退出")
            print("无法获取帧，退出")
            break
        
        # 转换为灰度图像
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # 检测人脸
        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30),
            flags=cv2.CASCADE_SCALE_IMAGE
        )
        
        # 处理检测到的人脸
        for (x, y, w, h) in faces:
            # 提取人脸区域
            roi_gray = gray[y:y+h, x:x+w]
            roi_gray = cv2.resize(roi_gray, (48, 48), interpolation=cv2.INTER_AREA)
            
            if np.sum([roi_gray]) != 0:
                # 预处理图像
                roi = roi_gray.astype('float') / 255.0
                roi = img_to_array(roi)
                roi = np.expand_dims(roi, axis=0)
                roi = np.expand_dims(roi, axis=-1)  # 添加通道维度
                
                # 预测情绪
                predictions = emotion_model.predict(roi)[0]
                emotion_index = np.argmax(predictions)
                emotion = emotion_labels[emotion_index]
                confidence = predictions[emotion_index] * 100
                
                # 在人脸周围绘制矩形
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                
                # 显示情绪标签和置信度
                label = f"{emotion}: {confidence:.1f}%"
                cv2.putText(frame, label, (x, y-10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
                
                # 记录情绪检测结果
                logging.info(f"检测到表情: {emotion}, 置信度: {confidence:.1f}%")
        
        # 显示结果帧
        cv2.imshow('人脸表情情绪识别', frame)
        
        # 按 'q' 键退出循环
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    # 释放资源
    cap.release()
    cv2.destroyAllWindows()
    logging.info("表情识别已停止")

if __name__ == "__main__":
    detect_emotions()    