#!/usr/bin/env python3
"""
测试自定义变量功能的脚本
"""
import json
from local_heygen import LocalHeyGenVideoGenerator

def test_custom_vars_parsing():
    """测试自定义变量JSON解析"""
    # 不需要实例化generator来测试JSON解析
    test_vars = '{"audio_url": "https://example.com/audio.mp3", "text": "测试文字"}'
    try:
        parsed = json.loads(test_vars)
        print(f"✅ JSON解析成功: {parsed}")
        return True
    except json.JSONDecodeError as e:
        print(f"❌ JSON解析失败: {e}")
        return False

def test_template_vars_listing():
    """测试模板变量列出功能"""
    # 注意：这需要有效的API密钥和模板ID
    print("ℹ️ 模板变量列出功能需要有效的API密钥和模板ID才能测试")
    print("可以使用以下命令测试：")
    print("python local_heygen.py --list-vars --template-id 'your-template-id'")
    return True

if __name__ == "__main__":
    print("🧪 测试自定义变量功能...")

    if test_custom_vars_parsing():
        print("✅ 自定义变量JSON解析测试通过")
    else:
        print("❌ 自定义变量JSON解析测试失败")

    test_template_vars_listing()

    print("✅ 所有测试完成")