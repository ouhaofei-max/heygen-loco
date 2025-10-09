#!/usr/bin/env python3
"""
HeyGen视频生成使用示例
"""
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv('.env.heygen')

def generate_sample_video():
    """生成示例视频的命令"""
    api_key = os.getenv('HEYGEN_API_KEY')
    if not api_key:
        print("❌ 未找到API密钥，请先运行 test_api.py 检查配置")
        return

    # 示例音频URL（你需要替换为实际的音频URL）
    sample_audio_url = "https://example.com/sample-audio.mp3"

    print("🎬 HeyGen视频生成示例")
    print("=" * 50)
    print(f"API密钥: {'*' * 20}...{api_key[-4:]}")  # 只显示最后4位
    print(f"音频URL: {sample_audio_url}")
    print()

    print("📋 生成命令示例：")
    print(f"python local_heygen.py --audio-url \"{sample_audio_url}\" --lang zh --chapter 1 --title \"示例视频\"")
    print()

    print("💡 使用说明：")
    print("1. 准备一个公开可访问的音频文件URL")
    print("2. 替换上面的 --audio-url 参数")
    print("3. 运行命令开始生成视频")
    print("4. 等待几分钟，视频会自动下载到本地")

if __name__ == "__main__":
    generate_sample_video()