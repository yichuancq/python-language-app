import cv2
from mtcnn import MTCNN
import torch
from torchvision import transforms, models
import numpy as np
import logging

# 配置日志
logging.basicConfig(level=logging.DEBUG,
                    format='%(asctime)s - %(levelname)s - %(message)s')

# 加载 MTCNN 人脸检测器
detector = MTCNN()

# 加载预训练的 ResNet 模型进行性别分类
model = models.resnet18(pretrained=False)
num_ftrs = model.fc.in_features
model.fc = torch.nn.Linear(num_ftrs, 2)
# 这里需要替换为实际的预训练模型文件路径
try:
    logging.info("尝试加载预训练的性别分类模型")
    model.load_state_dict(torch.load('gender_model.pth'))
    # model.load_state_dict(torch.load('D:\\DataSource\\gender_model.pth'))
    model.eval()
    logging.info("成功加载预训练的性别分类模型")
except Exception as e:
    logging.error(f"加载预训练模型时出错: {e}")
    raise

# 定义图像预处理转换，增加数据增强
preprocess = transforms.Compose([
    transforms.ToPILImage(),
    transforms.RandomRotation(10),  # 随机旋转
    transforms.RandomHorizontalFlip(),  # 随机水平翻转
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
])


def check_face_and_gender(image_path):
    try:
        logging.info(f"开始处理图片: {image_path}")
        # 读取图像
        logging.info("尝试读取图片")
        image = cv2.cvtColor(cv2.imread(image_path), cv2.COLOR_BGR2RGB)
        if image is None:
            logging.error(f"无法读取图片: {image_path}")
            return
        logging.info("成功读取图片")

        # 检测人脸
        faces = detector.detect_faces(image)

        if not faces:
            logging.info("图片中未检测到人脸。")
            return

        for index, face in enumerate(faces):
            # 人脸质量评估，过滤掉置信度低的人脸
            if face['confidence'] < 0.9:
                logging.info(f"第 {index + 1} 个人脸置信度低，跳过。")
                continue

            logging.info(f"检测到第 {index + 1} 个人脸")
            # 获取人脸的边界框
            x, y, w, h = face['box']
            face_image = image[y:y + h, x:x + w]

            # 预处理人脸图像
            input_tensor = preprocess(face_image)
            input_batch = input_tensor.unsqueeze(0)

            # 进行性别预测
            with torch.no_grad():
                output = model(input_batch)
                _, predicted = torch.max(output.data, 1)
                gender = "男" if predicted.item() == 0 else "女"

            logging.info(f"第 {index + 1} 个人脸，性别为: {gender}")

    except Exception as e:
        logging.error(f"处理图片时发生错误: {e}")


# 调用函数并传入图片路径
# image_path = 'C:\\Users\\yichuan\\Downloads\\ai_pic\\2\\boy1.png'
image_path = 'C:\\Users\\yichuan\\Downloads\\ai_pic\\2\\man4.png'
# image_path = 'C:\\Users\\yichuan\\Downloads\\ai_pic\\2\\girl1.png'
check_face_and_gender(image_path)
    