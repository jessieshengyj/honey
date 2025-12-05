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
