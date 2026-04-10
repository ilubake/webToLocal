## ADDED Requirements

### Requirement: WebSocket MCP Server for Remote File Access
The system SHALL provide a WebSocket-enabled MCP server that exposes Claude Code's file operation tools to remote clients.

#### Scenario: WebSocket Server Startup
- **WHEN** the WebSocket file bridge service is started
- **THEN** the system SHALL listen for incoming WebSocket connections on the configured port
- **AND** for each connection, the system SHALL create an MCP server instance with WebSocketTransport
- **AND** the system SHALL expose all available MCP tools through the connection

#### Scenario: File Read Operation
- **WHEN** a remote client sends a valid MCP tools/call request for FileRead via WebSocket
- **AND** the request includes a valid file path within permitted directories
- **THEN** the system SHALL execute the FileRead tool with the provided parameters
- **AND** the system SHALL return the tool result to the client via WebSocket
- **AND** the system SHALL apply all existing FileReadTool permission checks and security validations

#### Scenario: File Write Operation
- **WHEN** a remote client sends a valid MCP tools/call request for FileWrite via WebSocket
- **AND** the request includes a valid file path and content
- **AND** the file has been read previously (staleness check passes)
- **THEN** the system SHALL execute the FileWrite tool with the provided parameters
- **AND** the system SHALL return the tool result to the client via WebSocket
- **AND** the system SHALL apply all existing FileWriteTool permission checks and security validations

#### Scenario: File Edit Operation
- **WHEN** a remote client sends a valid MCP tools/call request for FileEdit via WebSocket
- **AND** the request includes valid file path, old string, and new string
- **AND** the file has been read previously (staleness check passes)
- **THEN** the system SHALL execute the FileEdit tool with the provided parameters
- **AND** the system SHALL return the tool result to the client via WebSocket
- **AND** the system SHALL apply all existing FileEditTool permission checks and security validations

#### Scenario: Tool Permission Enforcement
- **WHEN** a remote client attempts to invoke any MCP tool via WebSocket
- **AND** the tool invocation would violate the user's permission settings
- **THEN** the system SHALL reject the tool call with an appropriate error message
- **AND** the system SHALL NOT perform the requested operation
- **AND** the error SHALL be returned to the client via WebSocket

#### Scenario: Unsupported Tool Handling
- **WHEN** a remote client requests an MCP tool that is not available or not enabled
- **THEN** the system SHALL return an error indicating the tool was not found
- **AND** the system SHALL NOT execute any operation