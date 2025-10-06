#!/usr/bin/env python3
"""
测试MVP版本的API功能
"""

import requests
import json

def test_api():
    """测试API功能"""
    base_url = "http://127.0.0.1:5000"
    
    print("=== 测试MVP版本API ===")
    
    # 测试获取PDD数据
    print("\n1. 测试获取PDD数据...")
    try:
        response = requests.get(f"{base_url}/api/data/PDD")
        if response.status_code == 200:
            data = response.json()
            if data["success"]:
                print("✅ 数据获取成功")
                print(f"   年份数量: {len(data['data']['years'])}")
                print(f"   指标数量: {len(data['data']['all_indicators'])}")
                print(f"   默认指标: {data['data']['default_indicators']}")
            else:
                print(f"❌ 数据获取失败: {data['error']}")
        else:
            print(f"❌ HTTP错误: {response.status_code}")
    except Exception as e:
        print(f"❌ 请求失败: {e}")
    
    # 测试获取指标列表
    print("\n2. 测试获取指标列表...")
    try:
        response = requests.get(f"{base_url}/api/indicators")
        if response.status_code == 200:
            data = response.json()
            print("✅ 指标列表获取成功")
            print(f"   默认指标: {data['default_indicators']}")
        else:
            print(f"❌ HTTP错误: {response.status_code}")
    except Exception as e:
        print(f"❌ 请求失败: {e}")
    
    # 测试不存在的股票代码
    print("\n3. 测试不存在的股票代码...")
    try:
        response = requests.get(f"{base_url}/api/data/INVALID")
        if response.status_code == 404:
            data = response.json()
            print("✅ 错误处理正常")
            print(f"   错误信息: {data['error']}")
        else:
            print(f"❌ 期望404错误，但得到: {response.status_code}")
    except Exception as e:
        print(f"❌ 请求失败: {e}")

if __name__ == "__main__":
    test_api()