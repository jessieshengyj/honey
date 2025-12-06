# Incident Response Playbook

**Last Updated:** Dec 5, 2025

-----

## 1\. Purpose

This playbook outlines the operational response to events that threaten the **cost-efficiency**, **ethical compliance**, or **data pipeline integrity** of the Honey the Pooh system.

-----

## 2\. Incident Severity Matrix

| Severity | Description | Triggers (Based on SLOs & Cost Model) | Response Strategy |
| :--- | :--- | :--- | :--- |
| **SEV-1 (Critical)** | **Cost or Ethics Breach.** Immediate financial risk or violation of privacy clauses. | • **Cost:** Forecast \> $55.00/mo.<br>• **Volume:** CloudWatch Ingestion \> 20GB/day.<br>• **Ethics:** PII accidentally ingested or exclusion list failure. | **Emergency Termination** (Kill Switch) |
| **SEV-2 (High)** | **Pipeline Failure.** Critical loss of visibility or data ingestion stalling. | • **Delivery:** `flowlogs.ingest.count` = 0 for 5 mins.<br>• **Processing:** Zero Lambda successes for 5 mins.<br>• **Storage:** DynamoDB writes stalled for 10 mins. | **DR Runbook** (Pipeline Recovery) |
| **SEV-3 (Medium)** | **Performance Degradation.** Latency or minor errors affecting analysis. | • **Latency:** Pipeline p95 \> 60s for 10 mins.<br>• **Throttling:** DynamoDB throttle events \> 0.<br>• **Reachability:** Instance reachability = 0. | **Troubleshoot** (Scale/Reboot) |
| **SEV-4 (Low)** | **Warning/Observation.** Anomalies that do not impact core data capture. | • **Budget:** Error budget burn \> 20% (7-day window).<br>• **Traffic:** `flowlogs.ingest.count` \> 3x baseline (but \< 20GB cap). | **Monitor** |

-----
