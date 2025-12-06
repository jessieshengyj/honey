# Clause->Control->Tests

Test Lambda Setup: [test_lambda_setup.md](../../setup/test_lambda_setup.md)

## Clause->Control->Test 1

### 1. Identify the Clause
**Source**: Honey the Pooh Project Spec<br>
**Text**: "Legitimate operational actors (engineering team, CI/CD runners, EC2 provisioning IPs) must not be ingested into the fraud dataset, and any accidentally ingested records must be removed."  <br>
**Sovereignty lens**: Protects engineering actors from becoming surveillance subjects (PIPEDA, Schedule 1, Section 4.4.1: "Organizations shall not collect personal information indiscriminately. Both the amount and the type of information collected shall be limited to that which is necessary to fulfill the purposes identified.") and prevents contamination of fraud data.

### 2. Design the Control

| Control | Enforcement Point | Implementation Notes |
|--------|-------------------|----------------------|
| Maintain an exclusion list preventing writes for known-legitimate IPs. | Lambda compute (ingestion path) | Exclusion list stored in Lambda environment variable. |
| When exclusion list changes, purge previously ingested records for those IPs during daily aggregation. | Lambda compute (scheduled daily) | It loads the current exclusion list from the parsing Lambda’s environment variable, scans DynamoDB for matching `srcaddr`, and deletes those records. |
| Update exclusion list via a dedicated management Lambda. | Lambda invocation | The *exclusion-list management Lambda* accepts a list of IPs, and updates the parsing Lambda's environment variable. This avoids editing the ingestion Lambda directly and centralizes change control. Setup found in [exclusion_list_setup_instructions.md](../../setup/exclusion_list_setup_instructions.md) |

### 3. Write the Failing Test (Red Bar)
Go to [excluded_ip_test.py](../../test/excluded_ip_test.py)

_Expected First Run_: 🔴 Test fails <br>
Evidence: ![](../../img/excluded_ip_test_fail.png)

### Make it Green
1. Create a Lambda for Testing. Refer to X files for details on setup.
2. Copy the code above for the test.
3. Add the guardrail implementation to the Lambda processing the logs (LambdaProcessLogs), as well as in the daily aggregator Lambda (DailyAggregator). High-level explanation of the implementation below:
    -  Get the exclusion list of IP subnets from the environment variable.
    -  For each IP address in the logs, check whether it is in the list of excluded IPs.
    -  If in the list, do not store the IP in the database.
    -  The code related to this guardrail is commented with "Excluded IP List Guardrail".
4. Re-run the test. The test will now pass.
![](../../img/excluded_ip_test_pass.png)

## Clause->Control->Test 2

### 1. Identify the Clause
**Source**: Honey the Pooh Empty Chair Perspective  <br>
**Text**: “Traffic originating from verified academic or research institutions must not be labeled as malicious.”  <br>
**Empty-chair stakeholder**: Academic institutions running legitimate research scanners (non-users who may appear in the dataset but must not be harmed by misclassification).  <br>
**Rationale**: Academic scanners often conduct internet-wide scans for research; mislabeling them as adversaries creates reputational risk, contaminates data quality, and violates Canadian PIPEDA purpose-limitation obligations (PIPEDA §4.4: collect only what is necessary for the defined purpose).<br>
**Sovereignty lens**: Protects the empty-chair stakeholder (academic research institutions) from being misclassified as malicious. Supported by PIPEDA Principle 4.6 (Accuracy) which requires that any personal information used for classification must be correct and not misleading. Academic scanners conducting research scans are legitimate actors, so labeling them as malicious would violate accuracy obligations.

### 2. Design the Control

| Control | Enforcement Point | Implementation Notes |
|--------|-------------------|----------------------|
| Maintain an academic-scanner allowlist. | Ingestion Lambda (compute) | Allowlist based on ipinfo.io and rdap.arin.net. Before writing any Flow Log entry, Lambda performs ASN lookup via ipinfo.io and RDAP lookup (WHOIS) on `srcaddr`; if the hostname matches an academic institution, do not label as malicious. |
| Preserve academic events for transparency without labeling. | Ingestion Lambda | Academic-origin events may still be stored in DynamoDB but must be marked with `malicious=False`. |

### 3. Write the Failing Test (Red Bar)
Go to [academic_institution_not_flagged.py](../../test/academic_institution_not_flagged.py)
_Expected First Run_: 🔴 Test fails <br>
Evidence: ![](../../img/academic_institution_not_flagged_fail.png)

### 4. Make it Green
1. Create a Lambda for Testing. Refer to X files for details on setup.
2. Copy the code above for the test.
3. Add the guardrail implementation to the Lambda processing the logs (LambdaProcessLogs) and the daily aggregator Lambda (DailyAggregator). High-level explanation of the implementation below:
    -  Get the IP address from the log.
    -  Do ASN lookup via ipinfo.io
    -  Do RDAP lookup (WHOIS).
    -  If the ASN contains an academic keyword or the WHOIS returns an organization with an academic keyword, exclude from the list.
    -  The code related to this guardrail is commented with "Academic Institution Exclusion Guardrail".
4. Re-run the test. The test will now pass.
![](../../img/academic_institution_not_flagged_pass.png)

## Clause->Control->Test 3

### 1. Identify the Clause
**Source:** Internal Compliance Promise (Data Minimization & Storage Limitation) <br>
**Text:** "Raw event data and aggregated analytics data shall not be retained for more than **1 day**. All data must automatically expire after 24 hours."<br>
**Sovereignty lens:** Ensures data is not kept longer than necessary. Under PIPEDA Principle 4.5, organizations must retain personal information "only as long as necessary for the fulfilment of those purposes."

### 2. Design the Control

| Control | Enforcement Point | Implementation Notes |
|--------|-------------------|----------------------|
| Delete raw network records after 24 hours. | Data layer and Lambda Compute | Scheduled Lambda (EventBridge, daily) queries for items older than 24h and deletes them. |
| Aggregate raw network records into dialy summaries. | Data layer (Lambda to Aggregations table in DynamoDB) | A dedicated aggregation Lambda runs every day, scans raw records for the day, computes aggregation, and writes the data into separate DynamoDB table. Raw records are not copied into the aggregate—only computed metrics—to avoid unnecessary retention. |

### 3. Write the Failing Test (Red Bar)
Go to [data_retention.py](../../test/data_retention.py)

_Expected First Run_: 🔴 Test fails <br>
Evidence: ![](../../img/data_retention_fail.png)

### 4. Make it Green
1. Create a Lambda for Testing. Refer to X files for details on setup.
2. Copy the code above for the test.
3. Add the guardrail implementation to the daily aggregator Lambda (DailyAggregator). High-level explanation of the implementation below:
    -  Get the logs from DynamoDB Table ParsedLogs.
    -  Aggregate the logs based on the Src IP Address and the Dst IP Address.
    -  Push aggregated data into DynamoDB AggregatedLogData.
    -  Delete all logs from DynamoDB Table ParsedLogs.
    -  The code related to this guardrail is commented with "TTL Aggregation Guardrail".
4. Re-run the test. The test will now pass.
![](../../img/data_retention_pass.png)
