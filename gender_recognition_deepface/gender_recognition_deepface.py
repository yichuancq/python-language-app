# from deepface import DeepFace
# import logging

# # 配置日志
# logging.basicConfig(level=logging.DEBUG,
#                     format='%(asctime)s - %(levelname)s - %(message)s')

# def check_face_and_gender(image_path):
#     try:
#         logging.info(f"开始处理图片: {image_path}")
#         # 进行性别分析
#         result = DeepFace.analyze(img_path=image_path, actions=['gender'])

#         for face in result:
#             gender = face['gender']
#             dominant_gender = max(gender, key=gender.get)
#             logging.info(f"检测到人脸，性别为: {dominant_gender}")

#     except Exception as e:
#         logging.error(f"处理图片时发生错误: {e}")

# # 调用函数并传入图片路径
# image_path = 'C:\\Users\\yichuan\\Downloads\\ai_pic\\2\\boy1.png'
# # image_path = 'C:\\Users\\yichuan\\Downloads\\ai_pic\\2\\girl1.png'
# check_face_and_gender(image_path)
from deepface import DeepFace
import logging
import pytesseract
import cv2

# 配置日志
logging.basicConfig(level=logging.DEBUG,
                    format='%(asctime)s - %(levelname)s - %(message)s')

# 如果 Tesseract 不在系统路径中，需要指定其路径
# pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
def check_face_and_gender(image_path):
    try:
        logging.info(f"开始处理图片: {image_path}")

        # 使用 OCR 识别图像中的文字
        image = cv2.imread(image_path)
        text = pytesseract.image_to_string(image, lang='chi_sim')
        if '男' in text:
            logging.info("通过 OCR 识别，检测到性别为: 男")
            return
        elif '女' in text:
            logging.info("通过 OCR 识别，检测到性别为: 女")
            return

        # 进行性别分析
        result = DeepFace.analyze(img_path=image_path, actions=['gender'])

        for face in result:
            gender = face['gender']
            dominant_gender = max(gender, key=gender.get)
            logging.info(f"通过人脸分析，检测到人脸，性别为: {dominant_gender}")

    except Exception as e:
        logging.error(f"处理图片时发生错误: {e}")


# 调用函数并传入图片路径
image_path = 'C:\\Users\\yichuan\\Downloads\\ai_pic\\2\\boy1.png'
# image_path = 'C:\\Users\\yichuan\\Downloads\\ai_pic\\2\\girl1.png'
check_face_and_gender(image_path)
    