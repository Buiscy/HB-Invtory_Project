import json
import logging
import os
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from ai_service.mcp_tools import create_client, get_tools_for_claude, call_tool

load_dotenv()
MODEL = os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5")
MAX_TURNS = 8        # safety limit on tool-calling rounds per question
MAX_TOKENS = 1024    # maximum length of each Claude reply

SYSTEM_PROMPT = (Path(__file__).resolve().parent / "system_prompt.md").read_text()

logger = logging.getLogger("hbntory.agent")
claude = anthropic.AsyncAnthropic()  # reads ANTHROPIC_API_KEY from the environment


async def answer_question(question):
    """Answer one user question using Claude and the MCP tools.

    Returns a dict with the answer, the tool calls made, and token usage.
    """
    tool_calls = []
    usage = {"input_tokens": 0, "output_tokens": 0}
    messages = [{"role": "user", "content": question}]

    try:
        async with create_client() as mcp:
            tools = await get_tools_for_claude(mcp)

            for _ in range(MAX_TURNS):
                response = await claude.messages.create(
                    model=MODEL,
                    max_tokens=MAX_TOKENS,
                    system=SYSTEM_PROMPT,
                    tools=tools,
                    messages=messages,
                )
                usage["input_tokens"] += response.usage.input_tokens
                usage["output_tokens"] += response.usage.output_tokens

                # No tool requested: this is the final answer
                if response.stop_reason != "tool_use":
                    answer = "".join(
                        block.text for block in response.content if block.type == "text"
                    )
                    return {"answer": answer, "tool_calls": tool_calls, "usage": usage}

                # Claude asked for one or more tools: run each one through MCP
                messages.append({"role": "assistant", "content": response.content})
                results = []
                for block in response.content:
                    if block.type != "tool_use":
                        continue

                    logger.info("Tool call: %s %s", block.name, json.dumps(block.input))
                    result = await call_tool(mcp, block.name, block.input)
                    failed = isinstance(result, dict) and "error" in result
                    if failed:
                        logger.info("Tool error: %s", result["error"])

                    tool_calls.append({
                        "tool": block.name,
                        "input": block.input,
                        "error": result["error"] if failed else None,
                    })
                    results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result, default=str),
                        "is_error": failed,
                    })

                messages.append({"role": "user", "content": results})

    except anthropic.APIError as error:
        logger.error("Anthropic API error: %s", error)
        return {
            "answer": "Sorry, the AI service is unavailable right now. Please try again later.",
            "tool_calls": tool_calls,
            "usage": usage,
            "error": "ai_unavailable",
        }

    # Safety net: Claude kept calling tools without finishing
    return {
        "answer": "Sorry, I couldn't complete that request. Please try rephrasing your question.",
        "tool_calls": tool_calls,
        "usage": usage,
        "error": "too_many_steps",
    }
