#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V2-5: 端口占用自动切换测试
验证端口8080被占用时自动切换到备用端口
"""

import sys
import os
import socket
import subprocess
import time
import tempfile
import requests

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def is_port_in_use(port, host='127.0.0.1'):
    """检查端口是否被占用"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((host, port))
            return False
        except OSError:
            return True


def occupy_port(port):
    """占用指定端口（创建一个监听socket）"""
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind(('127.0.0.1', port))
    server_socket.listen(1)
    server_socket.settimeout(1)
    return server_socket


def create_test_config(test_dir, preferred_port=18090):
    """创建测试配置文件"""
    config_content = f"""[server]
port = {preferred_port}
host = 127.0.0.1

[security]
white_list_dirs = {test_dir}
rate_limit = 600
enable_backup = true
backup_keep_count = 3

[security.cors]
allowed_methods = GET, POST, OPTIONS
allowed_headers = Content-Type, X-Requested-With
max_age = 86400

[log]
enable_console_log = false
enable_file_log = false
"""
    config_path = os.path.join(test_dir, 'port_test_config.ini')
    with open(config_path, 'w', encoding='utf-8') as f:
        f.write(config_content)
    return config_path


def find_service_port(start_port, end_port):
    """查找服务实际使用的端口"""
    for port in range(start_port, end_port + 1):
        try:
            response = requests.get(
                f"http://127.0.0.1:{port}/health",
                headers={'X-Requested-With': 'XMLHttpRequest'},
                timeout=1
            )
            if response.status_code == 200:
                return port
        except:
            continue
    return None


def main():
    print("="*60)
    print("V2-5: Port Auto-Switch Test")
    print("="*60)

    # 创建测试目录
    test_dir = os.path.join(tempfile.gettempdir(), 'port-switch-test')
    os.makedirs(test_dir, exist_ok=True)

    # 使用测试专用端口范围
    test_base_port = 18090
    preferred_port = test_base_port

    print(f"\n[1/5] Checking port {preferred_port}...")
    if is_port_in_use(preferred_port):
        print(f"  [WARN] Port {preferred_port} is in use, finding alternative...")
        for p in range(test_base_port, test_base_port + 10):
            if not is_port_in_use(p):
                preferred_port = p
                print(f"  [INFO] Using port {preferred_port} instead")
                break
    else:
        print(f"  [OK] Port {preferred_port} is available")

    print(f"\n[2/5] Creating test config with port {preferred_port}...")
    config_path = create_test_config(test_dir, preferred_port)

    print(f"\n[3/5] First test - Normal startup (port {preferred_port} available)...")
    script_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        'web_agent_file_bridge.py'
    )

    # 正常启动服务
    process1 = subprocess.Popen(
        [sys.executable, script_path, '--config', config_path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    time.sleep(2)

    # 检查服务是否在预期端口启动
    actual_port1 = find_service_port(preferred_port, preferred_port + 5)

    if actual_port1:
        print(f"  [OK] Service started on port {actual_port1}")
        if actual_port1 == preferred_port:
            print(f"  [PASS] Service used preferred port {preferred_port}")
        else:
            print(f"  [WARN] Service switched to port {actual_port1} (expected {preferred_port})")
    else:
        print(f"  [FAIL] Cannot find service on any port")

    # 停止第一个服务
    process1.terminate()
    process1.wait(timeout=3)

    print(f"\n[4/5] Second test - Auto-switch (port {preferred_port} will be occupied)...")

    # 占用首选端口
    try:
        socket_server = occupy_port(preferred_port)
        print(f"  [OK] Port {preferred_port} is now occupied")
    except Exception as e:
        print(f"  [FAIL] Cannot occupy port {preferred_port}: {e}")
        return False

    # 启动服务（应该自动切换）
    process2 = subprocess.Popen(
        [sys.executable, script_path, '--config', config_path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    time.sleep(2)

    # 检查服务是否切换到其他端口
    actual_port2 = find_service_port(preferred_port, preferred_port + 10)

    # 释放占用的端口
    socket_server.close()

    # 停止服务
    process2.terminate()
    process2.wait(timeout=3)

    print(f"\n[5/5] Analyzing results...")

    print(f"\n" + "="*60)
    print("Test Result")
    print("="*60)

    success = False

    if actual_port1 and actual_port2:
        if actual_port2 != preferred_port and actual_port2 > preferred_port:
            print(f"  [PASS] Port auto-switch worked!")
            print(f"    - First run: used port {actual_port1}")
            print(f"    - Second run (port {preferred_port} occupied): switched to port {actual_port2}")
            success = True
        elif actual_port2 == preferred_port:
            print(f"  [FAIL] Service still used port {preferred_port} (should have switched)")
            print(f"    This suggests port switching might not be working")
        else:
            print(f"  [FAIL] Unexpected port usage")
            print(f"    - First run: {actual_port1}")
            print(f"    - Second run: {actual_port2}")
    elif actual_port2 and actual_port2 != preferred_port:
        # 第一次启动失败但第二次成功（已切换）
        print(f"  [PASS] Port auto-switch worked!")
        print(f"    - Second run (port {preferred_port} occupied): switched to port {actual_port2}")
        success = True
    else:
        print(f"  [FAIL] Cannot determine port switching behavior")
        print(f"    - First run port: {actual_port1}")
        print(f"    - Second run port: {actual_port2}")

    # 额外验证：检查主程序中的端口切换逻辑
    print(f"\n[INFO] Verifying port switching logic in code...")
    script_path_full = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        'web_agent_file_bridge.py'
    )
    with open(script_path_full, 'r', encoding='utf-8') as f:
        code = f.read()
        if 'find_available_port' in code and 'is_port_available' in code:
            print(f"  [OK] Port switching logic found in code")
        else:
            print(f"  [WARN] Port switching logic might be missing")

    # 清理
    try:
        import shutil
        if os.path.exists(test_dir):
            shutil.rmtree(test_dir)
    except:
        pass

    print("="*60)
    return success


if __name__ == '__main__':
    try:
        success = main()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n[ERROR] Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
