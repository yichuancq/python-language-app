import cv2
import time
import logging
import datetime

# 配置日志
logging.basicConfig(
    filename='motion_detection.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

def detect_motion():
    # 初始化摄像头
    cap = cv2.VideoCapture(0)
    
    # 检查摄像头是否成功打开
    if not cap.isOpened():
        logging.error("无法打开摄像头")
        print("无法打开摄像头")
        return
    
    # 初始化背景减除器
    fgbg = cv2.createBackgroundSubtractorMOG2(
        history=500,
        varThreshold=100,
        detectShadows=False
    )
    
    # 初始化参数
    min_contour_area = 1000  # 最小轮廓面积，小于此面积的运动区域将被忽略
    frame_count = 0
    motion_start_time = None
    motion_detected = False
    
    logging.info("开始监控")
    print("开始监控... 按 'q' 退出")
    
    while True:
        ret, frame = cap.read()
        
        if not ret:
            logging.warning("无法获取帧，退出")
            print("无法获取帧，退出")
            break
        
        frame_count += 1
        
        # 调整帧大小以提高处理速度
        frame = cv2.resize(frame, (640, 480))
        
        # 应用背景减除
        fgmask = fgbg.apply(frame)
        
        # 对前景掩码进行形态学操作，减少噪声
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        fgmask = cv2.morphologyEx(fgmask, cv2.MORPH_OPEN, kernel)
        fgmask = cv2.morphologyEx(fgmask, cv2.MORPH_CLOSE, kernel)
        
        # 寻找轮廓
        contours, _ = cv2.findContours(fgmask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        current_motion = False
        
        # 遍历轮廓并绘制边界框
        for contour in contours:
            if cv2.contourArea(contour) < min_contour_area:
                continue
                
            # 计算轮廓的边界框
            (x, y, w, h) = cv2.boundingRect(contour)
            
            # 绘制红色边界框
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 0, 255), 2)
            
            current_motion = True
        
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
        
        # 显示当前帧和前景掩码
        cv2.imshow('原始视频', frame)
        cv2.imshow('运动检测', fgmask)
        
        # 按 'q' 键退出循环
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    # 释放资源
    cap.release()
    cv2.destroyAllWindows()
    logging.info("监控已停止")

if __name__ == "__main__":
    detect_motion()    