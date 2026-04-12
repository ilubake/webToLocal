#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
综合API测试脚本
覆盖所有API功能和边界情况
"""

import requests
import json
import time

BASE_URL = "http://localhost:8080"
HEADERS = {"X-Requested-With": "XMLHttpRequest"}

def print_section(title):
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)

def test_result(name, passed, details=""):
    status = "[通过]" if passed else "[失败]"
    print(f"{status} {name}")
    if details and not passed:
        print(f"     详情: {details}")
    return passed

# ==================== 搜索功能测试 ====================

def test_search_by_name():
    """测试按文件名搜索"""
    print_section("8.1 搜索功能 - 文件名搜索")

    results = []

    # 测试通配符搜索
    response = requests.get(f"{BASE_URL}/search", headers=HEADERS,
                          params={"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data", "name_pattern": "*.py"})
    data = response.json()
    results.append(test_result("搜索.py文件", data.get("code") == 0 and len(data.get("data", {}).get("results", [])) > 0))

    # 测试特定文件名
    response = requests.get(f"{BASE_URL}/search", headers=HEADERS,
                          params={"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data", "name_pattern": "test1.py"})
    data = response.json()
    results.append(test_result("搜索test1.py文件", data.get("code") == 0 and len(data.get("data", {}).get("results", [])) == 1))

    # 测试不存在的文件
    response = requests.get(f"{BASE_URL}/search", headers=HEADERS,
                          params={"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data", "name_pattern": "nonexistent.*"})
    data = response.json()
    results.append(test_result("搜索不存在的文件", data.get("code") == 0 and len(data.get("data", {}).get("results", [])) == 0))

    return all(results)

def test_search_by_extension():
    """测试按扩展名搜索"""
    print_section("8.1 搜索功能 - 扩展名搜索")

    results = []

    # 测试.py扩展名
    response = requests.get(f"{BASE_URL}/search", headers=HEADERS,
                          params={"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data", "extension": "py"})
    data = response.json()
    results.append(test_result("搜索.py扩展名文件", data.get("code") == 0))

    # 测试.js扩展名
    response = requests.get(f"{BASE_URL}/search", headers=HEADERS,
                          params={"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data", "extension": "js"})
    data = response.json()
    results.append(test_result("搜索.js扩展名文件", data.get("code") == 0))

    return all(results)

def test_search_by_content():
    """测试按内容搜索"""
    print_section("8.1 搜索功能 - 内容搜索")

    results = []

    # 创建测试文件
    test_file = "D:\\WORK\\webToLocal\\webToLocal\\test_data\\content_test.py"
    with open(test_file, 'w', encoding='utf-8') as f:
        f.write("# 这是一个测试文件\nimport os\nimport sys\n\ndef hello():\n    print('hello world')")

    # 测试内容搜索
    response = requests.get(f"{BASE_URL}/search", headers=HEADERS,
                          params={"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data", "content_pattern": "import"})
    data = response.json()
    results.append(test_result("搜索包含'import'的文件", data.get("code") == 0 and len(data.get("data", {}).get("results", [])) > 0))

    # 测试正则表达式搜索
    response = requests.get(f"{BASE_URL}/search", headers=HEADERS,
                          params={"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data", "content_pattern": "def.*\\("})
    data = response.json()
    results.append(test_result("使用正则表达式搜索函数定义", data.get("code") == 0))

    return all(results)

def test_search_limit():
    """测试搜索结果限制"""
    print_section("8.1 搜索功能 - 结果限制")

    # 创建多个测试文件
    for i in range(5):
        with open(f"D:\\WORK\\webToLocal\\webToLocal\\test_data\\limit_test_{i}.py", 'w') as f:
            f.write(f"# test file {i}")

    # 测试限制为2
    response = requests.get(f"{BASE_URL}/search", headers=HEADERS,
                          params={"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data", "name_pattern": "limit_test_*.py", "limit": "2"})
    data = response.json()
    result_count = len(data.get("data", {}).get("results", []))
    passed = data.get("code") == 0 and result_count <= 2
    return test_result("限制搜索结果数量为2", passed, f"实际返回{result_count}个结果")

# ==================== 列表功能测试 ====================

def test_list_basic():
    """测试基本列表功能"""
    print_section("8.2 列表功能 - 基本列表")

    response = requests.get(f"{BASE_URL}/list", headers=HEADERS,
                          params={"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data"})
    data = response.json()

    if data.get("code") != 0:
        return test_result("基本目录列表", False, data.get("msg"))

    results = data.get("data", {}).get("results", [])
    has_required_fields = all(
        all(key in item for key in ['name', 'type', 'size', 'modified_time'])
        for item in results
    )

    return test_result("基本目录列表", has_required_fields)

def test_list_recursive():
    """测试递归列表功能"""
    print_section("8.2 列表功能 - 递归列表")

    # 创建子目录和文件
    os.makedirs("D:\\WORK\\webToLocal\\webToLocal\\test_data\\deep\\deeper\\deepest", exist_ok=True)
    with open("D:\\WORK\\webToLocal\\webToLocal\\test_data\\deep\\file1.txt", 'w') as f:
        f.write("deep file")
    with open("D:\\WORK\\webToLocal\\webToLocal\\test_data\\deep\\deeper\\file2.txt", 'w') as f:
        f.write("deeper file")

    # 测试递归列表
    response = requests.get(f"{BASE_URL}/list", headers=HEADERS,
                          params={"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data", "recursive": "true"})
    data = response.json()

    if data.get("code") != 0:
        return test_result("递归目录列表", False, data.get("msg"))

    results = data.get("data", {}).get("results", [])
    found_deep_file = any('file1.txt' in item.get('name', '') for item in results)
    found_deeper_file = any('file2.txt' in item.get('name', '') for item in results)

    return test_result("递归目录列表", found_deep_file and found_deeper_file)

def test_list_with_pattern():
    """测试带过滤的列表"""
    print_section("8.2 列表功能 - 过滤")

    response = requests.get(f"{BASE_URL}/list", headers=HEADERS,
                          params={"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data", "pattern": "*.py"})
    data = response.json()

    if data.get("code") != 0:
        return test_result("按模式过滤列表", False, data.get("msg"))

    results = data.get("data", {}).get("results", [])
    all_match = all(item.get('name', '').endswith('.py') for item in results)

    return test_result("按模式过滤列表", all_match)

def test_list_max_depth():
    """测试递归深度限制"""
    print_section("8.2 列表功能 - 深度限制")

    response = requests.get(f"{BASE_URL}/list", headers=HEADERS,
                          params={"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data", "recursive": "true", "max_depth": "1"})
    data = response.json()

    if data.get("code") != 0:
        return test_result("递归深度限制", False, data.get("msg"))

    results = data.get("data", {}).get("results", [])
    max_depth = max(item.get('depth', 0) for item in results) if results else 0

    return test_result("递归深度限制为1", max_depth <= 1, f"最大深度为{max_depth}")

# ==================== 删除功能测试 ====================

def test_delete_with_backup():
    """测试带备份的删除"""
    print_section("8.3 删除功能 - 备份")

    # 创建测试文件
    test_file = "D:\\WORK\\webToLocal\\webToLocal\\test_data\\delete_backup_test.txt"
    with open(test_file, 'w') as f:
        f.write("test content")

    # 删除文件（启用备份）
    response = requests.post(f"{BASE_URL}/delete", headers=HEADERS,
                           json={"path": test_file, "backup": True})
    data = response.json()

    if data.get("code") != 0:
        return test_result("带备份删除文件", False, data.get("msg"))

    has_backup = 'backup_path' in data.get('data', {})
    file_deleted = not os.path.exists(test_file)

    return test_result("带备份删除文件", has_backup and file_deleted)

def test_delete_no_backup():
    """测试不带备份的删除"""
    print_section("8.3 删除功能 - 无备份")

    # 创建测试文件
    test_file = "D:\\WORK\\webToLocal\\webToLocal\\test_data\\delete_no_backup_test.txt"
    with open(test_file, 'w') as f:
        f.write("test content")

    # 删除文件（禁用备份）
    response = requests.post(f"{BASE_URL}/delete", headers=HEADERS,
                           json={"path": test_file, "backup": False})
    data = response.json()

    if data.get("code") != 0:
        return test_result("不带备份删除文件", False, data.get("msg"))

    no_backup = 'backup_path' not in data.get('data', {})
    file_deleted = not os.path.exists(test_file)

    return test_result("不带备份删除文件", no_backup and file_deleted)

def test_delete_directory():
    """测试拒绝删除目录"""
    print_section("8.3 删除功能 - 目录限制")

    response = requests.post(f"{BASE_URL}/delete", headers=HEADERS,
                           json={"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data", "backup": True})
    data = response.json()

    return test_result("拒绝删除目录", data.get("code") == 400 and "目录" in data.get("msg", ""))

def test_delete_nonexistent():
    """测试删除不存在的文件"""
    print_section("8.3 删除功能 - 文件不存在")

    response = requests.post(f"{BASE_URL}/delete", headers=HEADERS,
                           json={"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data\\nonexistent.file", "backup": True})
    data = response.json()

    return test_result("删除不存在的文件返回404", data.get("code") == 404)

# ==================== 信息查询测试 ====================

def test_info_file():
    """测试文件信息查询"""
    print_section("8.4 信息查询 - 文件")

    # 创建测试文件
    test_file = "D:\\WORK\\webToLocal\\webToLocal\\test_data\\info_test.py"
    with open(test_file, 'w') as f:
        f.write("# test file")

    response = requests.get(f"{BASE_URL}/info", headers=HEADERS,
                          params={"path": test_file})
    data = response.json()

    if data.get("code") != 0:
        return test_result("查询文件信息", False, data.get("msg"))

    info = data.get("data", {})
    required_fields = ['path', 'name', 'type', 'extension', 'size', 'created_time', 'modified_time', 'accessed_time']
    has_all_fields = all(field in info for field in required_fields)
    is_file = info.get('type') == 'file'
    has_extension = info.get('extension') == '.py'

    return test_result("查询文件信息", has_all_fields and is_file and has_extension)

def test_info_directory():
    """测试目录信息查询"""
    print_section("8.4 信息查询 - 目录")

    response = requests.get(f"{BASE_URL}/info", headers=HEADERS,
                          params={"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data"})
    data = response.json()

    if data.get("code") != 0:
        return test_result("查询目录信息", False, data.get("msg"))

    info = data.get("data", {})
    is_dir = info.get('type') == 'directory'
    no_extension = info.get('extension') == ''

    return test_result("查询目录信息", is_dir and no_extension)

def test_info_nonexistent():
    """测试查询不存在的路径"""
    print_section("8.4 信息查询 - 路径不存在")

    response = requests.get(f"{BASE_URL}/info", headers=HEADERS,
                          params={"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data\\nonexistent"})
    data = response.json()

    return test_result("查询不存在的路径返回404", data.get("code") == 404)

# ==================== 安全测试 ====================

def test_security_all_apis():
    """测试所有API的安全机制"""
    print_section("8.5 安全机制 - 所有API")

    results = []

    # 测试路径穿越
    apis_with_path = [
        ('/read', 'GET', {}),
        ('/search', 'GET', {'name_pattern': '*'}),
        ('/list', 'GET', {}),
        ('/info', 'GET', {}),
    ]

    for path, method, extra_params in apis_with_path:
        if method == 'GET':
            response = requests.get(f"{BASE_URL}{path}", headers=HEADERS,
                                   params={"path": "../etc/passwd", **extra_params})
        else:
            response = requests.post(f"{BASE_URL}{path}", headers=HEADERS,
                                    json={"path": "../etc/passwd", **extra_params})

        results.append(test_result(f"{method} {path} 阻止路径穿越", response.json().get("code") == 403))

    return all(results)

# ==================== 响应格式测试 ====================

def test_response_format():
    """测试统一响应格式"""
    print_section("8.6 响应格式 - 所有API")

    results = []

    apis = [
        ('/health', 'GET', None, None),
        ('/read', 'GET', {"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data\\README.md"}, None),
        ('/search', 'GET', {"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data", "name_pattern": "*.py"}, None),
        ('/list', 'GET', {"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data"}, None),
        ('/info', 'GET', {"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data"}, None),
    ]

    for path, method, params, body in apis:
        if method == 'GET':
            response = requests.get(f"{BASE_URL}{path}", headers=HEADERS, params=params)
        else:
            response = requests.post(f"{BASE_URL}{path}", headers=HEADERS, params=params, json=body)

        data = response.json()
        has_required_fields = all(key in data for key in ['code', 'msg', 'data', 'request_id'])
        results.append(test_result(f"{method} {path} 响应格式正确", has_required_fields))

    return all(results)

# ==================== 异常处理测试 ====================

def test_exception_handling():
    """测试异常处理"""
    print_section("8.7 异常处理 - 各种情况")

    results = []

    # 测试不存在的路径
    response = requests.get(f"{BASE_URL}/read", headers=HEADERS,
                          params={"path": "D:\\WORK\\webToLocal\\webToLocal\\test_data\\nonexistent.txt"})
    results.append(test_result("读取不存在的文件返回404", response.json().get("code") == 404))

    # 测试无效的JSON
    response = requests.post(f"{BASE_URL}/write", headers=HEADERS,
                           data="invalid json")
    results.append(test_result("无效JSON返回400", response.json().get("code") == 400))

    # 测试缺少必要参数
    response = requests.get(f"{BASE_URL}/read", headers=HEADERS)
    results.append(test_result("缺少必要参数返回400或403", response.json().get("code") in [400, 403]))

    return all(results)

# ==================== 主测试流程 ====================

if __name__ == "__main__":
    import os

    print("\n" + "="*60)
    print("  综合API测试")
    print("="*60)
    print(f"BASE_URL: {BASE_URL}")
    print("="*60)

    time.sleep(1)  # 等待服务启动

    all_results = []

    # 搜索功能测试
    all_results.append(("文件名搜索", test_search_by_name()))
    all_results.append(("扩展名搜索", test_search_by_extension()))
    all_results.append(("内容搜索", test_search_by_content()))
    all_results.append(("搜索结果限制", test_search_limit()))

    # 列表功能测试
    all_results.append(("基本列表", test_list_basic()))
    all_results.append(("递归列表", test_list_recursive()))
    all_results.append(("列表过滤", test_list_with_pattern()))
    all_results.append(("递归深度限制", test_list_max_depth()))

    # 删除功能测试
    all_results.append(("带备份删除", test_delete_with_backup()))
    all_results.append(("无备份删除", test_delete_no_backup()))
    all_results.append(("拒绝删除目录", test_delete_directory()))
    all_results.append(("删除不存在文件", test_delete_nonexistent()))

    # 信息查询测试
    all_results.append(("文件信息查询", test_info_file()))
    all_results.append(("目录信息查询", test_info_directory()))
    all_results.append(("查询不存在的路径", test_info_nonexistent()))

    # 安全测试
    all_results.append(("安全机制", test_security_all_apis()))

    # 响应格式测试
    all_results.append(("响应格式", test_response_format()))

    # 异常处理测试
    all_results.append(("异常处理", test_exception_handling()))

    # 打印测试结果
    print_section("测试结果汇总")
    passed = 0
    failed = 0
    for name, result in all_results:
        status = "[通过]" if result else "[失败]"
        print(f"{status} {name}")
        if result:
            passed += 1
        else:
            failed += 1

    print("="*60)
    print(f"总计: {len(all_results)}个测试, 通过: {passed}, 失败: {failed}")
    print("="*60)

    if failed == 0:
        print("所有测试通过！")
    else:
        print(f"有{failed}个测试失败，请检查日志。")
