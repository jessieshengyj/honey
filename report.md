# Capstone Report
## 1. Problem & Stakeholders
### 1.1 Scenario: Problem & Solution
#### The Problem: 
The problem we are addressing is the lack of visibility into internet-wide scanning, which is often the first stage of a multi-stage cyber attack. Defenders currently have no way of knowing when adversaries (cyber criminals, state actors, etc.) are probing their infrastructure until the attack has already begun.
#### The Solution: Honey the Pooh
**Honey the Pooh** is a high-interaction **honeypot** designed to mimic vulnerable corporate infrastructure. It captures, aggregates, and analyzes attack traffic across multiple vectors (**SSH, RDP, HTTP/S, MySQL**) to study threat actor behavior while maintaining strict cost and safety guardrails. The platform automates the collection of intelligence by deploying scattered **honeypot nodes** that mimic a legitimate corporation ("VKJLD Systems").
#### Key Features:
* **Multi-Protocol Traps:** Simulates a full corporate stack by exposing SSH, RDP, MySQL, and HTTP/S endpoints on a single consolidated host.
* **Deceptive UI:** Uses a "Dark Mode" corporate portal and fake employee login screens to encourage credential stuffing attacks.
* **Canary Tokens:** Provides passive redirect tokens for customers to place in internal networks; access triggers an alert via our API Gateway + Lambda pipeline.
* **Operability Guardrails:** Features automated budget alerts ($55.00/mo cap) and a "Kill Switch" mechanism that can instantly terminate the infrastructure if costs or ethical boundaries are breached.
The platform relies on a serverless data pipeline (VPC Flow Logs → CloudWatch → Lambda → DynamoDB) to ingest attack data in near real-time, allowing us to generate IP watchlists and trend analysis reports.
### 1.2 The "Empty Chair": Academic Researchers
We utilized the "Empty Chair" design method to advocate for **Academic and Research Institutions**. Since these stakeholders are not present to defend themselves, there is a high risk of our system misclassifying their legitimate internet scans as malicious. To prevent reputational damage and data pollution, we implemented strict ASN and RDAP lookups (Clause 2) to ensure these actors are never flagged as threats.
### 1.3 Jurisdiction: Canadian Data Sovereignty (PIPEDA)
The system is architected to comply with the **Personal Information Protection and Electronic Documents Act (PIPEDA)**. This legal framework dictated three specific technical controls:
1. **Purpose Limitation (PIPEDA 4.4):** Legitimate engineering traffic is strictly excluded from the dataset to prevent the surveillance of our own team.
2. **Accuracy (PIPEDA 4.6):** We are legally obligated to ensure data used for classification is accurate, necessitating the protections for academic scanners.
3. **Data Minimization (PIPEDA 4.5):** We enforce a "process-and-purge" lifecycle where raw network logs are never retained for more than **24 hours**.
### 1.4 Success Metrics
We defined success by the system's ability to maintain strict operational SLOs while enforcing our "Red-Bar" ethical guardrails.
* **Cost Envelope:** ~$36.53/mo baseline (idle) with a hard kill-switch cap at $55.00/mo to prevent overrun during surges.
* **Pipeline Latency (SLO):** p95 < 60 seconds from ingestion to DynamoDB write. Latency exceeding this threshold triggers a SEV-3 alert.
* **Data Retention:** 100% compliance with the 24-hour TTL policy. Any raw network log older than 1 day is automatically purged.
* **Ethics & Accuracy:** 0% false positives for "Friendly Fire" scenarios. Engineering IPs and Academic Scanners must never be flagged as malicious, enforced by our "Red-Bar" integration tests.

## 2. Architecture & Trade-offs

## 3. Clause→Control→Test & Ethics

This section highlights the system’s most critical promises and describes how they are actually enforced in code, where enforcement occurs in the stack, and whether each promise currently fails by design (red bar) to indicate that guardrails are missing. It also summarizes the telemetry changes required to ensure that only decision-justified signals are collected—making drift and silent regressions detectable while ensuring that privacy, retention, and exclusion guarantees are observable, testable, and auditable in production.

### 3.1 Critical Promises, Enforcement Points, and Red-Bar Status
Below are the most critical promises, enforcement points, a high-level description of the test, and red-bar test statuses.

#### 3.1.1 Operational Actor Exclusion
**Promise:** Legitimate operational actors (engineering, CI/CD, EC2 provisioning IPs) must not be ingested into the fraud dataset, and any previously ingested records must be removed.

