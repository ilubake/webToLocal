## ADDED Requirements

### Requirement: 文件信息查询功能
系统 SHALL 提供查询文件元数据信息的功能。

#### Scenario: 成功查询文件信息
- **WHEN** 用户发送 GET /info 请求，参数为 path="D:\code\test.py"
- **THEN** 系统 SHALL 返回该文件的元数据信息

### Requirement: 文件大小信息
系统 SHALL 返回文件的字节大小。

#### Scenario: 返回文件大小
- **WHEN** 用户查询文件信息
- **THEN** 响应 SHALL 包含 file_size 字段，单位为字节

### Requirement: 文件时间信息
系统 SHALL 返回文件的创建时间、修改时间和访问时间。

#### Scenario: 返回文件时间信息
- **WHEN** 用户查询文件信息
- **THEN** 响应 SHALL 包含 created_time, modified_time, accessed_time 字段

### Requirement: 文件类型信息
系统 SHALL 返回文件的类型（文件或目录）和扩展名。

#### Scenario: 返回文件类型信息
- **WHEN** 用户查询文件信息
- **THEN** 响应 SHALL 包含 type（file/directory）和 extension（如 .py）字段

### Requirement: 目录信息查询
系统 SHALL 支持查询目录的元数据信息。

#### Scenario: 查询目录信息
- **WHEN** 用户查询目录信息
- **THEN** 系统 SHALL 返回目录的创建时间、修改时间等信息，file_size 为0或null

### Requirement: 文件信息安全控制
文件信息查询 SHALL 遵循白名单目录限制，只允许查询白名单内的文件信息。

#### Scenario: 查询非白名单文件被拒绝
- **WHEN** 用户查询非白名单目录内的文件信息
- **THEN** 系统 SHALL 返回403错误，拒绝查询请求

### Requirement: 路径不存在处理
系统 SHALL 正确处理路径不存在的情况，返回明确的错误信息。

#### Scenario: 查询不存在的路径
- **WHEN** 用户查询不存在的路径
- **THEN** 系统 SHALL 返回404错误，提示路径不存在
