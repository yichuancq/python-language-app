import cv2
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import time


class VideoPlayer:
    def __init__(self, root):
        self.root = root
        self.root.title("视频播放器")

        # 设置窗口初始大小
        window_width = 800
        window_height = 600
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x_coordinate = int((screen_width / 2) - (window_width / 2))
        y_coordinate = int((screen_height / 2) - (window_height / 2))
        self.root.geometry(f"{window_width}x{window_height}+{x_coordinate}+{y_coordinate}")

        # 绑定窗口大小变化事件
        self.root.bind("<Configure>", self.on_window_resize)

        # 设置样式
        style = ttk.Style()
        style.configure('TButton', font=('Arial', 14), padding=10, background='#4CAF50', foreground='white')
        style.map('TButton', background=[('active', '#45a049')])
        style.configure('TLabel', font=('Arial', 16))
        style.configure('Horizontal.TProgressbar', thickness=20)

        # 视频相关变量
        self.cap = None
        self.is_playing = False
        self.is_paused = False
        self.total_frames = 0
        self.current_frame = 0

        # 视频显示区域
        self.canvas = tk.Canvas(self.root, width=640, height=360)
        self.canvas.grid(row=0, column=0, columnspan=3, sticky="nsew")

        # 控制按钮框架
        button_frame = ttk.Frame(self.root)
        button_frame.grid(row=1, column=0, columnspan=3, pady=10)

        self.play_button = ttk.Button(button_frame, text="播放", command=self.play_video, state=tk.DISABLED)
        self.play_button.pack(side=tk.LEFT, padx=10)

        self.pause_button = ttk.Button(button_frame, text="暂停", command=self.pause_video, state=tk.DISABLED)
        self.pause_button.pack(side=tk.LEFT, padx=10)

        # 进度条
        self.progress_bar = ttk.Progressbar(self.root, orient="horizontal", length=640, mode="determinate",
                                            style='Horizontal.TProgressbar')
        self.progress_bar.grid(row=2, column=0, columnspan=3, pady=10)

        # 进度文本显示
        self.progress_label = ttk.Label(self.root, text="进度: 0%")
        self.progress_label.grid(row=3, column=0, columnspan=3, pady=10)

        # 选择视频文件框架
        file_frame = ttk.Frame(self.root)
        file_frame.grid(row=4, column=0, columnspan=3, pady=10)

        self.file_path = tk.StringVar()
        file_label = ttk.Label(file_frame, text="输入视频文件路径:")
        file_label.pack(side=tk.LEFT, padx=10)
        file_entry = ttk.Entry(file_frame, textvariable=self.file_path, width=50)
        file_entry.pack(side=tk.LEFT, padx=10)

        # 新增打开文件按钮
        open_file_button = ttk.Button(file_frame, text="打开文件", command=self.select_file)
        open_file_button.pack(side=tk.LEFT, padx=10)

        # 设置网格权重，使播放窗口能随窗口大小变化
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

    def select_file(self):
        file_path = filedialog.askopenfilename(filetypes=[("视频文件", "*.mp4;*.avi;*.wmv;*.mkv")])
        if file_path:
            self.file_path.set(file_path)
            if self.cap is not None:
                self.cap.release()  # 释放之前打开的视频文件
            self.cap = cv2.VideoCapture(file_path)
            if not self.cap.isOpened():
                messagebox.showerror("错误", "无法打开视频文件")
                return
            self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
            self.current_frame = 0
            self.progress_bar["maximum"] = self.total_frames
            self.progress_bar["value"] = 0
            self.progress_label.config(text="进度: 0%")
            self.play_button.config(state=tk.NORMAL)
            self.pause_button.config(state=tk.DISABLED)
            self.play_button.config(text="播放", command=self.play_video)

    def play_video(self):
        if not self.is_playing:
            if not self.cap:
                messagebox.showerror("错误", "请先选择视频文件")
                return
            self.is_playing = True
            self.is_paused = False
            self.play_button.config(text="停止", command=self.stop_video)
            self.pause_button.config(state=tk.NORMAL)
            self.play_thread = threading.Thread(target=self.update_frame)
            self.play_thread.daemon = True
            self.play_thread.start()

    def pause_video(self):
        if self.is_playing:
            if not self.is_paused:
                self.is_paused = True
                self.pause_button.config(text="继续")
            else:
                self.is_paused = False
                self.pause_button.config(text="暂停")

    def stop_video(self):
        if self.is_playing:
            self.is_playing = False
            self.is_paused = False
            self.play_button.config(text="播放", command=self.play_video)
            self.pause_button.config(text="暂停", state=tk.DISABLED)
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            self.current_frame = 0
            self.progress_bar["value"] = 0
            self.progress_label.config(text="进度: 0%")
            self.canvas.delete("all")

    def update_frame(self):
        while self.is_playing:
            if not self.is_paused:
                ret, frame = self.cap.read()
                if ret:
                    self.current_frame += 1
                    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    canvas_width = self.canvas.winfo_width()
                    canvas_height = self.canvas.winfo_height()
                    frame = cv2.resize(frame, (canvas_width, canvas_height))
                    photo = tk.PhotoImage(data=cv2.imencode('.ppm', frame)[1].tobytes())
                    self.canvas.create_image(0, 0, anchor=tk.NW, image=photo)
                    self.canvas.image = photo
                    self.progress_bar["value"] = self.current_frame
                    progress_percentage = int((self.current_frame / self.total_frames) * 100)
                    self.progress_label.config(text=f"进度: {progress_percentage}%")
                else:
                    self.stop_video()
            time.sleep(1 / 25)

    def on_window_resize(self, event):
        # 调整播放窗口大小
        canvas_width = event.width
        canvas_height = event.height - 200  # 预留空间给按钮和进度条
        self.canvas.config(width=canvas_width, height=canvas_height)


if __name__ == "__main__":
    root = tk.Tk()
    player = VideoPlayer(root)
    root.mainloop()
    