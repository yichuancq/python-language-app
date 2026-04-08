import pyautogui  # 导入 pyautogui 库，用于进行屏幕截图和鼠标操作
from PIL import Image  # 从 PIL 库导入 Image 模块，用于处理图像
import cv2  # 导入 OpenCV 库，用于图像显示和处理
import numpy as np  # 导入 numpy 库，用于数值计算和数组操作
import easyocr  # 导入 easyocr 库，用于进行文字识别
import logging  # 导入 logging 库，用于记录程序运行信息
import os  # 导入 os 库，用于处理文件路径

# 配置日志
# 设置日志级别为 INFO，即记录所有信息级别的日志
# 日志格式为包含时间、日志级别和日志消息
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# 全局变量
# 初始化起始点为 None，用于记录鼠标选择区域的起始坐标
start_point = None
# 初始化结束点为 None，用于记录鼠标选择区域的结束坐标
end_point = None
# 初始化绘制状态为 False，表示当前没有进行绘制操作
is_drawing = False


# 定义鼠标事件处理函数，用于处理鼠标点击和移动事件
def draw_rectangle(event, x, y, flags, param):
    # 声明使用全局变量 start_point、end_point 和 is_drawing
    global start_point, end_point, is_drawing
    # 当鼠标左键按下时
    if event == cv2.EVENT_LBUTTONDOWN:
        # 设置绘制状态为 True，表示开始绘制
        is_drawing = True
        # 记录鼠标点击的坐标作为起始点
        start_point = (x, y)
    # 当鼠标移动时
    elif event == cv2.EVENT_MOUSEMOVE:
        # 如果正在绘制状态
        if is_drawing:
            # 不断更新结束点的坐标
            end_point = (x, y)
    # 当鼠标左键释放时
    elif event == cv2.EVENT_LBUTTONUP:
        # 设置绘制状态为 False，表示绘制结束
        is_drawing = False
        # 记录鼠标释放的坐标作为结束点
        end_point = (x, y)


# 定义显示选择窗口的函数，用于显示屏幕截图并允许用户选择区域
def show_selection_window(screen_np):
    # 创建一个名为 'Select Area' 的窗口
    cv2.namedWindow('Select Area')
    # 为 'Select Area' 窗口设置鼠标事件处理函数
    cv2.setMouseCallback('Select Area', draw_rectangle)

    # 进入循环，不断更新窗口显示
    while True:
        # 复制屏幕截图，避免修改原始图像
        temp_img = screen_np.copy()
        # 如果起始点和结束点都已设置
        if start_point and end_point:
            # 在临时图像上绘制一个绿色的矩形，表示选择区域
            cv2.rectangle(temp_img, start_point, end_point, (0, 255, 0), 2)
        # 在 'Select Area' 窗口中显示临时图像
        cv2.imshow('Select Area', temp_img)
        # 等待 1 毫秒，获取用户按键信息
        key = cv2.waitKey(1)
        # 如果用户按下 ESC 键
        if key == 27:  # 按 ESC 键退出
            # 跳出循环
            break
        # 如果用户按下回车键
        elif key == 13:  # 按回车键确认选择
            # 跳出循环
            break
        # 检查 'Select Area' 窗口是否被关闭
        if cv2.getWindowProperty('Select Area', cv2.WND_PROP_VISIBLE) < 1:
            # 如果窗口被关闭，跳出循环
            break

    # 关闭所有 OpenCV 窗口
    cv2.destroyAllWindows()


# 定义裁剪选择区域的函数，用于从屏幕截图中裁剪出用户选择的区域，并保存截图
def crop_selected_area(screen):
    # 如果起始点和结束点都已设置
    if start_point and end_point:
        # 提取起始点的 x 和 y 坐标
        x1, y1 = start_point
        # 提取结束点的 x 和 y 坐标
        x2, y2 = end_point
        # 确保 x1 是较小的 x 坐标
        x1, x2 = min(x1, x2), max(x1, x2)
        # 确保 y1 是较小的 y 坐标
        y1, y2 = min(y1, y2), max(y1, y2)
        # 从屏幕截图中裁剪出选择的区域
        cropped = screen.crop((x1, y1, x2, y2))
        try:
            # 生成保存的文件名
            screenshot_filename = "screenshot.png"
            # 获取当前脚本所在的目录
            current_dir = os.path.dirname(os.path.abspath(__file__))
            # 拼接完整的保存路径
            save_path = os.path.join(current_dir, screenshot_filename)
            # 保存裁剪后的截图
            cropped.save(save_path)
            logging.info(f"截图已保存到 {save_path}")
        except Exception as e:
            logging.error(f"保存截图时出现错误: {e}")
        return cropped
    # 如果起始点或结束点未设置，返回 None
    return None


# 定义进行文字识别的函数，用于对裁剪后的图像进行文字识别
def perform_ocr(cropped_np):
    try:
        # 创建一个 easyocr 阅读器，支持中文和英文识别
        reader = easyocr.Reader(['ch_sim', 'en'])
        # 对裁剪后的图像进行文字识别
        result = reader.readtext(cropped_np)
        # 将识别结果中的文字提取出来并拼接成一个字符串
        text = ' '.join([item[1] for item in result])
        # 如果识别出的文字不为空
        if text.strip():
            # 返回识别出的文字
            return text
        else:
            # 记录未识别到文字的信息
            logging.info("未识别到文字")
            # 返回 None
            return None
    except Exception as e:
        # 记录文字识别过程中出现的错误信息
        logging.error(f"文字识别出现错误: {e}")
        # 返回 None
        return None


# 定义截图并进行文字识别的主函数
def screenshot_and_ocr():
    try:
        # 对整个屏幕进行截图
        screen = pyautogui.screenshot()
        # 将截图转换为 numpy 数组
        screen_np = np.array(screen)
        # 将图像的颜色空间从 RGB 转换为 BGR（OpenCV 默认使用 BGR 格式）
        screen_np = cv2.cvtColor(screen_np, cv2.COLOR_RGB2BGR)

        # 调用 show_selection_window 函数，显示选择窗口
        show_selection_window(screen_np)

        # 调用 crop_selected_area 函数，裁剪出用户选择的区域
        cropped = crop_selected_area(screen)
        # 如果成功裁剪出区域
        if cropped:
            # 将裁剪后的图像转换为 numpy 数组
            cropped_np = np.array(cropped)
            # 调用 perform_ocr 函数，对裁剪后的图像进行文字识别
            return perform_ocr(cropped_np)
        else:
            # 记录未选择有效区域的信息
            logging.info("未选择有效区域")
            # 返回 None
            return None

    except Exception as e:
        # 记录程序运行过程中出现的错误信息
        logging.error(f"出现错误: {e}")
        # 返回 None
        return None


# 程序入口
if __name__ == "__main__":
    # 调用 screenshot_and_ocr 函数进行截图和文字识别
    result = screenshot_and_ocr()
    # 如果识别出了文字
    if result:
        # 记录识别出文字的信息
        logging.info("识别出的文字为:")
        # 记录识别出的具体文字
        logging.info(result)
    