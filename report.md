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
### 2.1 Final Design End-to-End Flow and Responsibilities
* **Capture:** VPC Flow Logs continuously record inbound network traffic on the honeypot’s ENIs, independent of service health. This makes the telemetry resilient to application-level failures (e.g., HTTP daemon down) and focuses reliability on the network-level delivery pipeline.
* **Ingest:** CloudWatch Logs subscriptions deliver batches of flow records to LogProcessor. Batches may arrive out of order or be retried; ingestion logic is designed to be idempotent and tolerant to duplicates.
* **Parse & Guardrails:** LogProcessor decodes base64-gzip payloads, parses individual flow lines, and applies guardrails:
  * EXCLUDED_IP_SUBNETS deny-list prevents “friendly fire” (engineering, CI/CD, provisioning ranges) from ever entering the threat dataset.
  * Academic/research classification uses external org/ASN lookups (e.g., ipinfo/RDAP) to flag or downgrade traffic that is likely non-malicious, protecting the “empty chair” stakeholder.
* **Persist (raw telemetry):** Parsed events are written with deterministic keys or unique IDs to a ParsedLogs table. Fields include srcaddr, dstport, protocol, packets/bytes, and human-readable timestamps. Timestamps are converted to a local operating timezone; the correct approach is to use timezone-aware conversion (DST-safe) rather than fixed offsets.
* **Aggregate & Retain:** A daily AggregateLogs function performs full-table scans of recent raw rows, groups by srcaddr × dstport, and upserts aggregate counters like bytes_total, records_total, last_seen into an aggregate table. It then deletes raw rows to enforce short retention and minimize storage costs.
* **Operate:** SLOs emphasize pipeline continuity (delivery → processing → writes) and p95 latency. Kill switches and back-pressure limit spend during surges. Idempotency and least-privilege IAM reduce risk in failure and retry scenarios.
### 2.2 Key Decisions: What We Locked In and Why
* **Serverless ingestion:** Use Lambda triggers from CloudWatch Logs for event-driven parsing. This avoids maintaining long-running collectors, auto-scales by default, and keeps compute costs proportional to traffic.
* **DynamoDB for telemetry:** Persist parsed items and aggregated summaries with atomic updates (e.g., if_not_exists counters) and predictable low-latency reads/writes. This is well-suited to key-based aggregation and simple access paths.
* **Inline enrichment for guardrails:** Perform org/ASN lookups in LogProcessor to ensure academic/research traffic isn’t misclassified. Guardrails are applied at the first point of decision, minimizing downstream corrections and ethical risk.
* **Scan-based daily aggregation:** Favor simplicity: one scheduled function scans the raw table, aggregates, and purges to meet short retention. This matches known modest traffic and keeps the implementation easy to test and reason about.
* **Config via environment variables:** Manage controls such as EXCLUDED_IP_SUBNETS in function environment configuration to enable quick, safe edits without redeploys.
* **Intentional exposure with isolation:** Permit 0.0.0.0/0 inbound to the honeypot’s service ports to attract scanners; strictly isolate the honeypot (dedicated VPC/subnets), constrain egress, and apply least-privilege IAM to prevent lateral movement.
### 2.3 Why These Choices Stuck: Constraints and Outcomes
* **Production-ready MVP:** Lambda + DynamoDB minimized operational overhead and let the team prove reliability of network-level capture quickly, which is central to the design.
* **Predictable cost envelope:** A single consolidated host and serverless processing held idle spend around the desired baseline, with explicit guardrails for surge scenarios.
* **Guardrail correctness over convenience:** Doing enrichment in-line eliminated lag between capture and classification, ensuring “empty chair” protections from day one.
* **Reduced coordination complexity:** A daily aggregator avoided multi-stage orchestration while satisfying privacy-driven short retention and keeping runbooks simple.
### 2.4 Trade-offs: Explicitly Accepted Costs and Limitations
* **Simplicity vs scale:** Full-table scans are straightforward but scale poorly. At ~10× traffic, reads and compute time can balloon. A move to TTL + Streams or time-windowed queries is planned as scale or cost requires.
* **Latency vs accuracy:** Inline external lookups increase ingest latency and risk rate limiting/outages. Accuracy and ethics are prioritized now; caching or asynchronous enrichment will reclaim latency later.
* **Cost vs forensic depth:** Deleting raw rows after aggregation limits storage spend and privacy exposure, but reduces forensic fidelity. Optional archival to an object store can restore depth if needed.
* **Exposure vs containment:** The honeypot welcomes malicious traffic; isolation and egress-deny are non-negotiable. Kill switches and rate limiting are necessary to cap spend and bound blast radius.
### 2.5 Alternatives considered: rationale for deferrals
* **DynamoDB Streams + incremental aggregation:** Pros: near-real-time aggregates, no scans, lower read costs. Cons: added orchestration (ordering, idempotency, shards), more complex failure handling. Deferred until traffic or cost justify.
* **Asynchronous enrichment with caching:** Pros: decouples ingest from slow external calls; resilient to third-party outages; lower p95 latency. Cons: introduces a new processor, DLQs, cache warmup/invalidation concerns. Planned as a next step.
* **Time-series DB or S3 + query engine:** Pros: better analytics at scale, native time-window tools, cost-effective for large volumes. Cons: higher ops complexity and shift away from key-value atomic updates suited to the current aggregates.
* **Multi-node honeypots:** Pros: more decoy diversity; Cons: higher fixed costs (IPs, EBS, ops), marginal telemetry gain vs the network-level capture already in place.
### 2.6 Reliability & Operability: how it stays healthy
* **Idempotency patterns:** Deterministic identifiers and conditional writes make retries safe. Duplicate CloudWatch batches do not create duplicate rows.
* **SLOs centered on pipeline health:** Flow-log delivery, Lambda processing success, DynamoDB write availability, and p95 ingest latency define “healthy.” Alerts map directly to runbook steps to reduce response ambiguity.
* **Back-pressure and kill switches:** Rate limiting slows attackers to reduce ingestion volume and CPU pressure. Budget alerts and manual kill scripts stop runaway costs or ethical violations early.
* **DST-safe timekeeping:** Replace fixed offsets with timezone-aware conversion so 24-hour retention and daily windows are always correct across DST transitions.
### 2.7 Risks & mitigations: explicit stance
* **External dependency risk:** Third-party lookups can fail or be throttled. Mitigate with caching, timeouts, circuit breakers, and an async processor that retries safely off the critical path.
* **Scan-cost blowups:** Table scans can spike read costs during surges. Mitigate by enabling TTL on raw rows, adding time-based partitioning or secondary indexes, and phasing in Streams for incremental aggregation.
* **Misclassification harm:** Academic/friendly-fire mistakes carry reputational and ethical risk. Mitigate with strict guardrails, observable test coverage, and data minimization (short retention).
* **Operational drift:** IAM, subscriptions, or environment values can drift. Mitigate with least-privilege policies, configuration checks, and automated tests validating guardrail behavior.
### 2.8 Future evolution: clear upgrade path
* **Introduce TTL + Streams:** Expire raw rows automatically; process incremental updates via Streams to maintain aggregates without scans.
* **Move enrichment off-path:** Write first, enrich later using a stream processor and cache store; handle third-party outages without blocking ingestion.
* **Optional archival:** Add a forked sink to low-cost object storage before deletion to preserve forensic depth when justified.
* **Automate guardrail validation:** Provision a deploy-time test harness that injects synthetic events to confirm exclusions, academic flags, retention, and latency.

