#!/usr/bin/env python3
"""Simple port switch test"""
import socket
import sys
import os
import subprocess
import time
import tempfile

# Occupy port 18090
print("Occupying port 18090...")
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(('127.0.0.1', 18090))
s.listen(1)
print("Port 18090 is now occupied")

# Create config
test_dir = os.path.join(tempfile.gettempdir(), 'port-test')
os.makedirs(test_dir, exist_ok=True)

config = f"""[server]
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

config_path = os.path.join(test_dir, 'config.ini')
with open(config_path, 'w') as f:
    f.write(config)

# Start service in new window (to see output)
script_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
script_path = os.path.join(script_dir, 'web_agent_file_bridge.py')

print(f"\nStarting service with config: {config_path}")
print("Service should auto-switch to an available port...\n")

# Start with output visible
import platform
if platform.system() == 'Windows':
    # On Windows, start in new window
    subprocess.Popen(['start', 'cmd', '/k', sys.executable, script_path, '--config', config_path],
                   shell=True)
    print("Service started in new window. Please check the output.")
    print("Press Enter to continue...")
    input()
else:
    # On Unix, start normally
    process = subprocess.Popen([sys.executable, script_path, '--config', config_path])
    time.sleep(3)
    process.terminate()

s.close()
print("Test completed!")
