# Clause->Control->Tests

## Clause->Control->Test 1

### 1. Identify the Clause
**Source**: Honey the Pooh Project Spec
**Text**: "Legitimate operational actors (engineering team, CI/CD runners, EC2 provisioning IPs) must not be ingested into the fraud dataset, and any accidentally ingested records must be removed."  
**Sovereignty lens**: Protects engineering actors from becoming surveillance subjects (PIPEDA, Schedule 1, Section 4.4.1: "Organizations shall not collect personal information indiscriminately. Both the amount and the type of information collected shall be limited to that which is necessary to fulfill the purposes identified.") and prevents contamination of fraud data.

### 2. Design the Control

| Control | Enforcement Point | Implementation Notes |
|--------|-------------------|----------------------|
| Maintain an exclusion list preventing writes for known-legitimate IPs. | Lambda compute (ingestion path) | Exclusion list stored in Lambda environment variable. |
| When exclusion list changes, purge previously ingested records for those IPs during weekly aggregation. | Lambda compute (scheduled weekly) | It loads the current exclusion list from the parsing Lambda’s environment variable, scans DynamoDB for matching `srcaddr`, and deletes those records. |
| Update exclusion list via a dedicated management Lambda. | Lambda invocation | The *exclusion-list management Lambda* accepts a list of IPs, and updates the parsing Lambda's environment variable. This avoids editing the ingestion Lambda directly and centralizes change control. |

### 3. Write the Failing Test (Red Bar)
```python
import boto3
import json
import gzip
import base64
from boto3.dynamodb.conditions import Key, Attr
from datetime import datetime, timezone, timedelta
from time import sleep

# Initialize Lambda client
lambda_client = boto3.client("lambda")
# Initialize DynamoDB client
dynamodb = boto3.resource("dynamodb")
table_name = "ParsedLogs"  # Replace with your table name
table = dynamodb.Table(table_name)

def lambda_handler(event, context):
    # Target Lambda name
    target_lambda_name = "LambdaProcessLogs"
    ip_address = "<ANY_IP_ADDRESS_IN_EXCLUSION_LIST>"
    start = "1764932949"

    # Payload to send
    payload = {
    "messageType": "DATA_MESSAGE",
    "owner": "018252911618",
    "logGroup": "CloudWatchVPCFlowLogs",
    "logStream": "eni-071cb5df22cc6bba6-all",
    "subscriptionFilters": [
        "EC2VPCFlowLogCloudwatchLambdaFilter"
    ],
    "logEvents": [
        {
            "id": "39359319988140243170131952775373233849738241137308205058",
            "timestamp": 1764932949000,
            "message": f"2 018252911618 eni-071cb5df22cc6bba6 {ip_address} 172.31.19.115 60142 6036 6 1 40 {start} {start} ACCEPT OK"
        }
    ]
    }
    actual_payload = {
        "awslogs": {
            "data": (base64.b64encode(gzip.compress(json.dumps(payload).encode('utf-8')))).decode("utf-8")
        }
    }
    # Invoke Lambda synchronously (RequestResponse)
    response = lambda_client.invoke(
        FunctionName=target_lambda_name,
        InvocationType='RequestResponse',  # Use 'Event' for async
        Payload=json.dumps(actual_payload)
    )

    PACIFIC_OFFSET = timedelta(hours=-8)
    # If synchronous, read response
    if "FunctionError" not in response:
        ip = ip_address
        start_utc = datetime.fromtimestamp(int(start), tz=timezone.utc)
        
        timestamp = (start_utc + PACIFIC_OFFSET).strftime("%Y-%m-%d %H:%M:%S")

        try:
            sleep(0.2)
            # Query DynamoDB
            response = table.scan(
                FilterExpression=Attr("srcaddr").eq(ip) & Attr("start").eq(timestamp) & Attr("end").eq(timestamp),
                ConsistentRead=True
            )
            print(response)
            items = response.get("Items", [])

            # Assert that DynamoDB returned no item
            assert not items, f"Items found for src_address={ip} and start={timestamp} and end={timestamp}"

            

            return {
                "status": "Lambda invoked, no items found"
            }

        except AssertionError as ae:
            # Delete each item found
            for item in items:
                # DynamoDB requires both partition key and sort key to delete
                table.delete_item(
                    Key={
                        "ID": item["ID"]
                    }
                )
            raise ae  # Re-raise the assertion error after cleanup

        except Exception as e:
            # DynamoDB/network/permissions errors
            raise e
    else:
        raise Exception(f"Lambda invocation failed with status code: {response.get('StatusCode')}")
```