## 3. Clause→Control→Test & Ethics

This section highlights the system’s most critical promises, describing where enforcement occurs in the stack, and whether each red-bar test is red, amber, or green. It also summarizes the telemetry changes and ethics debt ledger changes that have been made since our last milestone.

### 3.1 Critical Promises, Enforcement Points, and Red-Bar Status
Below are the most critical promises, their enforcement points, a high-level description of the test, major changes, and red-bar test statuses.

#### 3.1.1 Operational Actor Exclusion
**Promise:** Legitimate operational actors (engineering, CI/CD, EC2 provisioning IPs) must not be ingested into the fraud dataset, and any previously ingested records must be removed.

**Enforcement Points:**
* Ingestion Lambda (compute)
* Daily Aggregator Lambda (scheduled compute)
* Lambda environment configuration (exclusion list)

**Description of Test:** The test injects log events with a specific IP address. If there is a list of excluded IP subnets defined, then it verifies that a log event with an excluded IP address is not recorded into DynamoDB. Otherwise, it will try with a default IP address and ensure that the IP address is recorded into DynamoDB.

**Major Test Changes (since code submission):**
1. In the DailyAggregator Lambda, the code bug can be fixed by removing `current_env[env_key]` from:
```python
if "EXCLUDED_IP_SUBNETS" in current_env and current_env[env_key]:
        subnets_string = current_env["EXCLUDED_IP_SUBNETS"]
        subnets = []
```
2. If there is a list of excluded IP subnets, the test will read and decode the list into an array of subnets, then select an excluded IP address from the list of subnets. Otherwise, it will use a pre-set default IP address. This ensures that there is no longer manual input involved in the test. More details can be found under Section 5.1 "Manual Input in Test".

