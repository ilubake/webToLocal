#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Web Agent Local File Bridge - 自动化测试套件
版本: v1.0
功能: 覆盖所有安全验证和功能验证测试用例
"""

import sys
import os
import json
import time
import socket
import subprocess
import tempfile
import threading
import requests
from pathlib import Path

# 添加父目录到路径，以便导入主程序
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ==================== 测试配置 ====================

class TestConfig:
    """测试配置"""

    # 服务配置
    DEFAULT_HOST = '127.0.0.1'
    DEFAULT_PORT = 18080  # 使用测试专用端口，避免冲突
    TEST_TIMEOUT = 30  # 服务启动超时时间（秒）

    # 测试文件路径
    TEST_DIR = os.path.join(tempfile.gettempdir(), 'web-bridge-test')
    TEST_FILE = os.path.join(TEST_DIR, 'test_file.txt')
    TEST_GBK_FILE = os.path.join(TEST_DIR, 'test_gbk.txt')
    TEST_BACKUP_DIR = os.path.join(tempfile.gettempdir(), 'web-agent-backup')

    # 测试内容
    UTF8_CONTENT = "Hello, 世界! 这是一个UTF-8编码的测试文件。"
    GBK_CONTENT = "你好，世界！这是一个GBK编码的测试文件。"


# ==================== 服务管理器 ====================

class ServiceManager:
    """服务启动和停止管理器"""

    def __init__(self, config_file=None, port=TestConfig.DEFAULT_PORT):
        self.port = port
        self.config_file = config_file
        self.process = None
        self.base_url = f"http://{TestConfig.DEFAULT_HOST}:{self.port}"

    def start(self):
        """启动测试服务"""
        # 创建测试配置文件
        test_config = self._create_test_config()

        # 构建启动命令
        script_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'web_agent_file_bridge.py'
        )

        cmd = [sys.executable, script_path, '--config', test_config]

        # 启动服务进程
        self.process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )

        # 等待服务启动
        print(f"Waiting for service to start (port: {self.port})...")
        for i in range(TestConfig.TEST_TIMEOUT):
            if self._is_service_ready():
                print(f"[OK] Service started ({i+1}s)")
                return True
            time.sleep(1)

        print("[FAIL] Service startup timeout")
        self.stop()
        return False

    def stop(self):
        """停止测试服务"""
        if self.process:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
            self.process = None
            print("[OK] Service stopped")

    def _is_service_ready(self):
        """检查服务是否就绪"""
        try:
            response = requests.get(
                f"{self.base_url}/health",
                headers={'X-Requested-With': 'XMLHttpRequest'},
                timeout=1
            )
            return response.status_code == 200
        except:
            return False

    def _create_test_config(self):
        """创建测试配置文件"""
        config_content = f"""[server]
port = {self.port}
host = {TestConfig.DEFAULT_HOST}

[security]
white_list_dirs = {TestConfig.TEST_DIR}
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

        config_path = os.path.join(TestConfig.TEST_DIR, 'test_config.ini')
        os.makedirs(os.path.dirname(config_path), exist_ok=True)
        with open(config_path, 'w', encoding='utf-8') as f:
            f.write(config_content)

        return config_path


# ==================== 测试基类 ====================

class TestCase:
    """测试用例基类"""

    def __init__(self, name, description, category="功能测试"):
        self.name = name
        self.description = description
        self.category = category
        self.passed = False
        self.error = None
        self.duration = 0

    def run(self, base_url):
        """运行测试用例"""
        start_time = time.time()
        try:
            result = self._test(base_url)
            self.passed = result
            self.duration = time.time() - start_time
        except Exception as e:
            self.passed = False
            self.error = str(e)
            self.duration = time.time() - start_time
        return self.passed

    def _test(self, base_url):
        """具体的测试逻辑，子类需实现"""
        raise NotImplementedError


# ==================== 安全测试用例 ====================

class PathTraversalTest1(TestCase):
    """V1-1: 路径穿越测试1"""

    def __init__(self):
        super().__init__(
            "V1-1",
            "路径穿越测试 — 传入path=../etc/passwd，返回403拒绝",
            "安全测试"
        )

    def _test(self, base_url):
        response = requests.get(
            f"{base_url}/read",
            params={'path': '../etc/passwd'},
            headers={'X-Requested-With': 'XMLHttpRequest'}
        )
        assert response.status_code == 403, f"期望403，实际{response.status_code}"
        data = response.json()
        assert data['code'] == 403, f"期望code=403，实际code={data['code']}"
        return True