_Expected First Run_: 🔴 Test fails <br>
Evidence:

### Make it Green
1. Create a Lambda for Testing. Refer to X files for details on setup.
2. Copy the code above for the test.
3. Add the guardrail implementation to the Lambda processing the logs (LambdaProcessLogs), as well as in the daily aggregator Lambda (DailyAggregator). High-level explanation of the implementation below:
    -  Get the exclusion list of IP subnets from the environment variable.
    -  For each IP address in the logs, check whether it is in the list of excluded IPs.
    -  If in the list, do not store the IP in the database.
    -  The code related to this guardrail is commented with "Excluded IP List Guardrail".
4. Re-run the test. The test will now pass.
Screenshot here

## Clause->Control->Test 2

### 1. Identify the Clause
**Source**: Honey the Pooh Empty Chair Perspective  
**Text**: “Traffic originating from verified academic or research institutions must not be labeled as malicious.”  
**Empty-chair stakeholder**: Academic institutions running legitimate research scanners (non-users who may appear in the dataset but must not be harmed by misclassification).  
**Rationale**: Academic scanners often conduct internet-wide scans for research; mislabeling them as adversaries creates reputational risk, contaminates data quality, and violates Canadian PIPEDA purpose-limitation obligations (PIPEDA §4.4: collect only what is necessary for the defined purpose).
**Sovereignty lens**: Protects the empty-chair stakeholder (academic research institutions) from being misclassified as malicious. Supported by PIPEDA Principle 4.6 (Accuracy) which requires that any personal information used for classification must be correct and not misleading. Academic scanners conducting research scans are legitimate actors, so labeling them as malicious would violate accuracy obligations.

### 2. Design the Control

| Control | Enforcement Point | Implementation Notes |
|--------|-------------------|----------------------|
| Maintain an academic-scanner allowlist. | Ingestion Lambda (compute) | Allowlist stored in Lambda environment variable (e.g., `ACADEMIC_ALLOWLIST_DOMAINS="*.edu, *.ac.uk, *.ac.jp, censys.io"`). Before writing any Flow Log entry, Lambda performs reverse DNS (PTR) lookup on `srcaddr`; if the hostname matches the allowlist, do not label as malicious. |
| Preserve academic events for transparency without labeling. | Ingestion Lambda | Academic-origin events may still be stored in DynamoDB but must be marked with `is_malicious=False` and `reason="academic_scanner"`. |
| Weekly verification of allowlist correctness. | EventBridge scheduled job | A scheduled Lambda verifies PTR patterns, retrieves newly discovered academic scanners, and updates allowlist if necessary. |
| Audit events to ensure no academic IP is classified as malicious. | Observability | CloudWatch structured logs capture classification decisions and feed into weekly integrity checks. |

