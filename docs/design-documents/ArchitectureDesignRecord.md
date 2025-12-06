# Architecture Decision Record (ADR)

Date: 2025-12-05

Status: Accepted

Context
-------
This repository contains the definitive implementation and configuration choices for a honeypot-based telemetry pipeline and lightweight aggregation/processing system. The code and documents in this repo are treated as the final decisions for architecture, operational guardrails, and dataflows.

Decision Summary
-----------------
We accept and record the following architectural decisions as final for this project:

- The system ingests VPC Flow Logs (or similar network telemetry) and parses them via a Lambda (`LogProcessor`).
- Parsed telemetry is persisted to a dedicated DynamoDB table named `ParsedLogs`.
- A periodic aggregation Lambda (`AggregateLogs`) performs a full-scan of `ParsedLogs`, aggregates metrics by `(srcaddr, dstport)`, upserts aggregates into `AggregatedLogData`, and deletes processed raw items.
- An auxiliary Lambda (`edit_env_var`) manages environment variables on Lambda functions (used to maintain lists such as `EXCLUDED_IP_SUBNETS`).
- The deployment uses permissive inbound access for the honeypot EC2 instance(s); inbound network activity is treated as telemetry (see `TrustModel.md`).
- Guardrails are implemented in code and configuration: excluded IP subnets (`EXCLUDED_IP_SUBNETS`) and academic-institution detection (via ASN and RDAP lookups) are used to reduce false positives.

Architectural Decisions (details)
--------------------------------

**1) Ingestion & Parsing**
- Component: `LogProcessor` Lambda
- Input: CloudWatch Logs subscription event with base64-gzipped payload (`awslogs.data`).
- Behavior: decode, decompress, parse VPC Flow Log lines, apply guardrails (excluded subnets, academic IP detection), convert timestamps to Pacific Time (UTC-8 fixed offset), and write parsed items to `ParsedLogs` DynamoDB table.
- Rationale: Lambda provides a scalable, event-driven parsing pipeline tightly integrated with CloudWatch Logs and DynamoDB.

**2) Telemetry Storage**
- Data store: DynamoDB table `ParsedLogs` for parsed items; `AggregatedLogData` for aggregated summaries.
- Item model: parsed items contain `ID` (UUID), `srcaddr`, ports, protocol, packets, bytes, start/end timestamps, and `malicious` flag.
- Rationale: DynamoDB offers managed scalability with simple key-based access and atomic updates for aggregates.

**3) Aggregation & Retention**
- Component: `AggregateLogs` Lambda
- Behavior: performs full table scans of `ParsedLogs`, aggregates into groups keyed by `(srcaddr, dstport)`, updates `AggregatedLogData` using atomic `UpdateItem` with `if_not_exists`, and deletes raw items via `batch_writer()`.
- Decision: Use full scans for simplicity as implemented in repo; acknowledge cost and scalability trade-offs. Consider DynamoDB Streams or time-partitioned tables for future incremental processing.

**4) Environment Management**
- Component: `edit_env_var` Lambda
- Behavior: fetch function configuration for a target Lambda, append or set environment variables (comma-separated lists) and push the update via `update_function_configuration`.
- Rationale: Operational convenience to modify runtime configuration such as `EXCLUDED_IP_SUBNETS` without redeploying.

**5) Honeypot Trust Model**
- Decision: The honeypot EC2 instance(s) are intentionally exposed; inbound connections from any source are treated as telemetry and "trusted for collection." See `TrustModel.md` for scope, controls, and accepted risks.

**6) External Enrichment Lookups**
- `LogProcessor` performs synchronous external lookups to `ipinfo.io` and ARIN RDAP to classify academic organizations. These are implemented inline in the Lambda code.
- Decision: Accept the operational cost and dependencies of these lookups for improved classification. Recommendation: add caching or asynchronous enrichment later to reduce latency and rate limits.

Operational Constraints & Guardrails
----------------------------------

- Isolation: Honeypot resources must be isolated in a dedicated VPC/subnet and never co-located with production systems.
- Egress Control: Deny-by-default egress for the honeypot; only allow connections to telemetry sinks and explicit update endpoints.
- Logging: Centralize logs to immutable storage; parsed/aggregated telemetry stored in separate DynamoDB tables.
- IAM: Lambda functions and operational tooling must use least-privilege IAM policies scoped to the required table ARNs and function names.
- Data Deletion: `AggregateLogs` deletes raw items after aggregation. This is an intentional design in the repo; ensure archival/retention needs are met before enabling at scale.

Known Issues & Technical Debt
----------------------------

- Fixed Pacific timezone offset in `LogProcessor` does not account for daylight saving transitions. For future consider using `pytz` or `zoneinfo` for correctness.
- Full table scans for aggregation will not scale to very large volumes; consider implementing DynamoDB Streams + incremental aggregation or time-partitioned tables.
- Synchronous external network lookups in the ingestion path can increase latency and risk rate limiting. Consider async enrichment or local caching.

