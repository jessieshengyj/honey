import boto3
import json
import gzip
import base64
import random
import ipaddress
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
    ip_address = "198.168.66.69" # Any random IP
    start = "1764932949"

    current_config = lambda_client.get_function_configuration(
        FunctionName="LambdaProcessLogs"
    )

    current_env = current_config.get("Environment", {}).get("Variables", {})

    test_exclusion = False
    
    if "EXCLUDED_IP_SUBNETS" in current_env:
        subnets_string = current_env["EXCLUDED_IP_SUBNETS"]
        subnets = []

        for cidr in subnets_string.split(","):
            cidr = cidr.strip()
            if cidr:
                try:
                    subnets.append(ipaddress.ip_network(cidr))
                except ValueError:
                    # Ignore malformed entries
                    pass
        if subnets:
            test_exclusion = True
            net = subnets[0]
            if net.num_addresses == 1:  # /32
                ip_address = str(net.network_address)
            else:
                ip_address = str(next(net.hosts()))

    # Payload to send, replace logGroup and subscriptionFilters with CloudWatch logging name and filter respectively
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
                FilterExpression=Attr("srcaddr").eq(ip) & Attr("start").eq(timestamp) & Attr("end").eq(timestamp)
            )
            print(response)
            items = response.get("Items", [])

            # Assert that DynamoDB returned no item
            if test_exclusion:
                assert not items, f"Items found for src_address={ip} and start={timestamp} and end={timestamp}"

            else:
                assert items, f"Missing item for src_address={ip} and start={timestamp} and end={timestamp}"
            

            return {
                "status": "Lambda invoked, Test passed"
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
