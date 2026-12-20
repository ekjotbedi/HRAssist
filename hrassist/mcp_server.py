"""Gives AI apps the same answers through the Model Context Protocol (MCP)."""

from mcp.server.mcpserver import MCPServer

from hrassist.api import assistant
from hrassist.reports import department_report

server = MCPServer("HRAssist")


@server.tool()
def ask_hr_policy(question: str) -> dict:
    """Answer a question about HR policy and name the policy section used."""
    return assistant().ask(question).as_dict()


@server.tool()
def search_hr_policies(question: str, count: int = 3) -> list[dict]:
    """Find the policy sections closest to a question, best match first."""
    found = assistant().search.find(question, min(max(count, 1), 5))
    return [{"source": p.source, "body": p.body, "score": round(p.score, 3)} for p in found]


@server.tool()
def leave_by_department() -> list[dict]:
    """Average vacation and sick days for each department. Departments under 5 people are left out."""
    return department_report()


if __name__ == "__main__":
    server.run()
