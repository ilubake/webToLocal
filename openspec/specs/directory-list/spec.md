## ADDED Requirements

### Requirement: 目录列表功能
系统 SHALL 提供列出指定目录下所有文件和子目录的功能。

#### Scenario: 列出目录内容
- **WHEN** 用户发送 GET /list 请求，参数为 path="D:\code\project"
- **THEN** 系统 SHALL 返回该目录下所有文件和子目录的列表

### Requirement: 递归目录列表
系统 SHALL 支持递归列出目录内容，可配置递归深度。

#### Scenario: 递归列出目录内容
- **WHEN** 用户发送 GET /list 请求，参数为 path="D:\code", recursive=true
- **THEN** 系统 SHALL 返回目录及其所有子目录的文件和文件夹列表

### Requirement: 目录列表过滤
系统 SHALL 支持按文件名模式过滤目录列表结果。

#### Scenario: 按模式过滤目录列表
- **WHEN** 用户发送 GET /list 请求，参数为 path="D:\code", pattern="*.py"
- **THEN** 系统 SHALL 只返回匹配模式的文件和目录

### Requirement: 目录信息包含
目录列表响应 SHALL 包含文件/目录名称、类型（file/directory）、大小（仅文件）、修改时间。

#### Scenario: 目录信息完整
- **WHEN** 用户请求目录列表
- **THEN** 每个结果项 SHALL 包含 name, type, size（文件）, modified_time 字段

### Requirement: 递归深度限制
系统 SHALL 支持限制递归深度，防止无限递归，默认最大深度为10。

#### Scenario: 递归深度限制生效
- **WHEN** 用户请求递归列表，目录深度超过max_depth
- **THEN** 系统 SHALL 只返回到指定深度的内容

### Requirement: 目录列表安全控制
目录列表 SHALL 遵循白名单目录限制，只允许列出白名单内的目录。

#### Scenario: 列出非白名单目录被拒绝
- **WHEN** 用户请求列出的路径包含非白名单目录
- **THEN** 系统 SHALL 返回403错误，拒绝列表请求
