# SLO & Alert Configuration

**System:** Distributed HTTPS Honeypot on AWS EC2 with VPC Flow Logs → CloudWatch Logs → Lambda Enrichment → DynamoDB

**Purpose:** Define realistic SLOs and alerting rules for the new architecture, where attacker activity is captured via flow logs rather than application-layer honeypot servers.

---

## 1. Service-Level Objectives (SLOs)

**Overall Pipeline SLO (End-to-End Capture Availability):** 99.9% monthly uptime for the flow-log pipeline (VPC delivery → CloudWatch ingestion → Lambda processing → DynamoDB write).
**Allowed downtime:** ~43.2 minutes per month (0.1% monthly downtime).

| SLO                                       | Target   | Rationale                                                           | SLO Window |
| ----------------------------------------- | -------- | ------------------------------------------------------------------- | ---------- |
| Flow Log Delivery from VPC → CloudWatch   | 99.95%   | Must receive near-continuous network flow data for attacker tracing | 30 days    |
| Lambda Processing Success                 | 99.9%    | Ensures logs are enriched and not dropped                           | 30 days    |
| DynamoDB Write Availability               | 99.9%    | Guarantees attacker IPs persist in storage                          | 30 days    |
| Pipeline Latency (flow → DynamoDB p95)    | < 30 sec | Ensures timely analytics                                            | 7 days     |
| Instance Probe Reachability (ICMP/TCP 80) | 99.0%    | Confirms the EC2s exist & accept unsolicited scans                  | 30 days    |

---

## 2. Error Budget Policy

* If error budget burn exceeds **40% in 7 days**, pause chaos tests and open investigation.
* Any single P1 pipeline outage (no logs delivered) longer than **5 minutes** triggers a retro.

---

## 3. Key Metrics & Instrumentation

**Metric Sources:** CloudWatch VPC Flow Logs, CloudWatch Logs subscription filter, Lambda built‑in metrics, DynamoDB metrics, Route53 health checks.

| Metric                       | Source                        | Unit      | Description                                        |
| ---------------------------- | ----------------------------- | --------- | -------------------------------------------------- |
| `flowlogs.ingest.count`      | CloudWatch Logs metric filter | count/min | Number of successful flow log deliveries           |
| `lambda.invocations`         | Lambda                        | count/min | # of executions                                    |
| `lambda.errors`              | Lambda                        | count/min | Processing failures                                |
| `lambda.duration.p95`        | Lambda                        | ms        | Pipeline latency component                         |
| `dynamodb.write_success`     | DynamoDB                      | count/min | Successful writes of enriched attacker log entries |
| `dynamodb.throttle_events`   | DynamoDB                      | count/min | Write throttles                                    |
| `instance.reachability`      | CloudWatch + Route53 probe    | boolean   | 1 if instance reachable, 0 otherwise               |
| `pipeline.latency.total.p95` | Custom metric                 | seconds   | Flow log timestamp → DynamoDB write p95 latency    |

---

## 4. Alerting Rules (PagerDuty Severity Mapping)

### P1 — Critical

**Flow Logs Not Delivered**
Condition: `flowlogs.ingest.count = 0 for 5 minutes`
Action: PagerDuty P1, run DR steps for Flow Log Delivery → CloudWatch ingestion.

**Lambda Processing Zero Successes**
Condition: `lambda.errors > 0 AND lambda.invocations > 0 AND dynamodb.write_success = 0 for 5 minutes`
Action: Investigate Lambda IAM, subscription filters, dead-letter queue.

**DynamoDB Writes Stalled**
Condition: `dynamodb.write_success = 0 for 10 minutes`
Action: PagerDuty P1, check WCU, throttles, or region outage.

---

### P2 — High

**Pipeline Latency p95 > 60 seconds for 10 minutes**
Action: Investigate Lambda concurrency, DynamoDB throttling, flow log backlog.

**DynamoDB Throttling**
Condition: `dynamodb.throttle_events > 0 for 5 minutes`
Action: Scale WCU/auto-scaling.

**Flow Log Partial Drop**
Condition: `flowlogs.ingest.count < baseline × 0.5 for 10 minutes`
Action: Verify ENI attachment, subnet config, CloudWatch retention policies.

---

### P3 — Medium

**Instance Reachability Warning**
Condition: `instance.reachability = 0 for 10 minutes`
Action: Review EC2 health.

**Error Budget Burn > 20% (7d)**
Slack notification to team.

**Unusual Traffic Surge**
Condition: `flowlogs.ingest.count > 3× baseline`
Action: Review logs for scanning campaigns.

---

## 5. Example CloudWatch Alarm Configs (Pseudo YAML)

**Flow Log Delivery Alarm**

```
AlarmName: flowlogs-delivery-stalled
Metric: flowlogs.ingest.count
Period: 60
EvaluationPeriods: 5
Threshold: 0
ComparisonOperator: LessThanOrEqualToThreshold
Actions: PagerDutyP1ARN
```

**Lambda No Writes Alarm**

```
AlarmName: lambda-processing-stalled
Expression: IF(dynamodb.write_success == 0 AND lambda.invocations > 0) THEN 1 ELSE 0
Period: 60
EvaluationPeriods: 5
Threshold: 1
Actions: PagerDutyP1ARN
```

**Pipeline Latency p95**

```
AlarmName: pipeline-latency-p95
Metric: pipeline.latency.total.p95
Period: 300
EvaluationPeriods: 2
Threshold: 60
ComparisonOperator: GreaterThanThreshold
Actions: PagerDutyP2ARN
```

---

## 6. Alert Suppression & Deduplication

* Use `TreatMissingData = notBreaching` to avoid noise when flow logs temporarily batch.
* Suppress alerts during maintenance using CloudWatch alarm disablement or EventBridge suppression rules.
* Deduplicate alerts by grouping on `{region, pipeline-stage}` before sending to PagerDuty.

---

## 7. On‑Call Rota & Escalation

* **Primary on‑call**: Pipeline owner (20m ack expectation for P1)
* **Secondary**: Infrastructure backup
* **Escalation**: security oversight if P1 affects cross‑region logs or attacker attribution reliability

---

## 8. Runbook Trigger Examples

* **Trigger:** `flowlogs-delivery-stalled` P1 → Run DR section: Flow Log Delivery Recovery.
* **Trigger:** `lambda-processing-stalled` P1 → Run DR section: Lambda Pipeline Recovery.
* **Trigger:** `pipeline-latency-p95` P2 → Run DR section: Debug Slow Pipeline.



