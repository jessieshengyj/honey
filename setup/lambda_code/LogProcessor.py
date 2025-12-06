import json
import boto3
import gzip
import base64
import uuid
from datetime import datetime, timezone, timedelta

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('ParsedLogs')

# Pacific Time offset (UTC-8)
PACIFIC_OFFSET = timedelta(hours=-8)

# --- VPC Flow Log Parser ---
def parse_vpc_flow_log(message):
    print("\n--- Parsing VPC Flow Log Line ---")
    print("Raw log line:", message)

    parts = message.split()
    print("Split parts:", parts)

    if len(parts) < 14:
        print("ERROR: Invalid flow log format (less than 14 fields). Skipping...")
        return None

    try:
        # Convert start/end to Pacific Time
        start_utc = datetime.fromtimestamp(int(parts[10]), tz=timezone.utc)
        end_utc = datetime.fromtimestamp(int(parts[11]), tz=timezone.utc)

        start_pacific = (start_utc + PACIFIC_OFFSET).strftime("%Y-%m-%d %H:%M:%S")
        end_pacific = (end_utc + PACIFIC_OFFSET).strftime("%Y-%m-%d %H:%M:%S")

        parsed = {
            "ID": str(uuid.uuid4()),
            "srcaddr": parts[3],
            "srcport": int(parts[5]),
            "dstport": int(parts[6]),
            "protocol": int(parts[7]),
            "packets": int(parts[8]),
            "bytes": int(parts[9]),
            "start": start_pacific,
            "end": end_pacific
        }

        print("Parsed item:", json.dumps(parsed, indent=2))
        return parsed

    except Exception as e:
        print("ERROR: Failed to parse VPC Flow Log:", str(e))
        return None


def lambda_handler(event, context):
    print("\n================ Lambda Triggered ================\n")
    print("Incoming Event:", json.dumps(event, indent=2))

    # Decode CloudWatch Logs payload
    try:
        print("Decoding base64 payload...")
        compressed_payload = base64.b64decode(event['awslogs']['data'])
        print("Payload decoded. Decompressing with gzip...")

        json_payload = gzip.decompress(compressed_payload)
        print("Decompression successful.")

        logs = json.loads(json_payload)
        print("JSON payload loaded:", json.dumps(logs, indent=2))

    except Exception as e:
        print("ERROR: Failed to decode CloudWatch Logs payload:", str(e))
        return {
            'statusCode': 500,
            'body': 'Failed to decode CloudWatch Logs payload'
        }

    # Iterate over each log event
    for idx, log_event in enumerate(logs.get('logEvents', [])):
        print(f"\n--- Processing Log Event #{idx+1} ---")
        print("Log event raw:", json.dumps(log_event, indent=2))

        message = log_event['message'].strip()
        print("Extracted message:", message)

        # Parse VPC flow log
        parsed_item = parse_vpc_flow_log(message)

        # Skip invalid or non-flow logs
        if not parsed_item:
            print("Skipping invalid/parsed=NONE log event.")
            continue

        # Store in DynamoDB
        try:
            print("Writing parsed item to DynamoDB:", json.dumps(parsed_item, indent=2))
            table.put_item(Item=parsed_item)
            print("SUCCESS: Item written to DynamoDB.")
        except Exception as e:
            print("ERROR: Failed to write to DynamoDB:", str(e))

    print("\n=============== Processing Complete ===============\n")
    return {
        'statusCode': 200,
        'body': 'Flow logs processed & stored'
    }
