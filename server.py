from mcp.server.fastmcp import FastMCP
import datetime

# 1️⃣ 初始化 MCP 服务器并给出名称
mcp = FastMCP("BasicSSEServer")

# 2️⃣ 定义可被调用的工具
@mcp.tool()
def get_time() -> str:
    """返回服务器当前时间"""
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

@mcp.tool()
def greet(name: str) -> str:
    """简单打招呼"""
    return f"Hello, {name}!"

# 3️⃣ 启动 SSE 传输服务
if __name__ == "__main__":
    mcp.run(transport="stdio")
