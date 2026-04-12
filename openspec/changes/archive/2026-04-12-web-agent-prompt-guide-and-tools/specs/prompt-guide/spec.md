## ADDED Requirements

### Requirement: Prompt使用说明书完整性
系统 SHALL 提供一份完整的Markdown格式prompt使用说明书，包含所有API接口的详细说明、参数定义、使用示例和最佳实践。

#### Scenario: 说明书包含所有API文档
- **WHEN** 用户查看PROMPT_GUIDE.md
- **THEN** 文档 SHALL 包含所有API接口（/read, /write, /mkdir, /search, /list, /delete, /info）的完整说明

### Requirement: API说明结构
每个API接口的说明 SHALL 包含以下结构：功能说明、请求方法、URL路径、请求参数（表格形式）、成功响应示例、失败响应示例、使用注意事项。

#### Scenario: API说明结构完整
- **WHEN** 查看任意API的文档
- **THEN** 文档 SHALL 包含功能说明、请求方法、URL路径、请求参数、响应示例、注意事项

### Requirement: 示例代码可用性
说明书 SHALL 提供可直接复制使用的完整HTTP请求/响应示例，所有示例使用Markdown代码块格式，包含实际的请求和响应内容。

#### Scenario: 示例代码可直接使用
- **WHEN** 用户复制示例代码
- **THEN** 代码 SHALL 可直接在浏览器控制台或API测试工具中执行

### Requirement: Agent友好格式
说明书格式 SHALL 便于AI Agent理解和生成，使用清晰的标题层级、简洁的描述、标准化的示例格式。

#### Scenario: Agent可理解文档内容
- **WHEN** AI Agent阅读PROMPT_GUIDE.md
- **THEN** Agent SHALL 能够理解每个API的用途和使用方法

### Requirement: 快速开始指南
说明书 SHALL 提供快速开始指南，帮助用户在5分钟内完成基本功能的测试。

#### Scenario: 快速开始指南可用
- **WHEN** 用户按照快速开始指南操作
- **THEN** 用户 SHALL 能够成功调用至少一个API并获取正确响应