**Red-Bar Status:** Green

#### 3.1.2 Academic and Research Institutions Non-Malicious Classification
**Promise:** Traffic originating from verified academic or research institutions must not be labelled as malicious.

**Enforcement Points:**
* Ingestion Lambda (compute)

**Description of test:** The test injects a log event that uses an IP address tied to an academic institution. The test then asserts that the IP address is logged into DynamoDB, with a flag that indicates that it is non-malicious.

**Major Test Changes (since code submission):**
1. In the DailyAggregator Lambda, we implement API calls to `ipinfo.io` and `rdap.arin.net`, similar to the LogProcessor Lambda, to check and correctly label potentially misclassified IP addresses. To address the use of synchronous API calls, we plan to move to using a local cache and asynchronous enrichment, so log processing never blocks on external services. More details can be found under Section 5.1 "Synchronous External Calls"

**Red-bar status:** Amber (due to inefficient API calls)

#### 3.1.3 Daily Data Aggregation and Retention
**Promise:** Raw and aggregated data must not be retained for more than 24 hours. Only computed metrics are stored to avoid unnecessary retention.

**Enforcement Points:**
* Data layer (DynamoDB tables)
* Daily Aggregator Lambda (scheduled compute via EventBridge)

**Description of test:** The test injects expired raw data into the DynamoDB store containing raw data. The DailyAggregator Lambda is invoked, and the test verifies that the expired data is no longer stored and that the computed metrics are stored properly in the DynamoDB store with computed metrics. The test then does a clean-up of the necessary DynamoDB stores.

**Major Test Changes (since code submission):**
1. The test has been redesigned based on the feedback. A high-level explanation of the implementation can be found above in the description as well as under Section 5.1 "Data Retention Clean Up". 
2. One additional aspect not mentioned is a pre-test validation step that scans the DynamoDB tables for residual test artefacts, ensuring that a prior failed run cannot contaminate subsequent executions and that the test never runs against an unknown or polluted state.

**Red-bar status:** Green* (Will need to refactor when the code is refactored to use TTLs in the future)

### 3.2 Telemetry Matrix Changes

The telemetry matrix has been slightly updated to ensure consistency in the data retention policy, which we have decided to be 24 hours for both raw and aggregated data.

| Data Collected                     | Value       | Invasiveness | Effort  | Decision                                                |
| ---------------------------------- | ----------- | ------------ | ------- | ------------------------------------------------------- |
| Source IP                          | Very High   | High         | Low     | ⚠ Keep, but raw and aggregated data retention limited to 24 hours only |
| PTR / Reverse DNS                  | High        | Low          | Low–Med | ✔ Keep                                                  |
| Payload fields / protocol messages | Medium–High | Medium–High  | Medium  | ⚠ Keep only metadata; strip content                     |
| GeoIP Country                      | Medium      | Medium       | Low     | ⚠ Keep aggregated                                       |
| Exact user geolocation             | Medium      | High         | Medium  | ❌ Drop (only country-level GeoIP is needed)            |
| Autonomous System Number (ASN)     | High        | Medium       | Low     | ⚠ Keep aggregated                                       |
| Port, protocol, bytes, packets     | High        | Low          | Low     | ✔ Keep                                                  |
| Academic IP classification flag    | Medium      | Low          | Low     | ✔ Keep                                                  |
| Honeypot region + service type     | High        | Low          | Low     | ✔ Keep                                                  |
| Latency / timing signals           | Medium      | Low          | Low–Med | ✔ Keep                                                  |
| Device or user identifiers         | Low         | High         | Medium  | ❌ Drop (not needed for honeypots)                      |
| Whether the IP is excluded         | High        | Low          | Low     | ✔ Keep                                                  |
| CloudWatch Logs metadata unrelated to VPC flows | Low | Low     | Low     | ❌ Drop                                                 |

### 3.3 Ethics Debt Ledger Changes

