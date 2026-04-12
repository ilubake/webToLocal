## ADDED Requirements

### Requirement: 文件删除功能
系统 SHALL 提供安全删除文件的功能，支持删除前自动备份。

#### Scenario: 成功删除文件
- **WHEN** 用户发送 POST /delete 请求，参数为 path="D:\code\test.py"
- **THEN** 系统 SHALL 删除该文件并返回成功响应

### Requirement: 删除前备份
系统 SHALL 在删除文件前自动备份原文件到临时目录，保留最近3个备份版本。

#### Scenario: 删除文件前自动备份
- **WHEN** 用户删除文件
- **THEN** 系统 SHALL 在删除前将文件复制到备份目录，并在响应中返回备份路径

### Requirement: 备份控制
系统 SHALL 支持通过参数控制是否进行备份，默认开启备份。

#### Scenario: 禁用备份删除
- **WHEN** 用户发送 POST /delete 请求，参数为 backup=false
- **THEN** 系统 SHALL 直接删除文件，不进行备份

### Requirement: 删除目录限制
系统 SHALL 不允许通过删除接口删除目录，只允许删除文件。

#### Scenario: 删除目录被拒绝
- **WHEN** 用户尝试删除目录
- **THEN** 系统 SHALL 返回400错误，提示只能删除文件

### Requirement: 删除安全控制
文件删除 SHALL 遵循白名单目录限制，只允许删除白名单内的文件。

#### Scenario: 删除非白名单文件被拒绝
- **WHEN** 用户尝试删除非白名单目录内的文件
- **THEN** 系统 SHALL 返回403错误，拒绝删除请求

### Requirement: 文件不存在处理
系统 SHALL 正确处理文件不存在的情况，返回明确的错误信息。

#### Scenario: 删除不存在的文件
- **WHEN** 用户删除不存在的文件
- **THEN** 系统 SHALL 返回404错误，提示文件不存在
