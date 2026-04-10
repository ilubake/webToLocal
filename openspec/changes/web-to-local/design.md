## Context

Web-based Claude agents operating in browser environments (like chat interfaces) are sandboxed and cannot access the local filesystem due to security restrictions. Users often want these agents to help with local development tasks like reading source code, writing files, or modifying configuration, but are blocked by this limitation.

The Claude Code project already has a mature tool system with fine-grained permission controls and an MCP (Model Context Protocol) server that exposes these tools. The MCP server currently uses StdioServerTransport for local communication, but the SDK also supports WebSocketTransport.

## Goals / Non-Goals

**Goals:**
- Enable web-based Claude agents to securely perform file operations (read, write, edit) on the local filesystem
- Reuse existing Claude Code tool permission systems and security measures
- Provide a standalone service that can be started/stopped independently
- Support all MCP tools, not just file operations, for extensibility
- Maintain compatibility with existing Claude Code usage

**Non-Goals:**
- Modifying the core Claude Code application to always run WebSocket server
- Creating a new permission system (will reuse existing one)
- Supporting other transport methods beyond WebSocket for this initial implementation
- Handling complex real-time collaboration features (beyond basic file access)

## Decisions

### Architecture Choice: Standalone WebSocket MCP Server
**Choice:** Create a separate WebSocket server process that hosts an MCP server instance
**Why:**
- Clear separation of concerns - bridge service doesn't interfere with main Claude Code
- Can be started/stopped independently based on user needs
- Easier to test, debug, and version separately
- Doesn't require modifying existing Claude Code entrypoints
- Users can run bridge only when needed for remote agent access

### Transport Layer: Reuse Existing WebSocketTransport
**Choice:** Use the existing `mcpWebSocketTransport.ts` implementation rather than building from scratch
**Why:**
- Already implements the MCP Transport interface correctly
- Handles WebSocket connection lifecycle, message parsing, and error handling
- Tested and maintained as part of the codebase
- Reduces implementation effort and potential bugs

### Tool Exposure: Full MCP Tool Set
**Choice:** Expose all available MCP tools through the bridge, not just file operations
**Why:**
- Maximizes utility - remote agents can use any Claude Code tool (Bash, Grep, etc.)
- Consistent with MCP philosophy of tool discovery
- No additional effort required - getTools() already returns all tools
- Future-proof as new tools are added

### Security Approach: Inherit MCP Tool Permissions
**Choice:** Rely entirely on existing MCP tool permission system rather than adding new layer
**Why:**
- FileReadTool, FileWriteTool, etc. already have robust permission checking
- Path validation, symlink handling, binary file restrictions are already implemented
- Adding another layer would complicate maintenance without clear benefit
- Permissions are checked at tool invocation time, which is the right place

### Deployment: Explicit User-initiated Service
**Choice:** Bridge service must be explicitly started by user (not automatic)
**Why:**
- Clear security boundary - user knows when remote file access is enabled
- Avoids background services consuming resources unintentionally
- Simple mental model: start bridge when needed, stop when done
- Aligns with principle of least privilege

## Risks / Trade-offs

[Connection Security] → WebSocket connections are not encrypted by default. Mitigation: Recommend users run bridge on localhost only or use secure tunneling (SSH, etc.) for remote access.

[Resource Consumption] → Each WebSocket connection maintains an MCP server instance. Mitigation: Limit concurrent connections, implement connection timeouts, monitor memory usage.

[Permission Complexity] → Remote agents might inherit overly permissive settings. Mitigation: Document that bridge uses same permission context as local Claude Code; advise users to review permissions before enabling bridge.

[Protocol Lock-in] → Custom JSON-over-WebSocket could diverge from standards. Mitigation: Keep protocol simple and aligned with MCP message format where possible; document clearly.

## Open Questions

1. Should the bridge service support command-line arguments to configure:
   - Port to listen on
   - Working directory (different from where bridge is started)
   - Specific tool permissions override
   - Logging level

2. How should the bridge handle graceful shutdown when there are active file operations?

3. Should we implement any form of authentication or token-based access control for the WebSocket connection, or rely solely on network-level security (localhost only)?