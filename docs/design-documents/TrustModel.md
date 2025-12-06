# Trust Model: EC2 Honeypot Network Access

**Summary**

This trust model documents the network trust assumptions and operational controls for the EC2 instance deployed as a honeypot. By design, the honeypot accepts connections from any external source; we treat inbound network traffic as "trusted" for the purpose of telemetry collection and attacker engagement. This is an explicit, intentional trust decision made to support detection, research, and deception goals.

**Scope**
- Resource: the EC2 instance(s) designated as honeypot(s).
- Network access: all inbound network connections (all source IPs) to the exposed honeypot ports/services.
- Exclusions: This model applies only to the honeypot environment. It does NOT apply to production or business-facing systems.

**Trust Assumptions**
- Any external IP address is allowed to initiate connections to the honeypot (security group may be set to `0.0.0.0/0` for the specific ports/services the honeypot exposes).
- The honeypot is intentionally unauthenticated or weakly authenticated to attract malicious actors and collect behavior telemetry.
- Incoming activity is considered a data source (telemetry) rather than trusted for lateral movement or access to sensitive assets.

**Design Rationale**
- Honeypots require permissive inbound access to allow adversary interaction; restricting inbound sources would defeat the purpose of detection and research.
- Treating inbound traffic as "trusted" in this context means we will accept and process connections for monitoring, not that we grant any additional privileges or allow attacker access to other systems.

**Required Controls & Safeguards**
Even though inbound traffic is intentionally permitted, the honeypot environment must be hardened and isolated to prevent escalation and collateral damage:

- **Network Isolation:** Place the honeypot in a dedicated VPC/subnet or isolated network segment. Do not colocate honeypots with production systems.
- **Egress Restrictions:** Apply strict outbound egress rules (security groups, NACLs, or proxy controls) to limit connections from the honeypot to the internet or internal networks. Prefer deny-by-default with explicit allow-listing for required telemetry sinks.
- **SSH Access:** SSH access is only available via the .pem file created at EC2 creation time (password ssh is disabled). This way is cryptologically secure and prevents unauthorized access (that being said even if they were able to break in nothing sensitive is stored on EC2) 
- **DynamoDB / Other Data Stores:** Telemetry and parsed records must be stored in databases that are permissioned and isolated from production data. Use separate tables (as in `ParsedLogs` / `AggregatedLogData`).
- **Least Privilege for Roles:** Lambda functions and management services interacting with honeypot data must run under least-privilege IAM roles scoped to required resources only.
- **Resource Limits & Hardening:** Set strict resource quotas and monitoring for CPU/memory/disk to detect abuse; consider using read-only filesystems for decoy services.
- **Legal & Privacy Review:** Ensure collected data and interaction with adversaries complies with laws, terms of service, and organizational policies. Redact or avoid collection of sensitive personal data where possible.

**Accepted Risks**
- The honeypot will actively accept malicious traffic; this may increase exposure to attempts at exploitation. We accept this risk for the purpose of detection and research, provided the controls above are in place.

**Operational Guidelines**
- Document and track the honeypot's purpose and owners.
- Maintain a runbook for incident response specific to the honeypot (containment, evidence preservation, legal escalation).
- Perform periodic reviews of isolation controls, egress rules, and telemetry pipelines.
- Regularly purge or archive collected data according to retention and privacy rules.

**Example Network Policy (illustrative)**
- Security group inbound: allow `0.0.0.0/0` on honeypot service ports (e.g., 22, 80, 443, custom ports) — intentionally permissive.
- Security group outbound: deny all by default; allow only to telemetry collectors (SIEM IPs / S3 endpoints) and to required update endpoints if absolutely necessary.

**Acceptance Statement**

By deploying the EC2 instance as a honeypot under this trust model, the organization explicitly accepts that inbound network connections will be treated as a telemetry feed ("trusted for collection") while all other protections (isolation, egress controls, logging, and legal oversight) are enforced to prevent lateral movement and protect production assets.

