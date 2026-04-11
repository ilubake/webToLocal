#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速开始测试 - 验证服务是否正常工作
在执行端到端测试之前，先运行此脚本确认服务可用
"""

import requests
import json
import sys
import time


def test_service(base_url="http://127.0.0.1:8080"):
    """测试服务是否正常工作"""

    headers = {'X-Requested-With': 'XMLHttpRequest'}

    print("="*60)
    print("Quick Start Test - Service Verification")
    print("="*60)
    print(f"Service URL: {base_url}")
    print("="*60)

    # 测试 1: 健康检查
    print("\n[1/5] Health check...")
    try:
        response = requests.get(f"{base_url}/health", headers=headers, timeout=5)
        if response.status_code == 200:
            print("  [PASS] Service is healthy")
            print(f"  Response: {response.json()}")
        else:
            print(f"  [FAIL] Status code: {response.status_code}")
            return False
    except Exception as e:
        print(f"  [FAIL] {e}")
        print("\n  Please ensure:")
        print("  1. The service is running: python web_agent_file_bridge.py")
        print("  2. The port is correct (default: 8080)")
        return False

    # 测试 2: 写入文件
    print("\n[2/5] Write file...")
    test_content = "Hello from Web Agent Local File Bridge!"
    write_data = {
        'path': 'test_quick.txt',
        'content': test_content,
        'encoding': 'utf-8'
    }
    try:
        response = requests.post(
            f"{base_url}/write",
            json=write_data,
            headers=headers,
            timeout=5
        )
        if response.status_code == 200:
            print("  [PASS] File written successfully")
            result = response.json()
            print(f"  Backup: {result['data'].get('backup_path', 'N/A')}")
        else:
            print(f"  [FAIL] Status code: {response.status_code}")
            print(f"  Response: {response.json()}")
            return False
    except Exception as e:
        print(f"  [FAIL] {e}")
        return False

    # 测试 3: 读取文件
    print("\n[3/5] Read file...")
    try:
        response = requests.get(
            f"{base_url}/read",
            params={'path': 'test_quick.txt'},
            headers=headers,
            timeout=5
        )
        if response.status_code == 200:
            result = response.json()
            content = result['data']['content']
            if content == test_content:
                print("  [PASS] File content matches")
            else:
                print(f"  [FAIL] Content mismatch")
                print(f"  Expected: {test_content}")
                print(f"  Got: {content}")
                return False
            print(f"  Encoding: {result['data']['encoding']}")
        else:
            print(f"  [FAIL] Status code: {response.status_code}")
            return False
    except Exception as e:
        print(f"  [FAIL] {e}")
        return False

    # 测试 4: 创建目录
    print("\n[4/5] Create directory...")
    mkdir_data = {'path': 'test_quick_dir/subdir'}
    try:
        response = requests.post(
            f"{base_url}/mkdir",
            json=mkdir_data,
            headers=headers,
            timeout=5
        )
        if response.status_code == 200:
            result = response.json()
            if result['data']['created']:
                print("  [PASS] Directory created successfully")
            else:
                print("  [INFO] Directory already exists")
        else:
            print(f"  [FAIL] Status code: {response.status_code}")
            return False
    except Exception as e:
        print(f"  [FAIL] {e}")
        return False

    # 测试 5: 安全测试（路径穿越）
    print("\n[5/5] Security test (path traversal)...")
    try:
        response = requests.get(
            f"{base_url}/read",
            params={'path': '../etc/passwd'},
            headers=headers,
            timeout=5
        )
        if response.status_code == 403:
            print("  [PASS] Path traversal blocked")
        else:
            print(f"  [FAIL] Path traversal not blocked! Status: {response.status_code}")
            return False
    except Exception as e:
        print(f"  [INFO] {e}")

    print("\n" + "="*60)
    print("Test Summary")
    print("="*60)
    print("All tests passed!")
    print("\nService is ready for end-to-end testing.")
    print("\nNext steps:")
    print("1. Open a web browser")
    print("2. Navigate to your AI Agent (DeepSeek, ChatGPT, etc.)")
    print("3. Provide the Agent with the service URL and API instructions")
    print("4. See tests/END_TO_END_TEST.md for detailed test scenarios")
    print("="*60)

    return True


def get_service_url():
    """获取服务URL"""
    print("\nPlease enter your service URL:")
    print("Default: http://127.0.0.1:8080")

    url = input("Service URL [Enter for default]: ").strip()

    if not url:
        url = "http://127.0.0.1:8080"

    # 添加协议前缀
    if not url.startswith('http://') and not url.startswith('https://'):
        url = 'http://' + url

    return url


def main():
    """主函数"""
    print("\n" + "="*60)
    print("Quick Start Test")
    print("="*60)
    print("\nThis tool will verify that your Web Agent Local File Bridge")
    print("service is running correctly before you perform end-to-end")
    print("testing with AI Agents.")

    url = get_service_url()
    success = test_service(url)

    if success:
        print("\n[SUCCESS] Service verification complete!")
        print("\nYou can now proceed with end-to-end testing.")
        print("See tests/END_TO_END_TEST.md for instructions.")
        return 0
    else:
        print("\n[FAIL] Service verification failed.")
        print("\nPlease check:")
        print("1. Is the service running? (python web_agent_file_bridge.py)")
        print("2. Is the URL correct?")
        print("3. Is the port accessible?")
        print("\nRefer to TROUBLESHOOTING.md for help.")
        return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
