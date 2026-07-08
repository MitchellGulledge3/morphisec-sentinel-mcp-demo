from __future__ import annotations

"""Publish the Morphisec demo KQL tools as Microsoft Sentinel custom MCP tools.

Unlike some of the other vendor demos in this family of repos, this script reads
the tool definitions straight out of ``mcp-tools/tools.json`` instead of
hard-coding descriptions in Python. ``tools.json`` already matches the exact PUT
payload shape the Sentinel Platform Services "AI Primitives" authoring API
expects (``name``/``title``/``description``/``collectionName`` + a nested
``properties`` object) -- so there is a single source of truth for what gets
published, and the standalone ``.kql`` files under ``mcp-tools/`` are just a
human-readable export of ``queryFormat`` for browsing on GitHub.

IMPORTANT: this requires Microsoft Sentinel data lake to be enabled on the
target workspace. See the "Does this require Sentinel Data Lake?" section in
the README -- custom MCP tools are a Sentinel Platform Services / data lake
capability, not a plain Log Analytics feature.
"""

import argparse
import json
import pathlib
import subprocess
import sys
import urllib.error
import urllib.request

SENTINEL_RESOURCE_ID = "4500ebfb-89b6-4b14-a480-7f749797bfcd"
API_BASE = "https://api.securityplatform.microsoft.com/aiprimitives/mcpToolCollections"


def az_token() -> str:
    completed = subprocess.run(
        ["az", "account", "get-access-token", "--resource", SENTINEL_RESOURCE_ID, "--query", "accessToken", "-o", "tsv"],
        check=True, capture_output=True, text=True,
    )
    return completed.stdout.strip()


def request(method: str, url: str, token: str, payload: dict) -> dict:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=body, method=method,
        headers={"Authorization": f"******", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{method} {url} failed: HTTP {exc.code}: {details}") from exc


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish Morphisec tools.json as Sentinel custom MCP tools.")
    parser.add_argument("--collection", default="Morphisec-Sentinel-MCP-Demo")
    parser.add_argument("--workspace-id", required=True, help="Log Analytics workspace customer ID (GUID).")
    parser.add_argument("--tools-file", default=str(pathlib.Path(__file__).parents[1] / "mcp-tools" / "tools.json"))
    args = parser.parse_args()

    with open(args.tools_file) as f:
        tools = json.load(f)

    token = az_token()
    collection_payload = {
        "name": args.collection,
        "title": "Morphisec Sentinel MCP Demo",
        "description": "Custom Sentinel MCP tools for a Morphisec endpoint prevention end-to-end developer demo.",
    }
    print(f"Publishing collection: {args.collection}")
    try:
        print(json.dumps(request("PUT", f"{API_BASE}/{args.collection}", token, collection_payload), indent=2))
    except RuntimeError as e:
        if "409" in str(e):
            print("Collection already exists; continuing to update tools.")
        else:
            raise

    for tool in tools:
        tool = dict(tool)
        tool["collectionName"] = args.collection
        tool["properties"] = dict(tool["properties"])
        tool["properties"]["defaultArgumentValues"] = dict(tool["properties"]["defaultArgumentValues"])
        tool["properties"]["defaultArgumentValues"]["workspaceId"] = args.workspace_id

        print(f"\nPublishing tool: {tool['name']}")
        print(json.dumps(request("PUT", f"{API_BASE}/{args.collection}/tools/{tool['name']}", token, tool), indent=2))

    return 0


if __name__ == "__main__":
    sys.exit(main())
