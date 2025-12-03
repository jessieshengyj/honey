#!/bin/bash
# EMERGENCY TERMINATION SCRIPT (CLUSTER WIDE)
# Operational Playbook: ID-99 (Cost/Security Containment)
# -------------------------------------------------------
# USAGE: ./emergency_terminate.sh
# PURPOSE: Gracefully terminates ALL honeypot nodes (HTTP, HTTPS, MySQL, RDP, Ops)
#          to prevent further cost accrual or security compromise.

# CONFIGURATION - Cluster Inventory
# 1. HTTP Honeypot (Oregon)
NODE_HTTP="i-0e776cd527eefabe5"
# 2. HTTPS Honeypot (Oregon)
NODE_HTTPS="i-0cde0435a7249e226"
# 3. MySQL Honeypot (Oregon)
NODE_SQL="i-07cc06262fc226cb2"
# 4. SSH/RDP Honeypot (Oregon)
NODE_RDP="i-0641f3cac14a544c2"
# 5. Logging/Ops Node (Oregon)
NODE_LOGS="i-00bfdd55e88b8df67"

REGION="us-west-2"

# EXECUTION
echo "=========================================="
echo "⚠  CRITICAL ACTION: TERMINATING CLUSTER"
echo "=========================================="
echo "Targeting the following nodes:"
echo "1. HTTP:  $NODE_HTTP"
echo "2. HTTPS: $NODE_HTTPS"
echo "3. SQL:   $NODE_SQL"
echo "4. RDP:   $NODE_RDP"
echo "5. LOGS:  $NODE_LOGS"
echo ""
read -p "Are you sure you want to proceed? (Type 'CONFIRM'): " CONFIRMATION

if [[ "$CONFIRMATION" == "CONFIRM" ]]; then
    echo "Initiating cluster termination..."
    # We pass all 5 IDs to the command at once
    aws ec2 terminate-instances --instance-ids $NODE_HTTP $NODE_HTTPS $NODE_SQL $NODE_RDP $NODE_LOGS --region $REGION
    echo "✔ Termination signal sent to all nodes."
else
    echo "Action cancelled."
fi