**Enforcement Points:**
* Ingestion Lambda (compute)
* Daily Aggregator Lambda (scheduled compute)
* Lambda environment configuration (exclusion list)

**Description of Test:** The test injects log events with a specific IP address. If there is a list of excluded IP subnets defined, then it verifies that a log event with an excluded IP address is not recorded into DynamoDB. Otherwise, it will try with a default IP address and ensure that the IP address is recorded into DynamoDB.

**Major Test Changes (since code submission):**
1. In the DailyAggregator Lambda, the code can be fixed by removing `current_env[env_key]` from … which will fix the aggregation bug found in the feedback.
if "EXCLUDED_IP_SUBNETS" in current_env and current_env[env_key]:
        subnets_string = current_env["EXCLUDED_IP_SUBNETS"]
        subnets = []
2. If there is a list of excluded IP subnets, the test will read and decode the list into an array of subnets, then select an excluded IP address from the list of subnets. Otherwise, it will use a pre-set default IP address. This ensures that there is no longer manual input involved in the test.

**Red-Bar Status:** Green

#### 3.1.2 Academic and Research Non-Malicious Classification
**Promise:** Traffic originating from verified academic or research institutions must not be labelled as malicious.

**Enforcement Points:**
* Ingestion Lambda (compute)

**Description of test:** The test injects a log event that uses an IP address tied to an academic institution. The test then asserts that the IP address is logged into DynamoDB, with a flag that indicates that it is non-malicious.

**Major Test Changes (since code submission):**
1. In the DailyAggregator Lambda, we implement API calls to `ipinfo.io` and `rdap.arin.net`, similar to the LogProcessor Lambda, to check and correctly label potentially misclassified IP addresses. To avoid API calls as much as possible, a DynamoDB store is also set up to store IP addresses and whether they are malicious or not. The lambda searches the DynamoDB first, before attempting an API call if necessary.  Refer to section 5.1 for the details.

**Red-bar status:** Green

#### 3.1.3 Daily Data Aggregation and Retention
**Promise:** Raw and aggregated data must not be retained for more than 24 hours. Only computed metrics are stored to avoid unnecessary retention.

**Enforcement Points:**
* Data layer (DynamoDB tables)
* Daily Aggregator Lambda (scheduled compute via EventBridge)

**Description of test:** The test injects expired raw data into the DynamoDB store containing raw data. The DailyAggregator Lambda is invoked, and the test verifies that the expired data is no longer stored and that the computed metrics are stored properly in the DynamoDB store with computed metrics. The test then does a clean-up of the necessary DynamoDB stores.

**Major Test Changes (since code submission):**
1. The test has been redesigned based on the feedback. A high-level explanation of the implementation can be found above in the description. 
2. One thing not mentioned above is a pre-test check in the test to ensure that a prior failure cannot make a rerun meaningless, and that the test never tests against an unknown state. This is done by scanning the DynamoDB tables for residual test artefacts.

**Red-bar status:** Green
### 3.2 Telemetry Matrix Changes

show the most critical promises, enforcement points, red-bar status, and telemetry matrix changes

## 4. Reliability, Cost, and Operability
The following reflection presents actionable insights at the system design and operational decision level, informed by load and chaos testing as well as cost modeling; implementation details and runbooks are documented in the repository.
### 4.1 Reliability and Chaos Testing Insights
Chaos testing confirmed that system reliability comes from capturing traffic at the network layer using VPC Flow Logs, rather than relying on individual honeypot services remaining healthy. 

Here are the key insights:
* Service failures do not cause data loss
  * When HTTP, SSH, or other services were stopped or unresponsive, inbound connection attempts were still captured via Flow Logs.
* EC2 stress is not a critical failure mode
  * CPU saturation and burst traffic degraded instance performance but did not affect log capture.
* Automatic recovery is reliable
  * IAM misconfiguration, network interruptions, and Lambda throttling caused only temporary delays.
  * Once restored, CloudWatch and Lambda backfilled queued logs without manual intervention.
* Retry behavior is safe
  * Lambda retries did not introduce duplicates due to deterministic keys and conditional writes.

It showed that the system fails softly and recovers predictably. As a result, future changes should prioritize preserving Flow Log delivery over adding redundancy at the service layer.
### 4.2 Load Testing and Scaling Behavior
Load testing evaluated whether the pipeline could handle realistic and adversarial scanning volumes without data loss. Below are the typical behavior based on traffic:
* Baseline traffic processes with minimal latency.
* Sustained spikes showed stable Lambda execution and no DynamoDB throttling.
* Short bursts increased EC2 CPU usage but did not impact ingestion or storage.

