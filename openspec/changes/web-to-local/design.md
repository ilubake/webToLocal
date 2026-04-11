# Design: Web Agent Local File Bridge
版本: v1.0
创建时间: 2026-04-10
变更归属: web-agent-local-file

## Architecture Overview
┌─────────────────────────────────────────────────────────────┐
│ 浏览器网页端 Agent │
│ (DeepSeek / 通义千问 / 豆包 / ChatGPT 等所有网页版 AI) │
└───────────────────────────┬─────────────────────────────────┘
│
│ HTTP 请求 (内网 IPv4: 192.168.10.162)
│ 内置安全 CORS + CSRF 防护
▼
┌─────────────────────────────────────────────────────────────┐
│ 本地轻量 HTTP 文件服务器 │
│ 1. 路径安全引擎 (白名单 + Windows 专属防护) │
│ 2. 文件操作服务 (多编码兼容 + 备份兜底) │
│ 3. 安全中间件 (CORS + 限流 + CSRF 防护) │
└───────────────────────────┬─────────────────────────────────┘
│
│ 严格白名单校验 + 最小权限操作
▼
┌─────────────────────────────────────────────────────────────┐
│ 本地电脑文件系统 │
│ 仅限用户指定的白名单编码工作目录 │
└─────────────────────────────────────────────────────────────┘

## Core Components
### 1. HTTP Server Core
- 技术实现：Python `http.server` 原生标准库，零第三方依赖
- 监听配置：默认监听 `0.0.0.0:8080`，全网卡访问，适配内网IPv4地址
- 端口管理：启动时自动检测端口占用，自动切换至8081-8090可用端口
- 内置中间件：CORS跨域处理、请求限流、CSRF防护、请求日志记录
- 运行模式：单线程异步处理，适配Agent高频调用场景

### 2. Path Security Engine
#### 核心规则
- 白名单机制：仅允许访问用户在配置文件中显式指定的绝对路径目录
- 路径规范化：所有传入路径强制转换为系统绝对路径，消除相对路径、符号链接风险
- 全场景穿越防护：拦截所有包含`../`、`./`、`~`的路径穿越请求
#### Windows专属防护规则
- 拦截UNC路径（`\\`开头的网络路径）、系统保留名路径（`CON/NUL/PRN`等）
- 强制校验盘符，仅允许访问白名单内的磁盘分区
- 自动适配Windows路径正反斜杠（`/`与`\`），消除格式兼容问题

### 3. File Operation Service
#### 核心能力
- 支持操作类型：文件读取、文件覆盖/创建写入、递归文件夹创建
- 编码支持：UTF-8优先，自动检测GBK/GB2312/ASCII编码，兜底latin-1二进制安全读取，杜绝乱码
- 写入兜底：文件写入前自动备份原文件至`%TEMP%/web-agent-file-backup/`目录，保留最近3次备份
- 异常处理：文件不存在、权限不足、磁盘已满等场景统一返回结构化错误信息，无服务崩溃风险

### 4. Security Middleware
#### CORS安全配置（网页端专属）
- 允许的HTTP方法：`GET, POST, OPTIONS`
- 允许的请求头：`Content-Type, X-Requested-With`
- 允许的Origin：优先放行`null`（网页端新标签页/iframe场景）、`http://localhost:*`、`http://127.0.0.1:*`，禁止生产环境使用通配符`*`
- 预检请求缓存：86400秒（24小时），减少重复OPTIONS请求
- 凭证支持：关闭，避免敏感信息泄露风险

#### 其他安全机制
- CSRF防护：强制校验`X-Requested-With: XMLHttpRequest`请求头，拒绝简单表单提交请求
- 请求限流：单IP每分钟最多600次请求，超出则返回429限流响应，避免磁盘IO耗尽
- 最小权限：以当前用户权限运行，不申请管理员权限，无系统级操作能力

### 5. Request Fault Tolerance Design
- 路径自动适配：自动转换Windows正反斜杠、统一路径大小写、自动去除首尾空格
- 参数容错：Query参数与Body参数兼容，支持Agent两种传参方式
- 编码自动识别：读取文件时自动检测编码，无需Agent显式指定编码格式
- 路径自动补全：自动创建写入文件时的父级目录，无需单独调用创建目录接口

## API Interface Design
### Base URL
`http://192.168.10.162:<port>`（服务启动时打印实际端口与可用地址）

