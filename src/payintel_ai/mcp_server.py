"""PayIntel MCP server: exposes PayIntel's READ tools over the Model Context Protocol.

Any MCP host (Claude Desktop, Claude Code, an IDE, another agent) can connect and use
these tools, without custom integration code. MCP standardises the connection:
N hosts + M tool servers instead of N x M one-off integrations (like an ESB adapter).

Run (stdio transport, which is what desktop hosts launch):
  uv run python -m payintel_ai.mcp_server

Claude Desktop config (claude_desktop_config.json), adjust the path:
  {"mcpServers": {"payintel": {"command": "uv",
    "args": ["--directory", "/Users/<you>/code/payintel-ai", "run", "python", "-m", "payintel_ai.mcp_server"]}}}

Only READ tools are exposed. Write actions (recalls) need human approval inside the
PayIntel agent, so they are deliberately NOT published over MCP.
"""

from mcp.server.mcpserver import MCPServer

from payintel_ai.agent import tools

server = MCPServer(
    name="payintel",
    instructions="Read-only payment investigation tools for a synthetic bank: transactions, "
    "clearing status, and a knowledge base of runbooks, policies and incident reports.",
)


@server.tool()
def get_transaction(transaction_id: str) -> str:
    """Look up one payment by ID (format TX1234): amount, currency, status, error code."""
    return tools.get_transaction.invoke({"transaction_id": transaction_id})


@server.tool()
def list_failed_transactions() -> str:
    """List all failed payments with their error codes."""
    return tools.list_failed_transactions.invoke({})


@server.tool()
def check_clearing_status(transaction_id: str) -> str:
    """Get a payment's real status from the clearing system (ACSC, PDNG, RJCT)."""
    return tools.check_clearing_status.invoke({"transaction_id": transaction_id})


@server.tool()
def search_knowledge_base(question: str) -> str:
    """Search runbooks, policies, the ISO 20022 guide and incident postmortems."""
    return tools.search_knowledge_base.invoke({"question": question})


@server.tool()
def explore_knowledge_graph(entity: str) -> str:
    """What an error code, transaction, message type or incident is connected to."""
    return tools.explore_knowledge_graph.invoke({"entity": entity})


@server.resource("payintel://runbook/error-codes")
def error_code_runbook() -> str:
    """The full error-code runbook as a readable resource."""
    from pathlib import Path

    return Path("data/kb/error_code_runbook.md").read_text(encoding="utf-8")


if __name__ == "__main__":
    server.run("stdio")
