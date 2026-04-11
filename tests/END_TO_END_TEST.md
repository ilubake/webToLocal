# 网页端 Agent 端到端测试指南

## 测试概述

本指南指导你使用真实的网页端 AI Agent（DeepSeek、通义千问、豆包、ChatGPT 等）测试 Web Agent Local File Bridge 的完整功能。

## 前置准备

### 1. 启动本地文件服务

```bash
# 确保在项目目录下
cd D:\WORK\webToLocal\webToLocal

# 启动服务
python web_agent_file_bridge.py
```

服务启动后会显示类似以下信息：
```
============================================================
Web Agent Local File Bridge 服务启动成功!
============================================================
监听地址: 0.0.0.0:8080

可用访问地址:
  - http://localhost:8080
  - http://127.0.0.1:8080
  - http://192.168.10.162:8080

白名单目录:
  - D:\code

限流设置: 每IP每分钟最多600次请求
============================================================
按 Ctrl+C 停止服务
```

### 2. 准备测试文件

在白名单目录中创建测试文件：

```bash
# 在白名单目录中创建测试文件
echo "Hello from Web Agent Local File Bridge!" > D:\code\test.txt
```

或使用 Python：
```python
# create_test_files.py
with open(r'D:\code\test.txt', 'w', encoding='utf-8') as f:
    f.write('Hello from Web Agent Local File Bridge!')

with open(r'D:\code\config.json', 'w', encoding='utf-8') as f:
    f.write('{"name": "test", "version": "1.0"}')
```

### 3. 记录服务地址

记下服务启动后显示的 IP 地址（如 `http://192.168.10.162:8080`），后续测试会用到。

---

## 测试场景

### 场景 1: DeepSeek 测试

**目标**: 验证 DeepSeek 可以读取本地文件

**步骤**:

1. 打开 DeepSeek 网页: https://chat.deepseek.com/

2. 发送以下提示词：

```
我有一个本地文件服务运行在 http://192.168.10.162:8080

这个服务提供以下 API：
- GET /read?path=<文件路径> - 读取文件
- POST /write - 写入文件（需要 JSON body）
- POST /mkdir - 创建目录

所有请求需要包含 X-Requested-With: XMLHttpRequest 请求头。

请帮我：
1. 读取 D:\code\test.txt 文件的内容
2. 读取 D:\code\config.json 文件的内容
3. 创建一个新的文件 D:\code\agent_test.txt，内容为 "This file was created by DeepSeek"
```

3. 观察 DeepSeek 的执行过程和结果

**预期结果**:
- DeepSeek 成功读取两个文件的内容
- DeepSeek 成功创建新文件
- 在本地目录中可以找到新创建的文件

---

### 场景 2: 通义千问测试

**目标**: 验证通义千问可以进行文件分析和处理

**步骤**:

1. 打开通义千问网页: https://tongyi.aliyun.com/

2. 发送以下提示词：

```
本地文件服务地址：http://192.168.10.162:8080

API 接口：
- GET /read?path=<文件路径>&encoding=<编码> - 读取文件
- POST /write - 写入文件（JSON 格式）

请求示例：
读取文件：GET http://192.168.10.162:8080/read?path=D:\code\config.json

写入文件：
POST http://192.168.10.162:8080/write
Content-Type: application/json
X-Requested-With: XMLHttpRequest

{
  "path": "D:\\code\\result.txt",
  "content": "分析结果内容",
  "encoding": "utf-8"
}

请帮我完成以下任务：
1. 读取 D:\code\config.json 文件
2. 分析文件内容并提取关键信息
3. 将分析结果写入 D:\code\analysis.txt 文件
```

3. 观察执行结果

**预期结果**:
- 通义千问成功读取并分析文件
- 分析结果被正确写入新文件

---

### 场景 3: ChatGPT 测试

**目标**: 验证 ChatGPT 可以进行代码编辑

**步骤**:

1. 打开 ChatGPT 网页: https://chat.openai.com/

2. 发送以下提示词：

```
我有一个本地 HTTP 文件服务运行在 http://192.168.10.162:8080

API 端点：
- GET /read?path=文件路径 - 读取文件
- POST /write - 写入文件

重要：所有请求必须包含 X-Requested-With: XMLHttpRequest 请求头

请帮我：
1. 读取文件 D:\code\test.txt
2. 将内容转换为大写
3. 将修改后的内容写回原文件
```

3. 验证文件是否被正确修改

**预期结果**:
- ChatGPT 成功读取文件
- 文件内容被转换为大写
- 修改后的内容被正确写回

---

### 场景 4: 豆包测试

**目标**: 验证豆包可以创建目录结构

**步骤**:

1. 打开豆包网页: https://www.doubao.com/

2. 发送以下提示词：

```
本地文件服务地址：http://192.168.10.162:8080

API：
- POST /mkdir - 创建目录（JSON body: {"path": "目录路径"}）

请帮我创建以下目录结构：
D:\code\project1\
D:\code\project1\src\
D:\code\project1\tests\
D:\code\project1\docs\

然后在每个子目录中创建一个 README.md 文件。
```

3. 验证目录结构是否正确创建

**预期结果**:
- 所有目录成功创建
- 每个 README.md 文件成功创建

