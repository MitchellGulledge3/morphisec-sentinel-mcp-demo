"""Live demo presenter for Morphisec Sentinel MCP tools.

Usage:
    python3 present.py            # full 5-tool walkthrough
    python3 present.py --pause    # press ENTER between tools (recommended live)
"""
from __future__ import annotations

import argparse
import asyncio
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from sentinel_mcp_demo.mock import MockSentinelMCPClient

# ─── ANSI styling ──────────────────────────────────────────────────────────────
P = "\033[38;5;204m"   # Morphisec red/pink accent
C = "\033[38;5;81m"    # cyan accent
G = "\033[38;5;120m"   # green ✓
Y = "\033[38;5;221m"   # yellow header
D = "\033[2m"          # dim
B = "\033[1m"          # bold
R = "\033[0m"          # reset

MORPHISEC_LOGO = f"""
{P}{B}     ╔══════════════════════════════════════════════════════════════╗
     ║   ◆  MORPHISEC  ×  MICROSOFT SENTINEL  —  MCP TOOL DEMO       ║
     ║      5 custom MCP tools · Moving Target Defense triage        ║
     ╚══════════════════════════════════════════════════════════════╝{R}
"""

TOOLS = [
    {
        "n": 1,
        "name": "morphisec-source-health",
        "args": {"LookbackHours": "24"},
        "tagline": "Is the data even flowing?",
        "explain": (
            "One-row freshness check: row count, last-seen timestamp, distinct hosts/users,\n"
            "  and the Critical/High/Blocked severity mix over the lookback window."
        ),
        "kql_file": "morphisec-source-health.kql",
        "why": "Always run this first — proves the pipeline before you trust any other tool.",
    },
    {
        "n": 2,
        "name": "morphisec-alert-triage",
        "args": {"LookbackHours": "24"},
        "tagline": "The prioritized queue, not the raw firehose",
        "explain": (
            "Filters to Critical/High severity or blocked/prevented actions, ranks by\n"
            "  severity + recency, and returns process chain, MITRE mapping, host, user,\n"
            "  and review status for the top 50 alerts."
        ),
        "kql_file": "morphisec-alert-triage.kql",
        "why": "This is the SOC analyst's start-of-shift queue.",
    },
    {
        "n": 3,
        "name": "morphisec-lolbin-chain-hunt",
        "args": {"LookbackHours": "24"},
        "tagline": "Office macros, PowerShell, rundll32 — clustered, not one-off",
        "explain": (
            "Clusters living-off-the-land process chains (Office → PowerShell/cmd, mshta,\n"
            "  regsvr32, rundll32, encoded commands, shadow-copy deletion) by application,\n"
            "  severity, and classification — with hosts, users, commands, and MITRE mapping\n"
            "  rolled up per cluster instead of one row per alert."
        ),
        "kql_file": "morphisec-lolbin-chain-hunt.kql",
        "why": "Turns 25+ noisy alerts into a handful of attack-pattern clusters worth acting on.",
    },
    {
        "n": 4,
        "name": "morphisec-host-investigation",
        "args": {"LookbackHours": "24", "Hostname": "WS-PC01"},
        "tagline": "Pick a host, get the full timeline",
        "explain": (
            "Given a single hostname, returns up to 100 timeline rows: process chains,\n"
            "  users, MITRE mapping, file/process signatures, URLs, and review status —\n"
            "  ordered newest first."
        ),
        "kql_file": "morphisec-host-investigation.kql",
        "why": "The natural next step once triage or the LOLBin hunt points at a host.",
    },
    {
        "n": 5,
        "name": "morphisec-user-risk-summary",
        "args": {"LookbackHours": "24"},
        "tagline": "Which accounts need a forced re-auth today?",
        "explain": (
            "Ranks users by a weighted RiskScore (Critical×40 + High×20 + Blocked×10 +\n"
            "  Unreviewed×5 + hosts-touched×5), with detection types and last-seen time\n"
            "  per user."
        ),
        "kql_file": "morphisec-user-risk-summary.kql",
        "why": "Closes the loop from 'what happened' to 'who do we act on first'.",
    },
]


