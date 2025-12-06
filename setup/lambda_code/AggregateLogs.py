# TTL Aggregation Guardrail
import boto3
from datetime import datetime
import uuid
import os
import ipaddress

lambda_client = boto3.client("lambda")

# Excluded IP List Guardrail
def get_env_var():
    current_config = lambda_client.get_function_configuration(
        FunctionName="LambdaProcessLogs"
    )

    current_env = current_config.get("Environment", {}).get("Variables", {})

    if "EXCLUDED_IP_SUBNETS" in current_env and current_env[env_key]:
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
        return subnets
    else:
        return []

# Excluded IP List Guardrail
def ip_in_subnets(ip_str, subnet_list):
    print(subnet_list)
    try:
        ip = ipaddress.ip_address(ip_str)
        return any(ip in net for net in subnet_list)
    except ValueError:
        return False   # invalid IP string

dynamodb = boto3.resource('dynamodb')
RAW_TABLE_NAME = "ParsedLogs"
AGG_TABLE_NAME = "AggregatedLogData"

raw_table = dynamodb.Table(RAW_TABLE_NAME)
agg_table = dynamodb.Table(AGG_TABLE_NAME)

# -----------------------------
# Timestamp parser (2 formats)
# -----------------------------
def parse_timestamp(ts):
    for fmt in ("%Y-%m-%d %H:%M:%S", "%m/%d/%Y %H:%M"):
        try:
            return datetime.strptime(ts, fmt)
        except ValueError:
            pass
    raise ValueError(f"Bad timestamp: {ts}")


def lambda_handler(event, context):

    print("\n===== LAMBDA START =====")

    # -----------------------------
    # 1. FULL SCAN
    # -----------------------------
    all_items = []
    resp = raw_table.scan()
    all_items.extend(resp.get("Items", []))

    while resp.get("LastEvaluatedKey"):
        resp = raw_table.scan(ExclusiveStartKey=resp["LastEvaluatedKey"])
        all_items.extend(resp.get("Items", []))

    total_raw = len(all_items)

    if total_raw == 0:
        print("[SUMMARY] No raw logs found. Nothing to aggregate.")
        print("===== LAMBDA END =====\n")
        return {"status": "no_raw_records", "processed": 0}

    # -----------------------------
    # 2. AGGREGATION
    # -----------------------------
    aggregates = {}

    # Excluded IP List Guardrail
    subnet_list = get_env_var()

    for r in all_items:
        try:
            # Excluded IP List Guardrail
            if ip_in_subnets(r["srcaddr"], subnet_list):
                continue
                
            key = (r["srcaddr"], int(r["dstport"]))
        except:
            continue

        try:
            end_ts = parse_timestamp(r["end"])
        except:
            continue

        if key not in aggregates:
            aggregates[key] = {
                "bytes": 0,
                "records": 0,
                "last": end_ts
            }

        agg = aggregates[key]
        agg["bytes"] += int(r["bytes"])
        agg["records"] += 1
        if end_ts > agg["last"]:
            agg["last"] = end_ts

    # -----------------------------
    # 3. UPSERT INTO AGG TABLE
    # -----------------------------
    for (srcaddr, dstport), agg in aggregates.items():
        agg_table.update_item(
            Key={"srcaddr": srcaddr, "dstport": dstport},
            UpdateExpression="""
                SET 
                    id = if_not_exists(id, :id),
                    last_seen = :ls,
                    bytes_total = if_not_exists(bytes_total, :zero) + :b,
                    records_total = if_not_exists(records_total, :zero) + :r
            """,
            ExpressionAttributeValues={
                ":id": str(uuid.uuid4()),
                ":ls": agg["last"].strftime("%Y-%m-%d %H:%M:%S"),
                ":b": agg["bytes"],
                ":r": agg["records"],
                ":zero": 0
            }
        )

    # -----------------------------
    # 4. DELETE RAW ITEMS
    # -----------------------------
    delete_count = 0
    with raw_table.batch_writer() as batch:
        for item in all_items:
            batch.delete_item(Key={"ID": item["ID"]})
            delete_count += 1

    # -----------------------------
    # 5. FINAL SUMMARY
    # -----------------------------
    print(f"[SUMMARY] Raw records processed : {total_raw}")
    print(f"[SUMMARY] Aggregated groups    : {len(aggregates)}")
    print(f"[SUMMARY] Raw records deleted  : {delete_count}")

    print("===== LAMBDA END =====\n")

    return {
        "status": "success",
        "aggregates_updated": len(aggregates),
        "raw_records_deleted": delete_count
    }
