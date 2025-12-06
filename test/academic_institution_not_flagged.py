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
    target_lambda_name = "LambdaProcessLogs" # Replace with your lambda name
    ip_address = "140.247.0.50"
    start = "1764932949"

    # Payload to send, change logGroup and subscriptionFilters to your CloudWatch log name and filter respectively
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
        InvocationType='RequestResponse',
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

            
            assert len(items) == 1, f"{len(items)} items found for src_address={ip} and start={timestamp} and end={timestamp}"

            # Assert that academic institution is not malicious
            assert not items[0]["malicious"], f"Item found for src_address={ip} and start={timestamp} and end={timestamp} is malicious"
            for item in items:
                # DynamoDB delete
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
                # DynamoDB delete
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