def kql_preview(path: pathlib.Path, max_lines: int = 6) -> str:
    if not path.exists():
        return f"{D}  (kql file not found: {path.name}){R}"
    body = path.read_text().strip().splitlines()
    head = [ln for ln in body if not ln.strip().startswith("//")][:max_lines]
    preview = "\n".join(f"{D}    {ln}{R}" for ln in head)
    rest = max(0, len([ln for ln in body if not ln.strip().startswith("//")]) - max_lines)
    if rest:
        preview += f"\n{D}    … (+{rest} more lines){R}"
    return preview


def box(title: str, n: int, total: int) -> str:
    inner = 64
    label = f"TOOL {n}/{total}"
    consumed = 2 + len(label) + 2 + len(title)
    pad = max(1, inner - consumed)
    bar = "─" * inner
    return (
        f"\n{C}╭{bar}╮{R}\n"
        f"{C}│{R}  {Y}{B}{label}{R}  {P}{B}{title}{R}{' ' * pad}{C}│{R}\n"
        f"{C}╰{bar}╯{R}"
    )


def section(label: str, body: str, color: str = P) -> str:
    return f"\n  {color}{B}▎ {label}{R}\n{body}"


async def fire(client, tool_name: str, args: dict) -> str:
    """Animate a quick 'calling tool' pause then return formatted result."""
    call_args = {"workspaceId": "morphisec-demo", **args}
    print(f"\n  {G}▸{R} {D}MCP call → {tool_name}({', '.join(f'{k}={v!r}' for k, v in call_args.items())}){R}")
    for _ in range(3):
        print(f"  {D}.{R}", end="", flush=True)
        await asyncio.sleep(0.18)
    print()
    result = await client.call_tool(tool_name, call_args)
    text = result.content[0]["text"]
    indented = "\n".join(f"    {ln}" for ln in text.splitlines())
    return f"  {G}{B}✓ Result{R}\n{indented}"


async def main(pause: bool) -> int:
    print(MORPHISEC_LOGO)
    print(f"  {D}Live MCP server: Microsoft Sentinel · Mode: mock (offline-safe){R}")
    print(f"  {D}Tools shipped:   5 custom KQL-backed analytics{R}")
    print(f"  {D}Schema:          MorphisecAlertsDemo_CL (CCF connector → Log Analytics){R}\n")

    client = MockSentinelMCPClient()
    await client.connect()
    try:
        kql_dir = ROOT / "mcp-tools"
        for tool in TOOLS:
            print(box(tool["tagline"], tool["n"], len(TOOLS)))
            print(section("WHAT IT DOES", "    " + tool["explain"].replace("\n  ", "\n    "), P))
            print(section("LIVE KQL", kql_preview(kql_dir / tool["kql_file"]), C))
            print(section("WHY IT MATTERS", f"    {tool['why']}", Y))
            out = await fire(client, tool["name"], tool["args"])
            print(out)
            if pause and tool["n"] < len(TOOLS):
                input(f"\n  {D}↵ press ENTER for tool {tool['n']+1}{R}")
            else:
                await asyncio.sleep(0.4)

        print(f"\n{P}{B}{'═' * 66}{R}")
        print(f"{P}{B}  ◆  DEMO COMPLETE — 5 tools, 1 workspace, 0 swivels{R}")
        print(f"{P}{B}{'═' * 66}{R}")
        print(f"\n  {G}▸{R} Health → Triage → LOLBin hunt → Host investigation → User risk")
        print(f"  {G}▸{R} Each tool returns a short executive-ready narrative, not a raw row dump")
        print(f"  {G}▸{R} All routed through standard MCP — same plumbing as Defender + Foundry")
        print(f"  {G}▸{R} Next: drop these into Security Copilot as plug-and-play skills\n")
    finally:
        await client.close()
    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--pause", action="store_true", help="Pause between tools (live mode)")
    args = p.parse_args()
    sys.exit(asyncio.run(main(args.pause)))
