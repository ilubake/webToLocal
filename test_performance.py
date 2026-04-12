#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
性能测试脚本
测试大目录搜索和递归列表的性能
"""

import requests
import time
import os
import tempfile

BASE_URL = "http://localhost:8080"
HEADERS = {"X-Requested-With": "XMLHttpRequest"}

def create_large_test_structure(base_dir, num_dirs=10, files_per_dir=100):
    """创建大型测试目录结构"""
    print(f"创建测试目录结构: {base_dir}")
    print(f"目录数: {num_dirs}, 每目录文件数: {files_per_dir}")

    for i in range(num_dirs):
        dir_path = os.path.join(base_dir, f"dir_{i}")
        os.makedirs(dir_path, exist_ok=True)
        for j in range(files_per_dir):
            file_path = os.path.join(dir_path, f"file_{j}.txt")
            with open(file_path, 'w') as f:
                f.write(f"Test content for file {j} in directory {i}")

    total_files = num_dirs * files_per_dir
    print(f"创建了 {total_files} 个测试文件")
    return total_files

def test_search_performance():
    """测试搜索大目录的性能"""
    print("\n" + "="*60)
    print("  8.9 性能测试 - 搜索大目录")
    print("="*60)

    # 使用已存在的test_data目录
    test_dir = "D:\\WORK\\webToLocal\\webToLocal\\test_data"

    # 测试按文件名搜索
    print("\n测试: 搜索所有.txt文件")
    start_time = time.time()
    response = requests.get(f"{BASE_URL}/search", headers=HEADERS,
                          params={"path": test_dir, "name_pattern": "*.txt"})
    elapsed = time.time() - start_time

    data = response.json()
    print(f"响应时间: {elapsed:.3f}秒")
    print(f"找到文件数: {data.get('data', {}).get('count', 0)}")
    print(f"状态: {'通过' if elapsed < 5 else '警告 - 响应时间超过5秒'}")
    print(f"测试结果: {'[通过]' if data.get('code') == 0 and elapsed < 5 else '[失败]'}")

    return elapsed < 5

def test_list_performance():
    """测试递归列表的性能"""
    print("\n" + "="*60)
    print("  8.9 性能测试 - 递归列表")
    print("="*60)

    test_dir = "D:\\WORK\\webToLocal\\webToLocal\\test_data"

    # 测试递归列表
    print("\n测试: 递归列出所有文件")
    start_time = time.time()
    response = requests.get(f"{BASE_URL}/list", headers=HEADERS,
                          params={"path": test_dir, "recursive": "true"})
    elapsed = time.time() - start_time

    data = response.json()
    print(f"响应时间: {elapsed:.3f}秒")
    print(f"列出项目数: {data.get('data', {}).get('count', 0)}")
    print(f"状态: {'通过' if elapsed < 5 else '警告 - 响应时间超过5秒'}")
    print(f"测试结果: {'[通过]' if data.get('code') == 0 and elapsed < 5 else '[失败]'}")

    return elapsed < 5

def test_content_search_performance():
    """测试内容搜索的性能"""
    print("\n" + "="*60)
    print("  8.9 性能测试 - 内容搜索")
    print("="*60)

    test_dir = "D:\\WORK\\webToLocal\\webToLocal\\test_data"

    # 测试内容搜索
    print("\n测试: 搜索包含特定内容的文件")
    start_time = time.time()
    response = requests.get(f"{BASE_URL}/search", headers=HEADERS,
                          params={"path": test_dir, "content_pattern": "test"})
    elapsed = time.time() - start_time

    data = response.json()
    print(f"响应时间: {elapsed:.3f}秒")
    print(f"找到文件数: {data.get('data', {}).get('count', 0)}")
    print(f"状态: {'通过' if elapsed < 10 else '警告 - 响应时间超过10秒'}")
    print(f"测试结果: {'[通过]' if data.get('code') == 0 and elapsed < 10 else '[失败]'}")

    return elapsed < 10

def main():
    print("\n" + "="*60)
    print("  性能测试")
    print("="*60)
    print(f"BASE_URL: {BASE_URL}")

    results = []

    # 执行性能测试
    results.append(("搜索性能", test_search_performance()))
    results.append(("列表性能", test_list_performance()))
    results.append(("内容搜索性能", test_content_search_performance()))

    # 打印测试结果
    print("\n" + "="*60)
    print("  性能测试结果汇总")
    print("="*60)

    passed = 0
    for name, result in results:
        status = "[通过]" if result else "[失败]"
        print(f"{status} {name}")
        if result:
            passed += 1

    print("="*60)
    print(f"总计: {len(results)}个测试, 通过: {passed}, 失败: {len(results)-passed}")
    print("="*60)

    if passed == len(results):
        print("所有性能测试通过！")
    else:
        print(f"有{len(results)-passed}个测试未通过，可能需要优化。")

if __name__ == "__main__":
    main()
