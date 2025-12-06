import json
import boto3
import gzip
import base64
import uuid
from datetime import datetime, timezone, timedelta
import json
import urllib.request
import urllib.error
import os
import ipaddress

# Academic Institution Exclusion Guardrail
ACADEMIC_KEYWORDS = [
    "university",
    "college",
    "institute",
    "polytechnic",
    "school of",
    "community college",
]

# Academic Institution Exclusion Guardrail
def keyword_match(text: str) -> bool:
    if not text:
        return False
    t = text.lower()
    return any(k in t for k in ACADEMIC_KEYWORDS)

# Academic Institution Exclusion Guardrail
def http_get_json(url, timeout=3):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Lambda"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        return None

# ---------------------------------------------
# ASN lookup via ipinfo.io
# ---------------------------------------------
# Academic Institution Exclusion Guardrail
def check_asn_org(ip: str):
    url = f"https://ipinfo.io/{ip}/json"
    resp = http_get_json(url)
    if not resp:
        return False, None, "asn_error"

    org = resp.get("org")
    if keyword_match(org):
        return True, org, "asn"

    return False, org, "asn"


# ---------------------------------------------
# RDAP lookup (WHOIS)
# ---------------------------------------------
# Academic Institution Exclusion Guardrail
def check_rdap_org(ip: str):
    url = f"https://rdap.arin.net/registry/ip/{ip}"
    rdap = http_get_json(url)
    if not rdap:
        return False, None, "rdap_error"

    # Extract org name
    org_name = rdap.get("name")

    # Search vCard arrays
    if "entities" in rdap:
        for ent in rdap["entities"]:
            vcard = ent.get("vcardArray", [])
            if len(vcard) > 1:
                for p in vcard[1]:
                    if p[0] == "fn":
                        org_name = p[3]
                        break

    if keyword_match(org_name):
        return True, org_name, "rdap"

    return False, org_name, "rdap"


# ---------------------------------------------
# Combined classifier
# ---------------------------------------------
# Academic Institution Exclusion Guardrail
def classify_academic_ip(ip: str):
    asn_flag, asn_org, asn_src = check_asn_org(ip)
    rdap_flag, rdap_org, rdap_src = check_rdap_org(ip)

    print(asn_org, rdap_org)

    if asn_flag or rdap_flag:
        return True

    return False

# Excluded IP List Guardrail
def load_subnets_from_env():
    raw = os.environ.get("EXCLUDED_IP_SUBNETS", "")
    subnets = []

    for cidr in raw.split(","):
        cidr = cidr.strip()
        if cidr:
            try:
                subnets.append(ipaddress.ip_network(cidr))
            except ValueError:
                # Ignore malformed entries
                pass
    return subnets

# Excluded IP List Guardrail
SUBNETS = load_subnets_from_env()   # cached for warm starts

# Excluded IP List Guardrail
def ip_in_subnets(ip_str, subnet_list=SUBNETS):
    print(subnet_list)
    try:
        ip = ipaddress.ip_address(ip_str)
        return any(ip in net for net in subnet_list)
    except ValueError:
        return False   # invalid IP string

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

        # Excluded IP List Guardrail
        if ip_in_subnets(parts[3]):
            print("Skipping excluded IP:", parts[3])
            return None

        # Academic Institution Exclusion Guardrail
        academic_ip = classify_academic_ip(parts[3])

        parsed = {
            "ID": str(uuid.uuid4()),
            "srcaddr": parts[3],
            "srcport": int(parts[5]),
            "dstport": int(parts[6]),
            "protocol": int(parts[7]),
            "packets": int(parts[8]),
            "bytes": int(parts[9]),
            "start": start_pacific,
            "end": end_pacific,
            "malicious": not academic_ip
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
