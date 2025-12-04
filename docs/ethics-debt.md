# Ethics Debt Ledger

This ledger records ethical debts introduced or surfaced by monetization
decisions and feature design. Each entry includes a proposed owner and a
planned mitigation. Associated red-bar tests are included under
`tests/redbar/` to ensure the debt is tracked and addressed.

| Date | Harm / Stakeholder | Description | Owner | Planned Fix | Associated Test |
| ---- | ------------------ | ----------- | ----- | ----------- | ---------------- |
| 2025-12-03 | Academic researchers / legitimate internet scanners | Risk of incorrectly flagging known academic or research scanners as malicious, harming researchers and lowering data quality. | Security / Threat Intel | Maintain and update PTR allowlist; add periodic validation; enforce reverse-DNS checks before tagging malicious. | tests/redbar/test_academic_scanner_filter.py::test_academic_scanner_filter |
| 2025-12-03 | End users / privacy regulators | PII retention risk: IP addresses may be retained longer than permitted if DynamoDB TTL, RDS purge jobs, or S3 lifecycle rules misconfigure or fail. | Data Platform | Enforce TTL on DynamoDB, scheduled purge jobs on RDS, lifecycle rules on S3 buckets; add dashboard for retention compliance. | tests/redbar/test_retention_controls.py::test_retention_controls |
| 2025-12-03 | Broader internet community / customers | Exposure risk: dashboards or reports may reveal sensitive IP details or allow re-identification if not aggregated or anonymized. | Reporting / Dashboard | Add IP truncation or aggregation (e.g., /24 grouping), implement export filters, review dashboard fields. | tests/redbar/test_reporting_safety.py::test_no_raw_ip_exposure |
| 2025-12-03 | End users relying on threat intel | Honeypot fingerprinting risk—attackers may detect and avoid honeypots, reducing accuracy and hurting customers depending on real-time intel. | Security / CloudOps | Implement banner randomization, timing jitter, and recurring IP rotation job; monitor rotation timestamps. | tests/redbar/test_ip_rotation_recency.py::test_ip_rotation_recency |
| 2025-12-03 | Broader internet community / threat intel ecosystem | Need to ensure responsible disclosure and ethical reporting of malicious IPs to avoid over-labeling or creating unjust reputational harm. | Threat Intel | Add post-hoc validation checks (e.g., VirusTotal comparison), include context disclaimers, avoid over-confident labeling. | tests/redbar/test_responsible_reporting.py::test_labeling_disclaimer_present |

Update this ledger whenever a monetization decision or feature change introduces a new ethical risk. Each entry should be tracked until the planned fix is implemented and validated by the associated test.
