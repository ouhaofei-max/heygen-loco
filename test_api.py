#!/usr/bin/env python3
"""
简单的HeyGen API连接测试脚本
"""
import requests
from dotenv import load_dotenv
import os

# 加载环境变量
load_dotenv('.env.heygen')

def test_api_connection():
    api_key = os.getenv('HEYGEN_API_KEY')
    if not api_key:
        print("❌ 未找到API密钥")
        return False

def test_api_connection():
    api_key = os.getenv('HEYGEN_API_KEY')
    if not api_key:
        print("❌ 未找到API密钥")
        return False

    try:
        # 测试API连接 - 尝试获取模板列表（这通常需要有效的API密钥）
        url = "https://api.heygen.com/v2/templates"
        headers = {"X-Api-Key": api_key}

        print("🔍 正在测试HeyGen API连接...")
        resp = requests.get(url, headers=headers, timeout=10)

        if resp.status_code == 200:
            print("✅ API连接成功！")
            data = resp.json()
            templates = data.get('data', [])
            print(f"可用模板数量: {len(templates)}")
            return True
        elif resp.status_code == 401:
            print("❌ API密钥无效或已过期")
            return False
        else:
            print(f"❌ API请求失败 (状态码: {resp.status_code})")
            print(f"响应: {resp.text}")
            return False

    except requests.exceptions.RequestException as e:
        print(f"❌ 网络连接错误: {e}")
        return False
    except Exception as e:
        print(f"❌ 未知错误: {e}")
        return False

if __name__ == "__main__":
    success = test_api_connection()
    if success:
        print("\n🎉 你的HeyGen API配置正确！现在可以使用local_heygen.py生成视频了。")
    else:
        print("\n⚠️  请检查API密钥是否正确。")