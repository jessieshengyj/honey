# Incident Response Playbook

Last updated: Dec 5, 2025


## 1. Purpose

This playbook defines the operational procedures for detecting, triaging, mitigating, and recovering from incidents that impact the integrity, availability, cost boundaries, or ethical compliance of the honeypot platform.

Incidents covered include:

- Large-scale attack surges (DDoS, botnet floods)
- Unexpected cost spikes
- System compromise or lateral movement
- Ethics violations (PII capture, sensitive data exposure)
- Data ingestion runaway (CloudWatch ingestion > 20GB/day)
- Honeypot node crashes or failure of the processing pipeline


## 2. Incident Severity Levels

| Severity             | Description                                                   | Examples                                              | Required Action                   |
| -------------------- | ------------------------------------------------------------- | ----------------------------------------------------- | --------------------------------- |
| **SEV-1 (Critical)** | Immediate threat to cost, legal compliance, or cloud security | Cost > Budget, PII detected, compromised EC2 instance | Execute **Cluster Kill Switch**   |
| **SEV-2 (High)**     | Service unstable, high-volume attack, risk of runaway logs    | Attack > 10GB logs/day, Lambda >5M events/hr          | Apply **Back-Pressure** + monitor |
| **SEV-3 (Medium)**   | Non-critical degradation                                      | Node slow, increased latency, DynamoDB throttling     | Standard troubleshooting          |
| **SEV-4 (Low)**      | Minor anomalies                                               | Small burst scans, minor warning alerts               | Log & continue monitoring         |


## 3. Detection Sources

### 3.1 Telemetry Signals 

| Signal                                | Trigger                            | Severity  |
| ------------------------------------- | ---------------------------------- | --------- |
| **Latency spikes**                    | > 300ms sustained                  | SEV-3     |
| **Request country anomalies**         | High concentration from single ASN | SEV-3     |
| **Hashed IP anomaly score**           | Surges beyond baseline             | SEV-2     |
| **CloudWatch ingestion (> 20GB/day)** | High-volume log flood              | **SEV-1** |
| **DynamoDB write surge**              | > 20M writes in 1 hour             | SEV-2     |
| **Budget alert (> $55 forecast)**     | Cost breach                        | **SEV-1** |


### 3.2 Automated Alerts

- AWS Budget Alert → SEV-1 Response
- Lambda CloudWatch Error Alarms → SEV-2
- EC2 CPU > 90% for 10 min → SEV-2
- IAM anomalous activity → SEV-1

## 4. Triage Workflow

### Step 1 - Validate the Incident

Confirm via:
- AWS CloudWatch dashboards
- DynamoDB metrics
- EC2 system logs
- Budget alert emails
- Telemetry dashboard (latency + aggregated patterns)

### Step 2 - Classify Severity

Use Severity table (Section 2).

### Step 3 - Determine Response Path

| Condition                              | Action                               |
| -------------------------------------- | ------------------------------------ |
| **Threat to cost / ethics / security** | Execute **Kill Switch**              |
| High-volume attack but safe            | Apply **back-pressure** + monitoring |
| Service degradation                    | Troubleshoot & stabilize             |
| Non-issue                              | Document & close                     |

## 5. Response Procedures

### 5.1 SEV-1 (Critical): Immediate Cluster Termination

#### Triggers

- AWS Budget forecast > $55/day
- CloudWatch ingestion > 20 GB/day
- Evidence of PII collection when it should not be collected
- EC2 instance compromise or unusual IAM operations
- Suspicious root-level activity on honeypot nodes

#### Actions

##### (1) Execute the Cluster Kill Switch

Run the script:

```./scripts/emergency_terminate.sh```

##### (2) Release orphaned Elastic IPs

```
aws ec2 describe-addresses --query "Addresses[?AssociationId==null].AllocationId" --region us-west-2
aws ec2 release-address --allocation-id <ID> --region us-west-2
```

##### (3) Delete CloudWatch Log Groups

To stop storage charges:

```
aws logs delete-log-group --log-group-name CloudWatchVPCFlowLogs --region us-west-2
aws logs delete-log-group --log-group-name /var/log/apache2/access.log --region us-west-2
```

##### (4) Export relevant forensic logs
If ethics are involved:
- Compress and store locally.
- Immediately purge cloud copies.

##### (5) Notify stakeholders


### 5.2 SEV-2 (High): Surge State / Defensive Operations

#### Triggers

- Attack generates > 5GB logs/day (but <20GB)
- DynamoDB writes approaching 20M/hr
- Lambda invocation bursts (but no errors)

#### Actions

##### (1) Engage Back-Pressure (if not already active)

Ensure Apache throttling is applied:

```
<IfModule mod_ratelimit.c>
    <Location />
        SetOutputFilter RATE_LIMIT
        SetEnv rate-limit 50
    </Location>
</IfModule>
```

##### (2) Validate that logs are being purged immediately
Confirm Lambda is deleting CloudWatch logs after processing.

##### (3) Monitor Cost Forecast
If forecast nears $55, escalate to SEV-1.


### 5.3 SEV-3 (Medium): Service Degradation

#### Triggers

- EC2 CPU > 80%
- Small DynamoDB throttling events
- Latency > 300ms

#### Actions

- Reboot EC2 node if required
- Validate Apache configuration
- Validate Lambda concurrency limits
- Check CloudWatch → DynamoDB pipeline

### 5.4 SEV-4 (Low): Minor Anomalies

#### Examples

- Port scans
- Low-volume attacks
- Minor CloudWatch warnings

#### Actions

- Log incident
- Compare telemetry against baseline
- No operational intervention required


## 6. Forensics Procedures

### What to Preserve

- Aggregated logs (safe, non-PII)
- Attack metadata (ASN, hashed IPs)
- Error traces
- DynamoDB summaries

### What NOT to Preserve

- Full raw logs containing possible PII (per ethics guidelines)
- Any attacker content that could compromise privacy

### Workflow
- Export only allowed fields.
- Delete raw log groups immediately.
- Document findings in /forensics/incident-YYYYMMDD.md.


## 7. Post-Incident Recovery

### Rebuild the Honeypot

1. Re-deploy EC2 instance from IaC or AMI.
2. Re-attach IAM roles, EBS disk, security groups.
3. Re-enable Lambda subscription filters.
4. Recreate CloudWatch log groups with lifecycle rules.
5. Recreate DynamoDB TTL settings.
6. Run health checks:
- HTTP honeypot responds
- CloudWatch → Lambda → DynamoDB pipeline functions
- Kill switch script validated (dry-run)


## 8. Root Cause Analysis (RCA)

Within 48 hours:
- Document severity, trigger, actions taken.
- Summarize data using approved telemetry (aggregated, non-PII).
- Identify failure points (technical or process).
- Update:
    - Telemetry thresholds
    - Back-pressure config
    - Kill switch thresholds
    - Operational runbooks
 

## 9. Continuous Improvement

Every month:
- Validate Budget Alert is still active.
- Test kill switch script using a dry-run.
- Confirm CloudWatch lifecycle rules purge logs weekly.
- Reassess cost model assumptions.
