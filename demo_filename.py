#!/usr/bin/env python3
"""
演示新的文件名格式
"""
import os

def demo_filename_format():
    """演示新的文件名格式"""
    print("🎬 HeyGen 视频生成器 - 文件名格式演示")
    print("=" * 50)
    print()

    print("📁 新的文件名格式：ai-{lang}-{chapter}-v{num}.mp4")
    print()

    print("🌐 语言代码映射：")
    lang_map = {
        "zh": "cn",
        "en": "en",
        "ja": "jp",
        "ko": "ko"
    }

    for internal, display in lang_map.items():
        print(f"  {internal} -> {display}")

    print()
    print("📋 示例文件名：")

    examples = [
        ("zh", 1, 1),
        ("en", 2, 5),
        ("ja", 3, 12),
        ("ko", 4, 25),
        ("zh", 5, 100),
    ]

    for lang, chapter, num in examples:
        lang_code = lang_map.get(lang, lang)
        filename = f"ai-{lang_code}-{chapter}-v{num:03d}.mp4"
        print(f"  {filename}")

    print()
    print("💡 特点：")
    print("  • 统一的前缀 'ai-'")
    print("  • 清晰的语言标识")
    print("  • 章节号便于组织")
    print("  • 三位数的素材序号")
    print("  • 便于批量管理和识别")

if __name__ == "__main__":
    demo_filename_format()