# Morphisec Sentinel MCP Demo

> ◆ **Endpoint prevention signal, turned into agent-callable MCP tools.** Morphisec ships an
> official [CCF (Codeless Connector Framework) connector](https://github.com/Azure/Azure-Sentinel/tree/master/Solutions/Morphisec)
> that pulls Moving Target Defense (MTD) prevention/detection events into one custom Log
> Analytics table, `MorphisecAlerts_CL`. This repo shows how to take that same table and expose
> it as **five agent-ready MCP tools** in Microsoft Sentinel — without changing a single line
> of the existing connector — plus a self-contained way to seed realistic demo data with
> [`sentinel-logseeder`](https://github.com/javiersoriano/sentinel-logseeder) so you can try the
> whole flow before pointing anything at production telemetry.

Point Claude, GitHub Copilot, or any other coding agent at this repo and it can run the
whole flow end-to-end: seed demo data, publish the MCP tools, and call them from a terminal.

---

## Table of contents

- [Does this require Sentinel Data Lake?](#does-this-require-sentinel-data-lake)
- [Architecture](#architecture)
- [The 5 custom MCP tools](#the-5-custom-mcp-tools)
- [Repo layout](#repo-layout)
- [Quick start](#quick-start)
- [How to adapt for production](#how-to-adapt-for-production)
- [Docs](#docs)
- [References](#references)

---

## Does this require Sentinel Data Lake?

**Yes.** Custom Microsoft Sentinel MCP tools are a **Sentinel Platform Services / Sentinel
data lake** capability, not a plain Log Analytics feature. Per the official Microsoft Learn
prerequisites for [Create and use custom Microsoft Sentinel MCP tools](https://learn.microsoft.com/en-us/azure/sentinel/datalake/sentinel-mcp-create-custom-tool#prerequisites):

> To create custom Microsoft Sentinel MCP tools, you need the following prerequisites:
> - **Microsoft Sentinel data lake and Microsoft Defender licenses**
> - **Security Operator**, **Security Admin**, or **Global Admin** role to create, update, or delete custom tools
> - **Security reader** or **Global reader** role to list and invoke custom tools

Concretely, this repo's `scripts/publish-mcp-tools.py` PUTs tool definitions to
`https://api.securityplatform.microsoft.com/aiprimitives/mcpToolCollections/...`, and
`terminal_demo.py` / any MCP client calls them at runtime over JSON-RPC at
`https://sentinel.microsoft.com/mcp/custom/<collection>/`. Both of those are **Sentinel
Platform Services** endpoints that sit on top of the data lake's KQL query surface — they are
**not** the classic Log Analytics Query API (`.ods.opinsights.azure.com` /
`api.loganalytics.io`). A workspace that only has "classic" Microsoft Sentinel (Analytics tier,
no data lake) enabled **cannot** publish or call custom MCP tools; you'll get an
authorization/404-class failure from the authoring API rather than a working tool.

**What still works without Data Lake:** the `sentinel-logseeder` ingestion (custom table +
DCE/DCR + Logs Ingestion API) and the raw `.kql` files under `mcp-tools/` — you can always run
those queries by hand via `az monitor log-analytics query` or the Sentinel/Log Analytics KQL
blade, data-lake or not. It's specifically the **MCP tool publish + MCP JSON-RPC call path**
that requires the data lake to be enabled on the target workspace.

If your tenant doesn't have Sentinel data lake enabled yet, see
[Enable Microsoft Sentinel data lake](https://learn.microsoft.com/en-us/azure/sentinel/datalake/sentinel-lake-onboarding) before running `scripts/publish-mcp-tools.py`.

---

## Architecture

```mermaid
flowchart LR
    A["◆ Morphisec MTD<br/>(prevention · detection · LOLBin · ransomware behavior)"] -->|CCF connector| B[("📊 Microsoft Sentinel<br/>MorphisecAlertsDemo_CL")]
    B --> C["📜 KQL tools<br/>mcp-tools/*.kql"]
    C -->|"scripts/publish-mcp-tools.py<br/>(AI Primitives API)"| D["🧰 Sentinel MCP Collection<br/>Morphisec-Sentinel-MCP-Demo"]
    D --> E["🤖 VS Code · Security Copilot<br/>Foundry · Claude · ChatGPT"]
    D --> F["💻 terminal_demo.py<br/>(local agent)"]
    style A fill:#d6336c,stroke:#d6336c,color:#fff
    style B fill:#0969da,stroke:#0969da,color:#fff
    style D fill:#8250df,stroke:#8250df,color:#fff
```

**Requires:** a Log Analytics workspace with **Microsoft Sentinel data lake enabled** (see
above). The demo table (`MorphisecAlertsDemo_CL`) is seeded via `sentinel-logseeder`, which
does **not** require data lake — only the MCP publish + call path does.

---

## The 5 custom MCP tools

| # | Tool name | What the agent gets back |
|---|-----------|---------------------------|
| 1 | **`morphisec-source-health`** | Row count, freshness, distinct hosts/users, and Critical/High/Blocked mix — proves the pipeline is live. |
| 2 | **`morphisec-alert-triage`** | Top 50 Critical/High or blocked/prevented alerts, ranked, with process chain, MITRE mapping, host, user, review status. |
| 3 | **`morphisec-lolbin-chain-hunt`** | Clustered living-off-the-land process chains (Office→PowerShell, mshta, regsvr32, rundll32, shadow-copy deletion) with hosts, users, commands, MITRE per cluster. |
| 4 | **`morphisec-host-investigation`** | Full timeline for one host: process chains, users, MITRE mapping, signatures, URLs, review status. |
| 5 | **`morphisec-user-risk-summary`** | Users ranked by a weighted risk score (Critical/High/Blocked/Unreviewed/host-spread), for account-level follow-up. |

Each tool ships as a `.kql` file in [`mcp-tools/`](./mcp-tools) plus a single source-of-truth
manifest, [`mcp-tools/tools.json`](./mcp-tools/tools.json), that matches the exact payload
shape the Sentinel Platform Services authoring API expects. See
[`docs/tool-use-cases.md`](./docs/tool-use-cases.md) for per-tool deep dives and
[`docs/sample-tool-runs.md`](./docs/sample-tool-runs.md) for real captured output.

---

## Repo layout

```
morphisec-sentinel-mcp-demo/
├── README.md                          ← you are here
├── requirements.txt
├── .env.example                       ← copy to .env and fill in your workspace ID
├── terminal_demo.py                    ← interactive prompt → tool selection → live MCP call
├── present.py                          ← scripted live-demo presenter (mock mode, no Azure needed)
├── mcp-tools/
│   ├── tools.json                      ← source of truth: 5 tool definitions (AI Primitives Kqs schema)
│   ├── morphisec-source-health.kql
│   ├── morphisec-alert-triage.kql
│   ├── morphisec-lolbin-chain-hunt.kql
│   ├── morphisec-host-investigation.kql
│   └── morphisec-user-risk-summary.kql
├── logseeder/                          ← demo schema for sentinel-logseeder
│   ├── MorphisecAlertsDemo_CL.json             ← column definitions (schemas/ input)
│   ├── MorphisecAlertsDemo_CL.samples.json     ← curated realistic sample rows (samples/ input)
│   └── source-schema-url.txt
├── scripts/
│   └── publish-mcp-tools.py            ← registers the collection + 5 tools via the AI Primitives API
├── sentinel_mcp_demo/
│   ├── client.py                       ← minimal async Sentinel MCP client (httpx + DefaultAzureCredential)
│   └── mock.py                         ← offline mock for presenter rehearsal
└── docs/
    ├── tool-use-cases.md
    ├── sample-tool-runs.md
    └── call-runbook.md
```

---

## Quick start

### Prerequisites

You'll need:

1. **An Azure subscription** with a **Log Analytics workspace** that has **Microsoft Sentinel
   data lake** enabled (see [above](#does-this-require-sentinel-data-lake)).
2. **Permission to create custom log ingestion resources** (custom tables, DCRs, DCEs) in the
   workspace's resource group.
3. **Security Operator, Security Admin, or Global Admin** role to publish custom MCP tools
   (the publisher acquires an Azure AD token for Sentinel Platform Services resource
   `4500ebfb-89b6-4b14-a480-7f749797bfcd`).
4. **Azure CLI** (`az`), **PowerShell 7**, and **Python 3.10+**:
   ```bash
   brew install azure-cli
   brew install --cask powershell
   az login
   az account set --subscription "<subscription-id-or-name>"
   pwsh --version       # should report 7.x
   python3 --version    # should report 3.10+
   ```
5. **`sentinel-logseeder`** cloned anywhere on disk:
   ```bash
   git clone https://github.com/javiersoriano/sentinel-logseeder.git
   ```

### Get your workspace customer ID

```bash
az monitor log-analytics workspace show \
  --resource-group <rg> \
  --workspace-name <workspace> \
  --query customerId -o tsv
```

That GUID (the workspace **customer ID**, not the Azure resource ID) is what every command
below expects as `<workspace-customer-id>`.

### Seed, publish, demo

```bash
# 1) Clone + venv
git clone <this-repo-url>
cd morphisec-sentinel-mcp-demo
export REPO_ROOT=$(pwd)
export LOGSEEDER=/path/to/sentinel-logseeder   # adjust to your clone
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2) Seed the demo table (one-time)
cp "$REPO_ROOT"/logseeder/MorphisecAlertsDemo_CL.json "$LOGSEEDER/schemas/"
cp "$REPO_ROOT"/logseeder/MorphisecAlertsDemo_CL.samples.json "$LOGSEEDER/samples/MorphisecAlertsDemo_CL.json"
cd "$LOGSEEDER"
pwsh scripts/Invoke-SampleDataIngestion.ps1 \
     -TableName MorphisecAlertsDemo_CL \
     -Schema ./schemas/MorphisecAlertsDemo_CL.json \
     -SampleDataFile ./samples/MorphisecAlertsDemo_CL.json \
     -RowCount 500 -Deploy -Ingest

# 3) Publish the 5 MCP tools to Sentinel (uses your `az` token; requires data lake — see above)
cd "$REPO_ROOT"
python3 scripts/publish-mcp-tools.py --workspace-id <workspace-customer-id>

# 4) Run the terminal demo against live MCP
cp .env.example .env   # then edit WORKSPACE_ID
python3 terminal_demo.py --prompt "Triage Morphisec prevention alerts"

# Or rehearse fully offline first — no Azure credentials needed:
python3 present.py --pause
```

---

## How to adapt for production

1. Your Morphisec CCF connector is already deployed and writing to the real
   `MorphisecAlerts_CL` table (no `Demo` suffix) — this repo intentionally seeds a
   separate `MorphisecAlertsDemo_CL` table so trying this demo can never collide with
   real production alerts in the same workspace.
2. In each `mcp-tools/*.kql` **and** in `mcp-tools/tools.json`, change
   `MorphisecAlertsDemo_CL` → `MorphisecAlerts_CL`.
3. Re-run `scripts/publish-mcp-tools.py --workspace-id <prod-workspace-customer-id>`. The MCP
   collection now queries production data.
4. Confirm the target workspace has Sentinel data lake enabled (see
   [above](#does-this-require-sentinel-data-lake)) — this is required regardless of which
   table the tools point at.

That's the entire production path: confirm data lake is on, rename the table, re-publish.

---

## Docs

- [`docs/tool-use-cases.md`](./docs/tool-use-cases.md) — per-tool deep dive: what it answers, why it's MCP-shaped, example agent prompts.
- [`docs/sample-tool-runs.md`](./docs/sample-tool-runs.md) — real captured output from a live demo workspace.
- [`docs/call-runbook.md`](./docs/call-runbook.md) — suggested demo order, cross-vendor scenario, troubleshooting.

## References

- [Morphisec solution in Azure-Sentinel](https://github.com/Azure/Azure-Sentinel/tree/master/Solutions/Morphisec) — official CCF connector + table schema this demo mirrors.
- [Create and use custom Microsoft Sentinel MCP tools (preview)](https://learn.microsoft.com/en-us/azure/sentinel/datalake/sentinel-mcp-create-custom-tool) — prerequisites, roles, and the Save-as-tool flow.
- [Enable Microsoft Sentinel data lake](https://learn.microsoft.com/en-us/azure/sentinel/datalake/sentinel-lake-onboarding)
- [sentinel-logseeder](https://github.com/javiersoriano/sentinel-logseeder) — the sample-data ingestion tool used in step 2 of Quick start.