Compared to the code portion of the project, there are not that many major changes to the ethics debt ledger, as many of the issues identified had to do with the tests being too performative (weak “mock” tests) or otherwise flaky/inconsistent, rather than our identification of ethical issues themselves. After rewriting our tests as mentioned in other sections of this report, the entries in the ethics debt ledger should be more strongly enforced.

| Harm / Stakeholder               | Description                                                                                                                                                     | Owner                      | Planned Fix                                                                                                                         | Associated Test                                                  |
| -------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------- |
| Academic / Research Institutions | Avoid incorrectly flagging academic/research IPs as malicious; mislabeling may harm reputation or research operations.                                          | Security / DevOps          | Maintain and regularly update the academic/research IP allowlist. Review suspicious IPs periodically and refine reverse-DNS checks. | `test/academic_institution_not_flagged.py` |
| All Users / GDPR Compliance      | Raw logs must not persist longer than defined retention of 24 hours; retaining PII longer than allowed could violate GDPR or local privacy laws.                            | Data Platform / Compliance | Enforce DynamoDB TTL, Glue/RDS purge jobs, and S3 lifecycle rules. Audit logs monthly.                                              | `test/data_retention.py`               |
| End Users / Exclusion Lists      | IPs explicitly excluded from monitoring (e.g., internal or trusted sources) must not be processed or flagged; failure could breach trust or violate agreements. | Security / DevOps          | Maintain exclusion lists, validate log ingestion against the list, and ensure Lambda skips excluded IPs.                            | `test/excluded_ip_test.py`                 |
| Users / Transparency                | Users whose traffic is logged should have confidence their IPs are correctly categorized (malicious vs. safe); mislabeling could undermine trust. | Security / DevOps          | Add logging/monitoring of all labeling decisions and implement periodic review of classification heuristics.                    | `test/academic_institution_not_flagged.py`, `test/excluded_ip_test.py` |
| All Users / Bias & Fairness         | Edge cases like VPNs, proxy IPs, or mobile carriers could be miscategorized, leading to unequal treatment.                                        | Security / Product         | Maintain heuristics that detect ranges likely to include benign users; review misclassification events weekly.                  | `test/excluded_ip_test.py`                                   |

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
* **Bug Fix:** Aggregation Exclusion List
  * **Deficiency:** The `AggregateLogs.py` script contained a bug where `env_key` was undefined, caused by copy-pasting code from a different Lambda function. This prevented the exclusion list from loading, meaning "friendly" IPs would not be purged as promised.
  * **The Fix:** We removed the erroneous `env_key` reference. The aggregator now correctly loads `EXCLUDED_IP_SUBNETS` from the environment.
```python
# Old Code (Broken)
if "EXCLUDED_IP_SUBNETS" in current_env and current_env[env_key]:
    subnets_string = current_env["EXCLUDED_IP_SUBNETS"]


# New Code (Fixed)
if "EXCLUDED_IP_SUBNETS" in current_env:
    subnets_string = current_env["EXCLUDED_IP_SUBNETS"]
```
* **Design Improvement:** Academic Institution Classification in Aggregator
  * **Deficiency:** The `AggregateLogs.py` does not include any logic for re-classifying academic IPs, relying solely on the `malicious` flag set by `LogProcessor.py`. If a malicious IP was mistakenly labeled non-malicious by LogProcessor, this wouldn't be corrected at the aggregation stage.
  * **The Fix:** We implement similar logic that was implemented in the LogProcessor, where we check whether the IP address is from an academic institution via a ASN and RDAP lookup.

* **Manual Input Fix:** Manual Input in Test
  * **Deficiency:** The `excluded_ip_test.py` explicitly uses a placeholder `"<ANY_IP_ADDRESS_IN_EXCLUSION_LIST>"`. This forces the developer to manually input an IP address, which introduces human error and undermines automated verification.
  * **The Fix:** The manual input is removed by dynamically selecting an excluded IP address. Below describes the general process:
    1. At the beginning of the test, assign a default IP address to the `ip_address` variable. This is used for testing when there are no excluded IP subnets, as described in the test in Section 3.1.1.
    2. Get the environment variable for the LogProcessor Lambda via `get_function_configuration`.
    3. Check that the environment variable `'EXCLUDED_IP_SUBNETS'` exists and isn't an empty string.
    4. If true, the environment variable string is split into a list of subnets. A valid IP address is selected from one of the subnets and assigned to `ip_address`.
