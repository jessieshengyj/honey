# Disaster Recovery Runbook

**System:** Distributed Multi-Service Honeypot Deployment on AWS (EC2 + VPC Flow Logs + CloudWatch + Lambda + DynamoDB)

**Purpose:** Provide clear, repeatable procedures to restore honeypot visibility, Flow Log delivery, and the log-processing pipeline after an outage or misconfiguration.

---

## 1. DR Scope

This runbook covers recovery from disruptions affecting any component in the honeypot pipeline:

* EC2 instance failure, termination, or unreachable state
* VPC Flow Logs delivery interruptions
* CloudWatch ingestion failure or IAM misconfig
* Lambda processor errors or throttling
* DynamoDB write issues (capacity or access problems)
* Security group / network configuration errors preventing inbound scans

**Non-Goals:** The honeypot does **not** preserve stateful application data. Only adversarial activity logs (Flow Log events) stored in DynamoDB are considered critical artifacts.

---

## 2. Recovery Objectives

| Category                           | Target                                                                                 |
| ---------------------------------- | -------------------------------------------------------------------------------------- |
| **RTO (Recovery Time Objective)**  | < 30 minutes to restore a functioning honeypot node and log pipeline                   |
| **RPO (Recovery Point Objective)** | ≤ 5 minutes of missing Flow Log events (delayed delivery auto-backfills once restored) |

---

## 3. Runbook Triggers

Initiate DR procedures when any of the following occur:

* No new DynamoDB IP events for ≥ 10 minutes while inbound traffic is expected.
* CloudWatch Flow Log group shows no new log batches.
* EC2 instance health check fails repeatedly or becomes unreachable.
* Lambda error rate exceeds threshold (timeouts, throttles, or access-denied errors).
* PagerDuty / alerting indicates stale logs or pipeline disruption.

---

## 4. DR Procedure

### Step 1: Verify EC2 Instance Health

1. Open EC2 console and check instance state.
2. If **stopped/terminated**:

   * Relaunch using AMI: `honeypot-node-ami`.
   * Ensure IAM role `honeypot-flowlog-role` is attached.
   * Confirm user-data includes service startup commands for exposing honeypot ports.
3. If **running but unreachable**:

   * Attempt SSM Session Manager.
   * Review system logs for boot failures.
   * Reboot if necessary.

---

### Step 2: Validate Network and Visibility

1. Confirm Security Group rules include:

   * Inbound: TCP 22, 80, 443, 3306, 3389 from 0.0.0.0/0 (or intended exposure set).
2. Ensure NACLs allow inbound + outbound ephemeral ports.
3. Check route table for correct internet gateway association.
4. Run connectivity test from another EC2 or local machine.

---

### Step 3: Restore VPC Flow Logs Delivery

1. Navigate to VPC → Flow Logs.
2. Verify Flow Log status is **Active**.
3. Common issues and fixes:

   * **IAM role misconfig:** Reassociate role `flowlog-cloudwatch-writer`.
   * **CloudWatch log group missing:** Recreate log group and update Flow Log destination.
   * **Delivery errors:** Check CloudWatch log group for `DeliveryErrors` metric.
4. After restoring configuration, confirm new Flow Log entries appear within 1–3 minutes.

---

### Step 4: Recover CloudWatch → Lambda → DynamoDB Pipeline

1. Check CloudWatch for incoming Flow Log events.
2. Open Lambda console → Monitor tab:

   * Look for spikes in throttles or errors.
3. If throttled:

   * Increase reserved concurrency temporarily.
4. If access-denied errors occur:

   * Reattach IAM policy `lambda-flowlog-processor`.
5. Check DynamoDB table for new entries:

   * Ensure no write-capacity throttling.
   * Increase WCU temporarily if under heavy load.

---

### Step 5: Revalidate End-to-End Functionality

1. Send synthetic inbound traffic:

   * `curl http://<ec2-ip>`
   * Attempt SSH/TCP connection from test EC2.
2. Confirm:

   * Flow Log entries appear in CloudWatch.
   * Lambda processes events (invocation count increases).
   * DynamoDB table receives new items.

---

## 5. Communication Template
Message to send to stakeholders during an incident:

"A honeypot node or pipeline component encountered a failure at **[TIME]**. Disaster recovery procedures have been initiated. Expected restoration time is **under 30 minutes**. Flow Log events may be delayed but will backfill automatically once delivery resumes. No long-term data loss is expected."

---

## 6. Postmortem Steps (Within 24 Hours)

* Document root cause, contributing factors, and recovery duration.
* Save postmortem to: `docs/incidents/<date>-recover-report.md`.
* Update AMI, IAM policies, or automation scripts if configuration issues were involved.
* Add new alerts or synthetic checks if failure was not detected promptly.

---

## 7. Evidence

* EC2 health screenshots.
   - The screenshot below illustrates typical EC2 instance status as observed during recovery:
   ![Alt text](/img/ec2_health.png)
* VPC Flow Log delivery.
   - The screenshot below shows a representative example of VPC Flow Log delivery status:
   ![Alt text](/img/cloudwatch_VPC_flow_log.png)
* CloudWatch log samples showing restored activity.
   - ![Alt text](/img/cloudwatch_write_logs.png) 
* Lambda logs (retry behavior, successful processing).
* DynamoDB item counts before and after recovery.

This runbook ensures the honeypot network and logging pipeline can be restored quickly while maintaining reliable IP-capture for adversarial activity.
