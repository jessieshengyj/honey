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
    [Lambda Code Here](lambda_code/LogProcessor.py)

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


## 9. Daily Aggregator Dynamo DB Setup
1.  Navigate to **DynamoDB**.
2.  Click **Create table**.
3.  Configure:
    -   **Table name:** `AggregatedLogData`
    -   **Partition key:** `srcaddr`
    -   **Sort key:** `dstport`
4.  Click **Create table**.

## 10. Daily Aggregator Setup
1. In the console go to lambda --> Create Function
2. Name it (We will refer to it as DailyAggregator)
3. Set the runtime to Python 3.14 (or latest if newer version is desired).
4. Paste the code from  [AggregateLogs.py](lambda_code/AggregateLogs.py) into lambda function
5. Under configuration -> General Configuration -> Click Edit
6. Change the Timeout to be 15 min
7. Click save


## 11. Add DynamoDB Permissions to Lambda Execution Role

1.  Go to the **Configuration** tab → **Permissions**.
2.  Click the **Execution Role name**.
3.  Click **Add permissions → Create inline policy**.
4.  For the service, choose **DynamoDB**.
5.  Select **All DynamoDB actions**.
6.  For resources, select **All**.
7.  Name the policy (e.g., `AllowDynamoDBAccess`).
8.  Save the policy.
9.  Click **Add permission** and then **Create inline policy**. We need another policy.
10. Switch to JSON format.
11. Enter
```
{
	"Version": "2012-10-17",
	"Statement": [
		{
			"Effect": "Allow",
			"Action": [
				"lambda:GetFunctionConfiguration"
			],
			"Resource": <INSERT_ARN_OF_LAMBDA_WITH_ENV_VAR>
		}
	]
}
```
12. Click **Next**.
13. Give a name and save.


## 12. Event Bridge Scheduler 
1. In the console go to Event Bridge. -> Schedules -> Click Create Schedule
2. Enter the schedule name as desired (We will refer to it as DailyLambdaTrigger)
3. For Schedule Patter select Recurring Schedule
4. For Schedule type select Rate-Based schedule
5. Set the Rate Expression to 1 days
6. Set Flexible time window to 15 minutes (can be shorter if desired)
7. Leave Timeframe blank
8. Click next
9. Select Lambda as the Target Detail
10. Under invoke specify the daily aggregator lambda function
11. Click Skip to Review and create schedule
12. Scroll to bottom and click create schedule


## Setup Complete



You now have: - EC2 instance running
- VPC Flow Logs capturing traffic
- CloudWatch receiving logs
- Lambda processing logs
- DynamoDB storing parsed results
