# Proposal: Web Agent Prompt Guide and Extended Tools
版本: v1.0
创建时间: 2026-04-12
变更归属: web-agent-prompt-guide-and-tools

## Why

网页端AI Agent（DeepSeek/通义千问/豆包/ChatGPT等）在使用Web Agent Local File Bridge时缺乏清晰的prompt使用指南，导致用户难以快速上手。同时，现有工具集（read/write/mkdir）功能相对基础，无法满足更复杂的开发场景需求，如文件搜索、目录列表等常用操作。

## What Changes

- 新增一份完整的Markdown格式prompt使用说明书，为用户提供清晰的使用指南
- 扩展API工具集，新增以下功能：
  - 文件搜索功能：支持按文件名/扩展名/内容搜索
  - 目录列表功能：列出指定目录下的文件和子目录
  - 文件删除功能：安全删除文件（可选备份）
  - 文件信息查询：获取文件大小、修改时间等元数据
- 更新服务器代码，实现新增的API接口
- 完善错误处理和响应格式，保持与现有API一致

## Capabilities

### New Capabilities
- `prompt-guide`: 为网页端AI Agent提供完整的prompt使用说明书，涵盖所有API的使用方法、参数说明、示例和最佳实践
- `file-search`: 实现文件搜索功能，支持按文件名、扩展名、文件内容等多种搜索模式
- `directory-list`: 实现目录列表功能，列出指定目录下的所有文件和子目录，支持递归和过滤
- `file-delete`: 实现安全文件删除功能，支持删除前备份
- `file-info`: 实现文件信息查询功能，获取文件大小、创建/修改时间、类型等元数据

### Modified Capabilities
- `remote-file-access`: 扩展现有API能力，保持原有接口兼容性的同时，增加新的工具接口

## Impact

- **代码影响**: 需要修改 `web_agent_file_bridge.py` 主文件，新增5个API接口
- **API影响**: 新增5个REST API端点，保持现有API（/read, /write, /mkdir）完全兼容
- **文档影响**: 新增 `PROMPT_GUIDE.md` 使用说明书文档
- **安全影响**: 新增功能需要经过相同的安全审查，确保白名单机制和路径防护继续有效
- **用户体验**: 用户可以更快速地理解和使用系统，功能更加完善
