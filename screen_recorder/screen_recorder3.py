import cv2  # 导入 OpenCV 库，用于视频处理
import numpy as np  # 导入 NumPy 库，用于数值计算
import pyautogui  # 导入 pyautogui 库，用于屏幕截图
import tkinter as tk  # 导入 Tkinter 库，用于创建 GUI 界面
from tkinter import messagebox, ttk  # 从 Tkinter 导入 messagebox 和 ttk 模块
import time  # 导入 time 库，用于时间处理
import threading  # 导入 threading 库，用于多线程编程
import os  # 导入 os 库，用于文件和目录操作


class ScreenRecorder:
    def __init__(self):
        self.root = tk.Tk()  # 创建 Tkinter 主窗口
        self.root.title("屏幕录制器")  # 设置窗口标题

        # 设置窗口大小为 800x600
        window_width = 500
        window_height = 300
        # 获取屏幕宽度和高度
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        # 计算窗口居中的坐标
        x_coordinate = int((screen_width / 2) - (window_width / 2))
        y_coordinate = int((screen_height / 2) - (window_height / 2))
        # 设置窗口位置和大小
        self.root.geometry(f"{window_width}x{window_height}+{x_coordinate}+{y_coordinate}")

        # 设置样式
        style = ttk.Style()
        # 配置按钮样式，设置字体为 Arial，大小为 14，内边距为 10
        style.configure('TButton', font=('Arial', 14), padding=10, background='#4CAF50', foreground='blue')
        style.map('TButton', background=[('active', '#45a049')])
        # 配置标签样式，设置字体为 Arial，大小为 16
        style.configure('TLabel', font=('Arial', 16))
        # 配置单选按钮样式
        style.configure('TRadiobutton', font=('Arial', 14))

        # 录制状态标志
        self.is_recording = False  # 记录是否正在录制
        self.is_paused = False  # 记录是否暂停录制
        self.start_time = None  # 记录录制开始时间
        self.elapsed_time = 0  # 记录已录制的时长

        # 分辨率选项
        self.resolutions = {
            "640P": (640, 360),
            "1080P": (1920, 1080),
            "4K": (3840, 2160)
        }
        self.selected_resolution = tk.StringVar()  # 创建一个 StringVar 变量，用于存储用户选择的分辨率
        self.selected_resolution.set("1080P")  # 默认选择 1080P 分辨率

        # 分辨率选择框架
        resolution_frame = ttk.Frame(self.root)
        resolution_frame.pack(pady=10)

        resolution_label = ttk.Label(resolution_frame, text="选择分辨率:")  # 创建分辨率选择标签
        resolution_label.pack(side=tk.LEFT, padx=10)

        for res in self.resolutions.keys():
            radio_button = ttk.Radiobutton(resolution_frame, text=res, variable=self.selected_resolution, value=res)
            radio_button.pack(side=tk.LEFT, padx=5)

        # 视频格式选项
        self.video_formats = {
            "MP4": "mp4v",
            "AVI": "XVID",
            "WMV": "WMV1",
            "MKV": "X264"
        }
        self.selected_format = tk.StringVar()  # 创建一个 StringVar 变量，用于存储用户选择的视频格式
        self.selected_format.set("MP4")  # 默认选择 MP4 格式

        # 视频格式选择框架
        format_frame = ttk.Frame(self.root)
        format_frame.pack(pady=10)

        format_label = ttk.Label(format_frame, text="选择视频格式:")  # 创建视频格式选择标签
        format_label.pack(side=tk.LEFT, padx=10)

        for fmt in self.video_formats.keys():
            radio_button = ttk.Radiobutton(format_frame, text=fmt, variable=self.selected_format, value=fmt)
            radio_button.pack(side=tk.LEFT, padx=5)

        # 视频编码器和输出文件
        # 初始化输出文件路径，先不包含时间信息
        self.base_output_name = "screen_record"
        self.output_path = None
        # 初始化视频写入对象，这里先使用屏幕原始大小，后续根据用户选择的分辨率进行调整
        self.out = None

        # 按钮框架
        button_frame = ttk.Frame(self.root)
        button_frame.pack(pady=20)

        self.start_button = ttk.Button(button_frame, text="开始录制", command=self.start_recording)  # 创建开始录制按钮
        self.start_button.pack(side=tk.LEFT, padx=10)

        self.pause_button = ttk.Button(button_frame, text="暂停录制", command=self.pause_recording, state=tk.DISABLED)  # 创建暂停录制按钮，初始状态为禁用
        self.pause_button.pack(side=tk.LEFT, padx=10)

        self.time_label = ttk.Label(self.root, text="录制时长: 0:00")  # 创建录制时长标签
        self.time_label.pack(pady=20)

        # 启动计时更新线程
        self.timer_thread = threading.Thread(target=self.update_timer)  # 创建计时更新线程
        self.timer_thread.daemon = True  # 设置线程为守护线程
        self.timer_thread.start()  # 启动线程

    def start_recording(self):
        if not self.is_recording:
            self.is_recording = True  # 设置录制状态为正在录制
            self.start_time = time.time()  # 记录录制开始时间
            self.elapsed_time = 0  # 重置录制时长为 0
            self.start_button.config(text="停止录制", command=self.stop_recording)  # 修改开始按钮文本为停止录制，并修改点击事件
            self.pause_button.config(state=tk.NORMAL)  # 启用暂停按钮

            # 根据当前时间生成带时分秒的文件名
            current_time = time.strftime("%H%M%S")
            selected_format_ext = self.selected_format.get().lower()
            output_filename = f"{self.base_output_name}_{current_time}.{selected_format_ext}"
            self.output_path = os.path.join(os.getcwd(), output_filename)

            # 根据用户选择的分辨率和视频格式调整视频写入对象
            selected_size = self.resolutions[self.selected_resolution.get()]  # 获取用户选择的分辨率
            fourcc = cv2.VideoWriter_fourcc(*self.video_formats[self.selected_format.get()])  # 获取用户选择的视频格式对应的编码器
            # 将帧率调整为 25 帧每秒，可根据需要调整为 24 或 30
            self.out = cv2.VideoWriter(self.output_path, fourcc, 30.0, selected_size)  
            # 启动录制线程
            self.recording_thread = threading.Thread(target=self.record_screen)  # 创建录制线程
            self.recording_thread.daemon = True  # 设置线程为守护线程
            self.recording_thread.start()  # 启动线程

    def pause_recording(self):
        if self.is_recording:
            if not self.is_paused:
                self.is_paused = True  # 设置暂停状态为已暂停
                self.pause_button.config(text="继续录制")  # 修改暂停按钮文本为继续录制
            else:
                self.is_paused = False  # 设置暂停状态为未暂停
                self.start_time = time.time() - self.elapsed_time  # 重新计算录制开始时间
                self.pause_button.config(text="暂停录制")  # 修改暂停按钮文本为暂停录制

    def stop_recording(self):
        if self.is_recording:
            self.is_recording = False  # 设置录制状态为未录制
            self.start_button.config(text="开始录制", command=self.start_recording)  # 修改开始按钮文本为开始录制，并修改点击事件
            self.pause_button.config(text="暂停录制", state=tk.DISABLED)  # 修改暂停按钮文本为暂停录制，并禁用按钮
            self.out.release()  # 释放视频写入对象
            messagebox.showinfo("录制完成", f"视频已保存到 {self.output_path}")  # 弹出消息框提示录制完成

    def record_screen(self):
        while self.is_recording:
            if not self.is_paused:
                img = pyautogui.screenshot()  # 进行屏幕截图
                frame = np.array(img)  # 将截图转换为 NumPy 数组
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)  # 将图像颜色空间从 BGR 转换为 RGB

                # 根据用户选择的分辨率调整帧大小
                selected_size = self.resolutions[self.selected_resolution.get()]  # 获取用户选择的分辨率
                frame = cv2.resize(frame, selected_size)  # 调整帧大小

                self.out.write(frame)  # 将帧写入视频文件
            time.sleep(0.04)  # 线程休眠 0.04 秒，以匹配 25 帧每秒的帧率
        # 1/25 = 0.04

    def update_timer(self):
        while True:
            if self.is_recording and not self.is_paused:
                self.elapsed_time = time.time() - self.start_time  # 计算已录制的时长
                minutes = int(self.elapsed_time // 60)  # 计算分钟数
                seconds = int(self.elapsed_time % 60)  # 计算秒数
                time_str = f"录制时长: {minutes}:{seconds:02d}"  # 格式化时间字符串
                self.time_label.config(text=time_str)  # 更新录制时长标签文本
            time.sleep(1)  # 线程休眠 1 秒

    def run(self):
        self.root.mainloop()  # 启动 Tkinter 主循环


if __name__ == "__main__":
    recorder = ScreenRecorder()  # 创建 ScreenRecorder 类的实例
    recorder.run()  # 运行屏幕录制器
    