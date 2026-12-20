import asyncio
import json
from datetime import date, timedelta

from mcp_server import mcp
from mcp_client import ToolExecutor

FUTURE = (date.today()+timedelta(days=45)).isoformat()


def call(name, args):
    result = asyncio.run(mcp.call_tool(name, args))
    if isinstance(result, tuple):
        result = result[0]
    return json.loads(result[0].text)


def test_registered_tools():
    tools = asyncio.run(mcp.list_tools())
    assert {t.name for t in tools} == {"get_weather", "search_flights", "find_hotels", "calculate_budget", "book_hotel"}


def test_weather():
    result = call("get_weather", {"city": "Rome", "days": 2})
    assert result["status"] == "success" and "22°C" in result["data"]


def test_invalid_weather():
    assert call("get_weather", {"city": "X", "days": 8})["status"] == "error"


def test_flights():
    result = call("search_flights", {"origin": "Kyiv", "destination": "Rome", "date": FUTURE})
    assert result["status"] == "success" and "$260" in result["data"]


def test_hotels():
    result = call("find_hotels", {"city": "Rome", "max_price": 100, "nights": 3})
    assert result["status"] == "success" and "$300.00" in result["data"]


def test_budget():
    result = call("calculate_budget", {"flight_cost": 260, "hotel_cost_per_night": 100,
                                       "nights": 3, "daily_food": 60})
    assert result["status"] == "success" and "$740.00" in result["data"]


def test_book_without_approval(monkeypatch):
    monkeypatch.setenv("MCP_APPROVAL_TOKEN", "test-only")
    result = call("book_hotel", {"hotel_name": "Rome Grand", "check_in": FUTURE,
                                 "nights": 3, "total_cost": 300})
    assert result["status"] == "error"


def test_book_approved_and_invalid(monkeypatch):
    monkeypatch.setenv("MCP_APPROVAL_TOKEN", "test-only")
    args = {"hotel_name": "Rome Grand", "check_in": FUTURE, "nights": 2,
            "total_cost": 200, "approval_token": "test-only"}
    assert call("book_hotel", args)["status"] == "success"
    assert call("book_hotel", {**args, "nights": 0})["status"] == "error"


def test_resource():
    resources = asyncio.run(mcp.list_resources())
    assert str(resources[0].uri) == "travel://guide"
    content = asyncio.run(mcp.read_resource("travel://guide"))
    assert "демонстраційні" in next(iter(content)).content


def test_prompt():
    prompts = asyncio.run(mcp.list_prompts())
    assert prompts[0].name == "travel_reply"
    prompt = asyncio.run(mcp.get_prompt("travel_reply", {"topic": "Рим"}))
    assert "Рим" in prompt.messages[0].content.text


def test_stdio_mcp_adapter(tmp_path):
    executor = ToolExecutor(tmp_path/"chroma")
    assert len(executor.mcp) == 5
    assert executor.execute("advisor", "get_weather", {"city": "Rome"})["status"] == "success"
    assert not executor.execute("supervisor", "book_hotel", {})["executed"]
    assert not executor.execute("advisor", "book_hotel", {"hotel_name": "Demo", "check_in": FUTURE,
                                                          "nights": 2, "total_cost": 200})["executed"]
