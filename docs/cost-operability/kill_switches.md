# Operability: Kill Switches & Back-Pressure

## 1. Back-Pressure Mechanisms (Load Shedding)
To prevent the honeypot instances from crashing under load or generating prohibitively expensive log volumes during a DDoS attack, we implement application-level rate limiting.

### Implementation (Apache Config - HTTP Nodes)
We utilize the `mod_ratelimit` module on the HTTP/HTTPS nodes to artificially slow down attackers. This frustrates bots (wasting their time) while limiting the rate at which log entries are generated.

**Config Location:** `/etc/apache2/mods-enabled/ratelimit.conf`

```apache
<IfModule mod_ratelimit.c>
    <Location />
        # Limit bandwidth to 50KB/s per client
        # This keeps the connection open but slows data ingestion
        SetOutputFilter RATE_LIMIT
        SetEnv rate-limit 50
    </Location>
</IfModule>
```
**Result:**
* **Idle:** Legitimate scanners see a slightly slow page.
* **Surge:** The server sheds excess load by throttling responses, preventing CPU exhaustion and reducing the CloudWatch ingestion rate.

## 2. Kill Switches (Emergency Stop)
We have implemented two layers of kill switches to address the risk of runaway costs or security compromise.

### Level 1: Automated Cost Alert (AWS Budgets)
We rely on AWS Budgets to monitor spending against our defined threshold.

* **Trigger:** Monthly forecasted spend > **$55.00** (Set slightly above our $48.50 baseline).
* **Action:**
    1.  AWS sends an email alert to the team admin.
    2.  Admin reviews traffic; if the surge is due to a non-valuable attack (e.g., pure DDoS), the instance is terminated.

**Verification:**
An AWS Budget has been created in the Billing Console with a threshold of $55.00 and email notifications enabled.

### Level 2: Manual Panic Button (Cluster Wide)
In the event of an ethics violation (e.g., inadvertently capturing PII from a minor) or a security breach where the network is compromised, we maintain a master script to immediately terminate the entire cluster.

**Script:** [`scripts/emergency_terminate.sh`](../../scripts/emergency_terminate.sh)

```bash
#!/bin/bash
# EMERGENCY TERMINATION SCRIPT (CLUSTER WIDE)
# Purpose: Terminates ALL honeypot nodes (HTTP, HTTPS, MySQL, RDP, Logs)

# Configuration - Cluster Inventory
NODE_HTTP="i-0e776cd527eefabe5"
NODE_HTTPS="i-0cde0435a7249e226"
NODE_SQL="i-07cc06262fc226cb2"
NODE_RDP="i-0641f3cac14a544c2"
NODE_LOGS="i-00bfdd55e88b8df67"
REGION="us-west-2"

# Execution
aws ec2 terminate-instances --instance-ids $NODE_HTTP $NODE_HTTPS $NODE_SQL $NODE_RDP $NODE_LOGS --region $REGION
````

## 3. Residual Resource Cleanup (Post-Termination)
Terminating the EC2 instances stops the compute charges, but **orphan resources** can continue to accrue costs. The following checklist is executed immediately after the Kill Switch:

### A. Elastic IPs (EIPs)
* **Risk:** AWS charges for unattached Static IPs ($0.005/hr).
* **Action:** Run the following command to identify and release unattached IPs:
  ```bash
  # List unattached IPs in Oregon
  aws ec2 describe-addresses --query "Addresses[?AssociationId==null].PublicIp" --region us-west-2

  # Release specific allocation ID (Copy ID from output above)
  aws ec2 release-address --allocation-id <ALLOCATION_ID> --region us-west-2
  ```
### B. CloudWatch Logs
* **Risk:** Log storage costs $0.50/GB/month indefinitely.
* **Action:** After exporting relevant forensic data to local storage, delete the high-volume log groups:
  ```bash
  # Delete the VPC Flow Logs group
  aws logs delete-log-group --log-group-name CloudWatchVPCFlowLogs --region us-west-2

  # Delete the Application Logs group (if configured)
  aws logs delete-log-group --log-group-name /var/log/apache2/access.log --region us-west-2
  ```