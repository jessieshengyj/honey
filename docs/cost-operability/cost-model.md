# Operational Cost Model: Full Infrastructure

**System:** Honey the Pooh \
**Region:** US-West-2 (Oregon) \
**Currency:** USD \
**Methodology:** Estimates derived using the [AWS Pricing Calculator](https://calculator.aws/) and official EC2 on-demand rates.

## 1. Executive Summary
This model projects the monthly operational costs for the production deployment of the **Honey the Pooh** honeypot. To optimize for cost, we have consolidated our compute resources onto a single robust host and implemented aggressive data lifecycle policies to minimize database fees.

**Key Findings:**
* **Cluster Baseline:** Running the single consolidated host (t3.medium) results in a stable fixed cost of **~$36.53/month**.
* **Serverless Efficiency:** We utilize a "Process & Purge" strategy. The Lambda function triggers a deletion of the source log immediately after processing, and raw database logs are aggregated and **purged daily**. Because our volume is within the **AWS Free Tier** limits for Lambda and EventBridge, the backend processing cost is effectively zero during idle periods.
* **Surge Risk:** The primary variable cost remains **DynamoDB Writes** during an attack, though recent AWS pricing reductions have made this significantly more affordable.

## 2. Unit Costs (Base Rates - Oregon)

| Resource | Metric | Unit Cost | Notes |
| :--- | :--- | :--- | :--- |
| **EC2 (t3.medium)** | Compute | [$0.0416 / hour](https://aws.amazon.com/ec2/pricing/on-demand/) | Consolidated Node (2 vCPU, 4GB RAM) |
| **Public IPv4** | IP Charge | [$0.0050 / hour](https://aws.amazon.com/vpc/pricing/) | Select **"Public IPv4 Address"** tab on page. (Not NAT Gateway) |
| **Root Volume (EBS)** | Boot Disk | [$0.08 / GB-month](https://aws.amazon.com/ebs/pricing/) | Mandatory OS storage (gp3) |
| **DynamoDB** | Writes | [$0.625 / million](https://aws.amazon.com/dynamodb/pricing/on-demand/) | On-Demand Write Request Units (Standard) |
| **DynamoDB** | Reads | [$0.125 / million](https://aws.amazon.com/dynamodb/pricing/on-demand/) | On-Demand Read Request Units |
| **Lambda** | Request | [$0.20 / million](https://aws.amazon.com/lambda/pricing/) | Log Processing. **First 1M requests/mo are Free** (Shared across all 4 functions). |
| **EventBridge** | Scheduler | [$0.00 / month](https://aws.amazon.com/eventbridge/pricing/) | Scheduler for Daily Aggregation. **First 14M invocations/mo are Free**. |
| **CloudWatch** | Ingestion | [$0.50 / GB](https://aws.amazon.com/cloudwatch/pricing/) | Variable based on attack volume |

## 3. Scenario A: Idle State (Baseline Cost)
**Definition:** The system runs 24/7 waiting for attacks. This represents our "Fixed Cost" to keep the lights on.

| Resource | Usage / Calculation | Monthly Cost |
| :--- | :--- | :--- |
| **EC2 Compute** | 1 instance (t3.medium) * 730 hours | $30.37 |
| **Public IPv4** | 1 Static IP * 730 hours * $0.005 | $3.65 |
| **Root Volume** | 30 GB Disk (for OS) * $0.08/GB | $2.40 |
| **DynamoDB** | ~10k background writes | $0.01 |
| **Lambda** | ~17.5k background invocations (4 functions) | **$0.00** (Free Tier covers 1M) |
| **EventBridge** | 30 Invocations (Daily Trigger) | **$0.00** (Free Tier covers 14M) |
| **CloudWatch** | 0.2 GB Ingestion (Heartbeats) | $0.10 |
| **TOTAL** | | **$36.53 / month** |

*Analysis: Consolidating to one larger node is cheaper than our previous multi-node setup because we save ~$11.00/month by paying for only one Public IP address instead of four.*

## 4. Scenario B: Surge State (Active Attack)
**Definition:** A major botnet attack generates **10 GB** of log data (approx. 20 million lines/requests). The system processes, aggregates, and then purges this data daily.

| Resource | Usage | Calculation Details | Cost Impact |
| :--- | :--- | :--- | :--- |
| **Base Infrastructure** | Fixed | (See Idle State) | $36.53 |
| **CloudWatch Logs** | 10 GB Ingestion | 10 GB * $0.50/GB | +$5.00 |
| **Lambda** | 20M Invocations | (20M - 1M Free Tier) * $0.20 | +$3.80 |
| **DynamoDB Writes** | 20M Writes | 20M * $0.625/million | +$12.50 |
| **DynamoDB Storage** | 10 GB held for 1 day | (10GB * $0.25) / 30 days | +$0.08 |
| **TOTAL** | | | **$57.91 / month** |

*Note on Storage Savings:*
1.  **Source Logs:** CloudWatch logs are deleted immediately after the Lambda triggers, preventing duplicate storage costs.
2.  **Database Logs:** We utilize a **Daily Purge**. We only pay to hold the raw 10GB for ~24 hours before it is aggregated and deleted. This keeps storage costs negligible ($0.08) even during high traffic.

## 5. Profit / Monetization Model
Pricing strategy involves passing a usage-based cost to the customer with an additional markup to cover operational overhead and R&D.

* **Cost to us (Surge):** ~$57.91/month
* **Subscription Price:** $150.00/month (Enterprise Plan)
* **Gross Margin:** ~61%

## 6. Financial Guardrails
While the "Daily Purge" protects us from long-term storage costs, it does not protect against **Write Costs** during the attack itself.
* If **CloudWatch Ingestion** exceeds 20GB/day, the `emergency_terminate.sh` script is triggered.
* **Immediate Action:** The EC2 instance is terminated to stop the flow of logs at the source, preventing the Lambda function from incurring further database write charges.