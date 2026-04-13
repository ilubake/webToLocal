# Web Agent Local File Bridge - Prompt使用说明书

版本: v2.0
更新时间: 2026-04-12

## 目录

1. [快速开始](#快速开始)
2. [API接口说明](#api接口说明)
   - [GET /read - 读取文件](#get-read---读取文件)
   - [POST /write - 写入文件](#post-write---写入文件)
   - [POST /mkdir - 创建目录](#post-mkdir---创建目录)
   - [GET /search - 搜索文件](#get-search---搜索文件)
   - [GET /list - 列出目录](#get-list---列出目录)
   - [POST /delete - 删除文件](#post-delete---删除文件)
   - [GET /info - 查询文件信息](#get-info---查询文件信息)
3. [最佳实践和安全建议](#最佳实践和安全建议)
4. [常见问题解答](#常见问题解答)

---

## 快速开始

### 1. 启动服务

在命令行中运行：

```bash
python web_agent_file_bridge.py
```

或指定配置文件：

```bash
python web_agent_file_bridge.py --config config.ini
```

### 2. 配置白名单目录

在 `config.ini` 中配置白名单目录：

```ini
[security]
white_list_dirs = D:\code;C:\Users\YourName\Desktop\dev
```

### 3. 测试连接

在浏览器控制台中运行：

```javascript
fetch('http://localhost:8080/health', {
  method: 'GET',
  headers: { 'X-Requested-With': 'XMLHttpRequest' }
}).then(r => r.json()).then(console.log);
```

成功响应示例：

```json
{
  "code": 0,
  "msg": "服务正常",
  "data": { "status": "ok" },
  "request_id": "abc-123-def"
}
```

### 4. 读取文件

```javascript
fetch('http://localhost:8080/read?path=D:\\code\\test.py', {
  method: 'GET',
  headers: { 'X-Requested-With': 'XMLHttpRequest' }
}).then(r => r.json()).then(console.log);
```

---

## API接口说明

### GET /read - 读取文件

#### 功能说明

读取白名单目录内的文件内容，自动识别文件编码。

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
```

#### 使用示例

```javascript
// 读取Python文件
const response = await fetch('http://localhost:8080/read?path=D:\\code\\test.py', {
  method: 'GET',
  headers: { 'X-Requested-With': 'XMLHttpRequest' }
});
const data = await response.json();
console.log(data.data.content);
```

#### 注意事项

- 路径必须使用双反斜杠或正斜杠转义
- 支持的编码：UTF-8, GBK, GB2312, GB18030, ASCII, Latin-1
- 文件大小建议不超过10MB

---

### POST /write - 写入文件

#### 功能说明

创建/覆盖文件并写入内容，自动创建父级目录，写入前自动备份原文件。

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
    "backup_path": "C:\\Users\\...\\web-agent-backup\\test.py.bak.20260412_143000"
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
```

#### 使用示例

```javascript
const response = await fetch('http://localhost:8080/write', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'X-Requested-With': 'XMLHttpRequest'
  },
  body: JSON.stringify({
    path: 'D:\\code\\test.py',
    content: 'print("hello world")',
    encoding: 'utf-8',
    backup: true
  })
});
const data = await response.json();
```

#### 注意事项

- 写入前会自动备份原文件，保留最近3个版本
- 父目录不存在时会自动创建
- 大文件建议分批写入

---

### POST /mkdir - 创建目录

#### 功能说明

递归创建文件夹，支持多级目录创建。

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
// 409 Conflict 路径已存在且为文件
{
  "code": 409,
  "msg": "路径已存在且为文件，无法创建目录",
  "data": null,
  "request_id": "a1b2c3d4-xxxx-xxxx"
}
```

#### 使用示例

```javascript
const response = await fetch('http://localhost:8080/mkdir', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'X-Requested-With': 'XMLHttpRequest'
  },
  body: JSON.stringify({
    path: 'D:\\code\\new-project\\src'
  })
});
const data = await response.json();
```

#### 注意事项

- 如果目录已存在，返回成功但 `created` 为 false
- 支持递归创建多级目录
- 需要父目录的写入权限

---

### GET /search - 搜索文件

#### 功能说明

在白名单目录内搜索文件，支持按文件名、扩展名、文件内容搜索。

#### 请求参数

| 参数名          | 位置  | 类型    | 必填 | 说明                                    |
| --------------- | ----- | ------- | ---- | --------------------------------------- |
| path            | Query | string  | 是   | 搜索的目录路径                          |
| name_pattern    | Query | string  | 否   | 文件名通配符模式，如 `*.py`, `test_*.js` |
| extension       | Query | string  | 否   | 文件扩展名，如 `py`, `js`              |
| content_pattern | Query | string  | 否   | 文件内容搜索模式（支持正则表达式）       |
| limit           | Query | integer | 否   | 返回结果数量限制，默认100               |

#### 成功响应 (200 OK)

```json
{
  "code": 0,
  "msg": "搜索成功",
  "data": {
    "path": "D:\\code",
    "abs_path": "D:\\code",
    "count": 5,
    "results": [
      {
        "path": "D:\\code\\test1.py",
        "relative_path": "test1.py",
        "name": "test1.py",
        "size": 1024
      },
      {
        "path": "D:\\code\\test2.py",
        "relative_path": "test2.py",
        "name": "test2.py",
        "size": 2048
      }
    ]
  },
  "request_id": "a1b2c3d4-xxxx-xxxx"
}
```

#### 使用示例

```javascript
// 搜索所有Python文件
const response = await fetch('http://localhost:8080/search?path=D:\\code&name_pattern=*.py', {
  method: 'GET',
  headers: { 'X-Requested-With': 'XMLHttpRequest' }
});
const data = await response.json();

// 搜索包含特定内容的文件
const response2 = await fetch('http://localhost:8080/search?path=D:\\code&content_pattern=import.*from', {
  method: 'GET',
  headers: { 'X-Requested-With': 'XMLHttpRequest' }
});
const data2 = await response2.json();
```

#### 注意事项

- 内容搜索会读取文件内容，大文件会影响性能
- 默认最多返回100个结果
- 支持正则表达式模式匹配

---

### GET /list - 列出目录

#### 功能说明

列出指定目录下的文件和子目录，支持递归和过滤。

#### 请求参数

| 参数名    | 位置  | 类型    | 必填 | 说明                             |
| --------- | ----- | ------- | ---- | -------------------------------- |
| path      | Query | string  | 是   | 目录路径                         |
| recursive | Query | boolean | 否   | 是否递归列出子目录，默认false    |
| max_depth | Query | integer | 否   | 递归最大深度，默认10            |
| pattern   | Query | string  | 否   | 文件名过滤模式，如 `*.py`       |

#### 成功响应 (200 OK)

```json
{
  "code": 0,
  "msg": "列表获取成功",
  "data": {
    "path": "D:\\code",
    "abs_path": "D:\\code",
    "count": 3,
    "results": [
      {
        "name": "test.py",
        "path": "D:\\code\\test.py",
        "relative_path": "test.py",
        "type": "file",
        "size": 1024,
        "modified_time": "2026-04-12T14:30:00",
        "depth": 0
      },
      {
        "name": "src",
        "path": "D:\\code\\src",
        "relative_path": "src",
        "type": "directory",
        "size": 0,
        "modified_time": "2026-04-12T10:00:00",
        "depth": 0
      }
    ]
  },
  "request_id": "a1b2c3d4-xxxx-xxxx"
}
```

#### 使用示例

```javascript
// 列出当前目录
const response = await fetch('http://localhost:8080/list?path=D:\\code', {
  method: 'GET',
  headers: { 'X-Requested-With': 'XMLHttpRequest' }
});
const data = await response.json();

// 递归列出所有Python文件
const response2 = await fetch('http://localhost:8080/list?path=D:\\code&recursive=true&pattern=*.py', {
  method: 'GET',
  headers: { 'X-Requested-With': 'XMLHttpRequest' }
});
const data2 = await response2.json();
```

#### 注意事项

- 递归深度默认为10，可根据需要调整
- 大目录递归可能影响性能
- 需要目录的读取权限

---

### POST /delete - 删除文件

#### 功能说明

删除指定文件，支持删除前备份。

#### 请求参数

Content-Type: `application/json`

| 参数名 | 位置 | 类型    | 必填 | 说明                   |
| ------ | ---- | ------- | ---- | ---------------------- |
| path   | Body | string  | 是   | 文件路径               |
| backup | Body | boolean | 否   | 是否备份，默认true |

#### 成功响应 (200 OK)

```json
{
  "code": 0,
  "msg": "文件删除成功",
  "data": {
    "path": "D:\\code\\test.py",
    "abs_path": "D:\\code\\test.py",
    "deleted": true,
    "backup_path": "C:\\Users\\...\\web-agent-backup\\test.py.bak.20260412_143000"
  },
  "request_id": "a1b2c3d4-xxxx-xxxx"
}
```

#### 失败响应

```json
// 400 Bad Request 不允许删除目录
{
  "code": 400,
  "msg": "不允许删除目录",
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
```

#### 使用示例

```javascript
const response = await fetch('http://localhost:8080/delete', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'X-Requested-With': 'XMLHttpRequest'
  },
  body: JSON.stringify({
    path: 'D:\\code\\test.py',
    backup: true
  })
});
const data = await response.json();
```

#### 注意事项

- 不允许删除目录，只支持删除文件
- 删除前默认会备份，备份文件保存在临时目录
- 备份文件保留最近3个版本

---

### GET /info - 查询文件信息

#### 功能说明

获取文件或目录的元数据信息，包括大小、时间等。

#### 请求参数

| 参数名 | 位置  | 类型   | 必填 | 说明     |
| ------ | ----- | ------ | ---- | -------- |
| path   | Query | string | 是   | 文件路径 |

#### 成功响应 (200 OK)

```json
{
  "code": 0,
  "msg": "信息获取成功",
  "data": {
    "path": "D:\\code\\test.py",
    "abs_path": "D:\\code\\test.py",
    "name": "test.py",
    "type": "file",
    "extension": ".py",
    "size": 1024,
    "created_time": "2026-04-12T10:00:00",
    "modified_time": "2026-04-12T14:30:00",
    "accessed_time": "2026-04-12T14:35:00"
  },
  "request_id": "a1b2c3d4-xxxx-xxxx"
}
```

#### 失败响应

```json
// 404 Not Found 路径不存在
{
  "code": 404,
  "msg": "路径不存在",
  "data": null,
  "request_id": "a1b2c3d4-xxxx-xxxx"
}
```

#### 使用示例

```javascript
const response = await fetch('http://localhost:8080/info?path=D:\\code\\test.py', {
  method: 'GET',
  headers: { 'X-Requested-With': 'XMLHttpRequest' }
});
const data = await response.json();
console.log('文件大小:', data.data.size, '字节');
```

#### 注意事项

- 目录的大小显示为0
- 时间格式为ISO 8601标准
- 需要路径的读取权限

---

## 最佳实践和安全建议

### 使用建议

1. **合理使用白名单目录**
   - 只配置需要访问的工作目录
   - 不要配置系统目录（如 C:\Windows）

2. **善用搜索功能**
   - 使用通配符快速定位文件（`*.py`, `test_*.js`）
   - 内容搜索时尽量缩小搜索范围

3. **文件操作前确认**
   - 使用 `/info` 接口确认文件信息
   - 重要操作前先备份

4. **性能优化**
   - 大目录使用 `/list` 时限制递归深度
   - 避免频繁搜索大文件内容

### 安全建议

1. **不要暴露公网**
   - 服务仅在内网使用
   - 使用防火墙限制端口访问

2. **定期清理备份**
   - 备份文件占用磁盘空间
   - 定期清理临时备份目录

3. **监控日志**
   - 定期查看访问日志
   - 发现异常访问及时处理

4. **权限控制**
   - 使用最小权限原则
   - 不要以管理员身份运行

---

## 常见问题解答

### Q1: 如何获取服务器的IP地址？

A: 服务启动时会显示所有可用IP地址，格式如：
```
可用访问地址:
  - http://localhost:8080
  - http://127.0.0.1:8080
  - http://192.168.1.100:8080
```

### Q2: 提示"禁止访问非白名单目录"怎么办？

A: 检查 `config.ini` 中的白名单配置：
```ini
[security]
white_list_dirs = D:\code;C:\Users\YourName\Desktop
```

### Q3: 如何恢复被删除的文件？

A: 删除操作默认会备份，备份文件位置：
- Windows: `%TEMP%\web-agent-backup\`
- 备份文件命名格式: `原文件名.bak.YYYYMMDD_HHMMSS`

### Q4: 文件内容出现乱码怎么办？

A: 尝试指定编码参数：
```javascript
fetch('http://localhost:8080/read?path=...&encoding=gbk')
```

### Q5: 请求被限流怎么办？

A: 默认每IP每分钟最多600次请求，如需调整：
```ini
[security]
rate_limit = 1200
```

### Q6: 如何在不同AI Agent中使用？
首先获取公网ip:cpolar http 192.168.10.162:8080
A: 提供给AI Agent的prompt示例：
```
你是一个编程助手。你可以通过以下API访问我的本地文件系统：

  **Base URL:** https://1c2e75ea.r10.vip.cpolar.cn/

  **可用的API接口：**

  1. **GET /read** - 读取文件
     - 参数：path (文件路径)
     - 示例：GET /read?path=D:\code\test.py

  2. **POST /write** - 写入文件
     - 参数：path, content, encoding(可选)
     - 示例：POST /write {"path": "D:\code\new.py", "content": "print('hello')"}

  3. **POST /mkdir** - 创建目录
     - 参数：path
     - 示例：POST /mkdir {"path": "D:\code\newdir"}

  4. **GET /search** - 搜索文件
     - 参数：path, name_pattern(可选), extension(可选), content_pattern(可选), limit(可选)
     - 示例：GET /search?path=D:\code&name_pattern=*.py

  5. **GET /list** - 列出目录
     - 参数：path, recursive(可选), max_depth(可选), pattern(可选)
     - 示例：GET /list?path=D:\code

  6. **POST /delete** - 删除文件
     - 参数：path, backup(可选)
     - 示例：POST /delete {"path": "D:\code\old.py"}

  7. **GET /info** - 查询文件信息
     - 参数：path
     - 示例：GET /info?path=D:\code\test.py

  **重要提醒：**
  - 所有请求必须添加 header: X-Requested-With: XMLHttpRequest
  - Content-Type: application/json (POST请求)
  - 所有路径必须在白名单目录内

  请帮我使用这些API来操作文件。我的白名单目录是：D:\WORK\webToLocal\webToLocal
```

---

**如有问题或建议，请访问项目仓库提交Issue。**
