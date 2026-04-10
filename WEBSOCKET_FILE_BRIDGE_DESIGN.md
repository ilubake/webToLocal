# WebSocket File Access Bridge Design

## Overview
This document describes a design for enabling web-based agents to securely access the local filesystem through a WebSocket bridge, leveraging the existing MCP (Model Context Protocol) infrastructure in the Claude Code project.

## Problem Statement
Web-based agents (like those in chat interfaces) cannot directly access the local filesystem due to browser security restrictions. We need a secure bridge that allows these agents to perform file operations (read, write, etc.) on behalf of the user.

## Solution Approach
Utilize the existing MCP server infrastructure and add a WebSocket transport option alongside the existing Stdio transport. This allows remote clients to connect via WebSocket and invoke MCP tools for file operations.

## Architecture

```
┌─────────────────────┐    WebSocket    ┌──────────────────┐
│  Web-based Agent    │ ◄──────────────► │ MCP Server       │
│  (Browser/Remote)   │   (Secure)      │  (Local Machine) │
│                     │                 │                  │
│  File Operations    │                 │  File System     │
│  (Read/Write/etc)   │◄───────────────►│  Access          │
└─────────────────────┘                 └──────────────────┘
```

### Components

1. **WebSocket Transport Layer** (Existing)
   - Located in `src/utils/mcpWebSocketTransport.ts`
   - Implements the MCP Transport interface over WebSocket
   - Handles connection establishment, message parsing, and error handling

2. **MCP Server** (Existing)
   - Located in `src/entrypoints/mcp.ts`
   - Exposes all Claude Code tools as MCP tools
   - Currently uses StdioServerTransport

3. **WebSocket MCP Server Extension** (New)
   - A variant of the MCP server that uses WebSocketTransport
   - Can run alongside or instead of the stdio version

4. **Security Layer**
   - Leverages existing MCP tool permission system
   - Inherits all file operation safeguards from Claude Code tools

## Implementation Plan

### Phase 1: Enable WebSocket MCP Server
Modify `src/entrypoints/mcp.ts` to support WebSocket transport:
- Add command-line flag to choose transport type (`--transport ws`)
- Create WebSocket server that accepts connections
- For each connection, create MCP server instance with WebSocketTransport

### Phase 2: Define WebSocket File Access Protocol
Create a simple JSON-based protocol over WebSocket for common file operations:
```
# Client → Server
{
  "type": "file_operation",
  "operation": "read|write|edit|glob|grep",
  "params": { /* tool-specific parameters */ }
}

# Server → Client
{
  "type": "file_operation_result",
  "success": true,
  "result": { /* tool result */ }
}
```

### Phase 3: Security Considerations
- All operations inherit existing MCP tool permissions
- Path validation occurs in the underlying file tools
- No additional security layer needed at bridge level
- Consider adding operation logging/audit trail

### Phase 4: Deployment Options
Option A: Standalone WebSocket MCP Server
- Dedicated server process listening on WS port
- Simplest to implement and reason about

Option B: Integrated with existing Claude Code
- Modify Claude Code to optionally expose MCP over WS
- More complex but avoids separate process

## Recommended Approach: Option A (Standalone)

### Benefits
- Clear separation of concerns
- Can be started/stopped independently
- Doesn't interfere with existing Claude Code usage
- Easier to test and debug

### Implementation Details

1. Create `src/entrypoints/websocketFileBridge.ts`:
   - WebSocket server (using `ws` library)
   - For each connection:
     - Create MCP server instance
     - Wrap in WebSocketTransport
     - Handle MCP message flow

2. Reuse existing MCP tool exposure logic from `mcp.ts`

3. Add proper error handling and connection management

## Interface Example

Web client sends:
```json
{
  "type": "mcp_message",
  "payload": {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
      "name": "FileRead",
      "arguments": {
        "path": "./src/utils/mcpWebSocketTransport.ts"
      }
    }
  }
}
```

Server responds with MCP-formatted result.

## Advantages of This Approach

1. **Leverages Existing Infrastructure**: Reuses all MCP tool definitions, permissions, and logic
2. **Security**: Inherits Claude Code's robust file access controls
3. **Extensibility**: Automatically supports all MCP tools, not just file operations
4. **Maintainability**: Changes to file tools automatically available via bridge
5. **Standards-Based**: Uses MCP, a growing standard for tool access

## Next Steps
1. Examine existing MCP server implementation in detail
2. Create WebSocket-enabled MCP server variant
3. Implement connection management and message forwarding
4. Test with simple file operations
5. Document usage for web agent developers