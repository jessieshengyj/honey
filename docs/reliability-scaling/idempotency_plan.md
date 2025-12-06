# Idempotency Plan

**System:** Distributed EC2 Honeypot with Centralized Log Aggregation (Flow Logs + CloudWatch + Lambda + DynamoDB)

**Goal:** Ensure that repeated deployments, instance restarts, or log‑processing retries never create duplicate records, corrupt state, or break data integrity across the ingestion pipeline.

---

## 1. What Must Be Idempotent

Because attacker IP collection depends on consistent, non‑duplicated event ingestion, the following components must be explicitly idempotent:

### 1.1 EC2 Honeypot Instances

When an instance is created or rebooted, its bootstrap behavior must:

* Install required packages **only if missing**
* Configure the honeypot endpoint once (no duplicate config files)
* Start the listener consistently without spawning multiple processes
* Emit normal network activity so Flow Logs capture scans reliably

### 1.2 VPC Flow Logs → CloudWatch Logs

AWS Flow Logs inherently avoid duplicates at the source, but idempotency is required during processing:

* Log groups must not be recreated on redeploy
* Multiple subscriptions must not be attached to the same Log Group

### 1.3 CloudWatch Subscription → Lambda Processor

The Lambda processor must be safe to retry:

* Duplicate CloudWatch batches must not create duplicate DynamoDB items
* Lambda execution retries should not overwrite records incorrectly
* Partial failures should not cause multiple writes of the same event

### 1.4 DynamoDB Storage Layer

To preserve log integrity:

* IP events must be written exactly once per unique flow event
* Partition key must enforce uniqueness even under retries

---

## 2. Idempotent Patterns Used

### Pattern A: Hash‑Based or Determin

Each processed flow record is written using a primary key derived from stable, unique fields (src address, dst port, timestamp). Reprocessing the same CloudWatch payload results in the same key → same item → no duplication.

### Pattern B: Lambda Retry Safety via Conditional Writes

DynamoDB operations use:

```
ConditionExpression: "attribute_not_exists(event_id)"
```

This ensures that if a retry occurs, the write is skipped rather than duplicated.

### Pattern C: Deployment Idempotency via CloudFormation Guards

Infrastructure definitions ensure:

* Log Groups are created once
* Subscriptions use explicit ARNs to avoid multiple attachments
* Lambda versions are updated without recreating data paths

### Pattern D: Stateless EC2 Honeypots

The EC2 instances do not persist attacker metadata locally. All observed activity is captured through VPC Flow Logs, making the honeypot completely stateless and easy to redeploy safely.

---

## 3. Idempotency Test Scenarios

| Scenario                                  | Expected Idempotent Outcome                                                      |
| ----------------------------------------- | -------------------------------------------------------------------------------- |
| Re‑deploying infrastructure               | No duplicate subscriptions or log groups created                                 |
| EC2 instance reboot                       | Honeypot endpoint behaves the same; Flow Logs continue without duplicated events |
| CloudWatch → Lambda retry                 | DynamoDB write skipped if event already processed                                |
| Lambda receives the same batch twice      | Same deterministic event_id results in no duplicate DB rows                      |
| DynamoDB throttling and automatic retries | Conditional writes prevent double‑inserts                                        |

---

## 4. Evidence Sources

Evidence shown in the final repo/video:

* DynamoDB table screenshot with unique event_id keys
    - ![alt text](/img/unique_id_table.png)
* Logs from Lambda showing conditional write failures (expected on retries)
* Infrastructure state commit history confirming stable, non‑duplicated resources
* CloudWatch Logs showing identical batches processed without duplication in DB
    - The screenshot below illustrates typical CloudWatch batch processing with no duplicate DynamoDB entries:
    ![alt text](/img/cloudwatch_VPC_flow_log.png)

---

## 5. Summary

Through deterministic keys, conditional writes, and stateless infrastructure, the system ensures repeatable and safe behavior across deploys, retries, and failures. The ingestion pipeline guarantees each attacker flow event is processed exactly once, maintaining integrity for analysis and for chaos‑testing scenarios.
