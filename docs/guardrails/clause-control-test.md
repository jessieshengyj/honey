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

