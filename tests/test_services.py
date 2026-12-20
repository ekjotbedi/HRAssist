import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import httpx
import pytest
from fastapi.testclient import TestClient
from mcp import Client

from hrassist import api, llm
from hrassist.api import app
from hrassist.assistant import Assistant
from hrassist.mcp_server import server

client = TestClient(app)


def test_api_answers_with_a_source():
    body = client.post("/api/ask", json={"question": "How much is covered for new glasses?"}).json()
    assert "$350" in body["text"]
    assert body["sources"] == ["Health benefits / Vision"]


@pytest.mark.parametrize("question", ["", "hi", "x" * 501])
def test_api_refuses_bad_input(question):
    assert client.post("/api/ask", json={"question": question}).status_code == 422


def test_api_explains_when_the_model_is_down(search, monkeypatch):
    def down(question, passages):
        raise httpx.ConnectError("no connection")

    monkeypatch.setattr(api, "assistant", lambda: Assistant(search, down))
    response = client.post("/api/ask", json={"question": "How many sick days do I get?"})
    assert response.status_code == 502
    assert "language model did not respond" in response.json()["detail"]


def test_page_and_report_load():
    assert "HRAssist" in client.get("/").text
    assert len(client.get("/api/reports/departments").json()) == 4


def test_mcp_client_can_list_and_call_the_tools():
    async def use_tools():
        async with Client(server) as session:
            names = {tool.name for tool in (await session.list_tools()).tools}
            result = await session.call_tool("ask_hr_policy", {"question": "How often are we paid?"})
            return names, result

    names, result = asyncio.run(use_tools())
    assert names == {"ask_hr_policy", "search_hr_policies", "leave_by_department"}
    assert "second Friday" in result.content[0].text


def test_chat_sends_the_rules_and_passages(monkeypatch):
    """Runs a small local server, so the real HTTP request is checked."""
    received = {}

    class Model(BaseHTTPRequestHandler):
        def do_POST(self):
            received["path"] = self.path
            received["body"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            reply = json.dumps({"choices": [{"message": {"content": " Ten days. [1] "}}]}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(reply)))
            self.end_headers()
            self.wfile.write(reply)

        def log_message(self, *args):
            pass

    model = HTTPServer(("127.0.0.1", 0), Model)
    threading.Thread(target=model.handle_request, daemon=True).start()
    monkeypatch.setattr(llm, "LLM_URL", f"http://127.0.0.1:{model.server_port}/v1/")

    assert llm.chat("How many?", ["Sick days: 10"]) == "Ten days. [1]"
    assert received["path"] == "/v1/chat/completions"
    system, user = received["body"]["messages"]
    assert "Use only the numbered passages" in system["content"]
    assert "[1] Sick days: 10" in user["content"]
