## ADDED Requirements

### Requirement: 文件名搜索
系统 SHALL 支持按文件名搜索文件，支持通配符模式（如*.py, test_*.js）。

#### Scenario: 按通配符搜索文件
- **WHEN** 用户发送 GET /search 请求，参数为 name_pattern="*.py"
- **THEN** 系统 SHALL 返回白名单目录内所有.py文件的完整路径列表

### Requirement: 文件扩展名搜索
系统 SHALL 支持按文件扩展名搜索文件。

#### Scenario: 按扩展名搜索文件
- **WHEN** 用户发送 GET /search 请求，参数为 extension="js"
- **THEN** 系统 SHALL 返回白名单目录内所有.js文件的完整路径列表

### Requirement: 文件内容搜索
系统 SHALL 支持在文件内容中搜索指定文本，支持正则表达式模式。

#### Scenario: 按内容搜索文件
- **WHEN** 用户发送 GET /search 请求，参数为 content_pattern="import.*from"
- **THEN** 系统 SHALL 返回包含匹配内容的文件路径和匹配行号

### Requirement: 搜索结果限制
系统 SHALL 支持限制搜索结果数量，防止大目录搜索导致性能问题，默认最多返回100个结果。

#### Scenario: 搜索结果数量限制
- **WHEN** 搜索匹配的文件超过限制数量
- **THEN** 系统 SHALL 只返回前N个结果（N为limit参数值）

### Requirement: 搜索安全控制
文件搜索 SHALL 遵循白名单目录限制，只搜索白名单内的文件，不允许访问非白名单目录。

#### Scenario: 搜索非白名单目录被拒绝
- **WHEN** 用户搜索的路径包含非白名单目录
- **THEN** 系统 SHALL 返回403错误，拒绝搜索请求

### Requirement: 搜索响应格式
搜索接口 SHALL 返回统一的JSON响应格式，包含文件路径、匹配类型、匹配内容（如适用）。

#### Scenario: 搜索响应格式正确
- **WHEN** 搜索成功完成
- **THEN** 响应 SHALL 包含 code: 0, msg: "success", data: {results: [...]}
