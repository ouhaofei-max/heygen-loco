#!/usr/bin/env python3
"""
HeyGen视频生成器 - 图形用户界面
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import threading
import os
import json
from dotenv import load_dotenv
from local_heygen import LocalHeyGenVideoGenerator, HeyGenStageError
import batch_generate as batch_mod
import time
import pathlib
from collections import deque
import download_queue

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
        # 从环境获取 API Key（本地请在 .env.heygen 或环境变量中设置 HEYGEN_API_KEY）
        # 不在代码中存放或回退任何真实密钥以避免泄露。
        self.api_key = os.getenv('HEYGEN_API_KEY') or ''
        # 不要因为没有 env 文件就退出，直接将默认 key 应用到 generator（用户可随时覆盖）
        self.generator = LocalHeyGenVideoGenerator(self.api_key)

        # determine API plan from environment (default to 'free')
        self.api_plan = os.getenv('HEYGEN_API_PLAN', 'free').strip().lower()
        # allowed resolutions based on plan
        if self.api_plan in ('pro', 'scale'):
            self.allowed_resolutions = ["360p", "480p", "720p", "1080p"]
        else:
            # free plan: max 720p
            self.allowed_resolutions = ["360p", "480p", "720p"]

        # 用户配置持久化
        config_path_env = os.getenv('HEYGEN_GUI_CONFIG_PATH')
        try:
            self.config_path = pathlib.Path(config_path_env) if config_path_env else pathlib.Path.home() / '.heygen_gui_prefs.json'
        except Exception:
            self.config_path = pathlib.Path.home() / '.heygen_gui_prefs.json'
        self._config_data = self._load_user_config()

        saved_output_dir = self._config_data.get('output_directory')
        if saved_output_dir:
            try:
                self.generator.set_output_directory(saved_output_dir)
            except Exception:
                pass

        default_res = self._config_data.get('default_resolution')
        if default_res in self.allowed_resolutions:
            self._resolution_pref = default_res
        else:
            self._resolution_pref = "720p" if "720p" in self.allowed_resolutions else self.allowed_resolutions[-1]

        self._parallel_enabled = bool(self._config_data.get('parallel_enabled', True))

        # 窗口居中显示
        self.center_window()

        # 确保窗口在最前面
        self.root.lift()
        self.root.focus_force()
        self.root.attributes('-topmost', True)
        self.root.after(1000, lambda: self.root.attributes('-topmost', False))

        # status file path and history length (can be overridden via env)
        default_status_path = os.getenv('HEYGEN_GUI_STATUS_PATH') or (pathlib.Path(os.getcwd()) / '.heygen_gui_status.json')
        try:
            self.status_path = pathlib.Path(default_status_path)
        except Exception:
            self.status_path = pathlib.Path(os.getcwd()) / '.heygen_gui_status.json'
        try:
            self.status_history_len = int(os.getenv('HEYGEN_GUI_STATUS_HISTORY', '50'))
        except Exception:
            self.status_history_len = 50

    def _load_user_config(self) -> dict:
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        return data
        except Exception:
            pass
        return {}

    def _save_user_config(self) -> None:
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = self.config_path.parent / f"{self.config_path.name}.tmp"
            with open(tmp_path, 'w', encoding='utf-8') as f:
                json.dump(self._config_data, f, ensure_ascii=False, indent=2)
            tmp_path.replace(self.config_path)
        except Exception:
            pass

    def _set_config_value(self, key: str, value):
        if not hasattr(self, '_config_data') or self._config_data is None:
            self._config_data = {}
        if value is None:
            self._config_data.pop(key, None)
        else:
            self._config_data[key] = value
        try:
            self._config_data['_updated_at'] = int(time.time())
        except Exception:
            pass
        self._save_user_config()

    def _persist_output_dir(self):
        try:
            out_dir = self.output_dir_var.get().strip()
        except Exception:
            out_dir = None
        if out_dir:
            self._set_config_value('output_directory', out_dir)

    def _apply_output_dir_from_entry(self):
        out_dir = None
        try:
            out_dir = self.output_dir_var.get().strip()
        except Exception:
            pass
        if not out_dir:
            return
        try:
            self.generator.set_output_directory(out_dir)
            os.makedirs(out_dir, exist_ok=True)
            self._persist_output_dir()
        except Exception as exc:
            try:
                self.log_status(f"⚠️ 无法应用输出目录 {out_dir}: {exc}")
            except Exception:
                pass

    def _on_parallel_toggle(self):
        enabled = bool(self.parallel_var.get()) if hasattr(self, 'parallel_var') else True
        self._parallel_enabled = enabled
        self._set_config_value('parallel_enabled', enabled)

    def _on_resolution_pref_change(self, res_var):
        try:
            value = res_var.get()
        except Exception:
            value = None
        if value and value in self.allowed_resolutions and value != getattr(self, '_resolution_pref', None):
            self._resolution_pref = value
            self._set_config_value('default_resolution', value)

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

        # API Key 状态和配额区域
        self.api_status_frame = ttk.Frame(self.main_frame)
        self.api_status_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        if self.api_key:
            status_text = f"✅ API Key 已配置 ({self.api_key[:8]}...)"
            status_color = 'green'
        else:
            status_text = "⚠️  请配置 API Key 以开始使用"
            status_color = 'orange'
        self.api_status_label = ttk.Label(self.api_status_frame, text=status_text, foreground=status_color)
        self.api_status_label.pack(side=tk.LEFT, padx=(0, 10))

        # 查询配额按钮
        self.quota_btn = ttk.Button(self.api_status_frame, text="查询剩余配额", command=self.query_quota)
        self.quota_btn.pack(side=tk.LEFT)

        # 查询用户信息按钮
        self.userinfo_btn = ttk.Button(self.api_status_frame, text="查询用户信息", command=self.query_userinfo)
        self.userinfo_btn.pack(side=tk.LEFT, padx=(6,0))

        # 配额显示区域
        self.quota_var = tk.StringVar(value="")
        self.quota_label = ttk.Label(self.api_status_frame, textvariable=self.quota_var, foreground='blue')
        self.quota_label.pack(side=tk.LEFT, padx=(10,0))

        # 用户信息显示区域
        self.userinfo_var = tk.StringVar(value="")
        self.userinfo_label = ttk.Label(self.api_status_frame, textvariable=self.userinfo_var, foreground='purple')
        self.userinfo_label.pack(side=tk.LEFT, padx=(10,0))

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

        # 输入框列表和容器必须在 toggle_input_mode 调用前初始化
        self.input_entries = []
        self.input_vars = []
        self.input_seq_labels = []
        self.input_manual_seq = []

        self.multi_control_frame = ttk.Frame(self.multi_input_frame)
        self.multi_control_frame.pack(fill=tk.X, pady=(0, 10))
        ttk.Button(self.multi_control_frame, text="➕ 添加", command=self.add_input_entry).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(self.multi_control_frame, text="➖ 删除", command=self.remove_input_entry).pack(side=tk.LEFT)

        self.entries_container = ttk.Frame(self.multi_input_frame)
        self.entries_container.pack(fill=tk.BOTH, expand=True)

        # 自定义模式容器（默认隐藏，通过 pack 控制显示）
        self.custom_container = ttk.Frame(self.multi_input_frame)
        self.custom_container.columnconfigure(1, weight=1)
        self.custom_label = ttk.Label(self.custom_container, text="自定义变量 JSON:")
        self.custom_label.grid(row=0, column=0, sticky=tk.NW)
        self.custom_text = tk.Text(self.custom_container, height=10, width=60, wrap=tk.WORD)
        self.custom_text.grid(row=0, column=1, sticky=(tk.W, tk.E))
        self.custom_scroll = ttk.Scrollbar(self.custom_container, orient=tk.VERTICAL, command=self.custom_text.yview)
        self.custom_scroll.grid(row=0, column=2, sticky=(tk.N, tk.S))
        self.custom_text.configure(yscrollcommand=self.custom_scroll.set)

        # 语言
        ttk.Label(self.main_frame, text="语言:").grid(row=4, column=0, sticky=tk.W, pady=5)
        self.lang_var = tk.StringVar(value="zh")
        self.lang_combo = ttk.Combobox(self.main_frame, textvariable=self.lang_var,
                                      values=["zh", "en", "ja", "ko"], state="readonly", width=10)
        self.lang_combo.grid(row=4, column=1, sticky=tk.W, pady=5, padx=(10, 0))

        # 章节号
        ttk.Label(self.main_frame, text="章节号:").grid(row=5, column=0, sticky=tk.W, pady=5)
        self.chapter_var = tk.IntVar(value=1)
        self.chapter_spin = tk.Spinbox(self.main_frame, from_=1, to=100, textvariable=self.chapter_var, width=10)
        self.chapter_spin.grid(row=5, column=1, sticky=tk.W, pady=5, padx=(10, 0))

        # 视频标题
        ttk.Label(self.main_frame, text="视频标题:").grid(row=6, column=0, sticky=tk.W, pady=5)
        self.title_var = tk.StringVar(value="New Video")
        self.title_entry = ttk.Entry(self.main_frame, textvariable=self.title_var, width=50)
        self.title_entry.grid(row=6, column=1, sticky=(tk.W, tk.E), pady=5, padx=(10, 0))

        # 模板ID（可选）
        ttk.Label(self.main_frame, text="模板ID (可选):").grid(row=7, column=0, sticky=tk.W, pady=5)
        self.template_var = tk.StringVar()
        self.template_entry = ttk.Entry(self.main_frame, textvariable=self.template_var, width=50)
        self.template_entry.grid(row=7, column=1, sticky=(tk.W, tk.E), pady=5, padx=(10, 0))

        # API Key 折叠
        self.api_collapsed = True

        def _toggle_api_collapse():
            self.api_collapsed = not self.api_collapsed
            if self.api_collapsed:
                api_details_frame.grid_forget()
                collapse_btn.config(text="展开 API Key")
            else:
                api_details_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=5)
                collapse_btn.config(text="收起 API Key")

        apiwrap = ttk.Frame(self.main_frame)
        apiwrap.grid(row=8, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        collapse_btn = ttk.Button(apiwrap, text="展开 API Key", width=12, command=_toggle_api_collapse)
        collapse_btn.grid(row=0, column=0, sticky=tk.W, padx=(0,6))

        api_details_frame = ttk.Frame(apiwrap)

        api_frame = ttk.Frame(api_details_frame)
        api_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=5)
        api_frame.columnconfigure(1, weight=1)

        ttk.Label(api_frame, text="API Key:").grid(row=0, column=0, sticky=tk.W, padx=(0,6))
        self.api_key_entry_var = tk.StringVar()
        try:
            raw = os.getenv('HEYGEN_API_KEY') or self.generator.api_key or ''
        except Exception:
            raw = ''
        self._raw_api_key = raw
        self.api_key_shown = False

        def _mask(k):
            if not k:
                return ''
            k = str(k)
            if len(k) <= 8:
                return k[:2] + '****' + k[-2:]
            return k[:4] + '...' + k[-4:]

        self.api_key_entry_var.set(_mask(self._raw_api_key))
        self.api_key_entry = ttk.Entry(api_frame, textvariable=self.api_key_entry_var, width=34)
        self.api_key_entry.grid(row=0, column=1, sticky=(tk.W, tk.E))

        btn_frame = ttk.Frame(api_frame)
        btn_frame.grid(row=0, column=2, sticky=tk.E, padx=(6,0))
        self.show_btn = ttk.Button(btn_frame, text="显示", width=6, command=lambda: self.toggle_api_key_visibility())
        self.show_btn.grid(row=0, column=0, padx=(0,4))
        ttk.Button(btn_frame, text="应用", width=6, command=self.apply_api_key_from_entry).grid(row=0, column=1, padx=(0,4))
        ttk.Button(btn_frame, text="粘贴", width=6, command=lambda: self.paste_key_from_clipboard_and_apply()).grid(row=0, column=2, padx=(0,4))
        ttk.Button(btn_frame, text="保存", width=6, command=lambda: self.save_key_to_envfile()).grid(row=0, column=3)

        if not self.api_collapsed:
            api_details_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=5)

        # 预设 / avatar / voice / 并发 / 下载 控件
        options_frame = ttk.Frame(self.main_frame)
        options_frame.grid(row=9, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)

        self.preset_var = tk.StringVar(value="(none)")
        ttk.Label(options_frame, text="预设:").grid(row=0, column=0, sticky=tk.W)
        self.preset_combo = ttk.Combobox(options_frame, textvariable=self.preset_var,
                                        values=["(none)", "dongshuo", "shuhei", "william"], state="readonly", width=12)
        self.preset_combo.grid(row=0, column=1, sticky=tk.W, padx=(5, 15))
        self.PRESET_MAP = {
            "dongshuo": {"avatar_id": "d50c222232604c349d9fd1127d1246e1", "voice_id": "a38613e06f5c439380dfbe4499941933"},
            "shuhei": {"avatar_id": "ec41a38df401475791c95ec9437e8e4d", "voice_id": "b7e9c86648b34cc49dee7b01b0e3aec7"},
            "william": {"avatar_id": "0c0e646bb4b34d7ca8c52b7e93fb4119", "voice_id": "4a610594bf864d7b9ce7b9ce73288ef8"},
        }
        self.preset_combo.bind('<<ComboboxSelected>>', self.on_preset_selected)

        ttk.Label(options_frame, text="avatar_id:").grid(row=0, column=2, sticky=tk.W)
        self.avatar_var = tk.StringVar()
        ttk.Entry(options_frame, textvariable=self.avatar_var, width=30).grid(row=0, column=3, sticky=tk.W, padx=(5, 0))

        ttk.Label(options_frame, text="voice_id:").grid(row=1, column=0, sticky=tk.W, pady=(5,0))
        self.voice_var = tk.StringVar()
        ttk.Entry(options_frame, textvariable=self.voice_var, width=30).grid(row=1, column=1, sticky=tk.W, pady=(5,0), padx=(5,15))

        ttk.Button(options_frame, text="刷新头像/声音", command=self.refresh_avatars_voices).grid(row=1, column=2, sticky=tk.W, padx=(5,10))
        self.avail_status_var = tk.StringVar(value="未加载")
        ttk.Label(options_frame, textvariable=self.avail_status_var).grid(row=1, column=3, sticky=tk.W)

        self._available_avatars = []
        self._available_voices = []

        self.download_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(options_frame, text="下载视频", variable=self.download_var).grid(row=0, column=4, rowspan=2, padx=(15,0))

        self.parallel_var = tk.BooleanVar(value=self._parallel_enabled)
        ttk.Checkbutton(options_frame, text="并发生成", variable=self.parallel_var,
                        command=self._on_parallel_toggle).grid(row=0, column=5, rowspan=2, padx=(10,0))

        ttk.Label(options_frame, text="输出目录:").grid(row=2, column=0, sticky=tk.W, pady=(8,0))
        current_out_dir = self.generator.output_base_dir
        self.output_dir_var = tk.StringVar(value=current_out_dir)
        out_entry = ttk.Entry(options_frame, textvariable=self.output_dir_var, width=40)
        out_entry.grid(row=2, column=1, columnspan=2, sticky=tk.W, pady=(8,0), padx=(5,10))

        def browse_output_dir():
            d = filedialog.askdirectory(initialdir=os.getcwd())
            if d:
                self.output_dir_var.set(d)
                self._apply_output_dir_from_entry()

        out_entry.bind("<FocusOut>", lambda event: self._apply_output_dir_from_entry())
        ttk.Button(options_frame, text="浏览", command=browse_output_dir).grid(row=2, column=3, sticky=tk.W, pady=(8,0))

        # 按钮框架
        button_frame = ttk.Frame(self.main_frame)
        button_frame.grid(row=10, column=0, columnspan=2, pady=20)

        self.generate_btn = ttk.Button(button_frame, text="开始生成视频",
                                      command=self.start_generation)
        self.generate_btn.grid(row=0, column=0, padx=(0, 10))

        ttk.Button(button_frame, text="查看已下载视频", command=self.show_downloaded_videos).grid(row=0, column=1, padx=(0, 10))
        ttk.Button(button_frame, text="清除", command=self.clear_form).grid(row=0, column=2, padx=(0, 10))
        ttk.Button(button_frame, text="退出", command=self.root.quit).grid(row=0, column=3)
        ttk.Button(button_frame, text="复制状态", command=self.copy_status_to_clipboard).grid(row=0, column=4, padx=(0, 10))
        ttk.Button(button_frame, text="队列监控", command=self.open_queue_monitor).grid(row=0, column=5, padx=(0, 10))

        self.status_frame = ttk.LabelFrame(self.main_frame, text="状态信息", padding="10")
        self.status_frame.grid(row=11, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(10, 0))
        self.main_frame.rowconfigure(11, weight=1)
        self.status_frame.columnconfigure(0, weight=1)
        self.status_frame.rowconfigure(0, weight=1)

        self.status_text = tk.Text(self.status_frame, height=8, wrap=tk.WORD, state=tk.DISABLED)
        scrollbar = ttk.Scrollbar(self.status_frame, orient=tk.VERTICAL, command=self.status_text.yview)
        self.status_text.configure(yscrollcommand=scrollbar.set)
        self.status_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))

        self.status_text.bind('<Button-3>', self._on_status_right_click)

        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(self.main_frame, variable=self.progress_var,
                                           maximum=100, mode='determinate')
        self.progress_bar.grid(row=12, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))

        self.batch_progress_frame = ttk.LabelFrame(self.main_frame, text="批量生成进度", padding="10")

        self.toggle_input_mode()

    def query_userinfo(self):
        """异步查询HeyGen用户信息并显示"""

        def do_query():
            self.userinfo_var.set("查询中...")
            result = self.generator.get_user_info()
            if 'error' in result:
                self.userinfo_var.set("查询失败")
                messagebox.showerror("用户信息查询失败", f"错误信息: {result['error']}")
            else:
                summary = []
                for k, v in result.get('data', {}).items():
                    summary.append(f"{k}: {v}")
                summary_str = ", ".join(summary) if summary else str(result)
                self.userinfo_var.set(summary_str[:60] + ("..." if len(summary_str) > 60 else ""))
                messagebox.showinfo("HeyGen 用户信息", json.dumps(result, ensure_ascii=False, indent=2))

        threading.Thread(target=do_query, daemon=True).start()

    def query_quota(self):
        """异步查询HeyGen剩余配额并显示"""

        def do_query():
            self.quota_var.set("查询中...")
            result = self.generator.get_remaining_quota()
            if 'error' in result:
                self.quota_var.set("查询失败")
                messagebox.showerror("配额查询失败", f"错误信息: {result['error']}")
            else:
                summary = []
                for k, v in result.get('data', {}).items():
                    summary.append(f"{k}: {v}")
                summary_str = ", ".join(summary) if summary else str(result)
                self.quota_var.set(summary_str[:60] + ("..." if len(summary_str) > 60 else ""))
                messagebox.showinfo("HeyGen 剩余配额", json.dumps(result, ensure_ascii=False, indent=2))

        threading.Thread(target=do_query, daemon=True).start()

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

        # API Key 可折叠区域（默认折叠）
        self.api_collapsed = True
        def _toggle_api_collapse():
            self.api_collapsed = not self.api_collapsed
            if self.api_collapsed:
                # hide details
                api_details_frame.grid_forget()
                collapse_btn.config(text="展开 API Key")
            else:
                api_details_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=5)
                collapse_btn.config(text="收起 API Key")

        apiwrap = ttk.Frame(self.main_frame)
        apiwrap.grid(row=8, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        collapse_btn = ttk.Button(apiwrap, text="展开 API Key", width=12, command=_toggle_api_collapse)
        collapse_btn.grid(row=0, column=0, sticky=tk.W, padx=(0,6))

        api_details_frame = ttk.Frame(apiwrap)
        # initially collapsed: do not grid api_details_frame until expanded

        # 精简版 API Key 控件：放在紧凑的一行，按钮下方显示详细控件
        api_frame = ttk.Frame(api_details_frame)
        api_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=5)
        api_frame.columnconfigure(1, weight=1)

        ttk.Label(api_frame, text="API Key:").grid(row=0, column=0, sticky=tk.W, padx=(0,6))
        self.api_key_entry_var = tk.StringVar()
        try:
            import os
            raw = os.getenv('HEYGEN_API_KEY') or self.generator.api_key or ''
        except Exception:
            raw = ''
        # 存储未掩码的原始 key（仅内存）
        self._raw_api_key = raw
        self.api_key_shown = False
        def _mask(k):
            if not k:
                return ''
            k = str(k)
            if len(k) <= 8:
                return k[:2] + '****' + k[-2:]
            return k[:4] + '...' + k[-4:]
        self.api_key_entry_var.set(_mask(self._raw_api_key))

        # 更紧凑的 Entry（指定宽度）
        self.api_key_entry = ttk.Entry(api_frame, textvariable=self.api_key_entry_var, width=34)
        self.api_key_entry.grid(row=0, column=1, sticky=(tk.W, tk.E))

        # 小尺寸按钮组（使用 grid，不混用 pack）
        btn_frame = ttk.Frame(api_frame)
        btn_frame.grid(row=0, column=2, sticky=tk.E, padx=(6,0))
        self.show_btn = ttk.Button(btn_frame, text="显示", width=6, command=lambda: self.toggle_api_key_visibility())
        self.show_btn.grid(row=0, column=0, padx=(0,4))
        ttk.Button(btn_frame, text="应用", width=6, command=self.apply_api_key_from_entry).grid(row=0, column=1, padx=(0,4))
        ttk.Button(btn_frame, text="粘贴", width=6, command=lambda: self.paste_key_from_clipboard_and_apply()).grid(row=0, column=2, padx=(0,4))
        ttk.Button(btn_frame, text="保存", width=6, command=lambda: self.save_key_to_envfile()).grid(row=0, column=3)

        # ensure collapse state reflects initial setting
        if self.api_collapsed:
            # keep details hidden (do not grid)
            try:
                api_details_frame.grid_forget()
            except Exception:
                pass
        else:
            # place details just below the collapse button inside apiwrap
            api_details_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=5)

        # 预设 / avatar / voice / 并发 / 下载 控件
        options_frame = ttk.Frame(self.main_frame)
        options_frame.grid(row=9, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)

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

        # refresh avatars/voices 按钮和状态
        ttk.Button(options_frame, text="刷新头像/声音", command=self.refresh_avatars_voices).grid(row=1, column=2, sticky=tk.W, padx=(5,10))
        self.avail_status_var = tk.StringVar(value="未加载")
        ttk.Label(options_frame, textvariable=self.avail_status_var).grid(row=1, column=3, sticky=tk.W)

        # 缓存可用列表
        self._available_avatars = []  # list of {id,name}
        self._available_voices = []

        # 并发: 不再通过独立控件设置，并发由输入项数量决定（每段一任务）
        # （原来的并发控件被移除）

        # 下载开关
        self.download_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(options_frame, text="下载视频", variable=self.download_var).grid(row=0, column=4, rowspan=2, padx=(15,0))

        # 并发开关
        self.parallel_var = tk.BooleanVar(value=self._parallel_enabled)
        ttk.Checkbutton(options_frame, text="并发生成", variable=self.parallel_var,
                        command=self._on_parallel_toggle).grid(row=0, column=5, rowspan=2, padx=(10,0))

        # 输出目录选择
        ttk.Label(options_frame, text="输出目录:").grid(row=2, column=0, sticky=tk.W, pady=(8,0))
        current_out_dir = self.generator.output_base_dir
        self.output_dir_var = tk.StringVar(value=current_out_dir)
        out_entry = ttk.Entry(options_frame, textvariable=self.output_dir_var, width=40)
        out_entry.grid(row=2, column=1, columnspan=2, sticky=tk.W, pady=(8,0), padx=(5,10))

        def browse_output_dir():
            d = filedialog.askdirectory(initialdir=os.getcwd())
            if d:
                self.output_dir_var.set(d)
                self._apply_output_dir_from_entry()

        out_entry.bind("<FocusOut>", lambda event: self._apply_output_dir_from_entry())
        ttk.Button(options_frame, text="浏览", command=browse_output_dir).grid(row=2, column=3, sticky=tk.W, pady=(8,0))

        # 按钮框架
        button_frame = ttk.Frame(self.main_frame)
        button_frame.grid(row=10, column=0, columnspan=2, pady=20)

        # 生成按钮
        self.generate_btn = ttk.Button(button_frame, text="开始生成视频",
                                      command=self.start_generation)
        self.generate_btn.grid(row=0, column=0, padx=(0, 10))

        # 队列监控按钮（打开队列管理窗口）
        ttk.Button(button_frame, text="队列监控", command=self.open_queue_monitor).grid(row=0, column=5, padx=(0,10))

        # 查看视频按钮
        ttk.Button(button_frame, text="查看已下载视频", command=self.show_downloaded_videos).grid(row=0, column=1, padx=(0, 10))

        # 清除按钮
        ttk.Button(button_frame, text="清除", command=self.clear_form).grid(row=0, column=2, padx=(0, 10))

        # 复制状态按钮（将状态文本复制到剪贴板，便于粘贴错误信息）
        ttk.Button(button_frame, text="复制状态", command=self.copy_status_to_clipboard).grid(row=0, column=4, padx=(0, 10))

        # 退出按钮
        ttk.Button(button_frame, text="退出", command=self.root.quit).grid(row=0, column=3)

        # 状态显示区域
        self.status_frame = ttk.LabelFrame(self.main_frame, text="状态信息", padding="10")
        self.status_frame.grid(row=11, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(10, 0))
        self.main_frame.rowconfigure(11, weight=1)
        self.status_frame.columnconfigure(0, weight=1)
        self.status_frame.rowconfigure(0, weight=1)

        # 状态文本框
        self.status_text = tk.Text(self.status_frame, height=8, wrap=tk.WORD, state=tk.DISABLED)
        scrollbar = ttk.Scrollbar(self.status_frame, orient=tk.VERTICAL, command=self.status_text.yview)
        self.status_text.configure(yscrollcommand=scrollbar.set)

        self.status_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))

        # 右键菜单: 复制/清空状态
        self.status_text.bind('<Button-3>', self._on_status_right_click)

        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(self.main_frame, variable=self.progress_var,
                                           maximum=100, mode='determinate')
        self.progress_bar.grid(row=12, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))

        # 批量进度条区域（默认隐藏）
        self.batch_progress_frame = ttk.LabelFrame(self.main_frame, text="批量生成进度", padding="10")
        # 暂时不grid，只在需要时显示

        # 初始化输入模式
        self.toggle_input_mode()

    def add_input_entry(self):
        """添加一个输入框"""
        mode = self.input_mode_var.get()
        index = len(self.input_entries) + 1

        entry_frame = ttk.Frame(self.entries_container)
        entry_frame.pack(fill=tk.X, pady=2)

        if mode == "multi_text":
            ttk.Label(entry_frame, text=f"文字 {index}:").pack(side=tk.LEFT, padx=(0, 5))

            text_widget = tk.Text(entry_frame, height=4, width=42, wrap=tk.WORD)
            text_widget.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

            default_res = getattr(self, '_resolution_pref', None)
            if not default_res or default_res not in self.allowed_resolutions:
                default_res = "720p" if "720p" in self.allowed_resolutions else self.allowed_resolutions[0]
            res_var = tk.StringVar(value=default_res)
            res_combo = ttk.Combobox(entry_frame, textvariable=res_var, values=self.allowed_resolutions, width=6, state="readonly")
            res_combo.pack(side=tk.LEFT, padx=(0,5))
            try:
                res_var.trace_add('write', lambda *args, var=res_var: self._on_resolution_pref_change(var))
            except Exception:
                pass

            self.input_entries.append((text_widget, res_var))
            self.input_vars.append(None)
        elif mode == "multi_audio":
            ttk.Label(entry_frame, text=f"音频 {index}:").pack(side=tk.LEFT, padx=(0, 5))

            var = tk.StringVar()
            entry = ttk.Entry(entry_frame, textvariable=var, width=50)
            entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

            self.input_entries.append(None)
            self.input_vars.append(var)
        else:
            ttk.Label(entry_frame, text=f"自定义 {index}").pack(side=tk.LEFT, padx=(0, 5))
            text_widget = tk.Text(entry_frame, height=4, width=42, wrap=tk.WORD)
            text_widget.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
            self.input_entries.append((text_widget, None))
            self.input_vars.append(None)

        seq_label = ttk.Label(entry_frame, text="编号: -")
        seq_label.pack(side=tk.LEFT, padx=(5,5))
        self.input_seq_labels.append(seq_label)
        self.input_manual_seq.append(None)
        idx_local = len(self.input_seq_labels) - 1
        ttk.Button(entry_frame, text="编辑序号", command=lambda idx=idx_local: self._on_edit_seq(idx)).pack(side=tk.LEFT, padx=(2,5))

        ttk.Button(entry_frame, text="🗑️", command=lambda: self.remove_specific_entry(entry_frame)).pack(side=tk.RIGHT)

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
            # 从序号标签列表中移除对应项（如果存在）
            if index < len(self.input_seq_labels):
                self.input_seq_labels.pop(index)
            if index < len(self.input_manual_seq):
                self.input_manual_seq.pop(index)

            # 重新编号剩余的标签
            self.renumber_entries()

    def _on_edit_seq(self, index: int):
        """Allow user to manually set or clear the seq for a specific input."""
        try:
            # prompt user for integer or blank to clear
            cur = None
            try:
                cur = self.input_manual_seq[index]
            except Exception:
                cur = None

            prompt = f"为输入 {index+1} 设置手动序号 (留空以清除):"
            val = simpledialog.askstring("编辑序号", prompt)
            if val is None:
                return  # user cancelled
            val = val.strip()
            if val == "":
                # clear manual
                self.input_manual_seq[index] = None
                # update label to show reserved or -
                try:
                    lbl = self.input_seq_labels[index]
                    # if label currently shows a number, keep it; otherwise show -
                    lbl_text = lbl.cget('text') if hasattr(lbl, 'cget') else f"编号: -"
                    if '编号:' in lbl_text:
                        # leave as-is (reserved value remains)
                        pass
                except Exception:
                    pass
                # unreserve in DB if possible
                try:
                    # try to parse current label to find seq to unreserve
                    try:
                        lbl = self.input_seq_labels[index]
                        txt = lbl.cget('text') if hasattr(lbl, 'cget') else ''
                        import re
                        m = re.search(r"(\d{3})", txt)
                        if m:
                            seq_to = int(m.group(1))
                            download_queue.unreserve_seq(self.lang_var.get(), self.chapter_var.get(), seq_to)
                    except Exception:
                        pass
                except Exception:
                    pass
                return

            # validate integer
            try:
                seq_i = int(val)
                if seq_i < 1:
                    raise ValueError()
            except Exception:
                messagebox.showerror('输入错误', '请输入大于0的整数或留空以清除')
                return

            # set manual seq and persist
            try:
                self.input_manual_seq[index] = seq_i
                # update label
                try:
                    lbl = self.input_seq_labels[index]
                    lbl.config(text=f"编号: {seq_i:03d}")
                except Exception:
                    pass
                # try to reserve the specific seq in DB
                try:
                    ok = download_queue.reserve_specific_seq(self.lang_var.get(), self.chapter_var.get(), seq_i)
                    if not ok:
                        messagebox.showwarning('冲突', f'序号 {seq_i} 已被占用，系统将尝试分配下一个可用序号')
                        # try allocating next available via DB
                        try:
                            seq_i = download_queue.reserve_seq(self.lang_var.get(), self.chapter_var.get())
                            self.input_manual_seq[index] = seq_i
                            try:
                                lbl = self.input_seq_labels[index]
                                lbl.config(text=f"编号: {int(seq_i):03d}")
                            except Exception:
                                pass
                        except Exception:
                            pass
                except Exception:
                    # fallback: try DB auto-reserve
                    try:
                        seq_i = download_queue.reserve_seq(self.lang_var.get(), self.chapter_var.get())
                        self.input_manual_seq[index] = seq_i
                    except Exception:
                        pass
                try:
                    self._write_status_file({'last_action': 'manual_seq_set', 'index': index, 'seq': seq_i})
                except Exception:
                    pass
            except Exception:
                messagebox.showerror('错误', '设置序号失败')
        except Exception:
            # outer catch-all to avoid background thread crashes from unhandled errors
            try:
                messagebox.showerror('错误', '编辑序号出现异常')
            except Exception:
                pass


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

        # 默认隐藏自定义输入容器，确保多段模式显示
        self.custom_container.pack_forget()
        if not self.multi_control_frame.winfo_manager():
            self.multi_control_frame.pack(fill=tk.X, pady=(0, 10))
        if not self.entries_container.winfo_manager():
            self.entries_container.pack(fill=tk.BOTH, expand=True)

        if mode == "multi_text":
            # 多段文字模式
            self.multi_input_frame.config(text="文字内容 (每段生成一个视频)")
            # 默认创建3个文字输入框
            for i in range(3):
                self.add_input_entry()

        elif mode == "multi_audio":
            # 多段音频模式
            self.multi_input_frame.config(text="音频URL (每个URL生成一个视频)")
            # 默认创建3个音频输入框
            for i in range(3):
                self.add_input_entry()

        else:  # custom
            # 高级变量模式
            self.multi_input_frame.config(text="输入内容")
            # 隐藏多段输入，显示自定义变量
            self.multi_control_frame.pack_forget()
            self.entries_container.pack_forget()
            if not self.custom_container.winfo_manager():
                self.custom_container.pack(fill=tk.BOTH, expand=True, pady=(0, 5))

    def on_preset_selected(self, event=None):
        """当预设被选择时，自动填充 avatar_id 和 voice_id（如果预设包含）"""
        preset = self.preset_var.get()
        if not preset or preset == "(none)":
            return
        info = self.PRESET_MAP.get(preset)
        if not info:
            return
        # 填充 avatar_id / voice_id：默认覆盖当前值（记录覆盖以便用户知晓）
        try:
            if info.get('avatar_id'):
                prev = (self.avatar_var.get() or '').strip()
                if prev and prev != info.get('avatar_id'):
                    try:
                        self.log_status(f"预设 {preset} 覆盖 avatar_id: {prev} -> {info.get('avatar_id')}")
                    except Exception:
                        pass
                self.avatar_var.set(info.get('avatar_id'))
            if info.get('voice_id'):
                prevv = (self.voice_var.get() or '').strip()
                if prevv and prevv != info.get('voice_id'):
                    try:
                        self.log_status(f"预设 {preset} 覆盖 voice_id: {prevv} -> {info.get('voice_id')}")
                    except Exception:
                        pass
                self.voice_var.set(info.get('voice_id'))
        except Exception:
            # best-effort: fallback to previous fill behavior
            if info.get('avatar_id') and not self.avatar_var.get():
                self.avatar_var.set(info.get('avatar_id'))
            if info.get('voice_id') and not self.voice_var.get():
                self.voice_var.set(info.get('voice_id'))
        # if we don't have avatars/voices loaded yet, trigger a refresh and retry applying the preset once
        if not (self._available_avatars and self._available_voices):
            # refresh in background and then validate/apply once loaded
            def _after_refresh_check(attempts_left=1):
                # run after a short delay to allow background refresh to populate lists
                def _check():
                    if self._available_avatars and self._available_voices:
                        try:
                            self.validate_avatar_voice()
                        except Exception:
                            pass
                    else:
                        if attempts_left > 0:
                            # try one more time after triggering refresh
                            try:
                                self.refresh_avatars_voices()
                            except Exception:
                                pass
                            self.root.after(1500, lambda: _after_refresh_check(attempts_left-1))
                self.root.after(200, _check)
            # trigger initial refresh
            try:
                self.refresh_avatars_voices()
            except Exception:
                pass
            _after_refresh_check(attempts_left=1)
        else:
            self.root.after(10, self.validate_avatar_voice)

    def refresh_avatars_voices(self):
        """在后台刷新 HeyGen 上可用的 avatars 和 voices 列表"""
        def _bg():
            try:
                self._set_avail_status("正在获取…")
                # log which key (masked) is being used for this request
                try:
                    k = getattr(self.generator, 'api_key', None)
                    if k:
                        ks = str(k)
                        masked = ks[:4] + '...' + ks[-4:] if len(ks) > 8 else (ks[:2] + '****' + ks[-2:] if ks else '')
                        self.log_status(f"使用 API Key（掩码）: {masked}")
                    else:
                        self.log_status("当前无 API Key，尝试使用环境变量")
                except Exception:
                    pass
                # reload API key from environment in case user updated .env or env vars
                # BUT do not overwrite a session-applied full key with a possibly masked/old env value.
                import os
                new_key = os.getenv('HEYGEN_API_KEY')
                def _looks_masked(s):
                    try:
                        if not s:
                            return True
                        ss = str(s)
                        return '...' in ss or '****' in ss
                    except Exception:
                        return True

                if new_key:
                    try:
                        cur = getattr(self.generator, 'api_key', None)
                        # only overwrite if current key is empty or looks masked/invalid
                        if not cur or _looks_masked(cur):
                            self.generator.api_key = new_key
                        else:
                            # keep session-applied key; log that we preserved it
                            try:
                                ks = str(cur)
                                masked = ks[:4] + '...' + ks[-4:] if len(ks) > 8 else (ks[:2] + '****' + ks[-2:])
                                self.log_status(f"保留已应用的 API Key（掩码）: {masked}")
                            except Exception:
                                pass
                    except Exception:
                        pass

                avatars = []
                voices = []
                # fetch avatars with detailed error reporting
                try:
                    avatars = self.generator.list_avatars()
                except Exception as e:
                    avatars = []
                    # try to extract HTTP details if available
                    extra = ''
                    try:
                        import requests
                        if isinstance(e, requests.exceptions.HTTPError) and getattr(e, 'response', None) is not None:
                            resp = e.response
                            extra = f" (status={resp.status_code} body={resp.text[:200]})"
                    except Exception:
                        pass
                    msg = f"avatars 错误: {e}{extra}"
                    self._set_avail_status(msg)
                    self.log_status(msg)
                    # if unauthorized, prompt for API key and retry once
                    try:
                        s = str(e).lower()
                        if '401' in s or 'unauthor' in s:
                            # prompt on main thread and wait (blocking) to avoid background-thread GUI calls
                            applied = False
                            try:
                                applied = self._prompt_for_key_from_user_blocking(timeout=60)
                            except Exception:
                                applied = False
                            if applied:
                                try:
                                    avatars = self.generator.list_avatars()
                                    msg2 = f"avatars 重试成功，共 {len(avatars)} 项"
                                    self.log_status(msg2)
                                    self._set_avail_status(msg2)
                                    try:
                                        self._write_status_file({'last_action': 'refresh_avatars_success', 'avatars_count': len(avatars)})
                                    except Exception:
                                        pass
                                except Exception as e2:
                                    self.log_status(f"avatars 重试失败: {e2}")
                    except Exception:
                        pass
                # fetch voices
                try:
                    voices = self.generator.list_voices()
                except Exception as e:
                    voices = []
                    extra = ''
                    try:
                        import requests
                        if isinstance(e, requests.exceptions.HTTPError) and getattr(e, 'response', None) is not None:
                            resp = e.response
                            extra = f" (status={resp.status_code} body={resp.text[:200]})"
                    except Exception:
                        pass
                    msg = f"voices 错误: {e}{extra}"
                    self._set_avail_status(msg)
                    self.log_status(msg)
                    try:
                        s = str(e).lower()
                        if '401' in s or 'unauthor' in s:
                            applied = False
                            try:
                                applied = self._prompt_for_key_from_user_blocking(timeout=60)
                            except Exception:
                                applied = False
                            if applied:
                                try:
                                    voices = self.generator.list_voices()
                                    msg2 = f"voices 重试成功，共 {len(voices)} 项"
                                    self.log_status(msg2)
                                    self._set_avail_status(msg2)
                                    try:
                                        self._write_status_file({'last_action': 'refresh_voices_success', 'voices_count': len(voices)})
                                    except Exception:
                                        pass
                                except Exception as e2:
                                    self.log_status(f"voices 重试失败: {e2}")
                    except Exception:
                        pass

                self._available_avatars = avatars or []
                self._available_voices = voices or []

                a_cnt = len(self._available_avatars)
                v_cnt = len(self._available_voices)
                status_msg = f"已加载 avatars={a_cnt} voices={v_cnt}"
                self._set_avail_status(status_msg)
                self.log_status(status_msg)

                # after loading, validate current entries
                self.root.after(10, self.validate_avatar_voice)
            except Exception as e:
                self._set_avail_status(f"获取失败: {e}")

        t = threading.Thread(target=_bg, daemon=True)
        t.start()

    def _set_avail_status(self, text: str):
        def _update():
            self.avail_status_var.set(text)
        self.root.after(0, _update)

    def _write_status_file(self, data: dict):
        """Write a small JSON status file to project root so external tools can detect GUI activity."""
        try:
            path = getattr(self, 'status_path', pathlib.Path(os.getcwd()) / '.heygen_gui_status.json')
            existing = {}
            try:
                if path.exists():
                    with open(path, 'r', encoding='utf-8') as f:
                        existing = json.load(f)
            except Exception:
                existing = {}
            existing.update(data)
            existing['_updated_at'] = int(time.time())
            # atomic write
            tmp = path.with_suffix('.tmp')
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(existing, f, ensure_ascii=False, indent=2)
            tmp.replace(path)
        except Exception:
            pass

    def _append_status_record(self, video_id: str, video_url: str, local_path: str):
        """Append a structured record about a successful download to .heygen_gui_status.json

        Record shape: {video_id, video_url, local_path, size_bytes, timestamp}
        Keep only the most recent 50 records.
        """
        try:
            path = getattr(self, 'status_path', pathlib.Path(os.getcwd()) / '.heygen_gui_status.json')
            existing = {}
            try:
                if path.exists():
                    with open(path, 'r', encoding='utf-8') as f:
                        existing = json.load(f)
            except Exception:
                existing = {}

            recs = existing.get('recent_downloads') or []
            try:
                size = os.path.getsize(local_path) if local_path and os.path.exists(local_path) else None
            except Exception:
                size = None
            rec = {
                'video_id': video_id,
                'video_url': video_url,
                'local_path': local_path,
                'size_bytes': size,
                'timestamp': int(time.time())
            }
            recs.append(rec)
            # keep only last N
            history_len = getattr(self, 'status_history_len', 50)
            existing['recent_downloads'] = recs[-history_len:]
            existing['_updated_at'] = int(time.time())
            # atomic write
            tmp = path.with_suffix('.tmp')
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(existing, f, ensure_ascii=False, indent=2)
            tmp.replace(path)
        except Exception:
            pass

    def _reserve_seq_for_task(self, lang: str, chapter: int) -> int:
        """Reserve a seq number for (lang, chapter) and persist it to status file.

        Returns the reserved integer seq (starting from 1).
        """
        try:
            # pick a candidate that's not present on disk and try to reserve it in DB
            candidate = None
            try:
                candidate = int(self.generator.get_next_sequence(lang, chapter))
            except Exception:
                candidate = 1

            # increment candidate until we can successfully reserve it in DB
            while True:
                # skip if file already exists on disk
                try:
                    fn = self.generator._format_filename(lang=lang, chapter=chapter, seq_num=candidate)
                    if os.path.exists(fn):
                        candidate += 1
                        continue
                except Exception:
                    pass

                # try to reserve specific seq in DB
                try:
                    ok = download_queue.reserve_specific_seq(lang, chapter, candidate)
                    if ok:
                        return candidate
                    else:
                        candidate += 1
                        continue
                except Exception:
                    # fallback to DB auto-reserve
                    try:
                        got = download_queue.reserve_seq(lang, chapter)
                        return int(got)
                    except Exception:
                        return candidate
        except Exception:
            return 1

    def _unreserve_seq_for_task(self, lang: str, chapter: int, seq: int):
        """Remove a previously reserved seq from status file (best-effort)."""
        try:
            try:
                download_queue.unreserve_seq(lang, chapter, seq)
            except Exception:
                pass
        except Exception:
            pass

    def _gather_download_errors_tail(self, max_lines: int = 50) -> str:
        """Search output_base_dir for download_errors.log files and return their tails aggregated."""
        try:
            out_base = getattr(self.generator, 'output_base_dir', 'videos') or 'videos'
            root = pathlib.Path(out_base)
            if not root.exists():
                return ''
            parts = []
            for log in sorted(root.rglob('download_errors.log')):
                try:
                    # read last max_lines lines efficiently
                    dq = deque(maxlen=max_lines)
                    with open(log, 'r', encoding='utf-8', errors='ignore') as lf:
                        for line in lf:
                            dq.append(line.rstrip('\n'))
                    if dq:
                        parts.append(f'== {str(log)} (last {len(dq)} lines) ==')
                        parts.extend(list(dq))
                except Exception:
                    continue
            return '\n'.join(parts)
        except Exception:
            return ''

    def apply_api_key_from_entry(self):
        """Apply the raw API key typed into the entry. The entry may contain a masked form;
        if the entry looks masked we will prompt for confirmation to paste raw key instead.
        """
        # prefer using raw stored key if present, otherwise read entry
        # prefer using raw stored key if present, otherwise read entry
        entry_val = self.api_key_entry_var.get().strip()
        # if user toggled to show, the entry may contain raw key; otherwise it may contain masked text
        new_key = None
        if self.api_key_shown and entry_val:
            new_key = entry_val
        elif self._raw_api_key:
            # prefer the raw in-memory key
            new_key = self._raw_api_key
        else:
            # if entry contains an apparent raw (no mask markers) use it
            if entry_val and '...' not in entry_val and '****' not in entry_val:
                new_key = entry_val
        if not new_key:
            messagebox.showwarning("API Key", "请输入 API Key 或粘贴完整的 Key 后点击应用")
            return
        # refuse multi-line inputs (user may have accidentally pasted status text)
        try:
            if '\n' in new_key or '\r' in new_key or len(str(new_key).splitlines()) > 1:
                messagebox.showerror('API Key', '检测到多行输入；请只粘贴单行的 HEYGEN API Key（不要粘贴状态文本）。')
                return
        except Exception:
            pass
        try:
            # apply to generator and keep raw in memory
            self._raw_api_key = new_key
            self.generator.api_key = new_key
            # update entry display according to visibility flag
            if self.api_key_shown:
                self.api_key_entry_var.set(new_key)
            else:
                masked = (str(new_key)[:4] + '...' + str(new_key)[-4:]) if len(str(new_key)) > 8 else (str(new_key)[:2] + '****' + str(new_key)[-2:])
                self.api_key_entry_var.set(masked)
            messagebox.showinfo("API Key", "已应用新的 API Key（仅当前会话）")
            try:
                self.log_status(f"已应用 API Key（掩码）: {masked}")
            except Exception:
                pass
            try:
                self._write_status_file({'last_action': 'apply_key', 'masked_key': masked})
            except Exception:
                pass
        except Exception as e:
            messagebox.showerror("API Key", f"无法应用 API Key: {e}")

    def _prompt_for_key_from_user(self) -> bool:
        """弹出对话框请求用户粘贴完整 API Key；如果用户提供则应用并返回 True，否则返回 False"""
        try:
            raw = simpledialog.askstring("粘贴 API Key", "检测到 401 未授权，请粘贴有效的 HEYGEN API KEY（不会保存到磁盘）", show='*')
            if not raw:
                return False
            # refuse multi-line raw input
            try:
                if '\n' in raw or '\r' in raw or len(str(raw).splitlines()) > 1:
                    messagebox.showerror('API Key', '检测到多行输入；请只粘贴单行的 HEYGEN API Key（不要粘贴状态文本）。')
                    return False
            except Exception:
                pass
            self.generator.api_key = raw.strip()
            # update entry masked
            def _mask(k):
                if not k:
                    return ''
                k = str(k)
                if len(k) <= 8:
                    return k[:2] + '****' + k[-2:]
                return k[:4] + '...' + k[-4:]
            self.api_key_entry_var.set(_mask(raw))
            try:
                ks = str(raw)
                masked = ks[:4] + '...' + ks[-4:] if len(ks) > 8 else (ks[:2] + '****' + ks[-2:])
                self.log_status(f"已应用 API Key（掩码）: {masked}")
            except Exception:
                pass
            return True
        except Exception:
            return False

    def _prompt_for_key_from_user_blocking(self, timeout: int = 60) -> bool:
        """
        从后台线程调用时使用：在主线程上弹出对话框并等待用户输入。

        返回 True 表示用户粘贴并应用了 Key，False 表示用户取消或超时。
        """
        import threading

        evt = threading.Event()
        result = {"applied": False}

        def _ask():
            try:
                raw = simpledialog.askstring("粘贴 API Key", "检测到 401 未授权，请粘贴有效的 HEYGEN API KEY（不会保存到磁盘）", show='*')
                if raw:
                    # refuse multiline pasted value
                    try:
                        if '\n' in raw or '\r' in raw or len(str(raw).splitlines()) > 1:
                            messagebox.showerror('API Key', '检测到多行输入；请只粘贴单行的 HEYGEN API Key（不要粘贴状态文本）。')
                            result['applied'] = False
                            return
                    except Exception:
                        pass
                    self.generator.api_key = raw.strip()
                    # update entry masked on main thread
                    def _mask(k):
                        if not k:
                            return ''
                        k = str(k)
                        if len(k) <= 8:
                            return k[:2] + '****' + k[-2:]
                        return k[:4] + '...' + k[-4:]
                    self.api_key_entry_var.set(_mask(raw))
                    try:
                        ks = str(raw)
                        masked = ks[:4] + '...' + ks[-4:] if len(ks) > 8 else (ks[:2] + '****' + ks[-2:])
                        self.log_status(f"已应用 API Key（掩码）: {masked}")
                    except Exception:
                        pass
                    result['applied'] = True
            finally:
                evt.set()

        # schedule the dialog to run on the main thread
        try:
            self.root.after(0, _ask)
        except Exception:
            # fallback to direct call (best-effort)
            try:
                _ask()
            except Exception:
                return False

        # wait for user to respond or timeout
        notified = evt.wait(timeout)
        return result.get('applied', False) if notified else False

    def toggle_api_key_visibility(self):
        """切换 API Key 在输入框中的显示/隐藏（只影响显示，不改变已存 raw key）。"""
        try:
            # flip flag
            self.api_key_shown = not getattr(self, 'api_key_shown', False)
            if self.api_key_shown:
                # show raw
                self.api_key_entry_var.set(self._raw_api_key or '')
                try:
                    self.show_btn.config(text='隐藏')
                except Exception:
                    pass
            else:
                # show masked
                k = self._raw_api_key or ''
                if k:
                    masked = (str(k)[:4] + '...' + str(k)[-4:]) if len(str(k)) > 8 else (str(k)[:2] + '****' + str(k)[-2:])
                else:
                    masked = ''
                self.api_key_entry_var.set(masked)
                try:
                    self.show_btn.config(text='显示')
                except Exception:
                    pass
        except Exception as e:
            # best-effort: do nothing on failure
            try:
                self.log_status(f"toggle_api_key_visibility failed: {e}")
            except Exception:
                pass

    def paste_key_from_clipboard_and_apply(self):
        """从系统剪贴板读取完整 Key 并应用到当前会话（不写磁盘）。"""
        try:
            raw = None
            try:
                raw = self.root.clipboard_get()
            except Exception:
                messagebox.showwarning("粘贴失败", "无法从剪贴板读取内容，请确认剪贴板有 Key。")
                return
            if not raw:
                messagebox.showwarning("API Key", "剪贴板为空，请复制完整的 HEYGEN API Key 后重试。")
                return
            # sanitize clipboard and reject multi-line status text
            new_key = raw.strip()
            # refuse multi-line clipboard value
            try:
                if '\n' in new_key or '\r' in new_key or len(str(new_key).splitlines()) > 1:
                    messagebox.showerror('API Key', '检测到多行输入；请只粘贴单行的 HEYGEN API Key（不要粘贴状态文本）。')
                    return
            except Exception:
                pass
            # apply directly and store raw
            try:
                self._raw_api_key = new_key
                self.generator.api_key = new_key
                if self.api_key_shown:
                    self.api_key_entry_var.set(new_key)
                else:
                    masked = (str(new_key)[:4] + '...' + str(new_key)[-4:]) if len(str(new_key)) > 8 else (str(new_key)[:2] + '****' + str(new_key)[-2:])
                    self.api_key_entry_var.set(masked)
                messagebox.showinfo("API Key", "已从剪贴板应用 API Key（仅当前会话）")
                try:
                    ks = str(new_key)
                    masked = ks[:4] + '...' + ks[-4:] if len(ks) > 8 else (ks[:2] + '****' + ks[-2:])
                    self.log_status(f"已应用 API Key（掩码）: {masked}")
                except Exception:
                    pass
                try:
                    self._write_status_file({'last_action': 'paste_apply_key', 'masked_key': masked})
                except Exception:
                    pass
            except Exception as e:
                messagebox.showerror("API Key", f"无法应用剪贴板中的 Key: {e}")
        except Exception as e:
            messagebox.showerror("错误", f"粘贴并应用失败: {e}")

    def save_key_to_envfile(self):
        """把当前会话的完整 API Key 持久化写入项目根的 .env.heygen（会提示确认）。"""
        try:
            # try to obtain the raw key from generator
            # prefer raw in-memory key
            key = getattr(self, '_raw_api_key', None) or getattr(self.generator, 'api_key', None)
            # if key looks masked or empty, prompt for raw key
            need_prompt = False
            if not key:
                need_prompt = True
            else:
                ks = str(key)
                if '...' in ks or '****' in ks:
                    need_prompt = True

            if need_prompt:
                raw = simpledialog.askstring("保存 Key", "请输入要保存到 .env.heygen 的完整 HEYGEN API KEY（不会回显）", show='*')
                if not raw:
                    return
                key = raw.strip()

            # confirm with user
            if not messagebox.askyesno("确认保存", f"将把当前 Key 写入项目文件 .env.heygen\n\n请确认不要把此文件提交到远端仓库。\n\n是否继续？"):
                return

            import os
            from pathlib import Path
            p = Path(os.getcwd()) / '.env.heygen'
            with open(p, 'w', encoding='utf-8') as f:
                f.write(f"HEYGEN_API_KEY='{key}'\n")
            try:
                # restrict permissions
                os.chmod(p, 0o600)
            except Exception:
                pass
            messagebox.showinfo("保存成功", f"已将 HEYGEN_API_KEY 写入 {p}\n请重启 GUI 以确保从文件加载（或点击应用 Key 并刷新）。")
            try:
                masked = (str(key)[:4] + '...' + str(key)[-4:]) if len(str(key)) > 8 else (str(key)[:2] + '****' + str(key)[-2:])
                self._write_status_file({'last_action': 'save_env', 'masked_key': masked})
            except Exception:
                pass
        except Exception as e:
            messagebox.showerror("保存失败", f"写入 .env.heygen 失败: {e}")

    def validate_avatar_voice(self):
        """校验 avatar_id 和 voice_id 是否在已加载的列表中，更新状态框提示"""
        av = self.avatar_var.get().strip() if self.avatar_var.get() else ""
        vv = self.voice_var.get().strip() if self.voice_var.get() else ""
        msgs = []
        ok = True
        if av:
            if not any(a.get('id') == av for a in self._available_avatars):
                msgs.append(f"avatar_id 未知: {av}")
                ok = False
            else:
                # find name
                name = next((a.get('name') for a in self._available_avatars if a.get('id') == av), None)
                msgs.append(f"avatar: {name or av}")
        else:
            msgs.append("avatar: 未设置")

        if vv:
            if not any(v.get('id') == vv for v in self._available_voices):
                msgs.append(f"voice_id 未知: {vv}")
                ok = False
            else:
                name = next((v.get('name') for v in self._available_voices if v.get('id') == vv), None)
                msgs.append(f"voice: {name or vv}")
        else:
            msgs.append("voice: 未设置")

        status = " | ".join(msgs)
        if ok:
            status = "✓ " + status
        else:
            status = "✗ " + status

        self._set_avail_status(status)
        self._set_avail_status(status)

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

    def copy_status_to_clipboard(self):
        """将状态框内的全部文本复制到系统剪贴板"""
        try:
            self.status_text.config(state=tk.NORMAL)
            body = self.status_text.get(1.0, tk.END).strip()
            header = self.avail_status_var.get() if getattr(self, 'avail_status_var', None) else ''
            if header:
                text = header + '\n' + body
            else:
                text = body
            self.status_text.config(state=tk.DISABLED)
            if not text:
                messagebox.showinfo("复制状态", "没有状态文本可复制")
                return
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            messagebox.showinfo("复制状态", "已复制状态文本到剪贴板")
        except Exception as e:
            messagebox.showerror("复制失败", f"无法复制状态: {e}")

    def _on_status_right_click(self, event):
        try:
            menu = tk.Menu(self.root, tearoff=0)
            menu.add_command(label="复制全部", command=self.copy_status_to_clipboard)
            menu.add_separator()
            menu.add_command(label="清空", command=lambda: self._clear_status_text())
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _clear_status_text(self):
        try:
            self.status_text.config(state=tk.NORMAL)
            self.status_text.delete(1.0, tk.END)
            self.status_text.config(state=tk.DISABLED)
            self._set_avail_status("未加载")
        except Exception:
            pass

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

        # 在开始前把界面上选择的输出目录应用到 generator，确保下载保存到用户期望的位置
        try:
            self._apply_output_dir_from_entry()
        except Exception as exc:
            self.log_status(f"⚠️ 无法应用输出目录: {exc}")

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

        except HeyGenStageError as stage_err:
            detail = stage_err.as_dict()
            stage_name = detail.get('stage') or '未知阶段'
            core_msg = detail.get('message') or str(stage_err)
            self.log_status(f"❌ 阶段 {stage_name}: {core_msg}")
            status_code = detail.get('status_code')
            if status_code:
                self.log_status(f"   ↳ HTTP {status_code}")
            resp_snippet = detail.get('response_snippet')
            if resp_snippet:
                self.log_status(f"   ↳ 响应片段: {resp_snippet}")
            payload_snippet = detail.get('payload_snippet')
            if payload_snippet:
                self.log_status(f"   ↳ Payload: {payload_snippet}")
            messagebox.showerror(
                "生成失败",
                f"阶段: {stage_name}\n详情: {core_msg}\n"
                + (f"HTTP: {status_code}\n" if status_code else "")
                + (f"响应片段: {resp_snippet}\n" if resp_snippet else "")
            )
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
            # Chapter stays fixed unless用户特别指定；编号通过序号递增
            task["chapter"] = chapter_base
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

            # Determine sequence number per chapter (默认从1开始)，允许用户后期干涉
            try:
                # If user set a manual seq for this input, prefer it
                seq = None
                try:
                    if i < len(self.input_manual_seq) and self.input_manual_seq[i]:
                        seq = int(self.input_manual_seq[i])
                        # ensure it's persisted (in case user set it just now)
                        try:
                            path = getattr(self, 'status_path', pathlib.Path(os.getcwd()) / '.heygen_gui_status.json')
                            existing = {}
                            if path.exists():
                                try:
                                    with open(path, 'r', encoding='utf-8') as f:
                                        existing = json.load(f)
                                except Exception:
                                    existing = {}
                            allocated = existing.get('allocated_seqs', {}) or {}
                            key = f"{lang}:{task['chapter']}"
                            cur = set(allocated.get(key) or [])
                            cur.add(seq)
                            allocated[key] = sorted(list(cur))
                            existing['allocated_seqs'] = allocated
                            existing['_updated_at'] = int(time.time())
                            tmp = path.with_suffix('.tmp')
                            with open(tmp, 'w', encoding='utf-8') as tf:
                                json.dump(existing, tf, ensure_ascii=False, indent=2)
                            tmp.replace(path)
                        except Exception:
                            pass
                except Exception:
                    seq = None

                # otherwise reserve normally
                if seq is None:
                    try:
                        seq = self._reserve_seq_for_task(lang, task["chapter"])
                    except Exception:
                        seq = None

                # if we have a GUI seq label for this input, update it
                try:
                    if seq is not None and i < len(self.input_seq_labels):
                        lbl = self.input_seq_labels[i]
                        lbl.config(text=f"编号: {int(seq):03d}")
                except Exception:
                    pass
                if seq is not None:
                    task['_seq'] = int(seq)
            except Exception:
                pass

            tasks.append((i, task))

        # 执行并发任务，使用 batch_mod.process_task
        max_concurrent = max(1, total_inputs)
        if not self.parallel_var.get():
            max_concurrent = 1
            self.log_status("⚙️ 已启用顺序模式 (并发关闭)")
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
                        # Prefer local filename when available, fall back to remote URL
                        local_path = res.get('filename')
                        remote_url = res.get('video_url')
                        if local_path:
                            display = f"本地已保存为: {local_path} (远程: {remote_url})" if remote_url else f"本地已保存为: {local_path}"
                            file_or_url = local_path
                        else:
                            display = f"远程地址: {remote_url}"
                            file_or_url = remote_url
                        self.log_status(f"✅ 视频 {idx+1} 完成: {display}")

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
                        # record structured status for automation
                        try:
                            vid = res.get('video_id') or None
                            if local_path:
                                self._append_status_record(video_id=vid, video_url=remote_url, local_path=local_path)
                        except Exception:
                            pass
                    else:
                        progress_vars[idx].set(0)
                        err_text = res.get('error') or ''
                        self.log_status(f"❌ 视频 {idx+1} 失败: {err_text}")
                        detail = res.get('error_detail') or {}
                        stage = detail.get('stage')
                        if stage:
                            self.log_status(f"   ↳ 阶段: {stage}")
                        status_code = detail.get('status_code')
                        if status_code:
                            self.log_status(f"   ↳ HTTP {status_code}")
                        resp_snippet = detail.get('response_snippet')
                        if resp_snippet:
                            self.log_status(f"   ↳ 响应片段: {resp_snippet}")
                        payload_snippet = detail.get('payload_snippet')
                        if payload_snippet:
                            self.log_status(f"   ↳ Payload: {payload_snippet}")
                        # append recent download_errors.log tail to status area for easier debugging
                        try:
                            tail = self._gather_download_errors_tail(max_lines=20)
                            if tail:
                                self.log_status("--- 下载错误日志（最近片段） ---")
                                for line in tail.split('\n'):
                                    self.log_status(line)
                        except Exception:
                            pass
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

    # ------------------ 队列监控方法（列出/取消/重试） ------------------
    def open_queue_monitor(self):
        """打开队列监控窗口：列出队列任务并提供取消/重试功能"""
        if hasattr(self, '_queue_win') and getattr(self, '_queue_win', None) and self._queue_win.winfo_exists():
            try:
                self._queue_win.lift()
                return
            except Exception:
                pass

        self._queue_win = tk.Toplevel(self.root)
        self._queue_win.title('下载队列监控')
        self._queue_win.geometry('900x420')

        cols = ('id', 'status', 'video_id', 'video_url', 'local_path', 'attempts', 'max_attempts', 'last_error')
        tree = ttk.Treeview(self._queue_win, columns=cols, show='headings')
        for c in cols:
            tree.heading(c, text=c)
            # make URL/path/error wider
            if c in ('video_url', 'local_path', 'last_error'):
                tree.column(c, width=280, anchor=tk.W)
            else:
                tree.column(c, width=80, anchor=tk.W)
        tree.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        self._queue_tree = tree

        btn_frame = ttk.Frame(self._queue_win)
        btn_frame.pack(fill=tk.X, padx=6, pady=(0,6))
        ttk.Button(btn_frame, text='刷新', command=self._refresh_queue_view).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text='取消选中', command=self._on_queue_cancel).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text='重试选中', command=self._on_queue_retry).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text='重试所有失败', command=self._on_retry_all_failed).pack(side=tk.RIGHT, padx=4)

        # auto-refresh controls
        auto_frame = ttk.Frame(self._queue_win)
        auto_frame.pack(fill=tk.X, padx=6, pady=(0,6))
        self._auto_refresh_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(auto_frame, text='自动刷新', variable=self._auto_refresh_var, command=self._on_toggle_auto_refresh).pack(side=tk.LEFT)
        ttk.Label(auto_frame, text='频率:').pack(side=tk.LEFT, padx=(8,0))
        self._auto_freq_var = tk.StringVar(value='5')
        freq_combo = ttk.Combobox(auto_frame, textvariable=self._auto_freq_var, values=['5','10','30','60'], width=4, state='readonly')
        freq_combo.pack(side=tk.LEFT, padx=(2,4))

        # recent downloads summary area
        summary_frame = ttk.LabelFrame(self._queue_win, text='最近下载摘要', padding=6)
        summary_frame.pack(fill=tk.BOTH, padx=6, pady=(0,6))
        self._recent_text = tk.Text(summary_frame, height=6, wrap=tk.WORD)
        self._recent_text.pack(fill=tk.BOTH, expand=True)
        ttk.Button(summary_frame, text='刷新摘要', command=self._refresh_recent_downloads).pack(side=tk.RIGHT, pady=(4,0))

        self._refresh_queue_view()
        self._refresh_recent_downloads()

        # If auto-refresh enabled, schedule periodic refresh
        self._auto_refresh_job = None

    def _refresh_queue_view(self):
        try:
            tasks = download_queue.list_tasks(1000)
        except Exception as e:
            messagebox.showerror('队列错误', f'无法读取队列：{e}')
            return

        tree = getattr(self, '_queue_tree', None)
        if tree is None:
            return
        for r in tree.get_children():
            tree.delete(r)

        for t in tasks:
            tree.insert('', tk.END, values=(t['id'], t['status'], t.get('video_id') or '', t['video_url'], t['local_path'], t['attempts'], t['max_attempts'], t.get('last_error') or ''))

    def _refresh_recent_downloads(self):
        try:
            path = getattr(self, 'status_path', pathlib.Path(os.getcwd()) / '.heygen_gui_status.json')
            existing = {}
            if path.exists():
                try:
                    with open(path, 'r', encoding='utf-8') as f:
                        existing = json.load(f)
                except Exception:
                    existing = {}
            recs = existing.get('recent_downloads') or []
            txt = []
            for r in recs[-20:]:
                ts = r.get('timestamp')
                tstr = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(ts)) if ts else ''
                txt.append(f"{tstr} | {os.path.basename(r.get('local_path') or '')} | {r.get('size_bytes') or ''} bytes | {r.get('local_path')}")
            body = '\n'.join(txt)
            try:
                self._recent_text.config(state=tk.NORMAL)
                self._recent_text.delete(1.0, tk.END)
                self._recent_text.insert(tk.END, body)
                self._recent_text.config(state=tk.DISABLED)
            except Exception:
                pass
        except Exception:
            pass

    def _on_toggle_auto_refresh(self):
        # start or stop scheduled auto-refresh
        try:
            if getattr(self, '_auto_refresh_var', None) and self._auto_refresh_var.get():
                # schedule
                self._schedule_auto_refresh()
            else:
                # cancel
                if getattr(self, '_auto_refresh_job', None):
                    try:
                        self._queue_win.after_cancel(self._auto_refresh_job)
                    except Exception:
                        pass
                    self._auto_refresh_job = None
        except Exception:
            pass

    def _schedule_auto_refresh(self):
        # schedule next refresh based on _auto_freq_var
        try:
            sec = int(getattr(self, '_auto_freq_var', tk.StringVar(value='5')).get())
        except Exception:
            sec = 5
        # perform refresh now
        try:
            self._refresh_queue_view()
            self._refresh_recent_downloads()
        except Exception:
            pass
        # schedule next
        try:
            if getattr(self, '_queue_win', None) and getattr(self, '_auto_refresh_var', None) and self._auto_refresh_var.get():
                self._auto_refresh_job = self._queue_win.after(sec * 1000, self._schedule_auto_refresh)
        except Exception:
            pass

    def _get_selected_task_ids(self):
        tree = getattr(self, '_queue_tree', None)
        if not tree:
            return []
        sels = tree.selection()
        ids = []
        for s in sels:
            vals = tree.item(s, 'values')
            if vals:
                try:
                    ids.append(int(vals[0]))
                except Exception:
                    pass
        return ids

    def _on_queue_cancel(self):
        ids = self._get_selected_task_ids()
        if not ids:
            messagebox.showinfo('取消', '请先选择要取消的任务')
            return
        # fetch tasks once to map ids -> local_path
        try:
            tasks = download_queue.list_tasks(10000)
            task_map = {t['id']: t for t in tasks}
        except Exception:
            task_map = {}

        for tid in ids:
            try:
                # attempt to unreserve seq based on local_path if present
                t = task_map.get(tid)
                if t:
                    lp = t.get('local_path') or ''
                    # try parse basename pattern ai-<langcode>-<chapter>-vNNN.mp4
                    try:
                        import re
                        import os as _os
                        bn = _os.path.basename(lp or '')
                        m = re.match(r"^ai-([a-zA-Z0-9]+)-(\d+)-v(\d{3})\.mp4$", bn)
                        if m:
                            lang_code = m.group(1)
                            chapter_i = int(m.group(2))
                            seq_i = int(m.group(3))
                            reverse_map = {"cn": "zh", "en": "en", "jp": "ja", "ko": "ko"}
                            lang = reverse_map.get(lang_code, lang_code)
                            try:
                                self._unreserve_seq_for_task(lang, chapter_i, seq_i)
                            except Exception:
                                pass
                    except Exception:
                        pass

                download_queue.cancel_task(tid)
            except Exception as e:
                messagebox.showwarning('取消失败', f'任务 {tid} 取消失败: {e}')
        self._refresh_queue_view()

    def _on_queue_retry(self):
        ids = self._get_selected_task_ids()
        if not ids:
            messagebox.showinfo('重试', '请先选择要重试的任务')
            return
        for tid in ids:
            try:
                download_queue.retry_task(tid)
            except Exception as e:
                messagebox.showwarning('重试失败', f'任务 {tid} 重试失败: {e}')
        self._refresh_queue_view()

    def _on_retry_all_failed(self):
        try:
            tasks = download_queue.list_tasks(1000)
        except Exception as e:
            messagebox.showerror('队列错误', f'无法读取队列：{e}')
            return
        failed = [t['id'] for t in tasks if t['status'] == 'failed']
        if not failed:
            messagebox.showinfo('无任务', '没有失败的任务')
            return
        for tid in failed:
            try:
                download_queue.retry_task(tid)
            except Exception as e:
                print(f'retry {tid} failed: {e}')
        self._refresh_queue_view()

def main():
    root = tk.Tk()
    app = HeyGenGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()