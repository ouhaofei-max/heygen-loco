#!/usr/bin/env python3
"""
测试批量处理功能
"""
import json
from local_heygen import LocalHeyGenVideoGenerator

def test_batch_parsing():
    """测试批量任务JSON解析"""
    try:
        with open('batch_example.json', 'r', encoding='utf-8') as f:
            tasks = json.load(f)

        print(f"✅ 批量任务文件解析成功: {len(tasks)} 个任务")
        for i, task in enumerate(tasks, 1):
            print(f"  任务 {i}: {task.get('title', f'任务{i}')}")
        return True
    except Exception as e:
        print(f"❌ 批量任务文件解析失败: {e}")
        return False

def test_batch_structure():
    """测试批量处理类的结构"""
    try:
        # 这里不实例化generator，因为需要API密钥
        # 但可以检查方法是否存在
        import inspect
        from local_heygen import LocalHeyGenVideoGenerator

        # 检查generate_videos_batch方法是否存在
        if hasattr(LocalHeyGenVideoGenerator, 'generate_videos_batch'):
            method = getattr(LocalHeyGenVideoGenerator, 'generate_videos_batch')
            sig = inspect.signature(method)
            print(f"✅ generate_videos_batch 方法存在，参数: {list(sig.parameters.keys())}")
            return True
        else:
            print("❌ generate_videos_batch 方法不存在")
            return False
    except Exception as e:
        print(f"❌ 批量处理结构测试失败: {e}")
        return False

if __name__ == "__main__":
    print("🧪 测试批量处理功能...")

    if test_batch_parsing():
        print("✅ 批量任务JSON解析测试通过")
    else:
        print("❌ 批量任务JSON解析测试失败")

    if test_batch_structure():
        print("✅ 批量处理结构测试通过")
    else:
        print("❌ 批量处理结构测试失败")

    print("✅ 所有批量处理测试完成")