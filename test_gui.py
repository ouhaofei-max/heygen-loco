#!/usr/bin/env python3
"""
测试GUI窗口显示
"""
import tkinter as tk
from tkinter import ttk
import os
from dotenv import load_dotenv

load_dotenv('.env.heygen')

class TestGUI:
    def __init__(self, root):
        self.root = root
        self.root.title('HeyGen GUI测试')
        self.root.geometry('500x400')

        # 居中显示
        self.center_window()

        # 确保在最前面
        self.root.lift()
        self.root.focus_force()
        self.root.attributes('-topmost', True)
        self.root.after(1000, lambda: self.root.attributes('-topmost', False))

        # 添加内容
        ttk.Label(root, text='🎬 HeyGen 视频生成器', font=('Arial', 18, 'bold')).pack(pady=20)
        ttk.Label(root, text='GUI窗口显示测试成功！', font=('Arial', 14)).pack(pady=10)

        api_key = os.getenv('HEYGEN_API_KEY')
        if api_key:
            ttk.Label(root, text='✅ API密钥已加载', foreground='green').pack(pady=5)
        else:
            ttk.Label(root, text='❌ API密钥未找到', foreground='red').pack(pady=5)

        # 输入模式选择
        mode_frame = ttk.LabelFrame(root, text="输入模式", padding="10")
        mode_frame.pack(pady=10, padx=20, fill="x")

        self.input_mode_var = tk.StringVar(value="audio")
        ttk.Radiobutton(mode_frame, text="🎵 音频URL", variable=self.input_mode_var,
                       value="audio").pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(mode_frame, text="📝 文字内容", variable=self.input_mode_var,
                       value="text").pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(mode_frame, text="🔧 高级变量", variable=self.input_mode_var,
                       value="custom").pack(side=tk.LEFT, padx=10)

        # 按钮
        button_frame = ttk.Frame(root)
        button_frame.pack(pady=20)

        ttk.Button(button_frame, text='启动完整GUI', command=self.launch_full_gui).pack(side=tk.LEFT, padx=10)
        ttk.Button(button_frame, text='关闭', command=root.quit).pack(side=tk.LEFT, padx=10)

    def center_window(self):
        """将窗口居中显示"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')

    def launch_full_gui(self):
        """启动完整的GUI"""
        self.root.destroy()
        import subprocess
        subprocess.run(['python3', 'gui_heygen.py'])

if __name__ == "__main__":
    root = tk.Tk()
    app = TestGUI(root)
    root.mainloop()