### 通用响应规范
所有接口统一返回JSON格式响应，状态码与业务码分离：
```json
{
  "code": 0,
  "msg": "success",
  "data": {},
  "request_id": "uuid-xxxx-xxxx"
}
业务码code=0：请求成功；非 0 为请求失败
msg：成功提示 / 错误详情，便于 Agent 解析与用户排查
data：成功返回业务数据，失败为 null
request_id：单次请求唯一标识，用于日志排查
### 1. GET /read

#### 功能说明

读取白名单目录内的文件内容，自动识别文件编码

#### 请求参数

| 参数名   | 位置  | 类型   | 必填 | 说明                                   |
| -------- | ----- | ------ | ---- | -------------------------------------- |
| path     | Query | string | 是   | 文件相对/绝对路径，支持Windows正反斜杠 |
| encoding | Query | string | 否   | 强制指定编码格式，不填则自动识别       |

#### 成功响应 (200 OK)

```json
{
  "code": 0,
  "msg": "success",
  "data": {
    "path": "D:\\code\\test.py",
    "abs_path": "D:\\code\\test.py",
    "content": "print('hello world')",
    "encoding": "utf-8",
    "file_size": 21
  },
  "request_id": "a1b2c3d4-xxxx-xxxx"
}
```

#### 失败响应

```json
// 403 Forbidden 非白名单目录/路径穿越
{
  "code": 403,
  "msg": "禁止访问非白名单目录",
  "data": null,
  "request_id": "a1b2c3d4-xxxx-xxxx"
}

// 404 Not Found 文件不存在
{
  "code": 404,
  "msg": "文件不存在",
  "data": null,
  "request_id": "a1b2c3d4-xxxx-xxxx"
}

// 500 Internal Server Error 读取失败
{
  "code": 500,
  "msg": "文件读取失败：权限不足",
  "data": null,
  "request_id": "a1b2c3d4-xxxx-xxxx"
}
```

---

### 2. POST /write

#### 功能说明

创建/覆盖文件并写入内容，自动创建父级目录，写入前自动备份原文件

#### 请求参数

Content-Type: `application/json`

| 参数名   | 位置 | 类型    | 必填 | 说明                     |
| -------- | ---- | ------- | ---- | ------------------------ |
| path     | Body | string  | 是   | 文件相对/绝对路径        |
| content  | Body | string  | 是   | 写入的文件内容           |
| encoding | Body | string  | 否   | 写入编码格式，默认utf-8  |
| backup   | Body | boolean | 否   | 是否备份原文件，默认true |

#### 成功响应 (200 OK)

```json
{
  "code": 0,
  "msg": "文件写入成功",
  "data": {
    "path": "D:\\code\\test.py",
    "abs_path": "D:\\code\\test.py",
    "write_size": 21,
    "encoding": "utf-8",
    "backup_path": "C:\\Users\\xxx\\AppData\\Local\\Temp\\web-agent-backup\\test.py.bak.1"
  },
  "request_id": "a1b2c3d4-xxxx-xxxx"
}
```

#### 失败响应

```json
// 403 Forbidden 非白名单目录
{
  "code": 403,
  "msg": "禁止访问非白名单目录",
  "data": null,
  "request_id": "a1b2c3d4-xxxx-xxxx"
}

// 500 Internal Server Error 写入失败
{
  "code": 500,
  "msg": "文件写入失败：磁盘空间不足",
  "data": null,
  "request_id": "a1b2c3d4-xxxx-xxxx"
}
```

---

### 3. POST /mkdir

#### 功能说明

递归创建文件夹，支持多级目录创建

#### 请求参数

Content-Type: `application/json`

| 参数名 | 位置 | 类型   | 必填 | 说明                |
| ------ | ---- | ------ | ---- | ------------------- |
| path   | Body | string | 是   | 文件夹相对/绝对路径 |

#### 成功响应 (200 OK)

```json
{
  "code": 0,
  "msg": "目录创建成功",
  "data": {
    "path": "D:\\code\\new-project\\src",
    "abs_path": "D:\\code\\new-project\\src",
    "created": true
  },
  "request_id": "a1b2c3d4-xxxx-xxxx"
}
```

#### 失败响应

```json
// 403 Forbidden 非白名单目录
{
  "code": 403,
  "msg": "禁止访问非白名单目录",
  "data": null,
  "request_id": "a1b2c3d4-xxxx-xxxx"
}

// 409 Conflict 路径已存在且为文件
{
  "code": 409,
  "msg": "路径已存在且为文件，无法创建目录",
  "data": null,
  "request_id": "a1b2c3d4-xxxx-xxxx"
}
```

## Deployment & Startup

### 配置文件格式

```ini
# config.ini
[server]
port = 8080
host = 0.0.0.0

[security]
# 白名单目录，多个目录用英文分号分隔
white_list_dirs = D:\code;C:\Users\xxx\Desktop\dev
# 单IP每分钟最大请求数
rate_limit = 600
# 是否开启文件自动备份
enable_backup = true

[log]
# 是否开启控制台日志
enable_console_log = true
# 是否写入日志文件
enable_file_log = false
```

### 启动命令

```bash
# 直接启动（使用默认配置）
python web_agent_file_bridge.py

# 指定配置文件启动
python web_agent_file_bridge.py --config config.ini
```

## Log & Debug Design

- 控制台日志：打印所有请求的方法、路径、响应码、耗时，便于实时排查
- 日志分级：INFO（正常请求）、WARN（非法请求拦截）、ERROR（服务异常）
- 可选文件日志：支持将日志写入本地文件，按天切割，保留7天历史
- 全链路request_id：所有请求与日志绑定唯一request_id，便于问题定位
---