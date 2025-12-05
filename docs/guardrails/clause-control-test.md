# Clause->Control->Tests

## Clause->Control->Test 1

### 1. Identify the Clause
Text: "Legitimate operational actors (engineering team, CI/CD runners, EC2 provisioning IPs) must not be ingested into the fraud dataset, and any accidentally ingested records must be removed."  
Sovereignty lens: Protects engineering actors from becoming surveillance subjects (PIPEDA, Schedule 1, Section 4.4.1: "Organizations shall not collect personal information indiscriminately. Both the amount and the type of information collected shall be limited to that which is necessary to fulfill the purposes identified.") and prevents contamination of fraud data.

### 2. Design the Control

| Control | Enforcement Point | Implementation Notes |
|--------|-------------------|----------------------|
| Maintain an exclusion list preventing writes for known-legitimate IPs. | Lambda compute (ingestion path) | Exclusion list stored in Lambda environment variable. |
| When exclusion list changes, purge previously ingested records for those IPs during weekly aggregation. | Lambda compute (scheduled weekly) | It loads the current exclusion list from the parsing Lambda’s environment variable, scans DynamoDB for matching `srcaddr`, and deletes those records. |

### 3. Write the Failing Test (Red Bar)
```python
import boto3
import json
import gzip
import base64
from boto3.dynamodb.conditions import Key, Attr
from datetime import datetime, timezone, timedelta

# Initialize Lambda client
lambda_client = boto3.client("lambda")
# Initialize DynamoDB client
dynamodb = boto3.resource("dynamodb")
table_name = "ParsedLogs"  # Replace with your table name
table = dynamodb.Table(table_name)

def lambda_handler(event, context):
    # Target Lambda name
    target_lambda_name = "LambdaProcessLogs"
    ip_address = "70.71.161.218"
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
    ip_address = "198.247.0.50"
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
