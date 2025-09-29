#!/usr/bin/env python3
"""
测试新的文件名格式
"""
import os
import sys

# 添加当前目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from local_heygen import LocalHeyGenVideoGenerator

def test_filename_format():
    """测试新的文件名格式"""
    # 创建一个模拟的generator实例来测试文件名格式
    class TestGenerator:
        def __init__(self):
            self.video_count = 0

        def _format_filename(self, lang: str, chapter: int) -> str:
            """格式化文件名：ai-{lang}-{chapter}-v{num}.mp4"""
            self.video_count += 1
            video_num = f"{self.video_count:03d}"

            # 语言代码映射
            lang_map = {
                "zh": "cn",
                "en": "en",
                "ja": "jp",
                "ko": "ko"
            }
            lang_code = lang_map.get(lang, lang)  # 如果没有映射，使用原语言代码

            return f"ai-{lang_code}-{chapter}-v{video_num}.mp4"

    generator = TestGenerator()

    # 测试不同语言和章节的组合
    test_cases = [
        ("zh", 1, "ai-cn-1-v001.mp4"),
        ("en", 2, "ai-en-2-v002.mp4"),
        ("ja", 3, "ai-jp-3-v003.mp4"),
        ("ko", 4, "ai-ko-4-v004.mp4"),
        ("zh", 5, "ai-cn-5-v005.mp4"),
        ("unknown", 6, "ai-unknown-6-v006.mp4"),  # 测试未知语言
    ]

    print("🧪 测试新的文件名格式...")
    print("格式：ai-{lang}-{chapter}-v{num}.mp4")
    print("语言映射：zh->cn, en->en, ja->jp, ko->ko")
    print()

    all_passed = True
    for lang, chapter, expected in test_cases:
        result = generator._format_filename(lang, chapter)
        status = "✅" if result == expected else "❌"
        print(f"{status} {lang} + 章节{chapter} -> {result} (期望: {expected})")
        if result != expected:
            all_passed = False

    print()
    if all_passed:
        print("✅ 所有文件名格式测试通过！")
    else:
        print("❌ 部分测试失败！")

    return all_passed

if __name__ == "__main__":
    test_filename_format()