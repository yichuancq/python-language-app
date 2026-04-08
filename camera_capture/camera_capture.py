import cv2
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os
import time
import datetime
import logging
from threading import Thread, Event
from queue import Queue, Empty

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    filename='camera_capture.log'
)
logger = logging.getLogger(__name__)

class CameraCaptureApp:
    def __init__(self, root):
        self.root = root
        self.root.title("摄像头捕捉与录制")
        self.root.geometry("800x600")
        self.root.resizable(True, True)
        
        # 确保视频保存目录存在
        self.video_dir = "video"
        os.makedirs(self.video_dir, exist_ok=True)
        
        # 摄像头相关变量
        self.camera = None
        self.recording = False
        self.output = None
        self.start_time = 0
        self.frame_queue = Queue(maxsize=100)
        self.stop_event = Event()
        
        # 可用的分辨率选项
        self.resolutions = {
            "720p (1280×720)": (1280, 720),
            "1080p (1920×1080)": (1920, 1080),
            "2K (2560×1440)": (2560, 1440),
            "4K (3840×2160)": (3840, 2160)
        }
        self.selected_resolution = tk.StringVar(value="1080p (1920×1080)")
        
        # 创建UI
        self._create_widgets()
        
        # 初始化摄像头
        self._init_camera()
    
    def _create_widgets(self):
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 控制区域 - 放在顶部
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 分辨率选择下拉菜单
        ttk.Label(control_frame, text="分辨率:").pack(side=tk.LEFT, padx=(0, 5))
        resolution_combo = ttk.Combobox(control_frame, textvariable=self.selected_resolution, values=list(self.resolutions.keys()))
        resolution_combo.pack(side=tk.LEFT, padx=(0, 10))
        resolution_combo.bind("<<ComboboxSelected>>", self._change_resolution)
        
        # 录制按钮
        self.record_button = ttk.Button(control_frame, text="开始录制", command=self._toggle_recording)
        self.record_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # 保存按钮
        self.save_button = ttk.Button(control_frame, text="保存视频", command=self._save_video, state=tk.DISABLED)
        self.save_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # 录制时长显示
        self.duration_var = tk.StringVar(value="录制时长: 00:00:00")
        self.duration_label = ttk.Label(control_frame, textvariable=self.duration_var)
        self.duration_label.pack(side=tk.RIGHT, padx=(10, 0))
        
        # 视频显示区域 - 放在控制区域下方
        self.video_frame = ttk.LabelFrame(main_frame, text="摄像头画面")
        self.video_frame.pack(fill=tk.BOTH, expand=True)
        
        self.video_canvas = tk.Canvas(self.video_frame, bg="black")
        self.video_canvas.pack(fill=tk.BOTH, expand=True)
        
        # 状态区域
        self.status_var = tk.StringVar(value="就绪")
        self.status_label = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        self.status_label.pack(side=tk.BOTTOM, fill=tk.X)
    
    def _init_camera(self):
        """初始化摄像头"""
        try:
            self.camera = cv2.VideoCapture(0)  # 0表示默认摄像头
            
            if not self.camera.isOpened():
                logger.error("无法打开摄像头")
                messagebox.showerror("错误", "无法打开摄像头，请检查设备连接")
                return
            
            # 设置初始分辨率
            self._change_resolution()
            
            # 获取摄像头实际分辨率
            width = int(self.camera.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(self.camera.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = self.camera.get(cv2.CAP_PROP_FPS)
            
            logger.info(f"摄像头初始化成功: 分辨率 {width}x{height}, FPS {fps}")
            self.status_var.set(f"摄像头已连接: {width}x{height}, FPS: {fps:.1f}")
            
            # 开始捕获画面
            self._start_capture()
        except Exception as e:
            logger.error(f"初始化摄像头失败: {str(e)}")
            messagebox.showerror("错误", f"初始化摄像头失败: {str(e)}")
    
    def _change_resolution(self, event=None):
        """更改摄像头分辨率"""
        if not self.camera:
            return
            
        width, height = self.resolutions[self.selected_resolution.get()]
        
        # 设置摄像头分辨率
        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        
        # 获取实际设置的分辨率（有些摄像头可能不支持所有分辨率）
        actual_width = int(self.camera.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_height = int(self.camera.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        if (actual_width, actual_height) != (width, height):
            logger.warning(f"请求的分辨率 {width}x{height} 不支持，使用实际分辨率 {actual_width}x{actual_height}")
            self.status_var.set(f"分辨率设置为: {actual_width}x{actual_height} (请求的是 {width}x{height})")
        else:
            logger.info(f"分辨率设置为: {width}x{height}")
            self.status_var.set(f"分辨率设置为: {width}x{height}")
    
    def _start_capture(self):
        """开始捕获摄像头画面"""
        if self.camera and self.camera.isOpened():
            self._update_frame()
    
    def _update_frame(self):
        """更新显示的帧"""
        if not self.camera or not self.camera.isOpened():
            return
        
        ret, frame = self.camera.read()
        
        if ret:
            # 如果正在录制，将帧添加到队列
            if self.recording:
                try:
                    self.frame_queue.put_nowait(frame.copy())
                except Queue.Full:
                    logger.warning("帧队列已满，丢弃一帧")
            
            # 显示帧
            self._display_frame(frame)
        
        # 继续更新
        self.root.after(30, self._update_frame)
    
    def _display_frame(self, frame):
        """显示帧到Canvas"""
        # 转换为RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # 调整大小以适应Canvas
        canvas_width = self.video_canvas.winfo_width()
        canvas_height = self.video_canvas.winfo_height()
        
        if canvas_width > 1 and canvas_height > 1:
            frame_height, frame_width = rgb_frame.shape[:2]
            ratio = min(canvas_width/frame_width, canvas_height/frame_height)
            new_width = int(frame_width * ratio)
            new_height = int(frame_height * ratio)
            
            resized_frame = cv2.resize(rgb_frame, (new_width, new_height))
            
            # 转换为PhotoImage
            img = Image.fromarray(resized_frame)
            photo = ImageTk.PhotoImage(image=img)
            
            # 更新Canvas
            self.video_canvas.config(width=new_width, height=new_height)
            self.video_canvas.create_image(0, 0, anchor=tk.NW, image=photo)
            self.video_canvas.image = photo  # 保持引用，防止被垃圾回收
    
    def _toggle_recording(self):
        """开始/停止录制"""
        if not self.recording:
            # 开始录制
            self._start_recording()
        else:
            # 停止录制
            self._stop_recording()
    
    def _start_recording(self):
        """开始录制视频"""
        if not self.camera or not self.camera.isOpened():
            messagebox.showerror("错误", "摄像头未初始化")
            return
        
        try:
            # 获取当前分辨率
            width = int(self.camera.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(self.camera.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = self.camera.get(cv2.CAP_PROP_FPS)
            
            # 确保FPS有效
            if fps <= 0:
                fps = 20.0
            
            # 创建视频写入对象
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            self.video_path = os.path.join(self.video_dir, f"recording_{timestamp}_{width}x{height}.avi")
            
            # 根据分辨率选择合适的编码器
            if width >= 2560 or height >= 1440:  # 2K或更高分辨率
                # 使用H.264编码器，需要安装ffmpeg
                fourcc = cv2.VideoWriter_fourcc(*'avc1')
                logger.info(f"使用H.264编码器进行高分辨率录制")
            else:
                # 默认使用XVID编码器
                fourcc = cv2.VideoWriter_fourcc(*'XVID')
            
            # 创建VideoWriter对象
            self.output = cv2.VideoWriter(self.video_path, fourcc, fps, (width, height))
            
            # 清空队列
            while not self.frame_queue.empty():
                try:
                    self.frame_queue.get_nowait()
                except Empty:
                    continue
            
            # 重置停止事件
            self.stop_event.clear()
            
            # 启动录制线程
            self.recording_thread = Thread(target=self._record_frames, daemon=True)
            self.recording_thread.start()
            
            # 更新UI
            self.recording = True
            self.record_button.config(text="停止录制")
            self.save_button.config(state=tk.DISABLED)
            self.start_time = time.time()
            self._update_duration()
            
            logger.info(f"开始录制视频: {self.video_path}")
            self.status_var.set(f"正在录制: {self.video_path}")
        except Exception as e:
            logger.error(f"开始录制失败: {str(e)}")
            messagebox.showerror("错误", f"开始录制失败: {str(e)}")
    
    def _record_frames(self):
        """录制帧的线程函数"""
        try:
            while not self.stop_event.is_set():
                try:
                    # 获取帧
                    frame = self.frame_queue.get(timeout=1)
                    
                    # 写入视频
                    self.output.write(frame)
                    
                    self.frame_queue.task_done()
                except Empty:
                    # 队列为空，继续等待
                    continue
        except Exception as e:
            logger.error(f"录制线程出错: {str(e)}")
        finally:
            # 清理资源
            if self.output:
                self.output.release()
                self.output = None
    
    def _update_duration(self):
        """更新录制时长显示"""
        if self.recording:
            elapsed_time = time.time() - self.start_time
            hours, remainder = divmod(int(elapsed_time), 3600)
            minutes, seconds = divmod(remainder, 60)
            self.duration_var.set(f"录制时长: {hours:02d}:{minutes:02d}:{seconds:02d}")
            self.root.after(1000, self._update_duration)
    
    def _stop_recording(self):
        """停止录制视频"""
        if self.recording:
            try:
                # 设置停止事件
                self.stop_event.set()
                
                # 等待录制线程结束
                if hasattr(self, 'recording_thread') and self.recording_thread.is_alive():
                    self.recording_thread.join(timeout=2.0)
                
                # 清空队列
                while not self.frame_queue.empty():
                    try:
                        self.frame_queue.get_nowait()
                    except Empty:
                        continue
                
                # 更新UI
                self.recording = False
                self.record_button.config(text="开始录制")
                self.save_button.config(state=tk.NORMAL)
                
                logger.info(f"停止录制视频: {self.video_path}")
                self.status_var.set(f"录制已完成: {self.video_path}")
            except Exception as e:
                logger.error(f"停止录制失败: {str(e)}")
                messagebox.showerror("错误", f"停止录制失败: {str(e)}")
    
    def _save_video(self):
        """保存视频文件"""
        if not hasattr(self, 'video_path') or not os.path.exists(self.video_path):
            messagebox.showwarning("警告", "没有可保存的视频")
            return
        
        try:
            # 默认使用已生成的文件名
            default_filename = os.path.basename(self.video_path)
            
            # 打开文件对话框
            save_path = filedialog.asksaveasfilename(
                defaultextension=".avi",
                filetypes=[("AVI文件", "*.avi"), ("MP4文件", "*.mp4"), ("所有文件", "*.*")],
                initialfile=default_filename,
                title="保存视频"
            )
            
            if save_path:
                # 如果选择了不同的位置或格式，复制文件
                if save_path != self.video_path:
                    # 如果目标格式是MP4，需要转换
                    if save_path.lower().endswith('.mp4'):
                        self._convert_to_mp4(self.video_path, save_path)
                    else:
                        shutil.copy2(self.video_path, save_path)
                
                messagebox.showinfo("成功", f"视频已保存到: {save_path}")
                logger.info(f"视频已保存: {save_path}")
                self.status_var.set(f"视频已保存: {save_path}")
        except Exception as e:
            logger.error(f"保存视频失败: {str(e)}")
            messagebox.showerror("错误", f"保存视频失败: {str(e)}")
    
    def _convert_to_mp4(self, input_path, output_path):
        """将视频转换为MP4格式"""
        try:
            # 确保ffmpeg可用
            import subprocess
            
            # 使用ffmpeg进行转换
            cmd = [
                'ffmpeg',
                '-i', input_path,
                '-c:v', 'libx264',
                '-preset', 'medium',
                '-crf', '23',
                '-y',  # 覆盖已存在的文件
                output_path
            ]
            
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            logger.info(f"成功将视频转换为MP4: {output_path}")
        except Exception as e:
            logger.error(f"视频转换失败: {str(e)}")
            messagebox.showerror("错误", f"视频转换失败: {str(e)}。请确保已安装ffmpeg。")
            # 如果转换失败，复制原始文件
            shutil.copy2(input_path, output_path)
    
    def __del__(self):
        """清理资源"""
        self._stop_recording()
        
        if self.camera:
            self.camera.release()
            logger.info("摄像头已释放")

if __name__ == "__main__":
    try:
        # 尝试导入必要的库
        from PIL import Image, ImageTk
        import shutil
        
        root = tk.Tk()
        app = CameraCaptureApp(root)
        root.mainloop()
    except ImportError as e:
        logging.error(f"导入模块失败: {str(e)}")
        print(f"错误: 缺少必要的模块: {str(e)}")
        print("请安装所需的依赖: pip install opencv-python pillow")
    except Exception as e:
        logging.error(f"程序运行出错: {str(e)}")
        print(f"程序运行出错: {str(e)}")