Scaling insights:
* DynamoDB on-demand capacity absorbed write bursts without tuning.
* Lambda concurrency handled backlog once limits normalized.
* No logs were dropped or duplicated across all tested scenarios.

This validated scaling through managed services rather than EC2 capacity.
### 4.3 SLO Definition and Observability Learnings
Defining SLOs clarified what healthy means for the honeypot system. Below are key insights:
* Capture availability is the primary SLO
  * Flow Log delivery and DynamoDB writes matter more than application uptime.
* Latency metrics expose early failure signals
  * p95 pipeline latency highlighted backlog and throttling before data loss occurred.
* Alerts are operationally actionable
  * Each P1/P2 alert maps directly to a runbook step, reducing response ambiguity.

SLOs helped distinguish acceptable degradation from true pipeline failure. Check out slo_alert_configuration.md for the full SLOs.
### 4.4 Cost Modeling and Financial Guardrails
Cost modeling revealed that the main financial risk is variable ingestion during large attacks, not baseline infrastructure. Below are some key insights:
* Fixed costs remain low due to EC2 consolidation and minimal persistent storage.
* CloudWatch ingestion and DynamoDB writes dominate surge costs.

As a result, the following controls were introduced to remain bounded under extreme traffic:
* Daily aggregation and purge to minimize storage costs.
* Idle vs. surge modeling to make attack-driven costs explicit.
* Kill switches and budget alerts to stop runaway costs at the source.

As a result, the system maintains a predictable baseline cost of approximately $36.53/month in idle operation, with a hard cap enforced at $55.00/month via automated and manual safeguards to prevent cost overruns during attack scenarios.
### 4.5 Operability and Runbook Insights
Operational planning clarified likely failure modes and recovery paths. Below are some insights:
* Stateless design and idempotent ingestion allow safe redeployments and retries.
* Clearly defined severity levels reduce decision time for kill switches during incidents.
* Back-pressure (rate limiting) and kill switches allow controlled degradation rather than uncontrolled failure.

## 5. Learning & Next Steps
### 5.1 Reflection on Formative Feedback
The audit process shifted our focus from "functionality" to "production readiness." We have addressed the critical deficiencies below, distinguishing between immediate code fixes and detailed architectural corrections.
Bug Fix: Aggregation Exclusion List
Deficiency: The AggregateLogs.py script contained a bug where env_key was undefined, caused by copy-pasting code from a different Lambda function. This prevented the exclusion list from loading, meaning "friendly" IPs would not be purged as promised.
The Fix: We removed the erroneous env_key reference. The aggregator now correctly loads EXCLUDED_IP_SUBNETS from the environment.
```python
# Old Code (Broken)
if "EXCLUDED_IP_SUBNETS" in current_env and current_env[env_key]:
    subnets_string = current_env["EXCLUDED_IP_SUBNETS"]


# New Code (Fixed)
if "EXCLUDED_IP_SUBNETS" in current_env:
    subnets_string = current_env["EXCLUDED_IP_SUBNETS"]
```
Design Limitation: DynamoDB Full Scans
Deficiency: We implemented the daily purge using DynamoDB.scan(). As the feedback noted, this is an O(N) operation that becomes prohibitively expensive during a high-volume attack surge.
Analysis: While the current code works for the MVP, the correct production fix is to remove the scan entirely. We have designed a migration path to use DynamoDB Time-To-Live (TTL), which allows AWS to handle data expiry automatically at zero cost, removing the need for a "purge script" altogether.
Cost Risk: Synchronous External Calls
Deficiency: The LogProcessor.py function performs blocking HTTP calls to ipinfo.io for every incoming log entry. We are paying for Lambda compute time while the script effectively "waits" for an external API to respond.
Analysis: In a surge scenario (e.g., 100k requests), mere milliseconds of latency per call would compound into hours of billable Lambda time, causing us to breach the $55.00 budget cap.
The Fix: We must refactor to an Asynchronous Enrichment pattern. The ingestion Lambda should strictly write raw logs to DynamoDB (fast & cheap), and a separate stream processor should handle the slow external lookups independently.
Operational Risk: Hardcoded Kill Switch
Deficiency: Our emergency_terminate.sh script relies on hardcoded Instance IDs (e.g., i-0e77...). If we redeploy infrastructure, the IDs change, causing the kill switch to fail.
Analysis: We identified that the script must be updated to use Dynamic Tagging. The corrected logic queries AWS for instances tagged Project=HoneyThePooh and KillSwitch=true, ensuring the script automatically discovers and terminates the correct active nodes regardless of deployment history.
Data Integrity: Timezone Handling (DST)
Deficiency: LogProcessor.py uses a fixed offset (start_utc + PACIFIC_OFFSET) which fails to account for Daylight Saving Time, leading to one-hour data discrepancies twice a year.
The Fix: We must replace the hardcoded offset with the zoneinfo library to automatically handle DST transitions.
```python
# OLD (Fixed Offset - Flawed)
start_pacific = (start_utc + PACIFIC_OFFSET).strftime("%Y-%m-%d %H:%M:%S")


# NEW (ZoneInfo - Correct)
from zoneinfo import ZoneInfo
PACIFIC_TZ = ZoneInfo("America/Los_Angeles")
start_pacific = start_utc.astimezone(PACIFIC_TZ).strftime("%Y-%m-%d %H:%M:%S")
```
### 5.2 GenAI Collaboration
We used Generative AI to speed up development, but treated it as an untrusted contributor -- requiring strict "Red Teaming" to catch critical design errors (see docs/ai_collaboration_log.md for the complete log).
* **Credibility:** Gemini 3 Pro generated the deceptive HTML templates that significantly improved the honeypot's realism.
* **Resilience & Cost:** ChatGPT designed our chaos experiments and caught a critical omission in our budget (EBS Root Volumes), preventing us from under-reporting costs.
* **The Lesson:** AI often suggested "correct" but unscalable code (like synchronous API calls). We learned to explicitly prompt for high-volume constraints to avoid these naive implementations.
### 5.3 Next Steps
To resolve the remaining "Amber" verdicts, we will prioritize:
1. **Refactor Lifecycle:** Replace the expensive `AggregateLogs` scan with **DynamoDB Time-To-Live (TTL)** for zero-cost, serverless data expiry.
2. **Async Enrichment:** Decouple `LogProcessor` from `ipinfo.io`. We will write raw logs first and use DynamoDB Streams to trigger enrichment, removing latency from the ingestion path.
3. **Implement Timezone Fix:** Apply the `zoneinfo` logic detailed above to ensure precise 24-hour retention compliance year-round.
4. **Automated Harness:** Deprecate local scripts for a Terraform-based test harness that automatically validates guardrails on deployment.



