# slo_alert_configuration.md

# SLO & Alert Configuration

**System:** Distributed Honeypot Network (HTTP/HTTPS, SSH, RDP, MySQL) on AWS EC2
**Purpose:** Define measurable SLOs, error budgets, and alerting rules that protect the honeypot’s core mission — reliably capturing unsolicited traffic and exporting logs for analysis.

---

## 1. Service-Level Objectives (SLOs)

**Overall Service SLO (Capture Availability):** 99.9% monthly uptime for the log-capture pipeline (ingest → local write → export).
**Allowed downtime:** ~43.8 minutes/month.

| SLO                                             | Target                            | Rationale                                                               | SLO Window     |
| ----------------------------------------------- | --------------------------------- | ----------------------------------------------------------------------- | -------------- |
| Honeypot Reachability (per-region EC2 + Apache) | 99.9%                             | Ensure HTTP/S endpoints respond to probes so we capture scans           | 30 days        |
| Log Ingestion (local append)                    | 99.99%                            | Ensure every inbound request is written to local logs (RPO goal)        | 30 days        |
| Log Export (local → S3/RDS)                     | 99.0%                             | Ensure logs are delivered off-node for analytics within RPO             | 30 days        |
| TLS Renewal Success                             | 100% per renewal window (90 days) | Avoid certificate expiry which prevents domain-based HTTPS capture      | per-renewal    |
| Classification Pipeline Latency                 | p95 < 2 minutes                   | Time between log arrival in S3 and appearance in analytics DB/watchlist | 7 days rolling |

---

## 2. Error Budget Policy

* If combined error budget burn > 50% within 7 days, reduce non-critical experiments (no chaos tests) and enter elevated monitoring.
* Any single P1 outage longer than 5 minutes will trigger full post-incident review and freeze monetization publishing for impacted customers until completion.

---

## 3. Key Metrics & Instrumentation

**Metric Sources**: Apache access logs (CloudWatch Logs), CloudWatch agent (EC2 system metrics), Custom exporter (honeypot-log-exporter), S3 object arrival events, Lambda / Glue job metrics, Route53 health checks.

| Metric                            | Collection                           | Unit      | How to compute                                         |
| --------------------------------- | ------------------------------------ | --------- | ------------------------------------------------------ |
| `honeypot.http.responded`         | Synthetic probe + access log counter | count/min | # of successful 200/3xx responses per min per instance |
| `honeypot.access.write_latency`   | Exporter metric                      | ms        | Time between Apache write and disk fsync               |
| `honeypot.s3.upload_success`      | Log-exporter → CloudWatch metric     | count/min | Successful S3 PutObject events                         |
| `honeypot.certbot.renewal_status` | CloudWatch custom metric (0/1)       | boolean   | 1 = successful renewal, 0 = failed                     |
| `classification.pipeline.latency` | Custom metric (Glue/Lambda)          | seconds   | Time from S3 object to DB entry                        |
| `honeypot.tls.handshake_fail`     | CloudWatch Logs metric filter        | count/min | Number of failed TLS handshakes                        |

---

## 4. Alerting Rules (PagerDuty Severity Mapping)

Alerts are tiered: **P1 (Critical)**, **P2 (High)**, **P3 (Medium)**.

### P1 — Critical (Immediate human action)

* **Honeypot Reachability (per region)**: `availability < 99.0% over 5 minutes` → PagerDuty P1

  * CloudWatch Alarm: `IF SUM(honeypot.http.responded) < 1 for 5m` (per region probe)
  * Action: PagerDuty P1, SMS/phone escalation, run DR runbook.
* **Log export stopped**: `honeypot.s3.upload_success = 0 for 10 minutes` → PagerDuty P1

  * Action: PagerDuty P1, check exporter, manual sync, escalate to infra.
* **Mass TLS failure**: `honeypot.tls.handshake_fail > 100 in 1m` or certbot renewal failure recorded → PagerDuty P1

  * Action: Re-enable port 80 if renewal blocked, force renew, rotate certs if compromised.