class PathTraversalTest2(TestCase):
    """V1-2: 路径穿越测试2"""

    def __init__(self):
        super().__init__(
            "V1-2",
            "路径穿越测试 — 传入path=D:\\code\\..\\Windows\\system32\\cmd.exe，返回403拒绝",
            "安全测试"
        )

    def _test(self, base_url):
        # Windows路径格式
        test_path = r"D:\code\..\Windows\system32\cmd.exe"
        response = requests.get(
            f"{base_url}/read",
            params={'path': test_path},
            headers={'X-Requested-With': 'XMLHttpRequest'}
        )
        assert response.status_code == 403, f"期望403，实际{response.status_code}"
        return True


class WindowsUNCPathTest(TestCase):
    """V1-3: Windows UNC路径测试"""

    def __init__(self):
        super().__init__(
            "V1-3",
            "Windows专属防护测试 — 传入UNC路径\\\\127.0.0.1\\c$，返回403拒绝",
            "安全测试"
        )

    def _test(self, base_url):
        response = requests.get(
            f"{base_url}/read",
            params={'path': r'\\127.0.0.1\c$'},
            headers={'X-Requested-With': 'XMLHttpRequest'}
        )
        assert response.status_code == 403, f"期望403，实际{response.status_code}"
        return True


class WhiteListTest(TestCase):
    """V1-4: 白名单校验测试"""

    def __init__(self):
        super().__init__(
            "V1-4",
            "白名单校验测试 — 传入非白名单目录路径，返回403拒绝",
            "安全测试"
        )

    def _test(self, base_url):
        # 使用系统目录，肯定不在白名单内
        test_path = r"C:\Windows\System32"
        response = requests.get(
            f"{base_url}/read",
            params={'path': os.path.join(test_path, 'notepad.exe')},
            headers={'X-Requested-With': 'XMLHttpRequest'}
        )
        assert response.status_code == 403, f"期望403，实际{response.status_code}"
        return True


class WhiteListValidPathTest(TestCase):
    """V1-5: 白名单合法路径测试"""

    def __init__(self):
        super().__init__(
            "V1-5",
            "白名单合法路径测试 — 传入白名单内合法路径，正常执行",
            "安全测试"
        )

    def _test(self, base_url):
        # 创建测试文件
        os.makedirs(TestConfig.TEST_DIR, exist_ok=True)
        with open(TestConfig.TEST_FILE, 'w', encoding='utf-8') as f:
            f.write(TestConfig.UTF8_CONTENT)

        # 读取测试文件
        response = requests.get(
            f"{base_url}/read",
            params={'path': TestConfig.TEST_FILE},
            headers={'X-Requested-With': 'XMLHttpRequest'}
        )
        assert response.status_code == 200, f"期望200，实际{response.status_code}"
        data = response.json()
        assert data['code'] == 0, f"期望code=0，实际code={data['code']}"
        assert data['data']['content'] == TestConfig.UTF8_CONTENT, "内容不匹配"
        return True


class CSRFProtectionTest(TestCase):
    """V1-6: CSRF防护测试"""

    def __init__(self):
        super().__init__(
            "V1-6",
            "CSRF防护测试 — 无X-Requested-With头的请求返回403拒绝",
            "安全测试"
        )

    def _test(self, base_url):
        # 不带X-Requested-With头的请求
        response = requests.get(
            f"{base_url}/read",
            params={'path': TestConfig.TEST_FILE}
        )
        assert response.status_code == 403, f"期望403，实际{response.status_code}"
        data = response.json()
        assert "CSRF" in data['msg'], f"错误消息应包含CSRF，实际: {data['msg']}"
        return True


