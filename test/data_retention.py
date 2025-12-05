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
