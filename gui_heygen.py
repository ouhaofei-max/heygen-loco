#!/usr/bin/env python3
"""
HeyGen视频生成器 - 图形用户界面
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import os
import json
from dotenv import load_dotenv
from local_heygen import LocalHeyGenVideoGenerator
import batch_generate as batch_mod

# 加载环境变量
load_dotenv('.env.heygen')

# 常见错误码到友好建议的映射
ERROR_CODE_MAP = {
    40119: {
        'title': '视频过长',
        'suggestion': '视频时长超过当前 API 限制。建议：缩短视频时长，或升级到更高等级的 API 套餐以支持更长视频。'
    },
    # 可以在此处继续添加常见 code -> 建议
}

class HeyGenGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("HeyGen 视频生成器")
        self.root.geometry("600x600")
        self.root.resizable(True, True)

        # 获取API密钥（在创建widgets之前确保 generator 可用）
        self.api_key = os.getenv('HEYGEN_API_KEY')
        if not self.api_key:
            messagebox.showerror("错误", "未找到API密钥！请检查.env.heygen文件。")
            root.quit()
            return

        self.generator = LocalHeyGenVideoGenerator(self.api_key)

        # determine API plan from environment (default to 'free')
        self.api_plan = os.getenv('HEYGEN_API_PLAN', 'free').strip().lower()
        # allowed resolutions based on plan
        if self.api_plan in ('pro', 'scale'):
            self.allowed_resolutions = ["360p", "480p", "720p", "1080p"]
        else:
            # free plan: max 720p
            self.allowed_resolutions = ["360p", "480p", "720p"]

        # 窗口居中显示
        self.center_window()

        # 确保窗口在最前面
        self.root.lift()
        self.root.focus_force()
        self.root.attributes('-topmost', True)
        self.root.after(1000, lambda: self.root.attributes('-topmost', False))

    def center_window(self):
        """将窗口居中显示"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')

        # 创建界面
        self.create_widgets()

    def create_widgets(self):
        # 主框架
        self.main_frame = ttk.Frame(self.root, padding="20")
        self.main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        self.main_frame.columnconfigure(1, weight=1)

        # 标题
        title_label = ttk.Label(self.main_frame, text="HeyGen 视频生成器",
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 10))

        # 警告信息
        warning_label = ttk.Label(self.main_frame,
                                 text="⚠️ 注意：当前模板不支持动态输入，仅用于测试API连接",
                                 foreground="red")
        warning_label.grid(row=1, column=0, columnspan=2, pady=(0, 10))

                # 输入模式选择
        mode_frame = ttk.LabelFrame(self.main_frame, text="输入模式", padding="5")
        mode_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 5))

        self.input_mode_var = tk.StringVar(value="multi_text")
        ttk.Radiobutton(mode_frame, text="多段文字", variable=self.input_mode_var,
                       value="multi_text", command=self.toggle_input_mode).grid(row=0, column=0, padx=(0, 20))
        ttk.Radiobutton(mode_frame, text="多段音频", variable=self.input_mode_var,
                       value="multi_audio", command=self.toggle_input_mode).grid(row=0, column=1, padx=(0, 20))
        ttk.Radiobutton(mode_frame, text="高级变量", variable=self.input_mode_var,
                       value="custom", command=self.toggle_input_mode).grid(row=0, column=2)

        # 多段输入容器
        self.multi_input_frame = ttk.LabelFrame(self.main_frame, text="输入内容", padding="10")
        self.multi_input_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)

        # 输入框列表和变量
        self.input_entries = []
        self.input_vars = []

        # 控制按钮框架
        control_frame = ttk.Frame(self.multi_input_frame)
        control_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Button(control_frame, text="➕ 添加", command=self.add_input_entry).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(control_frame, text="➖ 删除", command=self.remove_input_entry).pack(side=tk.LEFT)

        # 输入框容器
        self.entries_container = ttk.Frame(self.multi_input_frame)
        self.entries_container.pack(fill=tk.BOTH, expand=True)

        # 默认创建3个输入框
        for i in range(3):
            self.add_input_entry()

        # 自定义变量输入框
        self.custom_label = ttk.Label(self.main_frame, text="自定义变量 (JSON):")
        self.custom_text = tk.Text(self.main_frame, height=6, width=50, wrap=tk.WORD)
        # 自定义变量输入框默认隐藏

        # 语言选择
        self.lang_label = ttk.Label(self.main_frame, text="语言:")
        self.lang_label.grid(row=4, column=0, sticky=tk.W, pady=5)
        self.lang_var = tk.StringVar(value="zh")
        self.lang_combo = ttk.Combobox(self.main_frame, textvariable=self.lang_var,
                                      values=["zh", "en", "ja", "ko"], state="readonly", width=10)
        self.lang_combo.grid(row=4, column=1, sticky=tk.W, pady=5, padx=(10, 0))

        # 章节号
        self.chapter_label = ttk.Label(self.main_frame, text="章节号:")
        self.chapter_label.grid(row=5, column=0, sticky=tk.W, pady=5)
        self.chapter_var = tk.IntVar(value=1)
        self.chapter_spin = tk.Spinbox(self.main_frame, from_=1, to=100, textvariable=self.chapter_var, width=10)
        self.chapter_spin.grid(row=5, column=1, sticky=tk.W, pady=5, padx=(10, 0))

        # 视频标题
        self.title_label = ttk.Label(self.main_frame, text="视频标题:")
        self.title_label.grid(row=6, column=0, sticky=tk.W, pady=5)
        self.title_var = tk.StringVar(value="New Video")
        self.title_entry = ttk.Entry(self.main_frame, textvariable=self.title_var, width=50)
        self.title_entry.grid(row=6, column=1, sticky=(tk.W, tk.E), pady=5, padx=(10, 0))

        # 模板ID（可选）
        self.template_label = ttk.Label(self.main_frame, text="模板ID (可选):")
        self.template_label.grid(row=7, column=0, sticky=tk.W, pady=5)
        self.template_var = tk.StringVar()
        self.template_entry = ttk.Entry(self.main_frame, textvariable=self.template_var, width=50)
        self.template_entry.grid(row=7, column=1, sticky=(tk.W, tk.E), pady=5, padx=(10, 0))

        # 预设 / avatar / voice / 并发 / 下载 控件
        options_frame = ttk.Frame(self.main_frame)
        options_frame.grid(row=8, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)

        # preset
        self.preset_var = tk.StringVar(value="(none)")
        ttk.Label(options_frame, text="预设:").grid(row=0, column=0, sticky=tk.W)
        self.preset_combo = ttk.Combobox(options_frame, textvariable=self.preset_var,
                                        values=["(none)", "dongshuo", "shuhei", "william"], state="readonly", width=12)
        self.preset_combo.grid(row=0, column=1, sticky=tk.W, padx=(5, 15))
        # 预设映射: 选择预设时自动填充 avatar_id 和 voice_id
        # 使用真实的 avatar_id / voice_id（来源于仓库 batch_generate.py 中的预设）
        self.PRESET_MAP = {
            "dongshuo": {"avatar_id": "d50c222232604c349d9fd1127d1246e1", "voice_id": "a38613e06f5c439380dfbe4499941933"},
            "shuhei": {"avatar_id": "ec41a38df401475791c95ec9437e8e4d", "voice_id": "b7e9c86648b34cc49dee7b01b0e3aec7"},
            "william": {"avatar_id": "0c0e646bb4b34d7ca8c52b7e93fb4119", "voice_id": "4a610594bf864d7b9ce7b9ce73288ef8"},
        }
        self.preset_combo.bind('<<ComboboxSelected>>', self.on_preset_selected)

        # avatar_id
        ttk.Label(options_frame, text="avatar_id:").grid(row=0, column=2, sticky=tk.W)
        self.avatar_var = tk.StringVar()
        ttk.Entry(options_frame, textvariable=self.avatar_var, width=30).grid(row=0, column=3, sticky=tk.W, padx=(5, 0))

        # voice_id
        ttk.Label(options_frame, text="voice_id:").grid(row=1, column=0, sticky=tk.W, pady=(5,0))
        self.voice_var = tk.StringVar()
        ttk.Entry(options_frame, textvariable=self.voice_var, width=30).grid(row=1, column=1, sticky=tk.W, pady=(5,0), padx=(5,15))

    # 并发: 不再通过独立控件设置，并发由输入项数量决定（每段一任务）
    # （原来的并发控件被移除）

        # 下载开关
        self.download_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(options_frame, text="下载视频", variable=self.download_var).grid(row=0, column=4, rowspan=2, padx=(15,0))

        # 输出目录选择
        ttk.Label(options_frame, text="输出目录:").grid(row=2, column=0, sticky=tk.W, pady=(8,0))
        self.output_dir_var = tk.StringVar(value=self.generator.output_base_dir)
        out_entry = ttk.Entry(options_frame, textvariable=self.output_dir_var, width=40)
        out_entry.grid(row=2, column=1, columnspan=2, sticky=tk.W, pady=(8,0), padx=(5,10))
        def browse_output_dir():
            d = filedialog.askdirectory(initialdir=os.getcwd())
            if d:
                self.output_dir_var.set(d)
        ttk.Button(options_frame, text="浏览", command=browse_output_dir).grid(row=2, column=3, sticky=tk.W, pady=(8,0))

        # 按钮框架
        button_frame = ttk.Frame(self.main_frame)
        button_frame.grid(row=9, column=0, columnspan=2, pady=20)

        # 生成按钮
        self.generate_btn = ttk.Button(button_frame, text="开始生成视频",
                                      command=self.start_generation)
        self.generate_btn.grid(row=0, column=0, padx=(0, 10))

        # 查看视频按钮
        ttk.Button(button_frame, text="查看已下载视频", command=self.show_downloaded_videos).grid(row=0, column=1, padx=(0, 10))

        # 清除按钮
        ttk.Button(button_frame, text="清除", command=self.clear_form).grid(row=0, column=2, padx=(0, 10))

        # 退出按钮
        ttk.Button(button_frame, text="退出", command=self.root.quit).grid(row=0, column=3)

        # 状态显示区域
        self.status_frame = ttk.LabelFrame(self.main_frame, text="状态信息", padding="10")
        self.status_frame.grid(row=10, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(10, 0))
        self.main_frame.rowconfigure(10, weight=1)
        self.status_frame.columnconfigure(0, weight=1)
        self.status_frame.rowconfigure(0, weight=1)

        # 状态文本框
        self.status_text = tk.Text(self.status_frame, height=8, wrap=tk.WORD, state=tk.DISABLED)
        scrollbar = ttk.Scrollbar(self.status_frame, orient=tk.VERTICAL, command=self.status_text.yview)
        self.status_text.configure(yscrollcommand=scrollbar.set)

        self.status_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))

        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(self.main_frame, variable=self.progress_var,
                                           maximum=100, mode='determinate')
        self.progress_bar.grid(row=11, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))

        # 批量进度条区域（默认隐藏）
        self.batch_progress_frame = ttk.LabelFrame(self.main_frame, text="批量生成进度", padding="10")
        # 暂时不grid，只在需要时显示

        # 初始化输入模式
        self.toggle_input_mode()

    def add_input_entry(self):
        """添加一个输入框"""
        mode = self.input_mode_var.get()
        index = len(self.input_entries) + 1

        # 创建输入框框架
        entry_frame = ttk.Frame(self.entries_container)
        entry_frame.pack(fill=tk.X, pady=2)

        if mode == "multi_text":
            # 文字输入框
            label = ttk.Label(entry_frame, text=f"文字 {index}:")
            label.pack(side=tk.LEFT, padx=(0, 5))

            text_widget = tk.Text(entry_frame, height=4, width=42, wrap=tk.WORD)
            text_widget.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

            # resolution combobox for this input
            res_var = tk.StringVar(value="720p" if "720p" in self.allowed_resolutions else self.allowed_resolutions[0])
            res_combo = ttk.Combobox(entry_frame, textvariable=res_var, values=self.allowed_resolutions, width=6, state="readonly")
            res_combo.pack(side=tk.LEFT, padx=(0,5))

            self.input_entries.append((text_widget, res_var))
            self.input_vars.append(None)  # 文字用None作为占位符

        elif mode == "multi_audio":
            # 音频URL输入框
            label = ttk.Label(entry_frame, text=f"音频 {index}:")
            label.pack(side=tk.LEFT, padx=(0, 5))

            var = tk.StringVar()
            entry = ttk.Entry(entry_frame, textvariable=var, width=50)
            entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

            self.input_entries.append(None)  # 音频用None作为占位符
            self.input_vars.append(var)

        # 删除按钮
        delete_btn = ttk.Button(entry_frame, text="🗑️",
                               command=lambda: self.remove_specific_entry(entry_frame))
        delete_btn.pack(side=tk.RIGHT)

    def remove_input_entry(self):
        """删除最后一个输入框"""
        if len(self.input_entries) > 1:  # 至少保留一个
            self.remove_specific_entry(self.entries_container.winfo_children()[-1])

    def remove_specific_entry(self, entry_frame):
        """删除指定的输入框"""
        # 找到对应的索引
        children = self.entries_container.winfo_children()
        if entry_frame in children:
            index = children.index(entry_frame)

            # 销毁框架
            entry_frame.destroy()

            # 从列表中移除
            if index < len(self.input_entries):
                self.input_entries.pop(index)
                if index < len(self.input_vars):
                    self.input_vars.pop(index)

            # 重新编号剩余的标签
            self.renumber_entries()

    def renumber_entries(self):
        """重新编号输入框标签"""
        mode = self.input_mode_var.get()
        for i, child in enumerate(self.entries_container.winfo_children()):
            labels = [w for w in child.winfo_children() if isinstance(w, ttk.Label)]
            if labels:
                if mode == "multi_text":
                    labels[0].config(text=f"文字 {i+1}:")
                elif mode == "multi_audio":
                    labels[0].config(text=f"音频 {i+1}:")

    def toggle_input_mode(self):
        """切换输入模式"""
        mode = self.input_mode_var.get()

        # 清除现有的输入框
        for child in self.entries_container.winfo_children():
            child.destroy()
        self.input_entries.clear()
        self.input_vars.clear()

        if mode == "multi_text":
            # 多段文字模式
            self.multi_input_frame.config(text="文字内容 (每段生成一个视频)")
            # 默认创建3个文字输入框
            for i in range(3):
                self.add_input_entry()
            self.custom_label.grid_forget()
            self.custom_text.grid_forget()

        elif mode == "multi_audio":
            # 多段音频模式
            self.multi_input_frame.config(text="音频URL (每个URL生成一个视频)")
            # 默认创建3个音频输入框
            for i in range(3):
                self.add_input_entry()
            self.custom_label.grid_forget()
            self.custom_text.grid_forget()

        else:  # custom
            # 高级变量模式
            self.multi_input_frame.config(text="输入内容")
            # 隐藏多段输入，显示自定义变量
            self.custom_label.grid(row=3, column=0, sticky=tk.W, pady=5)
            self.custom_text.grid(row=3, column=1, sticky=(tk.W, tk.E), pady=5, padx=(10, 0))

    def on_preset_selected(self, event=None):
        """当预设被选择时，自动填充 avatar_id 和 voice_id（如果预设包含）"""
        preset = self.preset_var.get()
        if not preset or preset == "(none)":
            return
        info = self.PRESET_MAP.get(preset)
        if not info:
            return
        # 仅在输入框为空时填充，允许用户覆盖
        if info.get('avatar_id') and not self.avatar_var.get():
            self.avatar_var.set(info.get('avatar_id'))
        if info.get('voice_id') and not self.voice_var.get():
            self.voice_var.set(info.get('voice_id'))

    def _safe_set_progress(self, value):
        """线程安全地设置进度条"""
        def set_progress():
            self.progress_var.set(value)
        self.root.after(0, set_progress)

    def _safe_enable_button(self):
        """线程安全地启用生成按钮"""
        def enable_button():
            self.generate_btn.config(state=tk.NORMAL)
        self.root.after(0, enable_button)

    def log_status(self, message):
        """添加状态信息到文本框"""
        def update_text():
            self.status_text.config(state=tk.NORMAL)
            self.status_text.insert(tk.END, message + "\n")
            self.status_text.see(tk.END)
            self.status_text.config(state=tk.DISABLED)
        self.root.after(0, update_text)

    def clear_form(self):
        """清除表单"""
        # 清除所有输入框内容
        mode = self.input_mode_var.get()
        if mode == "multi_text":
            for entry in self.input_entries:
                entry.delete(1.0, tk.END)
        elif mode == "multi_audio":
            for var in self.input_vars:
                if var:
                    var.set("")
        else:  # custom
            self.custom_text.delete(1.0, tk.END)

        self.lang_var.set("zh")
        self.chapter_var.set(1)
        self.title_var.set("New Video")
        self.template_var.set("")
        self.status_text.config(state=tk.NORMAL)
        self.status_text.delete(1.0, tk.END)
        self.status_text.config(state=tk.DISABLED)
        self.progress_var.set(0)

    def start_generation(self):
        """开始视频生成"""
        mode = self.input_mode_var.get()

        # 收集输入内容
        inputs = []
        if mode == "multi_text":
            # 收集所有文字输入（每个输入项包含内容和分辨率选择）
            for entry in self.input_entries:
                # entry is (text_widget, res_var)
                if isinstance(entry, tuple):
                    text_widget, res_var = entry
                    text = text_widget.get(1.0, tk.END).strip()
                    if not text:
                        continue
                    # validate text length per API constraint
                    if len(text) > 1500:
                        messagebox.showerror("错误", f"输入文本长度超过 1500 字符（当前 {len(text)}）。请缩短后重试。")
                        return
                    res = res_var.get() if res_var else "720p"
                    if res == "360p":
                        dim = {"width": 640, "height": 360}
                    elif res == "480p":
                        dim = {"width": 854, "height": 480}
                    elif res == "1080p":
                        dim = {"width": 1920, "height": 1080}
                    else:
                        dim = {"width": 1280, "height": 720}
                    # if user somehow selected a res not allowed by plan, clamp and warn
                    if res not in self.allowed_resolutions:
                        # pick the highest allowed (usually 720p)
                        chosen = self.allowed_resolutions[-1]
                        messagebox.showwarning("分辨率受限", f"当前 API 套餐为 {self.api_plan}，已自动将分辨率从 {res} 调整为 {chosen}。")
                        if chosen == "360p":
                            dim = {"width": 640, "height": 360}
                        elif chosen == "480p":
                            dim = {"width": 854, "height": 480}
                        elif chosen == "720p":
                            dim = {"width": 1280, "height": 720}
                        else:
                            dim = {"width": 1920, "height": 1080}
                    inputs.append({"type": "text", "content": text, "dimension": dim})
            if not inputs:
                messagebox.showerror("错误", "请至少输入一段文字内容！")
                return
        elif mode == "multi_audio":
            # 收集所有音频URL
            for var in self.input_vars:
                if var:
                    url = var.get().strip()
                    if url:  # 只添加非空URL
                        inputs.append({"type": "audio", "url": url})
            if not inputs:
                messagebox.showerror("错误", "请至少输入一个音频URL！")
                return
        else:  # custom
            custom_vars_str = self.custom_text.get("1.0", tk.END).strip()
            if not custom_vars_str:
                messagebox.showerror("错误", "请输入自定义变量JSON！")
                return
            try:
                custom_vars = json.loads(custom_vars_str)
                inputs = [{"type": "custom", "variables": custom_vars}]
            except json.JSONDecodeError as e:
                messagebox.showerror("错误", f"JSON格式错误: {e}")
                return

        # 禁用生成按钮
        self.generate_btn.config(state=tk.DISABLED)

        # 清空状态
        self.status_text.config(state=tk.NORMAL)
        self.status_text.delete(1.0, tk.END)
        self.status_text.config(state=tk.DISABLED)
        self.progress_var.set(0)

        # 在后台线程中运行生成任务
        thread = threading.Thread(target=self.generate_video_thread, args=(inputs,))
        thread.daemon = True
        thread.start()

    def generate_video_thread(self, inputs):
        """视频生成线程"""
        try:
            self.log_status("🎬 开始生成视频...")
            self._safe_set_progress(10)

            lang = self.lang_var.get()
            chapter = self.chapter_var.get()
            title = self.title_var.get()
            template_id = self.template_var.get() if self.template_var.get() else None

            self.log_status(f"📋 参数: 语言={lang}, 章节={chapter}, 标题={title}")
            self.log_status(f"📊 共 {len(inputs)} 个输入项")

            # 显示输入预览
            for i, input_item in enumerate(inputs, 1):
                if input_item["type"] == "text":
                    self.log_status(f"  {i}. 📝 文字: {input_item['content'][:30]}...")
                elif input_item["type"] == "audio":
                    self.log_status(f"  {i}. 🎵 音频: {input_item['url']}")
                else:  # custom
                    self.log_status(f"  {i}. 🔧 自定义变量")

            self._safe_set_progress(20)

            if len(inputs) == 1:
                # 单个输入，使用原有逻辑
                input_item = inputs[0]
                if input_item["type"] == "text":
                    filename = self.generator.generate_video(
                        audio_url=None,
                        text=input_item["content"],
                        custom_variables=None,
                        lang=lang,
                        chapter=chapter,
                        title=title,
                        template_id=template_id
                    )
                elif input_item["type"] == "audio":
                    filename = self.generator.generate_video(
                        audio_url=input_item["url"],
                        text=None,
                        custom_variables=None,
                        lang=lang,
                        chapter=chapter,
                        title=title,
                        template_id=template_id
                    )
                else:  # custom
                    filename = self.generator.generate_video(
                        audio_url=None,
                        text=None,
                        custom_variables=input_item["variables"],
                        lang=lang,
                        chapter=chapter,
                        title=title,
                        template_id=template_id
                    )

                self._safe_set_progress(100)
                self.log_status(f"✅ 成功！视频已保存为: {filename}")

                # 询问是否打开文件所在目录
                if messagebox.askyesno("成功", f"视频生成完成！\n文件: {filename}\n\n是否打开文件所在目录？"):
                    import subprocess
                    subprocess.run(["open", "."], cwd=os.getcwd())

            else:
                # 多个输入，使用批量生成逻辑
                self.generate_multi_videos_thread(inputs, lang, chapter, title, template_id)

        except Exception as e:
            self.log_status(f"❌ 错误: {str(e)}")
            messagebox.showerror("生成失败", f"视频生成失败:\n{str(e)}")

        finally:
            # 重新启用生成按钮
            self._safe_enable_button()

    def generate_multi_videos_thread(self, inputs, lang, chapter_base, title_base, template_id):
        """批量生成多个视频的线程"""
        import concurrent.futures
        import threading

        total_inputs = len(inputs)
        self.log_status(f"🎬 开始批量生成 {total_inputs} 个视频...")

        # 创建进度跟踪变量
        progress_vars = []
        for i in range(total_inputs):
            var = tk.DoubleVar()
            progress_vars.append(var)

        # 显示批量进度条框架
        self.batch_progress_frame.grid(row=11, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))
        self.main_frame.rowconfigure(11, weight=0)

        # 创建进度条框架
        progress_frame = ttk.Frame(self.batch_progress_frame)
        progress_frame.pack(fill=tk.BOTH, expand=True)

        # 为每个视频创建进度条和标签
        progress_bars = []
        progress_labels = []
        open_buttons = []
        for i, input_item in enumerate(inputs):
            # 创建显示文本
            if input_item["type"] == "text":
                display_text = input_item["content"][:30] + "..." if len(input_item["content"]) > 30 else input_item["content"]
                label_text = f"文字视频 {i+1}: {display_text}"
            elif input_item["type"] == "audio":
                display_text = input_item["url"][:30] + "..." if len(input_item["url"]) > 30 else input_item["url"]
                label_text = f"音频视频 {i+1}: {display_text}"
            else:
                label_text = f"自定义视频 {i+1}"

            label = ttk.Label(progress_frame, text=label_text)
            label.pack(anchor=tk.W, pady=(5, 0))

            progress_bar = ttk.Progressbar(progress_frame, variable=progress_vars[i], maximum=100, mode='determinate', length=400)
            progress_bar.pack(fill=tk.X, pady=(0, 10))

            # open button (initially disabled)
            open_btn = ttk.Button(progress_frame, text="打开", state=tk.DISABLED)
            open_btn.pack(anchor=tk.E, pady=(0, 10))

            open_buttons.append(open_btn)

            progress_labels.append(label)
            progress_bars.append(progress_bar)

        results = []
        lock = threading.Lock()

        # 构建 batch 任务列表
        tasks = []
        for i, input_item in enumerate(inputs):
            task = {}
            # common fields
            task["lang"] = lang
            task["chapter"] = chapter_base + i
            task["title"] = f"{title_base} - {i+1}"
            if template_id:
                task["template_id"] = template_id

            # input specific
            if input_item["type"] == "text":
                task["text"] = input_item["content"]
            elif input_item["type"] == "audio":
                task["audio_url"] = input_item["url"]
            else:
                task["custom_variables"] = input_item.get("variables")

            # preset/avatar/voice from GUI
            preset = self.preset_var.get()
            if preset and preset != "(none)":
                task["preset"] = preset
            if self.avatar_var.get():
                task["avatar_id"] = self.avatar_var.get()
            if self.voice_var.get():
                task["voice_id"] = self.voice_var.get()

            tasks.append((i, task))

        # 执行并发任务，使用 batch_mod.process_task
        # 并发数由非空输入项数量决定（每段一任务）
        max_concurrent = max(1, total_inputs)
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_concurrent) as executor:
            future_to_index = {}
            for index, task in tasks:
                # set initial progress
                progress_vars[index].set(5)

                # create a per-task progress callback
                def make_progress_cb(idx):
                    def _cb(status_key, percent, message):
                        try:
                            if percent is not None:
                                # clamp percent to 0-100
                                p = max(0, min(100, int(percent)))
                                progress_vars[idx].set(p)
                            if message:
                                self.log_status(f"[{idx+1}] {message}")
                            # if upgrade notice, alert user and suggest lower res
                            if status_key == 'upgrade':
                                def show_upgrade():
                                    try:
                                        messagebox.showwarning("权限限制", f"任务 {idx+1}: {message}\n已自动尝试更低分辨率。如需更改，请在输入框中选择更低分辨率。")
                                    except Exception:
                                        pass
                                # schedule on main thread
                                self.root.after(0, show_upgrade)
                        except Exception:
                            pass
                    return _cb

                progress_cb = make_progress_cb(index)

                future = executor.submit(batch_mod.process_task, self.generator, task, self.download_var.get(), 600, 2, 1.0, progress_cb, None)
                future_to_index[future] = index

            for future in concurrent.futures.as_completed(future_to_index):
                idx = future_to_index[future]
                try:
                    res = future.result()
                    if res.get("success"):
                        progress_vars[idx].set(100)
                        file_or_url = res.get('filename') or res.get('video_url')
                        self.log_status(f"✅ 视频 {idx+1} 完成: {file_or_url}")
                        # enable open button
                        def make_open(path, download_flag):
                            def _open():
                                try:
                                    if download_flag and os.path.exists(path):
                                        import subprocess
                                        subprocess.run(["open", path])
                                    else:
                                        import webbrowser
                                        webbrowser.open(path)
                                except Exception as e:
                                    messagebox.showerror("打开失败", f"无法打开: {e}")
                            return _open

                        if open_buttons[idx]:
                            try:
                                open_buttons[idx].config(state=tk.NORMAL)
                                open_buttons[idx].config(command=make_open(file_or_url, bool(res.get('filename'))))
                            except Exception:
                                pass

                        # mark label green
                        try:
                            progress_labels[idx].config(foreground='green')
                        except Exception:
                            pass

                        with lock:
                            results.append({"index": idx, "success": True, "result": res})
                    else:
                        progress_vars[idx].set(0)
                        err_text = res.get('error') or ''
                        self.log_status(f"❌ 视频 {idx+1} 失败: {err_text}")
                        # 尝试从错误文本中解析 code 并显示友好建议
                        try:
                            import re
                            m = re.search(r'code=(\d+)', err_text)
                            if m:
                                code = int(m.group(1))
                                mapping = ERROR_CODE_MAP.get(code)
                                if mapping:
                                    # 弹出建议给用户
                                    def _show():
                                        messagebox.showwarning(mapping.get('title', '错误'), f"任务 {idx+1} 出现错误 (code={code})\n\n{mapping.get('suggestion')}")
                                    self.root.after(0, _show)
                        except Exception:
                            pass
                        # mark label red
                        try:
                            progress_labels[idx].config(foreground='red')
                        except Exception:
                            pass
                        with lock:
                            results.append({"index": idx, "success": False, "error": res.get('error')})
                except Exception as e:
                    progress_vars[idx].set(0)
                    self.log_status(f"❌ 视频 {idx+1} 异常: {e}")
                    with lock:
                        results.append({"index": idx, "success": False, "error": str(e)})

        # 清理进度条UI
        def cleanup_progress_ui():
            progress_frame.destroy()
            self.progress_var.set(100)  # 设置主进度条为完成

        self.root.after(1000, cleanup_progress_ui)  # 1秒后清理

        # 统计结果
        successful = [r for r in results if r.get("success")]
        failed = [r for r in results if not r.get("success")]

        self.log_status(f"\n📊 批量生成完成!")
        self.log_status(f"✅ 成功: {len(successful)}")
        self.log_status(f"❌ 失败: {len(failed)}")

        if successful:
            self.log_status("\n成功的视频:")
            for result in successful:
                r = result.get("result", {})
                self.log_status(f"  • 视频 {result['index'] + 1}: {r.get('filename') or r.get('video_url')}")

        if failed:
            self.log_status("\n失败的视频:")
            for result in failed:
                self.log_status(f"  • 视频 {result['index'] + 1}: {result.get('error')}")

        # 显示结果对话框
        if len(successful) == total_inputs:
            messagebox.showinfo("批量生成完成", f"所有 {total_inputs} 个视频生成成功！")
        elif len(successful) > 0:
            messagebox.showwarning("批量生成完成", f"生成完成：{len(successful)} 成功，{len(failed)} 失败")
        else:
            messagebox.showerror("批量生成失败", "所有视频生成都失败了！")

        # 询问是否打开输出目录
        if successful and messagebox.askyesno("完成", "是否打开视频存放目录？"):
            import subprocess
            videos_dir = self.generator.output_base_dir
            if os.path.exists(videos_dir):
                subprocess.run(["open", videos_dir])

    def show_downloaded_videos(self):
        """显示已下载的视频"""
        try:
            videos = self.generator.list_downloaded_videos()

            if not videos:
                messagebox.showinfo("已下载视频", "还没有下载任何视频。")
                return

            # 创建新窗口显示视频列表
            video_window = tk.Toplevel(self.root)
            video_window.title("已下载视频")
            video_window.geometry("600x400")

            # 创建文本框显示视频信息
            text_frame = ttk.Frame(video_window)
            text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

            text_widget = tk.Text(text_frame, wrap=tk.WORD, font=("Consolas", 10))
            scrollbar = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=text_widget.yview)
            text_widget.configure(yscrollcommand=scrollbar.set)

            text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

            # 添加视频信息
            text_widget.insert(tk.END, "📁 已下载视频整理:\n\n")

            total_videos = 0
            total_size = 0

            for lang, chapters in videos.items():
                text_widget.insert(tk.END, f"🌍 语言: {lang}\n")
                for chapter, video_list in chapters.items():
                    text_widget.insert(tk.END, f"  📖 章节 {chapter}:\n")
                    for video in video_list:
                        text_widget.insert(tk.END, f"    🎬 {video['filename']} ({video['size_mb']} MB)\n")
                        text_widget.insert(tk.END, f"       路径: {video['path']}\n\n")
                        total_videos += 1
                        total_size += video['size_mb']

            text_widget.insert(tk.END, f"📊 统计: 共 {total_videos} 个视频，总大小 {total_size:.1f} MB\n")

            # 添加打开文件夹按钮
            def open_videos_folder():
                import subprocess
                videos_dir = self.generator.output_base_dir
                if os.path.exists(videos_dir):
                    subprocess.run(["open", videos_dir])
                else:
                    messagebox.showerror("错误", f"视频文件夹不存在: {videos_dir}")

            button_frame = ttk.Frame(video_window)
            button_frame.pack(fill=tk.X, padx=10, pady=(0, 10))

            ttk.Button(button_frame, text="打开视频文件夹", command=open_videos_folder).pack(side=tk.RIGHT)

            text_widget.config(state=tk.DISABLED)

        except Exception as e:
            messagebox.showerror("错误", f"获取视频列表失败: {str(e)}")

def main():
    root = tk.Tk()
    app = HeyGenGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()