---

## 自动化验证脚本

创建一个 Python 脚本来验证 Agent 创建的文件：

```python
# verify_agent_files.py
import os
import json

def verify_files():
    """验证 Agent 创建的文件"""

    base_dir = r'D:\code'

    # 检查文件列表
    files_to_check = [
        'test.txt',
        'config.json',
        'agent_test.txt',
        'analysis.txt',
        'result.txt'
    ]

    # 检查目录列表
    dirs_to_check = [
        'project1',
        'project1/src',
        'project1/tests',
        'project1/docs'
    ]

    print("="*60)
    print("Agent 端到端测试验证")
    print("="*60)

    # 验证文件
    print("\n验证文件:")
    for file in files_to_check:
        file_path = os.path.join(base_dir, file)
        if os.path.exists(file_path):
            print(f"  [OK] {file}")
            # 读取文件内容
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                if len(content) < 100:
                    print(f"       内容: {content}")
                else:
                    print(f"       内容: {content[:100]}...")
        else:
            print(f"  [FAIL] {file} (不存在)")

    # 验证目录
    print("\n验证目录:")
    for dir_name in dirs_to_check:
        dir_path = os.path.join(base_dir, dir_name)
        if os.path.isdir(dir_path):
            print(f"  [OK] {dir_name}/")
            # 列出目录内容
            items = os.listdir(dir_path)
            if items:
                print(f"       包含: {', '.join(items)}")
        else:
            print(f"  [FAIL] {dir_name}/ (不存在)")

    print("\n" + "="*60)
    print("验证完成")
    print("="*60)

if __name__ == '__main__':
    verify_files()
```

运行验证脚本：
```bash
python verify_agent_files.py
```

---

## 测试检查清单

使用以下清单确认所有测试项：

### 功能测试
- [ ] Agent 可以读取文件内容
- [ ] Agent 可以写入文件
- [ ] Agent 可以创建目录
- [ ] Agent 可以处理 JSON 文件
- [ ] Agent 可以处理中文内容
- [ ] Agent 可以处理不同编码的文件

### 安全测试
- [ ] Agent 无法访问白名单外的目录
- [ ] Agent 无法访问系统目录
- [ ] Agent 无法使用路径穿越攻击

### 集成测试
- [ ] DeepSeek 可以正常使用
- [ ] 通义千问可以正常使用
- [ ] ChatGPT 可以正常使用
- [ ] 豆包可以正常使用

### 稳定性测试
- [ ] 多次连续请求无错误
- [ ] 大文件读取正常
- [ ] 并发请求处理正常

---

## 常见问题

### Q1: Agent 报错 "Failed to fetch" 或 "Network Error"

**解决方案**:
1. 确认本地服务正在运行
2. 检查服务地址是否正确
3. 尝试使用 `http://127.0.0.1:port` 而非 `http://localhost:port`
4. 检查浏览器控制台的错误信息

### Q2: Agent 无法理解 API 说明

**解决方案**:
1. 提供更详细的 API 示例
2. 给出完整的 HTTP 请求示例
3. 明确说明需要包含的请求头
4. 分步骤引导 Agent 执行

### Q3: Agent 生成的代码有错误

**解决方案**:
1. 提供 curl 命令示例作为参考
2. 告诉 Agent 使用 fetch API 而非其他方法
3. 强调需要包含 `X-Requested-With` 请求头

### Q4: 文件路径格式问题

**解决方案**:
1. 在提示词中明确使用 Windows 路径格式
2. 提醒 Agent 需要转义反斜杠
3. 提供路径示例供参考

---

## 测试报告模板

完成测试后，填写以下报告：

```
端到端测试报告
================

测试日期: _______________
测试人: _______________
服务地址: _______________

测试结果:
[ ] 全部通过
[ ] 部分通过
[ ] 全部失败

详细结果:

1. DeepSeek 测试:
   - 读取文件: [ ] 通过 [ ] 失败
   - 写入文件: [ ] 通过 [ ] 失败
   - 创建目录: [ ] 通过 [ ] 失败
   - 备注: ________________________

2. 通义千问测试:
   - 读取文件: [ ] 通过 [ ] 失败
   - 写入文件: [ ] 通过 [ ] 失败
   - 创建目录: [ ] 通过 [ ] 失败
   - 备注: ________________________

3. ChatGPT 测试:
   - 读取文件: [ ] 通过 [ ] 失败
   - 写入文件: [ ] 通过 [ ] 失败
   - 创建目录: [ ] 通过 [ ] 失败
   - 备注: ________________________

4. 豆包测试:
   - 读取文件: [ ] 通过 [ ] 失败
   - 写入文件: [ ] 通过 [ ] 失败
   - 创建目录: [ ] 通过 [ ] 失败
   - 备注: ________________________

遇到的问题:
1. ________________________
2. ________________________
3. ________________________

建议改进:
1. ________________________
2. ________________________
3. ________________________
```

---

## 下一步

测试完成后，你可以：

1. **归档项目**: 使用 `/opsx:archive web-to-local` 归档此变更
2. **继续开发**: 添加新功能或改进现有功能
3. **分享使用**: 将项目分享给其他开发者使用
4. **提交反馈**: 向项目提交测试结果和改进建议