```python
# New Code
ip_address = "198.168.66.69" # Any random IP
current_config = lambda_client.get_function_configuration(
    FunctionName="LambdaProcessLogs"
)

current_env = current_config.get("Environment", {}).get("Variables", {})

test_exclusion = False

if "EXCLUDED_IP_SUBNETS" in current_env:
    subnets_string = current_env["EXCLUDED_IP_SUBNETS"]
    subnets = []

    for cidr in subnets_string.split(","):
        cidr = cidr.strip()
        if cidr:
            try:
                subnets.append(ipaddress.ip_network(cidr))
            except ValueError:
                # Ignore malformed entries
                pass
    if subnets:
        test_exclusion = True
        net = subnets[0]
        if net.num_addresses == 1:  # /32
            ip_address = str(net.network_address)
        else:
            ip_address = str(next(net.hosts()))
```
* **Test Design Flaw:** Data Retention Clean-Up
  * **Deficiency:** The `data_retention.py` test also lacks cleanup logic, meaning a failed run could leave behind old data, leading to a "silent green bar" on subsequent runs if the user doesn't manually clean the DynamoDB table.
  * **The Fix:** The test has been refactored to do the following:
    1. Create expired mock raw data. Ensure that the data is created with an IP address within a TEST-NET subnet (e.g. 192.0.2.1).
    2. Check that the DynamoDB stores for raw data and aggregated data do not already contain the expired mock data.
    3. Insert expired mock data into the DynamoDB store containing raw data.
    4. Invoke the DailyAggregator lambda using the `invoke` function from `boto3.client("lambda")`.
    5. Assert that the mock data was deleted from the raw data DynamoDB store and the computed metrics is updated to reflect the daily aggregation.
    6. Do any clean-up for the test by deleting the mock data from the raw data DynamoDB store and/or the revert the computed metric change from the aggregation.
  * **Analysis:** The updated test fixes the issue by forcing the retention control to execute against a known, reproducible condition. By explicitly inserting expired records before the test runs, the precondition for deletion is guaranteed, ensuring the retention logic must be exercised on every execution. Invoking the retention function and then asserting that those specific records are deleted validates behavior rather than merely observing the absence of old data. Finally, isolating or cleaning up test data restores a known baseline between runs, preventing failures from disappearing naturally over time. As a result, a green test now reliably indicates that the retention mechanism is functioning correctly, rather than coincidentally passing because no expired data happened to be present.

* **Design Limitation:** DynamoDB Full Scans
  * **Provided Feedback:** "The AggregateLogs.py performs a full table scan (raw_table.scan()) on ParsedLogs to find items for aggregation and deletion. For a system designed to ingest potentially large volumes of attack data, this approach is highly inefficient, costly, and will not scale. It suggests a simplified understanding of DynamoDB's capabilities"
  * **Deficiency:** We implemented the daily purge using `DynamoDB.scan()`. As the feedback noted, this is an O(N) operation that becomes prohibitively expensive during a high-volume attack surge.
  * **Analysis:** Regarding using **Time-To-Lives (TTLs)**, we agree that using TTLs rather than purges would be more efficient. We originally came to the decision of using a purge rather than TTLs due to mistakenly thinking that there would be edge cases where the daily aggregator would run twice on the same data, however as long as the daily aggregator time remains consistent day to day (which is a reasonable assumption to make), the daily purge is not needed and is less efficient that TTLs thus we agree that we should be using TTLs instead of performing a daily purge. Whilst we agree that table scans are inefficient, we believe this would be ok even in production as the expected traffic is not expected to be very high as described in the feedback. The traffic experienced by our MVP is exactly the traffic that will be received in our production as it is relying solely on scanners to generate traffic, which our MVP captures exactly thus this notion that this method will not be able to handle the traffic in production, as the amount of data generated will not increase as our MVP experiences the exact amount of traffic. We could have considered alternative flows such as sending the VPC flow logs to S3 then running AWS Athena to query those logs, however this not only increases complexity, it has other cost considerations with Athena since given the traffic we encountered we determined that we could run all of the processing via lambda free tier lowering the cost, and as we are only storing the aggregated data long term (the temporary logs are only stored for a day) this keeps our storage costs low too. The biggest determining factor was that we know exactly what our expected traffic is going to look like, thus we modeled our architecture keeping the cost low given the amount of traffic we expect, and whilst keeping the important summarized data easily accessible.
