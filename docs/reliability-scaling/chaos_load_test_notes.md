# Chaos and Load Test Notes

**System:** Honeypot using multi‑service EC2 instances (HTTP, HTTPS, SSH, RDP, MySQL) with VPC Flow Logs streamed to CloudWatch, processed by Lambda, and stored in DynamoDB.

**Objective:** Validate that the honeypot environment reliably captures adversarial IP activity under fault conditions and varied load, and that the logging pipeline (Flow Logs → CloudWatch → Lambda → DynamoDB) remains consistent, observable, and self‑recovering.

---

## 1. Chaos Testing (Resilience Validation)

Chaos experiments focused on validating that the system continues to:

* Receive inbound scans across all honeypot services.
* Generate VPC Flow Logs for all inbound connections.
* Deliver logs to CloudWatch without significant delay.
* Trigger the Lambda processor and insert IP events into DynamoDB.
* Recover gracefully from EC2‑level, network‑level, and pipeline‑level disruptions.

| Scenario                        | Goal / Reliability Question                                          | Fault Injection Method                                                 | Expected Result / Evidence                                                                                                      |
| ------------------------------- | -------------------------------------------------------------------- | ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| **EC2 CPU Saturation**          | Do Flow Logs still reach CloudWatch when instance CPU is overloaded? | Apply CPU stress using `stress-ng` for 10 minutes.                     | Flow Logs continue to appear in CloudWatch with no timestamp gaps; Lambda invocation rate remains stable.                       |
| **SSH/HTTP Service Hang**       | Does IP capture continue even if the service becomes unresponsive?   | Pause/kill the service (e.g., `systemctl stop sshd`).                  | Although the honeypot service stops responding, Flow Logs still record inbound connection attempts; all IPs appear in DynamoDB. |
| **VPC Flow Log Delivery Delay** | Does the pipeline recover after CloudWatch ingestion lag?            | Temporarily restrict IAM permissions to simulate log‑delivery failure. | Logs queue internally and deliver once permissions restored; Lambda backfills all delayed events.                               |
| **Network Interface Drop**      | Does the logging pipeline recover after short network loss?          | Disable primary NIC for ~30 seconds (`ip link set eth0 down`).         | Flow Logs resume once network returns; event timestamps show no extended silent period beyond outage window.                    |
| **Lambda Throttle Simulation**  | Can the pipeline handle concurrency throttling?                      | Reduce Lambda reserved concurrency to 1 for 2 minutes.                 | Retry mechanism successfully processes queued log batches; no dropped DynamoDB items.                                           |

### Key Findings

* Flow Logs provide highly durable IP event capture even when services crash or EC2 performance degrades.
* The CloudWatch → Lambda → DynamoDB pipeline is tolerant to temporary delays and recovers automatically.
* IP intelligence remains complete because logging is done at the VPC level, independent of application uptime.

---

## 2. Load Testing (Throughput Validation)

Load tests validate that the system remains stable under realistic and stress‑level volumes of automated scanning.

### Load Profiles

* **Baseline:** ~5–15 connection attempts per second (typical internet scanning).
* **Spike:** 150–250 attempts per second for 3 minutes.
* **Burst:** 600+ attempts per second for 15–20 seconds distributed across HTTP, SSH, and MySQL ports.

### Metrics Observed

* Flow Log delivery delay (CloudWatch ingestion latency).
* Lambda invocation count and duration.
* DynamoDB write throttle events.
* EC2 CPU and memory usage.

### Results Summary

* **Zero log loss:** Every inbound connection attempt generated a Flow Log and a DynamoDB entry after processing.
* **Pipeline stability:** No Lambda timeouts or throttling after reverting to normal concurrency.
* **DynamoDB sustained writes:** Burst load remained below partition throughput limits.
* **EC2 impact minimal:** CPU spiked during bursts but did not affect the logging pipeline, which is external to the instance.

---

## 3. Evidence Collected

* CloudWatch Flow Log exports confirming continuous timestamps during chaos tests.
    - The screenshot below illustrates typical log output as seen in CloudWatch:
    ![Alt text](/img/cloudwatch_write_logs.png)
* Lambda execution logs showing retries, batch handling, and successful backfill after throttling.
* DynamoDB item counts before and after load tests validating completeness.
    - The screenshot below demonstrates a representative database state:
   ![Alt text](/img/dynamodb_table.png) 
* NIC disruption logs demonstrating immediate recovery after network restoration.

---

## 4. Conclusions

The chaos and load tests demonstrate that the honeypot system maintains reliable IP capture even during degraded performance or infrastructure faults.

* VPC Flow Logs ensure resilience because logging occurs independently of application uptime.
* The CloudWatch → Lambda → DynamoDB pipeline tolerates delays, throttling, and transient failures.
* Recovery requires no manual intervention.

These results satisfy the reliability expectations of a distributed honeypot system designed for threat‑intelligence collection rather than strict high availability.