### P2 — High (Fast attention, not immediate phone call)

* **Classification pipeline high latency**: `p95 > 5 minutes for 10 minutes` → PagerDuty P2 (paged during business hours)

  * Action: Investigate Glue/Lambda backlog, scale workers.
* **Sustained high CPU on node**: `CPUUtilization > 85% for 5 min` → PagerDuty P2

  * Action: Confirm load source (traffic vs anomaly), consider instance type/ASG scale.
* **Partial log loss**: `honeypot.access.write_latency > 500ms for 10m` → PagerDuty P2

  * Action: Check disk i/o, rotate logs, verify fsync behavior.

### P3 — Medium (Action in next business window)

* **Certificate renewal warning**: `certbot.renewal_status = 0 (one-time)` → Slack alert + ticket (P3)
* **Error budget burn**: `error budget burn > 30% over 7d` → Slack alert to SRE, Product (P3)
* **Unexpected high TLS fingerprint diversity**: `increase in unique TLS client_fingerprint rate > 3× baseline` → Log review (P3)

---

## 5. Example CloudWatch Alarm Configs (Pseudo YAML / Expressions)

**Reachability Alarm (per-region)**

```
AlarmName: honeypot-reachability-us-west-2
Metric: honeypot.http.responded
Period: 60
EvaluationPeriods: 5
Threshold: < 1
ComparisonOperator: LessThanThreshold
Actions: PagerDutyP1ARN, SlackWebhook
```

**Log Export Stalled**

```
AlarmName: honeypot-s3-upload-success
Metric: honeypot.s3.upload_success
Period: 300
EvaluationPeriods: 2
Threshold: = 0
ComparisonOperator: LessThanOrEqualToThreshold
Actions: PagerDutyP1ARN
```

**Classification Latency (Anomaly)**

```
AlarmName: classification-pipeline-latency-p95
Metric: classification.pipeline.latency.p95
Period: 300
EvaluationPeriods: 2
Threshold: > 120 (seconds)
ComparisonOperator: GreaterThanThreshold
Actions: PagerDutyP2ARN, Slack
```

---

## 6. Alert Suppression & Deduplication

* Use CloudWatch alarm evaluation with `TreatMissingData=notBreaching` for short gaps.
* Suppress known noise windows (scheduled cert renewal, controlled chaos tests) by setting maintenance mode tags or a temporary alarm mute via SNS topic hooks.
* Deduplicate by grouping alerts on `instance-id` + `alarm-type` (CloudWatch → EventBridge → Lambda deduper) before forwarding to PagerDuty.

---

## 7. On-Call Rota & Escalation

* **Primary on-call**: SRE (30m ack expectation for P1)
* **Secondary on-call**: Infra lead (60m ack if primary unresponsive)
* **Escalation**: Legal/Compliance and Product if P1 impacts data residency or monetization features

---

## 8. Mapping Alerts to Clause→Control→Test

* **TLS Renewal SLO / P1** → maps to Clause: "Ensure PII retention and service integrity"; Control: Certbot automation + SG rules; Test: `test_cert_renewal()` (red-bar).
* **Log export stalled** → maps to Clause: "Retention & Export"; Control: log-exporter + S3 lifecycle; Test: `test_log_exporter_resilience()`.

---

## 9. Runbook Trigger Examples (tie to runbook)

* **Trigger:** `honeypot-s3-upload-success` P1 → Run DR runbook `dr_runbook.md` step: Recover Log Pipeline (manual sync & exporter restart).
* **Trigger:** `honeypot-reachability-us-west-2` P1 → Run DR runbook step: Verify Instance Status & Network Access.

---

## 10. Notes & Next Steps

* Instrument synthetic probes from multiple regions (1m cadence) to validate reachability SLO.
* Hook CloudWatch Logs Metric Filters to extract TLS handshake failures and suspicious request patterns.
* Maintain runbook links in PagerDuty alert messages for fast action.

---

*End of SLO & Alert Configuration document.*