* **Design Flaw:** Environment Variable Exclusion List
  * **Provided Feedback:** "The `clause-control-test.md` clearly outlines the need for IP exclusion during daily aggregation. What specific code mechanism is intended to implement this, and if that mechanism relies on environment variables, how can you ensure they are correctly loaded and utilized across different Lambda functions?"
  * **Deficiency:** We implemented the exclusion list in an environment variable in a Lambda.
  * **The Fix:** We moved the excluded IP subnet configuration out of individual Lambda environment variables and into AWS Systems Manager Parameter Store, using a single, shared parameter (/config/excluded_ip_subnets) that all Lambdas can read at runtime. Each Lambda independently fetches and parses the subnet list when needed, making the configuration a centrally managed, auditable piece of infrastructure rather than a function-specific setting.
  * **Analysis:** After thinking through how we could be storing the environment variable effectively, we chose to scrap our original idea and try to move the environment variable into the AWS Systems manager Parameter Store. The thought process was that storing the exclusion list inside the LogProcessor Lambda’s environment tightly coupled policy configuration to a single function, forcing other Lambdas to either duplicate configuration, gain permission to inspect another Lambda’s settings, or risk configuration drift if more than one lambda starts storing environment variables. Any change requires a redeploy, and makes auditing and testing harder. Additionally, it would be harder to maintain as it would require noting where all current and future environment variables lived. By moving the configuration to Parameter Store, we can eliminate cross-Lambda coupling, avoid redeploys for policy updates, ensure all Lambdas read from the same source of truth, and make the exclusion policy explicitly managed, reviewable, and testable as part of infrastructure rather than hidden inside function configuration.
* **Cost Risk:** Synchronous External Calls
  * **Deficiency:** The `LogProcessor.py` function performs blocking HTTP calls to `ipinfo.io` for every incoming log entry. We are paying for Lambda compute time while the script effectively "waits" for an external API to respond.
  * **The Fix:** We must refactor to an Asynchronous Enrichment pattern. The log ingestion pipeline is restructured to remove all synchronous external IP intelligence lookups from the hot path. Instead of calling `ipinfo.io` or `rdap.arin.net` during log processing, the system performs a fast, local DynamoDB lookup keyed by IP address to retrieve cached metadata such as ASN, organization, and country. When an IP is not found in the cache, the log record is ingested immediately with the IP marked as “unknown,” and the IP is asynchronously queued for enrichment. A separate enrichment Lambda processes queued IPs in batches, applies rate limits when calling external services, and writes the results back to the DynamoDB cache with a TTL to ensure periodic refresh and prevent stale data.
  * **Analysis:** In a surge scenario (e.g., 100k requests), mere milliseconds of latency per call would compound into hours of billable Lambda time, causing us to breach the $55.00 budget cap. As such, the design described above fully decouples log ingestion from third-party network dependencies, eliminating latency and failure modes caused by synchronous external API calls. Ingestion reliability no longer depends on external service availability or rate limits, ensuring logs are processed deterministically even during outages. By isolating enrichment into an asynchronous, rate-controlled subsystem, the system reduces cost through caching, and improves observability and auditability of enrichment behavior. Thus, this restores the invariant that the hot path remains fast, predictable, and internally controlled, while external dependencies are confined to a cold path designed to tolerate delay and failure.
* **Test Automation:** Automation of Tests
  * **Deficiency:** `test/excluded_ip_test.py`, `test/academic_institution_not_flagged.py`, and `test/data_retention.py` have no automation harness or CI wiring and exist only as Lambda handler scripts, severely limiting their utility.
  * **The Fix:** The project replaces ad-hoc, developer-run local scripts with a Terraform-managed automated test harness that is provisioned alongside the production infrastructure. It is version-controlled, reproducible, and deployed in the same environment as the system it validates.
  * **Analysis:** At deployment time, the test harness injects synthetic, controlled events into the system to actively verify that critical guardrails are enforced. Rather than relying on manual execution or implicit assumptions about correctness, the harness defines explicit guardrail tests as deployable resources that run whenever the system is created or updated. 
