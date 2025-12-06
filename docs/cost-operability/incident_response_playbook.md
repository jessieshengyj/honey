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

## 3\. Detection & Telemetry

### 3.1 Automated Alerts (PagerDuty/Email)

  * **Cost & Budget:** AWS Budget Alert triggers via email when forecast exceeds **$55.00**.
  * **Pipeline Stalled (P1):** Triggered when `flowlogs.ingest.count` or `dynamodb.write_success` drops to 0.
  * **Latency (P2):** Triggered when the time from Flow Log timestamp to DynamoDB write exceeds 60 seconds.

### 3.2 Manual Telemetry Checks

If an anomaly is suspected, verify using these metrics defined in `slo_alert_configuration.md`:

  * **Ingestion:** `flowlogs.ingest.count` (CloudWatch)
  * **Processing:** `lambda.errors` and `lambda.duration.p95` (Lambda)
  * **Storage:** `dynamodb.throttle_events` (DynamoDB)

-----

## 4\. Response Procedures

### 4.1 SEV-1: Emergency Kill Switch (Cost/Ethics)

**Trigger:** Cost forecast \> $55, Ingestion \> 20GB/day, or Ethics Violation.

**Step 1: Terminate Compute**
Execute the master kill switch to stop all log generation immediately:

```bash
./scripts/emergency_terminate.sh
```

*Note: This script targets instances identified as NODE\_HTTP, NODE\_HTTPS, NODE\_SQL, NODE\_RDP, and NODE\_LOGS.*

**Step 2: Clean Up Orphaned Resources**
Termination leaves expensive artifacts. You must manually run these commands:

  * **Release Elastic IPs** ($0.005/hr charge):
    ```bash
    aws ec2 describe-addresses --query "Addresses[?AssociationId==null].PublicIp" --region us-west-2
    aws ec2 release-address --allocation-id <ALLOCATION_ID> --region us-west-2
    ```
  * **Delete Unattached EBS Volumes**:
    ```bash
    aws ec2 describe-volumes --filters Name=status,Values=available --query "Volumes[*].VolumeId" --region us-west-2
    aws ec2 delete-volume --volume-id <VOLUME_ID> --region us-west-2
    ```
  * **Delete CloudWatch Log Groups** ($0.50/GB charge):
    ```bash
    aws logs delete-log-group --log-group-name CloudWatchVPCFlowLogs --region us-west-2
    aws logs delete-log-group --log-group-name /var/log/apache2/access.log --region us-west-2
    ```

**Step 3: Ethics Purge (If applicable)**
If the kill switch was triggered by PII ingestion:

  * Manually scan DynamoDB for the affected records.
  * The raw data retention policy automatically expires data after **24 hours**, but immediate deletion may be required for compliance.

### 4.2 SEV-2: Pipeline Recovery (Data Loss Risk)

**Trigger:** No logs in DynamoDB for \>10 mins or Pipeline Stalled.

**Step 1: Check Flow Logs**

  * Go to VPC → Flow Logs. Verify status is **Active**.
  * If missing, check IAM role `flowlog-cloudwatch-writer`.

**Step 2: Check Lambda**

  * If `lambda.errors` are high, check IAM policy `lambda-flowlog-processor`.
  * If throttled, temporarily increase reserved concurrency.

**Step 3: Verify Back-Pressure**
If the pipeline is overwhelmed by volume (but under the $55 cap), ensure Apache rate limiting is active on the HTTP node to shed load:

  * Check `/etc/apache2/mods-enabled/ratelimit.conf` for `SetEnv rate-limit 50`.

### 4.3 SEV-3: Ethics Correction (False Positive)

**Trigger:** Legitimate academic or engineering traffic is being flagged as malicious.

**Step 1: Update Exclusion Lists**

  * **Engineering IPs:** Update the exclusion list in the Lambda environment variable.
  * **Academic IPs:** Verify the `srcaddr` against `ipinfo.io` or `rdap.arin.net`. If it belongs to a research institution, add to the academic allowlist.

**Step 2: Re-run Aggregation**

  * The daily aggregator Lambda will purge previously ingested records for IPs added to the exclusion list during the next run.

-----

## 5\. Post-Incident Recovery (Recovery Time Objective \< 30 Mins)

To restore service after a termination or crash, follow the **Disaster Recovery Runbook**:

1.  **Relaunch:** Deploy EC2 using `honeypot-node-ami`.
2.  **Network:** Ensure Security Groups allow inbound 22, 80, 443, 3306, 3389.
3.  **Pipeline:** Re-associate the `honeypot-flowlog-role` and verify the Log Group `CloudWatchVPCFlowLogs` exists.
4.  **Validation:**
      * Send synthetic traffic: `curl http://<ec2-ip>`.
      * Verify `flowlogs.ingest.count` increases in CloudWatch.

**Idempotency Note:** The system is designed so that re-deploying infrastructure or retrying log batches will **not** create duplicate records in DynamoDB, thanks to deterministic partition keys.

-----

## 6\. Forensics & Evidence Retention

**What to Keep:**

  * Source IP, Destination Port, Protocol, Bytes.
  * Aggregated Country/ASN data.

**What to Drop (Privacy Guardrails):**

  * **Do NOT** retain Payload fields or exact user geolocation (only Country-level is permitted).
  * **Do NOT** retain raw network records \> 1 day. Ensure the automated daily purge logic is functioning.

-----

## 7\. Post-Mortem Template

For any **SEV-1** or **SEV-2** incident, create a report in `docs/incidents/<date>-report.md` containing:

1.  **Root Cause:** (e.g., "Botnet surge exceeded 20GB limit").
2.  **Duration:** Time from detection to mitigation.
3.  **Recovery:** Time to restore (verify against RTO target of 30 mins).
4.  **Corrective Action:** (e.g., "Updated exclusion list," "Increased budget cap").

-----

