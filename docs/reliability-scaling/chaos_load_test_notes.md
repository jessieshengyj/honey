# chaos_load_test_notes.md

## Chaos and Load Test Notes

**System:** Distributed HTTPS Honeypot Network on AWS EC2
**Objective:** Validate that the honeypot instances reliably capture adversarial activity (IP addresses, scan attempts, malformed HTTP traffic) under fault conditions and moderate load while maintaining observability.

---

## 1. Chaos Testing (Resilience Validation)

Chaos experiments were designed to verify that the honeypot continues to:

* Serve HTTPS traffic
* Log attacker IPs consistently
* Export logs to the central analysis bucket
* Recover from EC2- or network-level faults without losing data

| Scenario                                            | Goal / SLO Validated                                                     | Fault Injection Method                                       | Expected Result / Evidence                                                                                |
| --------------------------------------------------- | ------------------------------------------------------------------------ | ------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------- |
| **Instance CPU Starvation**                         | Ensure log capture remains functional at 70%+ CPU                        | Stress test using `stress-ng` (CPU workers=4 for 10 minutes) | Access logs continue writing; no gaps in timestamps; journald shows no logger crashes.                    |
| **Apache Worker Exhaustion**                        | Validate that attacker IPs are still recorded during high request volume | Apache benchmark tool (`ab -n 5000 -c 200`) from another EC2 | Honeypot returns 200/403/404 as expected; all requests generate entries in `/var/log/apache2/access.log`. |
| **Port 80 Blockage (Simulated Firewall Misconfig)** | Validate Certbot auto-renew fallback and HTTPS stability                 | Temporarily remove port 80 ingress rule                      | HTTPS continues to operate; Certbot renewal attempt logs warning; no data loss.                           |
| **EC2 Network Disruption**                          | Ensure log export resumes after network return                           | Disable NIC for 30 seconds via `ip link set eth0 down`       | Local logs buffer and flush on network recovery; no missing IP events.                                    |

**Key Findings:**

* Log capture is durable — even under stress and brief network loss.
* Access log timestamps remain continuous, providing strong evidence of attacker IP coverage.
* The honeypot does not require high availability, but the system behaved predictably during injected turbulence.

---

## 2. Load Testing (Throughput Validation)

These tests ensure that the honeypot realistically handles spikes of automated scanning.

**Load Profiles:**

* **Baseline:** 10–20 RPS (typical background scanning)
* **Spike:** 200–300 RPS sustained for 3 minutes
* **Burst:** 800 RPS for 20 seconds

**Metrics Observed:**

* Apache worker usage
* Access log write latency
* TLS handshake success rate
* System CPU and memory

### Results Summary

* **No log loss detected:** Every request during load test produced a corresponding access log entry.
* **TLS remained stable:** No handshake failures during spike or burst periods.
* **CPU approached 80% under burst**, but the logging subsystem never dropped events.

---

## 3. Evidence Collected

* Apache access logs (with attacker IPs)
* System metrics snapshots (`top`, `htop` during chaos runs)
* Certbot renewal logs under restricted-port scenarios
* Timestamps showing no missing log windows during NIC disable/enable test

---

## 4. Conclusions

The honeypot’s purpose is to **observe**, not to remain production-grade highly available. The chaos and load tests confirm:

* Logging is resilient to common operational failures.
* IP capture is reliable even during degraded performance.
* The system returns to normal function without intervention.

This satisfies the reliability and observability expectations for a research-focused distributed honeypot infrastructure.
