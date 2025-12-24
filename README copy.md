# HelloWorld MCP 服务器

这是一个使用 Python 的 `FastMCP` 框架实现的简单 MCP 服务器。

## 功能

- 提供一个 `say_hello` 工具，本地输出并返回 `"helloworld"`。

## 安装步骤

1. 安装依赖：
   ```bash
   pip install mcp
   ```

2. 运行服务器 (SSE 模式)：
   ```bash
   python server.py
   ```
   服务器默认将运行在 `http://localhost:8000`。

3. 配置 MCP SuperAssistant：
   在客户端中添加 SSE 服务器，URL 为：`http://localhost:8000/sse`

3. (可选) 使用 MCP 调试工具 (mcp inspector) 进行测试：
   ```bash
   npx @modelcontextprotocol/inspector python server.py
   ```

<!-- npx @srbhptl39/mcp-superassistant-proxy@latest --config ./config.json -->