## Appendix: File References
Design & Architecture:<br> [docs/design-documents/ArchitectureDesignRecord.md](docs/design-documents/ArchitectureDesignRecord.md), [docs/design-documents/TrustModel.md](docs/design-documents/TrustModel.md), [docs/design-documents/ApiDocumentation.md](docs/design-documents/ApiDocumentation.md)

Guardrails & Ethics:<br> [docs/guardrails_and_clause_control_test/clause-control-test.md](docs/guardrails_and_clause_control_test/clause-control-test.md), [docs/guardrails_and_clause_control_test/telemetry_matrix.md](docs/guardrails_and_clause_control_test/telemetry_matrix.md), [docs/guardrails_and_clause_control_test/ethics_debt_ledger.md](docs/guardrails_and_clause_control_test/ethics_debt_ledger.md)

Cost & Operability:<br> [docs/cost-operability/cost-model.md](docs/cost-operability/cost-model.md), [docs/cost-operability/kill_switches.md](docs/cost-operability/kill_switches.md), [docs/cost-operability/incident_response_playbook.md](docs/cost-operability/incident_response_playbook.md), [docs/cost-operability/scripts/emergency_terminate.sh](docs/cost-operability/scripts/emergency_terminate.sh)

Reliability:<br> [docs/reliability-scaling/slo_alert_configuration.md](docs/reliability-scaling/slo_alert_configuration.md), [docs/reliability-scaling/chaos_load_test_notes.md](docs/reliability-scaling/chaos_load_test_notes.md), [docs/reliability-scaling/dr_runbook.md](docs/reliability-scaling/dr_runbook.md), [docs/reliability-scaling/idempotency_plan.md](docs/reliability-scaling/idempotency_plan.md)

Implementation:<br> [setup/lambda_code/ (LogProcessor.py, AggregateLogs.py)](setup/lambda_code/), [setup/http_server_setup/](setup/http_server_setup/)

Testing:<br> [test/excluded_ip_test.py (Internal Traffic Exclusion)](test/excluded_ip_test.py), [test/academic_institution_not_flagged.py (Empty Chair)](test/academic_institution_not_flagged.py), [test/data_retention.py (Retention)](test/data_retention.py)

GenAI:<br> [docs/ai_collaboration_log.md](docs/ai_collaboration_log.md)

