import tkinter as tk
from tkinter import ttk, filedialog
import pygame
import os
import time
import threading


class MusicPlayer:
    def __init__(self, root):
        self.root = root
        self.root.title("简单音乐播放器")
        self.root.geometry("800x600")
        self.root.configure(bg="#f0f0f0")

        pygame.mixer.init()

        # 创建表格框架
        self.tree_frame = tk.Frame(root, bg="#f0f0f0")
        self.tree_frame.pack(pady=20, fill=tk.BOTH, expand=True)

        # 创建表格
        self.tree = ttk.Treeview(self.tree_frame, columns=('序号', '文件名', '路径', '文件大小', '播放进度'), show='headings')
        self.tree.heading('序号', text='序号')
        self.tree.heading('文件名', text='文件名')
        self.tree.heading('路径', text='路径')
        self.tree.heading('文件大小', text='文件大小')
        self.tree.heading('播放进度', text='播放进度')
        self.tree.column('序号', width=50, anchor='center')
        self.tree.column('文件名', width=200, anchor='w')
        self.tree.column('路径', width=300, anchor='w')
        self.tree.column('文件大小', width=100, anchor='center')
        self.tree.column('播放进度', width=150, anchor='center')
        self.tree.pack(fill=tk.BOTH, expand=True)

        # 绑定表格点击事件
        self.tree.bind("<ButtonRelease-1>", self.on_tree_click)

        # 创建垂直滚动条
        vsb = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        vsb.pack(side='right', fill='y')
        self.tree.configure(yscrollcommand=vsb.set)

        # 创建水平滚动条
        hsb = ttk.Scrollbar(self.tree_frame, orient="horizontal", command=self.tree.xview)
        hsb.pack(side='bottom', fill='x')
        self.tree.configure(xscrollcommand=hsb.set)

        # 创建进度条框架
        self.progress_frame = tk.Frame(root, bg="#f0f0f0")
        self.progress_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=10)

        # 创建进度条
        self.progress = ttk.Progressbar(self.progress_frame, orient="horizontal", length=780, mode="determinate")
        self.progress.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # 创建进度标签
        self.progress_label = tk.Label(self.progress_frame, text="0:00 / 0:00", bg="#f0f0f0")
        self.progress_label.pack(side=tk.RIGHT, padx=10)

        # 创建操作按钮框架
        button_frame = tk.Frame(root, bg="#f0f0f0")
        button_frame.pack(side=tk.BOTTOM, pady=10)

        # 创建打开按钮
        self.open_button = ttk.Button(button_frame, text="打开音乐文件", command=self.open_music_files)
        self.open_button.pack(side=tk.LEFT, padx=10)

        # 创建播放按钮
        self.play_button = ttk.Button(button_frame, text="播放", command=self.play_music, state=tk.DISABLED)
        self.play_button.pack(side=tk.LEFT, padx=10)

        # 创建暂停按钮
        self.pause_button = ttk.Button(button_frame, text="暂停", command=self.pause_music, state=tk.DISABLED)
        self.pause_button.pack(side=tk.LEFT, padx=10)

        # 创建停止按钮
        self.stop_button = ttk.Button(button_frame, text="停止", command=self.stop_music, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=10)

        self.music_files = []
        self.current_index = 0
        self.is_playing = False
        self.is_paused = False

    def open_music_files(self):
        file_paths = filedialog.askopenfilenames(filetypes=[("音乐文件", "*.mp3;*.wav")])
        if file_paths:
            for i, file_path in enumerate(file_paths, start=1):
                file_name = os.path.basename(file_path)
                file_size = os.path.getsize(file_path) / (1024 * 1024)  # 转换为 MB
                self.tree.insert('', 'end', values=(i, file_name, file_path, f"{file_size:.2f} MB", "0:00 / 0:00"))
                self.music_files.append(file_path)

            if self.music_files:
                self.play_button.config(state=tk.NORMAL)

    def play_music(self):
        if self.music_files:
            if self.is_paused:
                pygame.mixer.music.unpause()
                self.is_paused = False
            else:
                file_path = self.music_files[self.current_index]
                pygame.mixer.music.load(file_path)
                pygame.mixer.music.play()

            self.is_playing = True
            self.play_button.config(state=tk.DISABLED)
            self.pause_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.NORMAL)
            self.update_progress()

    def pause_music(self):
        if self.is_playing:
            pygame.mixer.music.pause()
            self.is_paused = True
            self.play_button.config(state=tk.NORMAL)
            self.pause_button.config(state=tk.DISABLED)

    def stop_music(self):
        if self.is_playing:
            pygame.mixer.music.stop()
            self.is_playing = False
            self.is_paused = False
            self.play_button.config(state=tk.NORMAL)
            self.pause_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.DISABLED)
            self.progress['value'] = 0
            self.progress_label.config(text="0:00 / 0:00")

    def update_progress(self):
        if self.is_playing:
            current_time = pygame.mixer.music.get_pos() / 1000  # 转换为秒
            file_path = self.music_files[self.current_index]
            try:
                total_time = pygame.mixer.Sound(file_path).get_length()
            except pygame.error:
                total_time = 0

            if total_time > 0:
                progress_percentage = (current_time / total_time) * 100
                self.progress['value'] = progress_percentage
                current_time_str = time.strftime("%M:%S", time.gmtime(current_time))
                total_time_str = time.strftime("%M:%S", time.gmtime(total_time))
                self.progress_label.config(text=f"{current_time_str} / {total_time_str}")
                # 更新表格中的播放进度
                for item in self.tree.get_children():
                    if self.tree.item(item)['values'][1] == os.path.basename(file_path):
                        self.tree.item(item, values=(
                            self.tree.item(item)['values'][0],
                            self.tree.item(item)['values'][1],
                            self.tree.item(item)['values'][2],
                            self.tree.item(item)['values'][3],
                            f"{current_time_str} / {total_time_str}"
                        ))
                        break

            self.root.after(1000, self.update_progress)

    def on_tree_click(self, event):
        """处理表格点击事件，播放选中行的音乐文件"""
        item = self.tree.selection()[0]
        values = self.tree.item(item, "values")
        file_path = values[2]
        self.current_index = self.music_files.index(file_path)
        # 使用线程来处理音乐播放操作
        threading.Thread(target=self._play_selected_music).start()

    def _play_selected_music(self):
        self.stop_music()
        self.play_music()


if __name__ == "__main__":
    root = tk.Tk()
    app = MusicPlayer(root)
    root.mainloop()

    