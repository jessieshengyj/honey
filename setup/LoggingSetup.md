# EC2 + VPC Flow Logs + Lambda + DynamoDB Setup Guide

## 1. Launch Your EC2 Instance

1.  Navigate to **EC2 → Instances**.
2.  Click **Launch instances**.
3.  Select **Ubuntu** as the OS (recommended).
4.  Generate a new **SSH key pair**.
5.  Configure the rest of the instance as desired and launch it.

## 2. Configure Security Group

1.  In the EC2 console, **select your instance**.
2.  In the lower panel, click the **hyperlinked Security Group**.
3.  Click **Edit inbound rules**.
4.  Add the following rules:
    -   **Rule 1**
        -   Type: **All TCP**
        -   Source: **Anywhere**
    -   **Rule 2**
        -   Type: **All UDP**
        -   Source: **Anywhere**
    -   **Rule 3 (Optional if pinging desired)**
        -   Type: **All ICMP - IPV4**
        -   Source: **Anywhere**
5.  Click **Save rules**.

## 3. Record Private IPv4 Address

1.  Go back to **EC2 → Instances**.
2.  Select your EC2 instance.
3.  **Note down your Private IPv4 address** --- you will need it later.

## 4. Create VPC Flow Log

1.  With the instance selected, open the **Networking** tab.
2.  Scroll down to **Network interfaces**.
3.  Click the **Interface ID** link.
4.  Scroll down to **Flow logs** → click **Create flow log**.
5.  Configure:
    -   **Name:** `EC2FlowLog`
    -   **Filter:** `All`
    -   **Maximum aggregation interval:** `10 minutes`
    -   **Destination:** **Send to CloudWatch Logs**
    -   **Destination Log Group:** `CloudWatchVPCFlowLogs`
6.  Click **Create and use a new service role**.
7.  Click **Create flow log**.

## 5. Create Lambda Function

1.  Navigate to **Lambda**.
2.  Click **Create function**.
3.  Set:
    -   Name: `LambdaProcessLogs`
    -   Runtime: **Python 3.14**
4.  Click **Create function**.
5.  Once created, paste the code into the lambda function
    [Lambda Code Here](./LambdaCode/LogProcessor.py)

## 6. Add DynamoDB Permissions to Lambda Execution Role

1.  Go to the **Configuration** tab → **Permissions**.
2.  Click the **Execution Role name**.
3.  Click **Add permissions → Create inline policy**.
4.  For the service, choose **DynamoDB**.
5.  Select **All DynamoDB actions**.
6.  For resources, select **All**.
7.  Name the policy (e.g., `AllowDynamoDBAccess`).
8.  Save the policy.

## 7. Create DynamoDB Table

1.  Navigate to **DynamoDB**.
2.  Click **Create table**.
3.  Configure:
    -   **Table name:** `ParsedLogs`
    -   **Partition key:** `ID`
4.  Click **Create table**.

## 8. Set Up CloudWatch Subscription Filter

1.  Go to **CloudWatch**.
2.  Under **Logs → Log Management**.
3.  Open the log group you created earlier (`CloudWatchVPCFlowLogs`).
4.  Go to the **Subscription filters** tab.
5.  Click **Create → Create Lambda subscription filter**.
6.  Select your Lambda function (`LambdaProcessLogs`).
7.  For **Log format**, choose **Amazon VPC Flow Logs**.
8.  Replace the YOUR_PRIVATE_IPVR_HERE below with the **Private IPv4** address from earlier.

### Subscription Filter Pattern

    [version, account_id, interface_id, srcaddr != "YOUR_PRIVATE_IPV4_HERE", dstaddr != "-", srcport != "-", dstport != "-", protocol, packets, bytes, start, end, action, log_status]

9.  Set filter name: `EC2VPCFlowLogCloudwatchLambdaFilter`.
10. Click **Start Streaming**.

## Setup Complete

You now have: - EC2 instance running
- VPC Flow Logs capturing traffic
- CloudWatch receiving logs
- Lambda processing logs
- DynamoDB storing parsed results
