# Call runbook — recommended demo flow

A suggested order for a live walkthrough (also encoded in `present.py`):

1. **`morphisec-source-health`** — prove data is flowing before anything else.
   *"Is Morphisec data healthy in this workspace?"*
2. **`morphisec-alert-triage`** — show the prioritized queue.
   *"What should the SOC triage first?"*
3. **`morphisec-lolbin-chain-hunt`** — zoom into repeating attack patterns.
   *"Are there any repeating LOLBin chains worth escalating?"*
4. **`morphisec-host-investigation`** — pick a host surfaced in step 2 or 3.
   *"Walk me through everything that happened on WS-PC01."*
5. **`morphisec-user-risk-summary`** — close the loop on accountability.
   *"Which user should we force to re-authenticate today?"*

## Cross-vendor scenario

Morphisec's endpoint prevention telemetry becomes more valuable paired with
other signal sources already in the same workspace:

```text
Morphisec blocks a credential-theft LOLBin chain on a host
    → Identity/Entra sign-in logs confirm the same user had an anomalous sign-in
        → A backup/recovery tool (e.g. Veeam, Rubrik) confirms a clean restore point exists
            → Security Copilot recommends isolating the host + forcing re-auth
```

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `publish-mcp-tools.py` fails with 401/403 | Your signed-in identity lacks Security Operator/Admin, or the workspace doesn't have Sentinel data lake enabled (see README prerequisites). |
| `terminal_demo.py` (live mode) raises `ValueError: Set either collection or server_url.` | Make sure `MCP_COLLECTION` is set in `.env`, or pass `--mock` to rehearse offline first. |
| Tools return 0 rows | LogSeeder ingestion has ~5–10 min latency; wait and retry. Also double-check `workspaceId` matches the workspace you actually seeded. |
| `az account get-access-token --resource 4500ebfb-...` fails | Run `az login` again — this resource ID is Sentinel Platform Services, a separate audience from `management.azure.com`. |
