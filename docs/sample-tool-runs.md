# Sample tool runs — live capture

These are real results captured from a live `westus2` demo workspace after
seeding 200 rows into `MorphisecAlertsDemo_CL` via `sentinel-logseeder` and
running the KQL behind each tool directly against Log Analytics (the same
queries `scripts/publish-mcp-tools.py` ships as MCP tools). Numbers will differ
on your own seeded data — this is here so you know what "healthy" looks like.

## `morphisec-source-health`

```json
{
  "Rows": 199,
  "LastSeen": "2026-07-08T14:48:07.198Z",
  "Hosts": 5,
  "Users": 5,
  "Critical": 47,
  "High": 54,
  "Blocked": 103
}
```

## `morphisec-alert-triage` (50 rows returned — top row shown)

```json
{
  "TimeGenerated": "2026-07-08T13:58:59.132Z",
  "id": "morph-demo-1003",
  "hostname": "WS-PC02",
  "user": "admin@contoso.com",
  "action": "prevented",
  "attackSeverity": "Critical",
  "classification": "Fileless",
  "subClassification": "Process Hollowing",
  "threatSubType": "Credential Theft",
  "detectionName": "Morphisec.Injection.Gen",
  "application": "WINWORD.EXE",
  "processCommandLine": "cmd.exe /c whoami /priv",
  "parentProcessCommandLine": "cmd.exe /c start EXCEL.EXE invoice.xlsm",
  "Mitre": "{\"tactics\":[\"Impact\"],\"techniques\":[\"T1486 - Data Encrypted for Impact\"]}",
  "reviewStatus": "True Positive"
}
```

## `morphisec-lolbin-chain-hunt` (25 clusters returned — top cluster shown)

```json
{
  "application": "WINWORD.EXE",
  "attackSeverity": "Critical",
  "classification": "Fileless",
  "subClassification": "Process Hollowing",
  "threatSubType": "Credential Theft",
  "Alerts": 2,
  "Hosts": ["WS-PC02", "WS-PC01"],
  "Users": ["admin@contoso.com", "svc_web@contoso.com"],
  "Commands": ["cmd.exe /c whoami /priv", "rundll32.exe payload.dll,DllMain"],
  "Detections": ["Morphisec.Injection.Gen", "Morphisec.MTD.Gen"]
}
```

## `morphisec-host-investigation` (Hostname=WS-PC01, 42 rows returned)

Returns a per-event timeline: `TimeGenerated`, process/parent process chain,
`user`, `attackSeverity`, `Mitre`, `Url`, and `reviewStatus`, ordered newest first.

## `morphisec-user-risk-summary` (5 users ranked)

| user | Alerts | Critical | High | Blocked | Unreviewed | Hosts | RiskScore |
|---|---|---|---|---|---|---|---|
| agarcia@contoso.com | 42 | 15 | 11 | 23 | 8 | 5 | **1115** |
| admin@contoso.com | 51 | 11 | 14 | 28 | 14 | 5 | **1095** |
| jsmith@contoso.com | 41 | 8 | 14 | 23 | 10 | 5 | **905** |
| mwilson@contoso.com | 37 | 5 | 11 | 21 | 6 | 5 | **685** |
| svc_web@contoso.com | 28 | 8 | 4 | 8 | 6 | 5 | **535** |
