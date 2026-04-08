import cv2
import numpy as np
import pyautogui
import tkinter as tk
from tkinter import messagebox, ttk
import time
import threading
import os


class ScreenRecorder:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("屏幕录制器")

        # 设置窗口大小为 800x600
        window_width = 800
        window_height = 600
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
        style.configure('TButton', font=('Arial', 14), padding=10)
        style.configure('TLabel', font=('Arial', 16))

        # 录制状态标志
        self.is_recording = False
        self.is_paused = False
        self.start_time = None
        self.elapsed_time = 0

        # 视频编码器和输出文件
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        self.output_path = os.path.join(os.getcwd(), "screen_record.mp4")
        self.out = cv2.VideoWriter(self.output_path, fourcc, 20.0, pyautogui.size())

        # 创建 GUI 组件
        self.start_button = ttk.Button(self.root, text="开始录制", command=self.start_recording)
        self.start_button.pack(pady=20)

        self.pause_button = ttk.Button(self.root, text="暂停录制", command=self.pause_recording, state=tk.DISABLED)
        self.pause_button.pack(pady=20)

        self.time_label = ttk.Label(self.root, text="录制时长: 0:00")
        self.time_label.pack(pady=20)

        # 启动计时更新线程
        self.timer_thread = threading.Thread(target=self.update_timer)
        self.timer_thread.daemon = True
        self.timer_thread.start()

    def start_recording(self):
        if not self.is_recording:
            self.is_recording = True
            self.start_time = time.time()
            self.start_button.config(text="停止录制", command=self.stop_recording)
            self.pause_button.config(state=tk.NORMAL)

            # 启动录制线程
            self.recording_thread = threading.Thread(target=self.record_screen)
            self.recording_thread.daemon = True
            self.recording_thread.start()

    def pause_recording(self):
        if self.is_recording:
            if not self.is_paused:
                self.is_paused = True
                self.pause_button.config(text="继续录制")
            else:
                self.is_paused = False
                self.start_time = time.time() - self.elapsed_time
                self.pause_button.config(text="暂停录制")

    def stop_recording(self):
        if self.is_recording:
            self.is_recording = False
            self.start_button.config(text="开始录制", command=self.start_recording)
            self.pause_button.config(text="暂停录制", state=tk.DISABLED)
            self.out.release()
            messagebox.showinfo("录制完成", f"视频已保存到 {self.output_path}")

    def record_screen(self):
        while self.is_recording:
            if not self.is_paused:
                img = pyautogui.screenshot()
                frame = np.array(img)
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                self.out.write(frame)
            time.sleep(0.05)

    def update_timer(self):
        while True:
            if self.is_recording and not self.is_paused:
                self.elapsed_time = time.time() - self.start_time
                minutes = int(self.elapsed_time // 60)
                seconds = int(self.elapsed_time % 60)
                time_str = f"录制时长: {minutes}:{seconds:02d}"
                self.time_label.config(text=time_str)
            time.sleep(1)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    recorder = ScreenRecorder()
    recorder.run()
    