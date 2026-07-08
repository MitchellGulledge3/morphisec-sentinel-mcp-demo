# Morphisec MCP tools — use cases

Each tool answers one investigative question a SOC analyst, IR responder, or
Morphisec admin would otherwise have to hand-write KQL for.

## 1. `morphisec-source-health`

**Underlying table:** `MorphisecAlertsDemo_CL`

**What it answers:**
- Is Morphisec data actually flowing into this workspace right now?
- How many hosts and users have generated alerts in the lookback window?
- What's the Critical/High/Blocked mix?

**Agent prompt that maps here:** *"Is Morphisec data healthy in this workspace?"*

Run this first, always — every other tool assumes the pipeline is live.

## 2. `morphisec-alert-triage`

**Underlying table:** `MorphisecAlertsDemo_CL`

**What it answers:**
- What are today's highest-severity Morphisec preventions/detections?
- What process, parent process, signatures, and MITRE techniques are involved?
- Has this alert already been reviewed?

**Agent prompt that maps here:** *"What are the top Morphisec alerts I should triage right now?"*

## 3. `morphisec-lolbin-chain-hunt`

**Underlying table:** `MorphisecAlertsDemo_CL`

**What it answers:**
- Are Office documents spawning PowerShell, cmd, mshta, regsvr32, or rundll32?
- Which of these living-off-the-land chains repeat across multiple hosts/users?
- What MITRE techniques and detection names are tied to each cluster?

**Why it's MCP-shaped instead of raw KQL:** rather than one row per alert, this
clusters by `application` + `attackSeverity` + `classification` so an agent
gets attack *patterns*, not a firehose.

**Agent prompt that maps here:** *"Hunt for LOLBin abuse patterns in the last 24 hours."*

## 4. `morphisec-host-investigation`

**Underlying table:** `MorphisecAlertsDemo_CL`

**What it answers:**
- Given a specific host, what's the full alert timeline?
- What process chains, signatures, URLs, and MITRE techniques touched this host?
- What's the review status of each event?

**Agent prompt that maps here:** *"Investigate everything Morphisec has seen on WS-PC01."*

## 5. `morphisec-user-risk-summary`

**Underlying table:** `MorphisecAlertsDemo_CL`

**What it answers:**
- Which users are generating the riskiest Morphisec alerts?
- How many hosts has each risky user touched?
- How many of their alerts are still unreviewed?

**Scoring:** `RiskScore = Critical×40 + High×20 + Blocked×10 + Unreviewed×5 + HostsTouched×5`

**Agent prompt that maps here:** *"Which users should we force a re-authentication on today?"*
