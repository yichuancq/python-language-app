import pyautogui
from PIL import Image
import cv2
import numpy as np
import easyocr

# 全局变量
start_point = None
end_point = None
is_drawing = False


def draw_rectangle(event, x, y, flags, param):
    global start_point, end_point, is_drawing
    if event == cv2.EVENT_LBUTTONDOWN:
        is_drawing = True
        start_point = (x, y)
    elif event == cv2.EVENT_MOUSEMOVE:
        if is_drawing:
            end_point = (x, y)
    elif event == cv2.EVENT_LBUTTONUP:
        is_drawing = False
        end_point = (x, y)


def screenshot_and_ocr():
    try:
        # 显示屏幕截图供用户选择区域
        screen = pyautogui.screenshot()
        screen_np = np.array(screen)
        screen_np = cv2.cvtColor(screen_np, cv2.COLOR_RGB2BGR)

        cv2.namedWindow('Select Area')
        cv2.setMouseCallback('Select Area', draw_rectangle)

        while True:
            temp_img = screen_np.copy()
            if start_point and end_point:
                cv2.rectangle(temp_img, start_point, end_point, (0, 255, 0), 2)
            cv2.imshow('Select Area', temp_img)
            key = cv2.waitKey(1)
            if key == 27:  # 按 ESC 键退出
                break
            elif key == 13:  # 按回车键确认选择
                break

        cv2.destroyAllWindows()

        if start_point and end_point:
            x1, y1 = start_point
            x2, y2 = end_point
            x1, x2 = min(x1, x2), max(x1, x2)
            y1, y2 = min(y1, y2), max(y1, y2)
            cropped = screen.crop((x1, y1, x2, y2))
            cropped_np = np.array(cropped)

            # 使用 easyocr 进行文字识别
            reader = easyocr.Reader(['ch_sim', 'en'])  # 支持中文和英文
            result = reader.readtext(cropped_np)
            text = ' '.join([item[1] for item in result])

            if text.strip():
                return text
            else:
                print("未识别到文字")
                return None
        else:
            print("未选择有效区域")
            return None

    except Exception as e:
        print(f"出现错误: {e}")
        return None


if __name__ == "__main__":
    result = screenshot_and_ocr()
    if result:
        print("识别出的文字为:")
        print(result)
    