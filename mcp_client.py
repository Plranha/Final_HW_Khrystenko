import asyncio
import json
import os
import secrets
import sys
from pathlib import Path

from langchain_mcp_adapters.client import MultiServerMCPClient
from langsmith import tracing_context

from guardrails import safe_data, tool_guardrail, RISKY_TOOLS
from tools_legacy import (get_weather, search_flights, find_hotels, calculate_budget,
                          book_hotel, make_search_knowledge, build_collection)

LEGACY = {t.name: t for t in [get_weather, search_flights, find_hotels,
                             calculate_budget, book_hotel]}


def decode_result(result):
    if isinstance(result, str):
        return json.loads(result)
    if isinstance(result, list):
        return json.loads("".join(b["text"] for b in result
                                  if isinstance(b, dict) and b.get("type") == "text"))
    if isinstance(result, dict):
        return result if "status" in result else decode_result(result["result"])
    raise ValueError("Невідомий формат MCP відповіді")


class ToolExecutor:
    def __init__(self, chroma_dir="chroma_db", timeout=30):
        self.__token = secrets.token_hex(32)
        self.timeout = timeout
        self.client = MultiServerMCPClient({
            "travel": {"transport": "stdio", "command": sys.executable,
                       "args": [str(Path(__file__).with_name("mcp_server.py").resolve())],
                       "env": {"PATH": os.environ.get("PATH", ""),
                               "MCP_APPROVAL_TOKEN": self.__token}}
        })
        self.mcp = {t.name: t for t in asyncio.run(self.client.get_tools())}
        self.rag = make_search_knowledge(build_collection(chroma_dir))
        self.schemas = {**LEGACY, self.rag.name: self.rag}

    def model_tools(self, names):
        # Секрет погодження схований від LLM; звичайні tools отримані через MCP.
        return [self.schemas[n] if n in RISKY_TOOLS or n == self.rag.name else self.mcp[n]
                for n in sorted(names)]

    def guide(self):
        async def read():
            resources = await self.client.get_resources("travel", uris="travel://guide")
            prompts = await self.client.get_prompt("travel", "travel_reply",
                                                   arguments={"topic": "туристична довідка"})
            return {"resource": resources[0].as_string(),
                    "prompt": "\n".join(str(m.content) for m in prompts)}
        return asyncio.run(asyncio.wait_for(read(), timeout=self.timeout))

    def validate(self, agent, name, args):
        if not tool_guardrail(agent, name):
            raise PermissionError(f"Tool {name} заборонено для {agent}")
        return self.schemas[name].args_schema.model_validate(args).model_dump()

    def execute(self, agent, name, args, approved=False):
        result = {"agent_name": agent, "name": name, "args": safe_data(args),
                  "executed": False, "source": "rag" if name == "search_knowledge" else "mcp"}
        try:
            valid = self.validate(agent, name, args)
            if name in RISKY_TOOLS and approved is not True:
                raise PermissionError("Відсутнє підтвердження оператора")
            result["args"] = safe_data(valid)
            if name == "search_knowledge":
                data = {"status": "success", "data": self.rag.invoke(valid), "data_source": "knowledge_base"}
            else:
                payload = dict(valid)
                if name in RISKY_TOOLS:
                    payload["approval_token"] = self.__token
                with tracing_context(enabled=False):
                    raw = asyncio.run(asyncio.wait_for(self.mcp[name].ainvoke(payload), timeout=self.timeout))
                data = decode_result(raw)
            result["executed"] = True
            result.update(data)
        except Exception as exc:
            result.update(status="error", error=f"{type(exc).__name__}: {exc}")
        return safe_data(result)
