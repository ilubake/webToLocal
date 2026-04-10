## Why

Web-based Claude agents (such as those in chat interfaces like qianwen or deepseek) cannot directly access the local filesystem due to browser security restrictions. This prevents them from performing useful file operations like reading project files, writing code, or modifying configuration. We need a secure bridge that enables these remote agents to safely interact with the local filesystem on behalf of the user.

## What Changes

- Create a WebSocket-enabled MCP server that exposes Claude Code's file operation tools (FileRead, FileWrite, FileEdit, etc.) to remote clients
- Implement a standalone WebSocket server that can be started independently of the main Claude Code application
- Leverage existing MCP infrastructure and tool permission systems to maintain security
- Provide a simple JSON-based protocol over WebSocket for common file operations

## Capabilities

### New Capabilities
- `remote-file-access`: Provides secure file system access for web-based agents via WebSocket bridge, enabling read/write/edit operations on local files through the existing MCP tool framework

### Modified Capabilities
- None

## Impact

- Adds new entrypoint for WebSocket MCP server (`src/entrypoints/websocketFileBridge.ts`)
- Modifies existing MCP server to optionally support WebSocket transport (if choosing integrated approach)
- Uses existing file operation tools and their permission systems, so no changes needed to core file logic
- Introduces new WebSocket dependency (ws library) for the bridge service