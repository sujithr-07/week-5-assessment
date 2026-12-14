from __future__ import annotations

import json

from app.llm.base import LLMResponse
from app.tools.loop import run_tool_loop
from app.tools.registry import execute_tool


class ToolFakeLLM:
    def __init__(self) -> None:
        self.round = 0

    async def chat(self, messages, *, temperature=0.2, tools=None):
        self.round += 1
        if self.round == 1:
            return LLMResponse(
                model="fake",
                tool_calls=[
                    {"id": "call_1", "type": "function",
                     "function": {"name": "get_order_status",
                                  "arguments": json.dumps({"order_id": "A1001"})}},
                    {"id": "call_2", "type": "function",
                     "function": {"name": "get_customer",
                                  "arguments": json.dumps({"customer_id": "C1"})}},
                    {"id": "call_3", "type": "function",
                     "function": {"name": "get_order_status",
                                  "arguments": json.dumps({"order_id": "9999"})}},
                ],
            )
        return LLMResponse(text="done", model="fake")


async def test_tool_loop_parallel_round_and_error_result():
    messages = [{"role": "user", "content": "check orders"}]
    result = await run_tool_loop(messages, ToolFakeLLM().chat)

    assert len(result.transcript) == 3
    assert [t["tool_call_id"] for t in result.transcript] == ["call_1", "call_2", "call_3"]
    assert result.transcript[2]["result"] == {"error": "Order 9999 not found"}

    tool_messages = [m for m in messages if m.get("role") == "tool"]
    assert len(tool_messages) == 3
    assert all(m["tool_call_id"] for m in tool_messages)
    assert result.final is not None and result.final.text == "done"


def test_error_case_unknown_order():
    assert execute_tool("get_order_status", '{"order_id": "9999"}') == {
        "error": "Order 9999 not found"
    }


def test_error_case_invalid_argument():
    result = execute_tool("calculate_discount", '{"subtotal": -5, "tier": "gold"}')
    assert "error" in result and "subtotal" in result["error"]


def test_error_case_unknown_tool():
    assert execute_tool("delete_everything", "{}") == {
        "error": "unknown tool 'delete_everything'"
    }


def test_error_case_missing_required_argument():
    result = execute_tool("get_order_status", "{}")
    assert "error" in result and "invalid argument" in result["error"]