# API Documentation — Lambda Functions

This document describes the three Lambda functions used by the project: `edit_env_var`, `LogProcessor`, and `AggregateLogs`.

**Purpose:** Central reference for triggers, inputs, outputs, environment variables, required IAM permissions, and example events for each Lambda.

---

**Common Notes**:
- **DynamoDB tables referenced:** `ParsedLogs`, `AggregatedLogData`.
- **Environment variable (used across Lambdas):** `EXCLUDED_IP_SUBNETS` — a comma-separated list of CIDR subnets which the Lambdas will treat as excluded/ignored. Example: `10.0.0.0/8,192.168.0.0/16`.
- **Networking:** `LogProcessor` performs external HTTP(S) lookups (ipinfo.io and RDAP) and therefore requires internet access (VPC NAT gateway or no VPC). Consider caching lookups or using an internal enrichment service to reduce latency and rate limits.
- **Time zones:** `LogProcessor` converts epoch timestamps to Pacific Time (UTC-8) by applying a fixed offset. If daylight savings handling is required, replace the fixed offset with timezone-aware libraries.

---

**Lambda: `edit_env_var` (file: `edit_env_var.py`)**

- **Purpose:** Update (or append to) an environment variable on a target Lambda function. Useful to append new values to comma-separated environment keys such as `EXCLUDED_IP_SUBNETS`.
- **Primary boto3 client used:** `lambda` (`lambda_client.get_function_configuration`, `lambda_client.update_function_configuration`).
- **Trigger / Invocation:** Invoked manually or by another service. Expects a JSON event (see example below).

- **Expected Event (example):**
```
{
	"target_function_name": "LambdaProcessLogs",
	"env_key": "EXCLUDED_IP_SUBNETS",
	"env_value": "203.0.113.0/24"
}
```

- **Behavior:**
	- Fetches the current function configuration and environment variables for `target_function_name`.
	- If `env_key` already exists and is non-empty, appends the new `env_value` to the existing value separated by a comma. Otherwise sets the key to `env_value`.
	- Calls `update_function_configuration` to persist the environment change.

- **Response (successful):** JSON containing `status`, `target`, `env_vars` (full environment map), and `lambda_update_state` (value of `LastUpdateStatus` from the update response).

- **Required IAM permissions:**
	- `lambda:GetFunctionConfiguration` on the target function
	- `lambda:UpdateFunctionConfiguration` on the target function

- **Notes & Best Practices:**
	- Environment updates trigger a configuration update which may cause a brief window where new invocations use the updated environment. Avoid frequent updates in high-throughput systems.
	- Consider validation on appended values (for example CIDR validation) before persisting.

---

**Lambda: `LogProcessor` (file: `LogProcessor.py`)**

- **Purpose:** Decode and parse CloudWatch Logs (CloudWatch Logs subscription payload), extract VPC Flow Log lines, apply guardrails (excluded subnets and academic IP filtering), and persist parsed items into the `ParsedLogs` DynamoDB table.

- **Primary boto3 clients / resources:**
	- DynamoDB resource (`ParsedLogs` table)

- **External calls:**
	- `ipinfo.io` API to lookup ASN/org for an IP
	- ARIN RDAP endpoint (`rdap.arin.net`) for WHOIS/registry information

- **Guardrails implemented in code:**
	- **Excluded IPs:** Reads `EXCLUDED_IP_SUBNETS` from the environment and skips records whose source IP is in any of those subnets.
	- **Academic Institution exclusion:** performs org lookups via ipinfo and RDAP and skips flagging traffic as malicious if org names match common academic keywords.

- **Trigger / Invocation:** Triggered by CloudWatch Logs subscription. Expects the CloudWatch Logs event structure that contains `awslogs.data` (a base64-encoded gzip payload).

- **Flow / Behavior:**
 1. Decode `event['awslogs']['data']` (base64) and decompress with gzip.
 2. Parse the JSON payload and iterate `logEvents`.
 3. For each `message` containing a VPC Flow Log line, split fields and extract relevant fields (srcaddr, srcport, dstport, protocol, packets, bytes, start, end).
 4. Convert epoch timestamps to Pacific Time using a fixed offset of UTC-8 (see note above regarding DST).
 5. Skip items whose source IP is in excluded subnets.
 6. Use ASN/RDAP lookups to decide whether the IP appears to belong to an academic institution — if academic, mark as not malicious. Otherwise mark `malicious: True`.
 7. Persist a parsed item to DynamoDB table `ParsedLogs` with a generated `ID` (UUID) and the parsed fields.

- **Parsed item format (as written to DynamoDB):**
```
{
	"ID": "<uuid>",
	"srcaddr": "198.51.100.1",
	"srcport": 443,
	"dstport": 44818,
	"protocol": 6,
	"packets": 10,
	"bytes": 12345,
	"start": "YYYY-MM-DD HH:MM:SS",  # Pacific time (fixed offset)
	"end": "YYYY-MM-DD HH:MM:SS",
	"malicious": true|false
}
```

- **Example simplified CloudWatch Logs subscription event (structure):**
```
{
	"awslogs": {
		"data": "<base64 gzipped payload>"
	}
}
```