### 3. Write the Failing Test (Red Bar)
```python
import boto3
import json
import gzip
import base64
from boto3.dynamodb.conditions import Key, Attr
from datetime import datetime, timezone, timedelta
from time import sleep

# Initialize Lambda client
lambda_client = boto3.client("lambda")
# Initialize DynamoDB client
dynamodb = boto3.resource("dynamodb")
table_name = "ParsedLogs"  # Replace with your table name
table = dynamodb.Table(table_name)

def lambda_handler(event, context):
    # Target Lambda name
    target_lambda_name = "LambdaProcessLogs"
    ip_address = "140.247.0.50"
    start = "1764932949"

    # Payload to send
    payload = {
    "messageType": "DATA_MESSAGE",
    "owner": "018252911618",
    "logGroup": "CloudWatchVPCFlowLogs",
    "logStream": "eni-071cb5df22cc6bba6-all",
    "subscriptionFilters": [
        "EC2VPCFlowLogCloudwatchLambdaFilter"
    ],
    "logEvents": [
        {
            "id": "39359319988140243170131952775373233849738241137308205058",
            "timestamp": 1764932949000,
            "message": f"2 018252911618 eni-071cb5df22cc6bba6 {ip_address} 172.31.19.115 60142 6036 6 1 40 {start} {start} ACCEPT OK"
        }
    ]
    }
    actual_payload = {
        "awslogs": {
            "data": (base64.b64encode(gzip.compress(json.dumps(payload).encode('utf-8')))).decode("utf-8")
        }
    }
    # Invoke Lambda synchronously (RequestResponse)
    response = lambda_client.invoke(
        FunctionName=target_lambda_name,
        InvocationType='RequestResponse',  # Use 'Event' for async
        Payload=json.dumps(actual_payload)
    )

    PACIFIC_OFFSET = timedelta(hours=-8)
    # If synchronous, read response
    if "FunctionError" not in response:
        ip = ip_address
        start_utc = datetime.fromtimestamp(int(start), tz=timezone.utc)
        
        timestamp = (start_utc + PACIFIC_OFFSET).strftime("%Y-%m-%d %H:%M:%S")

        try:
            sleep(0.2)
            # Query DynamoDB
            response = table.scan(
                FilterExpression=Attr("srcaddr").eq(ip) & Attr("start").eq(timestamp) & Attr("end").eq(timestamp),
                ConsistentRead=True
            )
            print(response)
            items = response.get("Items", [])

            # Assert that DynamoDB returned no item
            assert len(items) == 1, f"{len(items)} items found for src_address={ip} and start={timestamp} and end={timestamp}"

            assert not items[0]["malicious"], f"Item found for src_address={ip} and start={timestamp} and end={timestamp} is malicious"
            for item in items:
                # DynamoDB requires both partition key and sort key to delete
                table.delete_item(
                    Key={
                        "ID": item["ID"]
                    }
                )

            return {
                "status": "Lambda invoked, academic institutions are labelled non-malicious"
            }

        except AssertionError as ae:
            # Delete each item found
            for item in items:
                # DynamoDB requires both partition key and sort key to delete
                table.delete_item(
                    Key={
                        "ID": item["ID"]
                    }
                )
            raise ae  # Re-raise the assertion error after cleanup

        except Exception as e:
            # DynamoDB/network/permissions errors
            raise e
    else:
        raise Exception(f"Lambda invocation failed with status code: {response.get('StatusCode')}")
```

_Expected First Run_: 🔴 Test fails <br>
Evidence:

### Make it Green
1. Create a Lambda for Testing. Refer to X files for details on setup.
2. Copy the code above for the test.
3. Add the guardrail implementation to the Lambda processing the logs (LambdaProcessLogs) and the daily aggregator Lambda (DailyAggregator). High-level explanation of the implementation below:
    -  Get the IP address from the log.
    -  Do ASN lookup via ipinfo.io
    -  Do RDAP lookup (WHOIS).
    -  If the ASN contains an academic keyword or the WHOIS returns an organization with an academic keyword, exclude from the list.
    -  The code related to this guardrail is commented with "Academic Institution Exclusion Guardrail".
4. Re-run the test. The test will now pass.
Screenshot here

## Clause->Control->Test 3

