from __future__ import annotations

"""Offline mock MCP client for the Morphisec demo.

Lets a presenter rehearse `terminal_demo.py` / `present.py` with no Azure
credentials and no live Sentinel workspace. The canned outputs below mirror a
real capture from the `westus2` demo workspace (200 seeded MorphisecAlertsDemo_CL
rows) so the numbers are representative, not arbitrary.
"""

import json
from dataclasses import dataclass, field
from typing import Any

from .client import MCPTool, MCPToolResult

ws = {
    "type": "object",
    "properties": {"workspaceId": {"type": "string", "description": "Log Analytics workspace customer ID."}},
    "required": ["workspaceId"],
}


@dataclass
class MockSentinelMCPClient:
    """Drop-in stand-in for SentinelMCPClient that never touches the network."""

    collection: str | None = None
    server_url: str | None = None
    tools: list[MCPTool] = field(default_factory=list)

    async def connect(self) -> None:
        self.tools = [
            MCPTool(name="morphisec-source-health",
                    description="Summarizes Morphisec alert row counts, freshness, hosts, users, and severity distribution.",
                    input_schema=ws),
            MCPTool(name="morphisec-alert-triage",
                    description="Prioritizes high-impact Morphisec prevention alerts with process, MITRE, host, user, and review context.",
                    input_schema=ws),
            MCPTool(name="morphisec-lolbin-chain-hunt",
                    description="Finds suspicious living-off-the-land process chains such as Office-to-PowerShell, mshta, regsvr32, rundll32, and shadow copy deletion.",
                    input_schema=ws),
            MCPTool(name="morphisec-host-investigation",
                    description="Builds a Morphisec timeline for one host, including process chains, users, MITRE mapping, signatures, URLs, and review status.",
                    input_schema=ws),
            MCPTool(name="morphisec-user-risk-summary",
                    description="Ranks users by Morphisec alert severity, blocked/prevented activity, host spread, and unreviewed items.",
                    input_schema=ws),
        ]

    async def close(self) -> None:
        return None

    async def list_tools(self) -> list[MCPTool]:
        return self.tools

    async def call_tool(self, tool_name: str, arguments: dict[str, Any] | None = None) -> MCPToolResult:
        args = arguments or {}
        workspace = args.get("workspaceId", "<workspace-customer-id>")
        hostname = args.get("Hostname", "WS-PC01")

        text = {
            "morphisec-source-health": (
                f"Morphisec source health for {workspace}: 199 rows in the last 24h.\n"
                "- Hosts: 5 | Users: 5\n"
                "- Critical: 47 | High: 54\n"
                "- Blocked/prevented: 103\n"
                "- Last seen: 2026-07-08T14:48:07Z\n"
                "- Recommended action: pivot into `morphisec-alert-triage` for the prioritized queue"
            ),
            "morphisec-alert-triage": (
                f"Morphisec alert triage for {workspace}: 50 high-priority rows (Critical/High or blocked/prevented).\n"
                "- Top: WINWORD.EXE -> cmd.exe, Critical, Fileless/Process Hollowing, Credential Theft, "
                "host WS-PC02, user agarcia@contoso.com, MITRE T1003.001 (LSASS Memory)\n"
                "- Also: EXCEL.EXE spawning cmd.exe under svchost.exe parent, Critical, Ransomware threat sub-type\n"
                "- Also: WINWORD.EXE -> rundll32.exe payload.dll,DllMain, Critical, Trojan/Memory Exploit\n"
                "- Recommended action: pivot into `morphisec-lolbin-chain-hunt` to see these as clustered chains"
            ),
            "morphisec-lolbin-chain-hunt": (
                f"LOLBin chain hunt for {workspace}: 25 clusters.\n"
                "- Top cluster: WINWORD.EXE, Critical/Fileless/Process Hollowing, Credential Theft — "
                "2 alerts across WS-PC02 + WS-PC01, users admin@contoso.com + svc_web@contoso.com, "
                "commands 'cmd.exe /c whoami /priv' and 'rundll32.exe payload.dll,DllMain', "
                "detections Morphisec.Injection.Gen + Morphisec.MTD.Gen, MITRE T1486 (Data Encrypted for Impact)\n"
                "- Next cluster: rundll32.exe, High/Trojan/Ransomware — 2 alerts across WS-PC02 + SRV-WEB01, "
                "MITRE T1055 (Process Injection), one alert beaconing to http://malware-c2.example.com/beacon\n"
                "- Recommended action: pick a host from these clusters and run `morphisec-host-investigation`"
            ),
            "morphisec-host-investigation": (
                f"Host investigation for {workspace}, host={hostname}: 42 timeline rows in the last 24h.\n"
                "- Mix of Critical/High Fileless, Trojan, and Exploit alerts\n"
                "- Process chains include WINWORD.EXE/EXCEL.EXE spawning cmd.exe and rundll32.exe\n"
                "- MITRE coverage: Credential Access (T1003.001), Impact (T1486), Defense Evasion (T1055)\n"
                "- Review status mix: majority Unreviewed, some True Positive confirmed\n"
                "- Recommended action: cross-check the top users on this host in `morphisec-user-risk-summary`"
            ),
            "morphisec-user-risk-summary": (
                f"User risk summary for {workspace}: top 5 users by risk score.\n"
                "- agarcia@contoso.com: RiskScore 1115 (42 alerts, 15 Critical, 11 High, 23 blocked, 8 unreviewed, 5 hosts)\n"
                "- admin@contoso.com: RiskScore 1095 (51 alerts, 11 Critical, 14 High, 28 blocked, 14 unreviewed, 5 hosts)\n"
                "- jsmith@contoso.com: RiskScore 905 (41 alerts, 8 Critical, 14 High, 23 blocked, 10 unreviewed, 5 hosts)\n"
                "- mwilson@contoso.com: RiskScore 685 (37 alerts, 5 Critical, 11 High, 21 blocked, 6 unreviewed, 5 hosts)\n"
                "- svc_web@contoso.com: RiskScore 535 (28 alerts, 8 Critical, 4 High, 8 blocked, 6 unreviewed, 5 hosts)\n"
                "- Recommended action: prioritize agarcia@contoso.com and admin@contoso.com for account review + forced re-auth"
            ),
        }.get(tool_name, f"Mock result for {tool_name}:\n{json.dumps(args, indent=2)}")

        return MCPToolResult(
            tool_name=tool_name,
            content=[{"type": "text", "text": text}],
            is_error=False,
        )