- **Required IAM permissions:**
	- `dynamodb:PutItem` on the `ParsedLogs` table (or `dynamodb:*` as appropriate)
	- (CloudWatch Logs subscription will provide the trigger; basic logging permissions are handled by the Lambda service role)

- **Network requirements & considerations:**
	- Needs outbound internet access to reach `ipinfo.io` and RDAP endpoints (or use a VPC + NAT gateway).
	- External lookups are synchronous in the current implementation — consider implementing caching, batching, or asynchronous enrichment to reduce latency and external rate-limit exposure.

- **Errors & edge cases:**
	- The parser expects at least 14 fields in a flow log line. Lines with fewer fields are skipped.
	- Timestamps are expected as integer epoch seconds; malformed or missing timestamps cause the record to be skipped.

---

**Lambda: `AggregateLogs` (file: `AggregateLogs.py`)**

- **Purpose:** Full scan of the `ParsedLogs` DynamoDB table, group/aggregate records by `(srcaddr, dstport)`, upsert aggregated totals into `AggregatedLogData`, and delete the raw items from `ParsedLogs`.

- **Primary boto3 clients / resources:**
	- DynamoDB resource (`ParsedLogs` and `AggregatedLogData` tables)
	- Lambda client (used in `get_env_var` to fetch environment variables) — note: implementation has a bug (see Notes).

- **Aggregation details:**
	- Aggregates per key (srcaddr, dstport): `bytes_total`, `records_total`, and `last_seen` (timestamp of most recent record).
	- Uses `UpdateExpression` with `if_not_exists` to increment totals atomically.

- **Typical flow:**
 1. Scan `ParsedLogs` table (full table scan; the implementation pages through `LastEvaluatedKey`).
 2. Optionally filter out items whose `srcaddr` is in the `EXCLUDED_IP_SUBNETS` environment variable (the function tries to read this via `get_env_var`).
 3. Aggregate records in memory and perform `UpdateItem` calls against `AggregatedLogData` for each aggregation key.
 4. Delete raw items from `ParsedLogs` using `batch_writer()`.

- **Sample aggregate upsert (pseudo):**
```
UpdateExpression:
	SET id = if_not_exists(id, :id),
			last_seen = :ls,
			bytes_total = if_not_exists(bytes_total, :zero) + :b,
			records_total = if_not_exists(records_total, :zero) + :r

ExpressionAttributeValues: {...}
```

- **Required IAM permissions:**
	- `dynamodb:Scan` on `ParsedLogs`
	- `dynamodb:UpdateItem` on `AggregatedLogData`
	- `dynamodb:DeleteItem` (or use `dynamodb:BatchWriteItem`) on `ParsedLogs`
	- If `get_env_var` calls `lambda:GetFunctionConfiguration`, the role may also need `lambda:GetFunctionConfiguration` for the function named in code (see Notes).

- **Notes & Known Issues (implementation observations):**
	- `get_env_var()` in `AggregateLogs.py` references a variable `env_key` that is not defined in the function scope; this will raise a `NameError` if that path is reached. Consider refactoring `get_env_var()` to accept a key argument or to directly read `EXCLUDED_IP_SUBNETS` from the environment similar to `LogProcessor`'s `load_subnets_from_env()` implementation.
	- Full table scans on `ParsedLogs` may be expensive for large tables. Consider using a time-based TTL (DynamoDB TTL) and/or a secondary index to query only recent items, or process incremental batches via DynamoDB Streams + Lambda.
	- Deleting every raw item after aggregation is destructive: ensure you have the retention/archival policy needed before enabling this.

---

**Operational Recommendations**
- Use least-privilege IAM roles scoped to the specific table ARNs and function names.
- Add retries and exponential backoff around network calls (ipinfo/RDAP) and DynamoDB operations.
- For `LogProcessor`, consider asynchronous enrichment: write raw parsed rows first, then run an enrichment pipeline (to avoid external call latency in the ingestion path).
- Add metrics and alarms for the following signals: number of parsed records, number of aggregated groups, errors during parsing, DynamoDB throttling, and external lookup failures.

---

**Appendix: Example test / local event for `LogProcessor`**
- Create a small gzipped base64 payload locally to simulate a CloudWatch Logs subscription event. Ensure your test payload contains a `logEvents` array and each `logEvent` has a `message` that matches a VPC Flow Log line.

Example local Python snippet to create the `awslogs.data` payload:
```
import json, gzip, base64
payload = {"logEvents": [{"id":"1","timestamp":1600000000000,"message":"2 123456789012 eni-abc123 198.51.100.1 203.0.113.5 12345 80 6 1 1000 1610000000 1610000060 some-id"}]}
gz = gzip.compress(json.dumps(payload).encode('utf-8'))
enc = base64.b64encode(gz).decode('utf-8')
event = {"awslogs": {"data": enc}}
print(json.dumps(event))
```

---

If you'd like, I can also:
- add IAM policy examples for each Lambda role,
- add a CI/CD snippet to deploy or update these Lambdas,
- or patch the `AggregateLogs.py` bug to use a safer env-var read.

