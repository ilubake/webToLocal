#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""手动端口切换测试"""
import socket
import sys
import os
import subprocess
import time
import tempfile

# 占用端口 18090
print("Step 1: Occupying port 18090...")
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
try:
    s.bind(('127.0.0.1', 18090))
    s.listen(1)
    print("  [OK] Port 18090 is now occupied")
except Exception as e:
    print(f"  [FAIL] Cannot occupy port 18090: {e}")
    sys.exit(1)

# 创建配置文件
print("\nStep 2: Creating test config...")
test_dir = os.path.join(tempfile.gettempdir(), 'port-test-manual')
os.makedirs(test_dir, exist_ok=True)

config_content = f"""[server]
port = 18090
host = 127.0.0.1

[security]
white_list_dirs = {test_dir}
rate_limit = 600
enable_backup = false

[security.cors]
allowed_methods = GET, POST, OPTIONS
allowed_headers = Content-Type, X-Requested-With
max_age = 86400

[log]
enable_console_log = true
enable_file_log = false
"""

config_path = os.path.join(test_dir, 'test_config.ini')
with open(config_path, 'w', encoding='utf-8') as f:
    f.write(config_content)
print(f"  [OK] Config created: {config_path}")

# 启动服务
print("\nStep 3: Starting service (port 18090 is occupied)...")
script_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
script_path = os.path.join(script_dir, 'web_agent_file_bridge.py')

# 不隐藏输出
process = subprocess.Popen(
    [sys.executable, script_path, '--config', config_path],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True
)

# 等待服务启动
print("  Waiting for service to start...")
time.sleep(3)

# 读取输出
output = ""
try:
    # 非阻塞读取
    import select
    if hasattr(select, 'select'):
        while select.select([process.stdout], [], [], 0.1)[0]:
            line = process.stdout.readline()
            if not line:
                break
            output += line
    else:
        # 非Unix系统
        import msvcrt
        while msvcrt.kbhit() or process.poll() is None:
            if select.select([process.stdout], [], [], 0.1)[0]:
                line = process.stdout.readline()
                if not line:
                    break
                output += line
            break
except:
    pass

print("\nStep 4: Checking service output...")
print("="*60)
print(output)
print("="*60)

# 停止服务
print("\nStep 5: Stopping service...")
process.terminate()
try:
    process.wait(timeout=3)
except:
    process.kill()

# 释放端口
s.close()

print("\nDone!")