* **Operational Risk: Hardcoded Kill Switch**
  * **Deficiency:** Our current `emergency_terminate.sh` script relies on hardcoded Instance IDs (e.g., `i-0e77...`). If we redeploy infrastructure, the IDs change, causing the kill switch to fail.
  * **The Fix:** Our solution is to replace the static ID list with Dynamic Tagging. We have designed the new logic to utilize the AWS CLI to query for instances with the tags `Project=HoneyThePooh` and `KillSwitch=true`. This query will run at execution time to generate the target list dynamically, ensuring the script always targets the current deployment.
  * **Analysis:** This strategy eliminates the fragility of the current implementation. By targeting persistent tags rather than temporary IDs that change with every deployment, the kill switch becomes reliable. This ensures that in a future "runaway cost" event, the operator can successfully terminate the cluster even if the underlying instances have been autoscaled or redeployed since the script was written.
* **Data Integrity:** Timezone Handling (DST)
  * **Deficiency:** `LogProcessor.py` uses a fixed offset `(start_utc + PACIFIC_OFFSET)` which fails to account for Daylight Saving Time, leading to one-hour data discrepancies twice a year.
  * **The Fix:** We replace the hardcoded offset with the `zoneinfo` library to automatically handle DST transitions.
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
To resolve the remaining issues, we will prioritize:
1. **Refactor Lifecycle:** Replace the expensive `AggregateLogs` scan with **DynamoDB Time-To-Live (TTL)** for zero-cost, serverless data expiry.
2. **Async Enrichment:** Decouple `LogProcessor` from `ipinfo.io`. We will write raw logs first and use DynamoDB Streams to trigger enrichment, removing latency from the ingestion path.
3. **Automated Harness:** Deprecate local scripts for a Terraform-based test harness that automatically validates guardrails on deployment.
4. **Migrate IP subnet exclusion list:** Move the IP address exclusion list from the LogProcessor lambda to AWS Systems Manager Parameter Store.



## Appendix: File References

**Design & Architecture**
* [`docs/design-documents/ArchitectureDesignRecord.md`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/blob/main/docs/design-documents/ArchitectureDesignRecord.md)
* [`docs/design-documents/TrustModel.md`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/blob/main/docs/design-documents/TrustModel.md)
* [`docs/design-documents/ApiDocumentation.md`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/blob/main/docs/design-documents/ApiDocumentation.md)

**Guardrails & Ethics**
* [`docs/guardrails_and_clause_control_test/clause-control-test.md`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/blob/main/docs/guardrails_and_clause_control_test/clause-control-test.md)
* [`docs/guardrails_and_clause_control_test/telemetry_matrix.md`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/blob/main/docs/guardrails_and_clause_control_test/telemetry_matrix.md)
* [`docs/guardrails_and_clause_control_test/ethics_debt_ledger.md`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/blob/main/docs/guardrails_and_clause_control_test/ethics_debt_ledger.md)

**Cost & Operability**
* [`docs/cost-operability/cost-model.md`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/blob/main/docs/cost-operability/cost-model.md)
* [`docs/cost-operability/kill_switches.md`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/blob/main/docs/cost-operability/kill_switches.md)
* [`docs/cost-operability/incident_response_playbook.md`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/blob/main/docs/cost-operability/incident_response_playbook.md)
* [`scripts/emergency_terminate.sh`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/blob/main/scripts/emergency_terminate.sh)

**Reliability**
* [`docs/reliability-scaling/slo_alert_configuration.md`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/blob/main/docs/reliability-scaling/slo_alert_configuration.md)
* [`docs/reliability-scaling/chaos_load_test_notes.md`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/blob/main/docs/reliability-scaling/chaos_load_test_notes.md)
* [`docs/reliability-scaling/dr_runbook.md`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/blob/main/docs/reliability-scaling/dr_runbook.md)
* [`docs/reliability-scaling/idempotency_plan.md`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/blob/main/docs/reliability-scaling/idempotency_plan.md)

**Implementation**
* [`setup/lambda_code/`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/tree/main/setup/lambda_code/)
* [`setup/http_server_setup/`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/tree/main/setup/http_server_setup/)

**Testing**
* [`test/excluded_ip_test.py`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/blob/main/test/excluded_ip_test.py)
* [`test/academic_institution_not_flagged.py`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/blob/main/test/academic_institution_not_flagged.py)
* [`test/data_retention.py`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/blob/main/test/data_retention.py)

**GenAI**
* [`docs/ai_collaboration_log.md`](https://github.students.cs.ubc.ca/CPSC436C-2025W-T1/capstone-vkjld/blob/main/docs/ai_collaboration_log.md)

