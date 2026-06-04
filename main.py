import os
import subprocess
import threading
import sys
import cv2
from tkinter import *
from tkinter import filedialog, messagebox, ttk



VIDEO_EXTENSIONS = ('.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.m4v')

class VideoCutterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("视频裁剪工具 (FFmpeg)")
        self.root.geometry("720x680")

        # 模式变量
        self.mode = StringVar(value="batch")           # "batch" / "single"
        self.cut_mode = StringVar(value="time")        # "time" / "frame"
        self.conflict_mode = StringVar(value="overwrite")
        self.precise = BooleanVar(value=False)         # 精确模式（仅对时间段有效）

        # 路径变量
        self.input_dir = StringVar()
        self.input_file = StringVar()
        self.output_dir = StringVar()

        # 时间裁剪
        self.start_time = StringVar(value="00:00:00")
        self.end_time = StringVar(value="00:00:10")

        # 帧裁剪
        self.start_frame = StringVar(value="0")
        self.end_frame = StringVar(value="100")

        self.progress_var = IntVar()

        self.create_widgets()
        self.update_ui_state()

    def create_widgets(self):
        # 处理模式
        mode_frame = LabelFrame(self.root, text="处理模式", padx=5, pady=5)
        mode_frame.pack(fill="x", padx=10, pady=5)
        Radiobutton(mode_frame, text="批量文件夹", variable=self.mode, value="batch", command=self.update_ui_state).grid(row=0, column=0, padx=10)
        Radiobutton(mode_frame, text="单个视频文件", variable=self.mode, value="single", command=self.update_ui_state).grid(row=0, column=1, padx=10)

        # 输入区域（动态切换）
        self.input_container = Frame(self.root)
        self.input_container.pack(fill="x", padx=10, pady=5)

        self.batch_frame = Frame(self.input_container)
        Label(self.batch_frame, text="视频文件夹:").grid(row=0, column=0, sticky="w")
        Entry(self.batch_frame, textvariable=self.input_dir, width=50).grid(row=0, column=1, padx=5)
        Button(self.batch_frame, text="浏览", command=self.select_input_dir).grid(row=0, column=2)

        self.single_frame = Frame(self.input_container)
        Label(self.single_frame, text="视频文件:").grid(row=0, column=0, sticky="w")
        Entry(self.single_frame, textvariable=self.input_file, width=50).grid(row=0, column=1, padx=5)
        Button(self.single_frame, text="浏览", command=self.select_input_file).grid(row=0, column=2)

        # 输出文件夹
        frame_out = LabelFrame(self.root, text="输出文件夹", padx=5, pady=5)
        frame_out.pack(fill="x", padx=10, pady=5)
        Label(frame_out, text="输出目录:").grid(row=0, column=0, sticky="w")
        Entry(frame_out, textvariable=self.output_dir, width=50).grid(row=0, column=1, padx=5)
        Button(frame_out, text="浏览", command=self.select_output_dir).grid(row=0, column=2)

        # 文件冲突处理
        conflict_frame = LabelFrame(self.root, text="文件冲突处理", padx=5, pady=5)
        conflict_frame.pack(fill="x", padx=10, pady=5)
        Radiobutton(conflict_frame, text="覆盖", variable=self.conflict_mode, value="overwrite").grid(row=0, column=0, padx=10)
        Radiobutton(conflict_frame, text="跳过", variable=self.conflict_mode, value="skip").grid(row=0, column=1, padx=10)
        Radiobutton(conflict_frame, text="自动重命名", variable=self.conflict_mode, value="rename").grid(row=0, column=2, padx=10)

        # 裁剪模式
        cut_mode_frame = LabelFrame(self.root, text="裁剪模式", padx=5, pady=5)
        cut_mode_frame.pack(fill="x", padx=10, pady=5)
        Radiobutton(cut_mode_frame, text="按时间段", variable=self.cut_mode, value="time", command=self.update_ui_state).grid(row=0, column=0, padx=10)
        Radiobutton(cut_mode_frame, text="按帧范围", variable=self.cut_mode, value="frame", command=self.update_ui_state).grid(row=0, column=1, padx=10)

        # 精确模式复选框（仅时间段有效）
        self.precise_check = Checkbutton(cut_mode_frame, text="精确模式（重新编码，时间精确但较慢）", variable=self.precise)
        self.precise_check.grid(row=1, column=0, columnspan=2, sticky="w", padx=10, pady=5)

        # 提示信息
        info_label = Label(cut_mode_frame, text="快速模式（流复制）：速度极快，文件等比例，但起始时间可能有0~2秒误差。\n精确模式（重新编码）：时间精确到帧，但速度慢且文件可能变大。",
                           fg="gray", justify=LEFT, wraplength=600)
        info_label.grid(row=2, column=0, columnspan=2, sticky="w", padx=10, pady=5)

        # 动态输入区域（时间段 / 帧范围）
        self.dynamic_frame = Frame(self.root)
        self.dynamic_frame.pack(fill="x", padx=10, pady=5)

        self.time_frame = Frame(self.dynamic_frame)
        Label(self.time_frame, text="开始时间 (HH:MM:SS):").grid(row=0, column=0, sticky="w", padx=5)
        Entry(self.time_frame, textvariable=self.start_time, width=15).grid(row=0, column=1, padx=5)
        Label(self.time_frame, text="结束时间 (HH:MM:SS):").grid(row=0, column=2, sticky="w", padx=5)
        Entry(self.time_frame, textvariable=self.end_time, width=15).grid(row=0, column=3, padx=5)

        self.frame_frame = Frame(self.dynamic_frame)
        Label(self.frame_frame, text="起始帧 (从0开始):").grid(row=0, column=0, sticky="w", padx=5)
        Entry(self.frame_frame, textvariable=self.start_frame, width=15).grid(row=0, column=1, padx=5)
        Label(self.frame_frame, text="结束帧 (包含):").grid(row=0, column=2, sticky="w", padx=5)
        Entry(self.frame_frame, textvariable=self.end_frame, width=15).grid(row=0, column=3, padx=5)

        # 按钮和进度条
        frame_btn = Frame(self.root)
        frame_btn.pack(fill="x", padx=10, pady=10)
        self.cut_btn = Button(frame_btn, text="开始裁剪", command=self.start_cutting, bg="#4CAF50", fg="white", font=("Arial", 10, "bold"))
        self.cut_btn.pack(side=LEFT, padx=5)
        Button(frame_btn, text="清空日志", command=self.clear_log).pack(side=LEFT, padx=5)

        self.progress_bar = ttk.Progressbar(self.root, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill="x", padx=10, pady=5)

        # 日志区域
        frame_log = LabelFrame(self.root, text="处理日志", padx=5, pady=5)
        frame_log.pack(fill="both", expand=True, padx=10, pady=5)
        self.log_text = Text(frame_log, height=12, wrap=WORD)
        scrollbar = Scrollbar(frame_log, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        self.log_text.pack(side=LEFT, fill="both", expand=True)
        scrollbar.pack(side=RIGHT, fill="y")

        self.status_var = StringVar(value="就绪")
        Label(self.root, textvariable=self.status_var, bd=1, relief=SUNKEN, anchor=W).pack(side=BOTTOM, fill="x")

    def update_ui_state(self):
        # 处理模式切换
        if self.mode.get() == "batch":
            self.batch_frame.pack(fill="x", pady=5)
            self.single_frame.pack_forget()
        else:
            self.batch_frame.pack_forget()
            self.single_frame.pack(fill="x", pady=5)

        # 裁剪模式切换
        if self.cut_mode.get() == "time":
            self.frame_frame.pack_forget()
            self.time_frame.pack(fill="x", pady=5)
            self.precise_check.config(state=NORMAL)   # 时间段模式可切换精确/快速
        else:
            self.time_frame.pack_forget()
            self.frame_frame.pack(fill="x", pady=5)
            self.precise_check.config(state=DISABLED) # 帧模式强制快速
            self.precise.set(False)                   # 取消精确模式

    # ---------- 界面回调 ----------
    def select_input_dir(self):
        d = filedialog.askdirectory(title="选择包含视频的文件夹")
        if d:
            self.input_dir.set(d)
            self.log(f"输入文件夹: {d}")

    def select_input_file(self):
        f = filedialog.askopenfilename(
            title="选择视频文件",
            filetypes=[("视频文件", "*.mp4 *.avi *.mov *.mkv *.flv *.wmv *.m4v"), ("所有文件", "*.*")]
        )
        if f:
            self.input_file.set(f)
            self.log(f"输入文件: {f}")

    def select_output_dir(self):
        d = filedialog.askdirectory(title="选择输出文件夹")
        if d:
            self.output_dir.set(d)
            self.log(f"输出文件夹: {d}")

    def log(self, msg):
        self.log_text.insert(END, msg + "\n")
        self.log_text.see(END)
        self.root.update_idletasks()

    def clear_log(self):
        self.log_text.delete(1.0, END)

    # ---------- 工具函数 ----------
    def time_to_seconds(self, t):
        parts = t.split(':')
        if len(parts) != 3:
            raise ValueError(f"时间格式错误: {t}，应为 HH:MM:SS")
        h, m, s = map(int, parts)
        return h * 3600 + m * 60 + s

    def seconds_to_hms(self, sec):
        if sec < 0:
            sec = 0
        h = sec // 3600
        m = (sec % 3600) // 60
        s = sec % 60
        return f"{h:02d}:{m:02d}:{s:02d}"

    def validate_time(self, t):
        try:
            parts = t.split(':')
            if len(parts) != 3:
                return False
            h, m, s = map(int, parts)
            return 0 <= h < 24 and 0 <= m < 60 and 0 <= s < 60
        except:
            return False

    def get_ffmpeg_path(self):
        if getattr(sys, 'frozen', False):
            base = sys._MEIPASS
            candidate = os.path.join(base, 'ffmpeg.exe')
            if os.path.exists(candidate):
                return candidate
            base = os.path.dirname(sys.executable)
            return os.path.join(base, 'ffmpeg.exe')
        else:
            base = os.path.dirname(os.path.abspath(__file__))
            return os.path.join(base, 'ffmpeg.exe')

    def get_video_fps(self, video_path):
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return None
        fps = cap.get(cv2.CAP_PROP_FPS)
        cap.release()
        return fps

    def get_output_path(self, out_dir, filename):
        base, ext = os.path.splitext(filename)
        out_path = os.path.join(out_dir, filename)
        conflict = self.conflict_mode.get()
        if conflict == "overwrite":
            return out_path
        elif conflict == "skip":
            return None if os.path.exists(out_path) else out_path
        else:  # rename
            counter = 1
            while os.path.exists(out_path):
                new_name = f"{base}_{counter}{ext}"
                out_path = os.path.join(out_dir, new_name)
                counter += 1
            return out_path

    def cut_video(self, input_path, output_path, start_sec, end_sec, mode="time"):
        """
        mode: "time" 或 "frame"
        对于 time 模式，根据 self.precise 决定精确还是快速
        对于 frame 模式，强制快速流复制
        """
        try:
            ffmpeg_path = self.get_ffmpeg_path()
            duration_sec = end_sec - start_sec
            if duration_sec <= 0:
                return False, "持续时间无效"

            # 决定使用快速还是精确
            if mode == "time" and self.precise.get():
                # 精确模式：重新编码
                cmd = [
                    ffmpeg_path, '-y',
                    '-i', input_path,
                    '-ss', str(start_sec),
                    '-to', str(end_sec),
                    '-c:v', 'libx264', '-crf', '18', '-preset', 'fast',
                    '-c:a', 'copy',   # 音频直接复制
                    output_path
                ]
            else:
                # 快速模式：流复制
                cmd = [
                    ffmpeg_path, '-y',
                    '-ss', str(start_sec),
                    '-i', input_path,
                    '-t', str(duration_sec),
                    '-c', 'copy',
                    '-avoid_negative_ts', 'make_zero',
                    output_path
                ]

            # 隐藏控制台窗口
            if sys.platform == 'win32':
                process = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                           creationflags=subprocess.CREATE_NO_WINDOW)
            else:
                process = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            process.wait()

            if process.returncode == 0 and os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                return True, "成功"
            else:
                return False, f"FFmpeg返回码 {process.returncode}"
        except Exception as e:
            return False, f"异常: {str(e)}"

    # ---------- 核心处理 ----------
    def start_cutting(self):
        mode = self.mode.get()
        cut_mode = self.cut_mode.get()
        out_dir = self.output_dir.get().strip()

        if not out_dir:
            messagebox.showerror("错误", "请选择输出文件夹")
            return
        if not os.path.exists(out_dir):
            try:
                os.makedirs(out_dir)
            except Exception as e:
                messagebox.showerror("错误", f"无法创建输出文件夹: {e}")
                return

        # 获取输入文件列表
        input_paths = []
        if mode == "batch":
            in_dir = self.input_dir.get().strip()
            if not in_dir or not os.path.exists(in_dir):
                messagebox.showerror("错误", "请选择有效的输入文件夹")
                return
            try:
                if os.path.samefile(in_dir, out_dir):
                    messagebox.showerror("错误", "输入文件夹和输出文件夹不能相同！")
                    return
            except:
                pass
            video_files = [f for f in os.listdir(in_dir) if f.lower().endswith(VIDEO_EXTENSIONS)]
            if not video_files:
                messagebox.showwarning("警告", "文件夹中没有支持的视频文件")
                return
            input_paths = [os.path.join(in_dir, f) for f in video_files]
            self.log(f"找到 {len(input_paths)} 个视频文件")
        else:
            input_file = self.input_file.get().strip()
            if not input_file or not os.path.isfile(input_file):
                messagebox.showerror("错误", "请选择有效的视频文件")
                return
            input_paths = [input_file]
            self.log(f"单个文件: {os.path.basename(input_file)}")

        # 根据裁剪模式获取起止时间
        if cut_mode == "time":
            start_str = self.start_time.get().strip()
            end_str = self.end_time.get().strip()
            if not self.validate_time(start_str) or not self.validate_time(end_str):
                messagebox.showerror("错误", "时间格式必须为 HH:MM:SS")
                return
            try:
                start_sec = self.time_to_seconds(start_str)
                end_sec = self.time_to_seconds(end_str)
            except ValueError as e:
                messagebox.showerror("错误", str(e))
                return
            if start_sec >= end_sec:
                messagebox.showerror("错误", "开始时间必须小于结束时间")
                return
            mode_type = "精确" if self.precise.get() else "快速"
            self.log(f"裁剪时间段: {start_str} -> {end_str} ({mode_type}模式)")
            def get_times(video_path):
                return start_sec, end_sec
        else:  # frame
            try:
                start_f = int(self.start_frame.get().strip())
                end_f = int(self.end_frame.get().strip())
            except ValueError:
                messagebox.showerror("错误", "帧号必须为整数")
                return
            if start_f < 0 or end_f < 0:
                messagebox.showerror("错误", "帧号不能为负数")
                return
            if start_f > end_f:
                messagebox.showerror("错误", "起始帧不能大于结束帧")
                return
            self.log(f"按帧裁剪: 起始帧 {start_f} -> 结束帧 {end_f} (快速流复制)")
            def get_times(video_path):
                fps = self.get_video_fps(video_path)
                if fps is None or fps <= 0:
                    return None, None
                start_sec = start_f / fps
                end_sec = end_f / fps
                if start_sec >= end_sec:
                    return None, None
                return start_sec, end_sec

        # 禁用按钮，启动线程
        self.cut_btn.config(state=DISABLED, text="处理中...")
        self.progress_var.set(0)

        def run():
            total = len(input_paths)
            for idx, input_path in enumerate(input_paths, 1):
                name = os.path.basename(input_path)
                output_path = self.get_output_path(out_dir, name)
                if output_path is None:
                    self.log(f"[{idx}/{total}] 跳过 {name} (文件已存在)")
                    continue

                self.status_var.set(f"正在处理: {name} ({idx}/{total})")
                self.log(f"[{idx}/{total}] 裁剪 {name} ...")

                start_sec, end_sec = get_times(input_path)
                if start_sec is None:
                    self.log(f"    失败: 无法获取帧率或时间错误")
                    continue

                success, msg = self.cut_video(input_path, output_path, start_sec, end_sec, mode=cut_mode)
                if success:
                    self.log(f"    成功: {output_path}")
                else:
                    self.log(f"    失败: {msg}")

                progress = int(idx / total * 100)
                self.progress_var.set(progress)
                self.root.update_idletasks()

            self.status_var.set("处理完成")
            self.log("所有任务处理完毕！")
            self.cut_btn.config(state=NORMAL, text="开始裁剪")
            messagebox.showinfo("完成", "裁剪任务已完成")

        thread = threading.Thread(target=run)
        thread.daemon = True
        thread.start()

# ------------------ 入口 ------------------
def check_ffmpeg():
    if getattr(sys, 'frozen', False):
        base = sys._MEIPASS
        if os.path.exists(os.path.join(base, 'ffmpeg.exe')):
            return True
        base = os.path.dirname(sys.executable)
        return os.path.exists(os.path.join(base, 'ffmpeg.exe'))
    else:
        return os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ffmpeg.exe'))

if __name__ == "__main__":
    if not check_ffmpeg():
        root = Tk()
        root.withdraw()
        messagebox.showerror("错误", "未找到 ffmpeg.exe！\n请将它放在程序同一目录下。")
        exit(1)

    try:
        import cv2
    except ImportError:
        root = Tk()
        root.withdraw()
        messagebox.showerror("错误", "未安装 opencv-python！\n请运行: pip install opencv-python")
        exit(1)

    root = Tk()
    app = VideoCutterApp(root)
    root.mainloop()