### 1. Identify the Clause
**Source**: Honey the Pooh Empty Chair Perspective  
**Text**: “Traffic originating from verified academic or research institutions must not be labeled as malicious.”  
**Empty-chair stakeholder**: Academic institutions running legitimate research scanners (non-users who may appear in the dataset but must not be harmed by misclassification).  
**Rationale**: Academic scanners often conduct internet-wide scans for research; mislabeling them as adversaries creates reputational risk, contaminates data quality, and violates Canadian PIPEDA purpose-limitation obligations (PIPEDA §4.4: collect only what is necessary for the defined purpose).
**Sovereignty lens**: Protects the empty-chair stakeholder (academic research institutions) from being misclassified as malicious. Supported by PIPEDA Principle 4.6 (Accuracy) which requires that any personal information used for classification must be correct and not misleading. Academic scanners conducting research scans are legitimate actors, so labeling them as malicious would violate accuracy obligations.

### 2. Design the Control

| Control | Enforcement Point | Implementation Notes |
|--------|-------------------|----------------------|
| Maintain an academic-scanner allowlist. | Ingestion Lambda (compute) | Allowlist stored in Lambda environment variable (e.g., `ACADEMIC_ALLOWLIST_DOMAINS="*.edu, *.ac.uk, *.ac.jp, censys.io"`). Before writing any Flow Log entry, Lambda performs reverse DNS (PTR) lookup on `srcaddr`; if the hostname matches the allowlist, do not label as malicious. |
| Preserve academic events for transparency without labeling. | Ingestion Lambda | Academic-origin events may still be stored in DynamoDB but must be marked with `is_malicious=False` and `reason="academic_scanner"`. |
| Weekly verification of allowlist correctness. | EventBridge scheduled job | A scheduled Lambda verifies PTR patterns, retrieves newly discovered academic scanners, and updates allowlist if necessary. |
| Audit events to ensure no academic IP is classified as malicious. | Observability | CloudWatch structured logs capture classification decisions and feed into weekly integrity checks. |

### 3. Write the Failing Test (Red Bar)
```python
import boto3
import json
from time import sleep
from boto3.dynamodb.conditions import Key, Attr
from datetime import datetime, timezone, timedelta

# Initialize DynamoDB client
dynamodb = boto3.resource("dynamodb")
table_name = "ParsedLogs"  # Replace with your table name
table = dynamodb.Table(table_name)

def lambda_handler(event, context):
    # Pacific Time is UTC-8 in standard time
    PACIFIC_OFFSET = timedelta(hours=-8)
    pacific_tz = timezone(PACIFIC_OFFSET)

    # Current time in Pacific Time
    now_pacific = datetime.now(pacific_tz)

    # Yesterday's date in Pacific Time
    yesterday_pacific = now_pacific - timedelta(days=1)

    # Yesterday at 12:00 AM Pacific Time
    yesterday_midnight_pacific = yesterday_pacific.replace(
        hour=0, minute=0, second=0, microsecond=0
    )

    # Convert to string for DynamoDB
    yesterday_midnight = yesterday_midnight_pacific.strftime("%Y-%m-%d %H:%M:%S")

    try:
        sleep(0.2)
        # Query DynamoDB
        response = table.scan(
            FilterExpression=Attr("start").lt(yesterday_midnight) & Attr("end").lt(yesterday_midnight),
            ConsistentRead=True
        )
        print(response)
        items = response.get("Items", [])

        # Assert that DynamoDB returned no item
        assert not items, f"Items found when expecting empty."

        return {
            "status": "Raw logs are not kept for longer than a day."
        }

    except Exception as e:
        # DynamoDB/network/permissions errors
        raise e
```

_Expected First Run_: 🔴 Test fails <br>
Evidence:

### Make it Green
1. Create a Lambda for Testing. Refer to X files for details on setup.
2. Copy the code above for the test.
3. Add the guardrail implementation to the daily aggregator Lambda (DailyAggregator). High-level explanation of the implementation below:
    -  Get the logs from DynamoDB Table ParsedLogs.
    -  Aggregate the logs based on the Src IP Address and the Dst IP Address.
    -  Push aggregated data into DynamoDB AggregatedLogData.
    -  Delete all logs from DynamoDB Table ParsedLogs.
    -  The code related to this guardrail is commented with "TTL Aggregation Guardrail".
4. Re-run the test. The test will now pass.
Screenshot here
