from __future__ import annotations

"""Interactive terminal demo for the Morphisec Sentinel MCP tools."""

import argparse
import asyncio
import json
import os
import sys
from typing import Any

from dotenv import load_dotenv

from sentinel_mcp_demo.client import MCPToolResult, SentinelMCPClient
from sentinel_mcp_demo.mock import MockSentinelMCPClient

DEFAULT_COLLECTION = "Morphisec-Sentinel-MCP-Demo"

MORPHISEC_TOOLS = {
    "health": "morphisec-source-health",
    "triage": "morphisec-alert-triage",
    "lolbin": "morphisec-lolbin-chain-hunt",
    "host": "morphisec-host-investigation",
    "user": "morphisec-user-risk-summary",
}

TOOL_ROUTES = [
    (("lolbin", "living off the land", "rundll32", "mshta", "regsvr32", "vssadmin", "chain", "cluster"), MORPHISEC_TOOLS["lolbin"]),
    (("host", "machine", "endpoint", "timeline", "ws-pc", "investigate"), MORPHISEC_TOOLS["host"]),
    (("user", "risk score", "risky user", "who is", "rank users"), MORPHISEC_TOOLS["user"]),
    (("triage", "prioritize", "critical alerts", "high priority", "prevention"), MORPHISEC_TOOLS["triage"]),
    (("health", "freshness", "how much data", "row count", "is data flowing"), MORPHISEC_TOOLS["health"]),
]

EXAMPLE_PROMPTS = [
    "Check Morphisec data source health",
    "Triage Morphisec prevention alerts",
    "Hunt LOLBin process chains in Morphisec",
    "Investigate host WS-PC01 in Morphisec",
    "Rank users by Morphisec risk score",
]


def parse_json_env(name: str, default: dict[str, Any]) -> dict[str, Any]:
    raw = os.getenv(name)
    if not raw:
        return default
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{name} must be valid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be a JSON object.")
    return value


def route(message: str) -> str:
    text = message.lower()
    for needles, tool in TOOL_ROUTES:
        if any(n in text for n in needles):
            return tool
    return MORPHISEC_TOOLS["triage"]


def print_examples() -> None:
    print("\nExample prompts:")
    for p in EXAMPLE_PROMPTS:
        print(f"  • {p}")
    print()


async def call_one(client, message: str, defaults: dict[str, Any]) -> MCPToolResult:
    tool = route(message)
    args = dict(defaults)
    if tool == MORPHISEC_TOOLS["host"] and "Hostname" not in args:
        args["Hostname"] = os.getenv("MCP_DEFAULT_HOSTNAME", "WS-PC01")
    print(f"\n→ Tool: {tool}")
    result = await client.call_tool(tool, args)
    print(result.text)
    return result


async def run(mock: bool, single_prompt: str | None) -> int:
    load_dotenv()
    defaults = parse_json_env("MCP_DEFAULT_ARGUMENTS", {"workspaceId": os.getenv("WORKSPACE_ID", "mock-workspace"), "LookbackHours": "24"})
    collection = os.getenv("MCP_COLLECTION", DEFAULT_COLLECTION)

    client = MockSentinelMCPClient() if mock else SentinelMCPClient(collection=collection)
    await client.connect()
    try:
        if single_prompt:
            await call_one(client, single_prompt, defaults)
            return 0
        print("Morphisec Sentinel MCP demo — type a question, or 'quit' to exit.")
        print_examples()
        while True:
            try:
                msg = input("\nyou> ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not msg:
                continue
            if msg.lower() in {"quit", "exit", "q"}:
                break
            await call_one(client, msg, defaults)
    finally:
        await client.close()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Morphisec Sentinel MCP demo")
    parser.add_argument("--prompt", help="Single prompt to run then exit")
    parser.add_argument("--mock", action="store_true", help="Force mock mode (offline)")
    args = parser.parse_args()
    mock = args.mock or os.getenv("MCP_DEMO_MODE", "").lower() in {"mock", "offline", "demo"}
    return asyncio.run(run(mock=mock, single_prompt=args.prompt))


if __name__ == "__main__":
    sys.exit(main())