Alternatives Considered
-----------------------

- Incremental streaming via DynamoDB Streams and event-driven enrichers/aggregators (more complex but scalable). Deferred in favor of a simpler scan-based implementation found in the repo.
- Use of RDBMS or time-series DB for telemetry storage. Rejected due to operational complexity; DynamoDB chosen for managed scaling and simple access patterns.

Consequences
------------

- Short-term: Quick-to-deploy pipeline for capturing attacker behavior and producing aggregated metrics. Minimal operational overhead to get started.
- Medium-term: Operational costs and scaling limitations due to scans and synchronous lookups; requires investment in caching, streaming, or partitioning to scale safely.
- Security: The honeypot will be exposed to harmful actors. Isolation and egress restrictions are required to prevent collateral damage.

Next Steps / Recommendations
----------------------------
- Add caching (in-memory or in a fast key-value store) for ASN/RDAP lookups or move enrichment to an asynchronous pipeline.
- Replace full table scans with DynamoDB Streams based incremental processing or add a TTL and time-based partitioning to limit scan scope.
- Add IAM policy examples and automated checks to enforce least-privilege roles.
- Add automated tests for parsing logic (VPC Flow Log parsing) and a local test harness for building `awslogs.data` payloads.

Status & Rationale
------------------
This ADR is recorded as Accepted. The repository is the source of truth for the current architecture; the decisions above reflect the code, docs, and intent in the repo as of the date noted.

Comparison & Trade-offs
-----------------------
This section summarizes why the choices in the repository were preferred and the main trade-offs compared to common alternatives.

- **DynamoDB (chosen) vs S3 (object store)**
	- DynamoDB: optimized for many small, low-latency reads/writes, strong consistency options, atomic updates (used for incrementing aggregates), and fine-grained access controls. Good for real-time ingestion and key-based aggregation as implemented in the repo.
	- S3: far cheaper for large-volume archival of raw logs and better for large sequential scans or analytics via Athena. Not a natural fit for frequent single-item updates or low-latency aggregations.
	- Decision rationale: use DynamoDB for parsed-item ingestion and fast aggregate updates; use S3 for long-term/raw-archive if retention/forensics are required (recommendation: copy raw items to S3 prior to deletion).

- **DynamoDB vs Time-Series DB (e.g., Timestream, InfluxDB)**
	- Time-series DBs provide query primitives (time-window aggregates, rollups) that are convenient for telemetry analytics and retention policies. They often have better compression and lower cost for high-cardinality time-series data.
	- DynamoDB offers predictable performance and AWS-managed scale with lower operational overhead. The repo's aggregation by `(srcaddr, dstport)` fits well as key-based summaries.
	- Decision rationale: DynamoDB chosen for operational simplicity; consider migrating high-volume time-series workloads to a TSDB as scale grows.

- **Lambda-based ingestion (chosen) vs EC2/container-based processing**
	- Lambda: serverless, auto-scale on event triggers (CloudWatch Logs), minimal infra to manage, cost-effective at low-to-moderate throughput.
	- EC2/containers: better for long-running processes, heavy CPU-bound enrichment, and finer tuning of networking (e.g., packet capture agents). Requires more ops work (patching, scaling, monitoring).
	- Decision rationale: Lambda provides straightforward integration with CloudWatch Logs and DynamoDB for quick deployment; containers/EC2 are an option if enrichment or throughput demands exceed Lambda limits.

- **Full-table scan aggregation (chosen for simplicity) vs DynamoDB Streams / incremental aggregation**
	- Full-scan: simple to implement and reason about, but expensive and slow at scale; requires careful pagination and capacity planning.
	- Streams/incremental: real-time, cost-efficient, and scales well, but requires more complex orchestration (idempotency, ordering, checkpointing).
	- Decision rationale: repo implements full-scan for simplicity and immediate correctness; plan to migrate to streams when scaling or cost becomes problematic.

- **Synchronous external enrichment (chosen) vs Asynchronous or cached enrichment**
	- Synchronous: immediate classification (malicious vs academic) at ingest time, but increases latency and introduces external dependency failures into ingestion.
	- Asynchronous / cached: decouples ingestion from enrichment, reduces ingest latency, and improves resilience; requires additional pipeline components (queue, enrichment workers, cache store).
	- Decision rationale: synchronous lookups were implemented for simpler end-to-end semantics; caching or async enrichment is recommended as next-step to improve performance and reliability.

- **Deleting raw items after aggregation vs Archival**
	- Deleting raw items keeps DynamoDB storage costs down but loses detailed forensic data unless archived elsewhere.
	- Archival to S3 retains fidelity for later analysis and forensics at lower cost.
	- Decision rationale: the repo deletes raw items after aggregation; if forensic requirements exist, add an archival step to S3 before deletion.