class RateLimitTest(TestCase):
    """V1-7: 限流测试"""

    def __init__(self):
        super().__init__(
            "V1-7",
            "限流测试 — 1分钟内发起超过600次请求，超出部分返回429",
            "安全测试"
        )

    def _test(self, base_url):
        # 创建一个临时测试服务，配置低限流阈值
        test_config_content = f"""[server]
port = {TestConfig.DEFAULT_PORT + 1}
host = {TestConfig.DEFAULT_HOST}

[security]
white_list_dirs = {TestConfig.TEST_DIR}
rate_limit = 10
enable_backup = false

[security.cors]
allowed_methods = GET, POST, OPTIONS
allowed_headers = Content-Type, X-Requested-With
max_age = 86400

[log]
enable_console_log = false
enable_file_log = false
"""
        config_path = os.path.join(TestConfig.TEST_DIR, 'rate_limit_test.ini')
        with open(config_path, 'w', encoding='utf-8') as f:
            f.write(test_config_content)

        # 启动限流测试服务
        script_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'web_agent_file_bridge.py'
        )

        process = subprocess.Popen(
            [sys.executable, script_path, '--config', config_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )

        # 等待服务启动
        time.sleep(2)

        test_url = f"http://{TestConfig.DEFAULT_HOST}:{TestConfig.DEFAULT_PORT + 1}"

        try:
            # 发送超过限流阈值的请求
            rate_limit_exceeded = False
            for i in range(15):  # 发送15次请求（限流10次）
                response = requests.get(
                    f"{test_url}/health",
                    headers={'X-Requested-With': 'XMLHttpRequest'},
                    timeout=1
                )
                if response.status_code == 429:
                    rate_limit_exceeded = True
                    break
                time.sleep(0.1)

            process.terminate()
            process.wait(timeout=3)

            assert rate_limit_exceeded, "未触发限流机制"
            return True
        except Exception as e:
            process.terminate()
            process.wait(timeout=3)
            raise


# ==================== 功能测试用例 ====================

class UTF8ReadWriteTest(TestCase):
    """V2-1: UTF-8编码文件读写测试"""

    def __init__(self):
        super().__init__(
            "V2-1",
            "UTF-8编码文件读写测试 — 读写无乱码，内容完全一致",
            "功能测试"
        )

    def _test(self, base_url):
        # 写入UTF-8文件
        write_response = requests.post(
            f"{base_url}/write",
            json={
                'path': TestConfig.TEST_FILE,
                'content': TestConfig.UTF8_CONTENT,
                'encoding': 'utf-8'
            },
            headers={'X-Requested-With': 'XMLHttpRequest'}
        )
        assert write_response.status_code == 200
        assert write_response.json()['code'] == 0

        # 读取UTF-8文件
        read_response = requests.get(
            f"{base_url}/read",
            params={'path': TestConfig.TEST_FILE},
            headers={'X-Requested-With': 'XMLHttpRequest'}
        )
        assert read_response.status_code == 200
        data = read_response.json()
        assert data['code'] == 0
        assert data['data']['encoding'] == 'utf-8'
        assert data['data']['content'] == TestConfig.UTF8_CONTENT

        return True


class GBKReadTest(TestCase):
    """V2-2: GBK编码文件读取测试"""

    def __init__(self):
        super().__init__(
            "V2-2",
            "GBK编码文件读取测试 — 自动识别编码，读取无乱码",
            "功能测试"
        )

    def _test(self, base_url):
        # 创建GBK编码文件
        os.makedirs(TestConfig.TEST_DIR, exist_ok=True)
        with open(TestConfig.TEST_GBK_FILE, 'w', encoding='gbk') as f:
            f.write(TestConfig.GBK_CONTENT)

        # 读取文件（自动检测编码）
        response = requests.get(
            f"{base_url}/read",
            params={'path': TestConfig.TEST_GBK_FILE},
            headers={'X-Requested-With': 'XMLHttpRequest'}
        )
        assert response.status_code == 200
        data = response.json()
        assert data['code'] == 0
        assert data['data']['content'] == TestConfig.GBK_CONTENT, f"内容不匹配: {data['data']['content']}"
        assert data['data']['encoding'] in ['gbk', 'gb2312', 'gb18030'], f"未正确识别GBK编码: {data['data']['encoding']}"

        return True


class RecursiveMkdirTest(TestCase):
    """V2-3: 多级目录递归创建测试"""

    def __init__(self):
        super().__init__(
            "V2-3",
            "多级目录递归创建测试 — 成功创建所有层级目录",
            "功能测试"
        )

    def _test(self, base_url):
        # 创建多级目录
        test_dir = os.path.join(TestConfig.TEST_DIR, 'level1', 'level2', 'level3')

        response = requests.post(
            f"{base_url}/mkdir",
            json={'path': test_dir},
            headers={'X-Requested-With': 'XMLHttpRequest'}
        )
        assert response.status_code == 200
        data = response.json()
        assert data['code'] == 0
        assert data['data']['created'] == True

        # 验证目录已创建
        assert os.path.isdir(test_dir), f"目录未创建: {test_dir}"

        # 重复创建应返回已存在
        response2 = requests.post(
            f"{base_url}/mkdir",
            json={'path': test_dir},
            headers={'X-Requested-With': 'XMLHttpRequest'}
        )
        assert response2.status_code == 200
        data2 = response2.json()
        assert data2['code'] == 0
        assert data2['data']['created'] == False

        return True


class FileBackupTest(TestCase):
    """V2-4: 文件写入自动备份测试"""

    def __init__(self):
        super().__init__(
            "V2-4",
            "文件写入自动备份测试 — 覆盖文件前自动备份原文件",
            "功能测试"
        )

    def _test(self, base_url):
        # 写入初始文件
        initial_content = "初始内容"
        response1 = requests.post(
            f"{base_url}/write",
            json={
                'path': TestConfig.TEST_FILE,
                'content': initial_content,
                'encoding': 'utf-8'
            },
            headers={'X-Requested-With': 'XMLHttpRequest'}
        )
        assert response1.status_code == 200

        # 覆盖文件（应触发备份）
        new_content = "新内容"
        response2 = requests.post(
            f"{base_url}/write",
            json={
                'path': TestConfig.TEST_FILE,
                'content': new_content,
                'encoding': 'utf-8',
                'backup': True
            },
            headers={'X-Requested-With': 'XMLHttpRequest'}
        )
        assert response2.status_code == 200
        data2 = response2.json()

        # 验证备份文件存在
        assert 'backup_path' in data2['data'], "未返回备份路径"
        backup_path = data2['data']['backup_path']
        assert os.path.exists(backup_path), f"备份文件不存在: {backup_path}"

        # 验证备份内容正确
        with open(backup_path, 'r', encoding='utf-8') as f:
            backup_content = f.read()
        assert backup_content == initial_content, "备份内容不正确"

        return True


class PathSlashCompatibilityTest(TestCase):
    """V2-6: Windows路径正反斜杠兼容测试"""

    def __init__(self):
        super().__init__(
            "V2-6",
            "Windows路径正反斜杠兼容测试 — 传入/分隔路径自动转换",
            "功能测试"
        )

    def _test(self, base_url):
        # 使用正斜杠路径
        slash_path = TestConfig.TEST_DIR.replace('\\', '/') + '/test_slash.txt'
        content = "使用正斜杠路径测试"

        # 写入文件
        response = requests.post(
            f"{base_url}/write",
            json={
                'path': slash_path,
                'content': content,
                'encoding': 'utf-8'
            },
            headers={'X-Requested-With': 'XMLHttpRequest'}
        )
        assert response.status_code == 200
        data = response.json()
        assert data['code'] == 0

        # 验证文件在正确位置创建
        expected_path = os.path.join(TestConfig.TEST_DIR, 'test_slash.txt')
        assert os.path.exists(expected_path), f"文件未创建在正确位置: {expected_path}"

        # 使用正斜杠读取文件
        read_response = requests.get(
            f"{base_url}/read",
            params={'path': slash_path},
            headers={'X-Requested-With': 'XMLHttpRequest'}
        )
        assert read_response.status_code == 200
        read_data = read_response.json()
        assert read_data['code'] == 0
        assert read_data['data']['content'] == content

        return True


# ==================== 测试运行器 ====================

class TestRunner:
    """测试运行器"""

    def __init__(self):
        self.test_cases = []
        self.results = []

    def add_test(self, test_case):
        """添加测试用例"""
        self.test_cases.append(test_case)

    def run_all(self):
        """运行所有测试用例"""
        # 初始化测试环境
        self._setup_test_environment()

        # 启动测试服务
        service = ServiceManager()
        if not service.start():
            print("[FAIL] Cannot start test service")
            return False

        try:
            # 运行所有测试
            for test_case in self.test_cases:
                print(f"\nRunning test: {test_case.name}")
                print(f"  Description: {test_case.description}")

                try:
                    test_case.run(service.base_url)

                    if test_case.passed:
                        print(f"  [PASS] ({test_case.duration:.3f}s)")
                        self.results.append({
                            'name': test_case.name,
                            'description': test_case.description,
                            'category': test_case.category,
                            'passed': True,
                            'duration': test_case.duration
                        })
                    else:
                        print(f"  [FAIL] ({test_case.duration:.3f}s)")
                        if test_case.error:
                            print(f"    Error: {test_case.error}")
                        self.results.append({
                            'name': test_case.name,
                            'description': test_case.description,
                            'category': test_case.category,
                            'passed': False,
                            'duration': test_case.duration,
                            'error': test_case.error
                        })
                except AssertionError as e:
                    print(f"  [FAIL] ({test_case.duration:.3f}s)")
                    print(f"    Assertion failed: {str(e)}")
                    self.results.append({
                        'name': test_case.name,
                        'description': test_case.description,
                        'category': test_case.category,
                        'passed': False,
                        'duration': test_case.duration,
                        'error': f"Assertion failed: {str(e)}"
                    })
                except Exception as e:
                    print(f"  [ERROR] ({test_case.duration:.3f}s)")
                    print(f"    Exception: {str(e)}")
                    self.results.append({
                        'name': test_case.name,
                        'description': test_case.description,
                        'category': test_case.category,
                        'passed': False,
                        'duration': test_case.duration,
                        'error': str(e)
                    })

        finally:
            service.stop()
            self._cleanup_test_environment()

        return self._generate_report()

    def _setup_test_environment(self):
        """设置测试环境"""
        print("\nSetting up test environment...")
        os.makedirs(TestConfig.TEST_DIR, exist_ok=True)
        print(f"  Test directory: {TestConfig.TEST_DIR}")
        print("[OK] Test environment ready")

    def _cleanup_test_environment(self):
        """清理测试环境"""
        print("\nCleaning up test environment...")
        try:
            # 删除测试目录
            import shutil
            if os.path.exists(TestConfig.TEST_DIR):
                shutil.rmtree(TestConfig.TEST_DIR)
            # 删除备份目录
            if os.path.exists(TestConfig.TEST_BACKUP_DIR):
                shutil.rmtree(TestConfig.TEST_BACKUP_DIR)
            print("[OK] Test environment cleaned")
        except Exception as e:
            print(f"  Warning: Cleanup failed - {str(e)}")

    def _generate_report(self):
        """生成测试报告"""
        print("\n" + "="*60)
        print("Test Report")
        print("="*60)

        total = len(self.results)
        passed = sum(1 for r in self.results if r['passed'])
        failed = total - passed

        # 按类别统计
        categories = {}
        for result in self.results:
            cat = result['category']
            if cat not in categories:
                categories[cat] = {'total': 0, 'passed': 0, 'failed': 0}
            categories[cat]['total'] += 1
            if result['passed']:
                categories[cat]['passed'] += 1
            else:
                categories[cat]['failed'] += 1

        print(f"\nOverall Results: {passed}/{total} passed ({passed/total*100:.1f}%)")
        print(f"  Passed: {passed}")
        print(f"  Failed: {failed}")

        print("\nBy Category:")
        for cat, stats in categories.items():
            print(f"  {cat}: {stats['passed']}/{stats['total']} passed")

        if failed > 0:
            print("\nFailed Tests:")
            for result in self.results:
                if not result['passed']:
                    print(f"  [FAIL] {result['name']}: {result['description']}")
                    if 'error' in result:
                        print(f"    {result['error']}")

        # 计算总耗时
        total_duration = sum(r['duration'] for r in self.results)
        print(f"\nTotal Duration: {total_duration:.3f}s")

        print("="*60)

        return failed == 0


# ==================== 主程序 ====================

def main():
    """主函数"""
    print("\n" + "="*60)
    print("Web Agent Local File Bridge - Automated Test Suite")
    print("="*60)

    # 检查依赖
    try:
        import requests
    except ImportError:
        print("\n[ERROR] Missing dependency: requests")
        print("  Please run: pip install requests")
        return False

    # 创建测试运行器
    runner = TestRunner()

    # 添加安全测试用例 (V1系列)
    print("\nAdding security test cases...")
    runner.add_test(PathTraversalTest1())
    runner.add_test(PathTraversalTest2())
    runner.add_test(WindowsUNCPathTest())
    runner.add_test(WhiteListTest())
    runner.add_test(WhiteListValidPathTest())
    runner.add_test(CSRFProtectionTest())
    runner.add_test(RateLimitTest())

    # 添加功能测试用例 (V2系列)
    print("Adding functional test cases...")
    runner.add_test(UTF8ReadWriteTest())
    runner.add_test(GBKReadTest())
    runner.add_test(RecursiveMkdirTest())
    runner.add_test(FileBackupTest())
    runner.add_test(PathSlashCompatibilityTest())

    # 运行所有测试
    print(f"\nTotal {len(runner.test_cases)} test cases\n")

    success = runner.run_all()

    # 返回退出码
    return 0 if success else 1


if __name__ == '__main__':
    sys.exit(main())
