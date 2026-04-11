#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证 Agent 端到端测试创建的文件
"""

import os
import json
from datetime import datetime


def verify_files():
    """验证 Agent 创建的文件"""

    # 获取白名单目录（从配置或使用默认值）
    test_dir = r'D:\code'

    # 如果目录不存在，提示用户
    if not os.path.isdir(test_dir):
        print(f"警告: 测试目录不存在: {test_dir}")
        print("请确保:")
        print("1. config.ini 中配置了正确的白名单目录")
        print("2. 目录存在且有读写权限")
        return

    # 检查文件列表
    files_to_check = [
        'test.txt',
        'config.json',
        'agent_test.txt',
        'analysis.txt',
        'result.txt',
        'project1/src/README.md',
        'project1/tests/README.md',
        'project1/docs/README.md'
    ]

    # 检查目录列表
    dirs_to_check = [
        'project1',
        'project1/src',
        'project1/tests',
        'project1/docs'
    ]

    print("="*60)
    print("Agent End-to-End Test Verification")
    print("="*60)
    print(f"Test directory: {test_dir}")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)

    # 统计
    files_found = 0
    files_missing = 0
    dirs_found = 0
    dirs_missing = 0

    # 验证文件
    print("\n[Files]")
    for file in files_to_check:
        file_path = os.path.join(test_dir, file)
        if os.path.exists(file_path):
            files_found += 1
            file_size = os.path.getsize(file_path)
            print(f"  [OK] {file}")
            print(f"       Size: {file_size} bytes")

            # 读取并显示部分内容
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                if len(content) <= 100:
                    print(f"       Content: {content}")
                else:
                    print(f"       Content: {content[:100]}...")
            except Exception as e:
                print(f"       Warning: Cannot read file - {e}")
        else:
            files_missing += 1
            print(f"  [FAIL] {file} (not found)")

    # 验证目录
    print("\n[Directories]")
    for dir_name in dirs_to_check:
        dir_path = os.path.join(test_dir, dir_name)
        if os.path.isdir(dir_path):
            dirs_found += 1
            print(f"  [OK] {dir_name}/")

            # 列出目录内容
            try:
                items = os.listdir(dir_path)
                if items:
                    print(f"       Contains: {', '.join(items[:5])}")  # 最多显示5个
                else:
                    print(f"       (empty)")
            except Exception as e:
                print(f"       Warning: Cannot list directory - {e}")
        else:
            dirs_missing += 1
            print(f"  [FAIL] {dir_name}/ (not found)")

    # 总结
    print("\n" + "="*60)
    print("Summary")
    print("="*60)
    print(f"Files: {files_found}/{len(files_to_check)} found")
    print(f"Directories: {dirs_found}/{len(dirs_to_check)} found")
    print(f"Total: {files_found + dirs_found}/{len(files_to_check) + len(dirs_to_check)} items found")

    # 计算完成度
    total_items = len(files_to_check) + len(dirs_to_check)
    found_items = files_found + dirs_found
    completion = (found_items / total_items * 100) if total_items > 0 else 0

    print(f"\nCompletion: {completion:.1f}%")

    if completion == 100:
        print("\n[SUCCESS] All expected files and directories found!")
        print("End-to-end test appears to be successful.")
    elif completion >= 50:
        print("\n[PARTIAL] Some files/directories are missing.")
        print("This could indicate partial test execution.")
    else:
        print("\n[FAIL] Most expected items are missing.")
        print("Please verify:")
        print("1. The end-to-end test was executed correctly")
        print("2. The correct test directory is being checked")
        print("3. The Agent had proper permissions to create files")

    # 生成 JSON 报告
    report = {
        'timestamp': datetime.now().isoformat(),
        'test_directory': test_dir,
        'files': {
            'checked': len(files_to_check),
            'found': files_found,
            'missing': files_missing
        },
        'directories': {
            'checked': len(dirs_to_check),
            'found': dirs_found,
            'missing': dirs_missing
        },
        'completion': f"{completion:.1f}%"
    }

    # 保存报告
    report_path = os.path.join(os.path.dirname(__file__), 'verification_report.json')
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"\nReport saved to: {report_path}")
    print("="*60)

    return completion == 100


def list_all_files():
    """列出测试目录中的所有文件和目录"""
    test_dir = r'D:\code'

    if not os.path.isdir(test_dir):
        print(f"Directory not found: {test_dir}")
        return

    print("\nAll files in test directory:")
    print("="*60)

    for root, dirs, files in os.walk(test_dir):
        # 跳过隐藏目录
        dirs[:] = [d for d in dirs if not d.startswith('.')]

        level = root.replace(test_dir, '').count(os.sep)
        indent = '  ' * level
        print(f"{indent}{os.path.basename(root)}/")
        subindent = '  ' * (level + 1)
        for file in files[:5]:  # 每个目录最多显示5个文件
            file_path = os.path.join(root, file)
            file_size = os.path.getsize(file_path)
            print(f"{subindent}{file} ({file_size} bytes)")
        if len(files) > 5:
            print(f"{subindent}... and {len(files) - 5} more files")

    print("="*60)


def main():
    """主函数"""
    import sys

    print("\nAgent End-to-End Test Verification Tool\n")
    print("Options:")
    print("  1. Verify expected files and directories")
    print("  2. List all files in test directory")
    print("  3. Both")

    choice = input("\nEnter choice (1/2/3) [1]: ").strip() or '1'

    if choice == '1':
        success = verify_files()
        sys.exit(0 if success else 1)
    elif choice == '2':
        list_all_files()
    elif choice == '3':
        list_all_files()
        print()
        success = verify_files()
        sys.exit(0 if success else 1)
    else:
        print("Invalid choice")
        sys.exit(1)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
