# Operational Cost Model: Full Infrastructure

**System:** VKJLD Honeypot Network \
**Region:** US-West-2 (Oregon) \
**Currency:** USD \
**Methodology:** Estimates derived using the [AWS Pricing Calculator](https://calculator.aws/) and official EC2 on-demand rates (February 2024 pricing revision).

## 1. Executive Summary
This model projects the monthly operational costs for the complete VKJLD honeypot cluster. The infrastructure consists of four EC2 honeypot nodes (capturing different attack vectors), a serverless data pipeline (Lambda), and a NoSQL database (DynamoDB) for long-term threat intelligence storage.

**Key Findings:**
* **Cluster Baseline:** Running all 4 nodes continuously results in a baseline cost of approximately **$48.51/month**.
* **Serverless Efficiency:** Our use of Lambda and DynamoDB (On-Demand) keeps idle costs for the backend near **$0.00**.
* **Surge Risk:** The primary variable cost is driven by **DynamoDB Writes** and **CloudWatch Ingestion** during an attack. A massive surge can effectively double the monthly bill.

## 2. Unit Costs (Base Rates - Oregon)

| Resource | Metric | Unit Cost | Notes |
| :--- | :--- | :--- | :--- |
| **EC2 (t3.micro)** | Compute | $0.0104 / hour | Used for MySQL, HTTP, SSH/RDP nodes |
| **Public IPv4** | IP Charge | $0.0050 / hour | Charged per instance, per hour |
| **DynamoDB** | Writes | $1.25 / million | On-Demand Capacity (Write Request Units) |
| **DynamoDB** | Storage | $0.25 / GB-month | Threat Intelligence Database |
| **Lambda** | Request | $0.20 / million | Log Processing Function |
| **CloudWatch** | Ingestion | $0.50 / GB | Variable based on attack volume |

## 3. Scenario A: Idle State (Baseline Cost)
**Definition:** All 4 nodes running 24/7 with minimal background traffic (scanning noise only).

| Resource | Usage | Monthly Cost |
| :--- | :--- | :--- |
| **EC2 Compute** | 4 instances * 730 hours | $31.24 |
| **Public IPv4** | 4 IPs * 730 hours | $14.60 |
| **EBS Storage** | 32 GB Total | $2.56 |
| **DynamoDB** | ~10k writes (Background noise) | $0.01 |
| **Lambda** | ~10k invocations | $0.00 (Free Tier) |
| **CloudWatch** | 0.2 GB Ingestion | $0.10 |
| **TOTAL** | | **$48.51 / month** |

*Note: The fixed cost is driven entirely by the EC2 instances and IP addresses.*

## 4. Scenario B: Surge State (Active Attack)
**Definition:** A botnet targets the HTTP node, generating 10GB of log data (approx 20 million requests/lines) which are processed and stored.

| Resource | Usage | Calculation | Cost Impact |
| :--- | :--- | :--- | :--- |
| **Base Infrastructure** | Fixed | (See Idle State) | $48.51 |
| **CloudWatch Logs** | 10 GB Ingestion | 10 * $0.50 | +$5.00 |
| **Lambda** | 20M Invocations | 20 * $0.20 | +$4.00 |
| **DynamoDB Writes** | 20M Writes | 20 * $1.25 | +$25.00 |
| **Data Transfer** | 10 GB Out | Free Tier | $0.00 |
| **TOTAL** | | | **$82.51 / month** |

*Analysis: A massive attack significantly spikes the DynamoDB and Lambda costs. This validates the need for the "Kill Switches" defined in `operability.md` to stop processing logs if the budget is exceeded.*

## 5. Profit / Monetization Model
Pricing strategy involves passing a usage-based cost to the customer with an additional markup to cover operational overhead.

* **Cost to us (Surge):** ~$85/month
* **Subscription Price:** $150/month (Enterprise Plan)
* **Margin:** ~43%

## 6. Financial Guardrails
Given that a surge event can double or triple costs (via DynamoDB writes), strictly adhering to the "Kill Switch" protocols is critical. We recommend terminating instances or disabling the Lambda trigger when not actively demonstrating or collecting data.